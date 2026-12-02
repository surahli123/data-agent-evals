# Trace analysis (Mode B)

Aggregate analysis over a whole trace set: distributions, cross-tabs, outliers, clusters and semantic search, plus choosing which traces a human reads next. Every output of this module is a reading list or a hypothesis. A failure mode enters the taxonomy only after a person reads the traces behind it [B11-003, B11-015].

Strength words follow the book: **must**, **should**, **may**, **heuristic** (the authors' own habit, not a requirement). Ids: `B<ch>-<seq>` = book rule, `H-<skill>-<nn>` = Hamel evals-skills directive.

## When to use it in Mode B

- You already have an error-analysis taxonomy (see `error-analysis.md`) and several hundred or more traces, and you want to see patterns that one-at-a-time reading misses.
- Something "feels off" (a thumbs-down spike, a slow tail, a new agent version) but there is no sharp, testable claim yet. Explore before you confirm: no model fits or significance tests until a hypothesis is sharp (should) [B11-040, B11-001].
- You spotted one or two bad traces and need to know how common the pattern is and which segment it hits [B11-021].
- You are choosing the next batch of traces for human review [B10-033].

Do not use it to replace error analysis or to name failure modes from charts alone (must) [B11-003, B11-036].

## Inputs

- `traces.jsonl`: one trace per line, with an id, the full trace, metadata (agent version, segment, timestamp) and any outcome signal (thumbs, guardrail hit, judge verdicts).
- A short note describing the application and what each field means.
- Hand labels for checking an LLM feature extractor (step 8), or for validating search or a prevalence judge (step 10).

## Procedure

1. **Set up the working directory.** Put the traces file, the field description and, where relevant, the agent's code in one folder before asking an assistant for help (heuristic) [B11-028]. The assistant handles loading, plotting, clustering and searching (may) [B11-027]; you keep the analysis (should) [B11-035]. See "Using an AI coding assistant" below.

2. **Per-trace metrics.** A row per trace can hold counts (turns, tool calls, tokens in and out), latency, sentiment and metadata such as segment and hour of day. The authors explore how these metrics vary, which ones move together and how they differ across groups (heuristic) [B11-007].

3. **Distribution shapes.** A histogram or box plot can show a single peak, two peaks or a long tail (heuristic) [B11-008]. Two peaks often reflect distinct user groups or failure modes. The authors read traces from each peak separately (heuristic) [B11-009]. Start with the overall plot (for example a log-scaled y-axis), then redraw the same plot split by a segment (heuristic) [B11-041].

4. **Outcomes by group.** For example, breaking down thumbs-down rates by persona, agent version, hour or session length can suggest a group to investigate (heuristic) [B11-010]. Early on, ask for many breakdowns in one pass and read traces only behind the one that looks wrong; expect most charts to show nothing (heuristic) [B11-030].

5. **Check pairs of metrics, then rule out confounders.** Plot pairs such as tool calls vs latency or tool calls vs thumbs-down rate, and dig in when they move together (may) [B11-011]. Before you say a metric drives failure, stratify by likely confounders (question complexity, user segment, time of day) and confirm the pattern inside each stratum (must) [B11-037] [H-error-analysis-38].

6. **Flag outliers to read.** Use either rule; the book ranks neither (may) [B11-013, B11-014]:
   - IQR fences: with Q1 and Q3 the 25th and 75th percentiles and IQR = Q3 - Q1, flag values below Q1 - 1.5 x IQR or above Q3 + 1.5 x IQR. Robust to the skew trace metrics usually have [B11-013].
   - Percentile cut: flag the bottom 1% and top 1%. Simpler, and gives a fixed reading load [B11-014].
   Outliers are traces to open, not failures [B11-003].

7. **Batch-read a slice.** Filter to one slice (thumbs-down, more than five turns, a specific tool call) and read about 20 traces in one sitting; patterns show up across a batch that single reads hide (heuristic) [B11-012].

8. **Clustering for hypotheses.** You can group traces by metadata or semantic similarity (may) [B10-038]. For semantic groups you may use k-means on embeddings of the questions or answers (may) [B10-039] [H-error-analysis-05].
   - The authors compare typical traces from each cluster for clues about failures (heuristic) [B11-004]. Comparing questions, SQL and results might reveal order-level grouping in one cluster and customer-level grouping in another (ADAPTATION) [B11-004].
   - If clusters look alike or only echo categories you already knew, treat that as a signal: the embedding misses the variation you care about, or that variation is not the main axis (heuristic) [B11-005]. Re-cluster on another trace field, such as the final output instead of the input (may) [B11-006].
   - Before grouping the full dataset by an LLM-assigned feature, score that feature on a small set labeled by a reviewer (must) [B11-019]. If accuracy is below 90%, clusters based on that feature are unreliable. For a feature you need, derive it directly when possible (for example, read the queried table from the SQL), or have a reviewer label it before regrouping (should) [B11-020].
   - One trace can sit in several clusters, so cluster counts are not a partition of the data (heuristic) [B10-068].

9. **Confirm before promoting a cluster to a failure mode.** Run this gate before acting on any cluster or distribution pattern (must) [B11-015] [H-eval-audit-20]:
   1. Inspect 20 members of that cluster in detail (should) [B11-016].
   2. Write a testable criterion from what you saw, such as "the agent reads a neighborhood as a city" (should) [B11-017].
   3. Count how many of the read traces meet it. At roughly 70-80% or more, add it to the taxonomy; below that, the cluster is mixed, so split or re-examine it (heuristic) [B11-018].
   The cluster's label stays a hypothesis until this gate passes (must) [B11-036].

10. **Size a known failure mode.** Once the authors spot a failure, they typically search by semantic similarity for other possible instances (heuristic) [B11-021]. A failure can recur even when users phrase the request differently (heuristic) [B10-041].
    - Seed with a failing trace and read its ranked nearest neighbors (may) [B11-022], or embed a written description of the pattern when no clean example exists (may) [B11-023].
    - With a small labeled set for the mode, measure the search's precision and recall against it; if either is too low, move the similarity threshold or change the embedding model (should) [B11-024].
    - Two nearby embeddings may reflect a shared topic even when the traces differ on the failure of interest (may) [B11-025]. Embed LLM-extracted, application-specific features or a short per-trace summary instead of the raw trace; the LLM can propose the features from a few failure examples (heuristic) [B11-026]. The step 8 hand-label check applies to these features as well (ADAPTATION) [B11-019].
    - You can estimate prevalence by dividing the count of traces with the failure mode by the total assessed for it (may) [B03-043]. If a judge scores unlabeled traces for this mode, use FAIL for defect present and PASS for defect absent. Run `python3 scripts/success_rate.py --test test.csv --unlabeled prod.csv --format md` with held-out `human,judge` pairs and production `judge` verdicts. Report the **failure rate** line, corrected using the judge's test-set TPR and TNR. Given a corrected pass rate θ with confidence interval [L, U], defect prevalence is 1 − θ with interval [1 − U, 1 − L]. Both intervals are conditional on the scored batch. The bootstrap resamples only the labeled test pairs and keeps the production verdicts fixed (ADAPTATION) [B05-040, B03-043].
    - If the batch is a small random sample, either interval understates uncertainty about the stream. A larger random sample reduces production sampling error. **ADAPTATION.** Before using the pass rate's lower bound to gate the whole stream, account for that error as well as judge calibration uncertainty or report insufficient evidence for the gate (should) [B05-048].

11. **Hold causal stories to a controlled change.** A causal explanation of a failure is a hypothesis (should) [B11-033]. Verify it by changing one variable (prompt, tool or parameter) and scoring a golden set before and after; if that mode's failure rate does not fall, reject the explanation (must) [B11-034].

12. **Select the next traces for human review.** For example, `python3 scripts/sample_traces.py --traces traces.jsonl -n 50 --mix 0.5,0.3,0.2` requests 50 traces using the mix below. The sampler reserves a uniform random draw from all input traces first (deduplicated only by `--id-field`), then fills the failure and uncertainty quotas. Use the rows marked `_population_sample: true` for an overall quality estimate. This excludes later backfills (should) [B10-037].
    - **failure**: every trace with an automated failure marker (guardrail hit, thumbs-down) (should) [B10-031] [H-error-analysis-36].
    - **uncertain**: traces where evaluators disagree: mixed pass/fail across criteria, a judge that flips across repeated runs at temperature > 0, or a code check that conflicts with an LLM judge (may) [B10-030] [H-error-analysis-37]. The evaluator pool must include at least one rule-based check, because similar-prompt LLM judges fail together (must) [B10-059]. These traces are the most informative to label (heuristic) [B10-064].
    - **random**: all traces are eligible. In every review session, also inspect a random sample of traces that cleared all automated checks to look for missed defects. Keep that subset's denominator separate (must) [B10-058].
    The sampler above illustrates one way to mix all three (may) [B10-033] [H-error-analysis-33]. The book's starting split is 50/30/20 failure/uncertain/random, adjustable to the known failure rate (heuristic) [B10-034]: when failures are rare (e.g., under 5%), shift weight to random and uncertain because flagged traces run out (heuristic) [B10-035]; when they are common (e.g., over 20%), shift weight to failure-driven because random draws mostly show working cases (heuristic) [B10-036]. Never run failure-driven alone (must) [B10-032]. Every analysis session carries a random sample, because clusters, outliers and search hits over-represent the unusual (must) [B11-038] [H-eval-audit-19].
    Review dozens to hundreds of traces per change, not a handful (should) [B10-056]. A mode in under 1% of sessions can still matter (heuristic) [B10-057].

## Thresholds

| Setting | Value | Strength | Ids |
|---|---|---|---|
| IQR fences | below Q1 - 1.5 x IQR or above Q3 + 1.5 x IQR | may | B11-013 |
| Percentile cut | bottom 1%, top 1% | may | B11-014 |
| Batch read of a slice | about 20 traces | heuristic | B11-012 |
| Confirmation read | 20 traces | should | B11-016 |
| Promote to failure mode | criterion holds in roughly 70-80% | heuristic | B11-018 |
| LLM feature extraction | below 90% accuracy on hand labels = unreliable | should | B11-020 |
| LLM feature validation | check against hand labels before clustering at scale | must | B11-019 |
| Review mix start | 50 / 30 / 20 failure / uncertain / random | heuristic | B10-034 |
| Rare / common failure regime | e.g. under 5% / over 20% | heuristic | B10-035, B10-036 |
| Direct in-context search | while traces fit the context (a few thousand short ones) | heuristic | B11-031 |

## Using an AI coding assistant

- Ask it to find, summarize, search and plot (should) [B11-035]. It may draft a classifier rubric or regex from a few failure examples, summarize a cluster you paste in, and search the traces for a described pattern (may) [B11-029].
- Let it search traces directly only while they fit its context budget, roughly a few thousand short traces; beyond that (tens of thousands, or long traces) use embedding search or an index (heuristic) [B11-031].
- Investigate the cause yourself. An assistant asked to explain a failure can sound certain even when its explanation conflicts with the executed SQL (should) [B11-032] [H-error-analysis-09].
- Treat everything it returns (plots, rubrics, search hits, summaries) as hypotheses to check against the traces (should) [B11-039].

## For text-to-SQL agents (ADAPTATION)

- Per-trace metrics: SQL attempts and retries, query latency, rows returned, schema-lookup calls, database error codes, dialect, tables touched, judge pass/fail. Run steps 3-6 on these (ADAPTATION) [B11-007, B11-010, B11-013].
- Cluster on the generated SQL or on SQL features (join type, grain, date filter, aggregation), not on the natural-language question, which tends to group by topic or table name (ADAPTATION) [B11-006, B11-025, B11-026].
- For each LLM-extracted label, such as "wrong join" or "wrong grain", compare presence or absence against the hand label on the same SQL traces. Report TP, FP, FN and TN for that label, with presence as positive. Apply the step 8 accuracy check to (TP + TN) / (TP + FP + FN + TN) for each label (ADAPTATION) [B11-019, B11-020].
- Confounder strata for SQL: question complexity (number of tables or joins), metric family, date range. "More retries fail more" often reflects harder questions (ADAPTATION) [B11-037].
- Review pools include traces with failure signals (SQL errors, empty results, judge Fail, thumbs-down), uncertain cases (judge disagreement with a gold result or row-count/sum check), and a random slice that includes passes. For gold-result checks use the item's declared sort key, direction, tie handling and numeric tolerance. Use a multiset that keeps duplicate rows only when the item declares the result unordered (ADAPTATION) [B10-030, B10-031, B10-058, B10-059].
- Count each failed trace once, at its first failure (should) [B08-033]. The heatmap pairs that state (`in_state`) with the last successful state (`from_state`) (heuristic) [B08-034]. If the first state fails, use `START` for `from_state`. Run `python3 scripts/transition_heatmap.py --traces traces.jsonl --from-field from_state --in-field in_state` and keep malformed records separate from clean traces (ADAPTATION) [B08-034]. Clusters with frequent retries are useful candidates (ADAPTATION) [B11-004].
- Column sums show the state that fails most overall (may) [B08-035]. Inspect the failing state before blaming its predecessor, for example when the SQL dialect was unspecified (should) [B08-038]. A generation-to-execution hotspot can reveal arguments that passed schema validation but failed at runtime (heuristic) [B08-066]. When reviewing one of these traces, record the tool identity and check its arguments separately. Calling the intended query tool with the wrong table is an argument error (ADAPTATION) [B08-008, B08-012].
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
