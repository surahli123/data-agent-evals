#!/usr/bin/env python3
"""Pick N traces for human review from a JSONL file by a blend of three strategies.

    python3 sample_traces.py --traces traces.jsonl -n 50 --seed 0 \
        [--fail-field failed] [--score-field disagreement] [--mix 0.5,0.3,0.2]

Mix order is failure,uncertainty,random (default 0.5,0.3,0.2: a heuristic starting
point to retune, not a rule). Draw the random quota first from all deduplicated
traces, then fill failure and uncertainty in order. A trace is used once.
  failure      traces whose --fail-field is truthy (true, nonzero, "1"/"true"/"yes"/"fail"/"failed")
  uncertainty  highest --score-field first (--score-kind uncertainty, default), or
               closest to 0.5 first (--score-kind pass-rate)
  random       uniform draw from the full deduplicated population
A bucket short of eligible traces is topped up from the random pool; the report
shows requested, actual and backfilled counts per bucket.
Exact duplicates (same --id-field value, else identical JSON) are dropped first.
Selected traces go to stdout (or --out) as JSONL with an added "_bucket" key; the
report goes to stderr (or --report) as Markdown.
"""
import argparse
import json
import math
import random
import sys

TRUTHY = {"1", "true", "yes", "y", "fail", "failed"}
BUCKETS = ("failure", "uncertainty", "random")


def is_failed(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v != 0
    if isinstance(v, str):
        return v.strip().lower() in TRUTHY
    return False


def quotas(n, mix):
    """Largest-remainder split of n by mix; ties go to the earlier bucket."""
    total = sum(mix)
    exact = [round(n * m / total, 9) for m in mix]
    base = [math.floor(x) for x in exact]
    order = sorted(range(len(mix)), key=lambda i: (-(exact[i] - base[i]), i))
    for i in order[: n - sum(base)]:
        base[i] += 1
    return base


def dedup(records, id_field):
    seen, out, dropped = set(), [], 0
    for rec in records:
        if id_field and id_field in rec:
            key = ("id", json.dumps(rec[id_field], sort_keys=True))
        else:
            key = ("rec", json.dumps(rec, sort_keys=True))
        if key in seen:
            dropped += 1
            continue
        seen.add(key)
        out.append(rec)
    return out, dropped


def uncertainty_rank(rec, field, kind):
    v = rec.get(field)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v if kind == "uncertainty" else -abs(v - 0.5)


def sample(records, n, mix, seed, fail_field, score_field, score_kind="uncertainty",
           id_field=None):
    rng = random.Random(seed)
    records, dropped = dedup(records, id_field)
    n = min(n, len(records))
    want = dict(zip(BUCKETS, quotas(n, mix)))
    chosen, used = [], set()

    def take(bucket, pool, k):
        got = 0
        for i in pool:
            if got >= k:
                break
            if i in used:
                continue
            used.add(i)
            chosen.append((i, bucket))
            got += 1
        return got

    idx = range(len(records))
    failing = [i for i in idx if is_failed(records[i].get(fail_field))]
    rng.shuffle(failing)
    take("random", rng.sample(idx, want["random"]), want["random"])
    got_fail = take("failure", failing, want["failure"])

    scored = [(uncertainty_rank(records[i], score_field, score_kind), rng.random(), i)
              for i in idx if i not in used]
    scored = [t for t in scored if t[0] is not None]
    scored.sort(key=lambda t: (-t[0], t[1], t[2]))
    got_unc = take("uncertainty", [t[2] for t in scored], want["uncertainty"])

    need_backfill = (want["failure"] - got_fail) + (want["uncertainty"] - got_unc)
    backfilled = 0
    if need_backfill:
        rest = [i for i in idx if i not in used]
        backfilled = take("random", rng.sample(rest, need_backfill), need_backfill)

    report = {
        "n_requested": n, "n_returned": len(chosen), "duplicates_dropped": dropped,
        "seed": seed, "buckets": {
            "failure": {"requested": want["failure"], "actual": got_fail},
            "uncertainty": {"requested": want["uncertainty"], "actual": got_unc},
            "random": {"requested": want["random"], "actual": want["random"] + backfilled,
                       "backfilled": backfilled},
        },
    }
    selected = [dict(records[i], _bucket=b) for i, b in chosen]
    return selected, report


def render_report(r):
    lines = [f"Sampled {r['n_returned']} of {r['n_requested']} requested "
             f"(duplicates dropped: {r['duplicates_dropped']}, seed {r['seed']})", "",
             "| bucket | requested | actual | share |", "|---|---|---|---|"]
    tot = max(r["n_returned"], 1)
    for b, v in r["buckets"].items():
        extra = f" (incl. {v['backfilled']} backfill)" if v.get("backfilled") else ""
        lines.append(f"| {b} | {v['requested']} | {v['actual']}{extra} | {v['actual'] / tot:.2f} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--traces", required=True, help="input JSONL")
    p.add_argument("-n", type=int, required=True, help="number of traces to select")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--mix", default="0.5,0.3,0.2", help="failure,uncertainty,random weights")
    p.add_argument("--fail-field", default="failed")
    p.add_argument("--score-field", default="score")
    p.add_argument("--score-kind", choices=["uncertainty", "pass-rate"], default="uncertainty")
    p.add_argument("--id-field", help="field used to detect duplicate traces")
    p.add_argument("--out", help="write selected JSONL here instead of stdout")
    p.add_argument("--report", help="write the Markdown report here instead of stderr")
    args = p.parse_args(argv)
    if args.n < 1:
        print("error: -n must be at least 1", file=sys.stderr)
        return 2
    try:
        mix = [float(x) for x in args.mix.split(",")]
        if len(mix) != 3 or min(mix) < 0 or sum(mix) <= 0:
            raise ValueError
    except ValueError:
        print("error: --mix needs three non-negative numbers, e.g. 0.5,0.3,0.2", file=sys.stderr)
        return 2
    with open(args.traces, encoding="utf-8") as fh:
        records = [json.loads(line) for line in fh if line.strip()]
    selected, report = sample(records, args.n, mix, args.seed, args.fail_field,
                              args.score_field, args.score_kind, args.id_field)
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in selected)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(body)
    else:
        sys.stdout.write(body)
    text = render_report(report)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    else:
        sys.stderr.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
