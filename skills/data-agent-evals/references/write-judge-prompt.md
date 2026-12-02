# Write a judge prompt (data agents)

Purpose: design one binary PASS/FAIL LLM-as-judge for one failure mode of a data agent that code cannot check.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers. Ids: `H-write-judge-prompt-NN` = Hamel directive; `B<ch>-<seq>` = book rule. Strength words (must / should / may / heuristic) follow the source. Where they conflict, the book wins (logged in the project's CONFLICTS.md, outside this skill folder).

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
8. Do not use a judge for most runtime guardrails: its latency is visible to users. Use millisecond deterministic checks instead (should). [B09-038, B09-039]
9. Route judge validation and calibration to [validate-evaluator.md](validate-evaluator.md); this file covers writing the prompt. [H-write-judge-prompt-02]
10. Secure labels before writing. Hamel's floor is 20 PASS and 20 FAIL human-labeled traces; the book asks more: split into three disjoint sets before design (must), about 10-20% train and 40-45% each dev and test (heuristic), with dev and test each holding ideally 30-50 PASS and 30-50 FAIL (should). One trusted domain expert labeling is the efficient path (should). [H-write-judge-prompt-05] [B05-023, B05-026, B05-027, B05-029]
11. Set expectations before tuning: human inter-annotator agreement is a rough ceiling on judge accuracy (heuristic). Use an off-the-shelf LLM aligned by prompting, not a fine-tuned judge (should), and budget for its bias, inconsistency and inference cost (should). Treat the judge's job as estimating the failure mode's prevalence across traces, not only per-trace verdicts (heuristic). [B04-024, B05-062, B05-063, B05-069]

### B. Write the four components

Every judge prompt has four parts: task and criterion, PASS/FAIL definitions, few-shot examples, structured output. [H-write-judge-prompt-07] [B05-018, B05-019, B05-020, B05-021]

12. **Task and criterion.** One judge, one failure mode, one binary verdict. Name a specific, observable criterion; never "is this good?" or "rate it 1-5" (must). [H-write-judge-prompt-03] [H-write-judge-prompt-08] [B05-012, B05-016, B05-018, B02-045]
13. **PASS/FAIL definitions.** PASS = the failure is absent; FAIL = the failure is present; wording comes from the error-analysis description (must). No partial credit. [H-write-judge-prompt-09] [B05-019, B05-016]
14. Sharpen the boundary: state explicit limits for vague terms; write "PASS if X, otherwise FAIL" rules for recurring tricky situations; for truly borderline cases, record the ambiguity and set a tiebreaker default verdict (should). [B04-040, B04-042, B04-044]
15. **Scale.** Start binary and add granularity only for a specific need (should). Avoid Likert scales unless a detailed rubric backs them (should). If you use a finer scale such as 1-3 severity, give an example for every point (should). Never use a 1-5 rating to measure failure rates (should). Default way to capture severity: several binary judges. (book over Hamel: see CONFLICTS.md) [H-write-judge-prompt-28] [B04-029, B03-053, B05-022, B07-016]
16. **Few-shot examples.** Include labeled PASS and FAIL examples from human-labeled traces in the training split (must); never ship a judge without them (should). [H-write-judge-prompt-10] [H-write-judge-prompt-26] [B05-020, B05-051]
17. Include at least one clear PASS, one clear FAIL and one borderline example; Hamel rates borderline ones as most valuable. The book expects real criteria to need borderline few-shots (heuristic), treats traces where evaluators disagree as marking borderline cases (heuristic), and turns each edge case surfaced by a labeling disagreement into a concrete rubric example (should). [H-write-judge-prompt-11] [B05-065, B04-041, B10-064]
18. Draw examples only from the training split (10-20% of labels). [H-write-judge-prompt-12] [B05-020, B05-026]
19. Exclude every prompt example from dev and test (must); doing otherwise is leakage. Keep golden examples stored apart from prompt artifacts and check overlap regularly (must). Do not look at the test set while developing the prompt (must). [H-write-judge-prompt-13] [B05-024, B05-054, B09-018, B05-025]
20. Keep few-shots few: Hamel's typical count is 2-4; the book says performance often plateaus after about 1-8 and more can hurt accuracy or overflow context (heuristic). [H-write-judge-prompt-14] [B05-028]
21. **Structured output.** Enforce the schema with the provider's structured-output feature or a library; if neither exists, spell out the JSON schema in the prompt. Fields: `reasoning`, then `answer` (PASS or FAIL) (should). [H-write-judge-prompt-15] [B05-021]
22. Put `reasoning` before `answer` so the judge commits to an assessment before the verdict. [H-write-judge-prompt-16] [B05-021]
23. Keep `reasoning` to 1-2 sentences that quote the concrete evidence (the phrase, clause or value) behind the verdict (should). (book over Hamel: see CONFLICTS.md) [H-write-judge-prompt-17] [B05-021]
24. Write the few-shot critiques at exactly the length and evidence standard you want: the judge copies them. [H-write-judge-prompt-18]
25. If the judge acts as a cascade proxy, its output must carry a binary verdict plus a confidence score you can threshold (must). [B12-044]

### C. Choose the inputs

26. Pass only what the decision needs. Faithfulness: source context plus answer, checking that every claim is supported (should). Tool-call justification: the call plus the turn that preceded it (should). Output handling: judge only calls where the tool itself worked (heuristic). SQL correctness: prefer code (see the text-to-SQL section). [H-write-judge-prompt-19] [B07-037, B06-048, B08-069, B05-007, B05-010, B05-060]
27. For long inputs, pass only the relevant span, or judge chunk by chunk and aggregate (should); expect accuracy to drop as context grows (heuristic). [H-write-judge-prompt-20] [B08-048, B08-060]
28. Multi-turn agents: build a session-level judge first (one criterion: was the user's goal met?), then add turn-level judges only for specific failure modes (should). [B06-047, B06-048]

### D. Choose and pin the judge model

29. Start with the most capable model available (Hamel). The book's matching lever comes later: a stronger model is one remedy when alignment stalls (may). [H-write-judge-prompt-21] [B05-037]
30. Use a judge LLM separate from the agent's model, because a same-model judge inflates ratings (self-enhancement bias) (should). Design the prompt and its validation to control position, verbosity and self-enhancement bias (must). (book over Hamel: see CONFLICTS.md) [H-write-judge-prompt-22] [B05-015, B05-017]
31. Pin the exact judge model version in CI and production; never a "latest" alias (must). [B09-048, B09-009, B09-030]
32. Optimize judge cost only after alignment is confirmed (Hamel). Whenever you swap the judge LLM, rerun the full validation (must). In production, run judges asynchronously on a small sample, about 1-5% of traffic (heuristic). [H-write-judge-prompt-23] [B09-050, B09-034]

### E. Iterate on dev

33. After each dev run, read the false passes and false fails, then clarify the wording or swap in better training examples (should). Dev traces that expose failure types missing from training may move into training as few-shot candidates (may). [B05-032, B05-033]
34. Iterate by hand before any automated optimizer such as DSPy; revise labels when the failure definition shifts (should). [B05-036]
35. Run the judge 3-5 times on the same traces at temperature > 0; if a label flips, add rubric detail or examples (should). [B05-058]
36. If alignment stalls, try a stronger model, split the criterion into atomic one-judge checks, or add diverse edge-case training examples (may). [B05-037]
37. If you sample traces by evaluator disagreement, include at least one rule-based evaluator in the pool; similar-prompt judges fail together (must). [B10-059]

## For text-to-SQL agents (ADAPTATION)

- ADAPTATION: send SQL correctness to code first. Parse the SQL (sqlparse-style), execute it against a test DB, compare the AST and the result set with curated gold SQL, and check that every user-stated filter, cap and date range appears as a predicate. Hamel's "SQL correctness" judge row is the fallback, not the default. [B09-039, B05-010, B05-007, B05-060, B05-005, B05-013]
- ADAPTATION: reserve judges for interpretation-heavy modes, one judge each: (a) question-to-metric mismatch (wrong metric definition, grain, time window or population); (b) narrative faithfulness, where every number and claim in the answer must be supported by the executed result, with the result table as the "context"; (c) missing caveat (partial period, silently applied filter). [B05-012, B05-052, B07-037]
- ADAPTATION: judge inputs = user question + schema and column docs for the referenced tables only + metric definitions from the semantic layer + generated SQL + bounded result preview (row count plus first N rows) + final answer text. Never the whole warehouse schema. [B08-048, H-write-judge-prompt-19]
- ADAPTATION: run the faithfulness judge only on traces whose query executed and returned the intended rows, so interpretation failures stay separate from execution failures. [B08-069, B08-022]
- ADAPTATION: `reasoning` names the SQL clause or result cell it relies on, in 1-2 sentences. [B05-021]
- ADAPTATION: seed borderline few-shots from SQL edge cases: inclusive vs exclusive date bounds, NULL handling, COUNT vs COUNT DISTINCT, an incomplete current period. Write a tiebreaker for each. [B05-065, B04-042, B04-044]
- ADAPTATION: wrong number vs cosmetic issue = two binary judges by default; a 1-3 severity scale only with an example per point. [B04-029, B05-022]
- ADAPTATION: judge model differs from the agent's model and is pinned. When the agent judges itself at runtime (Mode A, `data-agent-selfcheck`), that is the same-model case; label such a self-judgment unvalidated, since Mode A has no TPR/TNR. [B05-015, B05-017, B09-048, B05-059]

Skeleton (ADAPTATION, our own wording; fill slots from your taxonomy and training split):

```
Role: you check one thing in an analytics agent's answer: is every number and claim backed by the query result?
PASS: each figure in ANSWER matches a value in RESULT, or is a correct arithmetic step from values in RESULT.
FAIL: any figure or claim in ANSWER is missing from, or contradicts, RESULT.
Tiebreaker: rounding within the precision shown in ANSWER -> PASS.
Examples: <clear PASS> <clear FAIL> <borderline + verdict>   (training split only)
Inputs: QUESTION, SQL, RESULT (row count + first N rows), ANSWER
Output JSON: {"reasoning": "<1-2 sentences naming the cell or clause>", "answer": "PASS" | "FAIL"}
```

## Anti-patterns

- Vague criterion ("is this helpful?") instead of one observable failure mode from error analysis. [H-write-judge-prompt-24] [B05-018, B03-052]
- One judge scoring several dimensions at once (tone + correctness + next steps); split it. A session-level goal-met judge is fine: it has one criterion. [H-write-judge-prompt-25] [B05-052, B06-047]
- No few-shot examples. [H-write-judge-prompt-26] [B05-051]
- Dev or test traces used as few-shots. [H-write-judge-prompt-27] [B05-024, B05-054, B05-025]
- An ordinal scale without a detailed rubric and an example per point. [H-write-judge-prompt-28] [B03-053, B05-022]
- Trusting the judge before measuring TPR/TNR against human labels on a held-out test set (must); quoting dev accuracy as judge accuracy (must). Stop refining at a cost-set bar, e.g. >90% (heuristic). [H-write-judge-prompt-29] [B05-053, B05-059, B05-055, B05-034]
- A judge for a behavior the agent prompt never requested. [H-write-judge-prompt-30] [B05-001, B05-002]
- Same model as judge and agent, or a floating "latest" judge alias. [B05-015, B09-048]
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
- [validate-evaluator.md](validate-evaluator.md): TPR/TNR, bias-corrected success rate, bootstrap CI.
- [error-analysis.md](error-analysis.md): build the taxonomy this judge targets.
- [Book glossary](../book/glossary.md) · [cheatsheet](../book/cheatsheet.md)
