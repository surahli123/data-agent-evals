# Error analysis for data agents

Purpose: turn a data agent's traces into a failure taxonomy with prevalence counts, to decide what to fix or evaluate.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers.

When to use (Mode B): at the start of an eval project; after new features, prompt rewrites, model switches or schema changes; when production metrics drop; after incidents [H-error-analysis-45, B09-026, B09-052]. Before diagnosing a monitoring spike, corroborate it with product metrics (heuristic) [B09-054]. Do not start without a trace dataset (must) [B03-003].

Strength tags follow the book; lines citing only an H id are Hamel's directive as stated.

Roles: the owner (or a named domain expert) judges traces. The host agent fetches traces, keeps tables, proposes clusters; it does not write open codes or explain failures [B03-036, B11-032]. On a team, avoid appointing yourself or a stand-in for convenience (should) [B04-007]. If you develop alone, you fill the expert role by default [B04-007]. For a personal data agent one trusted owner labeling alone is the expected setup (should, when volume is manageable) [B04-003].

Exit artifacts (should) [B03-056]: traces annotated with free-form notes, a failure taxonomy with representative examples, and a prevalence count per failure mode.

## Procedure

### 1. Collect traces

1. Capture the full trace: input, every intermediate LLM call, tool call and return, retrieved context, reasoning step, final output. Completeness beats format (should) [H-error-analysis-01, B03-001, B03-022].
2. Start near 100 traces; saturation, not the count, is the stop signal (heuristic). Multi-tool agents usually need more (heuristic) [H-error-analysis-02, B03-004, B03-005].
3. Prefer real user traces over synthetic ones (should) [H-error-analysis-03, B03-006].
4. Aim to cover different features and input types [H-error-analysis-04, B03-007]. A random draw can work for small logs. For large logs, you can group queries by embedding or keyword and sample across groups (may) [B03-007].
5. You may cluster embeddings with k-means to find varied cases [H-error-analysis-05, B10-039 (may)]. Near neighbors can share topic words without sharing a failure (may) [B11-025]. If input clusters are only topical, try the output field (may) [B11-006].
6. When real examples are scarce, you can supplement them with synthetic questions [H-error-analysis-06]. With no traces yet, run generated questions through the full pipeline and capture complete traces (should) [B03-010, B03-022]. Choose dimensions that include ambiguous requests, use separate prompts for tuples and questions, and filter for a set of about 100 realistic, varied questions (should) [B03-011, B03-012, B03-018, B03-020, B03-060]. About 20 hand-written tuples is a starting point (heuristic) [B03-016]. You may instead grow a curated set of 10–20 questions over time (may) [B03-017]. See [generate-synthetic-data.md](generate-synthetic-data.md).
7. Ask domain experts which questions are hardest (should) [B03-009]. Aim to cover the variety and difficulty of real requests so that serious failures can surface (should) [B03-051].
8. For curated queries, you may predict behavior and break point before running (may) [B03-021].
9. A failure that looks intermittent: rerun the same query several times; one trace is one execution path (should) [B03-002].

### 2. Open coding (read and note)

10. Read each trace from the user's perspective and note what went wrong (should) [B03-025]. The owner may also record an overall Pass/Fail. If using that column, choose a verdict even on a borderline trace (may) [B03-029]. For the difference from Hamel's required verdict [H-error-analysis-07], see [CONFLICTS](../CONFLICTS.md).
11. For a failure, note the first, most upstream thing that went wrong; later symptoms usually follow from it (should) [H-error-analysis-08, B03-026]. Once fast, you may note every failure (may) [B03-050].
12. Write observations, not explanations: what is wrong, not why and not the fix (should) [H-error-analysis-09, B03-025]. Keep notes short and informal but readable by a teammate without the trace (should) [B03-027].
13. A possible open-code table has columns for trace ID, trace or summary, and first failure. Add a Pass/Fail column if the owner wants an overall verdict (may) [H-error-analysis-10, B03-059].
14. No predefined failure list; categories come from what the owner sees (should) [H-error-analysis-11, B03-024].
15. If the owner is stuck naming a failure, offer known types as temporary lenses: hallucination; for SQL, malformed queries and incorrect joins. Do not force traces into them (may) [H-error-analysis-12, B03-030].
16. The owner must review the initial 30-50 traces personally [H-error-analysis-41]. Open coding needs the practitioner's own judgment (should) [B03-036]; involve domain experts, not non-experts (should) [B03-055, B01-038].

### 3. Axial coding (group into failure modes)

17. Keep grouping out of open coding and use axial coding to organize the notes (must) [B03-028]. If you have recorded 20 or more problematic traces and recent observations add no new kinds of failure, the notes are probably ready to group (heuristic) [B03-031]. For the timing difference with Hamel [H-error-analysis-13], see [CONFLICTS](../CONFLICTS.md).
18. Read all notes; merge notes with one root cause, split look-alikes whose causes and fixes differ, and give each mode a name and one-line definition (should) [H-error-analysis-14, B03-032, B03-033]. Attach representative examples to each mode (should) [B03-039]. The first pass is provisional (heuristic) [B03-034].
19. Split and merge on root cause: invented external facts vs invented user intent are two modes; several dropped filters are one "missing query constraints" mode [H-error-analysis-15, B03-032, B03-033].
20. LLM-assisted clustering only after the owner has reviewed 30-50 traces [H-error-analysis-16]. Never let an LLM create the taxonomy from scratch (must) [B03-035]. You may give it the open codes plus traces, ask for a few titled, one-line-defined categories, and forbid types absent from the notes (may) [B03-037].
21. Review every LLM grouping with the owner: rename, merge, split (should) [H-error-analysis-17, B03-038].
22. A cluster, chart or correlation is never a failure mode by itself (must) [B11-003]; cluster labels stay hypotheses until traces confirm them (must) [B11-036]. Before acting on a pattern: read traces, define a criterion, check prevalence (must) [B11-015]. Promote a cluster only if the criterion holds for about 70-80% of its traces (heuristic) [B11-018].
23. If an LLM extracts features to cluster on, validate it against a small hand-labeled set first (must) [B11-019]; below 90% accuracy, treat the clusters as unreliable and fall back to rules or manual labels (should) [B11-020].
24. Aim for 5-10 modes [H-error-analysis-18]. The book asks for distinct modes, defined well enough to apply consistently, with examples (should) [B03-039, B03-046], and evaluations that are actionable (should) [B01-007].
25. Check the taxonomy matches failures users actually experience before building evaluators on it (should) [B03-057].

### 4. Label every trace

26. Go back through all traces; match each trace's notes to the mode list and set one binary column per mode; a trace can carry several (should) [H-error-analysis-19, B03-042, B03-061]. If an LLM helped define the modes, check that you apply each definition consistently across all traces (must) [B03-040]. Review any labels assigned by an LLM (must) [B03-041]. Adjust or split definitions that do not fit (may) [B03-044].
27. Use the tool the owner prefers: spreadsheet, review app, or script [H-error-analysis-20]. A spreadsheet row per trace is fine (may) [B03-023]; once traces carry tool calls and intermediate steps, prefer a custom review view (heuristic) [B10-002, B10-049]. See [build-review-interface.md](build-review-interface.md).
28. When measuring a fix, label every instance of the modes you are fixing or tracking, not only first failures; first-failure labels undercount late modes (should) [B03-049].

### 5. Compute prevalence

29. Prevalence per mode = traces with the mode / total traces. You can compare rates across dimensions (may) [B03-043]. Sort modes by prevalence, highest first [H-error-analysis-21].
30. Prevalence can help set priorities [B03-043]. Hamel starts with the most frequent mode [H-error-analysis-22]. Rare failures (under 1% of sessions) can still be high-impact (heuristic) [B10-057], and recurring rare errors make the agent feel unreliable (heuristic) [B01-024].

### 6. Decide per failure mode

31. Classify each mode: specification (requirement never stated: fix prompt, context or tools) vs generalization (stated and still failing: measure it) (should) [B01-033, B01-040]. Fix specification failures first (must) [B12-002]. Before any evaluator, check the 10 worst traces against the prompt; about half of early failures are specification errors (heuristic) [B12-004].
32. Requirement missing from the prompt: add the instruction; build an evaluator only if failure persists (should) [H-error-analysis-23, B05-001, B05-003]. Clarify first, then measure the persistence rate (heuristic) [B01-059].
33. Tool missing or misconfigured: add or fix the tool rather than evaluate (heuristic) [H-error-analysis-24, B05-004]. Wrong tool or bad arguments are often fixed in the tool's name, description or schema (heuristic) [B08-025].
34. Engineering bug in retrieval, parsing or integration: fix the code [H-error-analysis-25].
35. Fix clear problems first; consider an evaluator only for what persists (should) [H-error-analysis-26, B05-002, B12-003]. Evals target generalization failures, e.g. a stated price filter still missing from the SQL (should) [B05-005].
36. Ask: frequent enough? business impact? will the evaluator drive iteration? [H-error-analysis-27]. The book defines an automated metric per failure mode (should) [B05-060]; ADAPTATION: log each deferred mode and why [B05-060, H-error-analysis-27].
37. Reserve evaluators for failures you will iterate on; start with the highest-frequency, highest-impact mode [H-error-analysis-28]. One dedicated evaluator per mode (should) [B05-012]; about five to seven in production (heuristic) [B09-033].
38. Code checks for objective failures (parsing, regex, schema, structure) (should) [H-error-analysis-29, B05-013]. An LLM judge can assess failures that need interpretation beyond a code check (may) [B05-014]; see [write-judge-prompt.md](write-judge-prompt.md) and [validate-evaluator.md](validate-evaluator.md). Consider executing generated SQL on a test database (may) [B05-010].
39. Critical requirements may warrant a guardrail even after a prompt fix [H-error-analysis-30]. Guardrails: fast, very low false-positive rate (must) [B09-037]; cheap deterministic checks often work well (heuristic) [B09-039]; under 1% false positives on passing traces before deployment (must) [B09-041]; a predefined trigger response (must) [B09-046]. Never relax a non-negotiable safeguard such as an outgoing-email PII block (should) [B09-045]. Set safety and correctness thresholds before softer qualities (heuristic) [B09-044].

### 7. Iterate and stop

40. Expect 2-3 rounds (heuristic): merge indistinguishable modes, split mixed root causes, clarify definitions (should), re-label [H-error-analysis-31, B03-045, B03-046]. Re-reading the same data pays less each pass (heuristic) [B03-047]. Let the schema evolve (should) [B03-054]; rubrics must evolve as you see more data (must) [B04-001].
41. Stop when new traces stop revealing new failure kinds: roughly 100 reviewed with none new in the last 20 [H-error-analysis-32]. Fewer can suffice: 60 traces whose last 20 all fit known modes are likely saturated (heuristic) [B03-004].
42. Error analysis is never one-time: return with fresh data after fixes, launches or behavior shifts (should) [H-error-analysis-44, B03-048, B12-057]. Add every new failure mode or critical edge case to the golden set (must) [B09-013].

## Sampling when volume is high

43. You can combine sampling strategies (may) [H-error-analysis-33, B10-033]. Starting split 50% failure-driven, 30% uncertainty, 20% random (heuristic) [B10-034]. When failures are rare (e.g., under 5%), give random and uncertainty sampling more weight (heuristic) [B10-035]. When failures are common (e.g., above 20%), favor failure-driven sampling (heuristic) [B10-036].
44. Random: uniform over recent traces, the default [H-error-analysis-34]. Include a random slice in every analysis session (must) [B11-038]; it is the only unbiased quality estimate (should) [B10-037]. Alone it misses rare modes (heuristic) [B10-029].
45. Outlier: sort per-trace metrics and read the extremes [H-error-analysis-35, B11-007, B10-052]. Cut with IQR or top/bottom 1% (may) [B11-013, B11-014]. For a distribution with two peaks, one approach is to read traces from each peak separately (heuristic) [B11-009].
46. Failure-driven: prioritize flagged traces (guardrail hits, complaints) [H-error-analysis-36, B10-031]. Include thumbs-down, repeated rephrasing and channel switches (should) [B03-008]. Never rely on it alone (must) [B10-032].
47. Uncertainty: traces where judges disagree or are unsure [H-error-analysis-37, B10-027 (may)], including mixed per-criterion results, inconsistent reruns, code-vs-judge conflict (may) [B10-030]. The disagreement pool needs at least one rule-based evaluator (must) [B10-059]. These are the most informative to label (heuristic) [B10-064].
48. Stratified: Hamel samples within each dimension [H-error-analysis-38]. Grouping queries in a large log is one option for covering varied inputs (may) [B03-007]. Before concluding a metric drives failure, check the pattern within confounder strata (must) [B11-037].
49. To read a slice, filter it and read about 20 traces back to back (heuristic) [B11-012].

## Multi-step and multi-turn agents

50. At hundreds or thousands of traces, move from manual reading to a state-based method (should) [B08-030] with execution states mapped to tool calls (should) [B08-031]. A hotspot transition does not prove the prior state is the only cause (should) [B08-038].
51. For a multi-turn failure, first determine whether it is truly multi-turn (must) [B06-024]. Find failing sessions and inspect a few representative traces. Avoid building a separate evaluator for every turn (should) [B06-051].

## For text-to-SQL agents (ADAPTATION)

- Trace record: question, resolved metric/semantic-layer context, tables retrieved, every SQL attempt and retry, DB errors, result summary (row count, nulls, min/max), reported number, narrative, dialect, runtime, join count. ADAPTATION [B03-001, B03-022, B10-052].
- First failure by stage: question interpretation, metric definition, table/column choice, join, filter, grain/aggregation, time window, execution, result interpretation, reporting. Note the first stage that broke. ADAPTATION [B03-026, B08-031].
- Lenses only, never a starting taxonomy: join fan-out or double counting, dropped user filter, wrong grain, off-by-one date boundary, metric definition mismatch, silent NULL drops, wrong dialect function. ADAPTATION [B03-030, B03-024].
- Specification check: if the metric definition, fiscal calendar or a table caveat never reached the agent's context, fix the context or semantic layer, not an evaluator. Evaluate a stated filter still dropped. ADAPTATION [B01-033, B05-005, B08-038].
- Code checks can cover SQL parsing, execution on a test DB, plausible row counts and agreement with gold results. Each golden case declares its sort key and direction (or explicitly marks the result unordered), tie handling and numeric tolerance. Compare ordered rows in sequence under those rules. Only an unordered case uses a multiset comparison, preserving duplicate counts. Reserve the LLM judge for interpretation and narrative faithfulness. ADAPTATION [B05-010, B05-013, B09-039].
- Outlier sort keys: rows returned, runtime, join count, retry count. ADAPTATION [B11-007, B11-014].
- Strata: question type (lookup, trend, comparison, ratio, cohort), schema area, difficulty, scenario clarity (exact, ambiguous, unanswerable). ADAPTATION [B03-007, B03-060].
- Intermittency: rerun a suspect question 3-5 times; the count is ours. ADAPTATION [B03-002].
- Mode A hand-off: data-agent-selfcheck runs no error analysis; it turns top-prevalence modes into pre-report checks (filters vs question, grain, row-count sanity), refreshed from each new taxonomy. ADAPTATION [B03-035, B03-052, B03-043].

## Anti-patterns

- Brainstorming failure categories before reading traces [H-error-analysis-39, B03-024, B03-035].
- Starting with predefined categories [B03-024, B03-052]. Hamel warns that a fixed list encourages confirmation bias [H-error-analysis-40].
- Skipping the owner in initial review, or letting the host agent open-code [H-error-analysis-41, B03-036, B11-032].
- Generic scores (hallucination, helpfulness, coherence) or vendor metrics as categories; Likert scales without a detailed rubric (should) [H-error-analysis-42, B03-052, B03-053].
- Building evaluators before fixing prompt gaps, missing tools and bugs [H-error-analysis-43, B05-001, B05-002, B12-003].
- Grouping while open coding (must) [B03-028].
- Reading only failure-flagged traces (must) [B10-032].
- Treating error analysis as one-time [H-error-analysis-44, B03-048].

## Go deeper

- Book: [ch3](../book/chapters/ch03-error-analysis.md), [ch4](../book/chapters/ch04-collaborative-evaluation.md), [ch5](../book/chapters/ch05-automated-evaluators.md), [ch6](../book/chapters/ch06-multi-turn.md), [ch8](../book/chapters/ch08-tool-use-agents.md), [ch9](../book/chapters/ch09-ci-cd.md), [ch10](../book/chapters/ch10-human-review-interfaces.md), [ch11](../book/chapters/ch11-trace-data-analysis.md), [ch12](../book/chapters/ch12-improving-agents.md), [glossary](../book/glossary.md)
- Siblings: [generate-synthetic-data.md](generate-synthetic-data.md), [build-review-interface.md](build-review-interface.md), [write-judge-prompt.md](write-judge-prompt.md), [validate-evaluator.md](validate-evaluator.md), [eval-audit.md](eval-audit.md)
