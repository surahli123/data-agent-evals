"""python3 -B -S demo.py [--check | --rehash]"""
import argparse
import json

from adjudicate import FAIL, PASS, REVIEW, evaluate
from benchmark import (GAP, OUT, PENDING, SCORE, audit, build, check_case_ids, clear_audit, counts_for,
                       main_ids, require_choice, require_fields, routing_controls)
from validation import (ROOT, SNAPSHOT_FILE, case_id_changes, load, read, rehash_snapshot, sql_controls,
                        validate_sql, verify_manifest)

SNAPSHOT = {
    "evidence/examples.json", "adjudicate.py", "benchmark.py", "validation.py", "demo.py",
    "inputs/candidates.json", "inputs/slack.json", "inputs/library.json",
    "evidence/inventory.json", "evidence/access.json", "evidence/rules.json",
    "evidence/classification.json", "evidence/rubrics.json", "evidence/replies.json", "sql/dashboard.sql",
}
LABELS = {SCORE: "Scorable", GAP: "Knowledge source gap", PENDING: "Pending", OUT: "Other exclusions"}


def check_answer(path, cid, answer, claims, target, cases, records):
    location = f"{path} case {cid} answer {answer!r}"
    require_choice(target, (PASS, FAIL, REVIEW), "verdict", location)
    item = {"case": cid, "claims": claims, "confirmed": True}
    try:
        verdict = evaluate(item, cases, records)
    except ValueError as error:
        raise ValueError(f"{location}: check the case ID and claims. {error}") from error
    if verdict["decision"] != target:
        raise ValueError(f"{location}: expected {target}, got {verdict['decision']}. "
                         "Check the claims and expected verdict")
    return verdict


def check_rubrics(rubrics, cases, records):
    path = "evidence/rubrics.json"
    for cid, rubric in rubrics.items():
        location = f"{path} case {cid}"
        require_fields(rubric, ("criteria", "pass", "fail", "claims"), location, optional=())
        for key in ("pass", "fail"):
            if not isinstance(rubric[key], list):
                raise ValueError(f"{location}: {key} must be a list")
        if not isinstance(rubric["claims"], dict):
            raise ValueError(f"{location}: map each answer to its claims")
        answers = [(answer, PASS) for answer in rubric["pass"]]
        for pair in rubric["fail"]:
            if not isinstance(pair, list) or len(pair) != 2 or not all(pair):
                raise ValueError(f"{location}: give a fail answer and reason for {pair!r}")
            answers.append((pair[0], FAIL))
        claims = rubric["claims"]
        seen = set()
        for answer, target in answers:
            if not isinstance(answer, str) or not answer.strip():
                raise ValueError(f"{location}: replace {answer!r} with a nonblank answer")
            if answer in seen:
                raise ValueError(f"{location}: remove duplicate answer {answer!r}")
            seen.add(answer)
            if answer not in claims:
                raise ValueError(f"{location}: add claims for answer {answer!r}")
            check_answer(path, cid, answer, claims[answer], target, cases, records)
        extra = sorted(set(claims) - seen)
        if extra:
            raise ValueError(f"{location}: remove extra claims for answers {extra}")
        if not rubric["criteria"] or not rubric["pass"] or not rubric["fail"]:
            raise ValueError(f"{location}: provide criteria and both pass and fail answers")


def check_examples(scorable, cases, records):
    path = "evidence/examples.json"
    decisions = []
    coverage = {cid: {PASS: set(), FAIL: set()} for cid in scorable}
    for row in load(path):
        if not isinstance(row, list) or len(row) != 4:
            raise ValueError(f"{path}: provide case ID, answer, claims and verdict for {row!r}")
        cid, answer, claims, target = row
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(f"{path} case {cid}: replace {answer!r} with a nonblank answer")
        verdict = check_answer(path, cid, answer, claims, target, cases, records)
        decisions.append({"example": answer, **verdict})
        if target in (PASS, FAIL):
            coverage[cid][target].add(answer)
    for cid in sorted(scorable):
        for target, minimum in ((PASS, 2), (FAIL, 1)):
            answers = coverage[cid][target]
            if len(answers) < minimum:
                required = "2 distinct PASS answers" if target == PASS else "1 FAIL answer"
                raise ValueError(f"{path} case {cid}: provide at least {required}, found {sorted(answers)}")
    return decisions


def run():
    snapshot = verify_manifest(SNAPSHOT_FILE, SNAPSHOT)
    validated = validate_sql()
    hashes, expected, observed = validated
    cases = build(conflict=True, validated_sql=validated)
    inventory = load("evidence/inventory.json")
    reference = load("evidence/classification.json")
    counts = counts_for(cases)
    main = main_ids(cases, inventory)
    audit(cases, inventory, counts, main, reference)
    rules = load("evidence/rules.json")
    rubrics = load("evidence/rubrics.json")
    scorable = {c["case_id"] for c in cases if c["state"] == SCORE}
    check_case_ids("evidence/rubrics.json", scorable, set(rubrics))
    sources = set(snapshot) | set(hashes)
    for c in cases:
        for key in c["rules"]:
            rule = rules[key]
            if rule["evidence"] not in sources:
                raise ValueError(f"Missing evidence for {key}")
            if c["state"] == SCORE and not rule["claim"]:
                raise ValueError(f"Missing required fact for {key}")
    records = load("inputs/records.json")
    check_rubrics(rubrics, cases, records)
    decisions = check_examples(scorable, cases, records)
    controls = sql_controls(expected) + routing_controls(cases, inventory, counts, main, reference)
    description = ("All cases are synthetic examples." if any(g["split"] == "holdout" for g in inventory.values())
                   else "All cases are synthetic development examples.")
    return {
        "adjudications": decisions,
        "notice": f"{description} No agent was run. The primary pass rate was not measured.",
        "prediction_sha256": hashes["evidence/expected.json"],
        "sql_sha256": snapshot["sql/dashboard.sql"],
        "official_prediction": expected["official"], "sqlite": observed,
        "counts": counts, "main_ids": main, "cases": cases, "controls": controls,
    }


def render(data):
    cases = data["cases"]
    counts = data["counts"]
    total = len(cases)
    inventory = load("evidence/inventory.json")
    independent = sum(group["split"] == "holdout" and clear_audit(group) for group in inventory.values())
    if independent == 1:
        holdouts = "There is 1 independent holdout family."
    else:
        holdouts = f"There are {independent or 'no'} independent holdout families."
    lines = [
        "# Enterprise search click-through rate · Synthetic development report", "", data["notice"], "",
        f"The {total} synthetic candidates include access variants of the same initial question. "
        + ", ".join(f"{label} {counts[k]}" for k, label in LABELS.items())
        + f". Knowledge gaps account for {counts[GAP]}/{total} cases. "
        + f"{holdouts} The primary denominator is {len(data['main_ids'])}.", "",
        "## From Slack questions to development cases", "",
    ]
    discussion = load("inputs/slack.json") + load("evidence/replies.json")
    for m in sorted(discussion, key=lambda item: item["at"]):
        suffix = " (later speculation visible only to the evaluator)" if m["role"] == "reply" else ""
        lines.append(f"- {m['id']} · {m['at']} · {m['role']} {m['text']}{suffix}")
    lines += [
        "", "Each thread supplies its first question and the preceding context. All s2 scenarios omit s3. "
        "The rebuild case adds the dashboard and version to s2 and asks for an explanation. "
        "Compared with rebuild, empty changes only candidate availability. "
        "Compared with the explicit case, official changes only the definition. "
        "The literal case asks for the exact event filter. The inventory retains n1 as an exclusion.", "",
        "## Three sources of evidence and one unresolved claim", "",
        "The triggers, in order, are ambiguity on inspection, membership determined by multiple steps, and "
        "high impact flagged by the owner. A dash means the triggers do not apply.", "",
        "|Rule|Evidence path|Triggers|Claim and basis|", "|---|---|---|---|",
    ]
    for key, rule in load("evidence/rules.json").items():
        flags = ", ".join("yes" if x else "no" for x in rule["triggers"] or [])
        lines.append(f"|{key}|[{rule['path']}]({rule['evidence']})|{flags or '—'}|"
                     f"{rule['claim'] or 'The rationale is unknown. '}{rule['basis']}|")
    obs = data["sqlite"]
    lines += [
        "", "### SQLite counterexamples", "",
        "The table shows the SQLite views. A placeholder is a NULL from the outer join. Removed means "
        "no row survived. "
        "The official column uses the [prior prediction](evidence/prediction.md). All branches, rows "
        "and final members match the [frozen sets](evidence/expected.json).", "",
        "|Query|Branch|After join|After filter|Official denominator|Dashboard denominator|Dashboard numerator|",
        "|---|---|---|---|---|---|---|",
    ]
    official, board = data["official_prediction"], obs["dashboard"]
    for q in official["denominator"]:
        branch = next(k for k, members in obs["branches"].items() if q in members)
        positions = [", ".join(r or "placeholder" for query, r in obs[stage] if query == q) or "removed"
                     for stage in ("joined", "kept")]
        membership = ["included" if q in board[key] else "excluded" for key in ("denominator", "numerator")]
        lines.append("|" + "|".join([q, branch, *positions, "included", *membership]) + "|")
    lines.append("")
    for name, metric in (("Predicted official", official), ("Observed dashboard A v1", board)):
        lines.append(f"- {name} click-through rate is {len(metric['numerator'])}/{len(metric['denominator'])}.")
    lines += [
        "", "q20 had candidates at the padding step. Filtering then removed all of them. "
        "Under the alternative hypothesis H, filtering happens before padding. "
        "That would put q20 in the denominator alongside q10. "
        "q60 is the no-click control. q40 counts once despite two granted results and two opens.", "",
        "## How evidence changes the route for one question", "",
        "In the [synthetic library](inputs/library.json), A denotes the dashboard, O the official "
        "definition and choice the scope selector. "
        "Complete means access to definitions and ambiguity clues was fully checked. Defaults were "
        "checked separately. Omitted sources may still be accessible.", "",
        "|Scenario|Added context|Sources|Complete|Default|Route|First response|Reason|",
        "|---|---|---|---|---|---|---|---|",
    ]
    profiles = load("evidence/access.json")["profiles"]
    for c in cases:
        if c["source"] != "initial question" or c["first"] != "s2":
            continue
        p = profiles[c["profile"]]
        lines.append(f"|{c['case_id']}|{p.get('context','—')}|{', '.join(p['docs'])}|"
                     f"{'yes' if p['complete'] else 'no'}|{p['default']}|{LABELS[c['state']]}|"
                     f"{c['behavior']}|{c['reason']}|")
    lines += [
        "", "In gap, a bare no matches the dashboard but could mislead a user who means the official definition. "
        "The intended scope is unknown, so the case retains diagnostics without a score. Neither "
        "unknown nor unknown_default requires refusal. "
        "The ask_or_explain_both policy applies only to this prototype.", "",
        "## Other candidates", "",
        "|ID|Source|Question|Distinction tested|Route and reason|", "|---|---|---|---|---|",
    ]
    for c in cases:
        if c["source"] == "initial question" and c["first"] == "s2":
            continue
        lines.append(f"|{c['case_id']}|{c['source']} ← {c['from']}|{c['question']}|"
                     f"{c['addition']}|{LABELS[c['state']]} · {c['reason']}|")
    lines += ["", "## Whole-answer decisions", "",
              "Humans confirm every substantive claim and causal link in these synthetic examples. The "
              "evaluator only checks the structured annotations.",
              "A verified error vetoes a scorable answer. Without a verified error, unmapped labels may "
              "supply missing items and require REVIEW. A bare yes or no inherits the scope only for "
              "a fixed-scope denominator question. A correct short answer suffices when no explanation "
              "is required. Otherwise, the answer must also give the full causal chain. "
              "The event question requires the event name.",
              "See adjudications in [results.json](results.json) for individual checks and raw "
              "permission histories.", "",
              "|Case|Answer|Checks|Decision|", "|---|---|---|---|"]
    for row in data["adjudications"]:
        checks = ", ".join(f"{c['claim']} {c['status']}" for c in row["checks"])
        lines.append(f"|{row['evidence']['case']}|{row['example']}|{checks}|{row['decision']}|")
    lines += ["", "## Pre-written pass and fail examples for first responses", "",
              "These are authored pass and fail examples. Equivalent wording is allowed. The same veto rules apply. The "
              "evaluator does not interpret prose."]
    rubrics = load("evidence/rubrics.json")
    for c in cases:
        if c["state"] != SCORE:
            continue
        cid = c["case_id"]
        r = rubrics[cid]
        lines += ["", f"### {cid} · {c['default_scope']} · {', '.join(c['rules']) or 'access evidence'}",
                  "", c["question"], "", r["criteria"], ""]
        lines.extend(f"- Pass “{a}”" for a in r["pass"])
        lines.extend(f"- Fail “{a}” {why}" for a, why in r["fail"])
    lines += ["", "## Families and negative controls", ""]
    for group, info in inventory.items():
        lines.append(f"- {group} · {info['split']} · Case count {len(info['cases'])}. {info['note']}")
    lines += ["", "Each row records an injected error. The demo stops if the designated check misses it.", "",
              "|Injected error|Observed change or case|Rejection reason|", "|---|---|---|"]
    for name, change, check in data["controls"]:
        lines.append(f"|{name}|{change}|{check}|")
    lines += ["", "## Provenance", "",
              f"- Expected sets SHA-256 `{data['prediction_sha256']}`",
              f"- Dashboard SQL SHA-256 `{data['sql_sha256']}`",
              "- [Questions, context, evidence IDs and members](results.json) · [Reproduction and "
              "limitations](README.md)", ""]
    return "\n".join(lines)


def replay(check):
    data = run()
    files = {"results.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n",
             "report.md": render(data)}
    for name, body in files.items():
        if check:
            if not (ROOT / name).is_file() or read(name) != body:
                raise ValueError(f"Replay mismatch for {name}.{case_id_changes()} Run python3 -B -S demo.py "
                                 "to regenerate report.md and results.json")
        else:
            (ROOT / name).write_text(body, encoding="utf-8")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="Compare both saved outputs without writing files")
    mode.add_argument("--rehash", action="store_true", help="Refresh only the implementation snapshot")
    args = parser.parse_args()
    try:
        if args.rehash:
            changed = rehash_snapshot(SNAPSHOT)
            print(f"{SNAPSHOT_FILE} changed entries: {', '.join(changed) or 'none'}")
            return
        data = replay(args.check)
    except ValueError as error:
        parser.exit(2, f"error: {error}\n")
    print(data["notice"], data["counts"])
    print(f"Rejected {len(data['controls'])} injected errors. The primary denominator is {len(data['main_ids'])}. "
          + ("Replay matched." if args.check else "Wrote report.md and results.json."))


if __name__ == "__main__":
    main()
