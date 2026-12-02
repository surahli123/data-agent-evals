# Chapter 10: Interfaces for Human Review

## Core Idea
Judges carry most monitoring, yet people should keep reading a sampled slice of traces to catch judge blind spots and re-anchor drifting criteria [B10-001]. Agent traces are painful in a spreadsheet; a purpose-built viewer plus a deliberate sampling blend makes review fast, and review matters only when labels feed golden sets, judge calibration, bugs and prompts [B10-002, B10-028, B10-061].

## Frameworks Introduced
- **Nielsen heuristics for review tools** (eight examples in Table 10-1) — *status* (current trace, how many left, feedback state, progress) [B10-005]; *real-world match* (label wording = rubric wording) [B10-006]; *control* (Next/Previous, undo, defer, notes never locked) [B10-007]; *consistency* (same layout, terms, behavior per trace) [B10-008]; *error prevention* (distinct label controls, rationale required on Fail) [B10-009]; *recognition over recall* (failure modes and explanations on screen) [B10-010]; *flexibility* (expert accelerators, novice-friendly) [B10-011]; *minimalism* (signal over noise, inputs/outputs stand out) [B10-012].
- **Three feature families** (checklist when extending a tool):
  - Speed per trace: hotkeys, visual hierarchy, progressive disclosure [B10-015, B10-017, B10-018].
  - Feedback quality: span-level annotation, quick-pick comment templates, a prominent Defer [B10-019, B10-020, B10-021].
  - Dataset navigation: inline metadata, product-dimension filters, careful bulk labeling, per-dimension progress counts [B10-022, B10-023, B10-024, B10-025].
  - Order of investment: hotkeys before other enhancements (highest leverage for speed); the book's minimal example set (Next, Pass, Fail, Defer) can roughly double throughput, an illustration, not a mandated minimum [B10-016].
- **Blended trace sampling (Random + Uncertainty + Failure-driven)**: reviewer hours are always smaller than trace volume.
  - How: random as the unbiased baseline, uncertainty for borderline cases, failure-driven for already-flagged problems [B10-033]; start 50/30/20 (failure/uncertainty/random) and retune to the known failure rate [B10-034]; rare failures (e.g., <5%) shift weight to random + uncertainty because flagged failures run out [B10-035]; common failures (e.g., >20%) shift weight to failure-driven because random draws mostly show working cases [B10-036].
  - Failure mode it prevents: failure-driven alone is high precision / low recall and misses unknown unknowns; it must be paired with review of traces rated fine [B10-032].
- **Two feedback loops**: (1) labeled traces, failures above all, enter the CI golden set [B10-045]; (2) human labels track judge accuracy, and repeated human Fails on judge Passes trigger revising, retraining or replacing the judge [B10-046].
- **Maturity ladder**: spreadsheet → minimal custom UI (one trace, separated input/context/output, Good/Bad, optional comment, Next/Previous), already a clear step up [B10-049] → advanced UI with intermediate steps, axial-code tags, open-code notes, output highlighting, grouped review [B10-050]. Start in your observability tool, log a week of friction, fix that first [B10-003]; if it covers your workflow, skipping a custom build is fine [B10-065]; graduate to custom (domain views, annotation shortcuts, inline prompt diffs) as the process matures [B10-060].
- **EvalGen** (Shankar et al. 2024d; v2 inside ChainForge): one output at a time, binary thumbs, open comments, editable past labels, a rubric builder that proposes criteria from the original prompt, and judge-disagreement routing to humans [B10-027]. Its studies showed humans drift too.
- **DocWrangler** (Shankar et al. 2025): source, output and producing prompt side by side [B10-054]; quick free-form notes [B10-053]; once notes accumulate, an LLM proposes a revised prompt shown beside the old one [B10-055].

## Key Concepts
- **Criteria drift (in humans)**: review tools can support new categories and rubric edits as reviewers refine their criteria. Let reviewers revise earlier labels, or the dataset may retain conflicting judgments [B10-026].
- **Random sampling**: every trace in the production period has the same chance of selection. This gives an unbiased sampling design even for a small draw. Sample size affects the precision of the estimate and the chance of observing rare failures [B10-029].
- **Uncertainty sampling**: borrowed from active learning, but uncertainty = disagreement across several evaluators, not one model's confidence. Signals: mixed pass/fail across criteria, a judge flipping across repeated runs at temperature > 0, code check vs LLM judge conflict [B10-030]. Disagreement traces are the most informative to label and show where criteria need tightening [B10-064].
- **Failure-driven sampling**: every trace with a failure marker (guardrail hit, user thumbs-down) goes to the queue; the full trace usually shows where the pipeline broke [B10-031].
- **Progressive disclosure**: Pass/Fail/Defer first; tag panel opens only after Fail [B10-018].
- **Defer**: prominent skip for unsure cases, so low-confidence guesses stay out of labeled data [B10-021].
- **Operational signals**: tool-call count, tools and order, retrieval count and use, rank of retrieved items in the answer, tokens/cost per trace, per-step latency [B10-052].
- **Open vs axial codes in the UI**: free-text notes vs predefined failure tags; structured tags cut label ambiguity and rank with hotkeys and clustering as the top-three features [B10-069, B10-051].

## Mental Models
- **Failure-driven sampling is a search engine for known queries**: precise, but blind to failures no signal was built to catch. Put a random slice of passed traces in every session to expose evaluator blind spots [B10-058].
- **Disagreement is a free uncertainty score only if voters are independent**: similar-prompt LLM judges are correlated; at least one rule-based evaluator must be in the pool [B10-059].
- **Think in groups, not rows**: optional clustering by metadata or embeddings (e.g., k-means) reveals systematic gaps [B10-038, B10-039]; after one bad trace, keyword/metadata/semantic search turns a one-off into a known class [B10-040, B10-041]. Cluster counts can overlap; not a partition [B10-068].
- **Review friction.** If nobody uses the interface, review is probably still too cumbersome [B10-042]. Keep reading while new modes keep appearing [B10-066].

## Anti-patterns
- **Spreadsheet review of agent traces**: JSON blobs, truncated outputs, merged notes; the book's example trace takes ~5 min there vs ~30 s in a tailored viewer [B10-002, B10-004].
- **Too few traces per change**: subtle modes need dozens to hundreds of traces; a <1%-of-sessions failure can still be high impact [B10-056, B10-057].
- **Dropping the all-traffic random draw**: the remaining review mix overrepresents flagged or ambiguous cases. Its pass rate cannot stand in for overall quality [B10-037].
- **Forcing labels on uncertain cases** (no Defer) and **careless bulk labeling** [B10-021, B10-024].
- **Text-only judging of agents**: misses e.g. a correct answer at 10x expected cost from a needless loop [B10-052].
- **Review that changes nothing**: no path to bugs, datasets or prompts [B10-061, B10-070].

## Code Examples
ADAPTATION. The adjusted mix below illustrates how to allocate review effort. Supply one record per production trace, including a unique ID and whether every automated check passed. The pass-only audit has its own budget in addition to the three-way mix.
```python
import random

def review_mix(failure_rate):
    if failure_rate < 0.05:
        return {"failure": 0.25, "uncertain": 0.40, "random": 0.35}  # ADAPTATION
    if failure_rate > 0.20:
        return {"failure": 0.65, "uncertain": 0.20, "random": 0.15}  # ADAPTATION
    return {"failure": 0.50, "uncertain": 0.30, "random": 0.20}  # book's start

def is_uncertain(t):
    mixed = len(set(t["criterion_verdicts"].values())) > 1
    flaky = len(set(t["judge_reruns"])) > 1  # temperature > 0
    return mixed or flaky or t["rule_check"] != t["llm_judge"]

def pick_batch(traces, n, failure_rate, pass_audits=1):
    mix = review_mix(failure_rate)
    overall = min(n, max(1, round(n * mix["random"])))
    failure = min(n - overall, round(n * mix["failure"]))
    uncertain = n - overall - failure
    draws = [
        ("overall", traces, overall),
        ("passed_audit", [t for t in traces if t["all_checks_passed"]], pass_audits),
        ("failure", [t for t in traces if t["flagged"]], failure),
        ("uncertain", [t for t in traces if is_uncertain(t)], uncertain),
    ]
    batch = {}
    for source, pool, count in draws:
        for trace in random.sample(pool, min(count, len(pool))):
            item = batch.setdefault(trace["id"], {"trace": trace, "sources": []})
            item["sources"].append(source)
    return list(batch.values())
```
- Each selected trace needs one review, even if several draws select it. Keep all its source labels. With complete human labels, overall pass rate is the human PASS count among `overall` records divided by the full `overall` draw size. Apply the same calculation to `passed_audit` to measure quality conditional on automated approval. Follow up deferred labels before counting the draw as fully reviewed. The targeted draws support diagnosis. [B10-033, B10-034, B10-035, B10-036, B10-037, B10-058]
- Disagreement between criteria, across reruns, or between rule and judge can qualify a trace for uncertainty sampling. Include a rule-based voter in that pool. [B10-030, B10-059]

## Reference Tables
| Signal / setting | Value | Source rule |
|---|---|---|
| Starting mix failure/uncertainty/random | 50 / 30 / 20 | [B10-034] |
| Rare / common failure regime | e.g. < 5% → more random + uncertainty; e.g. > 20% → more failure-driven | [B10-035, B10-036] |
| Hotkey speedup | 2-3x vs clicking; minimal set can double throughput | [B10-015, B10-016] |

| Interface action | Strength |
|---|---|
| Show full trace, collapse minor parts by default | may [B10-013] |
| Binary tag checkboxes + quick overall rating (thumbs OR numeric) + free text | may [B10-014] |
| Scheduled daily/weekly sampled batch with Slack/email notice | may [B10-043] |
| Immediate on-call alert for safety violations, broken tool calls, major regressions | may (example only) [B10-044] |
| One-click add-to-golden-set; prefilled bug report | may [B10-047] |
| Dashboard: top failure types + human-vs-judge disagreement | may [B10-048] |
| Bootstrap with Streamlit/Gradio, a trace platform, or an LLM-generated Pass/Fail page | may [B10-062] |
| Recurring Chapter 4 alignment sessions run through the review tool | may [B10-067] |

## Worked Example
Real-estate email assistant (3-bed homes under $600k, email the best two to a client; three tool calls, six listings, a two-paragraph email), retold.
1. **Spreadsheet**: truncated query and email, three reviewers' notes in one cell, tool output as raw JSON; prices cannot be checked against the budget without an external formatter.
2. **Minimal UI** [figure not in extracted text: Fig 10-2]: one trace per screen, Good/Bad, comment, Next/Previous.
3. **Advanced UI** [figure not in extracted text: Figs 10-3 to 10-5]: tool-call panels; email rendered with price/location highlighted; tags (Tone Mismatch, Missing Budget, Hallucinated Feature); trace ID and pipeline version; hotkeys. The core check: do tool returns meet the budget, did the agent pick the right listings, does the email report them faithfully [B10-063].
4. **Group findings**: the "investor" cluster shows 4 of 5 emails padded with pleasantries (systematic tone gap); a semantic cluster on affordable condos near good schools shows HOA fees ignored and school distance quoted instead of ratings; semantic search finds other unsolicited-advice emails in different words.
5. **Sampling lesson**: a guardrail and thumbs-downs catch the advice problem; a confused school district slips past every signal, so it never enters the failure-driven pool and only review of traces rated fine can find it.

## Key Takeaways
1. Keep humans on a regular sample, inside normal engineering work [B10-001, B10-042].
2. Readable trace view; hotkeys first, then structured tags and clustering [B10-004, B10-016, B10-051].
3. Keep the all-traffic baseline alongside targeted draws. Sample automated passes to find missed failures, and include a rule-based voter when sampling disagreements [B10-034, B10-037, B10-058, B10-059].
4. Allow Defer and label revision; show operational signals for agents [B10-021, B10-026, B10-052].
5. Close the loop: golden set, judge calibration, bugs, prompt revisions [B10-045, B10-046, B10-061, B10-070].

## Connects To
- **Ch 3**: open/axial codes become notes and failure tags. **Ch 4**: alignment and criteria drift, made repeatable by the tool [B10-067]. **Ch 5**: human labels recalibrate or replace judges. **Ch 9**: CI golden sets fed by reviewed failures. **Ch 11**: aggregate trace analysis.

## Data-agent lens (ADAPTATION)
- ADAPTATION, Mode B: render a text-to-SQL trace as question → collapsible panel per SQL statement with result preview → answer with numbers, date ranges, filters and units highlighted [B10-004, B10-017].
- ADAPTATION, Mode B: failure tags from the axial taxonomy (wrong join, wrong grain, missing filter, wrong time window, hallucinated column); Pass/Fail/Defer first, tags after Fail, rationale on Fail, labels editable [B10-009, B10-018, B10-026].
- ADAPTATION, Mode B. For overall quality, sample uniformly across all production queries. Separately sample queries that passed every automated check to look for undetected errors, such as a wrong billing period in executable SQL. Label each draw's origin. SQL errors, unexpected empty lookups and thumbs-downs can guide diagnosis. A reconciliation check that disagrees with a judge can flag an uncertain trace [B10-030, B10-037, B10-058, B10-059]. Reviewed failures can supply regression cases. Repeated human disagreement with a judge's passes should prompt a review of the judge [B10-045, B10-046].
- ADAPTATION, Mode B: operational signals = queries issued, retries, tables touched, tokens, cost, step latency; cluster by metric family to find systematic gaps (e.g., every retention question using the wrong cohort) [B10-052, B10-039].
- **ADAPTATION** — Mode A deliberately departs from the review interface’s Defer option because a runtime gate must block an unverified number. In [`data-agent-selfcheck`](../../../data-agent-selfcheck/SKILL.md), score each of the 23 checks PASS or FAIL. When the trace cannot settle a check, mark it FAIL and name the missing evidence. Any open N-class FAIL gives `NO VALID ANSWER`. If only T-class checks still fail, use `REPORT WITH CONDITIONS` and name each failed check beside the value. If all checks pass, use `REPORT`.
- ADAPTATION, Mode A: each reported number should trace to a specific query result; flag redundant query loops and retrieved results that never reach the answer [B10-052, B10-063].
