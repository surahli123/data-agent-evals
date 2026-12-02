# Chapter 11: Data Analysis for Traces

Strength tags follow the book: **must** / **should** / **may** / **heuristic** (the authors' own habit, not a requirement). Ids map to `rules.tsv`.

## Core Idea
Error analysis is already data analysis. This chapter adds aggregate tools (EDA, clustering, per-trace metric distributions, cross-tabs, correlations, outlier rules, semantic search) across the whole trace set. All of them only *generate hypotheses*: a pattern becomes a failure mode only after you read the traces behind it, and a causal story becomes a conclusion only after a controlled change. AI coding assistants speed up the mechanics but should not do the analysis.

## Frameworks Introduced
- **EDA hypothesis loop (exploratory before confirmatory)**: Tukey's split between exploring data to find a hypothesis and confirming it (model fit, significance test). Error analysis is EDA applied to text.
  - When to use: any time you have "something feels off" but no sharp, testable claim.
  - How: (1) write a rough hypothesis; (2) pick a slice; (3) read the traces in it; (4) sharpen or discard. Plot, group, filter and read until the hypothesis is sharp, and only then move to confirmation (should) [B11-001, B11-040]. Expect to throw away most first attempts; that is normal output of the loop, not waste (heuristic) [B11-002].
  - Failure mode: treating any EDA output (a cluster, a correlation, a bar chart) as the failure mode itself. Each is only a pointer to traces you must go read (must) [B11-003].

- **Lightweight confirmation protocol** (From Clusters to Confirmed Hypotheses): the gate a candidate pattern passes before entering the failure taxonomy. Running it before acting on any clustering or distribution pattern is a must [B11-015].
  - How:
    1. Choose 20 traces within that cluster and examine each one closely (should) [B11-016].
    2. Turn what you saw into a testable criterion, e.g. "agent reads a neighborhood name as a city name" (should) [B11-017].
    3. Check prevalence: if the criterion holds for roughly 70-80% of the cluster, promote it to a failure mode; if not, the cluster is too mixed, so split or re-examine it (heuristic threshold) [B11-018].
  - Why it works: a cluster that looks like "location ambiguity" can hide several unrelated failures with similar-looking outputs; the prevalence check exposes that mix.

- **Per-trace metric toolkit** (Beyond Clustering): the authors study distributions and correlations for trace measures such as latency, counts of turns and tool calls, tokens sent and received, and sentiment. They also break down the data by user segment and time of day (heuristic) [B11-007]. The book offers the five moves below as techniques the authors found useful, not requirements; untagged items are heuristic:
  1. *Plot a distribution* (histogram or box plot) and name its shape: unimodal, bimodal, long-tailed (heuristic) [B11-008]. If bimodal, split at the modes and read each separately; two humps often mean two user groups or two failure modes mixed together [B11-009].
  2. *Cross-tab metadata against an outcome*: if thumbs-up/down is logged, break it down by persona, agent version, time of day, session length; a segment with elevated failure becomes the next hypothesis [B11-010].
  3. *Correlate metric pairs*, e.g. tool calls vs latency or vs thumbs-down rate, and dig in if related (may) [B11-011].
  4. *Filter and batch-read*: take a slice (thumbs-down, more than five turns, one specific tool call) and read about 20 back to back; batch reading surfaces patterns that one-at-a-time reading misses (heuristic) [B11-012].
  5. *Hunt outliers* with either of two rules the book lists side by side without ranking: IQR fences (robust to skew) or a 1% / 99% percentile cut (simpler, yields a fixed reading load) (may) [B11-013, B11-014].

- **Semantic-search expansion**: grows one or two spotted bad traces into the full affected population, so you can estimate frequency and segment skew. The authors call it their usual answer (heuristic) [B11-021].
  - How: seed with a failing trace and read its ranked nearest neighbors (may) [B11-022], or embed a written description of the pattern when no canonical example exists (may) [B11-023]. If you have a small labeled set, measure precision and recall and tune the similarity threshold or swap the embedding model (should) [B11-024].
  - Failure mode: shared topic words can bring traces close together even when they differ on the failure of interest (may) [B11-025]. Fix: have an LLM extract app-specific features or a short summary per trace and embed that; the LLM can propose the features from a few failure examples (heuristic) [B11-026].

- **Find / summarize / search / plot boundary for AI assistants**: the assistant does mechanics, the human does analysis (should) [B11-035].
  - How: use Claude Code, Codex or notebook agents for loading, plotting, clustering, searching (may) [B11-027]; they may also draft rubrics or regexes from a few failure examples, summarize pasted clusters, and search traces for a described pattern (may) [B11-029]. Do not ask the agent why traces fail (should) [B11-032].

## Key Concepts
- **EDA**: poking at data to generate hypotheses (Tukey, 1970s); precedes confirmatory analysis [B11-040].
- **Confirmatory analysis**: testing an existing hypothesis via a model fit or significance test.
- **Bimodal / long-tailed**: two humps (likely two mixed populations) / a few traces far larger than the rest [B11-009].
- **IQR**: Q3 - Q1 (75th minus 25th percentile) [B11-013].
- **Feature embeddings**: embeddings of extracted app-specific features or summaries rather than raw trace text [B11-026].
- **Golden set**: fixed reference set for before/after comparison of a controlled change [B11-034].
- **Confounder**: a variable (e.g. query complexity) that drives both a metric and the outcome [B11-037].
- **Confabulation**: an assistant inventing a fluent, unverified analysis for you [B11-032].

## Mental Models
- **Think of every aggregate view as a reading list, not a verdict.** Clusters, charts and correlations tell you *which* traces to open next [B11-003, B11-036].
- **Use a null clustering result as a diagnostic.** If clusters are indistinguishable or only echo known categories (condos vs houses), either the embedding misses the variation you care about or that variation is not the dominant axis (heuristic) [B11-005]; change what you embed, e.g. the final output instead of the query (may) [B11-006]. When distinct clusters emerge, the authors compare a few traces from each group for clues about where the agent may fail (heuristic) [B11-004].
- **Think of an AI explanation as a hypothesis with good prose.** Causal claims stay hypotheses (should) [B11-033] until a single-variable change, scored on a golden set before and after, lowers that mode's failure rate; if it does not drop, reject the explanation (must) [B11-034].
- **Use context size to choose the search method.** Direct in-context search by the agent is fine while traces fit its budget (a few thousand short traces); at tens of thousands, or with long traces, move to embeddings or an index (heuristic) [B11-031].

## Anti-patterns
- **Cluster labels as ground truth**: boundaries are arbitrary; a "tone mismatch" cluster may really be missing-information failures. Labels stay hypotheses until reading confirms them (must) [B11-036].
- **Ignoring confounders**: traces with more than five tool calls fail more, but complex queries may need more tools *and* be harder anyway. Stratify by likely confounders (complexity, segment, time of day) and check the pattern inside each stratum before concluding (must) [B11-037].
- **Unvalidated LLM-extracted features**: before clustering on LLM-extracted features, check them on a small hand-labeled set (must) [B11-019]; below 90% accuracy treat downstream clusters as unreliable and use rule-based extraction or manual labels for the features that matter most (should) [B11-020].
- **Only reading the unusual**: clusters, outliers and search hits over-represent odd cases. Add a random sample to every analysis session (must) [B11-038].
- **Assistant output as the analysis**: plots, rubrics, searches and summaries from an assistant are hypotheses to check against traces (should) [B11-039].

## Code Examples
Own minimal code (not from the book): outlier flags plus the confirmation gate.
```python
import numpy as np

def iqr_flags(values, k=1.5):
    q1, q3 = np.percentile(values, [25, 75])
    iqr = q3 - q1
    lo, hi = q1 - k * iqr, q3 + k * iqr
    return [(v < lo) or (v > hi) for v in values]

def pct_flags(values, p=1):
    lo, hi = np.percentile(values, [p, 100 - p])
    return [(v < lo) or (v > hi) for v in values]

def confirm(criterion_hits, n_read=20, bar=0.70):
    # criterion_hits: list[bool], one per carefully read trace from the cluster
    assert len(criterion_hits) >= n_read, "read at least 20 traces first"
    share = sum(criterion_hits) / len(criterion_hits)
    return "promote to taxonomy" if share >= bar else "split or re-examine"
```
- **Demonstrates**: IQR and percentile rules for choosing traces [B11-013, B11-014]; the 20-trace / 70-80% gate, using the low end of the range [B11-016, B11-018].

## Reference Tables
| Technique | Threshold / setting | Purpose | Ids |
|---|---|---|---|
| IQR fences | < Q1 - 1.5×IQR or > Q3 + 1.5×IQR | Outliers, skew-robust | B11-013 |
| Percentile cut | top 1% and bottom 1% | Fixed-size reading list | B11-014 |
| Batch read | ~20 traces back to back | Catch slice-level patterns | B11-012 |
| Confirmation | read 20; criterion holds in 70-80% | Promote to failure mode | B11-016, B11-018 |
| LLM feature check | accuracy < 90% → unreliable | Gate clustering features | B11-019, B11-020 |
| Semantic search | precision / recall vs labels | Tune threshold or model | B11-024 |
| Direct agent search | fits context (few thousand short traces) | Skip index setup | B11-031 |
| Causal check | one variable, golden set before/after | Accept or reject explanation | B11-034 |

| Ask the assistant to... | Do not ask it to... |
|---|---|
| find, summarize, search, plot [B11-035] | explain why traces fail [B11-032] |

## Worked Example
Real-estate assistant (the book's running example from Ch 3), reconstructed:
1. **Cluster on query embeddings.** Result: the expected topical groups (scheduling, search, email drafting). No failure signal: a null result, read as "wrong axis" [B11-005].
2. **Re-cluster on the final email.** A small group stands out: emails that open with a lengthy apology before showing any homes. Earlier error analysis had missed this tone issue [B11-006, B11-004].
3. **Expand it.** Seed semantic search with one apologetic email, or embed the description "email that apologizes before listing any homes", and read the ranked hits [B11-022, B11-023].
4. **Guard the search.** Topic words mislead: traces sharing "tour scheduling" vocabulary sit close although the failure of interest (a double-booked showing) is narrower than the topic. Embed extracted features instead (booked a tour? cited a conflicting time? hedged?) [B11-025, B11-026].
5. **Confirm.** Run the 20-trace / criterion / ~70-80% gate before adding "apology-first email" to the taxonomy [B11-015 to B11-018].
6. **Assistant workflow around it.** Put the traces JSON/JSONL, a short app and field description, and the app code in one working directory (heuristic) [B11-028]. Early on, request many breakdowns at once (thumbs-down rate by session length, segment, version, time of day, tool-call count) and read only behind the one that looks off (heuristic) [B11-030]. Iterate plots, e.g. a turns-per-session histogram with a log y-axis, then the same plot split by segment (heuristic) [B11-041].

## Key Takeaways
1. Aggregates generate hypotheses; reading traces confirms them (must) [B11-003, B11-015].
2. Read around 20 traces to check a candidate criterion [B11-016, B11-017]. A match on roughly 70–80% is a guide to whether the cluster represents that failure [B11-018].
3. Check LLM-extracted features against hand labels before scaling [B11-019]. Below 90% accuracy, treat conclusions from those features with caution [B11-020]. Labeled examples can also support a precision/recall check on search results [B11-024].
4. Stratify by confounders before saying a metric drives failure (must) [B11-037].
5. Causal claims need a one-variable change on a golden set (must) [B11-034].
6. Always mix a random sample into the reading queue (must) [B11-038].
7. Assistants do find/summarize/search/plot, not the conclusion (should) [B11-035, B11-039].

## Connects To
- **Ch 3**: error analysis and the failure taxonomy this chapter feeds; Example 3-1 is defined there.
- **Ch 10**: introduced clustering and embedding search inside custom review interfaces; reused here for hypothesis generation.
- **Ch 12**: the prompt, code and model changes (plus cost optimizations) that fix the surfaced failures.
- **Tukey's EDA / box plot**; **Simpson's paradox and stratified analysis** (external, for the confounder rule).

## Data-agent lens (ADAPTATION)
- ADAPTATION (Mode B): per-trace metrics for a text-to-SQL agent: SQL attempts/retries, query latency, rows returned, schema-lookup calls, DB error codes, dialect, tables touched, judge pass/fail. Possible analyses include distributions, cross-tabs, correlations and outlier checks [B11-007, B11-010, B11-013].
- ADAPTATION (Mode B): question embeddings may group traces by topic or table name. If that hides the failure, try clustering on generated SQL or extracted features (join type, grain, date filter, aggregation) [B11-006, B11-025, B11-026].
- ADAPTATION (Mode B): validate extracted features such as “wrong join” and “wrong grain” against hand labels before using them for clustering [B11-019]. Below 90% accuracy, treat the clusters as unreliable [B11-020]. For each candidate pattern, reviewing about 20 traces is a starting point. A criterion that holds in roughly 70–80% of them may warrant a new category [B11-016, B11-018].
- ADAPTATION (Mode B): the harness's review queue always includes a random sample alongside judge-failures and outliers [B11-038].
- ADAPTATION (Mode A): before reporting a "X drove the change" claim, the agent checks that the effect holds within obvious strata (segment, time window, mix/complexity) and says so, or downgrades the claim [B11-037].
- ADAPTATION (Mode A): any causal wording in the answer is labelled a hypothesis unless a controlled comparison backs it [B11-033, B11-034].
- ADAPTATION (Mode A): IQR fences can flag extreme values in a returned result set as a pre-report sanity check. The book uses IQR only to choose traces to read; this reuse is ours [B11-013].
- ADAPTATION (both): an assistant helping build or run the harness should find, summarize, search and plot; "why it fails" stays with the human or with a controlled test [B11-032, B11-035].
