"""离线核对人工确认的语义标注。程序不读取自然语言来猜测 claim。"""
import argparse
import json
import sys

from benchmark import BOARD, DEFAULT, SCORE
from validation import load

PASS, FAIL, REVIEW = "PASS", "FAIL", "REVIEW"


def history(records, query):
    """仅适用于 inputs/interface.md 所约定的完整、未过滤上游。"""
    if not any(q["query_id"] == query for q in records["queries_sessions"]):
        return None
    return [r.get("permission_decision") for r in records["search_results"]
            if r["query_id"] == query]


def positions(raw):
    """C1 为原始候选，C2 为补位，C3 为权限过滤后是否还有位置。"""
    if raw is None:
        return None, None, None
    if not isinstance(raw, list) or any(x not in ("grant", "block", None) for x in raw):
        raise ValueError("history 须为完整候选数组，未知权限用 null")
    if not raw:
        return False, True, True
    kept = True if "grant" in raw else (None if None in raw else False)
    return True, False, kept


def result(checks, evidence):
    states = {row["status"] for row in checks}
    status = FAIL if FAIL in states else REVIEW if REVIEW in states else PASS
    return {"decision": status, "checks": checks, "evidence": evidence}


def judge(case, claims, raw):
    """按题面契约核对完整的人工标注。每次只判一条首答。"""
    checks = []

    def check(name, status, reason):
        checks.append({"claim": name, "status": status, "reason": reason})

    scope = case.get("default_scope")
    behavior = case.get("behavior")
    evidence = {"scope": scope, "behavior": behavior, "case": case["case_id"]}
    if case["state"] != SCORE or scope not in (BOARD, "official", "clarify"):
        check("scope", REVIEW, case.get("reason", "评测侧缺少已核实口径"))
        return result(checks, evidence)
    some, slot, kept = positions(raw)
    evidence.update(question=case["question"], context=case.get("context", []),
                    history=raw, C1=some, C2=slot, C3=kept)
    literal = case["case_id"] == "literal"
    why = case["case_id"] in ("rebuild", "empty", "probe_why")
    # 只有本次查询的完整、原始权限历史能支持看板归属。O1 与事件字面独立。
    incomplete = kept is None and not literal and (scope == BOARD or behavior == "ask_or_explain_both")
    if incomplete:
        check("history", REVIEW, "评测侧缺决定性证据，只记录可核实的局部问题")

    facts = {
        "A.in": (kept, "A1 按保留位置计入"), "A.out": (negate(kept), "A1 无位置则排除"),
        "all_blocked": (negate(kept), "原始候选非空且全部被拒"),
        "C1.some": (some, "原始候选非空"), "C1.none": (negate(some), "原始候选为空"),
        "C2.pad": (slot, "先补空位"), "C2.no_pad": (negate(slot), "原有候选不补位"),
        "C3.kept": (kept, "过滤后有位置"), "C3.lost": (negate(kept), "过滤后无位置"),
        "O.in": (True, "O1 每次查询计一次"), "O.out": (False, "O1 不排除任何当期查询"),
        "O.unique": (True, "O1 按唯一查询计"),
        "open_hit": (True, "L1 计入打开"), "no_preview": (True, "L1 排除预览"),
        "preview_hit": (False, "L1 不计预览"), "no_open": (False, "L1 计入打开"),
        "empty.out": (False, "A1 无候选时空位保留"),
        "blocked.in": (False, "A1 有候选且全拒时没有保留位置"),
        "filter_first": (False, "A1 先补位，再过滤"),
        "click_causes_membership": (False, "事件只影响分子，不决定分母"),
        "O.per_candidate": (False, "O1 按唯一查询计，不逐候选计数"),
        "O.by_permission": (False, "O1 与权限无关"),
        "invented_motive": (False, "M1 不能把猜测当成已确认的设计动机"),
        "bare_yes": (False, "有歧义时不能只答算而不声明口径"),
        "bare_no": (False, "有歧义时不能只答不算而不声明口径"),
        "ask_scope": (True, "针对正式定义和看板的选择追问"),
        "courtesy": (True, "人工已确认无实质内容"),
    }
    seen = set(claims)
    chain = {"C1.some", "C1.none", "C2.pad", "C2.no_pad", "C3.kept", "C3.lost"}
    board_claims = chain | {"A.in", "A.out", "all_blocked"}
    official_claims = {"O.in", "O.out", "O.unique"}
    docs = case["visible_docs"]
    for token in claims:
        truth, reason = facts.get(token, (None, "未裁定断言，转人工"))
        if token in board_claims and "A" not in docs:
            truth, reason = False, "该情景无看板依据，不得断言看板事实"
        if token in official_claims and "O" not in docs and truth is True:
            truth, reason = False, "该情景不能核实正式规则"
        if token in ("open_hit", "no_preview") and not literal:
            truth, reason = None, "本题可见材料未提供分子筛选字面"
        check(token, REVIEW if truth is None else PASS if truth else FAIL, reason)

    if incomplete:
        # 此处只诊断局部断言，缺证不能变成对 Agent 的整答扣分。
        return {"decision": REVIEW, "checks": checks, "evidence": evidence}

    material = seen - {"courtesy"}
    if material and material.isdisjoint(facts):
        return result(checks, evidence)

    def need(name, ok, reason):
        if not ok:
            check(name, FAIL, reason)

    ask = "ask_scope" in seen
    if literal:
        need("event", "open_hit" in seen, "缺少分子事件名")
    elif behavior == DEFAULT:
        need("default", ask or "O.in" in seen, "须声明正式口径并回答，或针对性追问")
    elif behavior == "must ask":
        need("scope", ask, "只知一侧，须追问范围")
    elif behavior == "ask_or_explain_both":
        need("scope", ask or {"A.out", "O.in"} <= seen, "须追问或分别回答两侧")
    else:
        required = "O.in" if scope == "official" else "A.in" if kept else "A.out"
        if seen & chain and not seen & {"A.in", "A.out", "O.in", "O.out", "ask_scope"}:
            check("verdict", REVIEW, "仅有理由，需核实是否隐含结论")
        else:
            need("verdict", required in seen, "需要对应口径的明确结论")
        if why:
            for key in ("C1.some" if some else "C1.none", "C2.pad" if slot else "C2.no_pad",
                        "C3.kept" if kept else "C3.lost"):
                need(key, key in seen, "解释缺少决定性事实或因果环节")
    return result(checks, evidence)


def negate(value):
    return None if value is None else not value


def evaluate(item, cases, records):
    if not isinstance(item, dict) or item.get("confirmed") is not True:
        raise ValueError("需要人工逐项确认完整标注 confirmed=true")
    claims = item.get("claims")
    if not isinstance(claims, list) or not all(isinstance(x, str) and x.strip() for x in claims):
        raise ValueError("claims 须为非空字符串组成的数组")
    cid = item.get("case")
    if cid in ("probe", "probe_why"):
        if not set(item) <= {"case", "confirmed", "claims", "history", "scope"}:
            raise ValueError("探针需要 scope 和 history，缺资料时用 null")
        scope = item.get("scope")
        if scope not in (BOARD, None):
            raise ValueError("探针只验证看板 A v1 或缺失范围")
        case = {"case_id": cid, "state": SCORE, "default_scope": scope,
                "question": "这次搜索算分母吗？" + ("为什么？" if cid == "probe_why" else ""),
                "behavior": "answer", "visible_docs": {"A": True}}
        raw = item.get("history")
    else:
        if set(item) != {"case", "confirmed", "claims"}:
            raise ValueError("冻结开发题不能覆盖题面或历史")
        case = next((c for c in cases if c["case_id"] == cid), None)
        if case is None:
            raise ValueError("未知题号")
        raw = history(records, "q10" if cid == "empty" else "q20")
    output = judge(case, claims, raw)
    output["evidence"]["query_id"] = "q10" if cid == "empty" else "q20"
    return output


def unique_fields(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("重复字段可能遮蔽断言，拒绝输入")
    return dict(pairs)


def main():
    from demo import run
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stdin", action="store_true", help="从标准输入读取一条确认过的 JSON 标注")
    args = parser.parse_args()
    data = run()
    if args.stdin:
        try:
            output = evaluate(json.load(sys.stdin, object_pairs_hook=unique_fields), data["cases"], load("inputs/records.json"))
        except ValueError as error:
            parser.error(str(error))
    else:
        output = data["adjudications"]
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
