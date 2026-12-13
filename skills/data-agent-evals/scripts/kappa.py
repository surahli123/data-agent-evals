#!/usr/bin/env python3
"""Cohen's kappa and percent agreement for two human raters, per criterion.

Input: a CSV with one row per item, one column per rater.
Output: Markdown (default), CSV, or JSON.

    python3 kappa.py --csv labels.csv --a rater_a --b rater_b
    python3 kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion --format json

Use TPR/TNR (see success_rate.py) to validate an LLM judge against gold labels.

--by splits the rows by a criterion column and reports each group on its own.
No pooled row is produced: agreement is only meaningful per criterion.
An empty criterion is an input error, including on rows with a missing rating.
Rows with an empty rater cell count as skipped. A group without any complete
pairs is reported as "no paired rows" and has no agreement estimate.
By default, trim and casefold labels. Within each criterion, map aliases
such as Pass/1 and Fail/0 only if all paired labels are binary.
Use --no-normalize to compare nonempty labels verbatim.
When both raters always give the same single label, the kappa formula gives 0/0.
This script reports null by local convention. The Chapter 4 example returns 1.0.
"""
import argparse
import csv
import io
import json
import sys
from collections import Counter


BINARY_LABELS = {
    "pass": "pass", "1": "pass", "true": "pass", "yes": "pass", "p": "pass",
    "fail": "fail", "0": "fail", "false": "fail", "no": "fail", "f": "fail",
}


def cohen_kappa(pairs):
    """pairs: list of (label_a, label_b). Returns a dict of statistics."""
    n = len(pairs)
    if n == 0:
        return {"n": 0, "agree": 0, "percent_agreement": None,
                "p_chance": None, "kappa": None, "note": "no paired rows"}
    agree = sum(1 for a, b in pairs if a == b)
    p_o = agree / n
    ca = Counter(a for a, _ in pairs)
    cb = Counter(b for _, b in pairs)
    p_e = sum((ca[k] / n) * (cb[k] / n) for k in set(ca) | set(cb))
    out = {"n": n, "agree": agree, "percent_agreement": p_o, "p_chance": p_e}
    if p_e >= 1.0 - 1e-12:
        out["kappa"] = None
        out["note"] = "undefined: p_e = 1 (both raters used a single identical label)"
    else:
        out["kappa"] = (p_o - p_e) / (1.0 - p_e)
        out["note"] = ""
    return out


def read_groups(path, col_a, col_b, by, normalize=True):
    groups, skipped = {}, 0
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh, strict=True)
        columns = reader.fieldnames or []
        if len(set(columns)) != len(columns):
            raise ValueError("duplicate column names in CSV header")
        missing = [c for c in (col_a, col_b, by) if c is not None and c not in columns]
        if missing:
            raise ValueError(f"column(s) not in CSV: {', '.join(missing)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"wrong number of fields at CSV line {reader.line_num}")
            key = row[by].strip() if by else "(all)"
            if not key:
                raise ValueError(f"empty criterion {by!r} at CSV line {reader.line_num}")
            pairs = groups.setdefault(key, [])
            a, b = row[col_a].strip(), row[col_b].strip()
            if not a or not b:
                skipped += 1
                continue
            pair = (a.casefold(), b.casefold()) if normalize else (row[col_a], row[col_b])
            pairs.append(pair)
    if not groups:
        groups["(no criteria)" if by else "(all)"] = []
    if normalize:
        for key, pairs in groups.items():
            if all(a in BINARY_LABELS and b in BINARY_LABELS for a, b in pairs):
                groups[key] = [(BINARY_LABELS[a], BINARY_LABELS[b]) for a, b in pairs]
    return groups, skipped


def fmt(x, nd=4):
    return "n/a" if x is None else f"{x:.{nd}f}"


def render(results, skipped, fmt_name, by):
    if fmt_name == "json":
        return json.dumps({"skipped_rows": skipped, "criteria": results}, indent=2)
    cols = ["criterion", "n", "percent_agreement", "p_chance", "kappa", "note"]
    if fmt_name == "csv":
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(cols)
        for key, r in results.items():
            w.writerow([key, r["n"], fmt(r["percent_agreement"]), fmt(r["p_chance"]),
                        fmt(r["kappa"]), r["note"]])
        return buf.getvalue()
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for key, r in results.items():
        lines.append("| " + " | ".join([key, str(r["n"]), fmt(r["percent_agreement"]),
                                        fmt(r["p_chance"]), fmt(r["kappa"]), r["note"]]) + " |")
    lines.append("")
    lines.append(f"Rows skipped (empty rater cell): {skipped}")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--csv", required=True, help="input CSV path")
    p.add_argument("--a", required=True, help="column of rater A")
    p.add_argument("--b", required=True, help="column of rater B")
    p.add_argument("--by", help="criterion column; report each value separately")
    p.add_argument("--no-normalize", action="store_true", help="compare labels exactly as written")
    p.add_argument("--format", choices=["md", "csv", "json"], default="md")
    args = p.parse_args(argv)
    if args.a == args.b:
        p.error("--a and --b must name different rater columns")
    try:
        groups, skipped = read_groups(args.csv, args.a, args.b, args.by, normalize=not args.no_normalize)
    except (OSError, ValueError, csv.Error) as err:
        print(f"input error: {args.csv}: {err}", file=sys.stderr)
        return 2
    results = {}
    for key, pairs in sorted(groups.items()):
        result = cohen_kappa(pairs)
        if not args.no_normalize:
            # After read_groups, distinct aliases survive only in nonbinary groups.
            spellings = {s for pair in pairs for s in pair if s in BINARY_LABELS}
            if len(spellings) > len({BINARY_LABELS[s] for s in spellings}):
                result["note"] = "Nonbinary labels present. Binary aliases counted separately."
        results[key] = result
    sys.stdout.write(render(results, skipped, args.format, args.by) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
