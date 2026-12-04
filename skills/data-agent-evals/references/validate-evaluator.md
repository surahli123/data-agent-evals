# Validate an LLM judge

Measure the judge's held-out TPR and TNR against expert labels. Use those two rates to estimate the agent's production pass rate and failure rate for the criterion.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers.

Use this Mode B reference with [write-judge-prompt.md](write-judge-prompt.md). Split the labels before prompt design, validate the resulting judge before reporting its rate or using it as a gate, and revalidate on the triggers in Step 10. Strength tags follow the book. "(Hamel)" marks guidance specific to that source.

## Prerequisites

1. One failure mode for the judge to assess (must) [B05-018]. Prefer a binary Pass/Fail label (should) [B05-016, B04-029, H-validate-evaluator-03].
2. Collect binary human labels for this failure mode. Hamel suggests about 100 traces [H-validate-evaluator-03]. The book gives 50–100 as an example of a small golden set (heuristic) [B02-039]. Step 3 sets the per-split targets.
3. Use a judge model distinct from the agent's (should) [B05-015]. **ADAPTATION.** If only the agent's model is available, record the departure and use Step 4's human-label comparison to check for self-preference.

## Procedure

### Step 1: Decide whether this evaluator needs calibration

1. Calibrate every LLM judge against human labels before trusting its output; tuning the prompt is not evidence of trust (must) [H-validate-evaluator-01, B05-053, B05-059].
2. A judge may handle a familiar criterion such as sentiment polarity without prompt tuning (heuristic) [B05-066]. Check its verdicts against held-out human labels before relying on a judge-estimated rate (must) [B05-059].
3. Skip this procedure for deterministic code evaluators and cover them with unit tests (Hamel) [H-validate-evaluator-02, B05-071]. For SQL result comparators, see the ADAPTATION below: they still get a small labeled spot-check.

### Step 2: Collect gold labels

4. Involve a domain expert in labeling (should) [B03-055]. Keep labeling with people who know the application (must) [H-validate-evaluator-05, B05-038].
5. On a team, avoid choosing yourself or your manager as the expert just for convenience (should) [B04-007]. A solo developer fills that role by default [B04-007]. If leadership labels, make sure its judgments reflect users’ needs (must) [B04-006].
6. Use one trusted expert when one exists, the criteria fit that person's expertise, and the volume fits one person (should) [H-validate-evaluator-39, B04-003, B05-029]. Use several annotators for a domain too broad for one person, contested criteria, or when rigor must be demonstrable (should) [B04-008].
7. For a team, aim for 20–50 shared traces with some borderline cases (should) [B04-015, H-validate-evaluator-40]. Have people label independently and measure agreement for each criterion before discussing disagreements (must) [B04-016, B04-011]. Choose the statistic according to the human labels available for that criterion.

   - When two people independently label every trace Pass or Fail, use Cohen's kappa (should) [B04-032]. From the skill folder, run `python3 scripts/kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion`.
   - When three or more people each label the entire set, use Fleiss' kappa (should) [B04-027].
   - When some labels are missing, use Krippendorff's alpha (should) [B04-030].

   Refine the rubric on the disputed traces. When using kappa, aim for at least 0.6 before treating those labels as judge-validation data (should) [B04-018, B04-022].
8. Aim for enough human Passes and Fails to measure each judge class rate, even if this means oversampling a rare class for validation (should) [H-validate-evaluator-04, B05-027]. Use production verdicts to estimate prevalence in Step 8.
9. Plan for about 100 labels (50 Pass, 50 Fail) as a floor; below 60 the intervals get wide (Hamel) [H-validate-evaluator-38]. Label more test data whenever the Step 9 interval is too wide for the decision at stake (should) [B05-067].
10. If labeling cost blocks you, you may choose which traces to label by an informed selection method instead of uniformly (may) [B05-068].

### Step 3: Split the labels

11. Assign each labeled trace to exactly one of training, dev and test before selecting examples or drafting the prompt (should) [H-validate-evaluator-06, B05-023]. Record these assignments in the split manifest.
12. Training, about 10-20%: the few-shot candidate pool used in the prompt (heuristic) [H-validate-evaluator-07, B05-026]. Include a clear Pass and a clear Fail (must) [B05-020]. Prefer human-labeled training examples. Keep dev and held-out test traces out of the prompt (must) [B05-024, B05-025]. A borderline example can help illustrate a subtle criterion (heuristic) [B05-065]. Keep demonstrations few: gains often plateau around 1-8 examples and more can hurt (heuristic) [B05-028].
13. Dev typically takes about 40–45% of the labels (heuristic) [B05-026]. Score it after each prompt edit (should) [B05-030]. Keep dev examples out of the prompt (must) [H-validate-evaluator-08, B05-024].
14. Test, about 40–45%: keep it out of prompt development (must) [H-validate-evaluator-09, B05-025]. Freeze the prompt before measuring on test (should) [B05-039].
15. Aim for 30–50 human Pass labels and 30–50 human Fail labels in dev, then the same class counts in test (should) [B05-027, H-validate-evaluator-10]. Treat Hamel's ~100-label total as a starting point and report CI width so the user sees when to label more [B05-067]. For the book over Hamel ruling, see [CONFLICTS](../CONFLICTS.md).
16. Split stratified on the label with a fixed seed: carve test (~40%) out of each class first, then split the rest into training and dev (Hamel) [H-validate-evaluator-11]. Use python3 stdlib (shuffle each class, slice).
17. Write the split to a manifest (trace ID, split, label) and check before every run that no training-split trace used as a few-shot also appears in dev or test (must) [H-validate-evaluator-43, B05-054]. Store gold examples apart from all prompt files (must) [B09-018].

### Step 4: Run on dev and measure

18. Run the judge on every dev example and compare with the human label (should) [H-validate-evaluator-12, B05-030].
19. Run at temperature 0, or run several samples and report intervals (must) [B02-005].
20. Pass is positive. For each criterion, count TP and FN among human Passes, and TN and FP among human Fails. Report these four counts along with judge TPR = TP/(TP + FN) and judge TNR = TN/(TN + FP) [H-validate-evaluator-13, H-validate-evaluator-14, B05-031, B04-033].
21. Report dev TPR and TNR to guide prompt iteration (should) [H-validate-evaluator-15, B05-031]. Use dev rates only for that purpose. Step 8 takes the frozen judge's TPR and TNR measured on the held-out test split (must) [B05-025, B05-055]. Precision and recall may accompany the dev rates [B04-033]. For agreement between human annotators, use a chance-adjusted statistic (must) [B04-020].
22. Treat comparison with gold labels as classification. Never use kappa to score the judge against human gold (must) [H-validate-evaluator-16, B04-033].
23. At temperature > 0, run the judge 3–5 times on the same trace. If its verdict changes, the rubric may need clearer criteria or more examples (may) [B05-058].
24. Check validation results for position, verbosity and self-preference bias (must) [B05-017]. ADAPTATION [B05-017, B05-015]: compare TPR/TNR by answer length and reverse the order in pairwise evaluations. To check self-preference, compare false Pass rates for the judge model's own answers and independently written answers to matched questions, using human gold labels for both groups.

### Step 5: Inspect disagreements

25. Read every disagreement (should) [H-validate-evaluator-17, B05-032].
26. False Pass (judge Pass, human Fail): the judge is too lenient; tighten the Fail definition or add edge-case examples. False Fail (judge Fail, human Pass): the judge is too strict; clarify the Pass definition or change examples (should) [H-validate-evaluator-18, B04-066, B05-032].
27. For each disagreement pick one fix: reword the prompt, swap or add training-split few-shots, write an explicit decision rule for the edge case, or split the criterion into sub-checks [H-validate-evaluator-19, B05-032 (should), B04-042 (should), B04-043 (may), B05-037 (may)].
28. When dev errors expose a failure type the training pool lacks, you may move representative dev traces into training and use them as few-shot candidates next round; they then leave dev for good (may) [B05-033, B05-024].

### Step 6: Iterate and decide when to stop

29. Revise and rerun on the same dev set until TPR and TNR stabilize (should) [H-validate-evaluator-20, B05-030]. Iterate by hand before trying automated prompt optimizers such as DSPy (should) [B05-036].
    - Before each edit, list the dev traces it is meant to fix and the correct verdicts it has to preserve. If a preserved verdict turns wrong, do not keep the edit. Log the edit, both lists and the result, and keep the row when you undo the edit (may) [V-11, V-12].
    - ADAPTATION. After each edit, read the judge's `reasoning` on the targeted dev traces before you keep or drop the idea. Stated reasoning is a clue to how the judge decided, not proof (may) [V-09, V-10].
      - The new distinction does not appear: reword it and rerun. The idea is still untested.
      - It appears, but the verdict ignores it: make the PASS/FAIL rule use it.
      - It appears and drives the verdict, but TPR and TNR do not improve: use the traces that got better and worse to refine the idea or drop it.
30. Set the dev TNR target from the cost of passing a bad answer and the dev TPR target from the cost of rejecting a good answer. The book illustrates this choice with >90% for both (heuristic) [B05-034, H-validate-evaluator-21, H-validate-evaluator-22]. Use a combined score such as F1 only when relative error costs are well defined (heuristic) [B05-035].
31. When both class rates are below 0.7, improve the judge before interpreting its corrected production pass rate (should) [B05-043]. The project requires TPR ≥ 0.85 and TNR ≥ 0.85 only for acceptance of the frozen SMA_v3 judge on its held-out split. See [CONFLICTS](../CONFLICTS.md).
32. When setting targets, treat human inter-annotator agreement as a rough ceiling on judge accuracy (heuristic) [B04-024].
33. If alignment stalls (each option is a may [B05-037]):
    - Both metrics low: try a more capable judge model [H-validate-evaluator-23].
    - One metric low: study the disagreements behind that metric only (Hamel) [H-validate-evaluator-24].
    - Both plateau below target: decompose the criterion into atomic checks, one judge each [H-validate-evaluator-25, B05-052].
    - Wrong on specific input types: add targeted, diverse training-split examples [H-validate-evaluator-26].
    - Labels look inconsistent: re-examine the labels and refine the rubric (must evolve) [H-validate-evaluator-27, B04-001]; relabel a 10-15 trace anchor set to detect annotator drift (should) [B04-053].

### Step 7: Freeze, then measure on test

34. Freeze the prompt and its few-shots before scoring the held-out test traces (should) [B05-039]. Record the pinned model ID (must) [B09-030] and the judge's test TPR and TNR [H-validate-evaluator-28].
35. If a test result influenced an edit or a choice between versions, treat that set as development data. Freeze the chosen judge (should) [B05-039]. Take the final measurement on a fresh holdout that played no part in version selection (must) [B05-025, H-validate-evaluator-29].
36. Report held-out TPR and TNR as the judge's measured performance (must) [H-validate-evaluator-44, B05-055].

### Step 8: Estimate the production pass rate and failure rate

37. For a population estimate, use verdicts for the full production stream or a uniform random sample of it (should) [B10-037]. Estimate how often this criterion fails (heuristic) [B05-069]. Correct the raw share of judge Passes using the judge's held-out TPR and TNR (should) [H-validate-evaluator-30, H-validate-evaluator-45, B05-040, B09-035].
38. The Rogan-Gladen estimate of the **production pass rate** is `theta_hat = (p_obs + TNR - 1) / (TPR + TNR - 1)`. Here `p_obs` is the share of unlabeled production traces the judge passed. With `TPR = 0.92`, `TNR = 0.88` and `p_obs = 0.80`, the corrected pass rate is 0.85. The **failure rate** for this criterion is `1 - theta_hat`, or 0.15 [H-validate-evaluator-31, B05-040, B05-042].
39. Clip theta_hat to [0, 1], and clip each bootstrap replicate too (must) [H-validate-evaluator-32, B05-042].
40. The estimate is unstable when its divisor approaches zero [H-validate-evaluator-33, B05-041]. The script refuses the original estimate when `TPR + TNR - 1 < 0.05`, following the book's reference implementation [B05-045].

### Step 9: Attach a confidence interval and decide

41. Report a 95% bootstrap CI (should) [H-validate-evaluator-34, B05-044, B09-035]. Only the labeled test pairs are resampled. Each draw uses the original test-set size and samples with replacement. Recalculate TPR/TNR and the clipped pass-rate estimate for each draw. The scored production batch and its `p_obs` stay fixed, so the interval is conditional on that batch. Sort the retained estimates. Use percentile 2.5 for `L` and percentile 97.5 for `U`. The pass rate interval is `[L, U]` and the failure rate interval is `[1 - U, 1 - L]`. For a decision about the stream, follow item 45.
42. The script attempts 20,000 bootstrap resamples by default. It discards draws missing either human class or with `TPR* + TNR* - 1 < 0.05` and reports an error if all draws are discarded [B05-045].
43. From the skill folder, run `python3 scripts/success_rate.py --test test.csv --unlabeled prod.csv`. Supply the frozen judge's held-out `human,judge` pairs in `test.csv` and its production `judge` verdicts in `prod.csv`. This is Mode B's stdlib alternative to `judgy` [H-validate-evaluator-35].
44. A denominator close to zero amplifies fluctuations. The divisor is `TPR + TNR - 1`. Only when `TNR = 1` does it simplify to `TPR`, so the unclipped estimate in that case is `p_obs / TPR`. If that interval is too wide, investigate false Fails or label more held-out traces (heuristic) [B05-047, H-validate-evaluator-41].
45. If the scored batch is a small random sample of a larger production stream, the conditional interval understates uncertainty about the stream. A larger random sample reduces the batch's sampling error. **ADAPTATION.** Before comparing the lower bound with the stream's minimum acceptable pass rate, use an interval that includes both production sampling error and judge calibration uncertainty, or report insufficient evidence for that gate (should) [B05-048]. If the stream bound falls short and a bad release would be costly, label more test traces or improve the judge before shipping (should) [H-validate-evaluator-46, B05-048, B05-067].

### Step 10: Keep the judge valid

46. Pin exact dated model IDs for the judge and the agent, never aliases, in CI and production (must) [H-validate-evaluator-36, B09-009, B09-030, B09-048].
47. Re-validate after any judge prompt change or when production intervals widen unexpectedly [H-validate-evaluator-37]; rerun the full validation whenever the judge model is swapped (must) [B09-050].
48. Re-check on a cadence (e.g., weekly to every few weeks): label a few fresh production traces, recompute TPR/TNR and CI width, realign if needed (should) [B05-056, B09-049, B05-061].
49. Recalibrate when the team's definition of correct moves (heuristic) [B09-051]. If metrics shift with no change on your side, rerun the golden set on the pinned version to test for provider drift (heuristic) [B09-029].
50. When new failure modes appear in production, you may add examples to all three splits, test included; this starts a new frozen version (may) [B05-057].
51. Keep humans labeling a random sample of production traces, not only judge-flagged ones; revise or replace the judge if humans keep overturning its Passes (should) [B10-001, B09-058, B10-046].
52. Keep the gold set and rubric docs after the judge ships (must) [B04-050].

## For text-to-SQL agents (ADAPTATION)

- ADAPTATION [B05-007, B05-010, B05-013, B05-060, B05-071, H-validate-evaluator-02]: check SQL parsing, execution and required filters or grain in code. Compare the agent's SQL output with gold on the same snapshot. Read the sort key and direction, tie handling and numeric tolerance from each golden case. Check the declared order. Only cases explicitly declared unordered use a multiset comparison, preserving duplicate rows. Spot-check each comparator's TPR/TNR on ~30 human-labeled pairs, including ties, duplicate rows and rounding near the tolerance.
- ADAPTATION [B05-053, B05-066]: calibrate the judge for decisions that require interpretation, such as a metric definition, a join grain or whether a narrative matches the returned numbers. For each ambiguous item, every grader reads its `expected_behavior` field. On “typical order value,” answering “I used the median” fails `must ask`, which calls for clarifying the metric first. The same answer meets the clarification criterion under `default allowed (state the definition)` when the item names the median as its default.
- ADAPTATION [B05-038, B04-003]: the labeler is the analyst who owns the metric definitions and schema, not a generalist or an LLM.
- ADAPTATION [B05-027, B05-067]: if known failures are scarce, include more human-labeled Fails in the validation splits. Keep these targeted examples separate from the production verdicts used for prevalence. Report the interval width.
- ADAPTATION [B07-037, B08-048]: give the faithfulness judge the question, SQL, relevant schema and answer. Pair each claim with its row key and result values or the aggregate that supports it. If the preview omits relevant evidence, supply it from the recorded result before scoring.
- ADAPTATION [B05-025, B05-039, B05-054, B05-058, B05-017, B09-030]: keep the split manifest, few-shot overlap check, agent and judge model IDs, prompt hash, and results of stochasticity and self-preference checks. Record which versions each split helped select. The final test record must identify a holdout unused for selection.
- ADAPTATION [B05-040, B05-043, B05-044, B05-045, B05-048]: report held-out judge TPR/TNR separately from the corrected production pass rate and failure rate with their batch-conditional 95% intervals. Flag a judge with both TPR and TNR below 0.7. The script refuses correction if its divisor is below 0.05. For a stream-wide release gate, include the batch's sampling error in the lower bound or report insufficient evidence, as in Step 9 (should) [B05-048].
- ADAPTATION [B09-051, B09-050, B05-056]: schema and semantic-layer (metric definition) changes are re-validation triggers too.
- ADAPTATION [B05-040, B05-059]: if held-out judge TPR/TNR are missing, mark the verdict summary `uncalibrated` in the Mode B report and withhold the corrected production rates.

## Anti-patterns

- Trusting a judge because its prompt looks right [H-validate-evaluator-01, B05-059].
- Judge alignment reported as raw accuracy alone [H-validate-evaluator-42]. For human annotators, percent agreement alone misses chance agreement [B04-020]. If each annotator labels 90% Pass, chance alone gives about 82% agreement [B04-068].
- Dev or test traces reused as few-shots, or CI cases reused as examples [H-validate-evaluator-43, B05-054, B12-007].
- Reporting dev TPR/TNR as held-out judge performance [H-validate-evaluator-44, B05-055].
- Reporting the share of raw judge Passes as the agent's production pass rate [H-validate-evaluator-45, B05-040].
- A corrected rate with no interval, or a ship call on the point estimate alone [H-validate-evaluator-46, B05-048, B09-035].
- Validating once and never again [B05-056, B05-061].

## Go deeper

- Book: [Ch 5 splits, Rogan-Gladen, bootstrap](../book/chapters/ch05-automated-evaluators.md) · [Ch 4 experts, Kappa](../book/chapters/ch04-collaborative-evaluation.md) · [Ch 9 pinning, judge drift](../book/chapters/ch09-ci-cd.md) · [Ch 10 ongoing review](../book/chapters/ch10-human-review-interfaces.md) · [Ch 8 SQL/tool agents](../book/chapters/ch08-tool-use-agents.md) · [glossary](../book/glossary.md) · [cheatsheet](../book/cheatsheet.md)
- Siblings: [write-judge-prompt.md](write-judge-prompt.md) · [error-analysis.md](error-analysis.md) · [build-review-interface.md](build-review-interface.md) · [eval-audit.md](eval-audit.md)
