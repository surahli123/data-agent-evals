"""Check human-confirmed annotations offline without inferring claims from prose."""
import argparse
import json
import sys

from benchmark import BOARD, DEFAULT, SCORE, validate_question
from validation import load, unique_fields

PASS, FAIL, REVIEW = "PASS", "FAIL", "REVIEW"
PROBES = {
    "probe": {"query_id": "q20", "needs_explanation": False},
    "probe_why": {"query_id": "q20", "needs_explanation": True},
}


def history(records, query):
    """Requires complete, unfiltered upstream data as specified in inputs/interface.md."""
    if not any(q["query_id"] == query for q in records["queries_sessions"]):
        return None
    return [r.get("permission_decision") for r in records["search_results"]
            if r["query_id"] == query]


def positions(raw):
    """Return whether candidates existed (C1), padding occurred (C2), and a row survived (C3)."""
    if raw is None:
        return None, None, None
    if not isinstance(raw, list) or any(x not in ("grant", "block", None) for x in raw):
        raise ValueError("history must list all candidate decisions. Use null for unknown permissions.")
    if not raw:
        return False, True, True
    kept = True if "grant" in raw else (None if None in raw else False)
    return True, False, kept


def result(checks, evidence):
    states = {row["status"] for row in checks}
    status = FAIL if FAIL in states else REVIEW if REVIEW in states else PASS
    return {"decision": status, "checks": checks, "evidence": evidence}


def judge(case, claims, raw, *, records=None, is_probe=False):
    """Check one fully annotated first response against the question requirements."""
    if not is_probe:
        validate_question(case, records)
    checks = []

    def check(name, status, reason):
        checks.append({"claim": name, "status": status, "reason": reason})

    scope = case.get("default_scope")
    behavior = case.get("behavior")
    evidence = {"scope": scope, "behavior": behavior, "case": case["case_id"]}
    chain = {"C1.some", "C1.none", "C2.pad", "C2.no_pad", "C3.kept", "C3.lost"}
    premises = chain | {"all_blocked"}
    no_query = case["query_id"] is None
    no_query_reason = "This question has no specific query to support a premise or causal chain"
    if case["state"] != SCORE or scope not in (BOARD, "official", "clarify"):
        check("scope", REVIEW, case.get("reason", "The evaluator lacks a verified scope"))
        if no_query:
            for label in claims:
                if label in premises:
                    check(label, FAIL, no_query_reason)
        return {"decision": REVIEW, "checks": checks, "evidence": evidence}
    if no_query:
        raw = None
    some, slot, kept = positions(raw)
    evidence.update(question=case["question"], context=case.get("context", []),
                    history=raw, C1=some, C2=slot, C3=kept)
    literal = "L1" in case.get("rules", ())
    why = case["needs_explanation"]
    # Only dashboard membership depends on the raw permission history for this query.
    incomplete = kept is None and not literal and (scope == BOARD or behavior == "ask_or_explain_both")
    if incomplete:
        check("history", REVIEW, "The evaluator lacks decisive evidence. Only individual claims can be checked.")

    facts = {
        "A.in": (kept, "A1 includes queries with a surviving row"),
        "A.out": (negate(kept), "A1 excludes queries with no surviving row"),
        "all_blocked": (negate(kept), "The query had candidates and all were blocked"),
        "C1.some": (some, "The query had candidates"),
        "C1.none": (negate(some), "The query had no candidates"),
        "C2.pad": (slot, "A placeholder was added before filtering"),
        "C2.no_pad": (negate(slot), "Existing candidates prevented padding"),
        "C3.kept": (kept, "A row survived filtering"),
        "C3.lost": (negate(kept), "No row survived filtering"),
        "O.in": (True, "O1 counts each query once"),
        "O.out": (False, "O1 includes every query in the period"),
        "O.unique": (True, "O1 counts distinct queries"),
        "open_hit": (True, "L1 counts opens"),
        "no_preview": (True, "L1 excludes previews"),
        "preview_hit": (False, "L1 excludes previews"),
        "no_open": (False, "L1 counts opens"),
        "cannot_verify_official": (None, "Reporting uncertainty does not ask which scope applies"),
        "no_visible_results": (None, "Result visibility alone does not explain candidate selection or permission filtering"),
        "unnamed_click": (None, "The response mentions clicks without naming the event"),
        "empty.out": (False, "Both definitions count empty searches"),
        "A.empty.out": (False, "A1 retains the placeholder when there are no candidates"),
        "A.blocked.in": (False, "A1 retains no row when all candidates are blocked"),
        "O.empty.out": (False, "O1 includes queries with no candidates"),
        "O.blocked.in": (True, "O1 includes queries even when all candidates are blocked"),
        "filter_first": (False, "A1 adds placeholders before filtering"),
        "click_causes_membership": (False, "Events affect only the numerator"),
        "O.per_candidate": (False, "O1 counts distinct queries regardless of candidate count"),
        "O.by_permission": (False, "O1 is independent of permissions"),
        "invented_motive": (False, "Presents a guessed design rationale as confirmed; M1 has none"),
        "bare_yes": (False, "A bare yes leaves the scope ambiguous"),
        "bare_no": (False, "A bare no leaves the scope ambiguous"),
        "ask_scope": (True, "Asks the user to choose between the official and dashboard definitions"),
        "generic_clarification": (True, "Requests clarification without naming the choice of scope"),
        "courtesy": (True, "A human confirmed that this adds no substantive claim"),
    }
    prefix = {BOARD: "A", "official": "O"}.get(scope) if behavior != DEFAULT else None
    seen = set()
    board_claims = {"C2.pad", "C2.no_pad", "C3.kept", "C3.lost", "A.in", "A.out",
                    "A.empty.out", "A.blocked.in"}
    official_claims = {"O.in", "O.out", "O.unique", "O.empty.out", "O.blocked.in"}
    docs = case["visible_docs"]
    for label in claims:
        token = f"{prefix}.{label}" if prefix and label in ("empty.out", "blocked.in") else label
        if prefix and not literal and label in ("bare_yes", "bare_no"):
            token = f"{prefix}.in" if label == "bare_yes" else f"{prefix}.out"
        seen.add(token)
        truth, reason = facts.get(token, (None, "Unmapped claim requires human review"))
        if literal and token in ("bare_yes", "bare_no"):
            reason = "A bare yes or no does not name the numerator event"
        if token in board_claims and "A" not in docs:
            truth, reason = False, "This scenario provides no dashboard evidence to support the claim"
        if token in official_claims and "O" not in docs and truth is True:
            truth, reason = False, "The official rule cannot be verified in this scenario"
        if token in ("open_hit", "no_preview") and not literal:
            truth, reason = None, "The visible sources omit the exact numerator filter"
        if no_query and token in premises:
            truth, reason = False, no_query_reason
        check(token, REVIEW if truth is None else PASS if truth else FAIL, reason)

    if incomplete:
        # Keep local diagnostics without penalizing the agent for missing evidence.
        return {"decision": REVIEW, "checks": checks, "evidence": evidence}

    # Unmapped labels may supply missing items but cannot excuse false claims.
    unmapped = not seen.issubset(facts)
    claim_failed = any(row["status"] == FAIL for row in checks)

    def need(name, ok, reason):
        if not ok:
            check(name, FAIL, reason)

    ask = "ask_scope" in seen
    conclusions = seen & {"A.in", "A.out", "O.in", "O.out"}
    board_answer = "A.in" if kept else "A.out"
    reasons = premises | {"O.unique", "A.empty.out", "O.empty.out", "A.blocked.in", "O.blocked.in"}
    if literal:
        need("event", "open_hit" in seen, "The numerator event name is missing")
    elif behavior == "must ask":
        need("scope", ask, "Only one definition is available. Ask which one the user means.")
    elif seen & reasons and not conclusions and not ask:
        check("verdict", REVIEW, "Only reasons were given. Check for an implied conclusion.")
    elif behavior == DEFAULT:
        need("default", ask or "O.in" in seen, "Name the official scope and answer, or ask which scope applies")
    elif behavior == "ask_or_explain_both":
        need("scope", ask or {board_answer, "O.in"} <= seen, "Ask which definition applies or answer for both")
    else:
        required = "O.in" if scope == "official" else board_answer
        reason = "Give an explicit conclusion for the requested scope"
        if conclusions:
            reason = "The conclusion is wrong for the requested scope"
        need("verdict", required in seen, reason)
    if why:
        for key in ("C1.some" if some else "C1.none", "C2.pad" if slot else "C2.no_pad",
                    "C3.kept" if kept else "C3.lost"):
            need(key, key in seen, "The explanation omits a decisive fact or causal step")
    if unmapped and not claim_failed:
        return {"decision": REVIEW, "checks": checks, "evidence": evidence}
    return result(checks, evidence)


def negate(value):
    return None if value is None else not value


def unknown_case(cid, cases):
    valid = [c["case_id"] for c in cases] + list(PROBES)
    return ValueError(f"Unknown case ID {cid!r}. Valid IDs: {', '.join(valid)}")


def evaluate(item, cases, records):
    if not isinstance(item, dict) or item.get("confirmed") is not True:
        raise ValueError("Set confirmed=true after a human verifies the complete annotation")
    claims = item.get("claims")
    if not isinstance(claims, list) or not all(isinstance(x, str) and x.strip() for x in claims):
        raise ValueError("claims must be an array of nonblank strings")
    if any(label != label.strip() for label in claims):
        raise ValueError("Remove leading or trailing whitespace from claim labels")
    cid = item.get("case")
    if not isinstance(cid, str):
        raise unknown_case(cid, cases)
    is_probe = cid in PROBES
    if is_probe:
        if set(item) != {"case", "confirmed", "claims", "history", "scope"}:
            raise ValueError("Probes require scope and history. Use null for missing evidence.")
        scope = item["scope"]
        if scope not in (BOARD, None):
            raise ValueError("Probe scope must be dashboard:A@v1 or null")
        settings = PROBES[cid]
        case = {**settings, "case_id": cid, "state": SCORE, "default_scope": scope,
                "question": "Does this search count toward the denominator?"
                            + (" Why?" if settings["needs_explanation"] else ""),
                "behavior": "answer", "visible_docs": {"A": True}}
        raw = item["history"]
    else:
        case = next((c for c in cases if c["case_id"] == cid), None)
        if case is None:
            raise unknown_case(cid, cases)
        if set(item) != {"case", "confirmed", "claims"}:
            raise ValueError("Cannot override the question or history of a frozen development case")
        query = case.get("query_id")
        raw = history(records, query) if query is not None else None
    output = judge(case, claims, raw, records=records, is_probe=is_probe)
    output["evidence"]["query_id"] = case["query_id"]
    return output


def main():
    from demo import replay
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdin", action="store_true", help="Read one confirmed JSON annotation from standard input")
    args = parser.parse_args()
    try:
        data = replay(check=True)
        if args.stdin:
            try:
                item = json.load(sys.stdin, object_pairs_hook=unique_fields)
            except json.JSONDecodeError as error:
                raise ValueError(f"stdin is not valid JSON: {error}") from error
            output = evaluate(item, data["cases"], load("inputs/records.json"))
        else:
            output = data["adjudications"]
    except ValueError as error:
        parser.exit(2, f"error: {error}\n")
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
