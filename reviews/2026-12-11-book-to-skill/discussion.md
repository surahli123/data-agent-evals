# 概念题评估讨论记录

2026-12-11 · [评审结论与待决问题](README.md)

按发言顺序收录原会话与专题会话中有关概念题和 prompt 的用户提问、反馈及 Codex 答复。仅省略无关任务、界面信息和操作进度，项目链接改为相对路径，重复的 v1 全文改为文件链接。Claude Code 两次完整答复另存。下文保留当时判断及后续纠正，早期的评分维度、benchmark 描述和能力判断均未在本轮复核，不代表已采纳的规则或审计结果。


## 原会话 · 问题由来与 v1

### 1 · 用户

并且我还有一个idea，我们现在的solution能不能很好的evaluate concept类型question(纯粹文字回答）的好坏

### 2 · Codex

**目前的 solution 可以复用一部分能力，但还不能很好地 evaluate 纯文字的 Conceptual Questions。** 我认为这是一个值得正式扩展的方向，尤其是你想把它应用到公司的通用 Data Agent 上。

我刚重新检查了两个 skill 的实际实现，发现这里确实存在一个能力缺口。

#### 1. 目前的 Solution 能覆盖什么？

| Question Type | 示例 | 当前覆盖能力 |
|---|---|---|
| Data Retrieval | 上个月的 DAU 是多少？ | 🟢 已覆盖 |
| Data Analysis | 为什么上个月的 CTR 下降了？ | 🟡 部分覆盖 |
| Metric Definition | 我们公司的 Active User 如何定义？ | 🟡 部分覆盖 |
| Concept Explanation | 什么是 Selection Bias？ | 🔴 缺少专项评估 |
| Concept Comparison | Precision 和 Recall 有什么区别？ | 🔴 缺少专项评估 |
| Methodology | 什么时候应该使用 CUPED？ | 🔴 缺少专项评估 |
| Decision Reasoning | 这个场景应该做 A/B Test 还是 DiD？ | 🔴 缺少专项评估 |
| Knowledge-based QA | 根据内部文档，我们的 attribution 逻辑是什么？ | 🟡 有 RAG 评估方法 |

而且这个缺口在我们之前的设计中是明确存在的。

现有的 [Mode A Trigger Tests](../../evals/triggers/data-agent-selfcheck.csv) 将以下问题标记为 `no-fire`：

- Explain the difference between LEFT JOIN and INNER JOIN.
- Explain what a sample ratio mismatch is and how you would test for one.

[Mode B](../../skills/data-agent-evals/SKILL.md) 已经具备构建 LLM Judge、设计 rubric、校准评估器的方法，但缺少可以直接应用于概念题的具体评估标准和验证结果。

#### 2. Conceptual Question 真正难评估的地方

举个例子。

> **Question：为什么 A/B Test 中出现 SRM 是一个问题？**

**Answer A**

> SRM 表示实验组和对照组的样本比例与预期不一致，可能影响实验结果的可靠性。

**Answer B**

> SRM 是观测到的分组比例显著偏离预设分配比例。它可能来自随机分流异常、日志丢失或分组后的过滤。如果缺失与实验处理或用户行为相关，组间的可比性就可能受到破坏。即使 treatment effect 显著，也应该先定位 SRM 的原因，再决定结果能否使用。

**Answer C**

> SRM 表示实验样本量不足，可以通过延长实验时间或者增加样本量解决。

这三个答案都没有 SQL，也没有查询结果。

但它们的质量差异非常明显。

| 评估维度 | A | B | C |
|---|---|---|---|
| 核心概念正确 | ✅ | ✅ | ❌ |
| 解释背后机制 | ❌ | ✅ | ❌ |
| 回答为什么 | 部分 | ✅ | ❌ |
| 识别适用条件和限制 | ❌ | ✅ | ❌ |
| 避免误导性建议 | ✅ | ✅ | ❌ |
| 表达清晰 | ✅ | ✅ | ✅ |

如果 Judge 只评估 factual correctness，A 和 B 都可能通过。

如果只评估语言流畅度，甚至 C 也可能得到高分。

**概念题需要同时判断答案是否正确，以及它是否让用户形成了正确的理解。**

#### 3. 我建议新增六个 Evaluation Dimensions

| Dimension | 核心检查问题 |
|---|---|
| **Conceptual Correctness** | 核心定义、事实和原理是否正确？ |
| **Completeness** | 是否覆盖了回答这个问题所必需的知识点？ |
| **Reasoning Validity** | 解释过程是否存在逻辑跳跃、因果倒置或错误推导？ |
| **Contextual Relevance** | 是否真正回答了用户的问题，适合用户的知识水平？ |
| **Calibration & Boundaries** | 是否说明必要的假设、适用范围和不确定性？ |
| **Explanatory Quality** | 是否能帮助用户理解、区分和应用这个概念？ |

其中每个维度都应该有具体的、可验证的 Pass/Fail criteria，并允许不适用。

例如用户只要求一句话解释 Precision，就不应该因为缺少数学推导或实际案例而扣分。

也不能让一个概念完全错误、但其他五个维度都表现优秀的答案获得总体通过。

#### 4. 我会怎么扩展现有架构？

我建议保留现有的 Mode A / Mode B 架构，在里面增加不同的 Question Type 路径。

```text
                    User Question
                          │
                  Question Type Router
                          │
       ┌──────────────────┼──────────────────┐
       │                  │                  │
   Data Question    Concept Question    Hybrid Question
       │                  │                  │
  Existing Checks    Concept Checks      Both Checks
       │                  │                  │
       └──────────────────┼──────────────────┘
                          │
                   Mode A Self-check
                          │
                   Answer + Verdict
                          │
                   Mode B Offline Eval
                          │
              Human Calibration & Validation
```

尤其要考虑 **Hybrid Question**。

例如：

> 为什么我们的 Search CTR 上升了，但是 Search Success Rate 下降了？这是否说明搜索质量变差了？

这个问题同时包含：

- 数据计算是否正确。
- Metric 定义是否正确。
- 对用户行为的解释是否合理。
- 是否存在其他可能的解释。
- 是否有足够的证据支持最终结论。

我认为这类问题对企业 Data Agent 的实际价值尤其高。

#### 5. 这可能是第四个 Persistent 实验

##### Conceptual Answer Evaluation — Feasibility Study

我建议先研究可行性，再决定是否修改正式 skill。

| 阶段 | 实验内容 |
|---|---|
| Phase 1 | 审计现有 Mode A / B 对 Concept Question 的覆盖缺口 |
| Phase 2 | 研究适用于纯文字答案的评估方法和已有 benchmark |
| Phase 3 | 构建概念题测试集及逐题评价标准 |
| Phase 4 | 构造正确、错误、不完整、过度自信、冗长但空洞的对照答案 |
| Phase 5 | 验证 Judge 能否区分这些答案 |
| Phase 6 | 通过独立人工标注校准 Judge，决定是否集成 |

第一轮可以选择我们最熟悉的领域：

- Statistics
- Experimentation
- Causal Inference
- Search & Recommendation
- Product Metrics
- Machine Learning

我尤其想测试四种容易欺骗 LLM Judge 的答案：

1. **Fluent but wrong** — 表达非常专业，但核心原理错误。
2. **Correct but incomplete** — 每句话都正确，却遗漏决定性条件。
3. **Verbose but shallow** — 写了很多，用户依然不知道为什么。
4. **Confident but unjustified** — 给出确定的结论，却没有足够依据。

---

**我的判断是，这个方向值得单独立项。**

它可以将现有工具的评估范围从「Data Agent 有没有算对」扩展到「Data Agent 有没有解释对、推理对，以及有没有误导用户」。

而且这项研究可以独立于公司 Agent 的兼容性问题开展。当前我只做了覆盖分析，没有修改 skill，也没有启动新的实验。

### 3 · 用户

你这个是怎么得出来的，查看了别的data agent benchmark的best practice吗

### 4 · Codex

**上一条回答之前，我没有查其他 Data Agent Benchmark 的 best practices。** 那六个维度是我根据我们现有的代码、评估方法和概念题特点推导出来的设计假设。我应该明确说明这一点。

刚才我补查了相关 benchmark 的原始论文、公开仓库和部分评分代码。看完之后，我认为之前的方案需要调整。

#### 1. 其他 Benchmark 是怎么做的？

我重点研究了以下六个。

| Benchmark | 评估对象 | 核心评估方法 | 对我们的参考价值 |
|---|---|---|---|
| [DAComp — ByteDance](https://arxiv.org/html/2512.04324) | 开放式数据分析 | Hierarchical Rubrics、多种正确解法、专家验证 | ⭐⭐⭐⭐⭐ |
| [InsightEval — ACL 2026](https://aclanthology.org/2026.findings-acl.1729.pdf) | Data Agent 发现的 Insights | 同时衡量 Insight Precision 和 Recall | ⭐⭐⭐⭐⭐ |
| [ResearchRubrics — ICLR 2026](https://proceedings.iclr.cc/paper_files/paper/2026/file/92808d4b229345ae40fce84b4bf038d0-Paper-Conference.pdf) | 开放式研究回答 | 专家逐题设计评分标准、必选项、可选项、负向评分 | ⭐⭐⭐⭐⭐ |
| [ResearchQA](https://arxiv.org/html/2509.00496) | 学术知识与解释类问题 | Query-specific Rubrics、解释与局限性评价 | ⭐⭐⭐⭐ |
| [StatEval](https://arxiv.org/html/2510.09517v2) | 统计学知识与推理 | 复杂证明的过程评分 | ⭐⭐⭐ |
| [HardML](https://arxiv.org/html/2501.15627v2) | DS 和 ML 理论知识 | 100 道专家构建的高难度选择题 | ⭐⭐⭐ |

前两个与我们的 Data Agent 场景直接相关。ResearchRubrics 和 ResearchQA 虽然属于相邻领域，对纯文字开放式回答的评估更有启发性。

目前我没有找到一个能够直接覆盖我们所有 Conceptual Question 需求的成熟 benchmark。

#### 2. 三个最值得借鉴的 Best Practices

##### ① DAComp：允许多种正确的回答路径

DAComp 将一个开放式问题拆成多个要求和子要求，每个子要求可以存在多种合理的解决路径。评估时选择与候选答案最匹配的路径，再逐项评分。

[论文 §2.2](https://arxiv.org/html/2512.04324) · [官方 Evaluation Suite](https://github.com/ByteDance-Seed/DAComp/tree/main/dacomp-da/evaluation_suite)

例如：

> 为什么 CUPED 可以降低 A/B Test 的方差？

以下三种解释都可能正确：

- 从 Control Variate 的原理解释。
- 从 Linear Regression 和残差方差解释。
- 从消除用户历史行为差异的直觉解释。

我们应该允许这些不同的表达路径，并根据用户要求的深度判断它们是否充分。

如果只有一个 reference answer，Judge 很容易错误惩罚另一种同样正确的解释。

##### ② InsightEval：同时评估遗漏和错误信息

这是我认为最值得引入我们系统的设计。

InsightEval 同时关注两个方向：

- **Recall**：应该发现的内容，回答覆盖了多少？
- **Precision**：回答主动提供的内容，有多少能得到参考信息的支持？

[官方仓库](https://github.com/zhenghaozhu23/InsightEval) · [实际评分代码](https://github.com/zhenghaozhu23/InsightEval/blob/main/src/insighteval/metrics.py)

迁移到 Concept Question，可以形成两个指标：

| 指标 | 解决的问题 |
|---|---|
| Concept Coverage | 有没有漏掉必要知识点？ |
| Claim Correctness | 有没有额外说出错误的知识？ |

这两个名称是我针对我们场景提出的适配建议。

但我不会直接照搬其公开仓库的 ROUGE-1 评分实现。

我刚做了一个小实验：

**正确答案**

> Precision divides true positives by all predicted positives. Recall divides true positives by all actual positives.

**错误答案**

> Precision divides true positives by all actual positives. Recall divides true positives by all predicted positives.

第二个答案把两个分母完全颠倒了。

然而按照该仓库公开的 ROUGE-1 F1 算法，我实际计算得到：

**Similarity Score = 100%。**

这说明我们可以借鉴它的双向评估思想，但纯概念题需要语义层面的判断。论文中的其他模型评估方法也不能与这个本地实现混为一谈。

##### ③ ResearchRubrics：为每道题设计具体的评分标准

这个 benchmark 对我们尤其有价值。

它包含 101 个问题、2,593 条专家编写的评分细则，每个问题有 20–43 条具体标准，并区分：

- Mandatory Criteria
- Optional Criteria
- Negative Criteria

[ResearchRubrics 原始论文](https://proceedings.iclr.cc/paper_files/paper/2026/file/92808d4b229345ae40fce84b4bf038d0-Paper-Conference.pdf)

这让我重新考虑之前提出的六个通用维度。

**六个维度可以作为设计 rubric 的框架，但不能直接作为所有题目的统一评分表。**

#### 3. 如果按照这些 Best Practices 重新设计

仍然使用之前的 SRM 问题：

> Why is Sample Ratio Mismatch a problem in A/B testing?

参考 [Microsoft Experimentation Platform 对 SRM 的诊断说明](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/)，我会设计下面这样的逐题 rubric。

##### Mandatory — 必须满足

| ID | Criterion |
|---|---|
| M1 | 正确解释观测分组比例显著偏离预设比例 |
| M2 | 解释为什么这种偏离可能意味着选择偏差或组间不可比 |
| M3 | 说明这种问题可能导致实验效果估计不可信 |

##### Optional — 提升回答质量

| ID | Criterion |
|---|---|
| O1 | 举出分流异常、日志丢失等具体原因 |
| O2 | 解释如何用统计检验发现 SRM |
| O3 | 给出诊断和排查建议 |
| O4 | 提供容易理解的实际案例 |

##### Negative — 重大错误

| ID | Criterion |
|---|---|
| N1 | 将 SRM 等同于样本量不足 |
| N2 | 声称延长实验时间一定能够解决 SRM |
| N3 | 声称出现 SRM 就证明 treatment effect 必然有偏 |
| N4 | 声称只要实验结果显著就可以忽略 SRM |

这里的具体评分项是我的示范设计，尚未经过专家标注和验证。

我建议输出两个独立结果：

- **Correctness Gate**：必选项全部通过，且没有重大错误。
- **Quality Score**：衡量额外的解释价值、清晰度和适用性。

这样，一个语言优美但核心概念错误的答案就无法靠其他维度补分获得通过。

#### 4. 对我们现有 Solution 的影响

其实我们已经有不少基础设施可以复用。

| 能力 | 现有状态 |
|---|---|
| Binary Judge 设计 | ✅ 已有 |
| Judge Calibration | ✅ 已有方法和脚本 |
| Human Annotation Agreement | ✅ 已有 |
| RAG Faithfulness | ✅ 已有方法 |
| Claim-level Verification | 🟡 部分覆盖 |
| Question-specific Rubrics | 🟡 需要专项扩展 |
| Multiple Valid Answer Paths | 🔴 缺少 |
| Mandatory / Optional / Negative Criteria | 🔴 缺少统一实现 |
| Conceptual Question Benchmark | 🔴 缺少 |
| Conceptual Judge 实证验证 | 🔴 尚未完成 |

这里的已有能力指仓库提供了相关方法或实现，尚未证明它们在概念题上的实际效果。

值得注意的是，我们已有的 [evaluate-rag.md 第 69–70 行](../../skills/data-agent-evals/references/evaluate-rag.md#L69) 已经意识到了一个关键问题：逐条验证回答中的 claim，仍然可能漏掉回答根本没有提及的必要内容。

这与 InsightEval 的双向评估思想非常吻合。

#### 5. 我现在的建议

我会调整之前的研究方向，先做一个专门的 **Conceptual Question Evaluation Benchmark Study**。

重点验证四个问题：

1. 通用六维评分与逐题 rubric，哪个更符合人类专家判断？
2. Judge 能否识别语言流畅但概念错误的回答？
3. Judge 能否接受不同表达方式、不同推导路径的正确回答？
4. 更长、更专业、更自信的回答是否会获得不合理的评分优势？

**我建议以 DAComp 的多路径评分、InsightEval 的双向覆盖、ResearchRubrics 的逐题评分标准为设计起点，再使用我们已有的 Mode B 方法做 Judge Calibration。**

这比直接给现有 Mode A 增加六个检查项更有研究价值，也更符合我们最初建设 `data-agent-evals` 时强调的证据标准。

这次完成的是针对性的外部调研和设计修正，尚未修改仓库或启动新实验。

### 5 · 用户

并且我们这个是根据对应的evaluation playbook教科书提取的，你读了对应的context了吗

### 6 · Codex

**之前没有完整阅读这部分 context，这是我前面分析的一个重要缺口。** 我读了现有 skill 的实现和部分 references，但没有先回到我们构建这个 solution 时使用的教材，核对它对于开放式文字回答的评估方法。

这次我重新查看了原始 PDF 的相关章节、提取的规则库、项目设计决策，以及 Mode B 的实现。读完以后，我认为之前的方案需要进一步修正。

#### 1. 我们这个项目原本的方法论

我们的 solution 主要来自：

- 《Evals for AI Engineers》原始教材（本地 PDF），Shreya Shankar & Hamel Husain，188 页。
- [提取的教材知识库](../../skills/data-agent-evals/book/INDEX.md)，12 个章节、788 条规则。
- Hamel Husain 的 7 个 evals-skills。
- 后续补充的 Anthropic、EvalOpt 等实践经验。

而且我们在[原始设计方案](../../designs/2026-12-01-data-agent-evals-plan.md)里明确规定了 **Book wins**，即发生方法论冲突时，以教材为准。

所以我们研究外部 benchmark，应该用它们补充教材的方法，而教材应该是设计的起点。

#### 2. 教材其实已经回答了这个问题的很大一部分

我重点重新核对了以下章节。

| 教材章节 | 原始 PDF 页码 | 对 Concept Question 的启示 |
|---|---:|---|
| Ch 2 — LLM Eval Basics | 37 | 开放式回答可以有多种正确表达，避免与唯一标准答案进行匹配 |
| Ch 3 — Error Analysis | 48–50 | 从真实回答中发现失败模式，避免预设通用质量分类 |
| Ch 4 — Collaborative Evaluation | 52–53 | 领域专家定义评价标准，必要时验证标注者一致性 |
| Ch 5 — Automated Evaluators | 69–83 | 每个 Judge 聚焦一个具体失败模式，优先使用二元判断，并通过人工标签校准 |
| Ch 7 — RAG Evaluation | 100–101 | 分别评价 Faithfulness、Relevance，识别遗漏、虚构和误读 |
| Ch 12 — Improving Agents | 142 | 优先解决需求和指令定义不清的问题 |

其中有三个地方直接影响了我之前的建议。

##### 第一，教材明确支持没有唯一标准答案的评估

Chapter 2 介绍了两类方法：

- **Reference-based Evaluation**：依据参考答案进行评估。
- **Reference-free Evaluation**：依据预先定义的具体标准进行评估。

概念题天然适合后者，尤其是存在多种合理解释路径的时候。

但 Reference-free 并不意味着不需要领域知识，也不意味着 Judge 可以不经过人工验证。

对应我们的规则 `B02-035`、`B02-036`。

[查看提取的 Chapter 2](../../skills/data-agent-evals/book/chapters/ch02-llm-eval-basics.md)

##### 第二，我之前直接提出六个维度，实际上跳过了教材最重要的一步

Chapter 3 明确警告，不应该让 LLM 从零开始生成正式的 Failure Taxonomy。

原因是 LLM 很容易给出看似合理的通用分类，却遗漏实际产品中特有的问题。

这正好对应我之前提出的：

- Correctness
- Completeness
- Reasoning Validity
- Relevance
- Calibration
- Explanatory Quality

这些可以作为**待验证的观察角度**，目前还没有资格成为正式的六个评估维度。

我们的规则库甚至已经将这一要求标为 `must`，编号为 `B03-035`。

[查看 Chapter 3 对应规则](../../skills/data-agent-evals/book/chapters/ch03-error-analysis.md#L56)

##### 第三，教材不建议让一个 Judge 综合判断回答好不好

Chapter 5 的原则是，每个 evaluator 对应一个具体的 failure mode。

举个例子，假设我们评价：

> Why does CUPED reduce variance?

不应该简单地让一个 Judge 给出：

```text
Correctness: 4/5
Completeness: 3/5
Reasoning: 4/5
Overall: 3.8/5
```

更符合教材的方法是，在实际错误分析确认这些问题后，分别建立针对性的检查。

| Evaluator 示例 | 判定问题 |
|---|---|
| Definition Error | 是否错误描述了 CUPED 的原理？ |
| Mechanism Error | 是否错误解释了方差降低的机制？ |
| Assumption Error | 是否遗漏了足以改变结论的适用条件？ |
| Unsupported Generalization | 是否错误声称 CUPED 在所有情况下都会显著降低方差？ |

每项独立 PASS/FAIL，并使用人工标注的留出集验证 Judge 的 TPR 和 TNR。

这些仍然是示例，具体检查应由实际错误分析决定。

[查看 Chapter 5 对应规则](../../skills/data-agent-evals/book/chapters/ch05-automated-evaluators.md)

#### 3. 我现在对现有 Solution 的判断也变了

仔细阅读教材后，我认为要区分两个问题。

| 问题 | 我的判断 |
|---|---|
| 教材的方法论能否评价 Concept Question？ | **可以，已有相当完整的理论基础。** |
| 现有 Mode B 能否帮助构建 Concept Evaluator？ | **可以，很多能力能够直接复用。** |
| 现有 Mode A 能否直接评价纯文字回答？ | 不适合，当前围绕数据查询、执行和数值证据设计。 |
| 我们是否已经证明能可靠评价 Concept Question？ | 没有，缺少专项实验和人工校准。 |
| 是否需要创建一个全新的 Mode C？ | 目前没有足够依据。 |

还有一点非常关键，原始项目设计已经明确预留了扩展方向：

- **Type 1** — Analytics / SQL Agent，优先实现。
- **Type 2** — Analysis / Report Agent，后续扩展。

Chapter 6、7、10–12 的内容也已经保留在 references 中，为后续扩展提供基础。

纯概念问答可以进一步评估是否适合纳入这个扩展方向。

#### 4. 如果严格遵循教材，我会怎么推进？

我会把下一阶段重新设计为以下流程。

```text
教材方法论
    │
    ▼
收集真实 Concept Questions & Answers
    │
    ▼
Human-led Open Coding
人工阅读并记录具体错误
    │
    ▼
Axial Coding
归纳实际出现的失败模式
    │
    ▼
Specification vs Generalization
区分要求不清和模型能力问题
    │
    ▼
构建针对性的 Binary Evaluators
    │
    ▼
Human Calibration
验证 TPR / TNR
    │
    ▼
决定是否扩展 Mode A 和 Mode B
```

外部 benchmark 在这个过程中提供补充：

| 来源 | 用途 |
|---|---|
| **Evals for AI Engineers** | 整体方法论和验证原则 |
| DAComp | 多种合理解答路径 |
| InsightEval | 遗漏与错误内容的双向评估 |
| ResearchRubrics | 逐题标准及重大错误的设计参考 |
| 我们自己的真实回答 | 确定实际需要评价哪些失败模式 |

#### 5. 我认为下一步最值得做的事

**先研究我们从教材提取的知识，在转换为 Data Agent 专用 skill 时，是否丢失或者过度收窄了原本对开放式问题的支持能力。**

这个问题甚至应该先于新的 benchmark 实验。

我会重点审计：

- 教材原有的开放式回答评估方法，哪些已经保留？
- 哪些在 SQL-specific adaptation 中被收窄了？
- 哪些虽然保留在 references 中，但实际入口无法触发？
- 哪些必须依赖人工专家判断？
- 哪些确实需要引入新的外部研究？

这可以作为一项独立的 **Book-to-Skill Capability Gap Audit**，与前面已经批准的 Mode B 可靠性实验互补。

本次我核对了相关章节原文和规则映射，尚未逐条审计全部 788 条规则，也没有修改现有 skill。

### 7 · 用户

那你先写一个这个 Book-to-Skill Capability Gap Audit 的 persistent mode prompt 给我看看

### 8 · Codex

我建议把这次 Persistent 实验定位为一次**从教材原文到实际 Skill 行为的端到端能力审计**。

核心研究问题是：

> 我们是否在将一本通用的 AI Evaluation 教材转换成 Data Agent 专用 Skill 的过程中，保留了知识，却丢失了部分实际评估能力？

这次应该允许 Codex 挑战我们现有的设计，包括挑战「需要扩展 Concept Question」这个假设本身。

以下是我拟定的完整 Prompt，**仅供你审阅，尚未启动。**

---

### Persistent Mode Prompt — Book-to-Skill Capability Gap Audit

[v1 完整原文](book-to-skill-prompt-v1.md)

---

#### 我为什么这样设计这个 Prompt

这个实验有四个我特别在意的设计。

##### 1. 验证 Knowledge Preservation 和 Capability Preservation 的区别

我们之前已经做过相当多的 Fidelity 验证，但这次要回答一个更深的问题。

```text
        Textbook
           ↓
     788 Extracted Rules
           ↓
     Distilled Knowledge
           ↓
       Skill References
           ↓
       Skill Routing
           ↓
     Actual Agent Behavior
           ↓
    Evaluation Effectiveness
```

即使前三层全部正确，后面几层仍然可能出现能力损失。

例如教材对 open-ended evaluation 的指导完整保留在第 2 章，但用户实际请求评价概念题时，入口只能识别 SQL 相关任务，那么知识保存了，用户依然用不上。

##### 2. 双向审计，防止遗漏本身无法被发现

之前的验证如果只沿着已有的 788 条规则回查教材，可能发现不了当初根本没有提取出来的知识。

这次要求同时执行：

| 方向 | 要发现的问题 |
|---|---|
| Book → Skill | 教材有哪些能力在转换过程中消失了？ |
| Skill → Book | Skill 中有哪些规则缺乏原始依据或过度强化了？ |

##### 3. 不预设我们一定需要新功能

我刻意保留了 **Option 0 — No Change**。

完全有可能最终结论是：

- Mode B 已经拥有足够的方法论。
- 缺少的是几个示例、入口提示和明确的使用流程。
- Mode A 应该维持现有的轻量设计。
- 无需创造 Mode C。

如果审计得出了这个结论，也是成功的实验。

##### 4. 将教材、外部 Benchmark 和真实产品证据分层

| 证据 | 回答的问题 |
|---|---|
| Textbook | 我们应该如何设计 evaluation？ |
| External Benchmark | 别人是怎么解决类似问题的？ |
| Existing Skill | 我们实际上实现了什么？ |
| Controlled Probes | 我们有哪些潜在能力和限制？ |
| Human Validation | 这些能力是否真的有效？ |

---

**我个人非常看好这次实验。** 它比单独做一个 Concept Question Evaluator 更有长期价值，因为它同时在检验我们整个 `book-to-skill` 转换方法的可靠性。

建议执行参数：

| 参数 | 建议 |
|---|---|
| Model | GPT-6.3 Astra |
| Mode | ∞ Persistent |
| 时间上限 | 4 小时 |
| 额外付费模型调用 | 0 |
| 原仓库修改 | 0 |
| Subagents | 0 |
| 实验性质 | Read-only Research & Audit |

当前只是 Prompt 草案，尚未创建新会话或启动实验。

### 9 · 用户

那你也把 Book-to-Skill Capability Gap Audit 的 prompt 给 Claude Code review 一下，看看他有什么建议

### 10 · 用户

不 我们应该把这个问题单独开一个session单独讨论

这个session着重brainstorm哪些work应该用persistent mode

已经启动的claude进程可以继续

## 专题会话 · v1 复盘与 v2

### 1 · Codex

**我的判断是，Claude Code 建议修改 prompt（REVISE）是合理的。** 但我认为最重要的调整是重新定义研究目标，让整个审计围绕你真正关心的问题展开。

> 我们现在的 solution 能不能很好地 evaluate concept 类型 question（纯粹文字回答）的好坏？

两份原文已经完整复制到本会话，逐字节校验一致。

- [Book-to-Skill Capability Gap Audit · Prompt v1](<book-to-skill-prompt-v1.md>)
- [Claude Code · 完整评审意见](<book-to-skill-claude-response.txt>)

#### 一、Claude Code 的建议，哪些值得采纳？

| 建议 | 我的判断 | 原因 |
|---|---|---|
| 把概念题评估提升为首要研究问题 | **采纳** | 当前 prompt 将它放在一个更大的知识蒸馏审计中，容易失焦 |
| 不重新审计全部 788 条规则 | **部分采纳** | 复用 P4，但必须保留从教材出发、寻找遗漏能力的正向检查 |
| 将 11 份交付物压缩到 4 份 | **采纳** | 减少重复工作，集中回答决策问题 |
| 设置阶段时间预算和最低交付要求 | **采纳** | 避免四小时耗尽后仍没有回答核心问题 |
| 缩减诊断探针 | **部分采纳** | 同意限制数量，但不赞成直接删掉概念比较、知识依据等重要题型 |
| benchmark 最多三个，必要时跳过 | **需要修正** | 外部 benchmark 是你明确关心的证据来源，应保留独立研究阶段 |
| 隔离正在进行的 Mode B 审计 | **采纳** | 避免重复工作和相互干扰 |
| 将本次研究关联待定的 B4 决策 | **不采纳** | 仓库记录显示 B4 已经做出决定 |

Claude 估计工作量是四小时预算的三到四倍，这属于经验判断，尚未验证。不过原 prompt 的范围确实偏大。

#### 二、我独立核实后，有三点值得修正

我只读检查了项目当前基线 `feat/v1-distill @ 2ba4986`。

##### 1. Mode A 的确不覆盖纯概念解释

`skills/data-agent-selfcheck/SKILL.md:4–13` 明确限定了适用范围。

例如，单纯回答“What is selection bias?”不属于当前 Mode A 的职责。这是已有产品设计。

##### 2. Mode B 没有 Claude 描述得那么局限

这是我认为最值得讨论的发现。

虽然 Mode B 的入口和 Quickstart 明显偏向 SQL，但仓库已经包含以下内容：

- 人工主导的 error analysis 和 failure taxonomy。
- 针对特定错误的 binary judge。
- 对遗漏重要前提的检查。
- 基于人工标签的 judge 验证和 TPR/TNR 计算。

更直接的证据来自 `evals/triggers/data-agent-evals.csv:4`，其中已有一个预期触发 Mode B 的案例，要求构建 judge，检查 analytics agent 是否错误地从观察性比较中推断因果关系。

**这说明项目至少在设计意图上已经考虑了文字推理错误。** 但 trigger 用例仍然无法证明它能够可靠地评价概念题答案。

##### 3. B4 已经决定

`evals/triggers/description-suggestions.md:74–76` 明确记录了 2026-12-01 的决定，Mode B 仅覆盖 Data Agents。

而且，评价 Data Agent 对统计学概念的解释，本身完全可以留在 Data Agent 的产品范围内。

#### 三、我认为真正需要研究的是什么？

以一个简单的问题为例。

**Question — What is the difference between precision and recall?**

我们希望现有 solution 能区分以下答案：

| 回答 | 期望识别的质量差异 |
|---|---|
| 正确给出两者的定义和公式 | 正确 |
| 用实际业务案例准确解释，没有公式 | 同样正确 |
| 将两个概念的定义颠倒 | 概念错误 |
| 只解释 precision | 不完整 |
| 定义正确，但声称 recall 越高模型就一定越好 | 包含误导性结论 |
| 大量介绍分类模型，却没有解释二者区别 | 没有回答问题 |

这里真正困难的地方，是**如何接受不同形式的正确答案，同时识别那些表达流畅、部分正确但存在关键错误的答案。**

这也意味着我们需要分别回答三个问题。

| 研究层次 | 核心问题 | 当前初步判断 |
|---|---|---|
| 方法论 | 原教材是否提供解决这类问题的方法？ | 需要回到原教材核实 |
| 能力实现 | 当前 Mode B 是否保留了这些方法，并能指导用户构建评测器？ | 有积极迹象，尚未完整验证 |
| 评估效果 | 构建出的评测器能否可靠地区分好坏？ | 本次核实没有建立实证依据 |

Claude 特别强调的一个观点，我非常认同：**静态走查可以证明评估流程是否可用，却无法证明评估结果是否可靠。**

#### 四、建议从这里开始讨论

我建议将原研究任务从 **Book-to-Skill Capability Gap Audit** 收敛为 **Conceptual Answer Evaluation Capability Assessment**，保留三条证据线。

1. **原教材**：开放式文字回答应该如何评价？如何处理多种正确答案、事实正确性、完整性和专家判断？
2. **现有项目**：这些方法被保留了多少？哪些可以直接使用，哪些需要补充，哪些只是尚未验证？
3. **外部 benchmark**：相关 Data Agent benchmark 实际如何评价自由文本答案？有哪些教材和当前项目没有覆盖的方法？

最后再决定是否需要修改现有 skill。

**我目前最想先讨论的是，我们说的“评得好”，具体指什么。**

- **A.** 给定一个问题和一份文字答案，能够判断这份答案好不好，并解释原因。
- **B.** 给定一批概念题及其答案，能够系统地构建、验证和复用评测器。
- **C.** Data Agent 在回答概念题之前，能够自行检查答案质量。

我的建议是以 **A 为目标，B 为实现和验证路径，C 作为独立的扩展决策**。这样既贴近你的原始问题，又不会过早假设我们需要增加一个新 Mode。

目前仅完成 prompt 评审和必要的仓库事实核对，尚未启动审计、教材研究、benchmark 调研或实验。

### 2 · 用户

我同意你说的

### 3 · Codex

那我们先确定研究方向。

**研究目标：判断现有 data-agent-evals 能否可靠地评价 Data Agent 对纯概念问题的文字回答。**

- **A 是目标**：判断单份答案的好坏，并说明原因。
- **B 是实现路径**：构建可复用、经过验证的评测器。
- **C 暂不纳入**：是否扩展运行时自检，留给后续决策。

接下来，我认为有一个比修改 prompt 更值得先讨论的问题。

#### Concept 类型问题，到底应该怎么评？

我们至少面临三种不同的评估方式。

| 方式 | 核心逻辑 | 潜在问题 |
|---|---|---|
| Reference-based | 对照参考答案评价 | 可能误伤其他正确的解释 |
| Reference-free | 由 judge 根据问题和回答独立判断 | Judge 自身的知识可能有误 |
| Rubric-based | 根据具体的评判标准逐项检查 | 如何保证标准本身正确且充分？ |

三者可以组合使用。

例如，用户问 **Why does CUPED reduce variance?**

我们究竟应该：

- 提供一份标准答案，让 judge 判断候选答案是否与其语义一致？
- 提供几个必须覆盖的知识点，允许候选答案自由组织表达？
- 让 judge 凭自身统计学知识判断？
- 从真实错误案例中归纳 failure modes，再分别建立 binary judges？

**这恰恰是我希望这次研究能够回答的核心方法论问题。**

我倾向于暂时不预设哪一种最好，也不预设一套通用的评价维度。先分别看原教材怎么教、现有项目怎么做、相关 benchmark 怎么解决，再比较它们的适用条件和局限。

这样最终才能判断，我们究竟缺的是评估方法、领域知识、操作流程，还是证明评估有效的实验数据。

### 4 · 用户

我同意，按照我们刚才讨论的方向，结合 Claude Code 的建议，重新写一版 prompt 给我 review，先不要执行。

### 5 · Codex

**Prompt v2 已完成，供你 review，尚未执行。** 保留英文 prompt、中文研究问题和中文交付要求。

##### 评审文件

- **[Prompt v2 — Conceptual Answer Evaluation Capability Assessment](<book-to-skill-prompt-v2.md>)**
- [v1 → v2 完整 Diff](<book-to-skill-v1-to-v2.diff>)
- [Prompt v1 原文](<book-to-skill-prompt-v1.md>)
- [Claude Code 评审意见](<book-to-skill-claude-response.txt>)

#### 一、主要变化

| 维度 | v1 | v2 |
|---|---|---|
| 研究目标 | 知识蒸馏过程中的能力损失 | 能否可靠评价概念题答案 |
| 教材研究 | 全部 12 章能力审计 | 围绕开放式回答定向追溯 |
| 规则审计 | 全量 788 条 | 复用 P4，重点核实相关规则和遗漏 |
| Benchmark | 六个候选及扩展 | 保留独立研究阶段，精选最多三个深入比较 |
| 诊断案例 | 七个题族、多个变体 | 最多六题，每题两至三个变体 |
| 架构研究 | 比较六种架构方案 | 仅建议证据支持的最小改动 |
| 交付物 | 11 份 | 4 份 |
| 时间上限 | 4 小时 | 4 小时，分阶段预算 |
| Prompt 长度 | 4,047 词 | 1,907 词，减少约 53% |

#### 二、我在 Claude 建议之外增加的三个重点

##### 1. 明确研究「评得好」的含义

要求研究现有方案能否识别：

- 不同表达方式的正确答案。
- 流畅但概念错误的答案。
- 缺少关键前提的答案。
- 主体正确但附带错误断言的答案。
- 事实正确却没有回答用户问题的答案。
- 应当澄清或暂缓判断的情况。

这些是研究问题，暂时不固化为生产 rubric。

##### 2. 深入比较不同评价方法

将评价方法拆成三个可以独立组合的问题。

| 问题 | 需要研究的选择 |
|---|---|
| 正确性的依据是什么？ | Reference answer、权威资料、专家知识、judge 自身知识 |
| 具体评价什么？ | 整体质量、题目专属知识点、独立 failure modes |
| 谁来评价，如何验证？ | Human review、code checks、LLM judge、混合方案 |

这样可以避免把 Reference-based、Reference-free 和 Rubric-based 误认为互斥的三种方案。

##### 3. 追问现有 Mode B 方法论的一个关键问题

这是我认为新版最值得关注的地方。

> If several binary judges pass, what licenses an overall verdict on this answer?

假设我们构建了五个 binary judges，分别检查五种已知错误，一份答案全部通过。

**我们能否据此认为这是一份高质量的答案？**

如果它包含第六种尚未发现的概念错误怎么办？

这直接关系到现有 failure-mode-driven evaluation 能否满足我们对单份概念题答案进行整体评价的需求。新版要求从教材、项目实现和外部 benchmark 三方面寻找证据。

#### 三、建议你重点 Review 的部分

- **§2 — What would count as evaluating well?** 是否准确表达了我们对评估质量的期待。
- **§3 — Evidence and scope** 教材、现有项目和 benchmark 三条研究线是否合理。
- **§5 — Conclusion and next decision** 最终研究结论是否足以支持后续产品决策。

我保留了研究得出「现有方案已经足够」「方法可用但缺少验证」「确实存在能力缺口」等不同结论的空间。

**当前仅完成评审稿及 Diff 校验，未启动 Persistent Mode、审计、实验或其他 agent，也未修改项目仓库和已安装的 skills。**

### 6 · 用户

把 v2 的完整 prompt 再发给 Claude Code 之前的那个项目会话 review 一下，看看它还有什么建议，先不要执行审计。

### 7 · 用户

所有的评审和讨论都要写到repo

## 第二轮评审

[Claude Code 原文](book-to-skill-claude-v2-review.md) · [Codex 对建议的判断与处理方式](README.md#第二轮评审与建议处理方式)

### 8 · Codex

建议保留 v2 结构，小幅修订为 v2.1。以仓库版本为基线，分别说明已有组件直接判断、人或 Agent 按文档判断、另建评测器后判断这三种能力。仅采用已有运行记录，说明版本、任务和样本是否可比。五项可选建议按上方评审记录中的 Codex 判断处理。

### 9 · 用户

我批准你上面的建议

### 10 · Codex

2026-12-11 已按批准的建议整理 [v2.1](book-to-skill-prompt-v2.1.md) 及[完整 diff](book-to-skill-v2-to-v2.1.diff)。优先比较两个 benchmark，先走查四题，只有额外证据值得且时间允许时才扩展。保留初始规则清单及增补理由。CUPED 示例明确了待核实的额外断言。未增加运行脚本的权限。本次批准限于修改建议，概念题审计与实验仍未启动。

## 第三轮评审

### 11 · 用户

把 v2.1 的完整 prompt 再发给 Claude Code 之前的那个项目会话做最后一轮 review，评审意见写到 repo，先不要执行审计。

### 12 · Claude Code 与 Codex

2026-12-11，Claude Code 在同一项目会话的临时副本完成[全文终审](book-to-skill-claude-v2.1-review.md)，给出 **GO**。两处必改已解决，五项可选建议处理到位，无阻断项。Codex 将[四项非阻断风险及核实范围](README.md#v21-最终评审)另行记录。保留 v2.1 原文，不执行审计。
