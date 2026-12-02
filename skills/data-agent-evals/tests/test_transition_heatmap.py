import inspect
import io
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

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
        for field in ("seq", "clock"):
            with self.subTest(field=field):
                records = [{"trace_id": 1, "last_ok": "y", "first_bad": "z", field: 10},
                           {"trace_id": 1, "last_ok": "x", "first_bad": "y", field: 2}]
                counts, _ = th.build_matrix(records, "last_ok", "first_bad",
                                            step_field="seq", time_field="clock")
                self.assertEqual(counts, {("x", "y"): 1})

    def test_counting_helpers_omit_states_and_keep_order_fields_keyword_only(self):
        for helper in (th.first_failures, th.build_matrix):
            with self.subTest(helper=helper.__name__):
                params = inspect.signature(helper).parameters
                self.assertNotIn("states", params)
                for name in ("step_field", "time_field"):
                    self.assertEqual(params[name].kind, inspect.Parameter.KEYWORD_ONLY)

    def test_totals_must_match_the_counted_traces(self):
        counts = {("A", "B"): 1}
        for rows, cols, counted in [
            (["A", "A"], ["B"], 1),
            (["A"], ["B", "B"], 1),
            (["A"], ["B"], 2),
        ]:
            with self.subTest(rows=rows, cols=cols, counted=counted):
                with self.assertRaisesRegex(ValueError, "inconsistent heatmap totals"):
                    th.render_md(counts, rows, cols, [], 0, counted=counted)


class Cli(unittest.TestCase):
    def run_records(self, records, *options):
        data = "\n".join(json.dumps(row) for row in records)
        return self.run_jsonl(data, *options)

    def run_jsonl(self, data, *options):
        path = h.write(h.tmpdir(self), "traces.jsonl", data)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = th.main(["--traces", path, *options])
        return code, out.getvalue(), err.getvalue()

    def test_cli_rejects_duplicate_states(self):
        csv_path = os.path.join(h.tmpdir(self), "matrix.csv")
        code, out, err = self.run_records([{"from_state": "A", "in_state": "B"}],
                                          "--states", "A,A,B", "--csv", csv_path)
        self.assertEqual(code, 2)
        self.assertIn("duplicate states", err)
        self.assertEqual(out, "")
        self.assertFalse(os.path.exists(csv_path))

    def test_retry_keeps_first_failure_and_counts_anonymous_traces(self):
        records = [
            {"trace_id": "r", "from_state": "GenerateSQL", "in_state": "ExecuteSQL"},
            {"trace_id": "r", "from_state": "SelectTables", "in_state": "GenerateSQL"},
            {"trace_id": "r", "in_state": None},
            {"from_state": "GenerateSQL", "in_state": "ExecuteSQL"},
            {"from_state": "GenerateSQL", "in_state": "ExecuteSQL"},
        ]
        code, out, _ = self.run_records(records, "--states", "SelectTables,GenerateSQL,ExecuteSQL")
        self.assertEqual(code, 0)
        self.assertIn("| SelectTables | 0 | 0 | 0 | 0 |", out)
        self.assertIn("| GenerateSQL | 0 | 0 | 3 | 3 |", out)
        self.assertIn("| total | 0 | 0 | 3 | 3 |", out)
        self.assertIn("Failed traces counted: 3", out)
        self.assertIn("Extra records ignored: 2", out)

    def test_execution_fields_choose_earliest_comparable_failure(self):
        cases = [
            ("step takes priority", {"step": 10, "ts": 1}, {"step": 2, "ts": 9}, [], "B"),
            ("numeric time", {"ts": 10}, {"ts": 2.5}, [], "B"),
            ("ISO offsets", {"ts": "2026-12-01T00:01:00Z"},
             {"ts": "2026-12-01T01:00:00+01:00"}, [], "B"),
            ("Unix and ISO UTC", {"ts": "1970-01-01T00:00:03"}, {"ts": 2}, [], "B"),
            ("custom step", {"seq": 3, "step": 1}, {"seq": 1, "step": 2},
             ["--step-field", "seq"], "B"),
            ("custom time", {"clock": 3, "ts": 1}, {"clock": 1, "ts": 2},
             ["--time-field", "clock"], "B"),
            ("partial steps", {"step": 1, "ts": 10}, {"ts": 2}, [], "A"),
            ("nonnumeric step", {"step": True, "ts": 10}, {"step": 2, "ts": 1}, [], "A"),
            ("no shared field", {"ts": 1}, {"step": 2}, [], "A"),
            ("unusable time", {"ts": "unknown"}, {"ts": 2}, [], "A"),
            ("tied steps", {"step": 2, "ts": 3}, {"step": 2, "ts": 1}, [], "B"),
            ("tied times", {"ts": 2}, {"ts": 2}, [], "A"),
        ]
        for case, left, right, options, expected in cases:
            with self.subTest(case=case):
                records = [{"trace_id": 1, "from_state": "A", "in_state": "first line", **left},
                           {"trace_id": 1, "from_state": "B", "in_state": "second line", **right}]
                code, out, _ = self.run_records(records, *options)
                self.assertEqual(code, 0)
                dest = "first line" if expected == "A" else "second line"
                self.assertIn(f"| 1 | {expected} | {dest} | 1 | 1.00 |", out)

    def test_conflicting_partial_steps_exclude_and_identify_the_trace(self):
        records = [{"trace_id": 1, "from_state": "S", "in_state": dest, "step": step}
                   for dest, step in [("late", 9), ("early", 2), ("unknown", None)]]
        for timestamps in (False, True):
            with self.subTest(complete_timestamps=timestamps):
                rows = ([dict(row, ts=i) for row, i in zip(records, (90, 20, 10))]
                        if timestamps else records)
                self.assertEqual(th.first_failures(rows, "from_state", "in_state")[0], [])
                code, out, err = self.run_records(rows, "--states", "early,late,unknown")
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertIn("Unorderable traces excluded: 1", err.splitlines())
                self.assertIn("Unorderable trace IDs: [1]", err.splitlines())
                code, out, _ = self.run_records(rows, "--format", "json")
                self.assertEqual(code, 2)
                report = json.loads(out)
                self.assertEqual(report["failed_traces_counted"], 0)
                self.assertEqual(report["clean_traces_skipped"], 0)
                self.assertEqual(report["unorderable_traces"], 1)
                self.assertEqual(report["unorderable_trace_ids"], [1])

    def test_conflicting_order_on_a_clean_trace(self):
        for field in ("step", "ts"):
            with self.subTest(field=field):
                records = [{"trace_id": "a", field: 2}, {"trace_id": "a"}, {"trace_id": "a", field: 1},
                           {"trace_id": "b", "from_state": "S", "in_state": "X"}]
                code, out, err = self.run_records(records, "--format", "json")
                self.assertEqual(code, 0, err)
                report = json.loads(out)
                self.assertEqual(report["clean_traces_skipped"], 1)
                self.assertEqual(report["unorderable_traces"], 0)
                self.assertEqual(report["unorderable_trace_ids"], [])
                self.assertEqual(report["failed_traces_counted"], 1)

    def test_missing_order_on_a_non_candidate_still_checks_known_values(self):
        for field in ("step", "ts"):
            for failed in (False, True):
                with self.subTest(field=field, unlocated_failure=failed):
                    records = [{"trace_id": 1, "from_state": "S", "in_state": "late", field: 9},
                               {"trace_id": 1, "failed": failed},
                               {"trace_id": 1, "from_state": "S", "in_state": "early", field: 2},
                               {"trace_id": 2, "from_state": "S", "in_state": "late", field: 9},
                               {"trace_id": 2, "from_state": "S", "in_state": "early", field: 2}]
                    code, out, _ = self.run_records(records)
                    self.assertEqual(code, 0)
                    self.assertIn("| 1 | S | early | 1 | 1.00 |", out)
                    self.assertIn("Failed traces counted: 1", out.splitlines())
                    self.assertIn("Unorderable trace IDs: [1]", out.splitlines())
                    self.assertIn(f"Malformed records: {int(failed)}", out.splitlines())

    def test_agreeing_mixed_trace_keeps_its_first_input_failure(self):
        for field in ("step", "ts"):
            with self.subTest(field=field):
                # Both traces begin with an undated failure. Only the second trace's
                # known values decrease, including a value on a successful record.
                records = [
                    {"trace_id": trace_id, "from_state": "S", "in_state": dest, field: value}
                    for trace_id, values in [("agrees", (2, 2, 9)), ("conflicts", (9, 2, 9))]
                    for dest, value in zip(("first", None, "retry", "last"), (None, *values))
                ]
                counts, clean = th.build_matrix(records)
                self.assertEqual(counts, {("S", "first"): 1})
                self.assertEqual(clean, 0)
                code, out, _ = self.run_records(records)
                self.assertEqual(code, 0)
                self.assertIn('Unorderable trace IDs: ["conflicts"]', out.splitlines())

    def test_reports_mixed_timestamp_conflicts_in_markdown_and_json(self):
        # Timestamp chooses the failure for a stepless trace and for tied first steps.
        records = [
            {"trace_id": trace_id, "from_state": "S", "in_state": dest, "step": step, "ts": ts}
            for trace_id, step in [("clock", None), ({"run": 2}, 1)]
            for dest, ts in [("late", 9), ("unknown", None), ("early", 2)]
        ]
        # Conflicting timestamps on later steps cannot change this trace's first failure.
        records.extend({"trace_id": 3, "from_state": "S", "in_state": dest, "step": step, "ts": ts}
                       for dest, step, ts in [("keep", 1, None), ("late", 2, 9), ("early", 2, 2)])
        code, out, _ = self.run_records(records)
        self.assertEqual(code, 0)
        self.assertIn("| 1 | S | keep | 1 | 1.00 |", out)
        self.assertIn("Unorderable traces excluded: 2", out.splitlines())
        self.assertIn('Unorderable trace IDs: ["clock", {"run": 2}]', out.splitlines())
        code, out, _ = self.run_records(records, "--format", "json")
        self.assertEqual(code, 0)
        report = json.loads(out)
        self.assertEqual(report["states"], ["S", "keep"])
        self.assertEqual(report["matrix"], [[0, 1], [0, 0]])
        self.assertEqual(report["failed_traces_counted"], 1)
        self.assertEqual(report["unorderable_traces"], 2)
        self.assertEqual(report["unorderable_trace_ids"], ["clock", {"run": 2}])

    def test_excluded_trace_ids_keep_their_json_digits(self):
        data = "\n".join(
            '{"trace_id":{"run":[1e400,1.1234567890123456789]},"from_state":"S",'
            '"in_state":"X","step":' + value + "}" for value in ("9", "null", "2"))
        code, _, err = self.run_jsonl(data)
        self.assertEqual(code, 2)
        self.assertIn('Unorderable trace IDs: [{"run": [1e400, 1.1234567890123456789]}]', err.splitlines())
        code, out, _ = self.run_jsonl(data, "--format", "json")
        self.assertEqual(code, 2)
        report = json.loads(out, parse_float=Decimal)
        self.assertEqual(report["unorderable_trace_ids"],
                         [{"run": [Decimal("1e400"), Decimal("1.1234567890123456789")]}])

    def test_grouping_uses_exact_numeric_trace_ids(self):
        ids = [
            "9007199254740992.0", "9007199254740993.0",
            "[9007199254740992.0]", "[9007199254740993.0]",
            '{"run":[1.00000000000000000000000000001]}',
            '{"run":[1.00000000000000000000000000002]}',
            "1e1000000000000000000", "2e1000000000000000000",
        ]
        rows = [(token, "first") for token in ids]
        rows += [("90071992547409930e-1", "retry"), ("20e999999999999999999", "retry")]
        data = "\n".join(f'{{"trace_id":{token},"from_state":"S","in_state":"{dest}"}}'
                         for token, dest in rows)
        code, out, err = self.run_jsonl(data, "--format", "json")
        self.assertEqual(code, 0, err)
        report = json.loads(out)
        self.assertEqual(report["failed_traces_counted"], len(ids))
        self.assertEqual(report["states"], ["S", "first"])
        self.assertEqual(report["extra_records_ignored"], 2)

    def test_timestamps_break_ties_among_minimum_steps(self):
        records = [{"trace_id": 1, "from_state": "A", "in_state": "later step", "step": 4},
                   {"trace_id": 1, "from_state": "B", "in_state": "retry", "step": 3, "ts": 30},
                   {"trace_id": 1, "from_state": "C", "in_state": "first", "step": 3, "ts": 10}]
        code, out, _ = self.run_records(records)
        self.assertEqual(code, 0)
        self.assertIn("| 1 | C | first | 1 | 1.00 |", out)

    def test_jsonl_fractional_seconds_and_steps_retain_input_precision(self):
        later_iso = '"2026-12-01T00:00:00.123456999Z"'
        earlier_iso = '"2026-12-01T01:00:00.123456100+01:00"'
        later_numeric = "1796083200.123456999"
        earlier_numeric = "1796083200.123456998"
        for field, later, earlier in [
            ("ts", later_iso, earlier_iso),
            ("ts", later_numeric, earlier_numeric),
            ("ts", later_iso, earlier_numeric),
            ("ts", later_numeric, earlier_iso),
            ("ts", '"1969-12-31T23:59:59.123456999Z"', "-0.876543002"),
            ("step", later_numeric, earlier_numeric),
        ]:
            with self.subTest(field=field, later=later, earlier=earlier):
                data = "\n".join(
                    f'{{"trace_id":{trace_id},"from_state":"A","in_state":"{dest}","{field}":{value}}}'
                    for trace_id, dest, value in [
                        ("1.5", "retry", later), ("1.50", "first", earlier),
                        ('{"a":[1.5],"b":0}', "retry", later),
                        ('{"b":0,"a":[1.50]}', "first", earlier),
                    ])
                code, out, _ = self.run_jsonl(data)
                self.assertEqual(code, 0)
                self.assertIn("Failed traces counted: 2", out)
                self.assertIn("| 1 | A | first | 2 | 1.00 |", out)

    def test_nanosecond_timestamp_on_a_microsecond_only_parser(self):
        def parse(value):
            return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%f%z")

        # %f enforces the six-digit limit of Python 3.9's fromisoformat.
        with patch.object(th, "datetime") as parser:
            parser.fromisoformat.side_effect = parse
            for mark in (".", ","):
                with self.subTest(mark=mark):
                    stamp = f"2026-12-01T00:00:00{mark}123456999Z"
                    self.assertEqual(th.timestamp(stamp), Decimal("1796083200.123456999"))

    def test_short_iso_fractions_choose_early_on_every_parser(self):
        clock = "2026-01-01T00:00:00."
        records = [{"trace_id": 1, "from_state": "S", "in_state": dest, "ts": clock + digits + "Z"}
                   for dest, digits in [("late", "9"), ("early", "2")]]
        code, out, err = self.run_records(records, "--format", "json")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["hotspots"][0]["in_state"], "early")

        # Modern parsers also accept unpadded fractions. Check what 3.9 receives.
        with patch.object(th, "datetime", wraps=datetime) as parser:
            for digits in ("9", "2", "12", "123", "1234", "12345"):
                self.assertEqual(th.timestamp(clock + digits + "Z"), Decimal("1767225600." + digits))
                parsed_clock = parser.fromisoformat.call_args.args[0].partition("+")[0]
                self.assertEqual(parsed_clock, clock + digits.ljust(6, "0"))

    def test_long_fractions_in_basic_and_week_timestamps(self):
        expected = Decimal("1796083200.123456999")
        for stamp in (
            "2026-12-01T00:00:00.123456999+0000",
            "20261201T00:00:00.123456999",
            "2026-12-01T000000.123456999Z",
            "20261201T013000,123456999+0130",
            "20261201T01:00:00.123456999+01",
            "2026-W49-2T00:00:00.123456999Z",
            "2026W492T000000.123456999Z",
            "20261201T01:30:05.123456999+013005",
        ):
            with self.subTest(stamp=stamp):
                self.assertEqual(th.timestamp(stamp), expected)
        self.assertEqual(th.timestamp("2026-W49T00:00:00.123456999Z"), expected - 86400)
        self.assertEqual(th.timestamp("20261201T01:30:05.223456999+013005,1"), expected)
        self.assertIsNone(th.timestamp("2026-W99-2T00:00:00.123456999Z"))

    def test_explicit_start_and_chronological_input_without_states(self):
        records = [
            {"trace_id": "r", "from_state": "Parse", "in_state": "Select"},
            {"trace_id": "r", "from_state": "Select", "in_state": "Execute"},
            {"from_state": "START", "in_state": "Parse"},
        ]
        code, out, _ = self.run_records(records)
        self.assertEqual(code, 0)
        self.assertIn("Failed traces counted: 2", out)
        self.assertIn("| 1 | Parse | Select | 1 | 0.50 |", out)
        self.assertIn("| 2 | START | Parse | 1 | 0.50 |", out)

    def test_axis_order_cannot_supply_a_missing_predecessor(self):
        records = [
            {"in_state": "Parse", "failed": True},
            {"from_state": "START", "in_state": "Parse"},
            {"trace_id": "bad", "in_state": "Select", "failed": True},
            {"trace_id": "bad", "from_state": "Select", "in_state": "Execute"},
            {"in_state": None, "failed": True},
            {"in_state": None, "failed": False},
        ]
        code, out, _ = self.run_records(records, "--states", "Parse,Select,Execute")
        self.assertEqual(code, 0)
        self.assertIn("| 1 | START | Parse | 1 | 1.00 |", out)
        self.assertIn("Failed traces counted: 1", out)
        self.assertIn("skipped (no failure transition): 1", out)
        self.assertIn("Malformed records: 3", out.splitlines())
        self.assertIn("Extra records ignored: 1", out)

    def test_unlocated_failure_leaves_located_failure_eligible(self):
        unknown = {"trace_id": 1, "failed": True}
        located = {"trace_id": 1, "from_state": "A", "in_state": "B"}
        for records in ([unknown, located], [located, unknown]):
            with self.subTest(records=records):
                code, out, _ = self.run_records(records)
                self.assertEqual(code, 0)
                self.assertIn("| 1 | A | B | 1 | 1.00 |", out)
                self.assertIn("skipped (no failure transition): 0", out)
                self.assertIn("Malformed records: 1", out.splitlines())
                self.assertIn("Extra records ignored: 0", out)

    def test_cli_reports_invalid_jsonl_at_physical_line(self):
        directory = h.tmpdir(self)
        path = os.path.join(directory, "bad.jsonl")
        for bad in (b'{"in_state":', b'{"in_state":"\xff"}', b'{"step":NaN}'):
            with self.subTest(bad=bad):
                with open(path, "wb") as fh:
                    fh.write(b'{"from_state":"A","in_state":"B"}\n\n' + bad + b'\n')
                process = subprocess.run(
                    [sys.executable, "-I", "-X", "pycache_prefix=" + h.tmpdir(self),
                     th.__file__, "--traces", path], capture_output=True, text=True)
                self.assertEqual(process.returncode, 2)
                self.assertIn("line 3", process.stderr)
                self.assertNotIn("Traceback", process.stderr)
                self.assertEqual(process.stdout, "")

    def test_cli_reports_inconsistent_totals(self):
        records = [{"from_state": "A", "in_state": "B"}]
        with patch.object(th, "order_states", return_value=(["A"], ["A"])):
            code, out, err = self.run_records(records)
        self.assertEqual(code, 2)
        self.assertIn("inconsistent heatmap totals", err)
        self.assertEqual(out, "")

    def test_no_countable_trace_reports_malformed_separately(self):
        code, out, err = self.run_records([{"in_state": "X", "failed": True}, {"in_state": None}])
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("Malformed records: 1", err.splitlines())
        self.assertIn("skipped (no failure transition): 1", err)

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
