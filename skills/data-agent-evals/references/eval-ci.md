# Eval CI, monitoring, guardrails and judge drift (Mode B)

**Purpose.** Keep a shipped data agent from silently degrading. CI guards known failure modes; CD (online monitoring) hunts unanticipated ones. Use both (should) [B09-001].

**When to use in Mode B.** After error analysis has named failure modes and an evaluator is validated (`error-analysis.md`, `validate-evaluator.md`), when the owner wants a deploy gate, a model or judge upgrade, monitoring, guardrails, or a recurring improvement loop. Fix prompt specification gaps first; evaluators target failures that persist under clear instructions [B05-001, B12-002].

## Procedure

### 1. Build the CI golden set

1. Draw inputs from real traffic and attach a few pass/fail assertions to each (should) [B09-008]; settle "correct" through human review and collaborative labeling (should) [B09-006].
2. Cover four kinds of item: core features; past critical failures kept as regression tests; hard edge cases from error analysis; items that exercise distinct components or paths (should) [B09-010]. Select on purpose; do not take a random sample (heuristic) [B09-011].
3. Size: start around 20-50 items; mature sets often reach 100-200 (heuristic) [B09-020, B09-011].
4. Store golden items apart from every prompt artifact: agent few-shots and judge prompts (must) [B09-018, B12-007]. Add a per-commit check that diffs golden inputs against prompt content and fails on overlap (must) [B09-019]. Never reuse dev or test examples as judge few-shots [H-validate-evaluator-43, H-write-judge-prompt-13].

### 2. Run CI on every change

1. On each prompt edit, model swap or new tool, run all golden inputs and score them with automated evaluators (should) [B09-007, B12-012].
2. Score reference-based, each output against its gold reference (should) [B09-012, B05-008].
3. Gate the deploy on both the golden-set tests and the judge evaluations (must) [B09-002]. If any check fails, fail the build (should) [B09-014].
4. Handle nondeterminism: make tests tolerate variation or run them several times (must) [B09-004]; a nondeterministic test may be marked flaky and rerun (may) [B09-061].
5. Also run the suite on a fixed schedule (the book's example is nightly), not only on your own commits (heuristic) [B09-063]. If metrics move with no change on your side, suspect provider behavioral drift; confirm by rerunning against the pinned version (heuristic) [B09-029].
6. Report CI as a smoke test: red means something is broken, green proves nothing about production quality (should) [B09-005, B09-017].

### 3. Maintain the golden set

1. When monitoring or error analysis confirms a new failure mode or critical edge case, add it (must) [B09-013]. Name it and add a handful of examples, e.g. 5-10 (heuristic) [B09-053].
2. Add items because a failure was confirmed, rather than because more data exists (should) [B09-021], but add real failures every cycle; do not freeze the set (should) [B09-055].
3. Audit periodically; retire or replace items that no longer match the system or no longer reach live code paths (must) [B09-016].

### 4. Model upgrades

1. Pin exact model versions in production, for the agent and every judge; route any upgrade through CI like a code change (must) [B09-027, B09-030].
2. Keep a lifecycle policy with a maximum version age, e.g. six months after a successor exists (should) [B09-028].
3. Before a swap, run the new version on your own data with the unchanged prompt; do not assume a drop-in gain (heuristic) [B09-065].
4. Reevaluate prompts on the new version, not just push them through CI (must) [B09-022], in four steps (should):
   1. Rerun current prompts on the new model in CI; record which checks regress and which pass [B09-023].
   2. For passing prompts, strip the most prescriptive instructions and rerun; keep the leaner prompt if quality holds or improves [B09-024].
   3. For failing prompts, separate genuine regressions from formatting shifts your evaluators are sensitive to [B09-025].
   4. Redo error analysis on a sample of new-model outputs; upgrades can add failure modes as well as remove them [B09-026].

### 5. CD and online monitoring

1. Log each request (or a representative sample) completely enough to rebuild the interaction: input, LLM calls, tool calls with errors, retrieved documents, output, feedback, evaluator outputs (should) [B09-031, B09-069]. Organize as traces, spans and sessions (may) [B09-062].
2. Reuse the evaluators built in development as monitors; no second stack (should) [B09-067]. Run about 5-7, mixing code-based and judge, one per known failure mode (heuristic) [B09-033].
3. Run judges asynchronously after the request, on about 1%-5% of traffic (heuristic) [B09-034].
4. Per failure mode, report a corrected success rate with a bootstrapped 95% CI, not the raw judge pass rate (should) [B09-035, B05-040, B05-044, H-validate-evaluator-45]:
   `python3 scripts/success_rate.py --test test.csv --unlabeled unlabeled.csv`
   `test.csv`: human labels plus frozen-judge predictions on the held-out test split [B05-039]; `unlabeled.csv`: judge verdicts on sampled production traces. The Rogan-Gladen estimate is clipped to [0, 1] (must) [B05-042].
   - If TPR + TNR - 1 is near zero, the judge is at chance and the correction should not be used (should) [B05-041].
   - If TPR and TNR are both below 0.7, improve the judge before drawing conclusions (should) [B05-043].
5. Dashboard the corrected rates and alert when a CI crosses a threshold you set; the book gives no value (should) [B09-036]. Decide on the interval, not the point estimate (should) [B05-048, H-validate-evaluator-46].
6. Corroborate a monitor spike with product metrics (session length, task completion) before diagnosing (heuristic) [B09-054]. Engagement down with evaluators flat suggests an undetected issue (heuristic) [B09-059]. For a satisfaction drop, check AI-quality and UX causes; an AI cause gets a new failure mode and evaluator (should) [B09-057].
7. Keep humans in the loop: review a sample of production traces daily (should) [B09-032], including random traces, not only flagged ones (should) [B09-058, B10-032]. Build the review queue with:
   `python3 scripts/sample_traces.py --traces traces.jsonl -n 50 --mix 0.5,0.3,0.2`
   The 50/30/20 mix is a starting point (heuristic) [B10-034]; when failures are rare, shift weight toward random and uncertain (heuristic) [B10-035].

### 6. Guardrails (runtime, in the critical path)

1. Guardrails must be fast with a very low false-positive rate (must) [B09-037]. For most, no LLM judge: 2-3 s per output is visible latency (should) [B09-038].
2. Build from millisecond deterministic checks: regex, JSON schema validation, block/allow lists, length and format sanity, lightweight parsers (should) [B09-039]. A schema validator on tool args or a parse-and-catch wrapper may serve as the check (may) [B09-064].
3. Shape: a function on every output before forwarding; log each trip; return a safe fallback (should) [B09-040]. Layers: inter-step checks on tool args and output checks on the final answer (may) [B09-043].
4. Baseline categories to consider: PII in generated text, output schema validation (generated SQL parses before it runs), safety classifier on the final answer, prompt-injection detection on inputs (heuristic) [B09-042].
5. Give each guardrail a predefined trigger response: reject with a safe fallback, retry the call, or drop to a simpler model or logic path (must) [B09-046].
6. Set nonnegotiable safety and correctness thresholds before tuning softer qualities (heuristic) [B09-044]. Never loosen a nonnegotiable guardrail; preference guardrails may be tuned (must) [B09-045].
7. Before deploying, run the guardrail on a sample of passing production traces and confirm a false-positive rate below 1% (must) [B09-041].
   - ADAPTATION: with zero trips on n passing traces, the 95% upper bound on the FP rate is about 3/n, so supporting "< 1%" takes roughly 300+ passing traces. With fewer, report the bound, not "0%" [B09-041, B05-067].

### 7. Judge drift and revalidation

1. Pin exact judge identifiers in CI and production, never "-latest" aliases (must) [B09-048, B09-009, H-validate-evaluator-36].
2. Revalidate on a cadence (every few weeks in Ch 9; weekly as the Ch 5 example): label fresh recent traces, recompute TPR/TNR (`validate-evaluator.md`); if either falls below your threshold, fix the judge prompt or few-shots and revalidate before redeploying (should) [B09-049, B05-056, B05-061].
3. When the judge's underlying LLM changes, rerun the full validation (must) [B09-050].
4. Watch for criteria drift: a moved team standard leaves the judge calibrated to the old one (heuristic) [B09-051]. Evolve the rubric with understanding (must) [B04-001]. Check that reviewers still share the standard:
   `python3 scripts/kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion`
   Aim for kappa of at least 0.6 when the labels validate a judge (should) [B04-021, B04-022].
5. When production shows a new failure mode, you may add examples to the training, dev and test splits (may) [B05-057].

### 8. Continuous improvement flywheel

Run the loop: deploy with monitoring, detect, diagnose through error analysis, improve the agent and update evaluators, verify in CI, redeploy (should) [B09-052].

1. Diagnose with error analysis on flagged and random traces (`error-analysis.md`). For multi-step agents, attribute each failure to the first state that broke (should) [B08-033], then localize hotspots with a transition failure heatmap (heuristic) [B08-034]:
   `python3 scripts/transition_heatmap.py --traces traces.jsonl --from-field from_state --in-field in_state`
2. Update artifacts: 5-10 golden items and a targeted evaluator, code-based where feasible (heuristic) [B09-053]. Refine existing evaluators too, not only add cases (heuristic) [B09-068].
3. Fix, verify in CI, redeploy, and confirm the monitored rate falls (heuristic) [B09-053, B12-001]. When the agent invents entity names, one fix is to put the valid list in the system message and check outputs against that same list in code (heuristic) [B09-066].
4. Rank metrics explicitly, safety first, and decide conflict handling (e.g. brevity vs accuracy) in advance (should) [B09-056].
5. Revisit datasets and taxonomies periodically and send improvements through CI (should) [B12-057]. Even an informal weekly loop (read traces, update the golden set, fix the worst prompt) compounds (heuristic) [B12-058].

## Thresholds

| Item | Value | Strength | Source |
|---|---|---|---|
| Golden set, start / mature | 20-50 / 100-200 | heuristic | [B09-020, B09-011] |
| Golden items per new failure mode | 5-10 (example) | heuristic | [B09-053] |
| Production evaluators | about 5-7 | heuristic | [B09-033] |
| Judge sample of traffic | 1%-5%, async | heuristic | [B09-034] |
| Guardrail FP rate on passing traces | < 1% before deploy | must | [B09-041] |
| Inline judge latency that rules it out | 2-3 s | should | [B09-038] |
| Max model version age | e.g. 6 months after successor | should | [B09-028] |
| Judge revalidation | every few weeks (Ch 9); e.g. weekly (Ch 5) | should | [B09-049, B05-056] |
| Improve judge before trusting correction | TPR and TNR both < 0.7 | should | [B05-043] |
| Alert threshold on corrected-rate CI | not given; set per failure mode | should | [B09-036] |
| Kappa for judge-validation labels | >= 0.6 | should | [B04-022] |

## For text-to-SQL agents (ADAPTATION)

- **SQL-parse guardrail.** ADAPTATION: before execution, parse the generated SQL with a parser for your warehouse dialect; trip on a parse error or on anything other than one statement. Log the trip, retry generation once, then ask the user to rephrase instead of running it [B09-039, B09-042, B09-047, B09-064]. Prefer a validating parser over a lenient tokenizer, which can accept invalid SQL; measure the FP rate per step 6.7 either way [B09-041].
- **Read-only enforcement.** ADAPTATION: treat "no writes" as a nonnegotiable guardrail. Trip on any statement that is not a read (INSERT, UPDATE, DELETE, MERGE, DDL, GRANT) or on stacked statements; reject with a fallback and do not retry against the database. Never relax it to cut false positives [B08-001, B09-044, B09-045, B09-046]. Pair it with read-only database credentials so the guardrail is not the only barrier [B08-001].
- **Missing-constraint checks.** ADAPTATION of the book's "missing SQL constraints" failure mode, a generalization failure when the constraint was stated clearly [B05-005].
  - CI, reference-based: compare the WHERE/HAVING predicates (or the AST) of the generated SQL with the gold SQL, and compare result sets; a gold query may be run against a test database for executability (should/may) [B05-007, B05-060, B05-010].
  - Monitoring, reference-free: for each filter value or time window the question mentions, check that the SQL references a matching column; this runs on unlabeled traffic (may) [B05-009].
  - Do not promote it to a guardrail until its FP rate on passing traces is below 1% [B09-041].
- **Existence checks.** ADAPTATION: verify tables and columns against the schema and filter literals against known dimension values, the SQL analog of the book's recipient-email and neighborhood-name checks [B09-015, B09-066].
- **Golden set for SQL.** ADAPTATION: include core question types, past wrong-number incidents, edge cases from error analysis (null handling, time windows, join fan-out), and items that hit each tool or table path. Store questions outside agent and judge prompts [B09-010, B09-018]. Compare result sets ignoring row order, with float tolerance; repeat nondeterministic runs [B09-012, B09-004].
- **Logging.** ADAPTATION: per trace keep the question, generated SQL per attempt, tool errors, result-set shape (rows, columns, null counts), the final narrative and user feedback [B09-031, B09-069].
- **Product signals.** ADAPTATION: corroborate spikes with re-asked questions, manual SQL edits and abandoned sessions [B09-054].
- **Mode A link.** ADAPTATION: `data-agent-selfcheck` is a guardrail layer: keep its items deterministic, and measure its FP rate on correct-answer traces before recommending it [B09-037, B09-038, B09-041].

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
