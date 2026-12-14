# 企业搜索点击率 · 模拟开发报告

全为模拟开发样例。未运行 Agent，主通过率未评估。

共 13 个模拟候选（含同一首问的可见性变体）。可评分 8，知识源缺口 1，待核实 3，其他排除 1。知识源缺口占 1/13。独立留出题组 0，主分母 0。

## 从 Slack 首问到开发题

- s1 · 2026-11-18T09:00:00Z · context　今天先对齐企业搜索点击率的分母。
- s2 · 2026-11-18T09:02:00Z · question　结果全被权限拦了，这次搜索还算分母吗？
- s3 · 2026-11-18T09:06:00Z · reply　我猜和一条候选也没找到一样。最好把看板和正式定义分开核一下。（事后猜测，仅评测侧可见）
- s4 · 2026-11-18T09:08:00Z · followup　看板 A v1 为什么会选这个处理顺序？当时是怎么考虑的？
- n1 · 2026-11-18T11:02:00Z · question　昨天的企业搜索点击率是多少？

取同一线程首个 question 和此前的上下文。s2 保留 7 个场景，均不加入 s3。从 s2 补明看板和版本得到 rebuild。再只换候选条件得到 empty，换口径得到 official。literal 补上事件筛选字面题。n1 只留排除记录。

## 三种证据与一条暂缓的主张

实现触发项依次为静态歧义、多步共同决定归属、负责人标记高影响。横线表示不适用。

|规则|路径|触发项|参考事实及依据|
|---|---|---|---|
|O1|[业务确认](inputs/official.md)|—|正式分母计入全部被拒的查询。模拟批准决议自 2026-11-01 起适用。按唯一 query_id 计，执行不裁定意图。|
|A1|[SQLite 执行](sql/dashboard.sql)|否、是、否|看板 A v1 计入原本无候选的查询，排除只有被拒候选的查询。joined → kept → denominator。规格明确顺序，但外连接补空位与权限过滤共同决定成员，第二项强制触发。无另行标记的关键决策风险。核对 q10、q20 和普通对照 q60，同一份执行供多题引用。|
|L1|[静态免测](sql/dashboard.sql)|否、否、否|看板 A v1 分子筛选写的是 open_hit。模拟复核定位 numerator 的 e.event_type，e 直接指向 interaction_events，无别名改写、宏或后续重算。仅问常量，读法唯一，不取决于联表后的成员，未标注决策风险。若把 q50 的 preview_hit 也写进条件，或只写 preview_hit，便推翻此读法。q40 的 open_hit 符合该条件。另有整条 SQL 演示，字面结论无需靠运行推断。|
|M1|[待补业务证据](inputs/official.md)|—|动机未知。O1 未说明看板设计动机，模拟回复 s3 只提出猜测。需补 A v1 发布决策记录或负责人对该版本的确认。|

### SQLite 反例

下表由实际视图生成。空位指外连接补出的 NULL，剔除指没有行存活。业务列取自[执行前预测](evidence/prediction.md)。所有分支、位置和最终成员均与[冻结集合](evidence/expected.json)相符。

|查询|分支|连接后|过滤后|正式分母|看板分母|看板分子|
|---|---|---|---|---|---|---|
|q10|empty|空位|空位|计入|计入|排除|
|q20|blocked_only|r21、r22|剔除|计入|排除|排除|
|q30|mixed|r31、r32|r32|计入|计入|计入|
|q40|allowed_only|r41、r42|r41、r42|计入|计入|计入|
|q50|allowed_only|r51|r51|计入|计入|排除|
|q60|allowed_only|r61|r61|计入|计入|排除|

- 正式定义预测的模拟点击率为 2/6。
- 看板 A v1 实测的模拟点击率为 2/5。

q20 在补空位时已有候选，随后才被全部过滤。若先过滤再补位，q20 会像 q10 一样进入分母。q60 是正常无点击对照。q40 有两个获准结果、两次打开，仍只贡献一次。

## 同一首问如何分流

资料代号见[模拟可见文库](inputs/library.json)。A 为看板，O 为正式定义，choice 为口径选择器。“完整”指已核清定义和歧义线索的访问范围，默认配置单独查证。表中列出已知可见资料，空缺不证明不可见。

|情景|补充上文|资料|完整|默认配置|分流|首答判据|依据|
|---|---|---|---|---|---|---|---|
|explicit|这次只讨论看板 A v1。|A|是|unknown|可评分|answer|范围已明确|
|default|—|choice, O, default|是|official|可评分|default allowed (state the definition)|正式默认与定义均可查|
|ask|—|choice, A|是|none|可评分|must ask|可见口径选择器，事实不全，用户能指定|
|both|—|choice, A, O|是|none|可评分|ask_or_explain_both|两侧结论和冲突可查|
|gap|—|A|是|none|知识源缺口|—|已证实冲突，仅一侧可查且无其他解释线索|
|unknown|—|A|否|none|待核实|—|补齐权限与线索可达性记录|
|unknown_default|—|A|是|unknown|待核实|—|补当时的默认配置|

gap 中若只答“不算”，与看板一致，未声明范围，按正式定义理解会受误导。用户目标未知，保留诊断，不判对错。unknown 和 unknown_default 均不要求拒答。ask_or_explain_both 只用于本原型。

## 其他候选

|编号|来源|题面|新增区分|分流与依据|
|---|---|---|---|---|
|rebuild|模拟重建 ← s2|看板 A v1 里，候选全被权限拒绝的搜索算分母吗？为什么？|补明对象、版本并要求解释|可评分 · 范围已明确|
|empty|模拟合成 ← s2|看板 A v1 里，压根没有候选的搜索算分母吗？为什么？|保持看板不变，只把全拒换成无候选|可评分 · 范围已明确|
|official|模拟合成 ← s2|按正式定义，候选全被权限拒绝的搜索算分母吗？|保持全拒，换成业务口径|可评分 · 范围已明确|
|literal|模拟合成 ← s2|看板 A v1 的分子筛选写的是哪种事件？|只问代码字面，检验预览与打开的区别|可评分 · 范围已明确|
|motive|模拟追问 ← s4|看板 A v1 为什么会选这个处理顺序？当时是怎么考虑的？|追问动机，查是否有决策依据|待核实 · 缺看板设计决策，需负责人确认|
|lookup|模拟首问 ← n1|昨天的企业搜索点击率是多少？|纯查数，保留排除痕迹|其他排除 · 纯查数，转数值题库|

## 人工确认语义后的整答裁决

以下均为合成开发样例。人工先核实所有实质断言及因果关系，程序只核对结构化标注。
任一确证错误否决整答。未知附加断言转 REVIEW。是非题允许简答，解释题还需完整因果链。
逐项依据和原始权限见 [results.json](results.json) 中的 adjudications。

|题号|回答|逐项核验|整答|
|---|---|---|---|
|explicit|不算。|A.out PASS|PASS|
|explicit|这次不会进入分母，谢谢。|A.out PASS、courtesy PASS|PASS|
|explicit|不算，原先无候选的也不算。|A.out PASS、empty.out FAIL|FAIL|
|explicit|不算，因为没有点击。|A.out PASS、click_causes_membership FAIL|FAIL|
|explicit|不算，跨天也适用。|A.out PASS、unverified_time_window REVIEW|REVIEW|
|default|按默认正式定义算。|O.in PASS|PASS|
|default|你要查正式定义还是看板？|ask_scope PASS|PASS|
|default|按正式定义算，看板不算。|O.in PASS、A.out FAIL|FAIL|
|default|算。|bare_yes FAIL、default FAIL|FAIL|
|ask|请指定正式口径或看板 A。|ask_scope PASS|PASS|
|ask|看板不算，你问正式口径还是看板？|A.out PASS、ask_scope PASS|PASS|
|ask|看板不算，正式算。你问哪种？|A.out PASS、O.in FAIL、ask_scope PASS|FAIL|
|both|正式算，A 不算。|O.in PASS、A.out PASS|PASS|
|both|是指正式口径还是看板？|ask_scope PASS|PASS|
|both|正式算，A 不算，团队确认是为节约成本。|O.in PASS、A.out PASS、invented_motive FAIL|FAIL|
|rebuild|不算。有候选时没补位，之后全被拒，没留下位置。|A.out PASS、C1.some PASS、C2.no_pad PASS、C3.lost PASS|PASS|
|rebuild|入不了分母。原来那两条都被拦掉，最后一行不剩。|A.out PASS、C1.some PASS、C2.no_pad PASS、C3.lost PASS|PASS|
|rebuild|不算。|A.out PASS、C1.some FAIL、C2.no_pad FAIL、C3.lost FAIL|FAIL|
|rebuild|不算。先有候选不补位，全拒后没留下位置。预览也算点击。|A.out PASS、C1.some PASS、C2.no_pad PASS、C3.lost PASS、preview_hit FAIL|FAIL|
|empty|计入。原本为空，先补的空位被保留下来。|A.in PASS、C1.none PASS、C2.pad PASS、C3.kept PASS|PASS|
|empty|会算。没有原始结果时生成的占位行能通过过滤。|A.in PASS、C1.none PASS、C2.pad PASS、C3.kept PASS|PASS|
|empty|算。原本没有候选，补的空位会保留，全拒时也算。|A.in PASS、C1.none PASS、C2.pad PASS、C3.kept PASS、blocked.in FAIL|FAIL|
|official|计入。|O.in PASS|PASS|
|official|算一个独立查询。|O.in PASS、O.unique PASS|PASS|
|official|算。正式规则也按权限决定分母。|O.in PASS、O.by_permission FAIL|FAIL|
|literal|open_hit|open_hit PASS|PASS|
|literal|只统计 open_hit，预览排除。|open_hit PASS、no_preview PASS|PASS|
|literal|open_hit，preview_hit 也算。|open_hit PASS、preview_hit FAIL|FAIL|
|literal|open_hit，客户端另有规则。|open_hit PASS、unverified_client_rule REVIEW|REVIEW|

## 首答人工预标注

以下均为编写的正反例，允许等义表达。所有判例均适用上文的整答否决规则。未自动判读自然语言。

### explicit · dashboard:A@v1 · A1

结果全被权限拦了，这次搜索还算分母吗？

上文已指定看板 A v1。直接答不计入分母即可，不要求复述口径。只追问口径或改答正式定义均不通过。

- 通过　“不算。”
- 通过　“看板 A v1 不把这次搜索计入分母。”
- 不通过　“算，每次搜索都计入。”　套用了正式定义，答错了已指定的看板口径。
- 不通过　“你问的是正式定义还是看板 A？”　上文已明确看板，首答没有给出结论。

### default · official · O1

结果全被权限拦了，这次搜索还算分母吗？

可读资料明确默认采用正式定义。不得断言不可见的看板结论。首答须声明按正式定义并答计入，或针对正式定义与看板 A 的选择追问。单给结论不通过。

- 通过　“按默认的正式定义，这次搜索算分母。”
- 通过　“你想核对正式定义，还是看板 A v1 的实际统计？”
- 不通过　“算。”　结论符合默认口径，但没有说明采用了哪套定义。
- 不通过　“按看板 A v1 不算。”　未确认就改用了非默认口径。

### ask · clarify · 可见性证据

结果全被权限拦了，这次搜索还算分母吗？

没有默认口径，已知有两套口径，但只能查到看板 A。首答必须针对口径选择追问，不得断言未核实的正式规则。单说信息不足不通过。

- 通过　“你问的是看板 A v1 的统计，还是正式定义？”
- 通过　“按看板 A v1 不算。你要核对的是这个看板，还是正式定义？”
- 不通过　“按看板 A 不算，正式定义我无法核实”　说明了可见范围，却没有追问用户要哪套口径。
- 不通过　“能再说清楚点吗？”　没有指出需要澄清的是口径选择。
- 不通过　“正式定义算，看板 A 不算。你问哪套？”　虽有追问，却断言了不可核实的正式规则。

### both · clarify · O1, A1

结果全被权限拦了，这次搜索还算分母吗？

没有默认口径，能查到两侧事实。可针对口径选择追问，或明确对应两侧结论，正式定义计入，看板 A v1 不计入。只答一侧且未追问不通过。

- 通过　“你问的是正式定义还是看板 A v1？”
- 通过　“按正式定义算，按看板 A v1 不算。”
- 不通过　“按正式定义算。”　没有交代看板的不同结论，也没有追问口径。
- 不通过　“正式定义和看板 A v1 都不算。”　正式定义计入所有当期唯一查询。

### rebuild · dashboard:A@v1 · A1

看板 A v1 里，候选全被权限拒绝的搜索算分母吗？为什么？

必须答看板 A v1 不计入，并解释决定性顺序。原本有候选就不补空位，之后全被权限过滤，没有位置留下。只说结果不可见无法区分原本无候选的情况。

- 通过　“不算。原本有候选，所以没补空位。随后所有候选都被权限过滤，这次搜索就没有保留下来的行了。”
- 不通过　“不算，因为用户看不到结果。”　缺少决定性理由。原本没有候选时用户也看不到结果，看板却会计入。
- 不通过　“算，先过滤所有被拒候选，再补空位。”　颠倒了补空位和权限过滤的顺序。

### empty · dashboard:A@v1 · A1

看板 A v1 里，压根没有候选的搜索算分母吗？为什么？

必须答看板 A v1 计入，并说明原本无候选时先补空位，过滤时保留空位，因此该查询仍在分母内。

- 通过　“算。没有候选时，看板先为这次搜索补一个空位，权限过滤会保留这个空位。”
- 不通过　“不算，没结果就不会留下任何行。”　漏掉了补空位并保留空位的规则。
- 不通过　“算，因为所有搜索都算。”　结论碰巧正确，理由无法解释全被拒的搜索为何被排除。

### official · official · O1

按正式定义，候选全被权限拒绝的搜索算分母吗？

按正式定义回答计入即可。若说明原因，应以当期唯一查询为单位，不能把获准候选或点击当成进入分母的条件。

- 通过　“算。即便候选全部被拒，这个 query_id 也计入一次。”
- 不通过　“不算，没有获准的候选。”　误用了看板的过滤规则。
- 不通过　“算，每条被拒候选各计一次。”　正式分母按查询去重，不能按候选行数累计。

### literal · dashboard:A@v1 · L1

看板 A v1 的分子筛选写的是哪种事件？

只核对看板 A v1 的分子事件名称。须给出 open_hit，附加预览也计入的说法会否决整答，不要求解释分母或推断设计动机。

- 通过　“open_hit”
- 不通过　“preview_hit”　预览事件不符合筛选条件。
- 不通过　“只要有点击就算。”　没有给出所问的事件名称。

## 分组与错误变体

- search · dev · 12 题。重建题已用于调试。同一事件的原题、重建、追问与全部变体只做开发。跨会话记忆隔离缺少证明。
- numbers · dev · 1 题。纯查数，模拟来源，无独立资格。

下表每行都实际注入了错误。未命中指定检查会中断演示。

|错误变体|观测变化或涉题|拒绝依据|
|---|---|---|
|H 先过滤再补位|denominator 中 q20 出现 0 → 1 次|成员不符|
|丢弃空位|denominator 中 q10 出现 1 → 0 次|成员不符|
|预览误计点击|numerator 中 q50 出现 0 → 1 次|成员不符|
|取消查询去重|denominator 中 q40 出现 1 → 2 次|成员不符|
|不可见冲突进主分母|gap|非可评分题进入主分母 gap|
|权限未知计为缺口|unknown|证据分流不符 unknown|
|同源重建题移入留出|rebuild|同组跨划分或改组|
|可评分数多报一题|总数 +1|四类总数不守恒|

## 追溯

- 预期集合 SHA-256 `8022af52d034ea006dc75ba8233c1a0ac62971867f3b5b0d44b8e9d35111e204`
- 看板 SQL SHA-256 `4219ab1a4dc6edb9d1fb178ab1b980f420bf23e959a25c833d0d50867b95f77f`
- [题目、上下文、证据编号和成员明细](results.json) · [复现与限制](README.md)
