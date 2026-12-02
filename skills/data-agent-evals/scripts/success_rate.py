#!/usr/bin/env python3
"""Estimate production pass and failure rates from an imperfect binary judge.

    python3 success_rate.py --test test.csv --unlabeled prod.csv
    python3 success_rate.py --test test.csv --unlabeled prod.csv --format md

--test       CSV with columns human,judge (Pass/Fail or 1/0): held-out labeled pairs.
--unlabeled  CSV with column judge: judge verdicts on traces without human labels.

Theta is the production pass rate under the human criterion. With held-out
judge TPR/TNR and observed judge pass fraction p_obs, the Rogan-Gladen
estimate is (p_obs + TNR - 1) / (TPR + TNR - 1), clipped to [0, 1].
For defect prevalence, read the failure rate (1 - theta) for that criterion.
If the pass interval is [L, U], the failure interval is [1 - U, 1 - L].

The bootstrap redraws labeled pairs while holding the production sample fixed.
Each estimate is clipped to [0, 1]. A draw with a missing human class or a
denominator below 0.05 is skipped. B_used counts the draws in the interval.
Exit 0 writes JSON (default) or Markdown to stdout. Exit 2 reports invalid
input or an unusable correction on stderr.
"""
import argparse
import csv
import json
import random
import sys
from fractions import Fraction

MIN_DENOM = Fraction(1, 20)
DEFAULT_LEVEL = 0.95
POS = {"pass", "1", "true", "yes", "p"}
NEG = {"fail", "0", "false", "no", "f"}


class Refusal(Exception):
    pass


def parse_label(raw, where):
    v = (raw or "").strip().lower()
    if v in POS:
        return 1
    if v in NEG:
        return 0
    raise Refusal(f"unrecognised label {raw!r} in {where} (use Pass/Fail or 1/0)")


def read_label_rows(path, columns):
    try:
        with open(path, newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh, strict=True)
            header = reader.fieldnames or []
            if len(set(header)) != len(header):
                raise Refusal(f"input error: {path}: duplicate CSV column name")
            for col in columns:
                if col not in header:
                    raise Refusal(f"column {col!r} not found in {path}")
            for row in reader:
                if None in row or None in row.values():
                    raise Refusal(f"input error: {path} at line {reader.line_num}: "
                                  "CSV row has a different field count than the header")
                yield tuple(parse_label(row[col], f"{path}:{col}") for col in columns)
    except (UnicodeDecodeError, csv.Error) as e:
        raise Refusal(f"input error: cannot read {path} as UTF-8 CSV: {e}") from e


def read_col(path, col):
    return [row[0] for row in read_label_rows(path, (col,))]


def read_pairs(path):
    return list(read_label_rows(path, ("human", "judge")))


def rates(pairs):
    """Return (tpr, tnr) or None when the sample lacks a Pass or a Fail human label."""
    pos = sum(1 for h, _ in pairs if h == 1)
    neg = len(pairs) - pos
    if pos == 0 or neg == 0:
        return None
    tp = sum(1 for h, j in pairs if h == 1 and j == 1)
    tn = sum(1 for h, j in pairs if h == 0 and j == 0)
    return Fraction(tp, pos), Fraction(tn, neg)


def clip01(x):
    return min(1.0, max(0.0, x))


def percentile(sorted_vals, q):
    """Linear-interpolation percentile, q in [0, 100]."""
    k = (len(sorted_vals) - 1) * q / 100.0
    lo = int(k)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def bootstrap_argument_error(B, level):
    if not 0 < level < 1:
        return "--level must be strictly between 0 and 1"
    if B < 1:
        return "--B must be at least 1"


def estimate(test_pairs, unlabeled, B=20000, seed=0, level=DEFAULT_LEVEL):
    error = bootstrap_argument_error(B, level)
    if error:
        raise Refusal(error)
    r = rates(test_pairs)
    if r is None:
        raise Refusal("test set needs at least one human Pass and one human Fail")
    if not unlabeled:
        raise Refusal("no unlabeled judge verdicts")
    tpr, tnr = r
    denom = tpr + tnr - 1
    if denom < MIN_DENOM:
        raise Refusal(f"judge too weak for correction: TPR + TNR - 1 = {float(denom):.4f} "
                      f"< {float(MIN_DENOM)}; do not use the corrected estimate")
    p_obs = sum(unlabeled) / len(unlabeled)
    theta = clip01((p_obs - (1 - tnr)) / denom)

    rng = random.Random(seed)
    n = len(test_pairs)
    samples = []
    for _ in range(B):
        boot = rng.choices(test_pairs, k=n)
        rb = rates(boot)
        if rb is None:
            continue
        d = rb[0] + rb[1] - 1
        if d < MIN_DENOM:
            continue
        samples.append(clip01((p_obs - (1 - rb[1])) / d))
    if not samples:
        raise Refusal("no valid bootstrap resamples; check the test set")
    samples.sort()
    tail = (1.0 - level) / 2.0 * 100.0
    lower = percentile(samples, tail)
    upper = percentile(samples, 100.0 - tail)
    return {
        "pass_rate": theta,
        "failure_rate": 1.0 - theta,
        "pass_rate_ci": [lower, upper],
        "failure_rate_ci": [1.0 - upper, 1.0 - lower],
        "theta_hat": theta,
        "ci_lower": lower,
        "ci_upper": upper,
        "ci_level": level,
        "tpr": float(tpr),
        "tnr": float(tnr),
        "denominator": float(denom),
        "p_obs": p_obs,
        "n_test": n,
        "n_test_pass": sum(1 for h, _ in test_pairs if h == 1),
        "n_test_fail": sum(1 for h, _ in test_pairs if h == 0),
        "n_unlabeled": len(unlabeled),
        "B": B,
        "B_used": len(samples),
        "seed": seed,
    }


def render_markdown(result):
    lines = [f"| metric | estimate | {100 * result['ci_level']:g}% CI |",
             "|---|---:|---|"]
    for key in ("pass_rate", "failure_rate"):
        lower, upper = result[key + "_ci"]
        lines.append(f"| {key.replace('_', ' ')} | {result[key]:.4f} | [{lower:.4f}, {upper:.4f}] |")
    return "\n".join(lines)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--test", required=True, help="CSV with columns human,judge")
    p.add_argument("--unlabeled", required=True, help="CSV with column judge")
    p.add_argument("--B", type=int, default=20000, help="bootstrap resamples (default 20000)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--level", type=float, default=DEFAULT_LEVEL, help="CI level (default 0.95)")
    p.add_argument("--format", choices=["json", "md"], default="json", help="output format (default json)")
    args = p.parse_args(argv)
    error = bootstrap_argument_error(args.B, args.level)
    if error:
        p.error(error)
    try:
        result = estimate(read_pairs(args.test), read_col(args.unlabeled, "judge"),
                          B=args.B, seed=args.seed, level=args.level)
    except Refusal as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(render_markdown(result) if args.format == "md" else json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
