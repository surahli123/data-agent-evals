# Chapter 0: Preface

## Core Idea
LLM pipelines need their own style of evaluation: their outputs are subjective, context-bound and multifaceted, so a single pass/fail test or classic ML validation does not capture them. The book answers with an iterative Analyze-Measure-Improve loop, and it separates durable principles (stable across models) from implementation techniques (which age fast). The Preface is a framing chapter: it names frameworks that later chapters define, and it has no formulas, thresholds or code.

## Frameworks Introduced
- **Analyze-Measure-Improve lifecycle**: the book's core loop for LLM pipeline evaluation. [B00-008, B00-009, B00-010, B00-011]
  - When to use: any time you must decide whether a pipeline is good enough, where it breaks, and what to change.
  - How:
    1. *Analyze*: study the pipeline on representative data and name its failure modes. [B00-008]
    2. *Measure*: turn those failure modes into automated evaluators that count them. [B00-009]
    3. *Improve*: change the system only on the strength of that evidence, not intuition. [B00-010]
    4. Repeat the Analyze-Measure-Improve cycle. [B00-011]
  - Why it works (our reading; the Preface gives no rationale): measurement targets failures you actually observed. Likely failure mode (inference): skipping Analyze and measuring generic qualities that do not match your failures.
- **Three framing questions**: the Preface asks whether the pipeline is adequate, where it fails and how to improve it systematically. [B00-031]
- **Durable principles vs fast-moving techniques**: two layers of eval knowledge. Anchor process design on the principles and treat techniques as swappable parts. [B00-019]
  - Principles (all stated as things to do): define good output for your use case [B00-001]; break quality into observable dimensions [B00-002]; build datasets that match real use [B00-003]; analyze errors before changing the system [B00-004]; compare each change to a baseline [B00-005]; pair automated checks with human judgment [B00-006]; route eval results back into improvement [B00-007].
  - Techniques (listed as current options, not directives): AI-assisted error finding and grouping [B00-021]; sampling traces for human labels [B00-022]; a task-specific LLM judge that is written and then validated [B00-023]; agent-proposed eval cases [B00-024]; choosing where a human reviews or overrides [B00-025].
  - Likely failure mode (inference, not stated): hard-wiring a technique into the process as if it were a principle, then being stuck when tooling improves.
- **Three Gulfs model**: named only, as the book's account of why LLM evaluation is hard. Defined in Part I (Ch 1-2).
- **Book map onto the lifecycle**: see the Reference Tables below. [B00-029]

## Key Concepts
- **LLM pipeline**: the application that embeds LLM calls (support bots, content generation, decision support, extraction); it is the unit being evaluated.
- **Application-centric evaluation**: the book's stated scope; it asks whether your pipeline works for your use case, not how a model ranks on public benchmarks. Heuristic scope fact, not a command. [B00-016]
- **Failure mode**: a way the pipeline goes wrong, identified during Analyze. [B00-008]
- **Automated evaluator**: a check that gives a quantitative measure of an identified failure [B00-009]. An LLM judge is one example. [B00-023]
- **LLM-as-judge**: an LLM used as an evaluator; the Preface lists writing and validating one per task as a technique, with the how-to deferred to the Measure chapters. [B00-023]
- **Trace**: a record of one pipeline run; used undefined here, as the thing sampled for human labeling. [B00-022]
- **Baseline**: the reference run every change is compared against. [B00-005]
- **Example P-1**: the book's marker for a text example that recurs across chapters.

## Mental Models
- Think of a response as a vector of verdicts, not one bit. Accuracy, contextual fit and completeness can each fail while the others pass. [B00-012]
- An answer can sound convincing even when its facts are wrong. [B00-013]
- Use "did it answer every part?" as its own check, separate from "is what it said right?". [B00-014]
- Think of the book's technique advice as a dated snapshot, roughly six to twelve months behind practice; recheck tool-dependent advice against what current models can do. [B00-020] The authors point to their live course as the place they keep current; treat the printed technique list as a starting point. [B00-034]

## Anti-patterns
- **Testing an LLM pipeline like deterministic software**: subjective judgments, context and partial answers make evaluating an LLM pipeline different from conventional testing or ML validation. (heuristic) [B00-015]
- **One-dimension pass = correct**: an answer can be accurate yet unfit for the context, convincing yet false, or mostly-but-not-fully responsive. (heuristic) [B00-012, B00-013, B00-014]
- **Changing the system before error analysis**: fixes aimed at guessed failures rather than observed ones. [B00-004, B00-010]
- **Automated-only or human-only evaluation**: the book lists combining automated checks with human judgment as a principle. [B00-006]
- **Benchmark-only model choice**: careful, this is an inference, not an anti-pattern the book states. The book only lists benchmark-only comparison as out of scope and, for model choice, points to prototyping on your own application and data. (heuristic) [B00-018, B00-017]

## Code Examples
The Preface has no code. Own sketch of the lifecycle skeleton (not from the book), showing where each principle sits:

```python
def run_round(pipeline, dataset, evaluators, baseline_scores, propose_change):
    # Analyze: dataset should mirror real usage; failures come from reading traces
    traces = [pipeline(x) for x in dataset]
    # Measure: each evaluator scores one observable dimension, not "overall quality"
    scores = {name: sum(ev(t) for t in traces) / len(traces)
              for name, ev in evaluators.items()}
    deltas = {}
    for name, score in scores.items():
        previous = baseline_scores.get(name)
        deltas[name] = None if previous is None else score - previous
    return scores, deltas, propose_change(traces, deltas)
```
- **What it demonstrates**: one dimension per evaluator [B00-002], comparison to a baseline [B00-005], and the output feeding the next round [B00-007, B00-011]. A new evaluator can score the baseline version on the same cases. Until then its delta is `None` (unavailable). In Measure, evaluators quantify the failures identified in Analyze [B00-008, B00-009].

## Reference Tables

**Book parts vs lifecycle phase** (the authors strongly recommend reading Ch 1-2 first, since later parts build on them) [B00-029]

| Part | Chapters | Phase | Topics |
|---|---|---|---|
| I Foundations | 1-2 | (setup) | why LLM eval is hard; Three Gulfs; core vocabulary |
| II Analyze | 3-4 | Analyze | error analysis via qualitative coding; collaborative evaluation |
| III Measure | 5-8 | Measure | automated evaluators incl. LLM judges; RAG, multi-turn, tool calling, agentic systems |
| IV Production & Improvement | 9-12 | Improve | CI/CD, monitoring, review interfaces, accuracy and cost work, model cascades |

- Collaborative evaluation (shared quality understanding across a team) is a Part II topic, described not prescribed here. [B00-027]
- CI/CD, monitoring and human-review interfaces are Part IV topics; the Preface lists them and gives no directive about production. [B00-028]
- Part III covers evaluation for multi-turn conversations, RAG, tool use and agentic systems. (heuristic) [B00-026]

**Reader routing** (optional guidance)

| Reader | Where the authors say value concentrates |
|---|---|
| Product manager | error analysis, collaborative evaluation, the strategic lifecycle view [B00-032] |
| Engineer | implementation detail, code, production deployment [B00-032] |
| Less comfortable with code/math | may concentrate on how the evaluation process works and how to apply it [B00-030] |

**Out of scope for this source** (do not cite the book for these)

| Topic | Note |
|---|---|
| Foundation-model benchmarking (e.g., MMLU, HellaSwag) | not covered [B00-016] |
| Training or fine-tuning models from scratch | not covered [B00-033] |
| Model comparison on benchmarks alone | not covered; book's pointer: prototype with your app and data, then test each candidate against your requirements [B00-017, B00-018] |

## Worked Example
The Preface gives no case study, only three illustrative failure shapes. Restructured as a grading sheet for a single response, scored per dimension [B00-012, B00-013, B00-014]:

| Dimension | Failure shape the Preface names | What a single "looks correct" check misses |
|---|---|---|
| Factual accuracy | persuasive-sounding but wrong | fluent prose hides a false claim |
| Contextual fit | factually right but inappropriate for the setting | a true answer to the wrong framing |
| Completeness | covers most, not all, of the question | the skipped sub-question |

Reading it (our framing, not a book rule): each row can fail while the others pass, so judging one row says little about the rest. The principles of defining "good" for the use case [B00-001] and splitting it into observable dimensions [B00-002] fit this shape. Deciding which rows a person must confirm, and when the system should hand off instead of answering, is a technique choice the book leaves open here. [B00-025, B00-006]

## Key Takeaways
1. Write down what "good" means for your use case, then break it into dimensions you can observe. [B00-001, B00-002]
2. Grade content per dimension. An answer can be accurate yet unsuitable, convincing yet wrong, or incomplete. [B00-012, B00-013, B00-014]
3. Analyze real-use failures first, measure them with automated evaluators, and change the system only on that evidence, in a repeating loop. [B00-003, B00-004, B00-008, B00-009, B00-010, B00-011]
4. Compare every change to a baseline, and close the loop back into improvement. [B00-005, B00-007]
5. Keep principles fixed and techniques swappable; expect the technique advice to lag current practice. [B00-019, B00-020]

## Connects To
- **Ch 1-2**: define the Three Gulfs and the foundations every later chapter assumes. [B00-029]
- **Ch 3-4**: the Analyze phase (error analysis, collaborative evaluation).
- **Ch 5-8**: the Measure phase, including how to write and validate LLM judges and architecture-specific evals. [B00-023, B00-026]
- **Ch 9-12**: production, review interfaces, improvement strategies.
- **Software testing / ML validation**: the Preface distinguishes both practices from evaluating LLM pipelines. [B00-015]

## Data-agent lens (ADAPTATION)
All bullets below are ADAPTATION: our mapping to text-to-SQL and analytics agents, not book content.
- ADAPTATION, Mode A. The worked example's three rows are a loose analogue of the four dimensions that organize Mode A's 23 checks. Under Answer faithfulness, factual accuracy means checking reported figures against the results, and completeness means covering each breakdown the user requested. Mode A adds a Metric definition check for the agreed population and time window. [B00-012, B00-013, B00-014]
- ADAPTATION, Mode A: "define good" becomes pinned metric definitions written before the query, split into binary yes/no items the host agent can check. [B00-001, B00-002]
- ADAPTATION, Mode A: record FAIL for any check the trace cannot settle and identify the missing evidence. An unresolved N check blocks the value. If only T checks remain open, report the value and name those checks. Human review is one option when the agent needs additional judgment or evidence. [B00-025, B00-006]
- ADAPTATION, Mode B: the harness is one Analyze-Measure-Improve round per iteration, on traces from real analyst questions, with a stored baseline run. [B00-003, B00-005, B00-008, B00-009, B00-010, B00-011]
- ADAPTATION, Mode B: start by reviewing current failures when considering a change to a prompt, schema documentation or few-shot examples. [B00-004, B00-007]
- ADAPTATION, Mode B: AI-assisted error grouping, trace sampling and agent-proposed SQL cases are optional components [B00-019, B00-021, B00-022, B00-024]. Another option is to build and validate an LLM judge for the SQL task. [B00-023]
- ADAPTATION, Mode B: for picking the model behind the agent, prototype on your own warehouse and question set rather than public leaderboards. [B00-017, B00-018]
- ADAPTATION, scope: the chapters on tool use and agentic systems may help with multi-step report agents. [B00-026]
