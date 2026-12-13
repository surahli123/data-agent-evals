#!/usr/bin/env python3
"""Compare two models on shared tasks using a paired bootstrap.

    python3 scripts/compare_runs.py --runs runs.csv --a baseline --b candidate

Supply one UTF-8 CSV row per (task, model, trial), with a binary pass label.
Trial IDs are local to each model and task. Each shared task has equal weight
in the pass rates and B-minus-A difference. The interval covers task sampling
and trial-to-trial variation. Each draw resamples shared tasks with replacement.
For each occurrence of a task, resample each model's trials independently with
replacement and subtract A's pass rate from B's.

A group reports "insufficient trials" if no shared task has at least three
trials for each model, or if every model's outcomes are constant within each
task. The interval is still shown, including when it collapses to a point.

An optional category column splits the same comparison by task type. Blank
cost and latency_s cells are missing observations. The equal-task mean averages
each model's per-task means. It is unavailable if that model lacks measurements
for any shared task in the group. Raw trial means, medians and observation counts
use all recorded values for that model on the group's shared tasks.

compare_runs.py imports helpers from success_rate.py in the same folder.
Keep both scripts together when copying them.

Exit codes: 0 for a report or help, 2 for invalid arguments or input.
"""
import argparse
import csv
import json
import math
import random
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from fractions import Fraction
from html import escape
from pathlib import Path
from statistics import mean, median

# Isolated Python omits the script directory from its import path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from success_rate import DEFAULT_LEVEL, Refusal, bootstrap_argument_error, parse_label


@dataclass
class Task:
    category: str = ""
    runs: dict = field(default_factory=dict)  # model -> trial ID -> measurements


def read_runs(path, models):
    tasks = defaultdict(Task)
    with open(path, encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        header = reader.fieldnames or []
        missing = sorted({"task", "model", "trial", "pass"} - set(header))
        if missing:
            raise ValueError(f"missing CSV columns: {', '.join(missing)}")
        if len(set(header)) != len(header):
            raise ValueError("duplicate CSV column name")
        has_category = "category" in header
        metrics = [key for key in ("cost", "latency_s") if key in header]
        for row in reader:
            where = f"CSV line {reader.line_num}"
            if None in row or None in row.values():
                raise ValueError(f"{where}: field count differs from the header")
            task, model, trial = (row[key].strip() for key in ("task", "model", "trial"))
            if not (task and model and trial):
                raise ValueError(f"{where}: task, model and trial must each have a value")
            run = {"pass": parse_label(row["pass"], where)}
            for key in metrics:
                cell = row[key].strip()
                if cell:
                    try:
                        value = float(cell)
                    except ValueError:
                        raise ValueError(f"{where}: invalid {key} value {cell!r}") from None
                    if not math.isfinite(value):
                        raise ValueError(f"{where}: {key} must be finite")
                    # A negative significand stays negative even if float() underflows to -0.0.
                    if cell.startswith("-") and Decimal(cell.lower().partition("e")[0]) < 0:
                        raise ValueError(f"{where}: {key} must be non-negative")
                    run[key] = value
            if model not in models:
                continue
            item = tasks[task]
            category = row.get("category", "").strip()
            if category:
                if item.category and item.category != category:
                    raise ValueError(f"{where}: conflicting categories for task {task!r}")
                item.category = category
            trials = item.runs.setdefault(model, {})
            if trial in trials:
                raise ValueError(f"{where}: duplicate trial {trial!r} for {task!r}, {model!r}")
            trials[trial] = run
    return tasks, has_category, metrics


def paired_interval(task_pairs, B, seed, level):
    """Each task pair contains the sorted binary trial outcomes for A and B."""
    # Use the same trial draws in either direction, then orient the interval.
    trials_a, trials_b = zip(*task_pairs)
    reverse = trials_a > trials_b
    if reverse:
        task_pairs = list(zip(trials_b, trials_a))
    # Exact units keep cancelling trial rates at zero when computing the verdict.
    scale = 1
    for pair in task_pairs:
        for labels in pair:
            scale *= len(labels) // math.gcd(scale, len(labels))
    rng = random.Random(seed)

    def resample_rate(labels):
        if labels[0] == labels[-1]:
            return labels[0] * scale  # Every trial has the same outcome.
        count = len(labels)
        return sum(rng.choices(labels, k=count)) * (scale // count)

    n = len(task_pairs)
    totals = []
    for _ in range(B):
        drawn = rng.choices(task_pairs, k=n)
        totals.append(sum(resample_rate(b) - resample_rate(a) for a, b in drawn))
    if trials_a == trials_b:
        # Swapping identical empirical distributions gives either sign equal weight.
        totals += [-total for total in totals]
    totals.sort()

    def percentile(q):
        index, weight = divmod(q * (len(totals) - 1), 1)
        lower = totals[index]
        upper = totals[min(index + 1, len(totals) - 1)]
        return float((lower + weight * (upper - lower)) / (scale * n))

    tail = (1 - Fraction(str(level))) / 2
    low, high = percentile(tail), percentile(1 - tail)
    return [-high, -low] if reverse else [low, high]


def metric_summary(trials, key):
    by_task = [[run[key] for run in group if key in run] for group in trials]
    values = sorted(value for group in by_task for value in group)
    n = len(values)
    return {
        "mean": mean(mean(group) for group in by_task) if by_task and all(by_task) else None,
        "trial_mean": mean(values) if n else None,
        # mean() handles two large middle values without overflowing their sum.
        "median": mean(values[(n - 1) // 2:n // 2 + 1]) if n else None,
        "n_observations": n,
    }


def summarize(tasks, a, b, metrics, B, seed, level):
    shared = [tasks[key] for key in sorted(tasks) if len(tasks[key].runs) == 2]
    result = {"n_tasks": len(shared), "trials": {}, "dropped_tasks": {}}
    rates = {}
    outcomes = {}
    for model in (a, b):
        trials = [task.runs[model].values() for task in shared]
        counts = [len(group) for group in trials]
        result["trials"][model] = {
            "min": min(counts, default=None), "median": median(counts) if counts else None,
            "max": max(counts, default=None),
        }
        result["dropped_tasks"][model] = sorted(
            key for key, task in tasks.items() if len(task.runs) == 1 and model in task.runs)
        outcomes[model] = [sorted(run["pass"] for run in group) for group in trials]
        rates[model] = [Fraction(sum(labels), len(labels)) for labels in outcomes[model]]
        for key in metrics:
            result.setdefault(key, {})[model] = metric_summary(trials, key)

    result.update(rate_a=None, rate_b=None, difference=None, ci=None, verdict=None)
    if shared:
        differences = [rb - ra for ra, rb in zip(rates[a], rates[b])]
        task_pairs = list(zip(outcomes[a], outcomes[b]))
        low, high = paired_interval(task_pairs, B, seed, level)
        enough_trials = any(len(left) >= 3 and len(right) >= 3 for left, right in task_pairs)
        has_variation = any(labels[0] != labels[-1] for pair in task_pairs for labels in pair)
        verdict = "no clear difference"
        if not enough_trials or not has_variation:
            verdict = "insufficient trials"
        elif low > 0:
            verdict = "B better"
        elif high < 0:
            verdict = "A better"
        result.update(rate_a=float(mean(rates[a])), rate_b=float(mean(rates[b])),
                      difference=float(mean(differences)), ci=[low, high], verdict=verdict)
    return result


def compare(args):
    tasks, has_category, metrics = read_runs(args.runs, (args.a, args.b))

    def summary(group):
        return summarize(group, args.a, args.b, metrics, args.B, args.seed, args.level)

    overall = summary(tasks)
    if not overall["n_tasks"]:
        raise ValueError(f"no shared tasks for {args.a!r} and {args.b!r}")
    report = {"a": args.a, "b": args.b, "B": args.B, "seed": args.seed,
              "level": args.level, "overall": overall}
    if has_category:
        groups = defaultdict(dict)
        for key, task in tasks.items():
            groups[task.category][key] = task
        report["categories"] = {name: summary(groups[name]) for name in sorted(groups)}
    return report


def markdown_cell(value):
    return "<br>".join(escape(str(value)).replace("\\", "\\\\").replace("|", "\\|").splitlines())


def table_row(values):
    return "| " + " | ".join(map(markdown_cell, values)) + " |"


def number(value):
    return "n/a" if value is None else f"{value:.6g}"


def render_markdown(report):
    a, b, overall = report["a"], report["b"], report["overall"]
    groups = [("Overall", overall)]
    groups.extend((f"Category {name or '(uncategorized)'}", group)
                  for name, group in report.get("categories", {}).items())
    lines = [f"A = {markdown_cell(a)}, B = {markdown_cell(b)}", "",
             table_row(["Group", "Shared tasks", "A pass rate", "B pass rate", "B − A",
                        f"{report['level'] * 100:g}% CI", "Verdict"]),
             "|" + "---|" * 7]
    for name, group in groups:
        ci = group["ci"]
        interval = f"[{number(ci[0])}, {number(ci[1])}]" if ci else "n/a"
        lines.append(table_row([name, group["n_tasks"], number(group["rate_a"]),
                                number(group["rate_b"]), number(group["difference"]), interval,
                                group["verdict"] or "no shared tasks"]))
    metrics = [key for key in ("cost", "latency_s") if key in overall]
    header = ["Group", "Model", "Trials per shared task (min / median / max)", "Dropped tasks"]
    for key in metrics:
        header.extend([f"Equal-task mean {key}", f"Raw trial mean {key}",
                       f"Trial median {key}", f"{key} observations"])
    lines.extend(["", table_row(header), "|" + "---|" * len(header)])
    for name, group in groups:
        for model in (a, b):
            counts = group["trials"][model]
            trials = " / ".join(number(counts[k]) for k in ("min", "median", "max"))
            dropped = group["dropped_tasks"][model]
            drop_summary = f"{len(dropped)}: {', '.join(dropped)}" if dropped else "0"
            row = [name, model, trials, drop_summary]
            for key in metrics:
                metric = group[key][model]
                row.extend([number(metric["mean"]), number(metric["trial_mean"]),
                            number(metric["median"]), metric["n_observations"]])
            lines.append(table_row(row))
    if metrics:
        lines.extend(["", "An equal-task mean needs a recorded value on every shared task."])
    if any(group["verdict"] == "insufficient trials" for _, group in groups):
        lines.extend(["", "With insufficient trials, even an interval excluding zero cannot establish a winner. "
                      "A verdict needs at least three trials per model on one shared task and some "
                      "within-task variation. Once both conditions hold, an interval containing zero "
                      "gives no clear difference."])
    lines.extend(["", overall["verdict"]])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", required=True, help="UTF-8 CSV of task, model, trial and pass")
    parser.add_argument("--a", required=True, help="baseline model name")
    parser.add_argument("--b", required=True, help="candidate model name")
    parser.add_argument("--B", type=int, default=20000, help="bootstrap draws (default 20000)")
    parser.add_argument("--seed", type=int, default=0, help="bootstrap seed (default 0)")
    parser.add_argument("--level", type=float, default=DEFAULT_LEVEL, help="CI level (default 0.95)")
    parser.add_argument("--format", choices=("md", "json"), default="md")
    args = parser.parse_args(argv)
    if args.a == args.b:
        parser.error("--a and --b must name different models")
    error = bootstrap_argument_error(args.B, args.level)
    if error:
        parser.error(error)
    try:
        report = compare(args)
    except (OSError, csv.Error, ValueError, Refusal) as err:
        print(f"input error in {args.runs}: {err}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, allow_nan=False) if args.format == "json" else render_markdown(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
