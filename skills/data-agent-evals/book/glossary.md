# Glossary

> Reference layer for `data-agent-selfcheck` and `data-agent-evals`. Paraphrased from *Evals for AI Engineers* (Shankar & Husain); term names are the authors'. Ch = chapter file in `chapters/`.

**Alignment session**: moderated discussion of label disagreements on one criterion, aimed at fixing the rubric (Ch 4).
**Analyze-Measure-Improve**: the book's loop: find failure modes, quantify them with evaluators, fix, repeat (Preface, Ch 1, 12).
**Anchor set**: 10-15 traces labeled early and relabeled periodically to catch annotator drift (Ch 4).
**Anchoring failure**: model locks onto an early answer and ignores later user information (Ch 6).
**API behavioral drift**: provider changes model behavior under an unchanged version string or alias (Ch 9).
**Axial coding**: grouping open codes into distinct, higher-level failure categories (Ch 3, 10).
**Benevolent dictator model**: one principal domain expert's verdict is ground truth (Ch 4).
**Bootstrap**: resample the labeled test set with replacement, recompute, read the CI from the spread (Ch 5).
**Code-based evaluator**: deterministic check (parse, regex, count, execute); cheap and interpretable (Ch 5).
**Cohen's Kappa**: chance-corrected agreement of two peer raters, (Po - Pe)/(1 - Pe) (Ch 4).
**Confounder**: variable such as query complexity that drives both a metric and the outcome; handle by stratifying (Ch 11).
**Context swapping**: replace retrieved context with unrelated text; an unchanged answer signals a grounding problem (Ch 7).
**Corrected success rate**: per-failure-mode pass rate adjusted for judge TPR/TNR, reported with a bootstrap 95% CI (Ch 5, 9).
**Criteria drift**: what counts as "good" shifts as people see more outputs; hits humans and judges alike (Ch 4, 9, 10).
**Data leakage (golden set)**: golden examples showing up in agent or judge prompts, voiding CI results (Ch 9).
**Decision rule / Tiebreaker rule**: rubric line settling a recurring hard case / default verdict for irreducible ambiguity (Ch 4).
**Deploy gate**: a change must pass golden-set tests and judge evals before it ships (Ch 9).
**Dimension / Tuple**: one axis along which queries vary / one value per dimension, seeding a synthetic query (Ch 3).
**Executability check**: test that output works, e.g. generated SQL runs on a test DB, not just that it reads right (Ch 5).
**Exhaustive labeling**: tag every instance of a mode in a trace; reserved for modes being fixed or tracked (Ch 3).
**Failure-driven sampling**: review traces already flagged by a guardrail or thumbs-down; high precision, low recall (Ch 10).
**Failure mode**: one distinct, recurring way the system fails, with definition and examples (Ch 1, 3).
**Failure taxonomy**: the set of failure modes; the main output of error analysis (Ch 3).
**Faithfulness**: output reflects the retrieved context rather than outside knowledge (Ch 7).
**False pass / false fail**: judge Pass where human said Fail / judge Fail where human said Pass (Ch 5).
**First failure**: earliest step in a failed trace where criteria break; the attribution point (Ch 3, 8).
**From State / In State**: last state completed cleanly / state where the first failure happened (Ch 8).
**Golden dataset**: hand-curated inputs with references covering core features, past failures and edge cases; not a random sample (Ch 2, 9, 10).
**Gold-standard dataset** — Reference labels for validating an evaluator. One trusted domain expert can supply them directly. With multiple annotators, align the rubric per criterion and resolve disagreements before using the labels (Ch 4–5) [B04-003, B04-019, B05-029].
**Grounding problem**: model ignores supplied context and answers from parametric knowledge (Ch 7).
**Guardrail**: fast synchronous check in the critical path that blocks, retries or falls back, and logs when it fires (Ch 1, 9, 12).
**Gulf of Comprehension / Specification / Generalization**: developer vs data / intent vs prompt / clear prompt vs inconsistent model behavior (Ch 1, 12).
**Hallucination**: content not grounded in the input or retrieved documents, stated as fact (Ch 3, 7).
**Indirect injection**: instructions hidden in data the agent reads (documents, DB rows) and treated as commands (Ch 8).
**Intent accuracy / Table overlap / Execution success / Query similarity**: QueryGPT text-to-SQL metrics: right domain, right tables, SQL runs, closeness to hand-written SQL (Ch 8).
**Inter-annotator agreement (IAA)**: how consistently annotators apply one rubric to the same items (Ch 4).
**Judge drift**: silent loss of judge TPR/TNR from provider updates or criteria shifts (Ch 9).
**judgy**: the authors' numpy-only library for the corrected success-rate estimate (Ch 5).
**LLM-as-judge** — A model that grades one criterion, usually as Pass or Fail [B05-016]. Choose a model distinct from the agent's (should) [B05-015]. Validate it against human labels. **ADAPTATION** — If only the agent's model is available, document the departure and use the labels to check for self-preference (Ch 1, 5) [B05-017].
**MRR (mean reciprocal rank)**: mean of 1/rank of the first relevant item, 0 if absent from top k (Ch 7).
**NDCG@k**: DCG@k / IDCG@k, with DCG summing graded relevance over log2(position+1); 1.0 = ideal order (Ch 7).
**Nonnegotiable threshold**: safety or correctness bar set first and never relaxed (Ch 9).
**Omission / Misinterpretation**: answer drops relevant retrieved facts / distorts them (Ch 7).
**Open coding**: free-form notes on what went wrong, by default the first failure per trace (Ch 3, 10).
**Operational signals**: non-text trace features: tool-call count and order, retrieval use, tokens, cost, step latency (Ch 10).
**Perturbation testing**: one small realistic edit to a passing conversation, then recheck (Ch 6).
**Position / Verbosity / Self-enhancement bias**: judge favors a slot, longer answers, or its own model's outputs (Ch 5).
**Precision@k / Recall@k**: share of top k that is relevant / share of all relevant items found in top k (Ch 5, 7).
**Prevalence rate**: traces showing a failure mode divided by all traces reviewed (Ch 3).
**Random vs uncertainty sampling**: uniform draw, the only basis for overall quality / traces where evaluators disagree (Ch 10).
**Raw/observed success rate (p_obs)**: k/m, judge-Pass share on unlabeled traces (Ch 5).
**Reference-based vs reference-free metric**: compare to a golden output vs check rules or intrinsic properties with no gold (Ch 2, 5).
**Rogan-Gladen correction**: theta-hat = (p_obs + TNR - 1)/(TPR + TNR - 1), clipped to [0,1] (Ch 5).
**Saturation**: new traces stop revealing new failure categories; the stop signal for error analysis (Ch 3).
**Session-level / Turn-level evaluation**: did the whole conversation reach the goal / where a failed one went wrong (Ch 6).
**Silent failure** — A tool can fail without reporting an error. A common example is a lookup that accepts a well-formed ID and returns nothing because the ID has no matching record (Ch 8) [B08-016].
**Specification failure / Generalization failure**: prompt was unclear / prompt was clear, model still inconsistent (Ch 1, 2).
**Success@k / Pass@k**: share of problems with at least one correct output in the top k (Ch 5, 7).
**Tool Selection / Argument Generation / Tool Execution / Output Handling**: the four tool-call stages to evaluate (Ch 8).
**TPR / TNR**: share of human-Pass items the judge passes / share of human-Fail items the judge fails (Ch 5).
**Trace / Span / Session**: full record of one request / one step inside it / related traces across a conversation (Ch 1, 3, 9).
**Training / Dev / Test set (judge)**: few-shot pool / labeled set for prompt iteration / held-out set for final TPR/TNR (Ch 5).
**Transition failure heatmap**: From State by In State counts of first failures; high cells are hotspots (Ch 8).
**Unknown unknowns**: failures no signal is set up to catch; found only by reading traces rated fine (Ch 9, 10).
