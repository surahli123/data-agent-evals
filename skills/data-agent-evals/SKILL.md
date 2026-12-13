---
name: data-agent-evals
description: >
  Offline eval-harness builder for data agents (analytics, BI, text-to-SQL). Use when the user
  wants to build, audit or improve evaluations for a data agent: collect or review traces, run
  error analysis (open and axial coding), build a failure taxonomy with prevalence, write code
  checks (SQL execution, result-set comparison), write a binary LLM judge, validate a judge
  (TPR/TNR on train/dev/test splits), report a bias-corrected pass rate with a confidence
  interval (Rogan-Gladen), build a transition failure heatmap, set up eval CI with a golden set,
  monitoring or guardrails, or choose and verify a fix. Python3 stdlib scripts, CSV/JSONL in.
  Do NOT use for a runtime self-check before the agent reports a number (use
  data-agent-selfcheck), or for writing, explaining or tuning SQL itself.
---

# Data agent evals (Mode B)

Build an offline eval harness for an analytics or text-to-SQL agent: traces → failure taxonomy → evaluators → validated, corrected rates → CI. Read only the reference the current step needs.

Strength words follow the source: **must / should / may / heuristic**; never state a step more strongly than its tag. Ids: `B<ch>-<seq>` = book rule, chapter `<ch>` in [book/](book/INDEX.md); `H-<skill>-<nn>` = Hamel evals-skills v0.2.0 directive; `W-nn`/`X-nn`/`V-nn` = Anthropic evals webinar, X thread and EvalOpt paper ([SOURCES.md](SOURCES.md)), ranked below book and Hamel, never above should. **ADAPTATION** = our data-agent extension, never stronger than the parent ids it cites.

## Stage router

| Stage | Read | When |
|---|---|---|
| Any | [eval-audit.md](references/eval-audit.md) | You inherit a data agent's evals, doubt its numbers, or find none |
| Analyze | [generate-synthetic-data.md](references/generate-synthetic-data.md) | No logged questions or traces, or whole question types missing |
| Analyze | [error-analysis.md](references/error-analysis.md) | Traces exist; you need a failure taxonomy and prevalence |
| Analyze | [build-review-interface.md](references/build-review-interface.md) | The owner will label more than a handful of traces and no tool shows SQL, result and answer together |
| Analyze | [trace-analysis.md](references/trace-analysis.md) | Taxonomy exists and traces number in the hundreds; distributions, clusters, outliers, next review batch |
| Measure | [tool-use-eval.md](references/tool-use-eval.md) | Multi-step tool calls; per-stage scoring, first failing state, transition heatmap, injection tests |
| Measure | [write-judge-prompt.md](references/write-judge-prompt.md) | A failure mode survives the prompt fix and needs interpretation code cannot do |
| Measure | [validate-evaluator.md](references/validate-evaluator.md) | Before any judge-derived rate is reported or used as a gate |
| Measure | [evaluate-rag.md](references/evaluate-rag.md) | The agent looks up schema cards, column docs or metric definitions before writing SQL |
| Measure | [multi-turn-eval.md](references/multi-turn-eval.md) | Users narrow, re-scope or correct over several turns |
| Improve | [improve.md](references/improve.md) | Per-mode rates exist, or a spec gap or deterministic defect is already clear; pick the cheapest fix, verify it, then cut cost |
| Improve | [eval-ci.md](references/eval-ci.md) | Golden set, deploy gate, model upgrade, monitoring, guardrails, judge drift |

## Quickstart: text-to-SQL agent

Run these in order. Do not skip ahead to judges. When importing records, use the [import checklist](references/eval-audit.md#import-checklist) before sampling, joining labels or comparing runs (ADAPTATION, heuristic).

1. **Collect traces.** Start near 100; stop on saturation, not on the count (heuristic) [B03-004, H-error-analysis-02]. Capture the complete trace (should) [B03-001, B03-022]: question, every SQL attempt with its DB error, result summary (row count, nulls, min/max), final answer, agent and model version. ADAPTATION [B03-022, B02-026]. Prefer real questions over synthetic (should) [B03-006]; with no traces, build them first (must) [B03-003] via [generate-synthetic-data.md](references/generate-synthetic-data.md). → [error-analysis.md §1](references/error-analysis.md)
2. **Open coding.** The owner or metric owner reads each trace and writes one short note on the first, most upstream failure (should) [B03-026, H-error-analysis-08]: what is wrong, not why (should) [B03-025, H-error-analysis-09]. Do not write the notes yourself; fetch traces and keep the table (should) [B03-036]. Do not group yet (must) [B03-028]. SQL lenses (dropped filter, join fan-out, wrong grain, date boundary) only when the owner is stuck, never as a starting list (may) [B03-030]. → [error-analysis.md §2](references/error-analysis.md)
3. **Axial coding.** Once at least 20 problematic traces are noted and new modes stop appearing (heuristic) [B03-031], cluster notes into named modes with one-line definitions; split look-alikes whose fixes differ (should) [B03-032, B03-033, H-error-analysis-14]. You may propose groups from the owner's notes (may) [B03-037]; never invent the taxonomy (must) [B03-035]; the owner edits it (should) [B03-038]. → [error-analysis.md §3](references/error-analysis.md)
4. **Prevalence.** Set one 0/1 column per mode per trace (should) [B03-042, H-error-analysis-19]; prevalence = traces with the mode / all traces, to decide where to focus (may) [B03-043, H-error-analysis-21]. For SQL pipelines, also record the first failing state (should) [B08-033] on `ParseRequest → SelectTables → GenerateSQL → ExecuteSQL → InterpretResult → Answer` (ADAPTATION) [B08-031] and run `transition_heatmap.py` (heuristic) [B08-034]. → [error-analysis.md §5](references/error-analysis.md); heatmap: [tool-use-eval.md](references/tool-use-eval.md)
5. **Fix specs, then code checks first.** If a metric definition, fiscal calendar or table caveat never reached the agent's context, fix the prompt (ADAPTATION: or the semantic layer) before building evaluators (must) [B12-002], (should) [B05-001]. For what persists, use code where the criterion is objective (should) [B05-013]: SQL parses; tables and columns exist; executes on a test DB (may) [B05-010]; result set equals the gold query's result under the case's declared rule: sort key and direction, tie handling, float tolerance; only cases declared unordered compare as multisets, duplicates kept (ADAPTATION) [B05-007, B05-010]; each user-stated condition is enforced, by a predicate or an authorized pre-filtered view (ADAPTATION) [B05-005, B05-060]. Spot-check each comparator on ~30 labeled pairs (ADAPTATION) [B05-013, H-validate-evaluator-02]. → [error-analysis.md §6](references/error-analysis.md)
6. **Binary judges for the rest.** For modes needing interpretation code cannot capture (may) [B05-014], e.g. question-to-metric mismatch, narrative faithfulness to the result set, missing caveat (ADAPTATION) [B05-012, B07-037]. One mode per judge (must) [B05-018]; PASS/FAIL definitions from the taxonomy (must) [B05-019]; include a clear PASS and a clear FAIL few-shot (must) [B05-020], taken from train, so do step 7's split first (should) [B05-023]; a consistent machine-readable verdict (should) [B05-021], e.g. JSON `reasoning` then `answer`; judge model distinct from the agent's (should) [B05-015]. → [write-judge-prompt.md](references/write-judge-prompt.md)
7. **Validate on splits.** Split labels into disjoint train/dev/test before design (should) [B05-023], about 10-20 / 40-45 / 40-45% (heuristic) [B05-026], dev and test each ideally 30-50 PASS and 30-50 FAIL (should) [B05-027]. Iterate on dev (should) [B05-030]; freeze (should) [B05-039], then compute TPR/TNR on test, unseen while iterating (must) [B05-025]. Report test TPR/TNR, never dev numbers (must) [B05-055]. Both below 0.7: fix the judge first (should) [B05-043]. → [validate-evaluator.md](references/validate-evaluator.md)
8. **Correct the rate.** Do not report the raw judge pass rate (should) [B05-040]. Rogan-Gladen: `theta = (p_obs + TNR - 1) / (TPR + TNR - 1)`, clipped to [0, 1] (must) [B05-042]; skip it when the denominator is near 0 (should) [B05-041], the script refuses below 0.05 [B05-045]. Attach a 95% bootstrap CI (should) [B05-044]; it resamples only the test pairs, so it is conditional on the scored batch and leaves out that batch's own sampling error. Score a uniform random sample of the stream; before gating the whole stream on the lower bound against your minimum (should) [B05-048], add the batch's sampling error (e.g. also resample the scored verdicts, which helps only when both verdicts occur in quantity) or report the evidence as insufficient (ADAPTATION). Run `success_rate.py`. → [validate-evaluator.md §8-9](references/validate-evaluator.md)
9. **CI golden set.** Start with about 20-50 items (heuristic) [B09-020] covering core question types, past wrong-number incidents, error-analysis edge cases and each table or tool path (should) [B09-010]. Item = question + gold SQL + expected result + pinned data snapshot (ADAPTATION) [B09-010, B09-016]. Store items apart from prompts and few-shots (must) [B09-018] with a per-commit overlap check (should) [B09-019]. Gate deploys on golden tests plus judge evals (must) [B09-002]; read green as a smoke test, not accuracy (should) [B09-005]. Add every newly confirmed mode (must) [B09-013]. → [eval-ci.md](references/eval-ci.md)

## Scripts

Python3 stdlib only; CSV/JSONL in, Markdown/JSON out. Run from this folder. Flags below match the scripts; where a reference example differs, use these.

| Script | Purpose | CLI |
|---|---|---|
| `sample_traces.py` | Review batch blending failure / uncertainty / random; 50/30/20 default is a starting point (heuristic) [B10-034]. Use JSON strings for high-precision IDs with or without `--id-field` to preserve their digits. | `python3 scripts/sample_traces.py --traces traces.jsonl -n 50 --seed 0 --mix 0.5,0.3,0.2 --fail-field failed --score-field score` |
| `kappa.py` | Cohen's kappa per criterion between two human raters; never judge vs gold (must) [B04-033] | `python3 scripts/kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion` |
| `success_rate.py` | Rogan-Gladen corrected rate + bootstrap CI; exit 2 when the correction is unusable | `python3 scripts/success_rate.py --test test.csv --unlabeled prod.csv` |
| `transition_heatmap.py` | Last-success x first-failure state counts plus top hotspots | `python3 scripts/transition_heatmap.py --traces failed.jsonl --states ParseRequest,SelectTables,GenerateSQL,ExecuteSQL,InterpretResult,Answer` |
| `compare_runs.py` | Paired bootstrap of model B minus model A over shared tasks and their trials, per category, with cost and latency; needs `success_rate.py` beside it; for model swaps (should) [W-20, W-21] | `python3 scripts/compare_runs.py --runs runs.csv --a model_a --b model_b` |
| `ngram_overlap.py` | Flags runs of N+ words shared with a source text; exit 1 on any run | `python3 scripts/ngram_overlap.py --source source.txt -n 12 out/` |

Inputs: `test.csv` = columns `human,judge` on the frozen judge's test split; `prod.csv` = column `judge`; heatmap input is one line per trace, or several lines sharing a `trace_id` ordered by `step` or `ts`; lines carry `from_state` and `in_state` (`START` when the first state fails, ADAPTATION [B08-034]). Tests: `python3 -m unittest discover -s tests`.

## Ground rules

1. No evaluator, judge or dashboard before error analysis on real traces (should) [B01-037, H-eval-audit-29].
2. A person with application context labels; you fetch, tabulate and propose (must) [B05-038], (should) [B03-036]. An LLM never creates the taxonomy (must) [B03-035].
3. Fix specification failures first, before building evaluators (must) [B12-002].
4. Use code where the criterion is objective (should) [B05-013]. Prefer grading SQL correctness on executed result sets over SQL text or a judge (ADAPTATION, may) [B05-010, B02-035, B02-036].
5. Score the path, not just the answer: four tool-call stages and the first failing state (should) [B08-005, B08-006, B08-033].
6. Report a judge's test-set TPR/TNR (must) [B05-055, B05-059] and a corrected rate with CI, never the raw pass rate (should) [B05-040, B05-044].
7. Every review or analysis session includes a random slice (must) [B11-038]; never failure-driven sampling alone (must) [B10-032]; a cluster or chart is a pointer to traces, not a failure mode (must) [B11-003].
8. Run evals at temperature 0 or multi-sample with a CI (must) [B02-005]; pin exact agent and judge model versions (must) [B09-027, B09-048].

## Book layer and conflicts

- [book/INDEX.md](book/INDEX.md): read Core Frameworks first, then the chapter for your step. Also [cheatsheet](book/cheatsheet.md), [patterns](book/patterns.md), [glossary](book/glossary.md). Each chapter ends with a data-agent lens (ADAPTATION).
- Where Hamel and the book differ, the book wins; references mark these "book over Hamel"; rulings in [CONFLICTS.md](CONFLICTS.md). Positions to keep: about 20+ problematic traces plus saturation is the heuristic signal to start grouping [B03-031] (not at 30-50 [H-error-analysis-13]); 30-50 PASS and 30-50 FAIL in each of dev and test [B05-027] (not combined [H-validate-evaluator-10]); TPR/TNR targets set by error cost, >90% only an example [B05-034]; bootstrap refuses `TPR + TNR - 1 < 0.05` [B05-045]; distinct judge model by default [B05-015].
- Runtime checks before reporting a number belong to the sibling skill `data-agent-selfcheck`. Here in Mode B, label any judge-derived rate without recorded test TPR/TNR as uncalibrated (ADAPTATION) [B05-040, B05-059].

## Attribution

Procedures adapt Hamel Husain's evals-skills v0.2.0 (MIT License, copyright 2026 Hamel Husain). Book content is distilled and paraphrased from Shreya Shankar and Hamel Husain, *Evals for AI Engineers* (O'Reilly); no book text or code is reproduced. ADAPTATION lines are ours and untested by the authors.
