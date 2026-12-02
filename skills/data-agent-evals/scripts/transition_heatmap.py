#!/usr/bin/env python3
"""Transition failure heatmap: last-success state (rows) by first-failure state (columns).

    python3 transition_heatmap.py --traces traces.jsonl [--step-field step] [--time-field ts]
                                  [--states a,b,c] [--top 5] [--format md|json] [--csv out.csv]

from_state names the last success and in_state names the failure [B08-033, B08-034].
Without a trace_id, each line is a separate trace. Fractional numeric IDs
retain their exact JSON value, including inside arrays and objects.
Only traces with a failure transition need ordering. Within those traces, use
numeric steps when available, otherwise timestamps (Unix seconds or ISO-8601,
UTC if no offset is given). If some steps or timestamps are missing, use input
order when the known values of the chosen field are non-decreasing in input order.
Otherwise exclude the unorderable trace and report its ID. When all steps
are known, timestamps break ties among failures at the earliest failing step.
The same missing-value rule applies within that tie. Equal values and traces
without ordering values preserve input order.
--states sets the axis order. Unlisted labels follow alphabetically.
Use START as from_state when the first step fails. If the earliest known
failure lacks from_state, its predecessor is unknown and the trace has no
matrix cell. A record with no in_state and failed=true counts as malformed
and leaves other failures eligible. Other records with no in_state are clean.
With no attributable failures, the CLI exits 2. JSON mode still emits the
counts and excluded trace IDs on stdout.
"""
import argparse
import csv
import json
import math
import re
import sys
from collections import Counter, namedtuple
from datetime import date, datetime, timezone
from decimal import Decimal, localcontext
from operator import attrgetter


TraceRecord = namedtuple("TraceRecord", "step timestamp source dest")
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
CLOCK = r"\d{2}(?:\d{2}(?:\d{2})?|:\d{2}(?::\d{2})?)?"
FRACTIONAL_ISO = re.compile(
    r"(?P<day>\d{4}(?:-\d{2}-\d{2}|\d{4}|-W\d{2}(?:-\d)?|W\d{2}\d?))."
    rf"(?P<clock>{CLOCK})[.,](?P<fraction>\d+)"
    rf"(?:(?P<sign>[+-])(?P<offset>{CLOCK})(?:[.,](?P<offset_fraction>\d+))?)?"
)


class JsonFloat(float):
    """Keep the JSON number's original spelling for ordering and trace IDs."""

    def __new__(cls, literal):
        value = super().__new__(cls, literal)
        value.literal = literal
        return value


def number(value):
    if isinstance(value, JsonFloat) and math.isfinite(value):
        return Decimal(value.literal)
    if type(value) is int or (type(value) is float and math.isfinite(value)):
        return value
    return None


def trace_id_json(value):
    """Keep numeric ID tokens intact, including inside compound IDs."""
    if isinstance(value, JsonFloat):
        return value.literal
    if isinstance(value, list):
        return "[" + ", ".join(map(trace_id_json, value)) + "]"
    if isinstance(value, dict):
        fields = [json.dumps(k) + ": " + trace_id_json(v) for k, v in value.items()]
        return "{" + ", ".join(fields) + "}"
    return json.dumps(value)


def trace_id_key(value):
    """Group JSON IDs exactly, preserving their existing type distinctions."""
    if isinstance(value, float):
        literal = value.literal if isinstance(value, JsonFloat) else repr(value)
        coefficient, _, exponent = literal.lower().partition("e")
        whole, _, fraction = coefficient.partition(".")
        digits = (whole.lstrip("-") + fraction).lstrip("0")
        # Keep the significant digits and decimal point position separately.
        # Even exponents outside Decimal's range can appear in a JSON number.
        position = len(digits) - len(fraction) + int(Decimal(exponent or "0"))
        return float, coefficient.startswith("-"), digits.rstrip("0"), position if digits else 0
    if isinstance(value, list):
        return list, tuple(map(trace_id_key, value))
    if isinstance(value, dict):
        return dict, frozenset((k, trace_id_key(v)) for k, v in value.items())
    return type(value), value


def extended_clock(clock):
    digits = clock.replace(":", "").ljust(6, "0")
    return f"{digits[:2]}:{digits[2:4]}:{digits[4:]}"


def microsecond_iso(match):
    """Expand ISO fields to spellings accepted by Python 3.9's fromisoformat."""
    day = match["day"]
    if "W" in day:
        week = day.replace("-", "")
        day = date.fromisocalendar(int(week[:4]), int(week[5:7]), int(week[7:] or 1)).isoformat()
    elif len(day) == 8:
        day = f"{day[:4]}-{day[4:6]}-{day[6:]}"
    micros = match["fraction"][:6].ljust(6, "0")
    value = f"{day}T{extended_clock(match['clock'])}.{micros}"
    if match["sign"]:
        value += match["sign"] + extended_clock(match["offset"])
        if match["offset_fraction"]:
            value += "." + match["offset_fraction"][:6].ljust(6, "0")
    return value


def timestamp(value):
    if not isinstance(value, str):
        return number(value)
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    match = FRACTIONAL_ISO.fullmatch(value)
    digits = match["fraction"] if match else ""
    try:
        if digits and len(digits) != 6:
            value = microsecond_iso(match)
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    elapsed = parsed - EPOCH
    microseconds = (elapsed.days * 86400 + elapsed.seconds) * 1000000 + elapsed.microseconds
    # datetime keeps six fractional digits. Add any remaining clock digits
    # to the timezone-adjusted value, including for times before the epoch.
    tail = digits[6:]
    if not tail:
        return Decimal(microseconds).scaleb(-6)
    with localcontext() as context:
        context.prec = len(str(abs(microseconds))) + len(tail) + 1
        return Decimal(microseconds).scaleb(-6) + Decimal("0.000000" + tail)


class UnorderableTrace(ValueError):
    """Known values contradict input order and a missing value prevents sorting."""


def earliest_candidates(records, failures, order):
    if not failures:
        return []
    known = [value for value in map(order, records) if value is not None]
    if len(known) < len(records):
        if any(later < earlier for earlier, later in zip(known, known[1:])):
            raise UnorderableTrace
        return failures[:1]
    earliest = min(map(order, failures))
    return [record for record in failures if order(record) == earliest]


def earliest_failure(records):
    failures = [record for record in records if record.dest not in (None, "")]
    if any(record.step is not None for record in records):
        failures = earliest_candidates(records, failures, attrgetter("step"))
        records = failures  # Only tied failures can be ordered by timestamp now.
    if len(records) > 1:
        failures = earliest_candidates(records, failures, attrgetter("timestamp"))
    return failures[0] if failures else None


def collect_failures(records, from_field, in_field, step_field, time_field):
    by_trace = {}
    unlocated = set()
    malformed = seen = 0
    for seen, rec in enumerate(records, 1):
        if not isinstance(rec, dict):
            malformed += 1
            continue
        trace_id = rec.get("trace_id")
        # Explicit IDs have typed keys. Anonymous rows use their integer position.
        key = seen if trace_id in (None, "") else trace_id_key(trace_id)
        source, dest = rec.get(from_field), rec.get(in_field)
        _, trace = by_trace.setdefault(key, (trace_id, []))
        trace.append(TraceRecord(number(rec.get(step_field)), timestamp(rec.get(time_field)), source, dest))
        if dest in (None, ""):
            if rec.get("failed") is True:
                malformed += 1
                unlocated.add(key)
        elif source in (None, ""):
            malformed += 1

    cells = []
    unorderable_ids = []
    clean = 0
    for key, (trace_id, trace) in by_trace.items():
        try:
            first = earliest_failure(trace)
        except UnorderableTrace:
            unorderable_ids.append(trace_id)
            continue
        if first is not None:
            if first.source not in (None, ""):
                cells.append((str(first.source), str(first.dest)))
        elif key not in unlocated:
            clean += 1
    ignored = seen - len(cells) - clean - malformed
    return cells, clean, malformed, ignored, unorderable_ids


def first_failures(records, from_field, in_field, *, step_field="step", time_field="ts"):
    return collect_failures(records, from_field, in_field, step_field, time_field)[:4]


def build_matrix(records, from_field="from_state", in_field="in_state",
                 *, step_field="step", time_field="ts"):
    cells, clean, _, _ = first_failures(records, from_field, in_field,
                                        step_field=step_field, time_field=time_field)
    return Counter(cells), clean


def order_states(counts, states):
    seen_rows = {f for f, _ in counts}
    seen_cols = {i for _, i in counts}
    listed = list(states or [])
    rest = sorted((seen_rows | seen_cols) - set(listed))
    full = listed + rest
    return full, full


def hotspots(counts, k):
    total = sum(counts.values())
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]
    return [{"from_state": f, "in_state": i, "count": c, "share": c / total}
            for (f, i), c in ranked]


def render_md(counts, rows, cols, spots, skipped, counted=None, diagnostics=()):
    total = sum(counts.values())
    head = "| from \\ in | " + " | ".join(cols) + " | total |"
    lines = [head, "|" + "---|" * (len(cols) + 2)]
    row_totals = []
    for r in rows:
        cells = [counts.get((r, c), 0) for c in cols]
        row_totals.append(sum(cells))
        lines.append(f"| {r} | " + " | ".join(map(str, cells)) + f" | {row_totals[-1]} |")
    col_totals = [sum(counts.get((r, c), 0) for r in rows) for c in cols]
    if counted is None:
        counted = total
    if not (sum(row_totals) == sum(col_totals) == total == counted):
        raise ValueError("inconsistent heatmap totals")
    lines.append("| total | " + " | ".join(map(str, col_totals)) + f" | {total} |")
    lines += ["", f"Failed traces counted: {total}", "",
              f"Clean traces skipped (no failure transition): {skipped}", "", *diagnostics, "",
              "Top hotspots", "", "| rank | from | in | count | share |", "|---|---|---|---|---|"]
    for n, s in enumerate(spots, 1):
        lines.append(f"| {n} | {s['from_state']} | {s['in_state']} | {s['count']} | {s['share']:.2f} |")
    return "\n".join(lines) + "\n"


def write_csv(path, counts, rows, cols):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["from_state\\in_state"] + cols)
        for r in rows:
            w.writerow([r] + [counts.get((r, c), 0) for c in cols])


def reject_json_constant(value):
    raise ValueError(f"{value} is not a JSON number")


def read_records(path):
    with open(path, "rb") as fh:
        for line_number, line in enumerate(fh, 1):
            if line.strip():
                try:
                    record = json.loads(line.decode("utf-8"), parse_float=JsonFloat,
                                        parse_constant=reject_json_constant)
                except ValueError as exc:
                    raise ValueError(f"{path}, line {line_number}: invalid JSONL: {exc}") from exc
                yield record


def main(argv=None):
    p = argparse.ArgumentParser(
        description=__doc__.splitlines()[0],
        epilog=("When ordering failures with missing steps or timestamps, use input order if "
                "known values of the chosen field are non-decreasing. Otherwise exclude the trace and report its ID. "
                "This also applies to timestamps used to break a tie at the earliest failing step."))
    p.add_argument("--traces", required=True, help="input JSONL; without trace_id, one line per trace")
    p.add_argument("--from-field", default="from_state")
    p.add_argument("--in-field", default="in_state")
    p.add_argument("--states", help="comma-separated axis labels in display order")
    p.add_argument("--step-field", default="step", help="numeric execution step (default: step)")
    p.add_argument("--time-field", default="ts", help="ISO-8601 or Unix timestamp (default: ts)")
    p.add_argument("--top", type=int, default=5, help="hotspot cells to list (default 5)")
    p.add_argument("--csv", help="also write the matrix to this CSV path")
    p.add_argument("--format", choices=("md", "json"), default="md", help="report format (default md)")
    args = p.parse_args(argv)
    states = [s.strip() for s in args.states.split(",")] if args.states else []
    if len(states) != len(set(states)):
        print("error: duplicate states in --states", file=sys.stderr)
        return 2
    try:
        cells, clean, malformed, ignored, unorderable_ids = collect_failures(
            read_records(args.traces), args.from_field, args.in_field,
            args.step_field, args.time_field)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    counts = Counter(cells)
    diagnostics = [f"Malformed records: {malformed}", "", f"Extra records ignored: {ignored}"]
    ids_json = trace_id_json(unorderable_ids)
    if unorderable_ids:
        diagnostics += ["", f"Unorderable traces excluded: {len(unorderable_ids)}", "",
                        f"Unorderable trace IDs: {ids_json}"]
    if not counts:
        print("refused: no attributable failures", file=sys.stderr)
        print(f"Clean traces skipped (no failure transition): {clean}", *diagnostics, sep="\n", file=sys.stderr)
        if args.format == "md":
            return 2
    rows, cols = order_states(counts, states)
    spots = hotspots(counts, args.top)
    if args.format == "json":
        summary = {
            "states": rows,
            "matrix": [[counts[r, c] for c in cols] for r in rows],
            "hotspots": spots,
            "failed_traces_counted": len(cells),
            "clean_traces_skipped": clean,
            "malformed_records": malformed,
            "extra_records_ignored": ignored,
            "unorderable_traces": len(unorderable_ids),
        }
        fields = [json.dumps(k) + ": " + json.dumps(v) for k, v in summary.items()]
        fields.append('"unorderable_trace_ids": ' + ids_json)
        report = "{" + ", ".join(fields) + "}\n"
    else:
        try:
            report = render_md(counts, rows, cols, spots, clean,
                               counted=len(cells), diagnostics=diagnostics)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    if args.csv and counts:
        write_csv(args.csv, counts, rows, cols)
    sys.stdout.write(report)
    return 0 if counts else 2


if __name__ == "__main__":
    sys.exit(main())
