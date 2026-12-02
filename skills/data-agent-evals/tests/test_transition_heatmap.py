import json
import os
import unittest

import _helpers as h
import transition_heatmap as th

# Hand tally. Traces (from_state -> in_state):
#   A -> B  x3 ; A -> C  x1 ; B -> C  x2 ; one clean trace (in_state null, skipped)
# Matrix with states A,B,C (rows = from, columns = in):
#        A  B  C | total
#   A    0  3  1 |  4
#   B    0  0  2 |  2
#   C    0  0  0 |  0
#  total 0  3  3 |  6
TRACES = (
    [{"from_state": "A", "in_state": "B"}] * 3
    + [{"from_state": "A", "in_state": "C"}]
    + [{"from_state": "B", "in_state": "C"}] * 2
    + [{"from_state": "A", "in_state": None}]
)


class Matrix(unittest.TestCase):
    def test_counts_rows_are_from_columns_are_in(self):
        counts, skipped = th.build_matrix(TRACES)
        self.assertEqual(counts[("A", "B")], 3)
        self.assertEqual(counts[("A", "C")], 1)
        self.assertEqual(counts[("B", "C")], 2)
        self.assertEqual(counts.get(("B", "A"), 0), 0)  # axes are not interchangeable
        self.assertEqual(skipped, 1)

    def test_markdown_rows_and_totals(self):
        counts, skipped = th.build_matrix(TRACES)
        rows, cols = th.order_states(counts, ["A", "B", "C"])
        md = th.render_md(counts, rows, cols, th.hotspots(counts, 2), skipped)
        self.assertIn("| A | 0 | 3 | 1 | 4 |", md)
        self.assertIn("| B | 0 | 0 | 2 | 2 |", md)
        self.assertIn("| C | 0 | 0 | 0 | 0 |", md)
        self.assertIn("| total | 0 | 3 | 3 | 6 |", md)
        self.assertIn("skipped (no failure transition): 1", md)

    def test_state_order_follows_states_then_alphabetical_rest(self):
        counts, _ = th.build_matrix(TRACES)
        rows, cols = th.order_states(counts, ["C", "A"])
        self.assertEqual(rows, ["C", "A", "B"])
        self.assertEqual(cols, ["C", "A", "B"])

    def test_hotspots_ranked_with_shares(self):
        counts, _ = th.build_matrix(TRACES)
        spots = th.hotspots(counts, 2)
        self.assertEqual([(s["from_state"], s["in_state"], s["count"]) for s in spots],
                         [("A", "B", 3), ("B", "C", 2)])
        self.assertAlmostEqual(spots[0]["share"], 0.5)        # 3 / 6
        self.assertAlmostEqual(spots[1]["share"], 2 / 6)

    def test_hotspot_ties_break_alphabetically(self):
        counts, _ = th.build_matrix([{"from_state": "B", "in_state": "A"},
                                     {"from_state": "A", "in_state": "B"}])
        self.assertEqual([(s["from_state"], s["in_state"]) for s in th.hotspots(counts, 2)],
                         [("A", "B"), ("B", "A")])

    def test_custom_field_names(self):
        counts, _ = th.build_matrix([{"last_ok": "x", "first_bad": "y"}], "last_ok", "first_bad")
        self.assertEqual(counts[("x", "y")], 1)


class Cli(unittest.TestCase):
    def test_cli_markdown_and_csv(self):
        d = h.tmpdir(self)
        path = h.write(d, "t.jsonl", "\n".join(json.dumps(r) for r in TRACES) + "\n")
        out_csv = os.path.join(d, "m.csv")
        code, out, _ = h.run_cli("transition_heatmap.py", "--traces", path,
                                 "--states", "A,B,C", "--csv", out_csv, "--top", "1")
        self.assertEqual(code, 0)
        self.assertIn("| A | 0 | 3 | 1 | 4 |", out)
        with open(out_csv, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        self.assertEqual(lines, ["from_state\\in_state,A,B,C", "A,0,3,1", "B,0,0,2", "C,0,0,0"])

    def test_cli_no_failures_exit_2(self):
        d = h.tmpdir(self)
        path = h.write(d, "t.jsonl", json.dumps({"from_state": "A", "in_state": None}) + "\n")
        code, _, err = h.run_cli("transition_heatmap.py", "--traces", path)
        self.assertEqual(code, 2)
        self.assertIn("refused", err)


if __name__ == "__main__":
    unittest.main()
