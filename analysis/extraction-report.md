# Extraction Report — Evals for AI Engineers

Source: Shankar & Husain, *Evals for AI Engineers* (O'Reilly). The report covers 13 chapters (Preface + Ch 1–12) and 788 extracted rules, 194 of them tagged as relevant to Mode A. Strength tags follow the book: **must**, **should**, **may**, **heuristic**.

## Author's Core Frameworks

1. **Analyze-Measure-Improve lifecycle** (Ch 0, 1, 3, 12). This is the iterative loop the whole book is built on. Analyze: read traces to find failure modes. Measure: put a rate on each mode with automated evaluators. Improve: make changes backed by evidence, then loop back to Analyze.
2. **Three Gulfs** (Ch 1; applied in Ch 5, 12). The gaps are **Comprehension** (developer↔data), **Specification** (developer↔LLM agent: intent never written into the prompt) and **Generalization** (data↔LLM agent: clear instructions applied inconsistently). The diagnostic rule follows from them. If a requirement is missing from the prompt, fix the specification. If it is stated and still fails, it is a generalization failure, so measure it, then intervene.
3. **Open coding → axial coding → failure taxonomy** (Ch 3). Write free-form notes on the first failure in each trace. Cluster the notes into failure modes specific to the application. Relabel every trace as a 1/0 matrix to get prevalence. Stop at **saturation**.
4. **Collaborative annotation** (Ch 4). Choose between a **benevolent dictator** (one domain expert is the ground truth) and a nine-step multi-annotator loop. The loop measures **Cohen's Kappa** per criterion and uses alignment sessions that repair the rubric rather than relitigate past labels.
5. **Validated LLM-as-judge with bias correction** (Ch 5). Build one binary judge per failure mode. Develop it on disjoint train/dev/test splits and score it by **TPR/TNR**. Correct raw pass rates with **Rogan-Gladen** and report a **bootstrap 95% CI**.
6. **Stage-level decomposition of complex pipelines** (Ch 6–8). Multi-turn work splits into **Session / Turn / Coherence & Memory**. RAG splits into **retrieval vs generation**. Tool use splits into the **four stages of a tool call**: selection, arguments, execution, output handling. Agent failures are mapped on a **Transition Failure Heatmap** (From State × In State of first failure).
7. **CI vs CD plus the Continuous Improvement Flywheel** (Ch 9). CI covers "known unknowns": a regression gate on a purpose-built golden set. CD covers "unknown unknowns": sampled production monitoring, guardrails and judge-drift checks. Each confirmed failure feeds new golden examples and a new evaluator.
8. **Effort-tiered improvement plus model cascades** (Ch 12). The tiers are Low (prompt refinement), Medium (architecture, retrieval, tools, verification, guardrails) and High (fine-tuning, automated prompt optimization). Cost work starts only after accuracy is met. Cascades use a proxy model, an oracle model and an offline-calibrated confidence threshold.

## Key Principles

- **Error analysis before system changes** (should; Ch 0, 3). Let failure categories emerge from real traces, not from generic lists (should; Ch 3).
- **Fix specification gaps first, then measure generalization** (should; Ch 5, 12). Evals run on underspecified tasks measure how well the model guesses intent. In the authors' experience, about half of early failures are specification errors (heuristic; Ch 12).
- **Binary Pass/Fail over Likert scales** (should; Ch 3, 4, 5, 7). The 1–5 scale is reserved for filtering synthetic data (Ch 7).
- **One evaluator per failure mode, one criterion per judge** (should; Ch 5). Never bundle tone, correctness and next steps into a single verdict.
- **Raw judge passes are not the true pass rate** (should; Ch 5). Ship decisions rest on the CI and its lower bound against the threshold, not on the point estimate.
- **Chance-corrected agreement, computed per criterion** (should; Ch 4). Use kappa ≥ 0.6 before treating labels as reliable (heuristic, purpose-dependent). Human agreement sets a soft ceiling on judge accuracy.
- **Attribute each failure to its first upstream failure** (should; Ch 3, 8). Downstream components may have behaved reasonably on bad input.
- **Evaluate stages, not only the final output** (should; Ch 7, 8). Retrieval caps what generation can achieve. A right answer reached by a wrong path will fail on nearby inputs.
- **CI is a smoke test, not an accuracy estimate** (should; Ch 9).
- **Control nondeterminism, pin versions, validate tool inputs, cap agent loops, scope authorized tools** (must; Ch 2, 9).
- **Guardrails must be fast, deterministic and low-false-positive** (must: FP < 1% on passing traces before deploy; Ch 9). An inline LLM judge is too slow for this (Ch 9).
- **Data-analysis patterns are hypotheses** (should; Ch 11). Causal claims need a controlled single-variable change.
- **Model confidence is a noisy signal of correctness** (should; Ch 12).
- **Evaluation is ongoing.** Taxonomies, judges and golden sets drift, so revisit them (should; Ch 3, 5, 9, 12).

## Techniques & Methods

### Analyze
- **Trace sourcing.** Prefer production logs. Otherwise generate synthetic data via **dimensions → tuples → queries**: hand-write about 20 tuples, scale to 100+ queries, and include a scenario-type dimension (exact / ambiguous / out-of-scope) (Ch 3).
- **Open coding** of the first failure per trace, with a binary acceptable verdict. Stop once at least 20 failing traces are coded and no new modes appear. Run 2–3 refinement rounds (heuristic; Ch 3).
- **LLM-assisted axial clustering.** An LLM may propose clusters, but a human splits them by root cause and fix (should; Ch 3).
- **Labeling matrix and prevalence.** Prevalence = traces with the mode / total traces. Slice by dimension. Switch to exhaustive labeling for any mode you plan to fix (Ch 3).
- **Agreement work.** Use a shared annotation set of 20–50 traces. Compute Cohen's Kappa; use Fleiss for many raters, weighted Kappa for ordinal labels, Krippendorff's Alpha otherwise. Write decision rules and split criteria. Relabel a 10–15 trace anchor set to catch drift (Ch 4).
- **Review interfaces.** Hotkeys, a defer option, failure tags drawn from the axial codes, clustering and bulk tagging. Starting sampling mix: **50% failure-driven / 30% uncertainty / 20% random**, adjusted when the failure rate is below 5% or above 20% (heuristic; Ch 10).
- **Trace data analysis.** Distributions, metadata × outcome cross-tabs, **IQR outliers** (Q1 − 1.5·IQR, Q3 + 1.5·IQR), and semantic search to size a known mode. A cluster is promoted to a failure mode only after reading 20 of its traces and confirming the criterion holds in 70–80% of them (heuristic; Ch 11).
- **Multi-turn diagnostics.** The single-turn isolation (condensation) test, N−1 prefix sampling and a three-session memory test (Ch 6).
- **Agent diagnostics.** First-failure state labeling and the transition failure heatmap (Ch 8).

### Measure
- **Code-based evaluators.** SQL AST comparison, a regex/AST check that mandatory filters are present, a static schema/tool-registry check, and executability checks such as running SQL against a test DB (Ch 5).
- **Binary LLM judge.** Four parts: one criterion, precise Pass/Fail definitions, few-shot examples, JSON output with reasoning and answer (Ch 5).
- **Judge validation.** Split labeled traces 10–20% train / 40–45% dev / 40–45% test, with 30–50 Pass and 30–50 Fail traces in each of dev and test. Iterate on dev until TPR and TNR exceed about 90% (example target), then score test once (Ch 5).
- **Rogan-Gladen correction.** θ̂ = (p_obs + TNR − 1)/(TPR + TNR − 1), clipped to [0,1]. Refuse the correction if the denominator is below 0.05. Compute a bootstrap CI with B = 20000, resampling only test pairs (Ch 5).
- **Retrieval metrics.** Recall@k, hit rate@k, MRR, NDCG@k. Read NDCG next to recall. Use a claim-level faithfulness judge (hallucination / omission / misinterpretation) and a relevance check (Ch 7).
- **Multi-turn metrics.** A session-level judge first. Stratify by length (2–4 / 5–9 / 10+ turns). The **brittleness score** is the median number of perturbations needed to make a passing trace fail (Ch 6).
- **Agent metrics.** Stage metrics in the QueryGPT style (intent accuracy, table overlap, execution success) plus an end-to-end check. Adversarial suite: 20–30 injection patterns, all of which must be refused (Ch 8).
- **Production.** Golden set of 20–50 examples, growing to 100–200. Run 5–7 evaluators on a 1–5% async traffic sample, report corrected rates with CIs, and revalidate judges every few weeks (Ch 9).

### Improve
- Read the 10 worst traces and fix specification errors first. Keep few-shot examples disjoint from the CI set (Ch 12).
- Medium-tier options: decomposition, a context summarization layer, tool-description repair, self-consistency, a second-call verification pass, synchronous guardrails (Ch 12).
- **Model upgrade** in 4 steps: run CI, strip prescriptive instructions, separate genuine regressions from format changes, re-run error analysis (Ch 9).
- **Guardrail trigger responses:** reject with a fallback, retry, or route to a simpler path. Example from the book: invalid SQL gets 1 retry, then the user is asked to rephrase (Ch 9).
- **Cascade calibration.** Sort by proxy confidence and pick the threshold t where cumulative agreement with the oracle stays at or above r (e.g., 0.95) (Ch 12).
- **Flywheel.** Add 5–10 golden examples and a targeted evaluator for each new mode. Verify the fix in CI before redeploying (Ch 9).

## Anti-patterns

1. Changing the system before analyzing its errors (Ch 0, 1, 3).
2. Letting an LLM generate the taxonomy from scratch, or do the open coding (Ch 3).
3. Using unrepresentative or naively generated test queries (Ch 3, 7).
4. Building evaluators for preferences the prompt never stated (Ch 5).
5. Bundling several criteria into one judge, or writing vague "is it good" criteria (Ch 5).
6. Omitting few-shot examples from judges. The book calls this the most common judge mistake (Ch 5).
7. Leakage between few-shot examples, prompts and eval or golden sets (Ch 5, 9, 12).
8. Reporting raw judge passes, or dev-set accuracy, as the true rate (Ch 5).
9. Using percent agreement or pooled Kappa, or using Kappa to validate a judge against gold labels (Ch 4).
10. Evaluating only the final output of tool-using or RAG pipelines (Ch 7, 8).
11. Treating CI pass rate as production quality (Ch 9).
12. Using unpinned model aliases, and leaving judge drift unmonitored (Ch 9).
13. Taking model confidence, or an AI assistant's causal story, at face value (Ch 11, 12).
14. Relying only on failure-driven review with no random sample (Ch 10).

## Suggested Skill Name

Reference layer slug: **`evals-book`**, at `vendor/evals-book`. It is short and neutral, it matches the path you already chose, and it reads as a source layer rather than a third entry skill. The two entry skills keep their names: **`data-agent-selfcheck`** (Mode A) and **`data-agent-evals`** (Mode B). If a more explicit slug is preferred, `evals-ai-engineers-ref` would also work.

## Chapters Detected

| Ch | Title | Rules | Mode-A rules | Critic verdict |
|---|---|---|---|---|
| 0 | Preface | 34 | 10 | minor_gaps |
| 1 | Introduction | 62 | 25 | minor_gaps |
| 2 | LLMs and Evaluation Basics | 54 | 16 | minor_gaps |
| 3 | Error Analysis | 62 | 8 | minor_gaps |
| 4 | Collaborative Evaluation Practices | 71 | 15 | minor_gaps |
| 5 | Implementing Automated Evaluators | 71 | 22 | minor_gaps |
| 6 | Evaluating Multi-Turn Conversations | 61 | 17 | minor_gaps |
| 7 | Evaluating Retrieval-Augmented Generation | 56 | 13 | minor_gaps |
| 8 | Evaluating Tool Use and Complex Agents | 70 | 22 | minor_gaps |
| 9 | Continuous Integration and Deployment for LLM Agents | 69 | 20 | minor_gaps |
| 10 | Interfaces for Human Review | 70 | 10 | minor_gaps |
| 11 | Data Analysis for Traces | 41 | 5 | minor_gaps |
| 12 | Improving LLM Agents | 67 | 11 | minor_gaps |
| **Σ** | | **788** | **194** | 13/13 minor_gaps |

## Data-agent mapping

The book never defines a runtime self-check, so every Mode A item below is our adaptation. The SQL examples themselves come from the book: Ch 5 uses a CRM text-to-SQL agent, Ch 8 uses QueryGPT and SQL-dialect failures, and Ch 9 uses a SQL-parse guardrail.

**Mode A (`data-agent-selfcheck`).** Mainly fed by Ch 1, 2, 5, 6, 7, 8, 9 and 12, with rubric craft from Ch 4. Binary checklist items for a text-to-SQL answer:
- **Tool necessity:** a query was actually run, and the number comes from its result, not from model priors (Ch 2, 8).
- **Selection and schema:** the tables, columns and metric definition exist and are the intended ones (Ch 5, 7, 8, 9).
- **Constraints:** every stated filter, date window, segment and grain appears in the WHERE, JOIN or GROUP BY. In multi-turn sessions, constraints from earlier turns carry forward (Ch 5, 6).
- **Execution:** the SQL parses and runs. An empty or zero result is checked as a possible silent failure (Ch 8, 9).
- **Faithfulness:** every reported number matches the result. No hallucinated values, omitted caveats or misread units (Ch 7, 8).
- **Ambiguity policy:** an ambiguous metric or window was either asked about or stated as an assumption (Ch 1, 2, 4, 6).
- **Cross-turn consistency:** a number that differs from one reported earlier is explained by a change in constraints (Ch 6).
- **Scope:** no writes and no unauthorized tables. Instruction-like text inside returned rows is ignored (Ch 2, 8).
- **Self-reported confidence is never a PASS by itself.** Prefer deterministic checks over self-judgment, which carries self-enhancement bias (Ch 5, 12).
- **Each FAIL names its action:** retry once, then report that no valid answer could be produced instead of reporting a number. Keep non-negotiable items (correctness, safety) separate from tunable ones (Ch 9). Allow a DEFER outcome (Ch 10).
- **Mode B should measure Mode A's false-positive rate,** with < 1% as the bar borrowed from guardrails (Ch 9).

**Mode B (`data-agent-evals`).** The backbone is Ch 3, 4, 5, 9, 10, 11 and 12; Ch 6, 7 and 8 supply slicing and diagnostics. The pipeline:
1. Collect about 100 traces, each holding question, SQL, result or error, and final answer.
2. Open-code the first failure in each trace.
3. Build an axial taxonomy, e.g., wrong join / missing filter / wrong metric definition / wrong grain / hallucinated number.
4. Build the 1/0 matrix and compute prevalence.
5. Owner acts as benevolent dictator; add a Kappa check if a second labeler joins.
6. Build code checks first (execution, result-set equality with gold SQL, schema validation), then binary judges for the remaining modes.
7. Develop judges on disjoint splits, score TPR/TNR, then report Rogan-Gladen pass rates with bootstrap CIs.

Additional diagnostics:
- A state heatmap over ParseReq → TableSelect → GenSQL → ExecSQL → InterpretResult (Ch 8).
- A 2×2 table of schema retrieval vs answer correctness (Ch 7).
- Pass rate stratified by turn count (Ch 6).
- A golden CI set kept separate from prompts (Ch 9).
- Judge cascades and batching to control judge cost (Ch 12).

Later analysis and report agents mainly draw on reference-free faithfulness and relevance (Ch 7), long-document chunked judging (Ch 8), and conflicting-metric triage (Ch 9).

## Extraction caveats

- **Figure-dependent passages** (images dropped):
  - Fig 1-1 (Three Gulfs) and Fig 1-2 (lifecycle).
  - Fig 3-2: the authoritative step order for the Analyze stage. The order used here was reconstructed from section headings.
  - Fig 4-1 (phase grouping of the nine steps).
  - Figs 5-1 to 5-4: the TPR/TNR effect plots survive only as prose.
  - Fig 6-1.
  - Figs 7-1 to 7-4.
  - **Fig 8-3**: most of the heatmap matrix cannot be recovered.
  - Figs 9-1 and 9-2.
  - Figs 10-1 to 10-7: the layout of the UI designs is lost.
  - Figs 12-1 to 12-3: the logprob walkthrough is lost.
- **Flattened formulas** in Ch 4 (κ, Fleiss, weighted κ, α), Ch 5 (TPR, p_obs, θ̂) and Ch 7 (Precision@k, MRR, DCG, NDCG) were rebuilt from the surrounding prose and code. Check them against the PDF before they go into vendored reference files.
- **Reconstructed tables:**
  - Tables 5-2, 9-2 and 9-3: approximate column alignment.
  - Table 12-1: rows rebuilt, and the **"Best for" column is missing entirely**.
  - Table 5-4: the 0.70–0.85 TPR/TNR band is undefined.
- **Gaps in the book itself:**
  - No numeric production-alert threshold or judge-revalidation threshold (Ch 9).
  - No numeric pass thresholds for stage metrics (Ch 8).
  - Result-set equality for SQL is implied by the executability checks but never spelled out (Ch 5).
- **Critic gaps.** All 13 chapters were rated minor_gaps, with no major gaps. Missed items that matter for this project and should be added to the reference layer:
  - "Missing SQL constraints" as a named CI failure mode (Ch 9).
  - The "implicit confirmation step" and "hard constraint vs advisory" open codes (Ch 3).
  - The exact labels for the multi-turn perturbation types and coherence failures (Ch 6).
  - Faithfulness checkers used as component-level evaluators for first-failure labeling (Ch 8).
  - The Next Steps emerging areas (Ch 12).
- **Strength caution.** Most rules are should or heuristic. Treat the numbers as starting points, not requirements: kappa 0.6, TPR/TNR 90%, 100 traces, 50/30/20, 20-trace confirmation. The firmest rules (must) are reproducibility controls, tool-input validation, tool scoping, loop caps, version pinning and guardrail FP < 1%.
