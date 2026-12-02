#!/usr/bin/env python3
"""Bias-corrected success rate from an imperfect binary judge (Rogan-Gladen).

    python3 success_rate.py --test test.csv --unlabeled prod.csv [--B 20000] [--seed 0]

--test       CSV with columns human,judge (Pass/Fail or 1/0): held-out labeled pairs.
--unlabeled  CSV with column judge: judge verdicts on traces without human labels.

Steps: TPR and TNR on the test pairs; p_obs on the unlabeled verdicts;
theta_hat = (p_obs + TNR - 1) / (TPR + TNR - 1), clipped to [0, 1].
CI: resample the test (human, judge) pairs with replacement B times, recompute
TPR*, TNR* and theta*; p_obs stays fixed. Resamples with no Pass or no Fail
human label, or with TPR* + TNR* - 1 below the minimum, are skipped and counted.
Exit 2 (message on stderr, no JSON) when the correction is not usable.
Output: JSON on stdout.
"""
import argparse
import csv
import json
import random
import sys

MIN_DENOM = 0.05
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


def read_col(path, col):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        if col not in (reader.fieldnames or []):
            raise Refusal(f"column {col!r} not found in {path}")
        return [parse_label(r[col], f"{path}:{col}") for r in reader]


def read_pairs(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        for c in ("human", "judge"):
            if c not in (reader.fieldnames or []):
                raise Refusal(f"column {c!r} not found in {path}")
        return [(parse_label(r["human"], f"{path}:human"),
                 parse_label(r["judge"], f"{path}:judge")) for r in reader]


def rates(pairs):
    """Return (tpr, tnr) or None when the sample lacks a Pass or a Fail human label."""
    pos = sum(1 for h, _ in pairs if h == 1)
    neg = len(pairs) - pos
    if pos == 0 or neg == 0:
        return None
    tp = sum(1 for h, j in pairs if h == 1 and j == 1)
    tn = sum(1 for h, j in pairs if h == 0 and j == 0)
    return tp / pos, tn / neg


def clip01(x):
    return min(1.0, max(0.0, x))


def percentile(sorted_vals, q):
    """Linear-interpolation percentile, q in [0, 100]."""
    k = (len(sorted_vals) - 1) * q / 100.0
    lo = int(k)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (sorted_vals[hi] - sorted_vals[lo]) * (k - lo)


def estimate(test_pairs, unlabeled, B=20000, seed=0, level=0.95):
    r = rates(test_pairs)
    if r is None:
        raise Refusal("test set needs at least one human Pass and one human Fail")
    if not unlabeled:
        raise Refusal("no unlabeled judge verdicts")
    tpr, tnr = r
    denom = tpr + tnr - 1.0
    if denom < MIN_DENOM:
        raise Refusal(f"judge too weak for correction: TPR + TNR - 1 = {denom:.4f} "
                      f"< {MIN_DENOM}; do not use the corrected estimate")
    p_obs = sum(unlabeled) / len(unlabeled)
    theta = clip01((p_obs + tnr - 1.0) / denom)

    rng = random.Random(seed)
    n = len(test_pairs)
    samples = []
    for _ in range(B):
        boot = rng.choices(test_pairs, k=n)
        rb = rates(boot)
        if rb is None:
            continue
        d = rb[0] + rb[1] - 1.0
        if d < MIN_DENOM:
            continue
        samples.append(clip01((p_obs + rb[1] - 1.0) / d))
    if not samples:
        raise Refusal("no valid bootstrap resamples; check the test set")
    samples.sort()
    tail = (1.0 - level) / 2.0 * 100.0
    return {
        "theta_hat": theta,
        "ci_lower": percentile(samples, tail),
        "ci_upper": percentile(samples, 100.0 - tail),
        "ci_level": level,
        "tpr": tpr,
        "tnr": tnr,
        "denominator": denom,
        "p_obs": p_obs,
        "n_test": n,
        "n_test_pass": sum(1 for h, _ in test_pairs if h == 1),
        "n_test_fail": sum(1 for h, _ in test_pairs if h == 0),
        "n_unlabeled": len(unlabeled),
        "B": B,
        "B_used": len(samples),
        "seed": seed,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--test", required=True, help="CSV with columns human,judge")
    p.add_argument("--unlabeled", required=True, help="CSV with column judge")
    p.add_argument("--B", type=int, default=20000, help="bootstrap resamples (default 20000)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--level", type=float, default=0.95, help="CI level (default 0.95)")
    args = p.parse_args(argv)
    if not 0 < args.level < 1:
        p.error("--level must be strictly between 0 and 1")
    if args.B < 1:
        p.error("--B must be at least 1")
    try:
        result = estimate(read_pairs(args.test), read_col(args.unlabeled, "judge"),
                          B=args.B, seed=args.seed, level=args.level)
    except Refusal as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"refused: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
