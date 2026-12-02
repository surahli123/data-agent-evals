# Write a judge prompt (data agents)

Purpose: design one binary PASS/FAIL LLM-as-judge for one failure mode of a data agent that code cannot check.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers. Ids: `H-write-judge-prompt-NN` = Hamel directive; `B<ch>-<seq>` = book rule. Strength words (must / should / may / heuristic) follow the source. Where the sources differ, follow the rulings in [CONFLICTS](../CONFLICTS.md).

When to use in Mode B: after error analysis has produced a failure taxonomy and labeled traces, for each failure mode that survives a prompt fix and needs interpretation. Validating the finished judge (TPR/TNR, Rogan-Gladen) is a separate step: [validate-evaluator.md](validate-evaluator.md).

## Procedure

### A. Decide that a judge is the right tool

1. Write a judge only after error analysis has named the failure mode; take its definition from the taxonomy, and confirm the taxonomy reflects failures users actually hit (should). [H-write-judge-prompt-04] [B05-019, B05-060, B03-057]
2. Aim judges at Generalization failures: the instruction was clear and the agent still failed (should). [B05-005]
3. Fix Specification failures first. If the agent prompt never asked for the behavior, add the instruction; build an evaluator only if the failure persists (should). Heuristic: read your 10 worst traces before writing any evaluator; about half of early failures tend to be specification errors. [H-write-judge-prompt-30] [B05-001, B05-003, B12-003, B12-004]
4. For a critical requirement, a judge may still serve as a regression guard after the prompt fix (Hamel). The book calls an evaluator for a prompt-fixed failure wasted effort (should) and covers regressions by keeping past critical failures in the CI golden set (should); prefer the golden-set case, and add a judge only when code cannot check it. [H-write-judge-prompt-31] [B05-002, B09-010]
5. Use a judge when the failure needs interpretation (tone, faithfulness, relevance, completeness); use code when the definition is objective and rule-checkable (regex, schema, SQL parse, execution). The book does not say "only": it may pair a code variant and a judge on one failure mode. [H-write-judge-prompt-01] [B05-013, B05-014, B05-060, B07-038]
6. Exhaust code options before reaching for a judge (Hamel); many failures that look subjective reduce to keyword, regex or API checks. The book prefers code where it applies because it is fast, cheap, deterministic and interpretable (heuristic). [H-write-judge-prompt-06] [B05-071]
7. For every significant failure mode, attempt one reference-based metric and one reference-free metric (should). A reference-free option for a subjective attribute: classify the attribute in its own judgment step, then compare the label with the known preference in code (may). [B05-006, B05-064]
8. Most runtime guardrails should avoid a judge call because users feel the delay (should) [B09-038]. Fast deterministic checks often work well here (heuristic) [B09-039].
9. Route judge validation and calibration to [validate-evaluator.md](validate-evaluator.md); this file covers writing the prompt. [H-write-judge-prompt-02]
10. Secure labels before writing. Hamel's floor is 20 PASS and 20 FAIL human-labeled traces [H-write-judge-prompt-05]. Split the labels into three disjoint sets before design (should) [B05-023]. A typical split uses about 10–20% for training and 40–45% each for dev and test (heuristic) [B05-026]. Aim for 30–50 PASS and 30–50 FAIL in each of dev and test (should) [B05-027]. One trusted domain expert can label efficiently (should) [B05-029].
11. Human inter-annotator agreement is a rough ceiling on judge accuracy (heuristic) [B04-024]. The authors use prompts to align an off-the-shelf judge because early projects often lack enough preference labels for fine-tuning (heuristic) [B05-062]. Budget for judge bias, inconsistency and inference cost (should) [B05-063]. Across traces, the judge estimates how common the failure is (heuristic) [B05-069].

### B. Write the four components

Name the task and criterion, define PASS and FAIL, and give labeled examples [H-write-judge-prompt-07, B05-018, B05-019, B05-020]. The fourth part specifies a consistent machine-readable format for the verdict (should) [B05-021].

12. **Task and criterion.** Give each failure mode its own judge with a binary verdict (should) [B05-012, B05-016]. Name a specific, observable criterion. A general quality question or a 1–5 score leaves that criterion unclear [H-write-judge-prompt-03, H-write-judge-prompt-08, B05-018 must, B02-045 heuristic].
13. **PASS/FAIL definitions.** PASS = the failure is absent; FAIL = the failure is present; wording comes from the error-analysis description (must). No partial credit. [H-write-judge-prompt-09] [B05-019, B05-016]
14. Sharpen the boundary: state explicit limits for vague terms; write "PASS if X, otherwise FAIL" rules for recurring tricky situations; for truly borderline cases, record the ambiguity and set a tiebreaker default verdict (should). [B04-040, B04-042, B04-044]
15. **Scale.** Start binary and add granularity only for a specific need (should). During early annotation, avoid Likert scales unless a detailed rubric backs them (should). If you use a finer scale such as 1-3 severity, give an example for every point (should). Never use a 1-5 rating to measure failure rates (should). Default way to capture severity: several binary judges. [H-write-judge-prompt-28] [B04-029, B03-053, B05-022, B07-016] [CONFLICTS](../CONFLICTS.md)
16. **Few-shot examples.** The prompt must show a clear PASS and a clear FAIL. Prefer examples labeled by a person with domain knowledge. [H-write-judge-prompt-10, H-write-judge-prompt-26] [B05-020, B05-051]
17. A borderline few-shot is optional under the [CONFLICTS](../CONFLICTS.md) ruling [H-write-judge-prompt-11, B05-065]. ADAPTATION: A training trace that split evaluators may illustrate a boundary the clear examples leave open [B10-064, B05-065]. If human annotators disagree on an edge case, use their resolution to illustrate the rubric (should) [B04-041].
18. Hamel draws few-shots from the training split [H-write-judge-prompt-12]. The book prefers human-labeled examples [B05-020] and illustrates a training pool of 10–20% (heuristic) [B05-026].
19. Exclude every prompt example from dev and test (must); doing otherwise is leakage. Keep golden examples stored apart from prompt artifacts and check overlap regularly (must). Do not look at the test set while developing the prompt (must). [H-write-judge-prompt-13, B05-024, B05-054, B09-018, B05-025]
20. Keep few-shots few: Hamel's typical count is 2-4; the book says performance often plateaus after about 1-8 and more can hurt accuracy or overflow context (heuristic). [H-write-judge-prompt-14] [B05-028]
21. **Structured output.** Return each verdict in a consistent machine-readable format (should) [B05-021]. A typical JSON response gives one or two sentences of `reasoning`, then an `answer` of PASS or FAIL. Hamel recommends enforcing the schema with the provider's structured-output feature or a library. If neither is available, spell out the JSON schema in the prompt [H-write-judge-prompt-15].
22. Hamel puts `reasoning` before `answer` so the judge explains its assessment before giving the verdict [H-write-judge-prompt-16].
23. Cite the decisive evidence, such as a phrase, clause or value (should) [H-write-judge-prompt-17]. [CONFLICTS](../CONFLICTS.md)
24. Write the few-shot critiques at exactly the length and evidence standard you want: the judge copies them. [H-write-judge-prompt-18]
25. A cascade proxy must supply its verdict and a confidence score for routing. Calibrate the threshold on held-out inputs by comparing the cheap and expensive judges' `answer` verdicts for each trace (should). [B12-044, B12-046]

### C. Choose the inputs

26. Pass only what the decision needs. Faithfulness: source context plus answer, checking that every claim is supported (should). Tool-call justification: the call plus the turn that preceded it (should). Output handling: judge only calls where the tool itself worked (heuristic). SQL correctness: prefer code (see the text-to-SQL section). [H-write-judge-prompt-19] [B07-037, B06-048, B08-069, B05-007, B05-010, B05-060]
27. For long inputs, pass only the relevant span, or judge chunk by chunk and aggregate (should); expect accuracy to drop as context grows (heuristic). [H-write-judge-prompt-20] [B08-048, B08-060]
28. Multi-turn agents: build a session-level judge first (one criterion: was the user's goal met?), then add turn-level judges only for specific failure modes (should). [B06-047, B06-048]

### D. Choose and pin the judge model

29. Start with the most capable model available (Hamel). The book's matching lever comes later: a stronger model is one remedy when alignment stalls (may). [H-write-judge-prompt-21] [B05-037]
30. Use a judge model distinct from the agent's by default (should) [B05-015]. If the host offers only the agent's model, document the departure and use a separate judging call [H-write-judge-prompt-22]. Validate every judge against held-out human labels and check for self-preference, verbosity and position bias (must) [B05-017, B05-059]. ADAPTATION. For example, if you have human-labeled failures from two generators, hide their names and compare how often the judge passes its own model's failures versus comparable failures from the other generator. [CONFLICTS](../CONFLICTS.md)
31. Pin the exact judge model version in CI and production; never a "latest" alias (must). [B09-048, B09-009, B09-030]
32. Optimize judge cost only after alignment is confirmed (Hamel). Whenever you swap the judge LLM, rerun the full validation (must). In production, run judges asynchronously on a small sample, about 1-5% of traffic (heuristic). [H-write-judge-prompt-23] [B09-050, B09-034]

### E. Iterate on dev

33. After each dev run, read the false passes and false fails, then clarify the wording or swap in better training examples (should). Dev traces that expose failure types missing from training may move into training as few-shot candidates (may). [B05-032, B05-033]
34. Iterate by hand before any automated optimizer such as DSPy; revise labels when the failure definition shifts (should). [B05-036]
35. At temperature > 0, repeat the judgment on a trace 3–5 times. If the verdict changes, clearer criteria or more examples may help (may) [B05-058].
36. If alignment stalls, try a stronger model, split the criterion into atomic one-judge checks, or add diverse edge-case training examples (may). [B05-037]
37. When sampling traces by disagreement, at least one evaluator must use rules. For SQL, a schema check can flag an invented column even when two judges agree the query looks plausible. [B10-059]

## For text-to-SQL agents (ADAPTATION)

- ADAPTATION: for SQL correctness, run the agent's SQL and the gold SQL on the same test snapshot. Each golden case declares its sort key and direction (or marks the result unordered), tie handling and numeric tolerance. Compare ordered rows in sequence under those rules. Only an explicitly unordered case uses a multiset comparison that preserves duplicates. A separate check can verify required constraints from the query and any authorized view definitions. [B05-010, B05-007, B05-060, B05-005, B05-013]
- ADAPTATION: reserve judges for interpretation-heavy modes, one judge each: (a) question-to-metric mismatch (wrong metric definition, grain, time window or population); (b) narrative faithfulness, where every number and claim in the answer must be supported by the executed result, with the result table as the "context"; (c) missing caveat (partial period, silently applied filter). [B05-012, B05-052, B07-037]
- For an ambiguous metric, give every grader of the clarification step the item's `expected_behavior`. For “typical order value,” a reply of “I'll use the mean” fails a `must ask` item because it chooses a definition without asking. The same reply passes that step for a `default allowed (state the definition)` item whose specified default is the mean. ADAPTATION (should) [B02-032, W-30].
- ADAPTATION: give the faithfulness judge the question, final answer, relevant SQL or definitions, and evidence from the executed result for **each claim**. Attach the key and matching row for a lookup, or the aggregate and its scope for a total. A row count and preview can orient the reader. If truncation hides evidence, supply it from the same result before judging. If the full result has no matching key, record that lookup outcome. If the missing evidence cannot be recovered, leave the trace unscored and record why. [B07-037, B08-048, H-write-judge-prompt-19]
- ADAPTATION: run the faithfulness judge only on traces whose query executed and returned the intended rows, so interpretation failures stay separate from execution failures. [B08-069, B08-022]
- ADAPTATION. In the JSON example from step 21, the short `reasoning` field can identify the SQL clause or result cell that supports the verdict [H-write-judge-prompt-17].
- ADAPTATION: if a boundary example would help, use a training trace where inclusive dates, NULL handling, distinct counts or partial periods affected the verdict. Explain how the rubric resolves that case. [B05-065, B04-042, B04-044]
- ADAPTATION: wrong number vs cosmetic issue = two binary judges by default; a 1-3 severity scale only with an example per point. [B04-029, B05-022]
- ADAPTATION. Pin the judge version [B09-048]. In Mode A (`data-agent-selfcheck`), the agent rereads its own trace at runtime. Record this departure from the distinct-model default in step 30. Check for self-preference against human labels and measure errors offline before estimating a rate from the self-check verdicts [B05-015, B05-017, B05-059].

Skeleton (ADAPTATION, our own wording; fill slots from your taxonomy and training split):

```
Check each statement in ANSWER against the evidence for that claim.
Inputs: QUESTION, SQL, ANSWER, and evidence per claim (keyed rows, aggregates or lookup outcomes from the executed result).
Before invoking this judge, supply any evidence omitted by a truncated preview.
PASS when the evidence supports every claim, including arithmetic and rounding at the stated precision.
FAIL when at least one claim contradicts or lacks support in the complete evidence for that claim.
Training examples: <clear PASS> <clear FAIL>. Optionally add a labeled boundary case.
Return JSON with `reasoning` first (1–2 sentences citing the decisive evidence) and `answer` second ("PASS" or "FAIL").
```

## Anti-patterns

- Vague criterion ("is this helpful?") instead of one observable failure mode from error analysis. [H-write-judge-prompt-24] [B05-018, B03-052]
- One judge scoring several dimensions at once (tone + correctness + next steps); split it. A session-level goal-met judge is fine: it has one criterion. [H-write-judge-prompt-25] [B05-052, B06-047]
- No few-shot examples. [H-write-judge-prompt-26] [B05-051]
- Dev or test traces used as few-shots. [H-write-judge-prompt-27] [B05-024, B05-054, B05-025]
- Using a Likert scale without a detailed rubric during early annotation [B03-053]. Using a finer judge scale without an example for each point [B05-022]. See the binary-scale ruling [H-write-judge-prompt-28] [CONFLICTS](../CONFLICTS.md).
- Trusting the judge before measuring TPR/TNR against human labels on a held-out test set (must); quoting dev accuracy as judge accuracy (must). Stop refining at a cost-set bar, e.g. >90% (heuristic). [H-write-judge-prompt-29] [B05-053, B05-059, B05-055, B05-034]
- A judge for a behavior the agent prompt never requested. [H-write-judge-prompt-30] [B05-001, B05-002]
- Reusing the agent's model when a distinct judge is available, leaving a necessary same-model departure undocumented, skipping its self-preference check against human labels, or using a floating "latest" judge alias. [B05-015, B05-017, B09-048]
- A disagreement pool made only of LLM judges. [B10-059]
- Judging SQL correctness with an LLM when execution and gold comparison are available. ADAPTATION [B05-007, B05-010]

## Go deeper

- [Ch 5: Implementing Automated Evaluators](../book/chapters/ch05-automated-evaluators.md): four-part prompt, splits, alignment loop, Rogan-Gladen.
- [Ch 4: Collaborative Evaluation](../book/chapters/ch04-collaborative-evaluation.md): rubric boundaries, decision rules, tiebreakers, IAA.
- [Ch 3: Error Analysis](../book/chapters/ch03-error-analysis.md): where failure modes and labels come from.
- [Ch 6: Multi-turn](../book/chapters/ch06-multi-turn.md): session-level vs turn-level judges.
- [Ch 7: RAG](../book/chapters/ch07-rag.md): faithfulness judge inputs.
- [Ch 8: Tool Use and Complex Agents](../book/chapters/ch08-tool-use-agents.md): four tool-call stages, output-handling judges.
- [Ch 9: CI/CD](../book/chapters/ch09-ci-cd.md): version pinning, guardrails, judge drift.
- [Ch 10: Human Review Interfaces](../book/chapters/ch10-human-review-interfaces.md): disagreement sampling.
- For judge TPR/TNR, the corrected production pass rate and its bootstrap interval, see [validate-evaluator.md](validate-evaluator.md).
- [error-analysis.md](error-analysis.md): build the taxonomy this judge targets.
- [Book glossary](../book/glossary.md) · [cheatsheet](../book/cheatsheet.md)
