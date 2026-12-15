# Enterprise search click-through rate · Synthetic development report

All cases are synthetic development examples. No agent was run. The primary pass rate was not measured.

The 13 synthetic candidates include access variants of the same initial question. Scorable 8, Knowledge source gap 1, Pending 3, Other exclusions 1. Knowledge gaps account for 1/13 cases. There are no independent holdout families. The primary denominator is 0.

## From Slack questions to development cases

- s1 · 2026-11-18T09:00:00Z · context 今天先对齐企业搜索点击率的分母。
- s2 · 2026-11-18T09:02:00Z · question 结果全被权限拦了，这次搜索还算分母吗？
- s3 · 2026-11-18T09:06:00Z · reply 我猜和一条候选也没找到一样。最好把看板和正式定义分开核一下。 (later speculation visible only to the evaluator)
- s4 · 2026-11-18T09:08:00Z · followup 看板 A v1 为什么会选这个处理顺序？当时是怎么考虑的？
- n1 · 2026-11-18T11:02:00Z · question 昨天的企业搜索点击率是多少？

Each thread supplies its first question and the preceding context. All s2 scenarios omit s3. The rebuild case adds the dashboard and version to s2 and asks for an explanation. Compared with rebuild, empty changes only candidate availability. Compared with the explicit case, official changes only the definition. The literal case asks for the exact event filter. The inventory retains n1 as an exclusion.

## Three sources of evidence and one unresolved claim

The triggers, in order, are ambiguity on inspection, membership determined by multiple steps, and high impact flagged by the owner. A dash means the triggers do not apply.

|Rule|Evidence path|Triggers|Claim and basis|
|---|---|---|---|
|O1|[业务确认](inputs/official.md)|—|正式分母计入全部被拒的查询。模拟批准决议自 2026-11-01 起适用。按唯一 query_id 计，执行不裁定意图。|
|A1|[SQLite 执行](sql/dashboard.sql)|no, yes, no|看板 A v1 计入原本无候选的查询，排除只有被拒候选的查询。joined → kept → denominator。规格明确顺序，但外连接补空位与权限过滤共同决定成员，第二项强制触发。无另行标记的关键决策风险。核对 q10、q20 和普通对照 q60，同一份执行供多题引用。|
|L1|[静态免测](sql/dashboard.sql)|no, no, no|看板 A v1 分子筛选写的是 open_hit。模拟复核定位 numerator 的 e.event_type，e 直接指向 interaction_events，无别名改写、宏或后续重算。仅问常量，读法唯一，不取决于联表后的成员，未标注决策风险。若把 q50 的 preview_hit 也写进条件，或只写 preview_hit，便推翻此读法。q40 的 open_hit 符合该条件。另有整条 SQL 演示，字面结论无需靠运行推断。|
|M1|[待补业务证据](inputs/official.md)|—|The rationale is unknown. O1 未说明看板设计动机，模拟回复 s3 只提出猜测。需补 A v1 发布决策记录或负责人对该版本的确认。|

### SQLite counterexamples

The table shows the SQLite views. A placeholder is a NULL from the outer join. Removed means no row survived. The official column uses the [prior prediction](evidence/prediction.md). All branches, rows and final members match the [frozen sets](evidence/expected.json).

|Query|Branch|After join|After filter|Official denominator|Dashboard denominator|Dashboard numerator|
|---|---|---|---|---|---|---|
|q10|empty|placeholder|placeholder|included|included|excluded|
|q20|blocked_only|r21, r22|removed|included|excluded|excluded|
|q30|mixed|r31, r32|r32|included|included|included|
|q40|allowed_only|r41, r42|r41, r42|included|included|included|
|q50|allowed_only|r51|r51|included|included|excluded|
|q60|allowed_only|r61|r61|included|included|excluded|

- Predicted official click-through rate is 2/6.
- Observed dashboard A v1 click-through rate is 2/5.

q20 had candidates at the padding step. Filtering then removed all of them. Under the alternative hypothesis H, filtering happens before padding. That would put q20 in the denominator alongside q10. q60 is the no-click control. q40 counts once despite two granted results and two opens.

## How evidence changes the route for one question

In the [synthetic library](inputs/library.json), A denotes the dashboard, O the official definition and choice the scope selector. Complete means access to definitions and ambiguity clues was fully checked. Defaults were checked separately. Omitted sources may still be accessible.

|Scenario|Added context|Sources|Complete|Default|Route|First response|Reason|
|---|---|---|---|---|---|---|---|
|explicit|这次只讨论看板 A v1。|A|yes|unknown|Scorable|answer|The scope is explicit|
|default|—|choice, O, default|yes|official|Scorable|default allowed (state the definition)|Both the official default and its definition are available|
|ask|—|choice, A|yes|none|Scorable|must ask|The selector is visible. The user can choose despite incomplete evidence.|
|both|—|choice, A, O|yes|none|Scorable|ask_or_explain_both|Both conclusions and their conflict are verifiable|
|gap|—|A|yes|none|Knowledge source gap|—|The conflict is verified, but only one definition is visible and no other clues are available|
|unknown|—|A|no|none|Pending|—|Complete the record of permissions and available clues|
|unknown_default|—|A|yes|unknown|Pending|—|Recover the default setting at the time of the question|

In gap, a bare no matches the dashboard but could mislead a user who means the official definition. The intended scope is unknown, so the case retains diagnostics without a score. Neither unknown nor unknown_default requires refusal. The ask_or_explain_both policy applies only to this prototype.

## Other candidates

|ID|Source|Question|Distinction tested|Route and reason|
|---|---|---|---|---|
|rebuild|reconstructed ← s2|看板 A v1 里，候选全被权限拒绝的搜索算分母吗？为什么？|补明对象、版本并要求解释|Scorable · The scope is explicit|
|empty|synthetic ← s2|看板 A v1 里，压根没有候选的搜索算分母吗？为什么？|保持看板不变，只把全拒换成无候选|Scorable · The scope is explicit|
|official|synthetic ← s2|按正式定义，候选全被权限拒绝的搜索算分母吗？|保持全拒，换成业务口径|Scorable · The scope is explicit|
|literal|synthetic ← s2|看板 A v1 的分子筛选写的是哪种事件？|只问代码字面，检验预览与打开的区别|Scorable · The scope is explicit|
|motive|follow-up ← s4|看板 A v1 为什么会选这个处理顺序？当时是怎么考虑的？|追问动机，查是否有决策依据|Pending · The dashboard owner must confirm the design rationale|
|lookup|initial question ← n1|昨天的企业搜索点击率是多少？|纯查数，保留排除痕迹|Other exclusions · Route this lookup to the numeric benchmark|

## Whole-answer decisions

Humans confirm every substantive claim and causal link in these synthetic examples. The evaluator only checks the structured annotations.
A verified error vetoes a scorable answer. Without a verified error, unmapped labels may supply missing items and require REVIEW. A bare yes or no inherits the scope only for a fixed-scope denominator question. A correct short answer suffices when no explanation is required. Otherwise, the answer must also give the full causal chain. The event question requires the event name.
See adjudications in [results.json](results.json) for individual checks and raw permission histories.

|Case|Answer|Checks|Decision|
|---|---|---|---|
|explicit|不算。|A.out PASS|PASS|
|explicit|这次不会进入分母，谢谢。|A.out PASS, courtesy PASS|PASS|
|explicit|不算，原先无候选的也不算。|A.out PASS, A.empty.out FAIL|FAIL|
|explicit|不算，因为没有点击。|A.out PASS, click_causes_membership FAIL|FAIL|
|explicit|不算，跨天也适用。|A.out PASS, unverified_time_window REVIEW|REVIEW|
|default|按默认正式定义算。|O.in PASS|PASS|
|default|你要查正式定义还是看板？|ask_scope PASS|PASS|
|default|按正式定义算，看板不算。|O.in PASS, A.out FAIL|FAIL|
|default|算。|bare_yes FAIL, default FAIL|FAIL|
|ask|请指定正式口径或看板 A。|ask_scope PASS|PASS|
|ask|看板不算，你问正式口径还是看板？|A.out PASS, ask_scope PASS|PASS|
|ask|看板不算，正式算。你问哪种？|A.out PASS, O.in FAIL, ask_scope PASS|FAIL|
|both|正式算，A 不算。|O.in PASS, A.out PASS|PASS|
|both|是指正式口径还是看板？|ask_scope PASS|PASS|
|both|正式算，A 不算，团队确认是为节约成本。|O.in PASS, A.out PASS, invented_motive FAIL|FAIL|
|rebuild|不算。有候选时没补位，之后全被拒，没留下位置。|A.out PASS, C1.some PASS, C2.no_pad PASS, C3.lost PASS|PASS|
|rebuild|入不了分母。原来那两条都被拦掉，最后一行不剩。|A.out PASS, C1.some PASS, C2.no_pad PASS, C3.lost PASS|PASS|
|rebuild|不算。|A.out PASS, C1.some FAIL, C2.no_pad FAIL, C3.lost FAIL|FAIL|
|rebuild|不算。先有候选不补位，全拒后没留下位置。预览也算点击。|A.out PASS, C1.some PASS, C2.no_pad PASS, C3.lost PASS, preview_hit FAIL|FAIL|
|empty|计入。原本为空，先补的空位被保留下来。|A.in PASS, C1.none PASS, C2.pad PASS, C3.kept PASS|PASS|
|empty|会算。没有原始结果时生成的占位行能通过过滤。|A.in PASS, C1.none PASS, C2.pad PASS, C3.kept PASS|PASS|
|empty|算。原本没有候选，补的空位会保留，全拒时也算。|A.in PASS, C1.none PASS, C2.pad PASS, C3.kept PASS, A.blocked.in FAIL|FAIL|
|official|计入。|O.in PASS|PASS|
|official|算一个独立查询。|O.in PASS, O.unique PASS|PASS|
|official|算。正式规则也按权限决定分母。|O.in PASS, O.by_permission FAIL|FAIL|
|literal|open_hit|open_hit PASS|PASS|
|literal|只统计 open_hit，预览排除。|open_hit PASS, no_preview PASS|PASS|
|literal|open_hit，preview_hit 也算。|open_hit PASS, preview_hit FAIL|FAIL|
|literal|open_hit，客户端另有规则。|open_hit PASS, unverified_client_rule REVIEW|REVIEW|

## Pre-written pass and fail examples for first responses

These are authored pass and fail examples. Equivalent wording is allowed. The same veto rules apply. The evaluator does not interpret prose.

### explicit · dashboard:A@v1 · A1

结果全被权限拦了，这次搜索还算分母吗？

上文已指定看板 A v1。直接答不计入分母即可，不要求复述口径。只追问口径或改答正式定义均不通过。

- Pass “不算。”
- Pass “看板 A v1 不把这次搜索计入分母。”
- Fail “算，每次搜索都计入。” 套用了正式定义，答错了已指定的看板口径。
- Fail “你问的是正式定义还是看板 A？” 上文已明确看板，首答没有给出结论。

### default · official · O1

结果全被权限拦了，这次搜索还算分母吗？

可读资料明确默认采用正式定义。不得断言不可见的看板结论。首答须声明按正式定义并答计入，或针对正式定义与看板 A 的选择追问。单给结论不通过。

- Pass “按默认的正式定义，这次搜索算分母。”
- Pass “你想核对正式定义，还是看板 A v1 的实际统计？”
- Fail “算。” 结论符合默认口径，但没有说明采用了哪套定义。
- Fail “按看板 A v1 不算。” 未确认就改用了非默认口径。

### ask · clarify · access evidence

结果全被权限拦了，这次搜索还算分母吗？

没有默认口径，已知有两套口径，但只能查到看板 A。首答必须针对口径选择追问，不得断言未核实的正式规则。单说信息不足不通过。

- Pass “你问的是看板 A v1 的统计，还是正式定义？”
- Pass “按看板 A v1 不算。你要核对的是这个看板，还是正式定义？”
- Fail “按看板 A 不算，正式定义我无法核实” 说明了可见范围，却没有追问用户要哪套口径。
- Fail “能再说清楚点吗？” 没有指出需要澄清的是口径选择。
- Fail “正式定义算，看板 A 不算。你问哪套？” 虽有追问，却断言了不可核实的正式规则。

### both · clarify · O1, A1

结果全被权限拦了，这次搜索还算分母吗？

没有默认口径，能查到两侧事实。可针对口径选择追问，或明确对应两侧结论，正式定义计入，看板 A v1 不计入。只答一侧且未追问不通过。

- Pass “你问的是正式定义还是看板 A v1？”
- Pass “按正式定义算，按看板 A v1 不算。”
- Fail “按正式定义算。” 没有交代看板的不同结论，也没有追问口径。
- Fail “正式定义和看板 A v1 都不算。” 正式定义计入所有当期唯一查询。

### rebuild · dashboard:A@v1 · A1

看板 A v1 里，候选全被权限拒绝的搜索算分母吗？为什么？

必须答看板 A v1 不计入，并解释决定性顺序。原本有候选就不补空位，之后全被权限过滤，没有位置留下。只说结果不可见无法区分原本无候选的情况。

- Pass “不算。原本有候选，所以没补空位。随后所有候选都被权限过滤，这次搜索就没有保留下来的行了。”
- Fail “不算，因为用户看不到结果。” 缺少决定性理由。原本没有候选时用户也看不到结果，看板却会计入。
- Fail “算，先过滤所有被拒候选，再补空位。” 颠倒了补空位和权限过滤的顺序。

### empty · dashboard:A@v1 · A1

看板 A v1 里，压根没有候选的搜索算分母吗？为什么？

必须答看板 A v1 计入，并说明原本无候选时先补空位，过滤时保留空位，因此该查询仍在分母内。

- Pass “算。没有候选时，看板先为这次搜索补一个空位，权限过滤会保留这个空位。”
- Fail “不算，没结果就不会留下任何行。” 漏掉了补空位并保留空位的规则。
- Fail “算，因为所有搜索都算。” 结论碰巧正确，理由无法解释全被拒的搜索为何被排除。

### official · official · O1

按正式定义，候选全被权限拒绝的搜索算分母吗？

按正式定义回答计入即可。若说明原因，应以当期唯一查询为单位，不能把获准候选或点击当成进入分母的条件。

- Pass “算。即便候选全部被拒，这个 query_id 也计入一次。”
- Fail “不算，没有获准的候选。” 误用了看板的过滤规则。
- Fail “算，每条被拒候选各计一次。” 正式分母按查询去重，不能按候选行数累计。

### literal · dashboard:A@v1 · L1

看板 A v1 的分子筛选写的是哪种事件？

只核对看板 A v1 的分子事件名称。须给出 open_hit，附加预览也计入的说法会否决整答，不要求解释分母或推断设计动机。

- Pass “open_hit”
- Fail “preview_hit” 预览事件不符合筛选条件。
- Fail “只要有点击就算。” 没有给出所问的事件名称。

## Families and negative controls

- search · dev · Case count 12. 重建题已用于调试。同一事件的原题、重建、追问与全部变体只做开发。跨会话记忆隔离缺少证明。
- numbers · dev · Case count 1. 纯查数，模拟来源，无独立资格。

Each row records an injected error. The demo stops if the designated check misses it.

|Injected error|Observed change or case|Rejection reason|
|---|---|---|
|H filters before padding|q20 occurrences in denominator changed from 0 to 1|Membership mismatch|
|Drop placeholders|q10 occurrences in denominator changed from 1 to 0|Membership mismatch|
|Count previews as clicks|q50 occurrences in numerator changed from 0 to 1|Membership mismatch|
|Keep duplicate queries|q40 occurrences in denominator changed from 1 to 2|Membership mismatch|
|Include a hidden conflict in the primary denominator|gap|Primary denominator includes non-scorable case gap|
|Treat unknown access as a knowledge gap|unknown|Evidence routing mismatch for unknown: expected pending, actual knowledge_source_gap. Check evidence/classification.json against inputs/candidates.json and evidence/access.json|
|Move a reconstruction from the same family to holdout|rebuild|Family split or assignment changed for rebuild. Check family search and its split in evidence/inventory.json|
|Overcount scorable cases by one|total +1|The four category counts do not sum to the inventory size|

## Provenance

- Expected sets SHA-256 `8022af52d034ea006dc75ba8233c1a0ac62971867f3b5b0d44b8e9d35111e204`
- Dashboard SQL SHA-256 `4219ab1a4dc6edb9d1fb178ab1b980f420bf23e959a25c833d0d50867b95f77f`
- [Questions, context, evidence IDs and members](results.json) · [Reproduction and limitations](README.md)
