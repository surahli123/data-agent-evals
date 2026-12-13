import csv
import json
import unittest
from pathlib import Path

import _helpers as h
import kappa


def csv_text(rows, header="a,b"):
    return header + "\n" + "\n".join(rows) + "\n"


class KappaKnownAnswers(unittest.TestCase):
    def test_2x2_table_worked_by_hand(self):
        # Table (rater A rows, rater B columns), n = 50:
        #            B=Pass  B=Fail
        #   A=Pass     20       5      -> A passes 25
        #   A=Fail     10      15      -> A fails 25
        # B passes 30, B fails 20.
        # p_o = (20 + 15) / 50 = 0.7
        # p_e = (25/50)(30/50) + (25/50)(20/50) = 0.30 + 0.20 = 0.5
        # kappa = (0.7 - 0.5) / (1 - 0.5) = 0.4
        pairs = ([("P", "P")] * 20 + [("P", "F")] * 5 + [("F", "P")] * 10 + [("F", "F")] * 15)
        r = kappa.cohen_kappa(pairs)
        self.assertAlmostEqual(r["percent_agreement"], 0.7)
        self.assertAlmostEqual(r["p_chance"], 0.5)
        self.assertAlmostEqual(r["kappa"], 0.4)

    def test_three_categories_by_hand(self):
        # a: x x y y z z ; b: x y y y z x -> agree on rows 1,3,4,5 = 4/6
        # a marginals 1/3 each; b marginals x 2/6, y 3/6, z 1/6
        # p_e = 1/3 * (1/3 + 1/2 + 1/6) = 1/3 ; kappa = (2/3 - 1/3) / (2/3) = 0.5
        pairs = list(zip("xxyyzz", "xyyyzx"))
        self.assertAlmostEqual(kappa.cohen_kappa(pairs)["kappa"], 0.5)

    def test_systematic_disagreement_is_minus_one(self):
        # a: P P F F ; b: F F P P -> p_o = 0, p_e = 0.5 -> kappa = -0.5 / 0.5 = -1
        pairs = list(zip("PPFF", "FFPP"))
        self.assertAlmostEqual(kappa.cohen_kappa(pairs)["kappa"], -1.0)

    def test_degenerate_pe_equals_one(self):
        # Both raters say Pass on every row: p_o = 1, p_e = 1, kappa is 0/0 -> null, no crash.
        r = kappa.cohen_kappa([("P", "P")] * 8)
        self.assertEqual(r["percent_agreement"], 1.0)
        self.assertEqual(r["p_chance"], 1.0)
        self.assertIsNone(r["kappa"])
        self.assertIn("p_e = 1", r["note"])

    def test_empty_input(self):
        self.assertIsNone(kappa.cohen_kappa([])["kappa"])


class KappaCli(unittest.TestCase):
    def test_per_criterion_not_pooled(self):
        d = h.tmpdir(self)
        # criterion X: 5 Pass/5 Fail, raters identical -> p_o 1, p_e 0.5, kappa 1.0
        # criterion Y: the 2x2 table above (kappa 0.4)
        rows = []
        rows += ["X,P,P"] * 5 + ["X,F,F"] * 5
        rows += ["Y,P,P"] * 20 + ["Y,P,F"] * 5 + ["Y,F,P"] * 10 + ["Y,F,F"] * 15
        path = h.write(d, "l.csv", csv_text(rows, "criterion,a,b"))
        code, out, _ = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "b",
                                 "--by", "criterion", "--format", "json")
        self.assertEqual(code, 0)
        data = json.loads(out)["criteria"]
        self.assertEqual(sorted(data), ["X", "Y"])  # no pooled row
        self.assertAlmostEqual(data["X"]["kappa"], 1.0)
        self.assertAlmostEqual(data["Y"]["kappa"], 0.4)

    def test_binary_aliases_depend_only_on_complete_pairs_in_the_criterion(self):
        for extra, skipped in [("other,unrated,", 1), ("x,,unrated", 1), ("other,red,blue", 0)]:
            with self.subTest(extra=extra):
                rows = ["x,Pass,1", "x,Fail,0", extra]
                path = h.write(h.tmpdir(self), "labels.csv", csv_text(rows, "criterion,a,b"))
                code, out, err = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "b",
                                           "--by", "criterion", "--format", "json")
                self.assertEqual(code, 0, err)
                result = json.loads(out)
                self.assertEqual(result["skipped_rows"], skipped)
                self.assertEqual(result["criteria"]["x"]["n"], 2)
                self.assertEqual(result["criteria"]["x"]["kappa"], 1.0)
                self.assertEqual(result["criteria"]["x"]["note"], "")

        for extra, flags in [(["pass,maybe"], ()), ([], ("--no-normalize",))]:
            with self.subTest(extra=extra, flags=flags):
                rows = ["pass,1", "fail,0"] + extra
                path = h.write(h.tmpdir(self), "labels.csv", csv_text(rows))
                code, out, err = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "b",
                                           "--format", "json", *flags)
                self.assertEqual(code, 0, err)
                group = json.loads(out)["criteria"]["(all)"]
                self.assertEqual(group["n"], len(rows))
                self.assertEqual(group["agree"], 0)
                self.assertEqual(bool(group["note"]), bool(extra))

    def test_note_when_a_nonbinary_label_leaves_binary_aliases_distinct(self):
        rows = (["mixed,Pass,1", "mixed,Pass,Pass"] * 12
                + ["mixed,Fail,0", "mixed,Fail,Fail"] * 8 + ["mixed,Pass,unsure"]
                + ["consistent,Pass,Pass"] * 24 + ["consistent,Fail,Fail"] * 16
                + ["consistent,Pass,unsure"])
        path = h.write(h.tmpdir(self), "labels.csv", csv_text(rows, "criterion,a,b"))
        args = ("--csv", path, "--a", "a", "--b", "b", "--by", "criterion")
        note = "Nonbinary labels present. Binary aliases counted separately."
        for fmt in ("json", "csv", "md"):
            with self.subTest(fmt=fmt):
                code, out, err = h.run_cli("kappa.py", *args, "--format", fmt)
                self.assertEqual(code, 0, err)
                if fmt == "md":
                    self.assertIn(f"| mixed | 41 | 0.4878 | 0.2546 | 0.3128 | {note} |", out)
                    self.assertIn("| consistent | 41 | 0.9756 | 0.5092 | 0.9503 |  |", out)
                    continue
                if fmt == "json":
                    groups = json.loads(out)["criteria"]
                else:
                    groups = {r["criterion"]: r for r in csv.DictReader(out.splitlines())}
                self.assertAlmostEqual(float(groups["mixed"]["kappa"]), 0.3128, places=4)
                self.assertEqual(groups["mixed"]["note"], note)
                self.assertEqual(groups["consistent"]["note"], "")

    def test_markdown_and_skipped_rows(self):
        d = h.tmpdir(self)
        path = h.write(d, "l.csv", csv_text(["P,P", "F,F", "P,", ",F"]))
        code, out, _ = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "b")
        self.assertEqual(code, 0)
        self.assertIn("| (all) | 2 | 1.0000 |", out)
        self.assertIn("Rows skipped (empty rater cell): 2", out)

    def test_missing_column_errors(self):
        d = h.tmpdir(self)
        path = h.write(d, "l.csv", csv_text(["P,P"]))
        code, _, err = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "zzz")
        self.assertEqual(code, 2)
        self.assertIn("input error:", err)
        self.assertIn("zzz", err)

    def test_same_rater_column_is_rejected(self):
        path = h.write(h.tmpdir(self), "labels.csv", csv_text(["P,F", "F,P"]))
        code, out, err = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "a")
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("--a and --b must name different rater columns", err)

    def test_empty_criterion_is_rejected_before_skipping_unpaired_rows(self):
        for row in (",P,F", "  ,P,"):
            with self.subTest(row=row):
                path = h.write(h.tmpdir(self), "labels.csv",
                               csv_text(["(empty),P,P", row], "criterion,a,b"))
                code, out, err = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "b",
                                           "--by", "criterion")
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("empty criterion 'criterion' at CSV line 3", err)

    def test_no_paired_rows_in_all_output_formats(self):
        path = h.write(h.tmpdir(self), "labels.csv", csv_text(["P,", ",F"]))
        for fmt in ("md", "csv", "json"):
            with self.subTest(fmt=fmt):
                code, out, err = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "b",
                                           "--format", fmt)
                self.assertEqual(code, 0, err)
                self.assertIn("no paired rows", out)
                if fmt == "json":
                    summary = json.loads(out)
                    self.assertEqual(summary["skipped_rows"], 2)
                    group = summary["criteria"]["(all)"]
                    self.assertIsNone(group["kappa"])
                    self.assertIsNone(group["percent_agreement"])

    def test_unpaired_criterion_is_visible_next_to_paired_criterion(self):
        path = h.write(h.tmpdir(self), "labels.csv",
                       csv_text(["X,P,P", "X,F,F", "Y,P,"], "criterion,a,b"))
        code, out, err = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "b",
                                   "--by", "criterion", "--format", "json")
        self.assertEqual(code, 0, err)
        groups = json.loads(out)["criteria"]
        self.assertIn("Y", groups)
        self.assertEqual(groups["Y"]["note"], "no paired rows")
        self.assertIsNone(groups["Y"]["kappa"])
        self.assertEqual(groups["X"]["kappa"], 1.0)

    def test_header_only_csv_reports_no_paired_rows(self):
        path = h.write(h.tmpdir(self), "labels.csv", "criterion,a,b\n")
        code, out, err = h.run_cli("kappa.py", "--csv", path, "--a", "a", "--b", "b",
                                   "--by", "criterion")
        self.assertEqual(code, 0, err)
        self.assertIn("no paired rows", out)

    def test_invalid_csv_exits_two_without_traceback(self):
        path = Path(h.tmpdir(self)) / "labels.csv"
        cases = [
            (b"a,b\nP,\xff\n", "utf-8"),
            (b'a,b\nP,"unfinished\n', "unexpected end of data"),
            (b"a,b\nP,F,extra\n", "wrong number of fields"),
            (b"a,b\nP\n", "wrong number of fields"),
            (b"a,b,a\nP,F,F\n", "duplicate column"),
        ]
        for data, reason in cases:
            with self.subTest(data=data):
                path.write_bytes(data)
                code, out, err = h.run_cli("kappa.py", "--csv", str(path), "--a", "a", "--b", "b")
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("input error:", err)
                self.assertIn(reason, err.lower())
                self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
