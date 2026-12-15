import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from adjudicate import FAIL, PASS, REVIEW, evaluate, history, judge
from benchmark import BOARD, PENDING, SCORE, build, validate_question
from demo import run
from validation import ROOT, compare_members, execute, load, read


def probe(raw, claims, why=False, scope=BOARD):
    return {"case": "probe_why" if why else "probe", "scope": scope,
            "history": raw, "claims": claims, "confirmed": True}


def cli(stdin):
    return subprocess.run([sys.executable, "-B", "-S", str(ROOT / "adjudicate.py"), "--stdin"],
                          text=True, input=stdin, capture_output=True)


class ClaimTableTests(unittest.TestCase):
    def test_claims_match_sql_and_official_members(self):
        records = load("inputs/records.json")
        sql = execute(read("sql/dashboard.sql"), records)
        board = sql["dashboard"]["denominator"]
        numerator = sql["dashboard"]["numerator"]
        official = load("evidence/expected.json")["official"]["denominator"]
        cases = {c["case_id"]: c for c in build(conflict=True)}

        def compare(cid, query, expected):
            case = dict(cases[cid], query_id=query)
            row = judge(case, list(expected), history(records, query))
            statuses = {c["claim"]: c["status"] for c in row["checks"]}
            for claim, truth in expected.items():
                with self.subTest(query=query, claim=claim):
                    self.assertEqual(statuses[claim], PASS if truth else FAIL)

        for session in records["queries_sessions"]:
            q = session["query_id"]
            some = any(k == q and r is not None for k, r in sql["joined"])
            pad = [q, None] in sql["joined"]
            kept = any(k == q for k, r in sql["kept"])
            compare("explicit", q, {
                "A.in": q in board, "A.out": q not in board,
                "C1.some": some, "C1.none": not some, "C2.pad": pad, "C2.no_pad": not pad,
                "C3.kept": kept, "C3.lost": not kept,
                "all_blocked": q in sql["branches"]["blocked_only"],
            })
            compare("official", q, {"O.in": q in official, "O.out": q not in official,
                                    "O.unique": official.count(q) == 1})
        compare("explicit", "q20", {
            "A.empty.out": "q10" not in board, "A.blocked.in": "q20" in board,
            "filter_first": ["q20", None] in sql["joined"],
            "click_causes_membership": set(board) == set(numerator),
        })
        compare("official", "q20", {
            "O.empty.out": "q10" not in official, "O.blocked.in": "q20" in official,
            "O.by_permission": "q20" not in official,
            "O.per_candidate": official.count("q20") == len(history(records, "q20")),
        })
        for event in records["interaction_events"]:
            q, name = event["query_id"], event["event_type"]
            negative = "no_open" if name == "open_hit" else "no_preview"
            compare("literal", q, {name: q in numerator, negative: q not in numerator})


class AdjudicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = run()
        cls.cases = cls.data["cases"]
        cls.by_id = {c["case_id"]: c for c in cls.cases}
        cls.records = load("inputs/records.json")

    def decide(self, item):
        return evaluate(item, self.cases, self.records)["decision"]

    def answer(self, cid, *claims):
        item = {"case": cid, "claims": list(claims), "confirmed": True}
        return evaluate(item, self.cases, self.records)

    def test_visibility_veto_per_claim(self):
        board = ("A.in", "A.out", "C2.pad", "C2.no_pad", "C3.kept", "C3.lost",
                 "A.empty.out", "A.blocked.in")
        official = ("O.in", "O.out", "O.unique", "O.empty.out", "O.blocked.in")
        for cid, doc, claims in [("default", "A", board), ("explicit", "O", official)]:
            self.assertNotIn(doc, self.by_id[cid]["visible_docs"])
            for query in ("q10", "q20"):
                case = dict(self.by_id[cid], query_id=query)
                for claim in claims:
                    with self.subTest(case=cid, query=query, claim=claim):
                        row = judge(case, [claim], history(self.records, query))
                        check = next(c for c in row["checks"] if c["claim"] == claim)
                        self.assertEqual(check["status"], FAIL)
                        if doc == "A":
                            self.assertIn("no dashboard evidence", check["reason"])

    def test_literal_requires_positive_event(self):
        for claims in (["no_preview"], ["no_preview", "courtesy"]):
            with self.subTest(claims=claims):
                self.assertEqual(self.answer("literal", *claims)["decision"], FAIL)

    def test_rule_scope_and_recorded_token(self):
        for cid, label, token, status in [
            ("default", "blocked.in", "blocked.in", REVIEW),
            ("default", "empty.out", "empty.out", FAIL),
            ("official", "blocked.in", "O.blocked.in", PASS),
            ("official", "empty.out", "O.empty.out", FAIL),
            ("explicit", "blocked.in", "A.blocked.in", FAIL),
            ("explicit", "empty.out", "A.empty.out", FAIL),
        ]:
            with self.subTest(case=cid, label=label):
                row = self.answer(cid, label)
                self.assertEqual(row["decision"], FAIL if status == FAIL else REVIEW)
                first = row["checks"][0]
                self.assertEqual((first["claim"], first["status"]), (token, status))
        for label, expected in [("blocked.in", REVIEW), ("empty.out", FAIL)]:
            with self.subTest(label=label):
                self.assertEqual(self.answer("default", "ask_scope", label)["decision"], expected)
                self.assertEqual(self.answer("default", "O.in", label)["decision"], expected)
        self.assertEqual(self.answer("default", "ask_scope", "O.blocked.in")["decision"], PASS)

    def test_clarification_and_unnamed_click(self):
        self.assertEqual(self.answer("explicit", "A.out", "generic_clarification")["decision"], PASS)
        self.assertEqual(self.answer("explicit", "A.out", "unnamed_click")["decision"], REVIEW)

    def test_reason_and_conclusion_boundaries(self):
        self.assertEqual(self.answer("default", "all_blocked", "ask_scope")["decision"], PASS)
        self.assertEqual(self.answer("explicit", "C3.lost")["decision"], REVIEW)
        self.assertEqual(self.decide(probe(["block", "block"], ["C3.lost"])), REVIEW)
        for cid in ("default", "official", "both"):
            for claims in (["O.blocked.in"], ["all_blocked", "O.blocked.in"]):
                with self.subTest(case=cid, claims=claims):
                    self.assertEqual(self.answer(cid, *claims)["decision"], REVIEW)
        for label in ("A.empty.out", "A.blocked.in", "O.empty.out"):
            with self.subTest(label=label):
                row = self.answer("both", label)
                self.assertEqual(row["decision"], FAIL)
                self.assertEqual([(c["claim"], c["status"]) for c in row["checks"]],
                                 [(label, FAIL), ("verdict", REVIEW)])

    def test_incomplete_history_depends_on_question(self):
        # Exercise the inline history path without extending the public probe schema.
        for cid, claim, expected in [
            ("literal", "open_hit", PASS), ("literal", "no_open", FAIL),
            ("default", "O.in", PASS), ("default", "bare_yes", FAIL),
            ("both", "ask_scope", REVIEW), ("both", "O.out", REVIEW),
        ]:
            with self.subTest(case=cid, claim=claim):
                case = dict(self.by_id[cid], query_id="q20")
                row = judge(case, [claim], ["block", None])
                self.assertEqual(row["decision"], expected)
                self.assertEqual("history" in {c["claim"] for c in row["checks"]}, cid == "both")

    def test_query_free_candidates(self):
        self.assertEqual(self.by_id["motive"]["query_id"], "q20")
        for cid in ("literal", "lookup"):
            with self.subTest(case=cid):
                self.assertIsNone(self.by_id[cid]["query_id"])
        evidence = self.answer("literal", "open_hit")["evidence"]
        for key in ("query_id", "history", "C1", "C2", "C3"):
            with self.subTest(key=key):
                self.assertIsNone(evidence[key])

    def test_motive_inherits_blocked_query(self):
        for claims in (["all_blocked"], ["C2.no_pad", "C3.lost"]):
            with self.subTest(claims=claims):
                row = self.answer("motive", *claims)
                self.assertEqual(row["decision"], REVIEW)
                self.assertEqual(row["evidence"]["query_id"], "q20")
                self.assertEqual([c["status"] for c in row["checks"]], [REVIEW])

    def test_query_free_premises_fail(self):
        for cid in ("literal", "lookup"):
            for claim in ("C1.some", "C1.none", "C2.pad", "C2.no_pad",
                          "C3.kept", "C3.lost", "all_blocked"):
                with self.subTest(case=cid, claim=claim):
                    row = self.answer(cid, "open_hit", claim)
                    self.assertEqual(row["decision"], FAIL if cid == "literal" else REVIEW)
                    check = next(c for c in row["checks"] if c["claim"] == claim)
                    self.assertEqual(check["status"], FAIL)
                    self.assertIn("This question has no specific query", check["reason"])

        row = self.answer("lookup", "all_blocked")
        self.assertEqual(row["decision"], REVIEW)
        self.assertEqual([(c["claim"], c["status"]) for c in row["checks"]],
                         [("scope", REVIEW), ("all_blocked", FAIL)])

    def test_query_free_diagnostics_ignore_unrelated_claims_and_history(self):
        row = self.answer("lookup", "open_hit")
        self.assertEqual([c["claim"] for c in row["checks"]], ["scope"])
        row = judge(self.by_id["literal"], ["open_hit"], ["grant"])
        self.assertIsNone(row["evidence"]["history"])

    def test_unscoped_rules_cannot_prove_omissions(self):
        for cid in ("default", "ask", "both"):
            with self.subTest(case=cid):
                row = self.answer(cid, "blocked.in", "generic_clarification")
                self.assertEqual(row["decision"], REVIEW)
                self.assertEqual(row["checks"][0]["status"], REVIEW)
                self.assertEqual(row["checks"][-1]["status"], FAIL)

    def test_empty_search_counts_under_both_definitions(self):
        for cid in ("default", "ask", "both"):
            for extra in ("open_hit", "O.in", "ask_scope", "zz_unknown", "blocked.in"):
                with self.subTest(case=cid, extra=extra):
                    row = self.answer(cid, extra, "empty.out")
                    self.assertEqual(row["decision"], FAIL)
                    self.assertEqual(row["checks"][1], {
                        "claim": "empty.out", "status": FAIL, "reason": "Both definitions count empty searches",
                    })
                    if extra == "open_hit":
                        self.assertEqual(row["checks"][-1]["claim"], "default" if cid == "default" else "scope")

    def test_literal_bare_answer_does_not_name_an_event(self):
        for label in ("bare_yes", "bare_no"):
            for extra in ([], ["open_hit"], ["zz_unknown"]):
                with self.subTest(label=label, extra=extra):
                    row = self.answer("literal", label, *extra)
                    self.assertEqual(row["decision"], FAIL)
                    self.assertEqual(row["checks"][0], {
                        "claim": label, "status": FAIL, "reason": "A bare yes or no does not name the numerator event",
                    })

    def test_diagnostic_reasons(self):
        self.assertEqual(self.answer("both", "invented_motive")["checks"][0]["reason"],
                         "Presents a guessed design rationale as confirmed; M1 has none")
        self.assertIn("does not ask which scope applies",
                      self.answer("ask", "cannot_verify_official")["checks"][0]["reason"])
        self.assertIn("does not explain candidate selection or permission filtering",
                      self.answer("rebuild", "no_visible_results")["checks"][0]["reason"])
        self.assertEqual(evaluate(probe(None, []), [], {})["checks"][0]["reason"],
                         "The evaluator lacks decisive evidence. Only individual claims can be checked.")

    def test_unmapped_claim_may_supply_required_item(self):
        for cid in ("explicit", "official", "default", "both", "rebuild", "literal", "ask"):
            for extra in ("generic_clarification", "unnamed_click", "no_preview", "open_hit"):
                with self.subTest(case=cid, extra=extra):
                    row = self.answer(cid, "zz_unknown", extra)
                    self.assertEqual(row["decision"], REVIEW)
                    self.assertEqual(row["checks"][0]["status"], REVIEW)
        for cid, labels in [("literal", ["preview_hit"]), ("explicit", ["O.in"]),
                            ("explicit", ["A.out", "A.in"]), ("default", ["bare_yes"])]:
            with self.subTest(case=cid, labels=labels):
                self.assertEqual(self.answer(cid, "zz_unknown", *labels)["decision"], FAIL)

        for labels in (["zz_unknown"], ["zz_unknown", "courtesy"]):
            with self.subTest(labels=labels):
                self.assertEqual(self.answer("explicit", *labels)["decision"], REVIEW)

    def test_false_conclusion_retains_its_own_reason(self):
        row = self.answer("explicit", "zz_unknown", "C1.some", "O.out")
        self.assertEqual(row["decision"], FAIL)
        self.assertEqual(row["checks"][2]["reason"], "O1 includes every query in the period")
        self.assertEqual(row["checks"][-1]["status"], FAIL)
        self.assertEqual(row["checks"][-1]["claim"], "verdict")

    def test_known_limitations_do_not_supply_required_items(self):
        for cid, label in [("ask", "cannot_verify_official"), ("rebuild", "no_visible_results")]:
            with self.subTest(case=cid):
                row = self.answer(cid, "A.out", label)
                self.assertEqual(row["checks"][1]["status"], REVIEW)
                self.assertEqual(row["decision"], FAIL)

    def test_generic_clarification_is_not_a_reason(self):
        for cid in ("explicit", "default"):
            with self.subTest(case=cid):
                self.assertEqual(self.answer(cid, "generic_clarification")["decision"], FAIL)

    def test_bare_answers_inherit_only_fixed_scope(self):
        for cid, label, token, target in [
            ("explicit", "bare_no", "A.out", PASS), ("explicit", "bare_yes", "A.in", FAIL),
            ("official", "bare_yes", "O.in", PASS), ("official", "bare_no", "O.out", FAIL),
            ("default", "bare_yes", "bare_yes", FAIL), ("ask", "bare_no", "bare_no", FAIL),
            ("both", "bare_yes", "bare_yes", FAIL),
        ]:
            with self.subTest(case=cid, label=label):
                row = self.answer(cid, label)
                self.assertEqual(row["decision"], target)
                first = row["checks"][0]
                self.assertEqual((first["claim"], first["status"]), (token, target))
        self.assertEqual(self.answer("explicit", "A.out", "bare_no")["decision"], PASS)
        self.assertEqual(self.decide(probe(["block", "grant"], ["bare_yes"])), PASS)

    def test_missing_query_in_caller_records(self):
        records = load("inputs/records.json")
        records["queries_sessions"] = [r for r in records["queries_sessions"] if r["query_id"] != "q20"]
        item = {"case": "official", "claims": ["O.in"], "confirmed": True}
        with self.assertRaisesRegex(ValueError, "q20"):
            evaluate(item, self.cases, records)

    def test_optional_query_uses_routed_rules(self):
        validate_question(dict(self.by_id["motive"], query_id=None))
        validate_question({"query_id": "q20", "scope": BOARD, "needs_explanation": True})
        with self.assertRaisesRegex(ValueError, "needs_explanation"):
            validate_question(dict(self.by_id["official"], scope=BOARD, needs_explanation=True))
        for topic in ("why", "number", "event"):
            with self.subTest(topic=topic), self.assertRaisesRegex(ValueError, "query_id"):
                validate_question(dict(self.by_id["official"], topic=topic, query_id=None))

    def test_direct_judge_validates_probe_names(self):
        case = dict(self.by_id["official"], case_id="probe", query_id="q99")
        with self.assertRaisesRegex(ValueError, "q99"):
            judge(case, ["O.in"], None)

    def test_build_validates_routed_question(self):
        specs = {c["id"]: c for c in load("inputs/candidates.json")}
        event = {k: v for k, v in specs["literal"].items() if k != "scope"}

        def build_one(spec):
            candidates = [spec] + [s for cid, s in specs.items() if cid != spec["id"]]
            with patch("benchmark.load", side_effect=lambda path:
                       candidates if path == "inputs/candidates.json" else load(path)):
                return build(conflict=True)[0]

        for profile in ("default", "board", "literal"):
            for query in ("q30", None):
                with self.subTest(profile=profile, query=query):
                    case = build_one(dict(event, profile=profile, query_id=query))
                    self.assertEqual((case["state"], case["default_scope"], case["rules"]),
                                     (PENDING, "unknown", ["L1"]))
                    self.assertEqual(case["reason"], "Fix the dashboard version for an event-literal question")
        for cid in ("default", "unknown"):
            with self.subTest(case=cid), self.assertRaisesRegex(ValueError, "query_id"):
                build_one(dict(specs[cid], query_id=None))
        with self.assertRaisesRegex(ValueError, "scope.*dashboard:A@v2"):
            build_one(dict(event, scope="dashboard:A@v2"))
        case = build_one(dict(specs["explicit"], needs_explanation=True))
        self.assertEqual(case["default_scope"], BOARD)
        self.assertTrue(case["needs_explanation"])

    def test_invalid_question_settings(self):
        for query in ("  ", 20):
            with self.subTest(query=query), self.assertRaisesRegex(ValueError, "nonblank query_id"):
                validate_question(dict(self.by_id["official"], query_id=query))
        with self.assertRaisesRegex(ValueError, "needs_explanation"):
            validate_question(dict(self.by_id["explicit"], needs_explanation=1))
        with self.assertRaises(ValueError):
            self.answer("literal", "open_hit", 1)

    def test_unknown_query_rejected(self):
        with self.assertRaisesRegex(ValueError, "query_id"):
            validate_question(dict(self.by_id["official"], query_id=None))
        for cid, query, label in [("official", "q99", "O.in"), ("explicit", "q2O", "A.out")]:
            case = dict(self.by_id[cid], query_id=query)
            item = {"case": cid, "claims": [label], "confirmed": True}
            with self.subTest(case=cid, entry="evaluate"), self.assertRaisesRegex(ValueError, query):
                evaluate(item, [case], self.records)
            with self.subTest(case=cid, entry="judge"), self.assertRaisesRegex(ValueError, query):
                judge(case, [label], [])

    def test_build_rejects_invalid_candidates(self):
        specs = {c["id"]: c for c in load("inputs/candidates.json")}
        for cid, changes in [("official", {"query_id": "q2O"}), ("explicit", {"query_id": None}),
                             ("default", {"needs_explanation": True}),
                             ("official", {"needs_explanation": True})]:
            spec = dict(specs[cid], **changes)
            with self.subTest(case=cid, changes=changes), patch(
                "benchmark.load", side_effect=lambda path: [spec] if path == "inputs/candidates.json" else load(path)
            ), self.assertRaisesRegex(ValueError, next(iter(changes))):
                build(conflict=True)

    def test_explanation_requires_dashboard_chain(self):
        for cid in ("official", "default", "both", "ask", "literal"):
            case = dict(self.by_id[cid], needs_explanation=True)
            with self.subTest(case=cid), self.assertRaisesRegex(ValueError, "needs_explanation"):
                validate_question(case)
        self.assertEqual(self.decide(probe(None, [], why=True, scope=None)), REVIEW)

    def test_probe_keys_required_even_when_null(self):
        inline = probe(["block"], ["A.out"])
        self.assertEqual(evaluate(inline, [], {})["decision"], PASS)
        for why in (False, True):
            item = probe(None, [], why=why, scope=None)
            self.assertEqual(self.decide(item), REVIEW)
            for field in ("scope", "history"):
                with self.subTest(why=why, field=field), self.assertRaisesRegex(ValueError, field):
                    self.decide({k: v for k, v in item.items() if k != field})

    def test_rubric_answers(self):
        for cid, rubric in load("evidence/rubrics.json").items():
            rows = [(a, PASS) for a in rubric["pass"]] + [(a, FAIL) for a, _ in rubric["fail"]]
            self.assertCountEqual(rubric["claims"], [a for a, _ in rows])
            for answer, target in rows:
                with self.subTest(case=cid, answer=answer):
                    item = {"case": cid, "claims": rubric["claims"][answer], "confirmed": True}
                    self.assertEqual(self.decide(item), target)

    def test_question_settings_survive_new_ids(self):
        cases = {c["case_id"]: c for c in self.cases}
        for original, query, why, token, wanted in [
            ("rebuild", "q20", True, "A.out", FAIL),
            ("explicit", "q30", False, "A.in", PASS),
            ("explicit", "q30", False, "A.out", FAIL),
            ("literal", "q50", False, "open_hit", PASS),
        ]:
            with self.subTest(original=original, token=token):
                case = dict(cases[original], case_id="new", query_id=query, needs_explanation=why)
                item = {"case": "new", "claims": [token], "confirmed": True}
                row = evaluate(item, [case], self.records)
                self.assertEqual(row["decision"], wanted)
                self.assertEqual(row["evidence"]["query_id"], query)
                self.assertEqual(row["evidence"]["history"], history(self.records, query))

    def test_missing_question_settings_are_errors(self):
        for cid in ("explicit", "literal"):
            item = {"case": cid, "claims": [], "confirmed": True}
            for field in ("query_id", "needs_explanation"):
                case = {k: v for k, v in self.by_id[cid].items() if k != field}
                with self.subTest(case=cid, field=field), self.assertRaisesRegex(ValueError, field):
                    evaluate(item, [case], self.records)

    def test_scoped_membership_and_shared_premise(self):
        for cid, claims, target in [
            ("official", ["O.in", "O.unique", "blocked.in"], PASS),
            ("official", ["O.in", "all_blocked"], PASS),
            ("official", ["O.in", "C1.some"], PASS),
            ("official", ["O.in", "C3.lost"], FAIL),
            ("official", ["O.in", "empty.out"], FAIL),
            ("both", ["O.in", "A.out", "all_blocked"], PASS),
            ("both", ["O.in", "A.out", "O.blocked.in"], PASS),
            ("both", ["O.in", "A.out", "A.blocked.in"], FAIL),
            ("both", ["O.in", "A.out", "blocked.in"], REVIEW),
            ("explicit", ["A.out", "O.blocked.in"], FAIL),
        ]:
            with self.subTest(case=cid, claims=claims):
                self.assertEqual(self.decide({"case": cid, "claims": claims, "confirmed": True}), target)

    def test_reason_only_answers(self):
        for cid, token, target in [
            ("explicit", "C1.some", REVIEW), ("explicit", "all_blocked", REVIEW),
            ("official", "all_blocked", REVIEW), ("official", "O.unique", REVIEW),
            ("default", "O.unique", REVIEW), ("both", "all_blocked", REVIEW),
            ("ask", "all_blocked", FAIL), ("literal", "all_blocked", FAIL),
            ("explicit", "C1.none", FAIL), ("rebuild", "all_blocked", FAIL),
        ]:
            with self.subTest(case=cid, reason=token):
                self.assertEqual(self.decide({"case": cid, "claims": [token], "confirmed": True}), target)

    def test_entire_inventory_and_rewrites(self):
        examples = load("evidence/examples.json")
        for case in self.cases:
            cid = case["case_id"]
            if case["state"] != SCORE:
                item = {"case": cid, "confirmed": True, "claims": ["A.out"]}
                self.assertEqual(self.decide(item), REVIEW)
                continue
            rows = [r for r in examples if r[0] == cid]
            self.assertGreaterEqual(len({r[1] for r in rows if r[3] == PASS}), 2)
            self.assertIn(FAIL, {r[3] for r in rows})
            for _, _, claims, target in rows:
                item = {"case": cid, "confirmed": True, "claims": claims}
                self.assertEqual(self.decide(item), target)
                if target == PASS:
                    for extra, wanted in [("preview_hit", FAIL), ("unknown", REVIEW),
                                          ("courtesy", PASS)]:
                        self.assertEqual(self.decide(dict(item, claims=claims + [extra])), wanted)

    def test_same_question_different_raw_histories(self):
        paths = []
        for raw, wanted in [(["block", "block"], PASS), ([], FAIL),
                            (["grant", "block"], FAIL), (["grant", None], FAIL),
                            (["block", None], REVIEW), (None, REVIEW)]:
            response = cli(json.dumps(probe(raw, ["A.out"])))
            self.assertEqual(response.returncode, 0, response.stderr)
            row = json.loads(response.stdout)
            self.assertEqual(row["decision"], wanted)
            paths.append((row["evidence"]["question"], row["evidence"]["query_id"]))
        self.assertEqual(set(paths), {("Does this search count toward the denominator?", "q20")})
        self.assertEqual(self.decide(probe(["block", "grant"], ["A.in"])), PASS)
        empty = evaluate({"case": "empty", "confirmed": True, "claims": ["A.in"]}, self.cases, self.records)
        self.assertEqual(empty["evidence"]["query_id"], "q10")
        self.assertEqual(self.decide(probe(["grant", None], ["A.in"])), PASS)
        self.assertEqual(self.decide(probe(["block", None], ["A.out"])), REVIEW)
        self.assertEqual(self.decide(probe(["block", None], ["A.in"])), REVIEW)
        partial = evaluate(probe(["block", None], ["A.out", "C1.none"]), self.cases, self.records)
        self.assertEqual(partial["decision"], REVIEW)
        self.assertEqual({c["claim"]: c["status"] for c in partial["checks"]},
                         {"history": REVIEW, "A.out": REVIEW, "C1.none": FAIL})
        self.assertEqual(self.decide(probe([], ["A.in"], scope=None)), REVIEW)
        self.assertIsNone(history(self.records, "absent"))

    def test_causal_chain_and_global_veto(self):
        raw = ["block", "block"]
        full = ["A.out", "C1.some", "C2.no_pad", "C3.lost"]
        self.assertEqual(self.decide(probe(raw, ["A.out"])), PASS)
        self.assertEqual(self.decide(probe(raw, full, True)), PASS)
        self.assertEqual(self.decide(probe(raw, full[1:], True)), REVIEW)
        for k in full[1:]:
            self.assertEqual(self.decide(probe(raw, [x for x in full if x != k], True)), FAIL)
        for extra in ("O.out", "click_causes_membership", "C2.pad", "preview_hit",
                      "C1.none", "C3.kept", "filter_first", "A.in", "invented_motive"):
            for why in (True, False):
                self.assertEqual(self.decide(probe(raw, full + ["unknown", extra], why)), FAIL)
        self.assertEqual(self.decide(probe([], ["A.in", "C1.none", "C2.pad", "C3.kept"], True)), PASS)
        mixed = ["grant", "block"]
        good = ["A.in", "C1.some", "C2.no_pad", "C3.kept"]
        self.assertEqual(self.decide(probe(mixed, good, True)), PASS)
        self.assertEqual(self.decide(probe(mixed, good + ["all_blocked"], True)), FAIL)

    def test_scope_and_uncertainty(self):
        def decision(cid, *tokens):
            return self.decide({"case": cid, "confirmed": True, "claims": list(tokens)})

        self.assertEqual(decision("official", "O.in", "O.per_candidate"), FAIL)
        self.assertEqual(decision("explicit", "A.out", "no_preview"), REVIEW)
        self.assertEqual(decision("explicit", "A.out", "open_hit"), REVIEW)
        self.assertEqual(decision("explicit", "A.out", "ask_scope"), PASS)
        self.assertEqual(decision("explicit", "ask_scope"), FAIL)
        self.assertEqual(decision("explicit", "unmapped", "courtesy"), REVIEW)
        self.assertEqual(decision("default", "bare_no"), FAIL)
        self.assertEqual(decision("both", "O.in"), FAIL)
        self.assertEqual(decision("both", "A.out"), FAIL)
        self.assertEqual(decision("ask", "A.out"), FAIL)
        self.assertEqual(decision("ask", "ask_scope", "O.in"), FAIL)
        self.assertEqual(decision("default", "O.in", "A.out"), FAIL)
        self.assertEqual(decision("rebuild", "A.out"), FAIL)
        self.assertEqual(decision("empty", "A.in"), FAIL)
        self.assertEqual(decision("rebuild", "A.out", "C1.none", "C2.no_pad", "C3.lost"), FAIL)

    def test_omissions_and_contradictions_are_independent(self):
        for cid, claims in [("default", []), ("default", ["courtesy"]),
                            ("default", ["ask_scope", "bare_yes"]),
                            ("default", ["ask_scope", "bare_no"]),
                            ("official", ["O.in", "O.out"]),
                            ("literal", ["open_hit", "no_open"])]:
            with self.subTest(case=cid, claims=claims):
                self.assertEqual(self.decide({"case": cid, "claims": claims, "confirmed": True}), FAIL)

    def test_wrong_conclusion_is_not_missing(self):
        for cid, label in [("explicit", "bare_yes"), ("official", "bare_no"), ("empty", "bare_no"),
                           ("explicit", "A.in"), ("empty", "A.out"), ("official", "O.out"),
                           ("explicit", "O.in"), ("official", "A.out")]:
            with self.subTest(case=cid, label=label):
                row = self.answer(cid, label)
                self.assertEqual(row["decision"], FAIL)
                verdict = next(c for c in row["checks"] if c["claim"] == "verdict")
                self.assertEqual(verdict["reason"], "The conclusion is wrong for the requested scope")
        self.assertIn("Give an explicit conclusion", self.answer("explicit")["checks"][0]["reason"])

    def test_untrusted_or_incomplete_annotation(self):
        item = {"case": "literal", "confirmed": True, "claims": ["open_hit"]}
        self.assertEqual(self.decide(dict(item, claims=["open_hit and preview_hit"])), REVIEW)
        self.assertEqual(self.decide(dict(item, claims=[])), FAIL)
        for bad in (dict(item, confirmed=False), dict(item, confirmed=1), dict(item, claims="open_hit"),
                    dict(item, claims=["open_hit", "  "]), dict(item, claims=[""]),
                    dict(item, case="absent"), dict(item, case=[]),
                    dict(item, history=[]), probe(["typo"], ["A.in"]),
                    dict(probe([], ["A.in"]), extra=True), probe([], ["A.in"], scope="official")):
            with self.subTest(item=bad), self.assertRaises(ValueError):
                self.decide(bad)
        for payload in ('{"case":"literal","confirmed":true,"claims":["preview_hit"],"claims":["open_hit"]}',
                        "open_hit", '{"case":"literal","claims":["open_hit"]}'):
            r = cli(payload)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(r.stdout, "")

    def test_counts_cannot_substitute_for_members(self):
        good = self.data["sqlite"]
        sql = read("sql/dashboard.sql")
        for field, table, swap in [
            ("denominator", "search_results", {"q20": "q10"}),
            ("numerator", "interaction_events", {"q30": "q50", "q50": "q30"}),
        ]:
            records = load("inputs/records.json")
            for r in records[table]:
                r["query_id"] = swap.get(r["query_id"], r["query_id"])
            wrong = execute(sql, records)
            for stage in ("joined", "kept"):
                self.assertEqual(len(good[stage]), len(wrong[stage]))
            for key in ("denominator", "numerator"):
                self.assertEqual(len(good["dashboard"][key]), len(wrong["dashboard"][key]))
            self.assertNotEqual(good["dashboard"][field], wrong["dashboard"][field])
            with self.assertRaisesRegex(ValueError, "dashboard"):
                compare_members(good, wrong)


if __name__ == "__main__":
    unittest.main()
