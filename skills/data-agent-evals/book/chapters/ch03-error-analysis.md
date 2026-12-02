# Chapter 3: Error Analysis

## Core Idea
Error analysis is the **Analyze** step of the Analyze-Measure-Improve lifecycle. Gather roughly 100 traces, read each one whole, jot a free-form note on its first failure (open coding), cluster the notes into an application-specific **failure taxonomy** (axial coding), then relabel every trace with one 1/0 column per mode to get prevalence. The taxonomy is the key output. It should match the failures users actually experience, or evaluators built on it measure the wrong things, and it keeps changing: refine for 2-3 rounds, then come back with fresh data. [B03-003, B03-056, B03-057]

## Frameworks Introduced
- **Analyze step of Analyze-Measure-Improve**: see what the system really does and where it breaks, before any measuring or fixing.
  - How: bootstrap traces, open coding, axial coding, structured labeling, iteration (order from section headings; Figures 3-1/3-2 [figure not in extracted text]).
  - Leave the phase with three things: annotated traces, a clustered taxonomy, and first counts per mode (should). [B03-056]
  - No single procedure is correct. You may weight the stages to suit your team and how hard the app is to evaluate, but avoid the pitfalls listed under Anti-patterns. [B03-062]
- **Open coding, then axial coding** (taken from grounded theory and applied loosely, not as the full method):
  - Open coding: per trace, write a short free-form note (a phrase or a couple of sentences, any format). Categories should emerge from the data, not from a list you start with (should). [B03-024]
  - A quick note might flag a wrong output, a surprising action or behavior that feels off. Each can point to a failure mode (may). [B03-058]
  - Judge from the user's side: were they served, and did the reply answer the ask? Record what is wrong. Do not diagnose causes or plan fixes yet (should). [B03-025]
  - Axial coding: cluster similar codes into higher-order recurring modes (should). Split look-alikes whose causes and fixes differ (should). Treat the first pass as provisional (heuristic). [B03-032, B03-033, B03-034]
  - End axial coding with distinct modes, each with representative examples to anchor later labeling (should). [B03-039]
  - **Why it works**: trace-grounded categories surface costly app-specific errors; skipping them yields evaluators on generic labels.
- **Indirection for synthetic data: dimensions, then tuples, then queries**:
  - Without traces, build a synthetic query set first, then run the app on it (should). Do not just ask an LLM for "user queries for my app": you get repetitive queries that probe one capability and hide whole failure classes (should). [B03-010, B03-011, B03-012]
  - Choose dimensions that describe where the app is likely to fail. If those are unclear, try using the product or observing a few users [B03-013]. Product managers and user feedback can also suggest dimensions [B03-014].
  - Begin once you have 3 sufficiently diverse dimensions and add more later (heuristic). Hand-write about 20 tuples, asking experts or reading real queries if unsure, then scale with an LLM to 100+ (heuristic). [B03-015, B03-016]
  - Keep tuple generation and query generation as two separate prompts (should). An example tuple prompt can list allowed values per dimension, fix the output format, and ask for varied, non-duplicate combos (may). [B03-018, B03-019]
  - Vary along dimensions that matter. Include ambiguous requests, for example, or you will never see the failures only ambiguity triggers (should). [B03-060]
  - Filter hard: drop awkward or off-target queries and regenerate until ~100 good, diverse ones remain (should). [B03-020]
  - Alternative: a deep set of 10-20 hand-crafted queries works if you keep enriching it and iterate on it (may). [B03-017]
- **Saturation**: the stop signal is the point where new traces stop yielding new error categories. Start near 100 traces, keep going while new types appear (heuristic). Complex multi-tool agents may need more traces than simple apps, which saturate earlier (heuristic). Two serious rounds of open coding plus reannotation often get close to theoretical saturation, and more passes over the same data pay less and less (heuristic). [B03-004, B03-005, B03-047]
- **Structured labeling matrix**: traces x modes with 1/0 cells.
  - Relabel traces against the complete list of modes. If an LLM helped group the open codes, verify that reviewers apply the resulting definitions consistently to every trace (must) [B03-040].
  - Match the observations in each open code to the applicable modes. In tr-044 the reviewer recorded both a missed budget limit and a tone problem, so both columns are marked. [B03-061]
  - Use one binary column per mode (should). [B03-042] To help choose where to focus, you can calculate the share of traces with a given mode, overall or by dimension (may). [B03-043]
  - Adjust or split definitions when traces do not fit cleanly (may). [B03-044]
- **First-failure vs targeted exhaustive labeling**: start with the first failure you see. A single upstream error can explain several later symptoms [B03-026]. First-failure labels can miss other modes that appear later. To measure a particular fix, revisit the traces for every occurrence of that mode [B03-049]. Experienced reviewers may choose to label all failures from the start [B03-050].

## Key Concepts
- **Query**: raw input text, from a person or an automated source.
- **Trace**: the full ordered record of one run: every LLM message, tool call, tool return and the final response.
- **Agentic system**: the LLM picks next actions, calls tools and consumes their outputs until done.
- **Dimension / tuple**: an axis of variation / one value per dimension.
- **Open code / axial code**: a raw per-trace observation / a higher-order category grouping such observations.
- **Failure mode / failure taxonomy**: one recurring, defined error type with examples / the full set, which becomes the team's shared vocabulary.
- **Hallucination**: content not grounded in the input but presented as fact.
- **Likert scale**: a 1-5 style rating; noisy without a detailed rubric.

## Mental Models
- **Think of a trace as a crime scene, not a list of steps.** A step that looks fine on its own can still cause a wrong answer, so judge the whole trace and find where the problem starts. Do not log later symptoms as separate failures (should). [B03-001]
- **Think of one trace as one draw from a nondeterministic process.** If a failure seems intermittent, rerun the query several times to estimate its frequency (should). [B03-002]
- **Human taste opens, LLM help clusters.** Write the open codes yourself, because deciding what counts as a failure takes your judgment (should). An LLM may help cluster codes you already wrote: give it the codes plus traces, ask for a few titled, one-line-defined groups, and tell it to invent no new types. [B03-036, B03-037]
- **Use lenses when stuck, not boxes.** If you can't name what is wrong, you may check temporarily for known types: hallucination, or for text-to-SQL, malformed queries and incorrect joins. Do not force traces into these types. [B03-030]
- **Force the call.** You may give each trace a holistic acceptable/unacceptable verdict. Choosing a side even on borderline cases sharpens your definition of failure. [B03-029]

## Anti-patterns
- **No traces yet, analysis anyway**: error analysis cannot begin without a trace dataset (must). [B03-003]
- **Unrepresentative inputs** (the most common early mistake): the query set should reflect real diversity and difficulty, or traces show no serious failures or the wrong ones (should). [B03-051]
- **Thin production sample**: prefer production traces when you have them (should). [B03-006] Aim to cover varied features and input types. Options include random sampling for small sets or sampling across embedding or keyword clusters for large sets (may). [B03-007] Add bad-experience sessions such as thumbs-down, repeated rephrasing, or switching channels (should). [B03-008] If domain experts are available, ask which queries are hardest (should). [B03-009]
- **Grouping while open coding**: keep notes raw and do the sorting in axial coding (must). [B03-028]
- **LLM-generated taxonomy from scratch**: never do it. LLM priors favor generic buckets and miss app-specific failures (must). [B03-035]
- **Generic research labels or vendor metrics in place of open coding** (hallucination, instruction following, verbosity): these miss the damaging app-specific errors (should). [B03-052]
- **Blind trust in LLM groupings or labels**: the LLM knows neither your system nor your fixes. Rename, merge and split yourself (should), and review any LLM-assigned labels (must). [B03-038, B03-041]
- **Likert scales in early annotation** without a detailed rubric: use binary present/absent per mode instead (should). [B03-053]
- **Freezing the schema too early**: let annotations and modes evolve as edge cases appear (should). [B03-054]
- **Outsourcing labels to non-experts**: involve domain experts, and if the tools are clunky for them, build simpler ones (should). [B03-055]
- **Re-reading a static dataset forever**: two or three rounds often help [B03-045]. Refine categories by merging indistinguishable ones and splitting those with different causes [B03-046]. Revisit the analysis on fresh traces after a fix, launch or change in usage [B03-048].

## Code Examples
Own minimal code, not from the book. It turns the labeling matrix into prevalence and slices it by a synthetic dimension. [B03-042, B03-043]
```python
import pandas as pd

# one row per trace; one 0/1 column per failure mode; dims kept for slicing
df = pd.DataFrame({
    "trace_id": ["t1", "t2", "t3", "t4"],
    "scenario": ["exact", "ambiguous", "ambiguous", "exact"],
    "missing_filter": [1, 0, 1, 0],
    "wrong_join":     [0, 1, 0, 0],
})
modes = ["missing_filter", "wrong_join"]
print(df[modes].mean().sort_values(ascending=False))   # prevalence per mode
print(df.groupby("scenario")[modes].mean())             # prevalence by dimension
```
- **What it demonstrates**: prevalence is just the column mean of a 0/1 matrix. The groupby is the "slice by dimension" step.

## Reference Tables
| Artifact | Columns / content | Strength |
|---|---|---|
| Trace export | Complete record: every LLM step, tool call, input and output. Completeness beats format | should [B03-022] |
| Annotation sheet | One row per trace; query, intermediate steps, final output | may [B03-023] |
| Open-code table | trace ID, trace or summary, first-failure note, optional verdict column | may [B03-059] |
| Open code style | short, informal, lowercase OK, readable by a teammate without the trace | should [B03-027] |
| Label matrix | trace ID, open code, one 1/0 column per mode | should [B03-042] |

| Threshold | Value |
|---|---|
| Starting traces | ~100; saturation decides [B03-004] |
| Saturation example | of 60 traces reviewed, the last 20 reveal no new modes: likely saturated [B03-004] |
| Open-coding stop | >=20 problematic traces labeled AND no new modes (heuristic) [B03-031] |
| Dimensions to start | 3 [B03-015] |
| Hand tuples / scaled set | ~20 / 100+ [B03-016] |
| Refinement rounds | 2-3 [B03-045] |

## Worked Example
Real estate CRM assistant (Tables 3-1, 3-2).
1. **Dimensions**: Feature {property search, market analysis, scheduling, email drafting}; Client persona {first-time homebuyer, investor, luxury buyer}; Scenario {exact match, ambiguous, shouldn't be handled}.
2. **Tuple to query**: (property search, investor, ambiguous) becomes a vague request for showings of "good" properties in a county. (first-time buyer, specific) becomes a 3-bed, sub-$600k, pet-friendly search near downtown.
3. **Predict first**: before running, you may note for each query what you expect and where it will break, then compare with the real traces to expose hidden assumptions. [B03-021]
4. **Open codes** (paraphrased kinds from Table 3-1): requested filter dropped from SQL; blocked calendar slot proposed; wrong-persona email tone; listing facts contradicting the retrieved record; ungrounded price advice; a "quick summary" answered at length; a draft request that ended in an actual send.
5. **Axial**: ignored budget and missing bedroom count merge into *violation of user constraints*. Invented property features and invented client activity need separate labels, *hallucinated listing metadata* and *hallucinated user actions*.
6. **Matrix**: five traces (tr-041 to tr-045) across Missing constraint, Inappropriate tone, Wrong tool, Hallucinated fact. tr-044 carries two modes. Missing constraint = 2/5 = 40%, Inappropriate tone = 2/5 = 40%.
7. **Round 2**: a new mode, *location ambiguity errors*, appears and is added.
8. **Exhaustive caveat**: tone problems often follow a missed constraint, so first-failure labels undercount tone. Label all tone instances before you claim a tone fix worked.

## Key Takeaways
1. Start error analysis with production traces when available. A random sample can cover a small set. For a larger set, grouping by query type can improve coverage. Include bad-experience sessions to look for failures. Without production traces, use dimension-driven synthetic queries. [B03-003, B03-006, B03-007, B03-008, B03-012]
2. Read each whole trace from the user's perspective. Start with the first failure you observe [B03-001, B03-025, B03-026]. See the targeted labeling exception above [B03-049].
3. Humans open-code. LLMs may help cluster existing codes or assign labels, never invent the taxonomy, and a human reviews the result. [B03-035, B03-036, B03-038, B03-041]
4. In early annotation, prefer binary per-mode labels over Likert scales without a rubric. Prevalence from the 1/0 matrix can help you decide where to focus. [B03-043, B03-053]
5. The taxonomy is living: stop at saturation and refresh with new data after changes. [B03-047, B03-048]

## Connects To
- **Ch 1**: Figure 1-2 illustrates the Analyze-Measure-Improve lifecycle.
- **Ch 4**: annotator alignment and keeping the taxonomy accurate.
- **Measure chapters**: evaluators per failure mode; exhaustive labels enable before/after.
- **Grounded theory** (Glaser and Strauss; Strauss and Corbin): source of open/axial coding.

## Data-agent lens (ADAPTATION)
- ADAPTATION (Mode A): trace each reported figure to its inputs. If a broken join duplicates invoices, flag totals that aggregate those rows. An independent query may support a customer count, but an unresolved N-class failure from the join gives the current answer `NO VALID ANSWER`. [B03-001, B03-026]
- ADAPTATION (Mode A): these questions can guide individual checks across the four dimensions. Does the metric have an agreed scope? Are the operation and data authorized, with any required confirmation obtained, and does the SQL implement the request? Are result sizes and joins plausible? Can the stated figures be read or recomputed from the results? An execution error may leave a figure without evidence. [B03-030, B03-053, B08-003, B08-054, B07-037]
- ADAPTATION (Mode A caveat): a fixed checklist is a set of lenses, not a taxonomy. The book warns that generic categories miss app-specific failures, so refresh Mode A checks from Mode B taxonomies. [B03-035, B03-052]
- ADAPTATION (Mode B): suggested dimensions are question intent (lookup / trend / comparison / root-cause), data domain or table family, and scenario clarity (exact / ambiguous / unanswerable). The last maps to the book's three scenario values. [B03-012, B03-060]
- ADAPTATION (Mode B): exported traces should include generated SQL, execution results or errors, and the final narrative. [B03-022]
- ADAPTATION (Mode B): example root-cause splits are wrong join vs missing filter vs wrong metric definition vs hallucinated number in the narrative. Each needs a different fix. [B03-033]
- ADAPTATION (Mode B): before measuring a fix, switch that mode to exhaustive labeling and rerun the analysis after schema or data changes. [B03-048, B03-049]
