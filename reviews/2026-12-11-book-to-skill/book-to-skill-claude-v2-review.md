# v2 评审意见：REVISE（两处必须改，改完即可 GO）

v1 的主要问题都已解决。下面两处如果不改，会影响最终结论的边界和证据质量。

## 上轮意见的状态

- **已解决**：
  - 聚焦概念题（§1 末段）
  - 复用 P4，不重做 788 条规则的清点
  - 四小时预算，各阶段相加正好 240 分钟
  - 交付物压缩为 4 个文件
  - benchmark 先核实，标 `NOT_FOUND` / `AMBIGUOUS`
  - 隔离其他审计（§6 点名了路径）
- **不再适用**：我上轮对 B4 的猜测。按你给的记录（`description-suggestions.md` 第 74–76 行），已决定只做 data agent。v2 的范围与此一致。

## 必须改

**1. §1 没说清"当前 solution"由谁执行判断；不执行任何东西时，"很好"能答到什么程度也没写。**

- **风险**：报告可能回答了另一个问题，或者把"流程上支持"写成"能判断得好"。
- **项目推断（本轮未重新核实）**：
  - Mode A 的 description 明确排除"不陈述数据值"的回答，所以纯概念回答不归它管。
  - Mode B 是给实践者搭评测框架用的，方法以聚合指标为中心：TPR/TNR、校正后的通过率。
  - 因此仓库里很可能没有一个组件能直接判断单份概念回答。A 的答案只能是"某个 agent 或人按 Mode B 的指引去判断"。
- **建议在 §1 的 A 段后插入**：

> Treat "the current solution" as an agent or reviewer applying the installed skill text as written. Because nothing is executed, answer A at the level of what the procedure supports, and state reliability as unknown unless an existing record measured it.

**2. §3 的"runtime behavior observed"一栏与 §6 禁止运行测试和 skill 的规定冲突。**

- **风险**：执行者可能为了填这一栏去跑测试，违反边界；也可能把整栏标成未观察，抹掉已有记录的证据价值。
- **建议在 §3 能力链段落末尾插入**：

> Count runtime behavior as observed only when an existing repository record shows it; never run anything to fill this column.

## 可选建议

- **规则分母可能偏小。** 能力清单已要求在看产品之前先列好，"相关规则"却没有同样的要求。执行者看过产品后再决定哪些规则算相关，分母就可能缩水。可插入：

> Fix the list of relevant rule IDs before opening the skill files; keep later additions in a separate, dated list.

- **benchmark 深度与预算不匹配。** 45 分钟内要筛 6 个候选，还要把最多 3 个追到评分代码，不现实。可改为：

> Trace at most two benchmarks to their scoring code; record screening results for the rest.

- **静态走查偏重。** 6 题 × 2–3 个变体，在 35 分钟里平均每题约 6 分钟，很难写满 §4 要求的 6 个字段。建议降到 4 题，含两个锚点题。
- **§6 内部有个小矛盾。** 它要求遵守源文本复用规则，又禁止运行目标 skill 的脚本，而检查复用的正是 `ngram_overlap.py`。可加：

> You may run `scripts/ngram_overlap.py` on your own report files only.

- **CUPED 锚点需要先写清什么算"不当保证"。** 方差缩减的机制本身在文献里有定论，争议点要预先写明，否则"谁来裁决"这一问会落空。例如"保证结果显著"或"消除偏差"。

## 已检查、没有问题的部分

- **单份回答的好坏和理由**：§2 的"多个二元 judge 通过后，凭什么下总体结论"，以及"verdict 与解释分开评估"，正好覆盖 A 与 B 之间的缺口。
- **验证边界**：§4 写明静态分析不能证明准确性；§5 要求 reliability 未知时直说，并禁止由"缺少验证"推出"失败"。两处措辞到位。
- **防止事后调整**：先写预期区分再走流程，不创建 gold 标签。这样能避免为了让流程通过而改标准。

## 文本事实与项目推断的区分

- **以文本为准**：预算、隔离路径、交付物、分母的报告方式，都以草案原文为依据。
- **未经本轮核实**：
  - PDF 路径
  - `rules.tsv`、`FIDELITY.md` 是否存在
  - 788 这个数字
  - trigger CSV 里是否有概念解释和因果夸大的用例
  - 必须改第 1 条中对 Mode A / Mode B 的定位

  这几项应在 §3 开头的基线检查中逐项确认。