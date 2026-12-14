import json
import subprocess
import sys
import unittest

from adjudicate import FAIL, PASS, REVIEW, evaluate, history
from benchmark import BOARD, SCORE
from demo import run
from validation import ROOT, compare_members, execute, load, read


def probe(raw, claims, why=False, scope=BOARD):
    return {"case": "probe_why" if why else "probe", "scope": scope,
            "history": raw, "claims": claims, "confirmed": True}


def cli(stdin):
    return subprocess.run([sys.executable, "-B", "-S", str(ROOT / "adjudicate.py"), "--stdin"],
                          text=True, input=stdin, capture_output=True)


class AdjudicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = run()
        cls.cases = cls.data["cases"]
        cls.records = load("inputs/records.json")

    def decide(self, item):
        return evaluate(item, self.cases, self.records)["decision"]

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
        self.assertEqual(len(set(paths)), 1)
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
                            ("literal", ["open_hit", "no_open"])]:
            with self.subTest(case=cid, claims=claims):
                self.assertEqual(self.decide({"case": cid, "claims": claims, "confirmed": True}), FAIL)

    def test_untrusted_or_incomplete_annotation(self):
        item = {"case": "literal", "confirmed": True, "claims": ["open_hit"]}
        self.assertEqual(self.decide(dict(item, claims=["open_hit and preview_hit"])), REVIEW)
        self.assertEqual(self.decide(dict(item, claims=[])), FAIL)
        for bad in (dict(item, confirmed=False), dict(item, claims="open_hit"),
                    dict(item, history=[]), probe(["typo"], ["A.in"])):
            with self.assertRaises(ValueError):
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
