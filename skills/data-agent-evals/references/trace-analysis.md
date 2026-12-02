# Trace analysis (Mode B)

Aggregate analysis over a whole trace set: distributions, cross-tabs, outliers, clusters and semantic search, plus choosing which traces a human reads next. Every output of this module is a reading list or a hypothesis. A failure mode enters the taxonomy only after a person reads the traces behind it [B11-003, B11-015].

Strength words follow the book: **must**, **should**, **may**, **heuristic** (the authors' own habit, not a requirement). Ids: `B<ch>-<seq>` = book rule, `H-<skill>-<nn>` = Hamel evals-skills directive.

## When to use it in Mode B

- You already have an error-analysis taxonomy (see `error-analysis.md`) and several hundred or more traces, and you want to see patterns that one-at-a-time reading misses.
- Something "feels off" (a thumbs-down spike, a slow tail, a new agent version) but there is no sharp, testable claim yet. Explore before you confirm: no model fits or significance tests until a hypothesis is sharp (should) [B11-040, B11-001].
- You spotted one or two bad traces and need to know how common the pattern is and which segment it hits [B11-021].
- You must pick the next batch of traces for human review [B10-033].

Do not use it to replace error analysis or to name failure modes from charts alone (must) [B11-003, B11-036].

## Inputs

- `traces.jsonl`: one trace per line, with an id, the full trace, metadata (agent version, segment, timestamp) and any outcome signal (thumbs, guardrail hit, judge verdicts).
- A short note describing the application and what each field means.
- A small hand-labeled set, if one exists (needed for steps 6 and 8).

## Procedure

1. **Set up the working directory.** Put the traces file, the field description and, where relevant, the agent's code in one folder before asking an assistant for help (heuristic) [B11-028]. The assistant handles loading, plotting, clustering and searching (may) [B11-027]; you keep the analysis (should) [B11-035]. See "Using an AI coding assistant" below.

2. **Compute per-trace metrics.** Derive one row per trace with counts (turns, tool calls, tokens in and out), latency, sentiment, and context fields such as segment and hour of day. Then look at their distributions, their pairwise correlations and their breakdowns by metadata (should) [B11-007].

3. **Read the shape of each distribution.** Draw a histogram or box plot and call the shape unimodal, bimodal or long-tailed (heuristic) [B11-008]. If it has two humps, split the data at the modes and read each side on its own; two humps often mean two user populations or two failure modes mixed together (heuristic) [B11-009]. Start with the overall plot (for example a log-scaled y-axis), then redraw the same plot split by a segment (heuristic) [B11-041].

4. **Cross-tab metadata against the outcome.** When an outcome such as thumbs-down is logged, break its rate down by persona, agent version, time of day and session length; a segment with a raised failure rate becomes the next hypothesis (heuristic) [B11-010]. Early on, ask for many breakdowns in one pass and read traces only behind the one that looks wrong; expect most charts to show nothing (heuristic) [B11-030].

5. **Check pairs of metrics, then rule out confounders.** Plot pairs such as tool calls vs latency or tool calls vs thumbs-down rate, and dig in when they move together (may) [B11-011]. Before you say a metric drives failure, stratify by likely confounders (question complexity, user segment, time of day) and confirm the pattern inside each stratum (must) [B11-037] [H-error-analysis-38].

6. **Flag outliers to read.** Use either rule; the book ranks neither (may) [B11-013, B11-014]:
   - IQR fences: with Q1 and Q3 the 25th and 75th percentiles and IQR = Q3 - Q1, flag values below Q1 - 1.5 x IQR or above Q3 + 1.5 x IQR. Robust to the skew trace metrics usually have [B11-013].
   - Percentile cut: flag the bottom 1% and top 1%. Simpler, and gives a fixed reading load [B11-014].
   Outliers are traces to open, not failures [B11-003].

7. **Batch-read a slice.** Filter to one slice (thumbs-down, more than five turns, a specific tool call) and read about 20 traces in one sitting; patterns show up across a batch that single reads hide (heuristic) [B11-012].

8. **Cluster to surface hypotheses.** Cluster on metadata or embeddings, for example k-means (may) [B10-038, B10-039] [H-error-analysis-05].
   - Read a few representatives from each cluster and ask what the differences say about where the agent fails (should) [B11-004].
   - If clusters look alike or only echo categories you already knew, treat that as a signal: the embedding misses the variation you care about, or that variation is not the main axis (heuristic) [B11-005]. Re-cluster on another trace field, such as the final output instead of the input (may) [B11-006].
   - If an LLM extracts the features you cluster on, check its extraction against a small hand-labeled set before using it at scale (must) [B11-019]. Below 90% accuracy, treat the resulting clusters as unreliable and fall back to rule-based extraction or manual labels for the features that matter most (should) [B11-020].
   - One trace can sit in several clusters, so cluster counts are not a partition of the data (heuristic) [B10-068].

9. **Confirm before promoting a cluster to a failure mode.** Run this gate before acting on any cluster or distribution pattern (must) [B11-015] [H-eval-audit-20]:
   1. Read 20 traces from the candidate cluster closely (should) [B11-016].
   2. Write a testable criterion from what you saw, such as "the agent reads a neighborhood as a city" (should) [B11-017].
   3. Count how many of the read traces meet it. At roughly 70-80% or more, add it to the taxonomy; below that, the cluster is mixed, so split or re-examine it (heuristic) [B11-018].
   The cluster's label stays a hypothesis until this gate passes (must) [B11-036].

10. **Size a known failure mode.** To grow one or two bad traces into the affected population, semantic search is the authors' usual tool (heuristic) [B11-021] [B10-041].
    - Seed with a failing trace and read its ranked nearest neighbors (may) [B11-022], or embed a written description of the pattern when no clean example exists (may) [B11-023].
    - With a small labeled set for the mode, measure the search's precision and recall against it; if either is too low, move the similarity threshold or change the embedding model (should) [B11-024].
    - Embedding closeness is not your notion of closeness: neighbors can share topic words without sharing the narrow failure (should) [B11-025]. Embed LLM-extracted, application-specific features or a short per-trace summary instead of the raw trace; the LLM can propose the features from a few failure examples (heuristic) [B11-026]. The step 8 hand-label check applies to these features as well (ADAPTATION) [B11-019].
    - Report prevalence as traces with the mode divided by all traces (should) [B03-043]. If a judge labels the mode across unlabeled traces, correct its raw rate with its test-set TPR/TNR via `scripts/success_rate.py --test test.csv --unlabeled unlabeled.csv` rather than reporting the raw fraction (ADAPTATION) [B05-040, B03-043].

11. **Hold causal stories to a controlled change.** A causal explanation of a failure is a hypothesis (should) [B11-033]. Verify it by changing one variable (prompt, tool or parameter) and scoring a golden set before and after; if that mode's failure rate does not fall, reject the explanation (must) [B11-034].

12. **Select the next traces for human review.** Use `scripts/sample_traces.py --traces traces.jsonl -n 50 --mix 0.5,0.3,0.2`. The three pools:
    - **failure**: every trace with an automated failure marker (guardrail hit, thumbs-down) (should) [B10-031] [H-error-analysis-36].
    - **uncertain**: traces where evaluators disagree: mixed pass/fail across criteria, a judge that flips across repeated runs at temperature > 0, or a code check that conflicts with an LLM judge (may) [B10-030] [H-error-analysis-37]. The evaluator pool must include at least one rule-based check, because similar-prompt LLM judges fail together (must) [B10-059]. These traces are the most informative to label (heuristic) [B10-064].
    - **random**: uniform draws that include traces every automated check passed (must) [B10-058].
    Blend all three (should) [B10-033] [H-error-analysis-33]. Start at 50/30/20 failure/uncertain/random and retune to the known failure rate (heuristic) [B10-034]: when failures are rare (e.g., under 5%), shift weight to random and uncertain because flagged traces run out (heuristic) [B10-035]; when they are common (e.g., over 20%), shift weight to failure-driven because random draws mostly show working cases (heuristic) [B10-036]. Never run failure-driven alone (must) [B10-032]. Never drop the random slice: it is the only unbiased quality estimate (should) [B10-037]. Every analysis session, not only review sessions, carries a random sample, because clusters, outliers and search hits over-represent the unusual (must) [B11-038] [H-eval-audit-19].
    Review dozens to hundreds of traces per change, not a handful (should) [B10-056]. A mode in under 1% of sessions can still matter (heuristic) [B10-057].

## Thresholds

| Setting | Value | Strength | Ids |
|---|---|---|---|
| IQR fences | below Q1 - 1.5 x IQR or above Q3 + 1.5 x IQR | may | B11-013 |
| Percentile cut | bottom 1%, top 1% | may | B11-014 |
| Batch read of a slice | about 20 traces | heuristic | B11-012 |
| Confirmation read | 20 traces | should | B11-016 |
| Promote to failure mode | criterion holds in roughly 70-80% | heuristic | B11-018 |
| LLM feature extraction | below 90% accuracy on hand labels = unreliable | should (check itself: must) | B11-020, B11-019 |
| Review mix start | 50 / 30 / 20 failure / uncertain / random | heuristic | B10-034 |
| Rare / common failure regime | e.g. under 5% / over 20% | heuristic | B10-035, B10-036 |
| Direct in-context search | while traces fit the context (a few thousand short ones) | heuristic | B11-031 |

## Using an AI coding assistant

- Ask it to find, summarize, search and plot (should) [B11-035]. It may draft a classifier rubric or regex from a few failure examples, summarize a cluster you paste in, and search the traces for a described pattern (may) [B11-029].
- Let it search traces directly only while they fit its context budget, roughly a few thousand short traces; beyond that (tens of thousands, or long traces) use embedding search or an index (heuristic) [B11-031].
- Do not ask it why traces fail. Its answer reads as confident and can be wrong in ways that are hard to spot (should) [B11-032] [H-error-analysis-09].
- Treat everything it returns (plots, rubrics, search hits, summaries) as hypotheses to check against the traces (should) [B11-039].

## For text-to-SQL agents (ADAPTATION)

- Per-trace metrics: SQL attempts and retries, query latency, rows returned, schema-lookup calls, database error codes, dialect, tables touched, judge pass/fail. Run steps 3-6 on these (ADAPTATION) [B11-007, B11-010, B11-013].
- Cluster on the generated SQL or on SQL features (join type, grain, date filter, aggregation), not on the natural-language question, which tends to group by topic or table name (ADAPTATION) [B11-006, B11-025, B11-026].
- LLM-extracted labels such as "wrong join", "wrong date window" or "wrong grain" pass the step 8 hand-label check before clustering (ADAPTATION) [B11-019, B11-020]. The book's gate is accuracy; you may also run `scripts/kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion` (LLM vs hand label) to see which feature drags agreement down (ADAPTATION) [B11-019].
- Confounder strata for SQL: question complexity (number of tables or joins), metric family, date range. "More retries fail more" often reflects harder questions (ADAPTATION) [B11-037].
- Review pools: failure = SQL errors, empty results, judge Fail, thumbs-down; uncertain = an LLM judge that disagrees with a rule check such as result equality against a gold query or a row-count/sum reconciliation; random includes passed traces (ADAPTATION) [B10-030, B10-031, B10-058, B10-059].
- State-level view: label each failing step with the state it came from and the state it failed in, then run `scripts/transition_heatmap.py --traces traces.jsonl --from-field from_state --in-field in_state` (heuristic) [B08-034]. Column sums show the state that fails most overall (may) [B08-035]. A hotspot does not prove the earlier state is the cause; the root issue can sit in the failing state itself, such as an unspecified SQL dialect (should) [B08-038]. Arguments that pass schema checks but fail at execution (missing ids, unsupported SQL syntax) show up between argument generation and tool execution (heuristic) [B08-066]. Clusters of high-retry traces are good inputs to this view (ADAPTATION) [B11-004].
- Causal check: a candidate fix (for example adding the dialect to the prompt) is scored on the golden set before and after, one change at a time (see [Chapter 9](../book/chapters/ch09-ci-cd.md)) (ADAPTATION) [B11-034].

## Anti-patterns

- Treating a cluster label, chart or correlation as a failure mode without reading traces (must) [B11-003, B11-036].
- Saying a metric drives failure without stratifying by confounders (must) [B11-037].
- Clustering on LLM-extracted features nobody checked against hand labels (must) [B11-019].
- Reading only clusters, outliers and search hits, with no random sample (must) [B11-038].
- Failure-driven review alone; it is precise but blind to modes no signal catches (must) [B10-032].
- A disagreement pool made only of similar LLM judges (must) [B10-059].
- Asking the assistant why traces fail and shipping its explanation as the finding (should) [B11-032, B11-033].
- Accepting a causal story without a one-variable change on a golden set (must) [B11-034].
- Adding up cluster counts as if they partition the data (heuristic) [B10-068].

## Go deeper

- [Chapter 11: Data Analysis for Traces](../book/chapters/ch11-trace-data-analysis.md): EDA loop, confirmation gate, semantic search, assistant boundary.
- [Chapter 10: Interfaces for Human Review](../book/chapters/ch10-human-review-interfaces.md): random, uncertainty and failure-driven sampling; clustering and search in review tools.
- [Chapter 8: Tool-use agents](../book/chapters/ch08-tool-use-agents.md): transition failure heatmap.
- [Chapter 3: Error analysis](../book/chapters/ch03-error-analysis.md): the taxonomy this module feeds.
- [Chapter 5: Automated evaluators](../book/chapters/ch05-automated-evaluators.md): TPR/TNR and Rogan-Gladen correction.
- [Glossary](../book/glossary.md), [Cheatsheet](../book/cheatsheet.md).
- Sibling modules: `error-analysis.md`, `build-review-interface.md`, `validate-evaluator.md`.
