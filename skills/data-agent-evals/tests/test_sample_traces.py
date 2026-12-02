import json
import unittest

import _helpers as h
import sample_traces as st


def make_records():
    """20 traces. ids 0-9 failed (score 0.99). ids 10-19 not failed with pass-rate
    scores: 10 -> 0.50, 11 -> 0.51, 12 -> 0.49, 13 -> 0.55, 14 -> 0.45, rest 0.01/0.99."""
    scores = {10: 0.50, 11: 0.51, 12: 0.49, 13: 0.55, 14: 0.45,
              15: 0.01, 16: 0.99, 17: 0.01, 18: 0.99, 19: 0.01}
    recs = [{"id": i, "failed": True, "score": 0.99} for i in range(10)]
    recs += [{"id": i, "failed": False, "score": scores[i]} for i in range(10, 20)]
    return recs


MIX = [0.5, 0.3, 0.2]


class Quotas(unittest.TestCase):
    def test_exact_split(self):
        self.assertEqual(st.quotas(10, MIX), [5, 3, 2])

    def test_largest_remainder(self):
        # n = 7: exact 3.5 / 2.1 / 1.4 -> floors 3,2,1 (sum 6); the extra seat goes to
        # the largest remainder 0.5 (failure) -> [4, 2, 1]
        self.assertEqual(st.quotas(7, MIX), [4, 2, 1])

    def test_single_seat_goes_to_failure(self):
        self.assertEqual(st.quotas(1, MIX), [1, 0, 0])

    def test_quotas_always_sum_to_n(self):
        for n in range(0, 40):
            self.assertEqual(sum(st.quotas(n, MIX)), n)


class Sampling(unittest.TestCase):
    def test_mix_5_3_2_pass_rate_mode(self):
        sel, rep = st.sample(make_records(), 10, MIX, seed=7, fail_field="failed",
                             score_field="score", score_kind="pass-rate")
        by = {}
        for r in sel:
            by.setdefault(r["_bucket"], []).append(r["id"])
        self.assertEqual({k: len(v) for k, v in by.items()},
                         {"failure": 5, "uncertainty": 3, "random": 2})
        self.assertTrue(all(i < 10 for i in by["failure"]))  # all drawn from failed traces
        # |score - 0.5| : id10 = 0, id11 = 0.01, id12 = 0.01, id13 = 0.05 -> {10, 11, 12}
        self.assertEqual(sorted(by["uncertainty"]), [10, 11, 12])
        self.assertEqual(len({r["id"] for r in sel}), 10)  # no trace twice
        self.assertEqual(rep["buckets"]["failure"], {"requested": 5, "actual": 5})
        self.assertEqual(rep["buckets"]["random"]["backfilled"], 0)

    def test_uncertainty_kind_takes_highest_scores(self):
        recs = [{"id": i, "failed": i < 4, "score": 0.0} for i in range(20)]
        for i, s in {10: 0.9, 11: 0.8, 12: 0.7, 13: 0.1}.items():
            recs[i]["score"] = s
        sel, _ = st.sample(recs, 10, MIX, seed=1, fail_field="failed", score_field="score")
        unc = sorted(r["id"] for r in sel if r["_bucket"] == "uncertainty")
        self.assertEqual(unc, [10, 11, 12])

    def test_shortfall_is_backfilled_and_reported(self):
        recs = [{"id": i, "failed": i < 2, "score": float(i)} for i in range(20)]
        sel, rep = st.sample(recs, 10, MIX, seed=2, fail_field="failed", score_field="score")
        # only 2 failed traces exist: failure actual 2 (requested 5), 3 backfilled into random
        self.assertEqual(rep["buckets"]["failure"], {"requested": 5, "actual": 2})
        self.assertEqual(rep["buckets"]["uncertainty"], {"requested": 3, "actual": 3})
        self.assertEqual(rep["buckets"]["random"],
                         {"requested": 2, "actual": 5, "backfilled": 3})
        self.assertEqual(len(sel), 10)

    def test_n_larger_than_pool_returns_pool(self):
        sel, rep = st.sample(make_records()[:6], 50, MIX, seed=0, fail_field="failed",
                             score_field="score")
        self.assertEqual(len(sel), 6)
        self.assertEqual(rep["n_returned"], 6)

    def test_duplicates_dropped_first(self):
        recs = make_records() + make_records()[:5]
        sel, rep = st.sample(recs, 20, MIX, seed=0, fail_field="failed", score_field="score",
                             id_field="id")
        self.assertEqual(rep["duplicates_dropped"], 5)
        self.assertEqual(len({r["id"] for r in sel}), len(sel))

    def test_deterministic_for_seed(self):
        recs = [{"id": i, "failed": i % 3 == 0, "score": (i * 37 % 100) / 100} for i in range(200)]
        a, _ = st.sample(recs, 20, MIX, seed=5, fail_field="failed", score_field="score")
        b, _ = st.sample(recs, 20, MIX, seed=5, fail_field="failed", score_field="score")
        c, _ = st.sample(recs, 20, MIX, seed=6, fail_field="failed", score_field="score")
        self.assertEqual(a, b)
        self.assertNotEqual([r["id"] for r in a], [r["id"] for r in c])

    def test_input_records_not_mutated(self):
        recs = make_records()
        st.sample(recs, 10, MIX, seed=0, fail_field="failed", score_field="score")
        self.assertTrue(all("_bucket" not in r for r in recs))


class Cli(unittest.TestCase):
    def test_cli_stdout_jsonl_and_stderr_report(self):
        d = h.tmpdir(self)
        path = h.write(d, "t.jsonl", "\n".join(json.dumps(r) for r in make_records()) + "\n")
        code, out, err = h.run_cli("sample_traces.py", "--traces", path, "-n", "10",
                                   "--seed", "7", "--score-kind", "pass-rate")
        self.assertEqual(code, 0)
        rows = [json.loads(line) for line in out.splitlines()]
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(1 for r in rows if r["_bucket"] == "failure"), 5)
        self.assertIn("| failure | 5 | 5 |", err)

    def test_cli_bad_mix(self):
        d = h.tmpdir(self)
        path = h.write(d, "t.jsonl", json.dumps({"id": 1}) + "\n")
        code, _, err = h.run_cli("sample_traces.py", "--traces", path, "-n", "1", "--mix", "1,2")
        self.assertEqual(code, 2)
        self.assertIn("--mix", err)


if __name__ == "__main__":
    unittest.main()
