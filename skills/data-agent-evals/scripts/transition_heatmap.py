#!/usr/bin/env python3
"""Transition failure heatmap: last-success state (rows) by first-failure state (columns).

    python3 transition_heatmap.py --traces traces.jsonl [--states a,b,c] [--top 5] [--csv out.csv]

Each JSONL trace carries a from_state (last state that succeeded) and an in_state
(state where the first failure happened); override names with --from-field and
--in-field. Traces missing either value (clean traces) are skipped and counted.
Rows and columns follow --states; states not listed are appended alphabetically.
Output: Markdown count matrix with totals, then the top-k hotspot cells.
"""
import argparse
import csv
import json
import sys
from collections import Counter


def build_matrix(records, from_field="from_state", in_field="in_state"):
    counts, skipped = Counter(), 0
    for rec in records:
        f, i = rec.get(from_field), rec.get(in_field)
        if f in (None, "") or i in (None, ""):
            skipped += 1
            continue
        counts[(str(f), str(i))] += 1
    return counts, skipped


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


def render_md(counts, rows, cols, spots, skipped):
    total = sum(counts.values())
    head = "| from \\ in | " + " | ".join(cols) + " | total |"
    lines = [head, "|" + "---|" * (len(cols) + 2)]
    for r in rows:
        cells = [str(counts.get((r, c), 0)) for c in cols]
        lines.append(f"| {r} | " + " | ".join(cells) + f" | {sum(counts.get((r, c), 0) for c in cols)} |")
    col_tot = [str(sum(counts.get((r, c), 0) for r in rows)) for c in cols]
    lines.append("| total | " + " | ".join(col_tot) + f" | {total} |")
    lines += ["", f"Failed traces counted: {total}; skipped (no failure transition): {skipped}", "",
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


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--traces", required=True, help="input JSONL")
    p.add_argument("--from-field", default="from_state")
    p.add_argument("--in-field", default="in_state")
    p.add_argument("--states", help="comma-separated state order for rows and columns")
    p.add_argument("--top", type=int, default=5, help="hotspot cells to list (default 5)")
    p.add_argument("--csv", help="also write the matrix to this CSV path")
    args = p.parse_args(argv)
    with open(args.traces, encoding="utf-8") as fh:
        records = [json.loads(line) for line in fh if line.strip()]
    counts, skipped = build_matrix(records, args.from_field, args.in_field)
    if not counts:
        print("refused: no trace has both from_state and in_state", file=sys.stderr)
        return 2
    states = [s.strip() for s in args.states.split(",")] if args.states else []
    rows, cols = order_states(counts, states)
    if args.csv:
        write_csv(args.csv, counts, rows, cols)
    sys.stdout.write(render_md(counts, rows, cols, hotspots(counts, args.top), skipped))
    return 0


if __name__ == "__main__":
    sys.exit(main())
