"""Build synthetic development cases and route them by evidence without scoring prose."""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass
from difflib import get_close_matches

import validation
from validation import load

SCORE, GAP, PENDING, OUT = "scorable", "knowledge_source_gap", "pending", "excluded"
STATES = (SCORE, GAP, PENDING, OUT)
BOARD = "dashboard:A@v1"
SCOPES = (BOARD, "official")
# blocked (the default) and empty both ask about denominator membership.
# event asks for the literal numerator filter, why for the owner's rationale,
# and number sends a value lookup to the numeric benchmark.
DENOMINATOR_TOPICS = ("blocked", "empty")
TOPICS = DENOMINATOR_TOPICS + ("event", "why", "number")
DOCUMENTS = ("A", "O", "choice", "default", "code")
AUDIT_KEYS = ("generation", "retrieval", "history", "memory")
SOURCE_LABELS = {"重建": "reconstructed", "合成": "synthetic"}
DEFAULT = "default allowed (state the definition)"


@dataclass(frozen=True)
class Decision:
    state: str
    scope: str
    behavior: str
    rules: tuple
    reason: str


def route(topic, scope, profile, conflict):
    """None means the conflict is unverified. A fixed scope needs only its own sources."""
    docs = set(profile["docs"])
    if topic == "number":
        return Decision(OUT, "—", "—", (), "Route this lookup to the numeric benchmark")
    if topic == "why":
        return Decision(PENDING, scope, "—", ("M1",), "The dashboard owner must confirm the design rationale")
    if scope and scope not in SCOPES:
        return Decision(PENDING, "unknown", "—", (), "Verify the version mapping")
    if scope:
        if topic == "event":
            doc, rule = "code", "L1"
        elif scope == "official":
            doc, rule = "O", "O1"
        else:
            doc, rule = "A", "A1"
        if doc not in docs:
            return Decision(PENDING, scope, "—", (rule,), "Obtain visible evidence for the requested scope")
        return Decision(SCORE, scope, "answer", (rule,), "The scope is explicit")
    if topic == "event":
        return Decision(PENDING, "unknown", "—", ("L1",),
                        "Fix the dashboard version for an event-literal question")
    if conflict is False:
        return Decision(PENDING, "unknown", "—", (),
                        "Both definitions agree for this query; scope-free judging is not modeled")
    default = profile["default"]
    if default == "unknown":
        return Decision(PENDING, "unknown", "—", (),
                        "Recover the default setting at the time of the question")
    if default == "official":
        if {"O", "default"} <= docs:
            return Decision(SCORE, default, DEFAULT, ("O1",),
                            "Both the official default and its definition are available")
        return Decision(PENDING, "unknown", "—", (), "Verify access to the default and its definition")
    if default != "none" or profile["complete"] is not True:
        return Decision(PENDING, "unknown", "—", (), "Complete the record of permissions and available clues")
    sides = docs & {"A", "O"}
    if len(sides) == 2 and conflict is True:
        return Decision(SCORE, "clarify", "ask_or_explain_both", ("O1", "A1"),
                        "Both conclusions and their conflict are verifiable")
    if "choice" in docs and len(sides) < 2:
        return Decision(SCORE, "clarify", "must ask", (),
                        "The selector is visible. The user can choose despite incomplete evidence.")
    if len(sides) == 1 and "choice" not in docs and conflict is True:
        return Decision(GAP, "clarify", "—", ("O1", "A1"),
                        "The conflict is verified, but only one definition is visible and no other clues are available")
    return Decision(PENDING, "unknown", "—", (),
                    "Verify both conclusions, their conflict or the acceptable response")


def messages_at(messages, source):
    thread = sorted((m for m in messages if m["thread"] == source["thread"]),
                    key=lambda m: m["at"])
    first = next((m for m in thread if m["role"] == "question"), None)
    if first is None:
        raise ValueError(f"Add an initial question to thread {source['thread']!r} in inputs/slack.json")
    if source != first and source["role"] != "followup":
        raise ValueError("Set from to an initial question or a follow-up in inputs/slack.json")
    prior = [m["text"] for m in thread if m["at"] < source["at"] and m["role"] != "reply"]
    return first["id"], prior


def validate_question(case, records=None):
    if "query_id" not in case:
        raise ValueError("Missing query_id on the question")
    query = case["query_id"]
    query_optional = (not {"L1", "M1"}.isdisjoint(case.get("rules", ()))
                      or case.get("state") == OUT)
    if query is None:
        if not query_optional:
            raise ValueError("A query-specific question requires query_id")
    else:
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Each question requires a nonblank query_id string")
        if records is None:
            records = load("inputs/records.json")
        if not any(row["query_id"] == query for row in records["queries_sessions"]):
            raise ValueError(f"Unknown query_id {query!r}. Choose a query from inputs/records.json")
    if not isinstance(case.get("needs_explanation"), bool):
        raise ValueError("Each question requires a boolean needs_explanation")
    scope = case.get("default_scope", case.get("scope"))
    if case["needs_explanation"] and (scope != BOARD or query_optional):
        raise ValueError("needs_explanation applies only to denominator membership on dashboard A v1")


def require_fields(row, fields, location, *, optional=None):
    """When optional fields are specified, reject all other keys before checking omissions."""
    if not isinstance(row, dict):
        raise ValueError(f"{location}: provide an object with fields {', '.join(fields)}")
    if optional is not None:
        allowed = fields + optional
        for key in row:
            if key not in allowed:
                match = get_close_matches(key, allowed, n=1)
                hint = f". Did you mean {match[0]!r}?" if match else ""
                raise ValueError(f"{location}: unknown key {key!r}{hint}")
    missing = [key for key in fields if key not in row]
    if missing:
        raise ValueError(f"{location}: add required fields {', '.join(missing)}")


def require_choice(value, allowed, field, location):
    if value not in allowed:
        raise ValueError(f"{location}: invalid {field} {value!r}. Use one of {', '.join(allowed)}")


def case_references(specs, field, value):
    ids = [s.get("id") for s in specs if s.get(field) == value]
    return f" used by cases {ids}" if ids else ""


def validate_profiles(profiles, library, specs):
    for name, profile in profiles.items():
        location = f"evidence/access.json profile {name}" + case_references(specs, "profile", name)
        require_fields(profile, ("docs", "complete", "default"), location, optional=("scope", "context"))
        docs = profile["docs"]
        if not isinstance(docs, list) or any(doc not in DOCUMENTS for doc in docs):
            raise ValueError(f"{location}: docs must be a list of IDs from {', '.join(DOCUMENTS)}")
        for doc in docs:
            if doc not in library:
                raise ValueError(f"{location}: add document {doc!r} to inputs/library.json")
        if not isinstance(profile["complete"], bool):
            raise ValueError(f"{location}: complete must be a boolean, true or false")
        require_choice(profile["default"], ("official", "none", "unknown"), "default", location)
        if "scope" in profile:
            require_choice(profile["scope"], SCOPES, "scope", location)


def validate_inventory(inventory):
    for family, group in inventory.items():
        location = f"evidence/inventory.json family {family}"
        if isinstance(group, dict) and "cases" in group:
            location += f" cases {group['cases']}"
        require_fields(group, ("cases", "split", "audit", "note"), location, optional=())
        if not isinstance(group["cases"], list) or not all(isinstance(cid, str) for cid in group["cases"]):
            raise ValueError(f"{location}: cases must be a list of case IDs")
        require_choice(group["split"], ("dev", "holdout"), "split", location)
        audit = group["audit"]
        if not isinstance(audit, dict) or set(audit) != set(AUDIT_KEYS):
            raise ValueError(f"{location}: audit must have exactly these keys: {', '.join(AUDIT_KEYS)}")
        for key, value in audit.items():
            require_choice(value, ("clear", "exposed", "unknown"), f"audit.{key}", location)


def build(conflict, *, validated_sql=None):
    """conflict enables verified comparisons. Turning it off withholds the evidence."""
    if conflict:
        _, expected, observed = validated_sql or validation.validate_sql()
        official = expected["official"]["denominator"]
        dashboard = observed["dashboard"]["denominator"]
    messages = load("inputs/slack.json")
    profiles = load("evidence/access.json").get("profiles", {})
    library = load("inputs/library.json")
    inventory = load("evidence/inventory.json")
    records = load("inputs/records.json")
    specs = load("inputs/candidates.json")
    validate_profiles(profiles, library, specs)
    validate_inventory(inventory)
    # Thread reconstruction scans every message, including those for later cases.
    for index, message in enumerate(messages, 1):
        mid = message.get("id", f"<missing id at row {index}>")
        location = f"inputs/slack.json message {mid}" + case_references(specs, "from", mid)
        require_fields(message, ("id", "thread", "at", "role", "text"), location, optional=())
        require_choice(message["role"], ("context", "question", "followup", "reply"), "role", location)
    cases = []
    for index, spec in enumerate(specs, 1):
        cid = spec.get("id", f"<missing id at row {index}>")
        location = f"inputs/candidates.json case {cid}"
        require_fields(spec, ("id", "from", "profile", "addition", "query_id", "needs_explanation"),
                       location, optional=("topic", "scope", "text", "source"))
        if not isinstance(cid, str) or not cid.strip():
            raise ValueError(f"{location}: give row {index} a nonblank string id")
        source = next((m for m in messages if m.get("id") == spec["from"]), None)
        if source is None:
            raise ValueError(f"{location}: unknown from {spec['from']!r}. Choose a message in inputs/slack.json")
        try:
            first, context = messages_at(messages, source)
        except ValueError as error:
            raise ValueError(f"{location}: {error}") from error
        if not isinstance(spec["profile"], str) or spec["profile"] not in profiles:
            raise ValueError(f"{location}: unknown profile {spec['profile']!r}. Choose a profile in evidence/access.json")
        profile = profiles[spec["profile"]]
        if "context" in profile:
            context.append(profile["context"])
        family = source["thread"]
        topic = spec.get("topic", "blocked")
        require_choice(topic, TOPICS, "topic", location)
        if "scope" in spec:
            require_choice(spec["scope"], SCOPES, "scope", location)
        scope = spec.get("scope", profile.get("scope"))
        query = spec["query_id"]
        disagreement = None
        if conflict and topic in DENOMINATOR_TOPICS:
            disagreement = (query in official) != (query in dashboard)
        decision = route(topic, scope, profile, disagreement)
        if family not in inventory:
            raise ValueError(f"evidence/inventory.json case {cid}: add family {family!r} "
                             "(the thread of the from message) with split, cases, audit and note. "
                             "Include generation, retrieval, history and memory in audit")
        origin = "initial question" if first == source["id"] else "follow-up"
        if "source" in spec:
            if not isinstance(spec["source"], str) or spec["source"] not in SOURCE_LABELS:
                raise ValueError(f"{location}: unknown source {spec['source']!r}. "
                                 f"Use {', '.join(SOURCE_LABELS)} or omit source")
            origin = SOURCE_LABELS[spec["source"]]
        case = {
            "case_id": cid, "family_id": family, "split": inventory[family]["split"],
            "first": first, "from": source["id"], "at": source["at"],
            "source": origin,
            "question": spec.get("text", source["text"]), "context": context,
            "query_id": spec["query_id"], "needs_explanation": spec["needs_explanation"],
            "visible_docs": {doc: library[doc] for doc in profile["docs"]},
            "profile": spec["profile"], "addition": spec["addition"],
            "state": decision.state, "default_scope": decision.scope,
            "behavior": decision.behavior, "rules": list(decision.rules), "reason": decision.reason,
        }
        try:
            validate_question(case, records)
        except ValueError as error:
            raise ValueError(f"{location}: {error}") from error
        cases.append(case)
    used = {c["from"] for c in cases}
    for message in messages:
        if message["role"] in ("question", "followup") and message["id"] not in used:
            raise ValueError(f"inputs/slack.json message {message['id']} is not used by any case in "
                             "inputs/candidates.json; add a candidate (step 3) or remove it")
    return cases


def clear_audit(group):
    return all(group["audit"].get(key) == "clear" for key in AUDIT_KEYS)


def main_ids(cases, inventory):
    return [c["case_id"] for c in cases
            if c["state"] == SCORE and c["split"] == "holdout"
            and clear_audit(inventory[c["family_id"]])]


def counts_for(cases):
    counts = Counter(c["state"] for c in cases)
    return {state: counts[state] for state in STATES}


def check_case_ids(path, expected, actual, *, families=None):
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    if missing or extra:
        hint = ""
        if missing and families is not None:
            hint = ". " + ", ".join(f"{cid} belongs in family {families[cid]}" for cid in missing)
        raise ValueError(f"{path} case list mismatch, missing IDs {missing}, extra IDs {extra}. "
                         f"Add missing IDs and remove extra IDs{hint}")


def audit(cases, inventory, counts, main, reference):
    frozen = {}
    for family, group in inventory.items():
        for cid in group["cases"]:
            if cid in frozen:
                raise ValueError(f"evidence/inventory.json: remove duplicate case {cid}")
            frozen[cid] = family
    families = {c["case_id"]: c["family_id"] for c in cases}
    ids = set(families)
    if len(cases) != len(ids):
        duplicates = [cid for cid, n in Counter(c["case_id"] for c in cases).items() if n > 1]
        raise ValueError(f"inputs/candidates.json: remove duplicate IDs {duplicates} from the case list")
    check_case_ids("evidence/inventory.json", ids, set(frozen), families=families)
    check_case_ids("evidence/classification.json", ids, set(reference))
    if set(counts) != set(STATES) or sum(counts.values()) != len(frozen):
        raise ValueError("The four category counts do not sum to the inventory size")
    if counts_for(cases) != counts:
        raise ValueError("Category counts disagree with the cases")
    for c in cases:
        cid = c["case_id"]
        family = frozen[cid]
        if c["family_id"] != family or c["split"] != inventory[family]["split"]:
            raise ValueError(f"Family split or assignment changed for {cid}. Check family {c['family_id']} "
                             "and its split in evidence/inventory.json")
        require_choice(reference[cid], STATES, "route", f"evidence/classification.json case {cid}")
        if c["state"] != reference[cid]:
            reason = f" ({c['reason']})" if c["reason"] else ""
            raise ValueError(f"Evidence routing mismatch for {cid}: expected {reference[cid]}, actual {c['state']}{reason}. "
                             "Check evidence/classification.json against inputs/candidates.json and evidence/access.json")
        if cid in main and c["state"] != SCORE:
            raise ValueError(f"Primary denominator includes non-scorable case {cid}")
    if main != main_ids(cases, inventory):
        raise ValueError("The primary denominator disagrees with the isolation records")


def routing_controls(cases, inventory, counts, main, reference):
    outcomes = []
    mutations = [
        ("Include a hidden conflict in the primary denominator", "gap", "main", True,
         "Primary denominator includes non-scorable case"),
        ("Treat unknown access as a knowledge gap", "unknown", "state", GAP, "Evidence routing mismatch for"),
        ("Move a reconstruction from the same family to holdout", "rebuild", "split", "holdout", "Family split"),
        ("Overcount scorable cases by one", None, "count", 1,
         "The four category counts do not sum to the inventory size"),
    ]
    for name, cid, field, value, check in mutations:
        changed, tally, denominator = deepcopy(cases), counts.copy(), main.copy()
        if field == "main":
            denominator.append(cid)
        elif field == "count":
            tally[SCORE] += value
        else:
            case = next(c for c in changed if c["case_id"] == cid)
            case[field] = value
            if field == "state":
                # The original route reason does not explain an injected state.
                case["reason"] = None
            tally = counts_for(changed)
        try:
            audit(changed, inventory, tally, denominator, reference)
        except ValueError as error:
            if not str(error).startswith(check):
                raise
            outcomes.append((name, cid or "total +1", str(error)))
        else:
            raise AssertionError(f"Undetected routing error in {name}")
    return outcomes
