import json
from pathlib import Path
import unittest
from unittest.mock import patch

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
    def test_default_split_credits_book_heuristic(self):
        self.assertIn("50/30/20 is the book's", st.__doc__)
        self.assertIn("heuristic [B10-034]", st.__doc__)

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
    def test_only_initial_random_draw_supports_population_estimate(self):
        # Every trace is unscored and passed, so both targeted quotas need backfill.
        records = [{"id": i} for i in range(20)]
        for mix, baseline in [(MIX, 2), ([1, 0, 0], 0)]:
            with self.subTest(mix=mix):
                selected, report = st.sample(records, 10, mix, 2, "failed", "score")
                eligible = [r for r in selected if r.get("_population_sample")]
                self.assertEqual(eligible, selected[:baseline])
                self.assertTrue(all(r["_bucket"] == "random" for r in eligible))
                self.assertEqual(report["buckets"]["random"]["backfilled"], 10 - baseline)
                md = st.render_report(report)
                self.assertIn("Only the initial random bucket supports a population estimate", md)
                self.assertIn(f"`_population_sample=true`, n={baseline}", md)
                if baseline == 0:
                    self.assertIn("Population estimate unavailable", md)

    def test_report_explains_user_chosen_random_sample_size(self):
        for n, available, random_rows in [(1, 3, 0), (2, 3, 0), (3, 3, 1), (3, 2, 0)]:
            with self.subTest(n=n, available=available):
                selected, report = st.sample(make_records()[:available], n, MIX, 2, "failed", "score")
                self.assertEqual(sum(r["_population_sample"] for r in selected), random_rows)
                md = st.render_report(report)
                self.assertIn(f"`_population_sample=true`, n={random_rows}", md)
                self.assertIn("You decide how many random rows", md)
                self.assertIn("increase `-n` or the random weight in `--mix`", md)
                self.assertIn("default mix, the first random seat is at `-n 3`", md)
                self.assertIn("at least 3 available records", md)
                self.assertIn("smaller batch, use `--mix 0,0,1`", md)

    def test_report_minimum_tracks_the_default_mix(self):
        with patch.object(st, "DEFAULT_MIX", (0.9, 0, 0.1)):
            _, report = st.sample(make_records(), 6, st.DEFAULT_MIX, 2, "failed", "score")
            self.assertIn("first random seat is at `-n 6`", st.render_report(report))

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
    def test_keeps_identical_events_without_id_field(self):
        body = '{"failed":false}\n' * 9 + '{"failed":true}\n'
        path = h.write(h.tmpdir(self), "events.jsonl", body)
        code, out, report = h.run_cli("sample_traces.py", "--traces", path,
                                     "-n", "10", "--mix", "0,0,1")
        self.assertEqual(code, 0, report)
        rows = [json.loads(line) for line in out.splitlines()]
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(r["failed"] for r in rows), 1)
        self.assertTrue(all(r["_population_sample"] for r in rows))
        self.assertIn("kept every input record", report)

    def test_deduplicates_only_records_with_a_stable_id(self):
        records = [{}, {}, {"event": None}, {"event": None}, {"event": ""}, {"event": ""},
                   {"event": 0, "value": "first"}, {"event": 0, "value": "retry"}]
        path = h.write(h.tmpdir(self), "events.jsonl", "\n".join(map(json.dumps, records)))
        code, out, report = h.run_cli("sample_traces.py", "--traces", path, "-n", "8",
                                     "--id-field", "event", "--mix", "0,0,1")
        self.assertEqual(code, 0, report)
        rows = [json.loads(line) for line in out.splitlines()]
        self.assertEqual(len(rows), 7)
        self.assertEqual([r["value"] for r in rows if "value" in r], ["first"])
        self.assertIn("stable event ID field `event`", report)
        self.assertIn("duplicates dropped: 1", report)

    def test_reports_request_and_deduplicated_shortfall(self):
        path = h.write(h.tmpdir(self), "t.jsonl", '{"id":1}\n{"id":1,"score":0.5}\n')
        code, out, report = h.run_cli("sample_traces.py", "--traces", path,
                                     "-n", "50", "--id-field", "id")
        self.assertEqual(code, 0, report)
        self.assertEqual(len(out.splitlines()), 1)
        self.assertIn("Requested 50, available 1", report)
        self.assertIn("returned 1, shortfall 49", report)

    def test_rejects_ids_that_lose_precision_before_deduplication(self):
        path = Path(h.tmpdir(self), "events.jsonl")
        args = ("--traces", str(path), "-n", "2")
        ids = ["1700000000.000000001", "1700000000.000000002"]
        path.write_text('{"run_id":1700000000.000000001,"failed":false}\n'
                        '{"run_id":1700000000.000000002,"failed":true}\n')
        code, out, err = h.run_cli("sample_traces.py", *args, "--id-field", "run_id")
        self.assertEqual(code, 2, err)
        self.assertEqual(out, "")
        self.assertIn("line 1", err)
        self.assertIn("run_id", err)
        self.assertIn("string", err)

        code, out, err = h.run_cli("sample_traces.py", *args)
        self.assertEqual(code, 0, err)
        self.assertEqual(len(out.splitlines()), 2)
        path.write_text('{"run_id":"1700000000.000000001","score":0.1234567890123456789}\n'
                        '{"run_id":"1700000000.000000002","failed":true}\n')
        code, out, err = h.run_cli("sample_traces.py", *args, "--id-field", "run_id")
        self.assertEqual(code, 0, err)
        rows = [json.loads(line) for line in out.splitlines()]
        self.assertCountEqual([r["run_id"] for r in rows], ids)
        self.assertEqual([r["run_id"] for r in rows if r.get("failed")], [ids[1]])

        path.write_text('{"run_id":0.1,"score":1e-999999999999999999999}\n'
                        '{"run_id":{"ts":[1700000000.000000002]}}\n')
        code, out, err = h.run_cli("sample_traces.py", *args, "--id-field", "run_id")
        self.assertEqual(code, 2, err)
        self.assertEqual(out, "")
        self.assertIn("line 2", err)
        self.assertIn("string", err)

        path.write_text('{"run_id":[1700000000.000000002]}\n')
        code, out, err = h.run_cli("sample_traces.py", *args, "--id-field", "run_id")
        self.assertEqual(code, 2, err)
        self.assertEqual(out, "")
        self.assertIn("string", err)

        path.write_text('{"run_id":0.10}\n{"run_id":1e2}\n')
        code, out, err = h.run_cli("sample_traces.py", *args, "--id-field", "run_id")
        self.assertEqual(code, 0, err)
        self.assertCountEqual([json.loads(line)["run_id"] for line in out.splitlines()], [0.1, 100])

    def test_invalid_weights_exit_two(self):
        path = h.write(h.tmpdir(self), "t.jsonl", '{"id":1}\n')
        for mix in ["0,nan,1", "inf,0,1", "1,0,-inf", "1,-0.5,1", "0,0,0"]:
            with self.subTest(mix=mix):
                code, out, err = h.run_cli("sample_traces.py", "--traces", path, "-n", "1",
                                           "--mix", mix)
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("--mix", err)
                self.assertNotIn("Traceback", err)

    def test_large_finite_mix_uses_relative_weights(self):
        path = h.write(h.tmpdir(self), "t.jsonl", "\n".join(map(json.dumps, make_records())))
        code, _, report = h.run_cli("sample_traces.py", "--traces", path, "-n", "10",
                                    "--mix", "1e308,6e307,4e307")
        self.assertEqual(code, 0, report)
        self.assertIn("| failure | 5 | 5 |", report)
        self.assertIn("| uncertainty | 3 | 3 |", report)
        self.assertIn("| random | 2 | 2 |", report)

    def test_invalid_jsonl_reports_line_and_exits_two(self):
        path = Path(h.tmpdir(self), "bad.jsonl")
        for row, detail in [(b'{"id":"\xff"}', "utf-8"), (b'{"id":', "Expecting value"),
                            (b'[]', "expected a JSON object"), (b'{"score":NaN}', "NaN")]:
            with self.subTest(row=row):
                path.write_bytes(b'{"id":1}\n\n' + row + b'\n')
                code, out, err = h.run_cli("sample_traces.py", "--traces", path, "-n", "1")
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn(f"{path}, line 3: invalid JSONL", err)
                self.assertIn(detail, err)
                self.assertNotIn("Traceback", err)

    def test_overflowing_numbers_rejected_anywhere_with_line_number(self):
        path = Path(h.tmpdir(self), "events.jsonl")
        for row, number in [('{"score":1e400}', "1e400"),
                            ('{"meta":[{"latency":-1e400}]}', "-1e400")]:
            with self.subTest(row=row):
                path.write_text('{"id":1}\n\n' + row + '\n', encoding="utf-8")
                code, out, err = h.run_cli("sample_traces.py", "--traces", path, "-n", "1")
                self.assertEqual(code, 2, err)
                self.assertEqual(out, "")
                self.assertIn(f"{path}, line 3: invalid JSONL", err)
                self.assertIn(number, err)
                self.assertNotIn("Traceback", err)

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
