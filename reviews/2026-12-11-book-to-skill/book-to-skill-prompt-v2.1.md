# Conceptual Answer Evaluation Capability Assessment

**Review draft v2.1 · Do not execute without a separate instruction from the owner.**

## 1. Decision to make

> 我们现在的 solution 能不能很好的 evaluate concept 类型 question（纯粹文字回答）的好坏？

Answer this question first in the final report. Write in Simplified Chinese. Keep technical identifiers, code and commands in English.

**A. The goal is to evaluate one answer.** Given a user's question, a Data Agent's free-text answer and whatever context is legitimately available, can the current solution judge whether the answer meets the user's need and explain the decisive reason? What evidence would change the verdict?

Use the recorded repository revision as the baseline for “the current solution.” Distinguish a verdict an existing component can produce directly, a judgment a reviewer or agent can make by following the documented procedure, and a judgment that requires building a new evaluator. Assess each from existing evidence. Report reliability as unknown unless existing records measure it on comparable answers.

**B. The proposed path is a reusable offline evaluator.** Determine how far `data-agent-evals` (Mode B) takes a practitioner toward building and validating that judgment across similar answers. Identify what the practitioner must supply. Distinguish an assessment a domain expert can make today from one a validated automated evaluator can make today.

**C. Runtime self-check is a separate decision.** Confirm the boundary of `data-agent-selfcheck` (Mode A) once. Leave runtime expansion, broader non-data applications and new architectures out of scope.

Keep the subject within Data Agents. Focus on questions that can be answered in prose without executing a query. A data-derived conclusion can also be written entirely in words. Identify that boundary when it changes the evidence required.

## 2. What would count as evaluating well?

Use these questions to investigate the methods. Do not turn them into a universal rubric or a production failure taxonomy.

- Can two materially different, correct explanations both pass, including a concise answer without a formula when the user asked for intuition?
- Can the evaluator catch a fluent misconception, a missing condition that changes the conclusion, or a false claim appended to an otherwise correct answer?
- Can it distinguish an acceptable omission from one that leaves the user's actual request unanswered?
- When the source is incomplete, the question is ambiguous or domain knowledge is unavailable, can it explain what remains undecidable and when to seek clarification or expert review?
- Can it justify the verdict by pointing to the relevant claim or omission and the evidence for the judgment? Can a reviewer check that explanation independently?

Keep three design choices separate. A system may combine them.

| Choice | Alternatives to compare |
|---|---|
| What establishes correctness? | One or more reference answers, authoritative source material, expert judgment, or the judge's own knowledge when no reference is supplied |
| What is being checked? | Overall adequacy, question-specific required ideas and acceptable alternatives, or individual failure modes derived from observed errors |
| How is the decision made and checked? | Human review, deterministic checks where appropriate, an LLM judge, or a combination validated against independent human judgments |

Explain what **reference-free** means in each source. Check whether agreement with supplied material establishes factual correctness. Examine how a rubric can be used with or without a reference answer.

**Explain how B could support A.** If several binary judges pass, what licenses an overall verdict on this answer? Look for uncovered errors, conflicting results, unsupported additions and cases requiring human review. If the workflow only detects specific failures, state exactly what a clean result warrants. Assess the explanation separately from the verdict.

## 3. Evidence and scope

Work from these sources in the order below. Start with a short availability and version check. The expected repository baseline is `feat/v1-distill @ 2ba4986` at `~/Documents/projects/data-agent-evals/`. Record the actual branch, commit and relevant local differences without changing the checkout.

### First, establish what the textbook teaches

Use the original *Evals for AI Engineers* at `~/Downloads/Evals for AI Engineers.pdf`. Verify the table of contents. Start with chapters 2, 3, 5, 6, 7 and 10. Follow relevant cross-references, including guidance on expert disagreement and specification failures. Let the original determine which sections matter.

Before inspecting the skill's treatment, record a short list of relevant capabilities, their prerequisites and limitations, with chapter, section and PDF page. Separate explicit guidance from your interpretation. Date and explain later additions. If the PDF is missing, mark textbook claims unverified and continue the independent work.

### Second, trace the current product

Before reading the skill files, define inclusion criteria from the textbook capability list and record the initial set of relevant IDs from `.work/analyze/rules.tsv`. Log later additions separately with dates and reasons, and include them in the final counts. Keep capabilities with no matching rule in the capability list. If the ledger is unavailable, report the rule denominator as unknown.

Read the relevant parts of the design plan, `designs/decisions.tsv`, `FIDELITY.md`, applicable conflict records and `evals/triggers/`. Check the current owner decisions. Treat SQL-first specialization and the data-agent-only scope as context. Determine whether each limitation was intended.

Reuse P4 for prior verification and open items. Do not repeat the full 788-rule inventory. Trace the relevant textbook passages forward, including ideas with no rule ID. Check important implementation claims back against the original.

Follow each material capability through the available links in this chain.

`PDF → .work/analyze/rules.tsv → skills/data-agent-evals/book/ → SKILL.md router → references/ or scripts/ → tests or existing validation records`

For each, distinguish guidance preserved, reachable from a realistic evaluation request, actionable with specified inputs, runtime behavior observed, and reliability demonstrated on comparable answers. Cite the exact path and line, rule ID if any, and evidence for each substantive claim. A Markdown procedure can be actionable. A trigger expectation or a passing script test establishes only what it directly checks.

Count runtime behavior as observed only when an existing record documents it. Cite the version, task, sample and observed outcome where available. Explain comparability to the target answers and flag missing details. Mark behavior without a supporting record as unverified. Do not run anything to fill this field.

Inspect the distinction between asking for an explanation and asking to evaluate one. Check the cases for conceptual explanation and causal overclaim in `evals/triggers/data-agent-evals.csv`. Look for alternative routes before concluding that guidance is inaccessible. Use SQL benchmark results only for the behavior they actually measured.

Report separately how many relevant capabilities were identified and traced, and how many relevant rules were identified and checked against the PDF. Retain unverified items in their denominators. Do not infer completeness from P4 or from this targeted review.

### Third, compare relevant public benchmarks

Reserve time for this step even if earlier work overruns. Screen DAComp, InsightEval, ResearchRubrics, ResearchQA, StatEval and HardML as unverified leads. Prefer the closest Data Agent tasks with free-text explanations or methodological judgments. Substitute a better match when justified. Prioritize two close matches for in-depth comparison. Add a third only if it contributes distinct evidence and fits the benchmark time budget. If none directly match, explain the gap and label any adjacent evidence.

Verify identity and task fit from original papers or official repositories. Mark unresolved names `NOT_FOUND` within the search budget and uncertain matches `AMBIGUOUS`. Record reasons for excluding candidates. Never reconstruct a benchmark from memory.

For each selected benchmark, trace one published example to its scoring procedure where available. Check how it treats alternate correct answers, partial coverage, unsupported extras, and disagreement with human reviewers. Identify the source of truth, the actual judge inputs, and whether validation measures individual verdicts, reasons or only aggregate rankings. Cite primary URLs, paper sections and scoring code paths or revisions. Mark missing implementation evidence explicitly.

Explain what transfers to our use case, what the textbook and Mode B already cover, and what would conflict with the project's methodology. Benchmark performance does not establish our evaluator's reliability.

## 4. Static walkthroughs only

Start with four questions, each with two or three contrasting answer variants. Use both anchors below and choose two more questions that best distinguish the candidate methods. Consider methodology, decision reasoning and supplied-document cases. Add up to two more questions only if they address a distinct unresolved issue within the walkthrough budget. Use context changes to explore hybrid and multi-turn boundaries where useful. Record any family left unexamined.

Write down the intended distinction and its evidentiary basis before tracing the workflow. Keep domain judgments provisional unless a reliable source or existing public expert label supports them.

- **“What's the difference between precision and recall? Give me the intuition.”** Contrast a correct example-based explanation, a reversal of the concepts and an answer that explains only one. Consider how an explicit request for formulas would change the assessment.
- **“Why does CUPED reduce variance?”** Compare two alternative explanations with a version of one that adds “CUPED guarantees a statistically significant result.” Identify the source or expertise needed to assess that extra claim before judging it. Treat the proposed distinction as provisional.

For each case, record the available inputs, expected distinction, documented route, decision the current procedure supports, first unresolved step and evidence needed to resolve it. Include at least one case where clarification or deferral is appropriate. Use synthetic documents only.

Label every walkthrough **static analysis**. These examples test the coverage of instructions. They cannot establish actual invocation, accuracy, human agreement or production readiness. Do not create gold labels or silently add criteria to make the workflow succeed.

## 5. Conclusion and next decision

For each candidate method, explain when it works, which inputs it needs, how it could fail and which evidence would justify trusting it. Avoid a single numerical maturity score.

Give separate conclusions for single-answer review, reusable evaluator construction, and demonstrated reliability. For each, state the applicable question types, prerequisites, strongest supporting evidence, strongest counterexample and remaining uncertainty. Distinguish missing knowledge, routing problems, missing procedures, missing domain inputs and missing validation.

Challenge the strongest positive and negative findings. Explain what would falsify each. If reliability is unknown, say so directly. Do not infer failure from missing validation or success from a plausible workflow.

Recommend the smallest justified response, including no change, better guidance, targeted Mode B changes or validation alone. State the strongest argument against it. Do not implement any change.

Design **one** minimal follow-up study only if a material question remains. Specify the target population, real answer sources, independent expert labels and disagreement handling, controls, leakage prevention, held-out evaluation, error costs, acceptance thresholds and stopping rules. Keep variants of a question in the same split. Define the positive class, report planned TPR/TNR and uncertainty where relevant, and explain how to check the reasons given for verdicts. Keep single-answer agreement separate from aggregate pass-rate estimation. Estimate effort and cost. Do not run the study.

## 6. Execution boundaries and delivery

These instructions apply only after separate authorization. Use a new isolated workspace for notes and reports. Read the repository and existing records only. Do not read, write or interact with `/Users/surahli/Documents/Codex/2026-12-11/mode-b-offline-audit/` or any other ongoing audit. Leave Mode B script defect testing to its separate review.

Do not spawn other agents or execute the target skills, judges, tests, benchmark jobs or experiments. Do not call external LLM APIs, access company data, private labels, hidden SMA_v3 cases or unused holdouts. Do not change repositories, installed skills, global configuration or dependencies. Do not create Git branches, worktrees, commits or external publications. Use public research sources only for external comparisons. Never transmit local material to search providers. Paraphrase the textbook and follow the project's source-reproduction rules. Do not run the overlap checker under this scope. Record the automated overlap check as `NOT_RUN` in the evidence receipt and disclose any resulting verification gap.

Use at most **four active hours**. Suggested budgets are 10 minutes for baseline checks, 45 for the textbook, 50 for project tracing, 35 for walkthroughs, 45 for benchmarks and 55 for synthesis, counterevidence and verification. Move on when a stage runs long. Preserve time for the benchmark comparison and decision. Stop early when the evidence is sufficient.

Produce four concise files in Chinese. Put detailed evidence in one place and cross-reference it.

1. `01_DECISION.md` — Answer A first, distinguish direct, reviewer-assisted and newly built evaluation, explain how far B gets us, state the conditions and confidence, then give the smallest justified next step.
2. `02_EVIDENCE.md` — Textbook-to-product mapping, static cases, counterevidence and a compact receipt with versions, inspected sources, denominators and unresolved items.
3. `03_BENCHMARKS.md` — Candidate screening, primary links, example-to-score comparisons and transfer limits.
4. `04_NEXT_EXPERIMENT.md` — Proposed study and decision rule, or the evidence explaining why no study is warranted.

If time runs out, deliver the decision and its evidence first. Preserve partial benchmark findings and the most important unresolved question. Mark unfinished work `PARTIAL` or `BLOCKED` and identify what could change the conclusion. Before delivery, check citations, coverage counts and consistency across files. Do not call the assessment complete unless all three evidence sources are accounted for and every material conclusion is traceable.
