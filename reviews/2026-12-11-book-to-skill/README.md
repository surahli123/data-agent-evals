# Data Agent 纯文字概念题评估 · Prompt 评审

2026-12-11 · [当前稿 v2.1](book-to-skill-prompt-v2.1.md) 已通过 Claude Code [最终评审](book-to-skill-claude-v2.1-review.md)，结论为 **GO**。两处必改和五项可选建议均已处理，无阻断项。通过评审仅表示 prompt 已就绪。用户尚未批准执行本专题的审计，未启动相关实验或 Persistent 任务。

## 已确认的方向

用户希望知道现有方案能否可靠判断单份概念题答案的好坏，并解释决定性原因。A 是这个目标，B 是用 Mode B 构建和验证可复用评测器的拟议路径，C 即运行时自检，另行讨论。保留原教材、项目实现和公开 benchmark 三条证据线。暂不预设通用评分维度或新增模式。

关键问题仍然开放。即使多个专项 judge 全部通过，能否判定整份回答合格？若评测器只覆盖已知错误，就要说明还有哪些错误可能漏掉，并独立检查判定理由是否成立。

## 评审记录

| 材料 | 内容 |
|---|---|
| [两次会话的专题讨论](discussion.md) | 从最初提问、用户追问依据、方法比较到 v2.1 最终评审，按时间保留修正过程 |
| [v1 原文](book-to-skill-prompt-v1.md) · [Claude Code 首轮原文](book-to-skill-claude-response.txt) | 从全面的教材蒸馏审计收窄到概念题评估 |
| [v2 原文](book-to-skill-prompt-v2.md) · [完整 diff](book-to-skill-v1-to-v2.diff) | 保留定向教材追溯、P4 既有证据、静态走查及独立 benchmark 比较 |
| [Claude Code 第二轮原文](book-to-skill-claude-v2-review.md) | 两处必改、五项可选建议及保留项 |
| [v2.1 全文](book-to-skill-prompt-v2.1.md) · [v2 → v2.1 完整 diff](book-to-skill-v2-to-v2.1.diff) | 明确判定主体和运行证据来源，落实五项可选建议的处理决定 |
| [Claude Code 第三轮原文](book-to-skill-claude-v2.1-review.md) | **GO**，逐项核对七条意见，另列四项非阻断风险 |

首轮评审提出的 B4 待定说法已撤回。[项目决策](../../evals/triggers/description-suggestions.md#L74-L76)记录适用范围为 Data Agents。评价 Data Agent 的概念解释仍可在此范围内讨论。[触发样例](../../evals/triggers/data-agent-evals.csv#L4)表明设计者考虑过因果夸大，不能据此推断评测准确率。

## 第二轮评审与建议处理方式

Claude Code 复用了首轮的项目会话上下文，使用临时副本。输入包含 v2 全文和上一轮要点。本轮关闭工具，未重新查阅项目、教材或外部来源。以下保留当时的建议。用户批准了 Codex 的处理方式，实际措辞见 v2.1，v2 原文未改。

### 两处建议优先修改

1. **§1 明确谁在判断。** 同意澄清。Claude 建议采用已安装的 skill 文本，但 v2 指定了仓库基线，两者可能不同。建议以指定仓库版本为准，分别说明现有组件可直接完成什么、人或 agent 按文档可以做什么、哪些还需要另建评测器。可补入以下英文。

   > Use the recorded repository revision as the baseline. Distinguish a verdict available from an existing component, a judgment a reviewer or agent can make by following the documented procedure, and a judgment that requires building a new evaluator. State reliability as unknown unless existing evidence measures it on comparable answers.

2. **§3 限定运行证据。** 同意写清已有记录的使用方式。静态评审与引用历史实测可以并存。关键在于明确记录的版本、任务和样本是否可比。可补入以下英文。

   > Count runtime behavior as observed only when an existing record documents it. Cite the version, task and observed outcome, explain comparability, and mark absent evidence as unverified. Do not run anything to fill this field.

### 五项可选建议

| Claude Code 建议 | Codex 判断 |
|---|---|
| 先冻结相关规则 ID | 先定纳入标准和初始清单，允许有理由的增补。保留未提取、无 ID 的教材能力。 |
| 最多深挖两个 benchmark | 以两个为优先，保留候选筛选记录。第三个只在能提供独特证据且预算允许时追加。 |
| 静态走查降到四题 | 先做四题，保留 precision/recall、CUPED 两个锚点，其余按信息价值选择。没有覆盖的场景列明。 |
| 允许执行重合检查脚本 | 先核实项目要求及脚本实际路径。暂不扩大执行权限，未检查时写明。 |
| 具体化 CUPED 错误断言 | 可用“保证实验结果显著”作为待核实的候选错误。先说明裁决依据，不能直接把样例当作金标。 |

修订时已确认[重合检查脚本](../../skills/data-agent-evals/scripts/ngram_overlap.py)存在，[设计方案](../../designs/2026-12-01-data-agent-evals-plan.md#L25)记录了项目的保真度要求。本轮没有运行该脚本。v2.1 §6 要求在未来静态评估中将此项记为 `NOT_RUN`。

## v2.1 最终评审

复用前两轮的 Claude Code 项目会话上下文，在关闭工具的临时副本中发送 v2.1 全文和第二轮评审原文。评审仅针对 prompt。Claude Code 认为静态走查的范围安排基本足够，另六项处理充分。保留 v2.1 原文。

| 非阻断风险 | Codex 对意见的判断 |
|---|---|
| 仓库版本未必能确定教材和规则台账版本 | 建议未来获准执行时记录 PDF 和 `rules.tsv` 的 SHA-256。`git check-ignore -v` 确认 `.work/analyze/rules.tsv` 命中 `.gitignore` 第 1 行。 |
| 未提交的材料可能引入其他审计的结论 | 本轮仅通过 Git 确认 `designs/2026-12-11-codex-audit-fix-plan.md` 为未跟踪文件，未读取内容。建议将未提交的设计材料与版本基线隔离，单独标识明确列入范围的外部资料和本地台账。 |
| 对专家分歧处理能力的判断可能过强 | Claude 提到的 `kappa.py` 缺陷本轮未验证。不能据脚本存在或局部测试通过就推断整个分歧处理流程有效。 |
| 教材和走查时间紧 | 保留四小时上限，按 v2.1 记录未覆盖的题型与能力，不推断完整覆盖。 |

## 可追溯性

第二轮发送的 v2 正文共 13,472 字节，SHA-256 为 `8eb57c9383df67778fc4e800924cf039a7cae6c043d7d72e60537fc360f2bfd5`。

第三轮发送的 v2.1 正文共 15,179 字节，SHA-256 为 `72617f2226057b65cc3151f2adf51783c6601908a077ca7514ad1cb6d698c84b`，与仓库原文逐字节相同。各版 prompt 与 Claude 回复按原文保存。原始会话日志、凭据与无关任务未纳入。
