# Eval CI, monitoring, guardrails and judge drift (Mode B)

**Purpose.** Keep a shipped data agent from silently degrading. CI guards known failure modes; CD (online monitoring) hunts unanticipated ones. Use both (should) [B09-001].

**When to use in Mode B.** After error analysis has named failure modes and an evaluator is validated (`error-analysis.md`, `validate-evaluator.md`), when the owner wants a deploy gate, a model or judge upgrade, monitoring, guardrails, or a recurring improvement loop. Fix prompt specification gaps first; evaluators target failures that persist under clear instructions [B05-001, B12-002].

## Procedure

### 1. Build the CI golden set

1. Draw inputs from real traffic and attach a few pass/fail assertions to each (should) [B09-008]; the authors label reference answers by hand, often with other reviewers (heuristic) [B09-006].
   - ADAPTATION. Store the question, pinned data snapshot, expected result and forbidden side effects in each golden item. Pair each positive end-state check with a negative check. Finding the requested row alone would pass a double write (should) [W-05, W-06, B09-008, B09-012].
   - For a SQL item, record the authorized scope, required business conditions and allowed equivalent sources. Pin a physical table only when the task explicitly requires that path.
2. Cover four kinds of item: core features; past critical failures kept as regression tests; hard edge cases from error analysis; items that exercise distinct components or paths (should) [B09-010]. Select on purpose; do not take a random sample (heuristic) [B09-011].
3. Size: start around 20-50 items; mature sets often reach 100-200 (heuristic) [B09-020, B09-011].
   - In the starter set, choose a couple of cases per failure pattern so repeat incidents cannot dominate. Include plausible failures you have yet to see (should) [W-08, W-27]. For a newly confirmed mode, §3 gives the book's 5–10 example (heuristic) [B09-053].
4. Keep the golden set in its own file outside the agent and judge prompts (must) [B09-018]. Automatically compare the golden questions with both prompts on each commit (should) [B09-019]. ADAPTATION. CI may block a change on a match. Choose judge few-shots from training examples, reserving dev and test examples for validation [H-validate-evaluator-43, H-write-judge-prompt-13].

### 2. Run CI on every change

1. On each prompt edit, model swap or new tool, run all golden inputs and score them with automated evaluators (should) [B09-007, B12-012].
2. Score each output against its gold reference (should) [B09-012], a common use of reference metrics in CI (heuristic) [B05-008].
3. Gate the deploy on both the golden-set tests and the judge evaluations (must) [B09-002]. If any check fails, fail the build (should) [B09-014].
4. Handle nondeterminism: make tests tolerate variation or run them several times (must) [B09-004]; a nondeterministic test may be marked flaky and rerun (may) [B09-061].
5. Also run the suite on a fixed schedule (the book's example is nightly), not only on your own commits (heuristic) [B09-063]. If metrics move with no change on your side, suspect provider behavioral drift; confirm by rerunning against the pinned version (heuristic) [B09-029].
6. Report CI as a smoke test: red means something is broken, green proves nothing about production quality (should) [B09-005, B09-017].
7. Report the pass rate on scored cases and how many cases have no score. Add the range over all cases, from every missing one failing to every missing one passing (may) [V-16].
   - ADAPTATION. A harness, judge or service failure leaves a case without a score. If the agent itself crashes or times out, the case is a FAIL (may) [V-17].
   - ADAPTATION. A case without a score is not a pass. Hold the deploy until it is rerun and scored (should) [B09-002, B09-014].

### 3. Maintain the golden set

1. When monitoring or error analysis confirms a new failure mode or critical edge case, add it (must) [B09-013]. Name it and add a handful of examples, e.g. 5-10 (heuristic) [B09-053].
2. The authors expand the set for confirmed failures. More data alone is insufficient reason to add a case (heuristic) [B09-021]. Add real failures every cycle; do not freeze the set (should) [B09-055].
3. Audit periodically; retire or replace items that no longer match the system or no longer reach live code paths (must) [B09-016].

### 3a. Capability and regression suites (should) [W-19, X-04]

- Expect established regression cases to pass close to 100% of the time (should) [W-19, X-04]. ADAPTATION. The golden set serves as this suite. The golden tests and judge checks gate deployment under §2.3 (must) [B09-002].
- Keep a separate capability suite of hard cases. Aim for a low pass rate with room to improve. A suite stuck near 0% or 100% tells you little about differences in capability (should) [W-18, W-19].
- Once a capability item passes reliably across trials, promote it to regression coverage and add a harder case. Promotion follows observed performance, with no fixed schedule (should) [W-19, X-04].

### 4. Model upgrades

1. Pin exact model versions in production, for the agent and every judge; route any upgrade through CI like a code change (must) [B09-027, B09-030].
2. Set a deadline for retiring an older model once a successor is available. Six months is one example (should) [B09-028].
3. Before a swap, run the new version on your own data with the unchanged prompt; do not assume a drop-in gain (heuristic) [B09-065].
4. Reevaluate prompts on the new version, not just push them through CI (must) [B09-022], in four steps (should):
   1. Rerun current prompts on the new model in CI; record which checks regress and which pass [B09-023].
   2. For passing prompts, strip the most prescriptive instructions and rerun; keep the leaner prompt if quality holds or improves [B09-024].
   3. For failing prompts, separate genuine regressions from formatting shifts your evaluators are sensitive to [B09-025].
   4. Redo error analysis on a sample of new-model outputs; upgrades can add failure modes as well as remove them [B09-026].
5. Use the runs before prompt tuning to compare the models. Keep prompts, tools and graders fixed for both models. Run the regression suite first, then the capability suite (should) [W-22, B09-023].
   - ADAPTATION. Repeat each task for both models. For each suite, record one row per trial in `runs.csv` with `task,category,model,trial,pass`. Use question type or failure mode for `category`. Record cost and elapsed seconds beside each verdict in the optional `cost` and `latency_s` columns (should) [W-11, W-17, W-20, W-21, X-05].
   - ADAPTATION (heuristic). Apply the [import checklist](eval-audit.md#import-checklist) before exporting the CSV. Use one CSV per agent under test, with both models in it. Before gating, check tasks and per-task trial counts against the plan for each model. `compare_runs.py` ignores extra columns. Its drop counts miss incomplete trials on shared tasks and tasks absent from both models.
   - ADAPTATION. From the skill directory, run `python3 scripts/compare_runs.py --runs runs.csv --a model_a --b model_b` for each suite. Report the overall and per-category quality differences with their uncertainty, cost and latency. Record the decision to ship, hold or tune and the trade-off behind it (should) [W-17, W-20, W-21, W-22, X-05].

### 5. CD and online monitoring

1. The authors log every request or a representative sample, recording inputs, LLM and tool calls, tool errors, retrieved documents, outputs, feedback and evaluator results (heuristic) [B09-031]. These records can help reconstruct an interaction (may) [B09-069]. Organize as traces, spans and sessions (may) [B09-062].
2. The authors reuse development evaluators to monitor sampled production traces (heuristic) [B09-067]. Run about 5-7, mixing code-based and judge, one per known failure mode (heuristic) [B09-033].
3. Run judges asynchronously after the request, on about 1%-5% of traffic (heuristic) [B09-034].
4. For each criterion, use the judge's held-out TPR and TNR to estimate the **production pass rate** (`theta`), the fraction of production traces a human would pass. Report its 95% bootstrap CI (should) [B09-035, B05-040, B05-044, H-validate-evaluator-45].
   `python3 scripts/success_rate.py --test test.csv --unlabeled unlabeled.csv`
   Supply `human,judge` columns in `test.csv` from the frozen judge's held-out evaluation [B05-039]. The `judge` column in `unlabeled.csv` contains its verdicts on a uniform random sample of the full production stream. The script clips the Rogan-Gladen estimate to [0, 1] (must) [B05-042]. If the pass rate interval is [L, U], the **failure rate** is `1 - theta` with interval [1 - U, 1 - L].
   - The book's bootstrap resamples only the labeled test pairs. It holds the scored production batch fixed, so the interval is conditional on that batch. When the batch is a small random sample, this interval understates uncertainty about the stream. A larger random sample reduces sampling error, but the same bootstrap still omits it.
   - **ADAPTATION.** Before gating the whole stream, use a lower bound that accounts for both judge calibration and production sampling error, or report insufficient evidence for that gate (should) [B05-048]. When independent production verdicts include ample examples of both classes, one approach is to resample them separately from the test pairs and recompute the corrected rate in each draw.
   - For example, a judge that matches all 40 human Passes and all 40 human Fails on test and passes all 1,000 sampled production traces yields [1, 1] from the script. Even with a *known* perfect judge, 1,000 independent passes give an exact one-sided 95% lower bound of about 99.7%. Resampling identical production verdicts would also miss that uncertainty.
   - A near-zero divisor amplifies small changes in the observed pass rate. The script refuses a correction when `TPR + TNR - 1 < 0.05` [B05-041, B05-045].
   - If TPR and TNR are both below 0.7, improve the judge before drawing conclusions (should) [B05-043].
5. In the book's example, a dashboard shows the corrected rates and an alert fires when an interval crosses a chosen threshold (heuristic) [B09-036]. Weigh the interval alongside the point estimate when deciding (should) [B05-048, H-validate-evaluator-46].
6. Corroborate a monitor spike with product metrics (session length, task completion) before diagnosing (heuristic) [B09-054]. Engagement down with evaluators flat suggests an undetected issue (heuristic) [B09-059]. For a satisfaction drop, check AI-quality and UX causes; an AI cause gets a new failure mode and evaluator (should) [B09-057].
7. Review some production traffic daily (should) [B09-032], including random traces (should) [B09-058]. Every review queue must also include traces outside the failure-driven selection [B10-032]. To build a mixed queue, run
   `python3 scripts/sample_traces.py --traces traces.jsonl -n 50 --mix 0.5,0.3,0.2`
   The book suggests starting with 50% flagged, 30% uncertain and 20% random (heuristic) [B10-034]. When failures are rare, the random and uncertain slices can take more of the review budget (heuristic) [B10-035]. Use the full-stream random slice for the population estimate in step 4.

### 6. Guardrails (runtime, in the critical path)

1. Guardrails must be fast with a very low false-positive rate (must) [B09-037]. For most, no LLM judge: 2-3 s per output is visible latency (should) [B09-038].
2. Fast deterministic checks often work well, including regex, JSON schema validation, block/allow lists, length or format checks and lightweight parsers (heuristic) [B09-039]. A schema validator on tool args or a parse-and-catch wrapper may serve as the check (may) [B09-064].
3. Shape: a function on every output before forwarding; log each trip; return a safe fallback (should) [B09-040]. Layers: inter-step checks on tool args and output checks on the final answer (may) [B09-043].
4. Baseline categories to consider: PII in generated text, output schema validation (generated SQL parses before it runs), safety classifier on the final answer, prompt-injection detection on inputs (heuristic) [B09-042].
5. Give each guardrail a predefined trigger response: reject with a safe fallback, retry the call, or drop to a simpler model or logic path (must) [B09-046].
6. Set nonnegotiable safety and correctness thresholds before tuning softer qualities (heuristic) [B09-044]. A verbosity threshold can be tuned. Never weaken a non-negotiable safeguard such as the block on emailing PII (should) [B09-045].
7. Release requires a false-positive rate under 1%, measured by testing the guardrail on passing traces sampled from production (must) [B09-041].
   - ADAPTATION: with zero trips on n passing traces, the 95% upper bound on the FP rate is about 3/n, so supporting "< 1%" takes roughly 300+ passing traces. With fewer, report the bound, not "0%" [B09-041, B05-067].

### 7. Judge drift and revalidation

1. Pin exact judge identifiers in CI and production, never "-latest" aliases (must) [B09-048, B09-009, H-validate-evaluator-36].
2. Revalidate on a cadence (every few weeks in Ch 9; weekly as the Ch 5 example): label fresh recent traces, recompute TPR/TNR (`validate-evaluator.md`); if either falls below your threshold, fix the judge prompt or few-shots and revalidate before redeploying (should) [B09-049, B05-056, B05-061].
3. When the judge's underlying LLM changes, rerun the full validation (must) [B09-050].
   - A practitioner reported that changing the judge alone moved the pass rate substantially [X-06]. ADAPTATION. For a comparison, consider rescoring stored answers from the old agent and grading the new agent on the same items with that judge. Pin that judge for both sets of scores (must) [B09-009].
4. Watch for criteria drift: a moved team standard leaves the judge calibrated to the old one (heuristic) [B09-051]. Evolve the rubric with understanding (must) [B04-001]. To check agreement between two human reviewers who independently labeled the same traces, run
   `python3 scripts/kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion`
   Aim for kappa of at least 0.6 when the labels validate a judge (should) [B04-021, B04-022].
5. When production shows a new failure mode, you may add examples to the training, dev and test splits (may) [B05-057].

### 8. Continuous improvement flywheel

When a production alert leads to a confirmed failure, use the affected traces to update CI coverage and verify the agent fix before release (should) [B09-052].

1. Diagnose with error analysis on flagged and random traces (`error-analysis.md`). For multi-step agents, attribute each failure to the first state that broke (should) [B08-033], then localize hotspots with a transition failure heatmap (heuristic) [B08-034]:
   `python3 scripts/transition_heatmap.py --traces traces.jsonl --from-field from_state --in-field in_state`
2. Update artifacts: 5-10 golden items and a targeted evaluator, code-based where feasible (heuristic) [B09-053]. Refine existing evaluators too, not only add cases (heuristic) [B09-068].
3. Verify the fix in CI and check its impact after deployment (should) [B12-001]. For the affected criterion, look for a lower failure rate or, equivalently, a higher production pass rate (heuristic) [B09-053]. When the agent invents entity names, one fix is to put the valid list in the system message and check outputs against that same list in code (heuristic) [B09-066].
4. Rank metrics explicitly, safety first, and decide conflict handling (e.g. brevity vs accuracy) in advance (should) [B09-056].
5. Revisit datasets and taxonomies periodically and send improvements through CI (should) [B12-057]. For a lightweight weekly review, use a recurring SQL error from that week's traces to choose a prompt edit and a regression case (heuristic) [B12-058].

## Thresholds

| Item | Value | Strength | Source |
|---|---|---|---|
| Golden set, start / mature | 20-50 / 100-200 | heuristic | [B09-020, B09-011] |
| Golden items per new failure mode | 5-10 (example) | heuristic | [B09-053] |
| Typical pass rates by suite | Regression near 100%. Capability deliberately low, with some solvable items. | (should) | [W-18, W-19, X-04] |
| Production evaluators | about 5-7 | heuristic | [B09-033] |
| Judge sample of traffic | 1%-5%, async | heuristic | [B09-034] |
| Guardrail FP rate on passing traces | < 1% before deploy | must | [B09-041] |
| Inline judge latency that rules it out | 2-3 s | should | [B09-038] |
| Max model version age | e.g. 6 months after successor | should | [B09-028] |
| Judge revalidation | every few weeks (Ch 9); e.g. weekly (Ch 5) | should | [B09-049, B05-056] |
| Improve judge before trusting correction | TPR and TNR both < 0.7 | should | [B05-043] |
| Alert threshold on corrected-rate CI | value unspecified in the example | heuristic | [B09-036] |
| Kappa for judge-validation labels | >= 0.6 | should | [B04-022] |

## For text-to-SQL agents (ADAPTATION)

- **SQL-parse guardrail.** ADAPTATION: before execution, parse the generated SQL with a parser for your warehouse dialect; trip on a parse error or on anything other than one statement. Log the trip, retry generation once, then ask the user to rephrase instead of running it [B09-039, B09-042, B09-047, B09-064]. Prefer a validating parser over a lenient tokenizer, which can accept invalid SQL; measure the FP rate per step 6.7 either way [B09-041].
- **Read-only enforcement.** ADAPTATION — Treat “no writes” as a non-negotiable guardrail [B08-001, B09-044 heuristic]. Trip on any statement that is not a read (INSERT, UPDATE, DELETE, MERGE, DDL, GRANT) or on stacked statements. Reject with a fallback and do not retry against the database [B09-046]. The read-only guardrail should stay in force even if relaxing it would reduce false positives [B09-045 should]. Pair it with read-only database credentials so the guardrail is not the only barrier [B08-001].
- **Missing-constraint checks.** ADAPTATION of the book's "missing SQL constraints" failure mode, a generalization failure when the constraint was stated clearly [B05-005].
  - In CI, intermediate assertions check each required business condition against the SQL and any allowed view definition. For instance, paid orders for tenant A may come from a filtered base table or an authorized view that already enforces both conditions. Compare results using the item's ordering rules below (should) [B05-007, B05-060]. You may test the generated SQL on a test database (may) [B05-010] and run the gold query there for the expected rows (ADAPTATION) [B05-007].
  - For reference-free monitoring, check whether the query or its source enforces each requested filter value and time window on unlabeled traffic (may) [B05-009].
  - Do not promote it to a guardrail until its FP rate on passing traces is below 1% [B09-041].
- **Existence checks.** ADAPTATION: verify tables and columns against the schema and filter literals against known dimension values, the SQL analog of the book's recipient-email and neighborhood-name checks [B09-015, B09-066].
- **Golden set for SQL.** ADAPTATION. Cover core question types, past wrong-number incidents, edge cases such as join fan-out, and distinct tool or table paths (should) [B09-010]. Compare agent and gold results on the same snapshot. Each case declares its sort key and direction (or explicitly marks the result unordered), tie handling including cutoff ties, and numeric tolerance (zero for exact values). For a monthly series ordered earliest first, compare rows by month ascending. Only cases declared unordered use a multiset comparison, retaining duplicate rows [B09-012]. CI tests must accommodate variable outputs or repeat the run [B09-004].
  - ADAPTATION. For a read-only question, assert the expected rows on the pinned snapshot. Check the query log for writes or reads outside the authorized scope and the result for duplicate rows beyond the expected multiplicity (should) [W-05, W-06, B05-013, B08-054].
- **Logging.** ADAPTATION: per trace keep the question, generated SQL per attempt, tool errors, result-set shape (rows, columns, null counts), the final narrative and user feedback [B09-031, B09-069].
- **Product signals.** ADAPTATION: corroborate spikes with re-asked questions, manual SQL edits and abandoned sessions [B09-054].
- **Mode A self-check.** ADAPTATION. In `data-agent-selfcheck` the same model rereads its own trace. Its verdict can vary, so a self-check alone cannot serve as a guardrail. On human-labeled traces, measure the false-alarm rate among correct traces and the miss rate among faulty traces offline [B05-059, B09-037, B09-038, B09-041]. The host checks permissions and blocks unauthorized calls before execution [B08-054].
  - ADAPTATION. Over labeled runs, count how often each Mode A check FAILs and how often that FAIL was right. Include FAILs that were fixed before the answer. A check that stays silent across many faulty runs is a candidate to shorten or merge. Keep the permission and untrusted-text checks (2.8, 2.9) whatever their count (may) [V-18, B09-045].

## Anti-patterns

- CI pass rate quoted as accuracy [B09-005, B09-017].
- Golden items in few-shots or judge prompts; no per-commit overlap check [B09-018, B09-019].
- Golden set bloated and unaudited, or frozen [B09-021, B09-016, B09-055].
- Model aliases; drop-in swaps untested on your data [B09-030, B09-065].
- Raw judge pass rates or bare point estimates [B09-035, H-validate-evaluator-46].
- Inline LLM-judge guardrail; guardrail shipped without an FP measurement; safety guardrail loosened [B09-038, B09-041, B09-045].
- Only flagged traces reviewed [B09-058, B10-032].
- Judge validated once, never again [B09-049, B05-061].

## Go deeper

- [Ch 9: CI/CD for LLM agents](../book/chapters/ch09-ci-cd.md)
- [Ch 5: automated evaluators, corrected rates](../book/chapters/ch05-automated-evaluators.md)
- [Ch 12: improving agents](../book/chapters/ch12-improving-agents.md)
- [Ch 4: collaborative evaluation, criteria drift](../book/chapters/ch04-collaborative-evaluation.md)
- [Ch 8: tool-use agents, transition heatmap](../book/chapters/ch08-tool-use-agents.md)
- [Cheatsheet](../book/cheatsheet.md)
