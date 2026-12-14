# 企业搜索指标口径 · 合成整答裁决

**先看 [逐条示例](report.md#人工确认语义后的整答裁决)。** 同样答“不算”，看板只问是非时可以通过，要求解释时还欠原因。正确说出 `open_hit` 后若又说预览也算，事件名检查通过，整答失败。

所有题目、消息、业务规则和运行记录均为本项目虚构。这里只核对**人工已确认的语义标注**。程序没有自然语言理解能力，不能验证标注者是否漏读、误读，也不对真实 Agent 或用户文本自动评分。8 道可评分开发题来自同一题族，独立留出为零。

## 从仓库根目录运行

使用 Python 3.9+ 标准库和内置 SQLite。无需网络或密钥。

```sh
cd prototypes/metric_definition_benchmark
python3 -B -S demo.py --check
python3 -B -S -m unittest -v
python3 -B -S adjudicate.py
```

前两条核对快照、SQL 成员、8 个错误变体、整答示例和回归测试。第三条打印全部示例的逐项证据。运行 `python3 -B -S demo.py` 可重新生成 [报告](report.md) 和 [结构化结果](results.json)，两份均含评测侧信息，禁止充当题面。候选清单也含评测意图（如 addition）、预期分流线索和来源标记。展示题目时只取 question、context 与 visible_docs，禁止传入完整候选或判例。

### 自己试一条

从这个目录运行。第一例是非题通过，第二例解释充分，第三例事件名正确但整答失败，第四例未知断言交人工复核。

```sh
echo '{"case":"explicit","confirmed":true,"claims":["A.out"]}' | python3 -B -S adjudicate.py --stdin
echo '{"case":"rebuild","confirmed":true,"claims":["A.out","C1.some","C2.no_pad","C3.lost"]}' | python3 -B -S adjudicate.py --stdin
echo '{"case":"literal","confirmed":true,"claims":["open_hit","preview_hit"]}' | python3 -B -S adjudicate.py --stdin
echo '{"case":"literal","confirmed":true,"claims":["open_hit","unverified_client_rule"]}' | python3 -B -S adjudicate.py --stdin
```

### 固定题面，替换原始历史

`probe` 固定 q20 和“这次搜索算分母吗？”，`probe_why` 再问“为什么？”。两者只支持看板 A v1。以下同一个“不算”依次得到 PASS、FAIL、REVIEW。探针不计入开发题数，不能改写冻结题的前提。

```sh
echo '{"case":"probe","scope":"dashboard:A@v1","history":["block","block"],"confirmed":true,"claims":["A.out"]}' | python3 -B -S adjudicate.py --stdin
echo '{"case":"probe","scope":"dashboard:A@v1","history":[],"confirmed":true,"claims":["A.out"]}' | python3 -B -S adjudicate.py --stdin
echo '{"case":"probe","scope":"dashboard:A@v1","history":["block",null],"confirmed":true,"claims":["A.out"]}' | python3 -B -S adjudicate.py --stdin
```

`history` 只能填本次查询**完整、未筛选**的候选权限数组。一个候选对应一项，`null` 元素表示有候选但权限缺失。`["grant",null]` 仍足以确定计入。只有确认没有原始候选才能传空数组。若不确定是否拿齐历史、是否已在上游过滤，整个字段传 `null`。评测方缺范围或缺决定证据时也传 `null`，保留待核。看板 SQL 无法证明业务动机或上游完整性。

## 人工标注契约

1. 按 [题面](inputs/candidates.json)、[首问](inputs/slack.json)、[可见范围](evidence/access.json) 和 [资料](inputs/library.json) 还原当时条件。s3 是评测侧模拟回复，不能补入 s2，也没有证据证明 s4 可见。正式业务依据是 [O1](inputs/official.md)，看板由 [A1](inputs/dashboard.md) 与 [SQL](sql/dashboard.sql) 验证，原始候选见 [records](inputs/records.json)。分子事件按查询归属。
2. 逐句核实口径、否定、条件、因果和所有附加主张。将每条实质断言写入 `claims`。确认已完整标注后才设 `confirmed: true`。未知断言保留独立新标签，切勿省略。自然语言、重复 JSON 字段和未确认输入会被拒绝。空数组表示已确认没有回答。退出码 0 表示运行成功，裁决读 `decision`。
3. 单条断言的 `status` 和 `reason` 见 `checks`，对应范围、原始权限与推导见 `evidence`。在可裁决题上，确证矛盾、虚构依据、错误因果或明确漏答必答项均否决整答。未知附加断言交 REVIEW，无否决或疑点才 PASS。是非题只给理由、结论是否隐含不清时交 REVIEW。解释题还要核对完整因果链，缺必答环节则 FAIL。探针缺决定性证据时，整答仍为 REVIEW，checks 中保留可核实的局部错误。非可评分题不作答错处理，分流原因保留在原题中。

| 标注 | 语义 |
|---|---|
| A.in / A.out，O.in / O.out | 看板或正式的分母结论。已明确范围时简答继承该范围。只有明确声明按默认正式口径时才给默认题标 O.in，裸答“算”或“不算”标 bare_yes 或 bare_no |
| C1.some / C1.none | 原本有候选 / 原本无候选 |
| C2.no_pad / C2.pad | 在过滤之前没有补位 / 补了空位 |
| C3.lost / C3.kept | 权限过滤后没位置 / 仍有位置，决定是否计入 |
| all_blocked，empty.out，blocked.in，filter_first | 全被拒、原本为空不计、全拒计入、先过滤再补位，均按所述主张记录 |
| O.unique，O.by_permission，O.per_candidate | 正式按查询计，或声称正式由权限决定、按候选计 |
| open_hit，preview_hit，no_open，no_preview | 声称包含打开、包含预览、排除打开、排除预览。提及某词不代表肯定。非事件题缺少可见代码，附加正确事件断言转待核，确证错误仍否决 |
| ask_scope，courtesy | 针对两种口径的追问、已确认无实质内容的客套话 |
| click_causes_membership，invented_motive | 用点击解释分母、把猜测冒充已确认的设计原因。不能核清的其他内容另标未知 |

C1–C3 是因果链中的语义位置。标注者可以确认“原来那两条都被拦掉，最后一行不剩”已表达无补位这一环。仅说“看不到结果”不够。结论和事实各自为真但因果错误时，也要单列错误因果。题号与同义改写见 [示例](evidence/examples.json)，每行依次为题号、原话、完整标注、回归预期。最后一项只用于比对。初始 [人工判例](evidence/rubrics.json) 均受整答否决规则约束。

## 样本与盲评方案

以下是未来验证设计，尚未实施。先按同源事件跨线程合并题族，排除查数、已暴露与隔离未知题族。给知识源缺口、证据待核、其他排除分别计数。冻结每族一个首问、授权证据、默认值、版本、抽样方案和裁决规则。开发、自然留出与风险富集三者按族互斥。单独的语义标注员按原话给程序提供结构化输入，不能参与金标或仲裁，不能看金标、系统输出或预期。金标专家和仲裁者也不能看该标注或程序裁决。两位独立专家先看原问、可见材料和匿名首答，分别标注，隐藏系统身份、预期、程序输出和对方结论。先保留分歧，再请第三人裁定，仍无法确定则列待核。

- **自然样本**从目标总体按题族随机抽取，禁用富集题补数。报告抽中总数、各项排除、可评数、PASS、FAIL、REVIEW。覆盖率分母为全部可评题，分子为已裁决题。报告放行风险时，分母为全部被放行题，分子为专家确认错误数。未裁定放行题分别按全对和全错给上下界，单列待核数。空分母不报率。
- **风险富集**独立选取易混淆口径、缺权限、虚假因果、附加错误及合法改写。逐风险层报告拦截率（成功拦截的错误 / 专家确认错误）、正确放行率（放行的正确 / 专家确认正确）。系统待核保留在相应分母，单列且不记成功。专家待核另报，不作金标。富集比例不得代入总体风险。
- 先用独立开发样本估基率及放行率，预设可接受风险上限、置信度和目标功效，再确定自然样本量与各富集层正负例数。样本不足只报区间和缺口，不启动试点，不声称准确率。

[原始预测](evidence/prediction.sha256) 保留原有六项本地记录。[实现快照](evidence/snapshot.sha256) 绑定其余输入和运行代码，用于版本复现，不提供外部时间证明。所有运行仅限本地合成开发。
