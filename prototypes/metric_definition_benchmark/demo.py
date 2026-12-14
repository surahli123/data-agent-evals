"""python3 -B demo.py [--check]"""
import argparse
import json

from adjudicate import evaluate
from benchmark import (GAP, OUT, PENDING, SCORE, audit, build, counts_for,
                       main_ids, routing_controls)
from validation import ROOT, load, read, sql_controls, validate_sql, verify_manifest

SNAPSHOT = {
    "evidence/examples.json", "adjudicate.py", "benchmark.py", "validation.py", "demo.py",
    "inputs/candidates.json", "inputs/slack.json", "inputs/library.json",
    "evidence/inventory.json", "evidence/access.json", "evidence/rules.json",
    "evidence/classification.json", "evidence/rubrics.json", "evidence/replies.json", "sql/dashboard.sql",
}
LABELS = {SCORE: "可评分", GAP: "知识源缺口", PENDING: "待核实", OUT: "其他排除"}


def run():
    snapshot = verify_manifest("evidence/snapshot.sha256", SNAPSHOT)
    hashes, expected, observed = validate_sql()
    # q20 的两侧归属均已核实。这道题才可以使用冲突这一前提。
    conflict = (("q20" in expected["official"]["denominator"]) !=
                ("q20" in observed["dashboard"]["denominator"]))
    cases = build(conflict)
    inventory = load("evidence/inventory.json")
    reference = load("evidence/classification.json")
    counts = counts_for(cases)
    main = main_ids(cases, inventory)
    audit(cases, inventory, counts, main, reference)
    rules = load("evidence/rules.json")
    rubrics = load("evidence/rubrics.json")
    scorable = {c["case_id"] for c in cases if c["state"] == SCORE}
    if scorable != set(rubrics):
        raise ValueError("可评分题与预标注判例不一致")
    sources = set(snapshot) | set(hashes)
    for c in cases:
        for key in c["rules"]:
            rule = rules[key]
            if rule["evidence"] not in sources:
                raise ValueError(f"缺少证据 {key}")
            if c["state"] == SCORE and not rule["claim"]:
                raise ValueError(f"缺少必答事实 {key}")
    records = load("inputs/records.json")
    decisions = []
    for cid, answer, claims, target in load("evidence/examples.json"):
        item = {"case": cid, "claims": claims, "confirmed": True}
        verdict = evaluate(item, cases, records)
        if verdict["decision"] != target:
            raise ValueError(f"整答回归不符 {cid} {answer}")
        decisions.append({"example": answer, **verdict})
    controls = sql_controls(expected) + routing_controls(cases, inventory, counts, main, reference)
    return {
        "adjudications": decisions,
        "notice": "全为模拟开发样例。未运行 Agent，主通过率未评估。",
        "prediction_sha256": hashes["evidence/expected.json"],
        "sql_sha256": snapshot["sql/dashboard.sql"],
        "official_prediction": expected["official"], "sqlite": observed,
        "counts": counts, "main_ids": main, "cases": cases, "controls": controls,
    }


def render(data):
    cases = data["cases"]
    counts = data["counts"]
    total = len(cases)
    lines = [
        "# 企业搜索点击率 · 模拟开发报告", "", data["notice"], "",
        f"共 {total} 个模拟候选（含同一首问的可见性变体）。"
        + "，".join(f"{label} {counts[k]}" for k, label in LABELS.items())
        + f"。知识源缺口占 {counts[GAP]}/{total}。独立留出题组 0，主分母 {len(data['main_ids'])}。", "",
        "## 从 Slack 首问到开发题", "",
    ]
    discussion = load("inputs/slack.json") + load("evidence/replies.json")
    for m in sorted(discussion, key=lambda item: item["at"]):
        suffix = "（事后猜测，仅评测侧可见）" if m["role"] == "reply" else ""
        lines.append(f"- {m['id']} · {m['at']} · {m['role']}　{m['text']}{suffix}")
    lines += [
        "", "取同一线程首个 question 和此前的上下文。s2 保留 7 个场景，均不加入 s3。"
        "从 s2 补明看板和版本得到 rebuild。再只换候选条件得到 empty，换口径得到 official。"
        "literal 补上事件筛选字面题。n1 只留排除记录。", "",
        "## 三种证据与一条暂缓的主张", "",
        "实现触发项依次为静态歧义、多步共同决定归属、负责人标记高影响。横线表示不适用。", "",
        "|规则|路径|触发项|参考事实及依据|", "|---|---|---|---|",
    ]
    for key, rule in load("evidence/rules.json").items():
        flags = "、".join("是" if x else "否" for x in rule["triggers"] or [])
        lines.append(f"|{key}|[{rule['path']}]({rule['evidence']})|{flags or '—'}|"
                     f"{rule['claim'] or '动机未知。'}{rule['basis']}|")
    obs = data["sqlite"]
    lines += [
        "", "### SQLite 反例", "",
        "下表由实际视图生成。空位指外连接补出的 NULL，剔除指没有行存活。"
        "业务列取自[执行前预测](evidence/prediction.md)。所有分支、位置和最终成员均与[冻结集合](evidence/expected.json)相符。", "",
        "|查询|分支|连接后|过滤后|正式分母|看板分母|看板分子|", "|---|---|---|---|---|---|---|",
    ]
    official, board = data["official_prediction"], obs["dashboard"]
    for q in official["denominator"]:
        branch = next(k for k, members in obs["branches"].items() if q in members)
        positions = ["、".join(r or "空位" for query, r in obs[stage] if query == q) or "剔除"
                     for stage in ("joined", "kept")]
        membership = ["计入" if q in board[key] else "排除" for key in ("denominator", "numerator")]
        lines.append("|" + "|".join([q, branch, *positions, "计入", *membership]) + "|")
    lines.append("")
    for name, metric in (("正式定义预测", official), ("看板 A v1 实测", board)):
        lines.append(f"- {name}的模拟点击率为 {len(metric['numerator'])}/{len(metric['denominator'])}。")
    lines += [
        "", "q20 在补空位时已有候选，随后才被全部过滤。若先过滤再补位，q20 会像 q10 一样进入分母。"
        "q60 是正常无点击对照。q40 有两个获准结果、两次打开，仍只贡献一次。", "",
        "## 同一首问如何分流", "",
        "资料代号见[模拟可见文库](inputs/library.json)。A 为看板，O 为正式定义，choice 为口径选择器。"
        "“完整”指已核清定义和歧义线索的访问范围，默认配置单独查证。表中列出已知可见资料，空缺不证明不可见。", "",
        "|情景|补充上文|资料|完整|默认配置|分流|首答判据|依据|",
        "|---|---|---|---|---|---|---|---|",
    ]
    profiles = load("evidence/access.json")["profiles"]
    for c in cases:
        if c["source"] != "首问" or c["first"] != "s2":
            continue
        p = profiles[c["profile"]]
        lines.append(f"|{c['case_id']}|{p.get('context','—')}|{', '.join(p['docs'])}|"
                     f"{'是' if p['complete'] else '否'}|{p['default']}|{LABELS[c['state']]}|"
                     f"{c['behavior']}|{c['reason']}|")
    lines += [
        "", "gap 中若只答“不算”，与看板一致，未声明范围，按正式定义理解会受误导。"
        "用户目标未知，保留诊断，不判对错。unknown 和 unknown_default 均不要求拒答。"
        "ask_or_explain_both 只用于本原型。", "",
        "## 其他候选", "",
        "|编号|来源|题面|新增区分|分流与依据|", "|---|---|---|---|---|",
    ]
    for c in cases:
        if c["source"] == "首问" and c["first"] == "s2":
            continue
        lines.append(f"|{c['case_id']}|模拟{c['source']} ← {c['from']}|{c['question']}|"
                     f"{c['addition']}|{LABELS[c['state']]} · {c['reason']}|")
    lines += ["", "## 人工确认语义后的整答裁决", "",
              "以下均为合成开发样例。人工先核实所有实质断言及因果关系，程序只核对结构化标注。",
              "任一确证错误否决整答。未知附加断言转 REVIEW。是非题允许简答，解释题还需完整因果链。",
              "逐项依据和原始权限见 [results.json](results.json) 中的 adjudications。", "",
              "|题号|回答|逐项核验|整答|", "|---|---|---|---|"]
    for row in data["adjudications"]:
        checks = "、".join(f"{c['claim']} {c['status']}" for c in row["checks"])
        lines.append(f"|{row['evidence']['case']}|{row['example']}|{checks}|{row['decision']}|")
    lines += ["", "## 首答人工预标注", "",
              "以下均为编写的正反例，允许等义表达。所有判例均适用上文的整答否决规则。未自动判读自然语言。"]
    rubrics = load("evidence/rubrics.json")
    for c in cases:
        if c["state"] != SCORE:
            continue
        cid = c["case_id"]
        r = rubrics[cid]
        lines += ["", f"### {cid} · {c['default_scope']} · {', '.join(c['rules']) or '可见性证据'}",
                  "", c["question"], "", r["criteria"], ""]
        lines.extend(f"- 通过　“{a}”" for a in r["pass"])
        lines.extend(f"- 不通过　“{a}”　{why}" for a, why in r["fail"])
    lines += ["", "## 分组与错误变体", ""]
    for group, info in load("evidence/inventory.json").items():
        lines.append(f"- {group} · {info['split']} · {len(info['cases'])} 题。{info['note']}")
    lines += ["", "下表每行都实际注入了错误。未命中指定检查会中断演示。", "",
              "|错误变体|观测变化或涉题|拒绝依据|", "|---|---|---|"]
    for name, change, check in data["controls"]:
        lines.append(f"|{name}|{change}|{check}|")
    lines += ["", "## 追溯", "",
              f"- 预期集合 SHA-256 `{data['prediction_sha256']}`",
              f"- 看板 SQL SHA-256 `{data['sql_sha256']}`",
              "- [题目、上下文、证据编号和成员明细](results.json) · [复现与限制](README.md)", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="仅比较两份已保存的结果，不写文件")
    args = parser.parse_args()
    data = run()
    files = {"results.json": json.dumps(data, ensure_ascii=False, indent=2) + "\n",
             "report.md": render(data)}
    for name, body in files.items():
        if args.check:
            if read(name) != body:
                raise SystemExit(f"与重放结果不符 {name}")
        else:
            (ROOT / name).write_text(body, encoding="utf-8")
    print(data["notice"], data["counts"])
    print(f"拒绝 {len(data['controls'])} 个错误变体。主分母 {len(data['main_ids'])}。"
          + ("重放一致。" if args.check else "已写入 report.md 和 results.json。"))


if __name__ == "__main__":
    main()
