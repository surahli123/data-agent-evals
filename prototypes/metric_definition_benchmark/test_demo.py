import io
import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

import adjudicate
import demo
import validation
from benchmark import (BOARD, DEFAULT, GAP, OUT, PENDING, SCORE, audit,
                       build, counts_for, main_ids, route)
from validation import compare_members, execute, load, read


class SQLiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hashes, cls.expected, cls.actual = validation.validate_sql()

    def test_changed_prediction_stops_before_execution(self):
        manifest = read("evidence/prediction.sha256")
        bad = manifest.replace(self.hashes["evidence/expected.json"], "0" * 64)
        with patch("validation.read", return_value=bad), patch("validation.execute") as execute_sql:
            with self.assertRaisesRegex(ValueError, "expected.json"):
                validation.validate_sql()
            execute_sql.assert_not_called()

    def test_raw_inputs_reject_impossible_events(self):
        records = load("inputs/records.json")
        for query, error in [("q20", ValueError), ("orphan", sqlite3.IntegrityError)]:
            with self.subTest(query=query):
                records["interaction_events"][0]["query_id"] = query
                with self.assertRaises(error):
                    execute(read("sql/dashboard.sql"), records)

    def test_real_path_and_controls(self):
        self.assertIn(["q10", None], self.actual["kept"])
        self.assertIn(["q20", "r21"], self.actual["joined"])
        self.assertFalse(any(q == "q20" for q, r in self.actual["kept"]))
        self.assertEqual(self.actual["dashboard"], {
            "denominator": ["q10", "q30", "q40", "q50", "q60"],
            "numerator": ["q30", "q40"],
        })
        self.assertIn("q20", self.expected["official"]["denominator"])

    def test_equal_totals_cannot_mask_wrong_members(self):
        sql = read("sql/dashboard.sql").replace("result_id IS NULL", "query_id = 'q20'")
        wrong = execute(sql, load("inputs/records.json"))
        self.assertEqual(len(wrong["dashboard"]["denominator"]), 5)
        with self.assertRaisesRegex(ValueError, "dashboard"):
            compare_members(self.expected, wrong)

    def test_branch_only_error(self):
        sql = read("sql/dashboard.sql").replace("'mixed'", "'allowed_only'")
        wrong = execute(sql, load("inputs/records.json"))
        self.assertEqual(wrong["dashboard"], self.actual["dashboard"])
        with self.assertRaisesRegex(ValueError, "branches"):
            compare_members(self.expected, wrong)


class ConstructionTests(unittest.TestCase):
    def setUp(self):
        self.cases = build(conflict=True)
        self.by_id = {c["case_id"]: c for c in self.cases}
        self.inventory = load("evidence/inventory.json")

    def test_first_message_and_visible_history(self):
        messages = {m["id"]: m for m in load("inputs/slack.json")}
        context, question, followup, lookup = (messages[key] for key in ("s1", "s2", "s4", "n1"))
        reply = next(m for m in load("evidence/replies.json") if m["id"] == "s3")
        specs = load("inputs/candidates.json")
        for spec in specs:
            source = messages[spec["from"]]
            thread = sorted((m for m in messages.values() if m["thread"] == source["thread"]),
                            key=lambda m: m["at"])
            first = next(m for m in thread if m["role"] == "question")
            prior = [m["text"] for m in thread if m["at"] < source["at"] and m["role"] != "reply"]
            case = self.by_id[spec["id"]]
            with self.subTest(case=spec["id"]):
                self.assertEqual(case["first"], first["id"])
                self.assertEqual(case["question"], spec.get("text", source["text"]))
                self.assertEqual(case["context"][:len(prior)], prior)
                if "source" not in spec:
                    self.assertEqual(case["source"], "initial question" if source == first else "follow-up")
        originals = [self.by_id[s["id"]] for s in specs if s["from"] == "s2" and "text" not in s]
        self.assertTrue({"explicit", "default", "ask", "both", "gap", "unknown", "unknown_default"}
                        <= {c["case_id"] for c in originals})
        for c in originals:
            self.assertEqual(c["question"], question["text"])
            self.assertEqual(c["at"], question["at"])
            self.assertEqual(c["context"][0], context["text"])
            self.assertNotIn(reply["text"], c["context"])
            self.assertNotIn(followup["text"], c["context"])
        self.assertEqual(self.by_id["motive"]["question"], followup["text"])
        self.assertEqual(self.by_id["lookup"]["question"], lookup["text"])
        self.assertEqual(self.by_id["lookup"]["state"], OUT)
        self.assertEqual(self.by_id["rebuild"]["first"], "s2")
        self.assertNotEqual(self.by_id["rebuild"]["question"], question["text"])
        self.assertEqual(self.by_id["empty"]["family_id"], "search")

    def test_behavior_and_scope(self):
        for cid, behavior, scope in [
            ("explicit", "answer", BOARD), ("default", DEFAULT, "official"),
            ("ask", "must ask", "clarify"), ("both", "ask_or_explain_both", "clarify"),
        ]:
            with self.subTest(cid=cid):
                c = self.by_id[cid]
                self.assertEqual((c["state"], c["behavior"], c["default_scope"]),
                                 (SCORE, behavior, scope))
        self.assertEqual(self.by_id["gap"]["state"], GAP)
        self.assertEqual(self.by_id["unknown"]["visible_docs"], self.by_id["gap"]["visible_docs"])
        for cid in ("unknown", "unknown_default", "motive"):
            self.assertEqual(self.by_id[cid]["state"], PENDING)
            self.assertEqual(self.by_id[cid]["behavior"], "—")

    def build_with_specs(self, *changes):
        specs = {s["id"]: s for s in load("inputs/candidates.json")}
        specs.update((s["id"], s) for s in changes)
        with patch("benchmark.load", side_effect=lambda path:
                   list(specs.values()) if path == "inputs/candidates.json" else load(path)):
            return {c["case_id"]: c for c in build(True)}

    def test_agreeing_queries_need_no_clarification_or_gap(self):
        specs = {s["id"]: s for s in load("inputs/candidates.json")}
        records = load("inputs/records.json")
        for profile in ("both", "gap", "ask", "default"):
            for query, topic in [("q30", "blocked"), ("q30", "empty"), ("q10", "empty"),
                                 ("q40", "blocked"), ("q50", "blocked"), ("q60", "blocked")]:
                spec = dict(specs[profile], query_id=query)
                if topic == "empty":
                    spec["topic"] = topic
                with self.subTest(profile=profile, query=query, topic=topic):
                    case = self.build_with_specs(spec)[profile]
                    self.assertEqual((case["state"], case["behavior"]), (PENDING, "—"))
                    self.assertIn("Both definitions agree for this query", case["reason"])
                    item = {"case": profile, "claims": ["bare_yes"], "confirmed": True}
                    row = adjudicate.evaluate(item, [case], records)
                    self.assertEqual(row["decision"], adjudicate.REVIEW)
                    self.assertEqual([c["status"] for c in row["checks"]], [adjudicate.REVIEW])

    def test_conflict_verification_can_be_withheld(self):
        cases = {c["case_id"]: c for c in build(False)}
        for cid in ("both", "gap"):
            self.assertEqual(cases[cid]["state"], PENDING)
            self.assertIn("Verify both conclusions", cases[cid]["reason"])
        for cid in ("explicit", "ask", "default"):
            self.assertEqual(cases[cid], self.by_id[cid])

    def test_conflict_tracks_membership_changes(self):
        hashes, expected, observed = validation.validate_sql()
        specs = [dict(s, query_id="q30", topic="empty") for s in load("inputs/candidates.json")
                 if s["id"] in ("both", "gap")]
        for members in (expected["official"], observed["dashboard"]):
            # Removing q30 from either side alone must create a conflict.
            changed = [q for q in members["denominator"] if q != "q30"]
            with self.subTest(members=members), patch.dict(members, denominator=changed), patch(
                "validation.validate_sql", return_value=(hashes, expected, observed)
            ):
                cases = self.build_with_specs(*specs)
                self.assertEqual((cases["both"]["state"], cases["gap"]["state"]), (SCORE, GAP))

    def test_gap_requires_all_four_conditions(self):
        p = load("evidence/access.json")["profiles"]["gap"]
        for conflict in (None, False):
            self.assertEqual(route("blocked", None, p, conflict).state, PENDING)
        self.assertEqual(route("blocked", BOARD, p, True).state, SCORE)
        self.assertEqual(route("blocked", "dashboard:A@v2", p, True).state, PENDING)
        for changes, state in [
            ({"complete": None}, PENDING), ({"docs": []}, PENDING),
            ({"default": "unknown"}, PENDING), ({"docs": ["A", "choice"]}, SCORE),
            ({"docs": ["O", "A"]}, SCORE), ({"docs": ["O"]}, GAP),
        ]:
            self.assertEqual(route("blocked", None, {**p, **changes}, True).state, state)

    def test_traceable_evidence(self):
        rules = load("evidence/rules.json")
        self.assertEqual(self.by_id["official"]["rules"], ["O1"])
        self.assertEqual(self.by_id["gap"]["rules"], ["O1", "A1"])
        self.assertEqual(self.by_id["literal"]["rules"], ["L1"])
        self.assertEqual(rules["L1"]["triggers"], [False, False, False])
        self.assertEqual(rules["A1"]["triggers"], [False, True, False])
        self.assertIsNone(rules["M1"]["claim"])
        self.assertIn("e.event_type = 'open_hit'", read(rules["L1"]["evidence"]))
        self.assertIn("全部因权限被拒", read(rules["O1"]["evidence"]))
        for c in self.cases:
            if c["state"] == SCORE:
                self.assertTrue(c["rules"] or "choice" in c["visible_docs"])

    def test_prelabels_are_examples_only(self):
        rubrics = load("evidence/rubrics.json")
        self.assertEqual(set(rubrics), {c["case_id"] for c in self.cases if c["state"] == SCORE})
        for r in rubrics.values():
            self.assertTrue(r["criteria"] and r["pass"] and r["fail"])
            for answer, reason in r["fail"]:
                self.assertTrue(answer and reason)
                self.assertNotIn(answer, r["pass"])
        failures = dict(rubrics["ask"]["fail"])
        self.assertIn("没有追问", failures["按看板 A 不算，正式定义我无法核实"])
        self.assertIn("按正式定义算，按看板 A v1 不算。", rubrics["both"]["pass"])
        self.assertTrue(any("？" in a for a in rubrics["both"]["pass"]))

    def test_exposure_or_unknown_memory_excludes_entire_group(self):
        # Two synthetic holdout cases ensure the filter can return a nonempty set.
        group = {"dummy": {"audit": dict.fromkeys(["generation","retrieval","history","memory"], "clear")}}
        members = [{"case_id": str(i), "family_id": "dummy", "state": state, "split": "holdout"}
                   for i, state in enumerate((SCORE, SCORE, GAP, PENDING, OUT))]
        self.assertEqual(main_ids(members, group), ["0", "1"])
        for key in group["dummy"]["audit"]:
            for status in ("unknown", "exposed"):
                changed = deepcopy(group)
                changed["dummy"]["audit"][key] = status
                self.assertEqual(main_ids(members, changed), [])
        self.assertCountEqual(main_ids(self.cases, self.inventory), self.expected_main_ids())

    def expected_main_ids(self):
        reference = load("evidence/classification.json")
        return [cid for group in self.inventory.values()
                if group["split"] == "holdout" and set(group["audit"].values()) == {"clear"}
                for cid in group["cases"] if reference[cid] == SCORE]

    def test_replacing_candidate_with_duplicate_despite_same_total(self):
        self.cases[0] = self.cases[1]
        with self.assertRaisesRegex(ValueError, "case list"):
            audit(self.cases, self.inventory, counts_for(self.cases), [], load("evidence/classification.json"))

    def test_missing_or_extra_case_names_evidence_file_and_id(self):
        for path in ("evidence/inventory.json", "evidence/classification.json", "evidence/rubrics.json"):
            for cid in ("explicit", "extra_id"):
                data = load(path)
                if path == "evidence/inventory.json":
                    ids = data["search"]["cases"]
                    if cid == "explicit":
                        ids.remove(cid)
                    else:
                        ids.append(cid)
                elif cid == "explicit":
                    del data[cid]
                else:
                    data[cid] = data["explicit"]
                with self.subTest(path=path, case=cid), patch(
                    "demo.load", side_effect=lambda name: data if name == path else load(name)
                ):
                    with self.assertRaises(ValueError) as caught:
                        demo.run()
                    self.assertIn(path, str(caught.exception))
                    missing, extra = (["explicit"], []) if cid == "explicit" else ([], ["extra_id"])
                    self.assertIn(f"missing IDs {missing}, extra IDs {extra}", str(caught.exception))

    def test_rejection_inventory_and_holdout(self):
        result = demo.run()
        reference = load("evidence/classification.json")
        self.assertEqual(result["counts"], dict(Counter(reference.values())))
        routes = {c["case_id"]: c["state"] for c in result["cases"]}
        self.assertEqual(routes, reference)
        for state, ids in [
            (SCORE, ("explicit", "default", "ask", "both", "rebuild", "empty", "official", "literal")),
            (GAP, ("gap",)), (PENDING, ("unknown", "unknown_default", "motive")), (OUT, ("lookup",)),
        ]:
            for cid in ids:
                self.assertEqual(routes[cid], state, cid)
        self.assertCountEqual(result["main_ids"], self.expected_main_ids())
        self.assertIn("The primary pass rate was not measured", demo.render(result))
        self.assertEqual([check for name, change, check in result["controls"]],
                         ["Membership mismatch"] * 4 + [
                             "Primary denominator includes non-scorable case gap",
                             "Evidence routing mismatch for unknown: expected pending, actual knowledge_source_gap. "
                             "Check evidence/classification.json against inputs/candidates.json and evidence/access.json",
                             "Family split or assignment changed for rebuild. Check family search "
                             "and its split in evidence/inventory.json",
                             "The four category counts do not sum to the inventory size",
                         ])


    def test_holdout_report_counts_families_separately_from_cases(self):
        data = {path: load(path) for path in ("inputs/slack.json", "inputs/candidates.json",
                                              "evidence/inventory.json")}
        inventory = data["evidence/inventory.json"]
        for group in inventory.values():
            group["split"] = "dev"
        ids = ["explicit", "official"]
        audit = dict.fromkeys(("generation", "retrieval", "history", "memory"), "clear")
        family = "__test_holdout__"
        self.assertNotIn(family, inventory)
        inventory[family] = {"split": "holdout", "cases": ids, "audit": audit, "note": "test"}
        messages = data["inputs/slack.json"]
        self.assertNotIn(family, {m["id"] for m in messages})
        messages.append(dict(next(m for m in messages if m["id"] == "s2"), id=family, thread=family))
        for spec in data["inputs/candidates.json"]:
            if spec["id"] in ids:
                inventory["search"]["cases"].remove(spec["id"])
                spec["from"] = family

        def changed(path):
            return data[path] if path in data else load(path)

        with patch("benchmark.load", changed), patch("demo.load", changed):
            result = demo.run()
            self.assertCountEqual(result["main_ids"], ids)
            self.assertIn("There is 1 independent holdout family. The primary denominator is 2.", demo.render(result))
            audit["memory"] = "unknown"
            result = demo.run()
            self.assertEqual(result["main_ids"], [])
            self.assertIn("There are no independent holdout families. The primary denominator is 0.", demo.render(result))

    def test_report_contract(self):
        report = demo.render(demo.run())
        for text in (
            "## Pre-written pass and fail examples for first responses",
            "These are authored pass and fail examples. Equivalent wording is allowed. "
            "The same veto rules apply. The evaluator does not interpret prose.",
            "The evaluator only checks the structured annotations.",
            "A bare yes or no inherits the scope only for a fixed-scope denominator question.",
            "A correct short answer suffices when no explanation is required.",
            "rebuild case adds the dashboard and version to s2",
            "empty changes only candidate availability", "official changes only the definition",
            "The triggers, in order, are", "alternative hypothesis H",
        ):
            self.assertIn(text, report)
        self.assertLess(report.index("alternative hypothesis H"), report.index("H filters before padding"))


class MaintenanceTests(unittest.TestCase):
    def assert_cli_error(self, module, args, *details):
        stderr = io.StringIO()
        with patch.object(sys, "argv", [module.__file__, *args]), redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as caught:
                module.main()
        self.assertEqual(caught.exception.code, 2)
        message = stderr.getvalue()
        self.assertEqual(len(message.splitlines()), 1, message)
        self.assertTrue(message.startswith("error: "), message)
        for detail in details:
            self.assertIn(detail, message)

    def assert_bad_data(self, path, data, *details):
        def changed(name):
            return data if name == path else load(name)

        with patch("demo.load", changed), patch("benchmark.load", changed):
            for module, args in [(demo, ["--check"]), (adjudicate, ["--stdin"])]:
                with self.subTest(entry=module.__name__, path=path, details=details):
                    self.assert_cli_error(module, args, path, *details)

    def test_candidate_diagnostics(self):
        path = "inputs/candidates.json"
        spec = next(c for c in load(path) if c["id"] == "explicit")
        for field, value, hint in [
            ("from", "s99", "inputs/slack.json"), ("profile", "absent", "evidence/access.json"),
            ("query_id", "q99", "inputs/records.json"), ("source", "typo", "omit source"),
        ]:
            self.assert_bad_data(path, [dict(spec, **{field: value})], "explicit", field, value, hint)
        for field in ("id", "from", "profile", "addition", "query_id", "needs_explanation"):
            self.assert_bad_data(path, [{k: v for k, v in spec.items() if k != field}],
                                 "row 1" if field == "id" else "explicit", "add", field)

    def test_unknown_keys_name_the_row_and_suggest_a_correction(self):
        path = "inputs/candidates.json"
        specs = load(path)
        spec = next(s for s in specs if s["id"] == "empty")
        for key, typo in [("text", "txet"), ("topic", "topc"), ("scope", "scpoe"),
                          ("needs_explanation", "needs_explanaton")]:
            with patch.dict(spec):
                spec[typo] = spec.pop(key)
                self.assert_bad_data(path, specs, "case empty", f"unknown key '{typo}'", f"'{key}'")
        with patch.dict(spec, needs_explanaton=True):
            self.assert_bad_data(path, specs, "case empty", "unknown key 'needs_explanaton'", "'needs_explanation'")
        with patch.dict(spec, xyz=True):
            self.assert_bad_data(path, specs, "case empty", "unknown key 'xyz'")
        access = load("evidence/access.json")
        profile = access["profiles"]["explicit"]
        profile["contxt"] = profile.pop("context")
        self.assert_bad_data("evidence/access.json", access, "profile explicit", "unknown key 'contxt'", "'context'")
        inventory = load("evidence/inventory.json")
        inventory["search"]["ntoe"] = inventory["search"].pop("note")
        self.assert_bad_data("evidence/inventory.json", inventory, "family search", "unknown key 'ntoe'", "'note'")
        messages = load("inputs/slack.json")
        next(m for m in messages if m["id"] == "s1")["txet"] = "extra"
        self.assert_bad_data("inputs/slack.json", messages, "message s1", "unknown key 'txet'", "'text'")

    def test_message_roles(self):
        path = "inputs/slack.json"
        messages = load(path)
        followup = next(m for m in messages if m["id"] == "s4")
        with patch.dict(followup, role="follow-up"):
            self.assert_bad_data(path, messages, "message s4", "invalid role 'follow-up'",
                                 "context", "question", "followup", "reply")
        orphan = dict(followup, id="__unused__", role="folowup")
        self.assert_bad_data(path, messages + [orphan], "message __unused__", "invalid role 'folowup'")
        replies = load("evidence/replies.json")
        expected = build(conflict=True)
        with patch("benchmark.load", side_effect=lambda p: messages + replies if p == path else load(p)):
            self.assertEqual(build(conflict=True), expected)

    def test_unused_questions_and_followups(self):
        path = "inputs/slack.json"
        messages = load(path)
        for role in ("question", "followup"):
            orphan = dict(messages[0], id="__unused__", role=role, thread="__unused__")
            self.assert_bad_data(path, messages + [orphan],
                                 "message __unused__ is not used by any case in inputs/candidates.json; "
                                 "add a candidate (step 3) or remove it")

    def test_missing_inventory_ids_name_each_family(self):
        path = "evidence/inventory.json"
        inventory = load(path)
        inventory["search"]["cases"].remove("motive")
        inventory["numbers"]["cases"].remove("lookup")
        self.assert_bad_data(path, inventory, "missing IDs ['lookup', 'motive']",
                             "lookup belongs in family numbers", "motive belongs in family search")

    def test_missing_thread_names_the_referencing_case(self):
        path = "inputs/slack.json"
        messages = load(path)
        del next(m for m in messages if m["id"] == "n1")["thread"]
        self.assert_bad_data(path, messages, "n1", "lookup", "thread")

    def test_topic_and_scope_choices(self):
        path = "inputs/candidates.json"
        spec = next(s for s in load(path) if s["id"] == "explicit")
        for topic in ("evnt", None, []):
            self.assert_bad_data(path, [dict(spec, topic=topic)], "explicit", "topic",
                                 "blocked", "empty", "event", "why", "number")
        for scope in ("dashboard:A@V1", None, []):
            self.assert_bad_data(path, [dict(spec, scope=scope)], "explicit", "scope", BOARD, "official")

    def test_profile_choices_and_types(self):
        path = "evidence/access.json"
        data = load(path)
        profile = data["profiles"]["explicit"]
        for docs in (None, "A", ["A", "SQL"], [[]]):
            with patch.dict(profile, docs=docs):
                self.assert_bad_data(path, data, "explicit", "docs", "list", "A", "O", "choice", "default", "code")
        for field, bad, allowed in [
            ("complete", "true", ("true", "false")), ("complete", 1, ("true", "false")),
            ("default", "offical", ("official", "none", "unknown")),
            ("scope", "dashboard:A@v2", (BOARD, "official")), ("scope", None, (BOARD, "official")),
        ]:
            with patch.dict(profile, {field: bad}):
                self.assert_bad_data(path, data, "explicit", field, *allowed)
        with patch.dict(data["profiles"], unused=dict(profile, scope="invalid")):
            self.assert_bad_data(path, data, "unused", "scope", BOARD, "official")

    def test_inventory_choices_and_types(self):
        path = "evidence/inventory.json"
        data = load(path)
        group = data["search"]
        with patch.dict(group, split="test"):
            self.assert_bad_data(path, data, "search", "split", "dev", "holdout")
        with patch.dict(group, cases="explicit"):
            self.assert_bad_data(path, data, "search", "cases", "list")
        keys = ("generation", "retrieval", "history", "memory")
        for audit in (None, list(keys), {"generation": "clear"}, dict(group["audit"], extra="unknown")):
            with patch.dict(group, audit=audit):
                self.assert_bad_data(path, data, "search", "audit", *keys)
        for key in keys:
            with patch.dict(group["audit"], {key: "clean"}):
                self.assert_bad_data(path, data, "search", "audit", key, "clear", "exposed", "unknown")

    def test_unknown_rubric_key(self):
        path = "evidence/rubrics.json"
        data = load(path)
        data["explicit"]["notes"] = "extra"
        self.assert_bad_data(path, data, "case explicit", "unknown key 'notes'")

    def test_rubric_answer_lists(self):
        path = "evidence/rubrics.json"
        data = load(path)
        for field in ("pass", "fail"):
            with patch.dict(data["explicit"], {field: "answer"}):
                self.assert_bad_data(path, data, "explicit", field, "list")

    def test_malformed_json_names_input_file(self):
        for path in sorted(demo.SNAPSHOT | validation.PREDICTIONS):
            if not path.endswith(".json"):
                continue
            with self.subTest(path=path), patch("validation.read", side_effect=lambda p: "{" if p == path else read(p)):
                self.assert_cli_error(demo, ["--check"], path, "not valid JSON")
                self.assert_cli_error(adjudicate, ["--stdin"], path, "not valid JSON")

    def test_duplicate_json_fields(self):
        for path, key, value in [
            ("inputs/candidates.json", "text", "overwritten"),
            ("inputs/slack.json", "text", "overwritten"),
            ("evidence/access.json", "default", "unknown"),
            ("evidence/classification.json", "lookup", "excluded"),
        ]:
            field = json.dumps(key) + ":"
            raw = json.dumps(load(path)).replace(field, field + json.dumps(value) + "," + field, 1)
            with self.subTest(path=path), patch("validation.read", side_effect=lambda p: raw if p == path else read(p)):
                for module, args in [(demo, ["--check"]), (adjudicate, ["--stdin"])]:
                    self.assert_cli_error(module, args, f"{path}: duplicate field {key!r}")
        with patch("sys.stdin", io.StringIO('{"claims": [], "claims": ["A.out"]}')):
            self.assert_cli_error(adjudicate, ["--stdin"], "stdin: duplicate field 'claims'")

    def test_stdin_diagnostics(self):
        item = {"case": "explicit", "confirmed": True, "claims": ["A.out"]}
        ids = [s["id"] for s in load("inputs/candidates.json")] + ["probe", "probe_why"]
        for payload, details in [
            ("{", ["stdin is not valid JSON:"]),
            (json.dumps(dict(item, case="nosuch")), ["nosuch", *ids]),
            (json.dumps(dict(item, claims=[" A.out"])), ["whitespace"]),
            (json.dumps(dict(item, claims=["A.out", "extra\t"])), ["whitespace"]),
        ]:
            with self.subTest(payload=payload), patch("sys.stdin", io.StringIO(payload)):
                self.assert_cli_error(adjudicate, ["--stdin"], *details)

    def test_classification_route_choices(self):
        path = "evidence/classification.json"
        routes = load(path)
        for value in ("Scorable", "scoreable"):
            routes["literal"] = value
            self.assert_bad_data(path, routes, "case literal", f"invalid route {value!r}",
                                 "scorable", "knowledge_source_gap", "pending", "excluded")

    def test_example_verdict_choices(self):
        path = "evidence/examples.json"
        rows = load(path)
        row = next(r for r in rows if r[3] == "FAIL")
        for value in ("Fail", "FALSE"):
            row[3] = value
            self.assert_bad_data(path, rows, row[0], row[1], f"invalid verdict {value!r}", "PASS", "FAIL", "REVIEW")

    def test_family_and_route_diagnostics(self):
        inventory = load("evidence/inventory.json")
        del inventory["search"]
        self.assert_bad_data("evidence/inventory.json", inventory, "explicit", "search", "thread", "from",
                             "split", "cases", "audit", "note", "generation", "retrieval", "history", "memory")
        routes = load("evidence/classification.json")
        routes["explicit"] = PENDING
        self.assert_bad_data("evidence/classification.json", routes, "explicit", "expected pending",
                             "actual scorable (The scope is explicit)", "inputs/candidates.json")
        access = load("evidence/access.json")
        access["profiles"]["literal"]["docs"] = ["A"]
        self.assert_bad_data("evidence/access.json", access, "evidence/classification.json", "literal",
                             "expected scorable, actual pending (Obtain visible evidence for the requested scope)")

    def test_rubric_claims_and_verdicts(self):
        path = "evidence/rubrics.json"
        data = load(path)
        rubric = data["explicit"]
        good, bad = rubric["pass"][0], rubric["fail"][0][0]
        claims = rubric["claims"]
        for answer, wrong, expected in [(good, ["A.in"], "expected PASS, got FAIL"),
                                        (bad, ["A.out"], "expected FAIL, got PASS")]:
            with patch.dict(claims, {answer: wrong}):
                self.assert_bad_data(path, data, "explicit", answer, expected)
        with patch.dict(claims, {"extra answer": ["A.out"]}):
            self.assert_bad_data(path, data, "explicit", "extra answer", "remove")
        del claims[good]
        self.assert_bad_data(path, data, "explicit", good, "add claims")

    def test_example_coverage(self):
        path = "evidence/examples.json"
        rows = load(path)
        good = next(row for row in rows if row[0] == "explicit" and row[3] == "PASS")
        rest = [row for row in rows if row[0] != "explicit"]
        self.assert_bad_data(path, rest, "explicit", "2 distinct PASS", "[]")
        failures = [row for row in rows if row[0] == "explicit" and row[3] == "FAIL"]
        self.assert_bad_data(path, rest + failures + [good, good], "explicit", "2 distinct PASS", good[1])
        self.assert_bad_data(path, [row for row in rows if row not in failures], "explicit", "1 FAIL answer")
        self.assert_bad_data(path, rows + [["explicit", "wrong answer", ["A.in"], "PASS"]],
                             "explicit", "wrong answer", "expected PASS, got FAIL")

    def test_replay_hint(self):
        saved = load("results.json")
        saved["cases"] = [c for c in saved["cases"] if c["case_id"] != "explicit"]
        for path in ("report.md", "results.json"):
            with patch("demo.read", side_effect=lambda name: "stale" if name == path else read(name)), patch(
                "validation.load", side_effect=lambda name: saved if name == "results.json" else load(name)
            ):
                for module, args in [(demo, ["--check"]), (adjudicate, ["--stdin"])]:
                    with self.subTest(path=path, entry=module.__name__):
                        self.assert_cli_error(module, args, f"Replay mismatch for {path}", "explicit",
                                              "python3 -B -S demo.py", "regenerate report.md and results.json")

    def test_rehash_only_changed_snapshot_entries(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "copy"
            shutil.copytree(validation.ROOT, root)
            prediction = root / "evidence/prediction.sha256"
            original = prediction.read_bytes(), prediction.stat().st_mtime_ns
            snapshot = root / "evidence/snapshot.sha256"
            before = snapshot.read_text().splitlines()
            changed = ["evidence/examples.json", "inputs/candidates.json"]
            with (root / "evidence/examples.json").open("a") as stream:
                stream.write("\n")
            specs = load("inputs/candidates.json")
            specs.append(dict(specs[0], id="new_question"))
            (root / "inputs/candidates.json").write_text(json.dumps(specs))
            cmd = [sys.executable, "-B", "-S"]
            for args in (["demo.py", "--check"], ["adjudicate.py"]):
                proc = subprocess.run(cmd + args, cwd=root, text=True, capture_output=True)
                self.assertEqual(proc.returncode, 2)
                self.assertEqual(len(proc.stderr.splitlines()), 1)
                self.assertIn("error: Snapshot mismatch for evidence/examples.json", proc.stderr)
                self.assertIn("new_question", proc.stderr)
                self.assertEqual(proc.stderr.strip().partition("Review the changes and run ")[2],
                                 "python3 -B -S demo.py --rehash")
            out = subprocess.check_output(cmd + ["demo.py", "--rehash"], cwd=root, text=True)
            self.assertIn(", ".join(changed), out)
            after = snapshot.read_text().splitlines()
            self.assertEqual([line.split("  ")[1] for line in after if line not in before], changed)
            self.assertEqual((prediction.read_bytes(), prediction.stat().st_mtime_ns), original)
            with patch("validation.ROOT", root):
                validation.verify_manifest("evidence/snapshot.sha256", demo.SNAPSHOT)


if __name__ == "__main__":
    unittest.main()
