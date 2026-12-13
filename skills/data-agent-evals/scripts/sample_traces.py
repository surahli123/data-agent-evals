#!/usr/bin/env python3
"""Pick N traces for human review from a JSONL file by a blend of three strategies.

    python3 sample_traces.py --traces traces.jsonl -n 50 --seed 0 \
        [--fail-field failed] [--score-field disagreement] [--mix 0.5,0.3,0.2] [--id-field event_id]

Mix order is failure,uncertainty,random. The default 50/30/20 is the book's
starting split, a heuristic [B10-034]. Each input record counts as an event, even
when its content repeats. With --id-field, keep the first record for each stable
event ID and keep every record whose ID is missing, null or blank.
Use JSON strings for high-precision IDs with or without --id-field. Only
--id-field rejects IDs that would lose precision. Otherwise they can round silently.
Draw the random quota first, then fill failure and uncertainty in order.
  failure      traces whose --fail-field is truthy (true, nonzero, "1"/"true"/"yes"/"fail"/"failed")
  uncertainty  highest --score-field first (--score-kind uncertainty, default), or
               closest to 0.5 first (--score-kind pass-rate)
  random       uniform draw without replacement from the full event population
A bucket short of eligible traces is topped up from the random pool; the report
shows requested, actual and backfilled counts per bucket.
Selected traces go to stdout (or --out) as JSONL. Each row has a "_bucket" label
and "_population_sample", true only for the initial random draw. The Markdown
report goes to stderr (or --report).
"""
import argparse
import json
import math
import random
import sys
from decimal import Decimal, InvalidOperation, localcontext
from itertools import count

TRUTHY = {"1", "true", "yes", "y", "fail", "failed"}
BUCKETS = ("failure", "uncertainty", "random")
DEFAULT_MIX = (0.5, 0.3, 0.2)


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
    scale = max(mix)
    weights = [m / scale for m in mix]
    total = sum(weights)
    exact = [round(n * w / total, 9) for w in weights]
    base = [math.floor(x) for x in exact]
    order = sorted(range(len(mix)), key=lambda i: (-(exact[i] - base[i]), i))
    for i in order[: n - sum(base)]:
        base[i] += 1
    return base


def dedup(records, id_field):
    if id_field is None:
        return records, 0
    seen, out = set(), []
    for rec in records:
        event_id = rec.get(id_field)
        if event_id is not None and not (isinstance(event_id, str) and not event_id.strip()):
            key = json.dumps(event_id, sort_keys=True)
            if key in seen:
                continue
            seen.add(key)
        out.append(rec)
    return out, len(records) - len(out)


def uncertainty_rank(rec, field, kind):
    v = rec.get(field)
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v if kind == "uncertainty" else -abs(v - 0.5)


def sample(records, n, mix, seed, fail_field, score_field, score_kind="uncertainty",
           id_field=None):
    rng = random.Random(seed)
    records, dropped = dedup(records, id_field)
    available = len(records)
    want = dict(zip(BUCKETS, quotas(min(n, available), mix)))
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
    population_draw = rng.sample(idx, want["random"])
    take("random", population_draw, len(population_draw))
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
        "n_requested": n, "n_available": available, "n_returned": len(chosen),
        "shortfall": n - len(chosen), "duplicates_dropped": dropped, "id_field": id_field,
        "seed": seed, "buckets": {
            "failure": {"requested": want["failure"], "actual": got_fail},
            "uncertainty": {"requested": want["uncertainty"], "actual": got_unc},
            "random": {"requested": want["random"], "actual": want["random"] + backfilled,
                       "backfilled": backfilled},
        },
    }
    population_indices = set(population_draw)
    selected = [dict(records[i], _bucket=b, _population_sample=i in population_indices)
                for i, b in chosen]
    return selected, report


def render_report(r):
    baseline = r["buckets"]["random"]["actual"] - r["buckets"]["random"]["backfilled"]
    first_random = next(n for n in count(1) if quotas(n, DEFAULT_MIX)[2] > 0)
    mode = ("kept every input record" if r["id_field"] is None else
            f"deduplicated by stable event ID field `{r['id_field']}`")
    lines = [f"Requested {r['n_requested']}, available {r['n_available']} ({mode}), "
             f"returned {r['n_returned']}, shortfall {r['shortfall']} "
             f"(duplicates dropped: {r['duplicates_dropped']}, seed {r['seed']}).", "",
             "Only the initial random bucket supports a population estimate "
             f"(`_population_sample=true`, n={baseline}). "
             "You decide how many random rows you need for a meaningful population estimate. "
             "If the draw is too small, increase `-n` or the random weight in `--mix`.", "",
             f"With the default mix, the first random seat is at `-n {first_random}` "
             f"with at least {first_random} available records. "
             "For a smaller batch, use `--mix 0,0,1` for a fully random draw.", "",
             "| bucket | requested | actual | share |", "|---|---|---|---|"]
    tot = max(r["n_returned"], 1)
    for b, v in r["buckets"].items():
        extra = f" (incl. {v['backfilled']} backfill)" if v.get("backfilled") else ""
        lines.append(f"| {b} | {v['requested']} | {v['actual']}{extra} | {v['actual'] / tot:.2f} |")
    if baseline == 0:
        lines.extend(["", "Population estimate unavailable because the initial draw is empty."])
    return "\n".join(lines) + "\n"


def reject_json_constant(value):
    raise ValueError(f"{value} is not a JSON number")


def parse_finite_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise ValueError(f"{token} exceeds the finite float range")
    return value


def check_id_precision(line, field, value):
    # Only numbers with a decimal point or exponent (also inside composite IDs)
    # can lose digits in the JSON key used by dedup().
    if not isinstance(value, (float, list, dict)):
        return
    with localcontext() as context:
        # Exponents outside Decimal's range yield NaN. They only fail the
        # comparison if they occur in the ID itself.
        context.traps[InvalidOperation] = False
        original = json.loads(line, parse_float=Decimal)[field]
        serialized = json.loads(json.dumps(value), parse_float=Decimal)
    if original != serialized:
        raise ValueError(f"{field!r} would lose precision, use a string ID")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--traces", required=True, help="input JSONL")
    p.add_argument("-n", type=int, required=True, help="number of traces to select")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--mix", default=",".join(map(str, DEFAULT_MIX)),
                   help="failure,uncertainty,random weights")
    p.add_argument("--fail-field", default="failed")
    p.add_argument("--score-field", default="score")
    p.add_argument("--score-kind", choices=["uncertainty", "pass-rate"], default="uncertainty")
    p.add_argument("--id-field", help="stable event ID field for deduplication "
                   "(use strings for high-precision IDs)")
    p.add_argument("--out", help="write selected JSONL here instead of stdout")
    p.add_argument("--report", help="write the Markdown report here instead of stderr")
    args = p.parse_args(argv)
    if args.n < 1:
        print("error: -n must be at least 1", file=sys.stderr)
        return 2
    try:
        mix = [float(x) for x in args.mix.split(",")]
        if len(mix) != 3 or any(w < 0 or not math.isfinite(w) for w in mix) or not any(mix):
            raise ValueError
    except ValueError:
        print("error: --mix needs three finite, non-negative weights with at least one positive",
              file=sys.stderr)
        return 2
    records = []
    with open(args.traces, "rb") as fh:
        for line_number, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                raw = line.decode("utf-8")
                record = json.loads(raw, parse_float=parse_finite_float,
                                    parse_constant=reject_json_constant)
                if not isinstance(record, dict):
                    raise ValueError("expected a JSON object for a trace")
                if args.id_field is not None:
                    check_id_precision(raw, args.id_field, record.get(args.id_field))
            except ValueError as exc:
                print(f"error: {args.traces}, line {line_number}: invalid JSONL: {exc}",
                      file=sys.stderr)
                return 2
            records.append(record)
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
