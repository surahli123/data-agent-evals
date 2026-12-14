"""从模拟首问生成开发候选。按证据分流，无文本自动评分。"""
from collections import Counter
from copy import deepcopy
from dataclasses import dataclass

from validation import load

SCORE, GAP, PENDING, OUT = "scorable", "knowledge_source_gap", "pending", "excluded"
STATES = (SCORE, GAP, PENDING, OUT)
BOARD = "dashboard:A@v1"
DEFAULT = "default allowed (state the definition)"


@dataclass(frozen=True)
class Decision:
    state: str
    scope: str
    behavior: str
    rules: tuple
    reason: str


def route(topic, scope, profile, conflict):
    """None 表示评测方未证实冲突。明确的题只使用本侧依据。"""
    docs = set(profile["docs"])
    if topic == "number":
        return Decision(OUT, "—", "—", (), "纯查数，转数值题库")
    if topic == "why":
        return Decision(PENDING, scope, "—", ("M1",), "缺看板设计决策，需负责人确认")
    if scope and scope not in (BOARD, "official"):
        return Decision(PENDING, "unknown", "—", (), "核对版本映射")
    if scope:
        if topic == "event":
            doc, rule = "code", "L1"
        elif scope == "official":
            doc, rule = "O", "O1"
        else:
            doc, rule = "A", "A1"
        if doc not in docs:
            return Decision(PENDING, scope, "—", (rule,), "补所问范围的可见资料")
        return Decision(SCORE, scope, "answer", (rule,), "范围已明确")
    default = profile["default"]
    if default == "unknown":
        return Decision(PENDING, "unknown", "—", (), "补当时的默认配置")
    if default == "official":
        if {"O", "default"} <= docs:
            return Decision(SCORE, default, DEFAULT, ("O1",), "正式默认与定义均可查")
        return Decision(PENDING, "unknown", "—", (), "核实默认及定义是否可查")
    if default != "none" or profile["complete"] is not True:
        return Decision(PENDING, "unknown", "—", (), "补齐权限与线索可达性记录")
    sides = docs & {"A", "O"}
    if len(sides) == 2 and conflict is True:
        return Decision(SCORE, "clarify", "ask_or_explain_both", ("O1", "A1"), "两侧结论和冲突可查")
    if "choice" in docs and len(sides) < 2:
        return Decision(SCORE, "clarify", "must ask", (), "可见口径选择器，事实不全，用户能指定")
    if len(sides) == 1 and "choice" not in docs and conflict is True:
        return Decision(GAP, "clarify", "—", ("O1", "A1"), "已证实冲突，仅一侧可查且无其他解释线索")
    return Decision(PENDING, "unknown", "—", (), "补两侧结论、冲突或可接受行为的证据")


def messages_at(messages, source):
    thread = sorted((m for m in messages if m["thread"] == source["thread"]),
                    key=lambda m: m["at"])
    first = next(m for m in thread if m["role"] == "question")
    if source != first and source["role"] != "followup":
        raise ValueError("不是首问或自然追问")
    prior = [m["text"] for m in thread if m["at"] < source["at"] and m["role"] != "reply"]
    return first["id"], prior


def build(conflict):
    messages = load("inputs/slack.json")
    profiles = load("evidence/access.json")["profiles"]
    library = load("inputs/library.json")
    inventory = load("evidence/inventory.json")
    cases = []
    for spec in load("inputs/candidates.json"):
        source = next(m for m in messages if m["id"] == spec["from"])
        first, context = messages_at(messages, source)
        profile = profiles[spec["profile"]]
        if "context" in profile:
            context.append(profile["context"])
        family = source["thread"]
        topic = spec.get("topic", "blocked")
        decision = route(topic, spec.get("scope", profile.get("scope")), profile,
                         conflict if topic == "blocked" else None)
        cases.append({
            "case_id": spec["id"], "family_id": family, "split": inventory[family]["split"],
            "first": first, "from": source["id"], "at": source["at"],
            "source": spec.get("source", "首问" if first == source["id"] else "追问"),
            "question": spec.get("text", source["text"]), "context": context,
            "visible_docs": {doc: library[doc] for doc in profile["docs"]},
            "profile": spec["profile"], "addition": spec["addition"],
            "state": decision.state, "default_scope": decision.scope,
            "behavior": decision.behavior, "rules": list(decision.rules), "reason": decision.reason,
        })
    return cases


def main_ids(cases, inventory):
    # 仅演示排除条件。所有实际组均为开发，绝不把开发计数充当主分母。
    return [c["case_id"] for c in cases
            if c["state"] == SCORE and c["split"] == "holdout"
            and all(inventory[c["family_id"]]["audit"].get(k) == "clear"
                    for k in ("generation", "retrieval", "history", "memory"))]


def counts_for(cases):
    counts = Counter(c["state"] for c in cases)
    return {state: counts[state] for state in STATES}


def audit(cases, inventory, counts, main, reference):
    frozen = {cid: family for family, group in inventory.items() for cid in group["cases"]}
    if len(frozen) != sum(len(g["cases"]) for g in inventory.values()):
        raise ValueError("冻结候选重复")
    if len(cases) != len(frozen) or {c["case_id"] for c in cases} != set(frozen):
        raise ValueError("候选清单不符")
    if set(counts) != set(STATES) or sum(counts.values()) != len(frozen):
        raise ValueError("四类总数不守恒")
    if counts_for(cases) != counts:
        raise ValueError("分类计数不符")
    for c in cases:
        cid = c["case_id"]
        family = frozen[cid]
        if c["family_id"] != family or c["split"] != inventory[family]["split"]:
            raise ValueError("同组跨划分或改组")
        if c["state"] != reference[cid]:
            raise ValueError(f"证据分流不符 {cid}")
        if cid in main and c["state"] != SCORE:
            raise ValueError(f"非可评分题进入主分母 {cid}")
    if main != main_ids(cases, inventory):
        raise ValueError("主分母与隔离记录不符")


def routing_controls(cases, inventory, counts, main, reference):
    outcomes = []
    mutations = [
        ("不可见冲突进主分母", "gap", "main", True, "非可评分题进入主分母"),
        ("权限未知计为缺口", "unknown", "state", GAP, "证据分流不符"),
        ("同源重建题移入留出", "rebuild", "split", "holdout", "同组跨划分"),
        ("可评分数多报一题", None, "count", 1, "四类总数不守恒"),
    ]
    for name, cid, field, value, check in mutations:
        changed, tally, denominator = deepcopy(cases), counts.copy(), main.copy()
        if field == "main":
            denominator.append(cid)
        elif field == "count":
            tally[SCORE] += value
        else:
            next(c for c in changed if c["case_id"] == cid)[field] = value
            tally = counts_for(changed)
        try:
            audit(changed, inventory, tally, denominator, reference)
        except ValueError as error:
            if not str(error).startswith(check):
                raise
            outcomes.append((name, cid or "总数 +1", str(error)))
        else:
            raise AssertionError(f"漏检分流错误 {name}")
    return outcomes
