import json
import unittest
from pathlib import Path

import _helpers as h
import success_rate as sr


def pairs(tp, fn, tn, fp):
    """Build (human, judge) pairs: tp human-Pass judged Pass, fn human-Pass judged Fail,
    tn human-Fail judged Fail, fp human-Fail judged Pass."""
    return [(1, 1)] * tp + [(1, 0)] * fn + [(0, 0)] * tn + [(0, 1)] * fp


def unlabeled(passes, total):
    return [1] * passes + [0] * (total - passes)


class RoganGladenKnownAnswers(unittest.TestCase):
    def test_failure_ci_complements_reversed_pass_ci(self):
        r = sr.estimate(pairs(45, 5, 44, 6), unlabeled(70, 100), B=200, seed=5)
        self.assertIn("pass_rate_ci", r)
        lower, upper = r["pass_rate_ci"]
        self.assertLess(lower, upper)
        self.assertEqual([lower, upper], [r["ci_lower"], r["ci_upper"]])
        self.assertEqual(r["failure_rate_ci"], [1 - upper, 1 - lower])

    def test_default_ci_uses_2_5_and_97_5_percentiles(self):
        # Independent reference: 200 seeded pair draws, exact rational corrections.
        # The inclusive percentiles interpolate ranks 4.975 and 194.025 (zero-based).
        r = sr.estimate(pairs(45, 5, 44, 6), unlabeled(70, 100), B=200, seed=5)
        self.assertAlmostEqual(r["ci_lower"], 8058267 / 12204800)
        self.assertAlmostEqual(r["ci_upper"], 84055719 / 99214000)

    def test_bootstrap_skips_denominator_of_four_hundredths(self):
        # Draws at seed 3 have denominators 11/63 and 1/25, respectively.
        r = sr.estimate(pairs(8, 2, 7, 13), unlabeled(2, 3), B=2, seed=3)
        self.assertEqual(r["B_used"], 1)

    def test_tpr09_tnr08_pobs07(self):
        # 10 human Pass: 9 judged Pass -> TPR = 0.9
        # 10 human Fail: 8 judged Fail -> TNR = 0.8 ; p_obs = 7/10 = 0.7
        # theta = (0.7 + 0.8 - 1) / (0.9 + 0.8 - 1) = 0.5 / 0.7 = 5/7 = 0.714285...
        r = sr.estimate(pairs(9, 1, 8, 2), unlabeled(7, 10), B=500, seed=1)
        self.assertAlmostEqual(r["tpr"], 0.9)
        self.assertAlmostEqual(r["tnr"], 0.8)
        self.assertAlmostEqual(r["p_obs"], 0.7)
        self.assertAlmostEqual(r["denominator"], 0.7)
        self.assertAlmostEqual(r["theta_hat"], 5 / 7)

    def test_tpr08_tnr08_pobs07(self):
        # TPR = 8/10, TNR = 8/10, p_obs = 0.7 -> theta = 0.5 / 0.6 = 0.8333...
        r = sr.estimate(pairs(8, 2, 8, 2), unlabeled(7, 10), B=500, seed=1)
        self.assertAlmostEqual(r["theta_hat"], 0.8333333333333334)

    def test_tpr_and_tnr_are_not_interchangeable(self):
        # Asymmetric judge: TPR = 1.0, TNR = 0.5, p_obs = 0.75.
        # theta = (0.75 + 0.5 - 1) / (1.0 + 0.5 - 1) = 0.25 / 0.5 = 0.5
        # (swapping TPR and TNR would give (0.75 + 1.0 - 1) / 0.5 = 1.5 -> clipped 1.0)
        r = sr.estimate(pairs(10, 0, 5, 5), unlabeled(3, 4), B=200, seed=1)
        self.assertAlmostEqual(r["tpr"], 1.0)
        self.assertAlmostEqual(r["tnr"], 0.5)
        self.assertAlmostEqual(r["theta_hat"], 0.5)

    def test_clipped_above_one(self):
        # TPR 0.9, TNR 0.8, p_obs = 1.0: raw theta = 0.8 / 0.7 = 1.142857 -> 1.0
        r = sr.estimate(pairs(9, 1, 8, 2), unlabeled(10, 10), B=300, seed=1)
        self.assertEqual(r["theta_hat"], 1.0)
        self.assertLessEqual(r["ci_upper"], 1.0)

    def test_clipped_below_zero(self):
        # TPR 0.9, TNR 0.8, p_obs = 0.0: raw theta = (0 - 0.2) / 0.7 = -0.2857 -> 0.0
        r = sr.estimate(pairs(9, 1, 8, 2), unlabeled(0, 10), B=300, seed=1)
        self.assertEqual(r["theta_hat"], 0.0)
        self.assertGreaterEqual(r["ci_lower"], 0.0)

    def test_perfect_judge_collapses_ci_to_pobs(self):
        # TPR = TNR = 1 in every resample that has both classes, so theta* = p_obs = 0.7.
        r = sr.estimate(pairs(10, 0, 10, 0), unlabeled(7, 10), B=400, seed=3)
        self.assertAlmostEqual(r["theta_hat"], 0.7)
        self.assertAlmostEqual(r["ci_lower"], 0.7)
        self.assertAlmostEqual(r["ci_upper"], 0.7)

    def test_degenerate_resamples_are_skipped_and_counted(self):
        # Two test pairs, one Pass one Fail: a resample of size 2 contains both
        # classes with probability 1/2, so about half of B resamples are usable.
        r = sr.estimate([(1, 1), (0, 0)], unlabeled(1, 2), B=2000, seed=0)
        self.assertGreater(r["B_used"], 800)
        self.assertLess(r["B_used"], 1200)

    def test_percentile_linear_interpolation(self):
        self.assertAlmostEqual(sr.percentile([1, 2, 3, 4, 5], 50), 3.0)
        self.assertAlmostEqual(sr.percentile([0, 10], 25), 2.5)
        # k = 3 * 0.975 = 2.925 -> 3 + (4 - 3) * 0.925
        self.assertAlmostEqual(sr.percentile([1, 2, 3, 4], 97.5), 3.925)

    def test_same_seed_same_output_different_seed_differs(self):
        t, u = pairs(18, 7, 17, 8), unlabeled(60, 100)
        a = sr.estimate(t, u, B=600, seed=11)
        b = sr.estimate(t, u, B=600, seed=11)
        c = sr.estimate(t, u, B=600, seed=12)
        self.assertEqual(a, b)
        self.assertNotEqual((a["ci_lower"], a["ci_upper"]), (c["ci_lower"], c["ci_upper"]))

    def test_ci_brackets_point_estimate_for_reasonable_judge(self):
        r = sr.estimate(pairs(45, 5, 44, 6), unlabeled(70, 100), B=2000, seed=5)
        self.assertLessEqual(r["ci_lower"], r["theta_hat"])
        self.assertGreaterEqual(r["ci_upper"], r["theta_hat"])


class Refusals(unittest.TestCase):
    def test_denominator_of_four_hundredths_is_refused(self):
        # Both rates are 13/25. The denominator is 1/25 (0.04).
        with self.assertRaisesRegex(sr.Refusal, "judge too weak"):
            sr.estimate(pairs(13, 12, 13, 12), unlabeled(1, 2), B=100)

    def test_estimate_rejects_invalid_bootstrap_arguments(self):
        for level in (-0.5, float("nan"), float("inf"), 1.0):
            with self.subTest(level=level), self.assertRaisesRegex(sr.Refusal, "--level"):
                sr.estimate(pairs(5, 0, 5, 0), [1, 0], B=20, level=level)
        with self.assertRaisesRegex(sr.Refusal, "--B"):
            sr.estimate(pairs(5, 0, 5, 0), [1, 0], B=0)

    def test_denominator_below_threshold_raises(self):
        # TPR = 0.5, TNR = 0.5 -> denominator 0 < 0.05
        with self.assertRaises(sr.Refusal):
            sr.estimate(pairs(5, 5, 5, 5), unlabeled(5, 10), B=100)

    def test_denominator_just_below_threshold(self):
        # TPR = 13/25 = 0.52, TNR = 12/24 = 0.5 -> denominator 0.02 < 0.05
        with self.assertRaises(sr.Refusal):
            sr.estimate(pairs(13, 12, 12, 12), unlabeled(5, 10), B=100)

    def test_missing_class_raises(self):
        with self.assertRaises(sr.Refusal):
            sr.estimate([(1, 1)] * 5, unlabeled(3, 5), B=100)

    def test_cli_exit_code_2_and_message(self):
        d = h.tmpdir(self)
        test = h.write(d, "test.csv", "human,judge\n" + "Pass,Pass\nPass,Fail\nFail,Pass\nFail,Fail\n" * 5)
        unl = h.write(d, "unl.csv", "judge\nPass\nFail\nPass\n")
        code, out, err = h.run_cli("success_rate.py", "--test", test, "--unlabeled", unl, "--B", "100")
        self.assertEqual(code, 2)
        self.assertIn("refused", err)
        self.assertEqual(out, "")

    def test_cli_bad_label_exit_2(self):
        d = h.tmpdir(self)
        test = h.write(d, "test.csv", "human,judge\nmaybe,Pass\nPass,Pass\n")
        unl = h.write(d, "unl.csv", "judge\nPass\n")
        code, _, err = h.run_cli("success_rate.py", "--test", test, "--unlabeled", unl)
        self.assertEqual(code, 2)
        self.assertIn("maybe", err)


class Cli(unittest.TestCase):
    def run_estimate(self, test_pairs, verdicts, *flags):
        directory = h.tmpdir(self)
        test = h.write(directory, "test.csv", "human,judge\n" +
                       "".join(f"{human},{judge}\n" for human, judge in test_pairs))
        prod = h.write(directory, "prod.csv", "judge\n" + "".join(f"{v}\n" for v in verdicts))
        return h.run_cli("success_rate.py", "--test", test, "--unlabeled", prod, *flags)

    def test_perfect_judge_labels_both_rates_in_json(self):
        code, out, err = self.run_estimate(pairs(5, 0, 5, 0), unlabeled(9, 10), "--B", "50")
        self.assertEqual(code, 0, err)
        data = json.loads(out)
        self.assertIn("pass_rate", data)
        self.assertAlmostEqual(data["pass_rate"], 0.90)
        self.assertAlmostEqual(data["failure_rate"], 0.10)
        self.assertEqual(data["theta_hat"], data["pass_rate"])
        self.assertEqual(data["pass_rate_ci"], [data["pass_rate"], data["pass_rate"]])
        self.assertEqual(data["failure_rate_ci"], [data["failure_rate"], data["failure_rate"]])

    def test_markdown_labels_both_rates_and_intervals(self):
        code, out, err = self.run_estimate(pairs(5, 0, 5, 0), unlabeled(9, 10),
                                           "--B", "50", "--level", "0.9", "--format", "md")
        self.assertEqual(code, 0, err)
        self.assertIn("90% CI", out)
        self.assertIn("| pass rate | 0.9000 | [0.9000, 0.9000] |", out)
        self.assertIn("| failure rate | 0.1000 | [0.1000, 0.1000] |", out)

    def test_original_denominator_at_exact_cutoff_is_usable(self):
        code, out, err = self.run_estimate(pairs(7, 3, 7, 13), unlabeled(2, 3), "--B", "100")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["denominator"], 0.05)

    def test_bootstrap_denominator_at_exact_cutoff_is_usable(self):
        # At seed 113 the only draw has TP=7, FN=3, TN=7, FP=13.
        code, out, err = self.run_estimate(pairs(8, 2, 7, 13), unlabeled(2, 3),
                                           "--B", "1", "--seed", "113")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["B_used"], 1)

    def test_invalid_levels_are_rejected_before_input_is_read(self):
        missing = str(Path(h.tmpdir(self)) / "missing.csv")
        for level in ("nan", "-0.5", "inf"):
            with self.subTest(level=level):
                code, out, err = h.run_cli("success_rate.py", "--test", missing, "--unlabeled", missing,
                                           "--level", level)
                self.assertEqual(code, 2)
                self.assertIn("--level must be strictly between 0 and 1", err)
                self.assertEqual(out, "")

    def test_invalid_input_exits_two_for_either_csv(self):
        directory = Path(h.tmpdir(self))
        test, prod = directory / "test.csv", directory / "prod.csv"
        valid_test = b"human,judge,trace\n1,1,t1\n0,0,t2\n"
        valid_prod = b"judge,trace\n1,t1\n0,t2\n"
        for path, labels, header in [(test, b"1,1", b"human,judge,judge"),
                                     (prod, b"1", b"judge,judge")]:
            for suffix, reason in [(b",\xff\n", "utf-8"),
                                   (b',"unclosed\n', "unexpected end of data"),
                                   (b",t3,extra\n", "field count"),
                                   (b"\n", "field count"),
                                   (None, "duplicate")]:
                with self.subTest(path=path.name, reason=reason, suffix=suffix):
                    test.write_bytes(valid_test)
                    prod.write_bytes(valid_prod)
                    if suffix is None:
                        path.write_bytes(header + b"\n" + labels + b",1\n")
                    else:
                        with path.open("ab") as fh:
                            fh.write(labels + suffix)
                    code, out, err = h.run_cli("success_rate.py", "--test", str(test),
                                               "--unlabeled", str(prod), "--B", "20")
                    self.assertEqual(code, 2, err)
                    self.assertEqual(out, "")
                    self.assertIn("input error:", err)
                    self.assertIn(str(path), err)
                    self.assertIn(reason, err.lower())
                    self.assertNotIn("Traceback", err)

    def test_cli_json_output_matches_hand_value(self):
        d = h.tmpdir(self)
        rows = ["Pass,Pass"] * 9 + ["Pass,Fail"] + ["Fail,Fail"] * 8 + ["Fail,Pass"] * 2
        test = h.write(d, "test.csv", "human,judge\n" + "\n".join(rows) + "\n")
        unl = h.write(d, "unl.csv", "judge\n" + "\n".join(["1"] * 7 + ["0"] * 3) + "\n")
        code, out, _ = h.run_cli("success_rate.py", "--test", test, "--unlabeled", unl,
                                 "--B", "300", "--seed", "4")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertAlmostEqual(data["theta_hat"], 5 / 7)
        self.assertEqual(data["B"], 300)
        self.assertEqual(data["seed"], 4)
        self.assertEqual((data["n_test"], data["n_unlabeled"]), (20, 10))


if __name__ == "__main__":
    unittest.main()
