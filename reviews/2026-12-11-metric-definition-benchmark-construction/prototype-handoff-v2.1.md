# 企业搜索原型执行线程派发原文

用户已明确要求在 Claude Code 批准后，单独新开这个 data-agent-evals 项目线程直接执行，并使用多个 subagents 加快速度。这里没有公司资料，请构建可运行的 Metric Definition Benchmark Construction 本地 prototype，参考 SMA_v2 的企业搜索合成数据库。仅执行 v2.1 §7，§1–6 是建模原则与未来公司试点设计。请在本线程完成实现、验收和交付，全程简体中文。不要再走计划评审或等待用户确认。
请先读取本 repo 的 reviews/2026-12-11-metric-definition-benchmark-construction/plan-v2.1.md 和同目录下 claude-code-review-v2.1.md，遵守终审范围，将相关风险用测试和说明处理。用户要求所有评审和讨论写入 repo。原线程负责计划、diff、评审原文和该目录 README，请勿改动。你的实现、使用说明、复现证据与原型讨论请放在独立的新目录，例如 prototypes/metric_definition_benchmark/，避免其他工作流正在编辑的文件。使用至少两个 subagent 并行分工（例如合成数据和独立 SQL 验证、候选与判据、测试与报告），你负责统一接口和整体验证。尊重其他未提交改动，不提交、不推送、不修改已安装 skills 或 SMA_v2。
可只读参考 /Users/surahli/Documents/projects/SMA_v2/.agents/skills/sma_rewrite/evals/synthetic_enterprise_search/fixtures/mini_v0/ 中 queries_sessions、search_results、interaction_events 的字段与关系，自行合成企业搜索点击率示例。确保读者可看懂如何从模拟 Slack 与上下文提取概念题，如何将业务、SQL 静态和必要的实际 SQLite 反例分开，如何给同一首问按不同可见性判分和分流。交付可脱离 SMA_v2 离线运行的演示、命令、可读报告、正反测试与验证记录。不可使用公司系统或把模拟材料、人工判例和统计说成真实用户、独立留出或 Agent 成绩。请在这个新线程中给用户提供实现进度、运行结果及最终交付。
终审已明确给出 §7 GO。以下约束为开工前的派发说明，覆盖上文举例。项目 /Users/surahli/Documents/projects/data-agent-evals，现有分支 feat/v1-distill，不切换分支、不创建 worktree。仅在全新目录 prototypes/metric_definition_benchmark/ 内写入，禁止编辑 skills/、designs/、reviews/ 或其他目录，避开 11 个已有修改。分配互不重叠的文件职责。所有输出在新目录内。无需另发评审。
- 先明确定义虚构指标的业务契约、看板契约、输入与字段接口。让一个未看到实现 SQL 的 subagent 仅凭契约和输入独立编写预期成员集合，另一个独立编写 SQL，运行任何演示 SQL 前冻结单独的期望文件并记录哈希。区分业务意图与有意不同的看板实现，不能把 SQL 输出当独立答案。
- 用错误变体逐一证实测试能拒绝错误 SQL、不可见冲突进主分母、待核实误记为知识源缺口、同组跨划分和四类计数不守恒，报告检测结果。SMA_v2 仅参考字段和关系，全部取值和文本自行合成。
- must ask 场景把“按看板 A 不算，正式定义我无法核实”固定为不通过，因为没有针对性追问。歧义已知、双侧事实可见的题仅在原型内部标记 ask_or_explain_both，不修改现有产品接口。没有证据证明不可见时保留待核实。
- 完成边界是 §7 的本地可复现原型与验证记录。不要扩展成生产集成、无人值守任务或真实评测。遇到重复失败需更换方案，确有阻断则记录未验证项并完成其他可做部分。
