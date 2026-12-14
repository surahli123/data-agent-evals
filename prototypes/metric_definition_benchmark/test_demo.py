import sqlite3
import unittest
from copy import deepcopy
from unittest.mock import patch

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
        context, question, followup, lookup = load("inputs/slack.json")
        reply, = load("evidence/replies.json")
        originals = [c for c in self.cases if c["first"] == "s2" and c["source"] == "首问"]
        self.assertEqual(len(originals), 7)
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
        # 仅为单元测试构造两个虚拟留出成员，验证过滤器不会恒返空集。
        group = {"dummy": {"audit": dict.fromkeys(["generation","retrieval","history","memory"], "clear")}}
        members = [{"case_id": str(i), "family_id": "dummy", "state": state, "split": "holdout"}
                   for i, state in enumerate((SCORE, SCORE, GAP, PENDING, OUT))]
        self.assertEqual(main_ids(members, group), ["0", "1"])
        for key in group["dummy"]["audit"]:
            for status in ("unknown", "exposed"):
                changed = deepcopy(group)
                changed["dummy"]["audit"][key] = status
                self.assertEqual(main_ids(members, changed), [])
        self.assertEqual(main_ids(self.cases, self.inventory), [])

    def test_replacing_candidate_with_duplicate_despite_same_total(self):
        self.cases[0] = self.cases[1]
        with self.assertRaisesRegex(ValueError, "候选清单"):
            audit(self.cases, self.inventory, counts_for(self.cases), [], load("evidence/classification.json"))

    def test_rejection_inventory_and_zero_holdout(self):
        result = demo.run()
        self.assertEqual(result["counts"], {SCORE: 8, GAP: 1, PENDING: 3, OUT: 1})
        self.assertEqual(result["main_ids"], [])
        self.assertIn("主通过率未评估", demo.render(result))
        self.assertEqual([check for name, change, check in result["controls"]],
                         ["成员不符"] * 4 + ["非可评分题进入主分母 gap", "证据分流不符 unknown",
                                            "同组跨划分或改组", "四类总数不守恒"])


if __name__ == "__main__":
    unittest.main()
