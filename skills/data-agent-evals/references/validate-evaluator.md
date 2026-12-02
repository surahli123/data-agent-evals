# Validate an LLM judge

Purpose: prove that one LLM judge agrees with expert labels (TPR/TNR on held-out data), then turn its production verdicts into a corrected rate with a confidence interval.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers.

When to use (Mode B): after `write-judge-prompt.md` yields one binary judge for one failure mode, before any judge-derived rate is reported or gated, and on every Step 10 trigger. Strength tags follow the book; "(Hamel)" marks directives the book does not state.

## Prerequisites

1. One built judge prompt per failure mode, binary Pass/Fail output (must, one criterion; should, binary) [B05-018, B05-016, B04-029, H-validate-evaluator-03].
2. A human-labeled gold set for that failure mode: about 100 binary-labeled traces (Hamel), a 50-100 example golden set (should) [H-validate-evaluator-03, B02-039]; Step 3 sets the real target.
3. A judge model distinct from the model of the agent under test (should) [B05-015].

## Procedure

### Step 1: Decide whether this evaluator needs calibration

1. Calibrate every LLM judge against human labels before trusting its output; tuning the prompt is not evidence of trust (must) [H-validate-evaluator-01, B05-053, B05-059].
2. Exception (heuristic): an unaligned judge may be acceptable for a simple, widely familiar property such as sentiment polarity. Domain or product criteria always go through this procedure [B05-066].
3. Skip this procedure for deterministic code evaluators and cover them with unit tests (Hamel) [H-validate-evaluator-02, B05-071]. For SQL result comparators, see the ADAPTATION below: they still get a small labeled spot-check.

### Step 2: Collect gold labels

4. Get labels from a domain expert with application context; do not outsource to annotators or LLMs that lack it (must) [H-validate-evaluator-05, B05-038, B03-055].
5. Do not name yourself or your manager the expert by default (should). If leadership labels, confirm the labels reflect real user needs, not taste (must) [B04-007, B04-006].
6. Use one trusted expert when one exists, the criteria fit that person's expertise, and the volume fits one person (should) [H-validate-evaluator-39, B04-003, B05-029]. Use several annotators for a domain too broad for one person, contested criteria, or when rigor must be demonstrable (should) [B04-008].
7. With more than one annotator: have them label a shared set of 20-50 traces independently, including borderline cases, then resolve disagreements before labeling the rest [H-validate-evaluator-40, B04-015 (should), B04-016 (must)]. Compute Cohen's Kappa per criterion, never pooled (must), and iterate the rubric until Kappa reaches at least 0.6 for labels that will validate a judge (should) [B04-011, B04-018, B04-022].
8. Label so each class is well represented: aim for roughly equal Pass and Fail even if production prevalence is skewed; the correction in Step 8 restores prevalence (should) [H-validate-evaluator-04, B05-027].
9. Plan for about 100 labels (50 Pass, 50 Fail) as a floor; below 60 the intervals get wide (Hamel) [H-validate-evaluator-38]. Label more test data whenever the Step 9 interval is too wide for the decision at stake (should) [B05-067].
10. If labeling cost blocks you, you may choose which traces to label by an informed selection method instead of uniformly (may) [B05-068].

### Step 3: Split the labels

11. Split the gold set into three disjoint sets: training, dev, test (must) [H-validate-evaluator-06, B05-023].
12. Training, about 10-20%: the few-shot candidate pool used in the prompt (heuristic) [H-validate-evaluator-07, B05-026]. Draw the prompt's examples from it (must) [B05-020]. Prefer clear-cut Pass and Fail cases, but allow borderline cases when the real criterion is subtle (heuristic) [B05-065]. Keep demonstrations few: gains often plateau around 1-8 examples and more can hurt (heuristic) [B05-028].
13. Dev, about 40-45%: score it after every prompt edit (should) [B05-030]; never place a dev example in the prompt (must) [H-validate-evaluator-08, B05-024, B05-026].
14. Test, about 40-45%: do not look at it while developing; use it only after the prompt is frozen (must) [H-validate-evaluator-09, B05-025, B05-039].
15. Size target: dev and test should each hold enough of both classes, ideally 30-50 Pass and 30-50 Fail per split, so roughly 60-100 labels per split, not 30-50 per class across dev and test combined (should) [H-validate-evaluator-10, B05-027] (book over Hamel: see CONFLICTS.md). Treat Hamel's ~100-label total as a v0.1 starting point and report CI width so the user sees when to label more [B05-067].
16. Split stratified on the label with a fixed seed: carve test (~40%) out of each class first, then split the rest into training and dev (Hamel) [H-validate-evaluator-11]. Use python3 stdlib (shuffle each class, slice).
17. Write the split to a manifest (trace ID, split, label) and check before every run that no training-split trace used as a few-shot also appears in dev or test (must) [H-validate-evaluator-43, B05-054]. Store gold examples apart from all prompt files (must) [B09-018].

### Step 4: Run on dev and measure

18. Run the judge on every dev example and compare with the human label (should) [H-validate-evaluator-12, B05-030].
19. Run at temperature 0, or run several samples and report intervals (must) [B02-005].
20. Pass is the positive class. TPR = traces where both judge and human say Pass ÷ traces the human labeled Pass [H-validate-evaluator-13, B05-031]. TNR = traces where both say Fail ÷ traces the human labeled Fail [H-validate-evaluator-14, B05-031].
21. Report TPR and TNR as the alignment metrics rather than precision/recall, because they feed the correction in Step 8 (should); never report percent agreement or raw accuracy alone (must) [H-validate-evaluator-15, B05-031, B04-020]. Precision/recall may be shown alongside as a secondary view [B04-033].
22. Use Cohen's Kappa only between human annotators; never use it for judge versus gold labels (must) [H-validate-evaluator-16, B04-033, B04-032].
23. Check stochasticity: run the judge 3-5 times on the same traces at temperature > 0; any label that flips means the rubric needs more detail or examples (should) [B05-058].
24. Control for position, verbosity and self-enhancement bias in validation (must) [B05-017]. ADAPTATION [B05-017, B05-015]: compare TPR/TNR across output-length buckets; score pairwise judges in both orders; keep judge and agent models distinct.

### Step 5: Inspect disagreements

25. Read every disagreement (should) [H-validate-evaluator-17, B05-032].
26. False Pass (judge Pass, human Fail): the judge is too lenient; tighten the Fail definition or add edge-case examples. False Fail (judge Fail, human Pass): the judge is too strict; clarify the Pass definition or change examples (should) [H-validate-evaluator-18, B04-066, B05-032].
27. For each disagreement pick one fix: reword the prompt, swap or add training-split few-shots, write an explicit decision rule for the edge case, or split the criterion into sub-checks [H-validate-evaluator-19, B05-032 (should), B04-042 (should), B04-043 (may), B05-037 (may)].
28. When dev errors expose a failure type the training pool lacks, you may move representative dev traces into training and use them as few-shot candidates next round; they then leave dev for good (may) [B05-033, B05-024].

### Step 6: Iterate and decide when to stop

29. Revise and rerun on the same dev set until TPR and TNR stabilize (should) [H-validate-evaluator-20, B05-030]. Iterate by hand before trying automated prompt optimizers such as DSPy (should) [B05-036].
30. Set the TPR and TNR targets separately, by the cost of each error type; >90% for both is the usual example, not a fixed bar (heuristic) [H-validate-evaluator-21, B05-034]. Use a combined score such as F1 only when relative error costs are well defined (heuristic) [B05-035].
31. Treat TPR > 80% and TNR > 80% as the minimum acceptable (Hamel) [H-validate-evaluator-22]. Book bands: above 0.85 is high; if both are below 0.7, improve the judge before drawing conclusions (should) [B05-043].
32. When setting targets, treat human inter-annotator agreement as a rough ceiling on judge accuracy (heuristic) [B04-024].
33. If alignment stalls (each option is a may [B05-037]):
    - Both metrics low: try a more capable judge model [H-validate-evaluator-23].
    - One metric low: study the disagreements behind that metric only (Hamel) [H-validate-evaluator-24].
    - Both plateau below target: decompose the criterion into atomic checks, one judge each [H-validate-evaluator-25, B05-052].
    - Wrong on specific input types: add targeted, diverse training-split examples [H-validate-evaluator-26].
    - Labels look inconsistent: re-examine the labels and refine the rubric (must evolve) [H-validate-evaluator-27, B04-001]; relabel a 10-15 trace anchor set to detect annotator drift (should) [B04-053].

### Step 7: Freeze, then measure on test

34. Freeze the judge prompt, few-shots and pinned model ID before the test run (must) [B05-039]. Run the frozen version on the test set once and record final TPR and TNR [H-validate-evaluator-28].
35. Do not tune the prompt after seeing test results; go back to Step 5 with new dev data and produce a new frozen version (Hamel) [H-validate-evaluator-29].
36. Report test numbers, never dev numbers, as the judge's accuracy (must) [H-validate-evaluator-44, B05-055].

### Step 8: Correct the production rate

37. Treat a judge's job as estimating its failure mode's prevalence (heuristic) [B05-069]. Do not report the raw share of judge Passes on unlabeled traces as the true rate; correct it (should) [H-validate-evaluator-30, H-validate-evaluator-45, B05-040, B09-035].
38. Rogan-Gladen: `theta_hat = (p_obs + TNR - 1) / (TPR + TNR - 1)`, with TPR/TNR from the test set and `p_obs` = judge Passes ÷ unlabeled traces [H-validate-evaluator-31, B05-040]. Example: TPR 0.92, TNR 0.88, p_obs 0.80 gives 0.68 / 0.80 = 0.85 [H-validate-evaluator-31].
39. Clip theta_hat to [0, 1], and clip each bootstrap replicate too (must) [H-validate-evaluator-32, B05-042].
40. Do not apply the correction when TPR + TNR - 1 is near 0 (should) [H-validate-evaluator-33, B05-041]; refuse below 0.05, the cutoff the book's reference code uses [B05-045].

### Step 9: Attach a confidence interval and decide

41. Report a 95% bootstrap CI, never a bare point estimate (should) [H-validate-evaluator-34, B05-044, B09-035]: resample the test (human, judge) pairs with replacement (Hamel uses 2,000 resamples), keep `p_obs` fixed, recompute TPR*/TNR* and the corrected rate, take the 2.5th and 97.5th percentiles.
42. Follow the book's reference behavior for degenerate resamples (heuristic): skip a resample with no Pass or no Fail labels or with denominator below 0.05, and raise an error if none remain [B05-045].
43. `judgy` computes the same estimate and CI (Hamel) [H-validate-evaluator-35]; it needs pip, so stdlib-only Mode B uses its own code.
44. To narrow the interval, raise TPR first: the correction divides by it, so low TPR inflates the spread (heuristic) [H-validate-evaluator-41, B05-047].
45. Decide on the CI lower bound against a minimum acceptable rate, weighed by the cost of being wrong: if the bound is below the minimum and an error would be harmful, label more test data or improve the judge before shipping (should) [H-validate-evaluator-46, B05-048, B05-067].

### Step 10: Keep the judge valid

46. Pin exact dated model IDs for the judge and the agent, never aliases, in CI and production (must) [H-validate-evaluator-36, B09-009, B09-030, B09-048].
47. Re-validate after any judge prompt change or when production intervals widen unexpectedly [H-validate-evaluator-37]; rerun the full validation whenever the judge model is swapped (must) [B09-050].
48. Re-check on a cadence (e.g., weekly to every few weeks): label a few fresh production traces, recompute TPR/TNR and CI width, realign if needed (should) [B05-056, B09-049, B05-061].
49. Recalibrate when the team's definition of correct moves (heuristic) [B09-051]. If metrics shift with no change on your side, rerun the golden set on the pinned version to test for provider drift (heuristic) [B09-029].
50. When new failure modes appear in production, you may add examples to all three splits, test included; this starts a new frozen version (may) [B05-057].
51. Keep humans labeling a random sample of production traces, not only judge-flagged ones; revise or replace the judge if humans keep overturning its Passes (should) [B10-001, B09-058, B10-046].
52. Keep the gold set and rubric docs after the judge ships (must) [B04-050].

## For text-to-SQL agents (ADAPTATION)

- ADAPTATION [B05-013, B05-060, B05-071, H-validate-evaluator-02]: code evaluators first: SQL parses and executes, required filters/grain present (AST rules), result sets match under an order-insensitive, tolerance-aware comparator. Comparators false-fail on equivalent SQL (row order, float rounding, NULLs, extra columns), so spot-check each one's TPR/TNR on ~30 human-labeled pairs.
- ADAPTATION [B05-053, B05-066]: reserve full calibration for what code cannot decide: metric definition or join grain, narrative matching the returned numbers, a stated assumption on an ambiguous question.
- ADAPTATION [B05-038, B04-003]: the labeler is the analyst who owns the metric definitions and schema, not a generalist or an LLM.
- ADAPTATION [B05-027, B05-067]: SQL agents often pass at high rates, so oversample Fails (seed known-bad queries if needed); print CI width on every report.
- ADAPTATION [B08-048]: judge input = question, SQL, schema excerpt, bounded result sample; no full result dumps.
- ADAPTATION [B05-054, B09-030, B05-039, B05-058, B05-015]: harness artifacts: split manifest of frozen trace IDs per failure mode; few-shot leakage assertion; judge-version record (pinned model ID + prompt hash); test-run log that refuses a second test run of the same frozen version; 3-5x stochasticity run; judge-model-differs-from-agent check.
- ADAPTATION [B05-044, B05-045, B05-043, B05-048]: the report prints corrected accuracy with a 95% bootstrap CI, refuses correction when TPR + TNR - 1 < 0.05, flags both rates below 0.7, and compares the CI lower bound with a user-set minimum.
- ADAPTATION [B09-051, B09-050, B05-056]: schema and semantic-layer (metric definition) changes are re-validation triggers too.
- ADAPTATION [B05-040, B05-059] (Mode A link): the runtime self-check presents a judge-derived rate as accuracy only if that judge has a recorded test-set TPR/TNR; otherwise it labels the number uncalibrated.

## Anti-patterns

- Trusting a judge because its prompt looks right [H-validate-evaluator-01, B05-059].
- Percent agreement or raw accuracy as the alignment score; chance agreement is about 82% at a 90% Pass rate [H-validate-evaluator-42, B04-020, B04-068].
- Dev or test traces reused as few-shots, or CI cases reused as examples [H-validate-evaluator-43, B05-054, B12-007].
- Quoting dev-set TPR/TNR as the judge's accuracy [H-validate-evaluator-44, B05-055].
- Reporting the raw judge pass rate as the success rate [H-validate-evaluator-45, B05-040].
- A corrected rate with no interval, or a ship call on the point estimate [H-validate-evaluator-46, B05-048, B09-035].
- Validating once and never again [B05-056, B05-061].

## Go deeper

- Book: [Ch 5 splits, Rogan-Gladen, bootstrap](../book/chapters/ch05-automated-evaluators.md) · [Ch 4 experts, Kappa](../book/chapters/ch04-collaborative-evaluation.md) · [Ch 9 pinning, judge drift](../book/chapters/ch09-ci-cd.md) · [Ch 10 ongoing review](../book/chapters/ch10-human-review-interfaces.md) · [Ch 8 SQL/tool agents](../book/chapters/ch08-tool-use-agents.md) · [glossary](../book/glossary.md) · [cheatsheet](../book/cheatsheet.md)
- Siblings: [write-judge-prompt.md](write-judge-prompt.md) · [error-analysis.md](error-analysis.md) · [build-review-interface.md](build-review-interface.md) · [eval-audit.md](eval-audit.md)
