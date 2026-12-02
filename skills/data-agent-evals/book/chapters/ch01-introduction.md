# Chapter 1: Introduction

Strength tags: **must / should / may / heuristic** follow the book's own force. Rule ids in brackets point to `rules.tsv`.

## Core Idea
Evaluation has two halves: finding *how* an LLM application fails (qualitative) and *how often* (quantitative); results should be interpretable and actionable [B01-006, B01-007]. It asks whether the agent is adequate and where it fails [B01-060]. The chapter supplies two tools for this: the **Three Gulfs** (diagnose where a failure comes from) and the **Analyze-Measure-Improve** loop (find, size, fix, repeat). The chapter is a map for the rest of the book.

## Frameworks Introduced
- **Three Gulfs of LLM Application Development** (adapted from Shankar et al. 2025, after Norman 1988) [figure not in extracted text: Figure 1-1 layout]
  - When: any failure that needs a fix.
  - How: diagnose the gulf, then pick the fix that fits it *should* [B01-021]; the dominant gulf sets the app's evaluation strategy *heuristic* [B01-030].
  - **Gulf of Comprehension** (developer vs data): you do not know what real inputs look like or how the system behaves on them. Covers outputs too.
    - Know real inputs, messy cases included, before designing prompts *should* [B01-022]; learn recurring success and failure patterns so a few good outputs do not fool you *should* [B01-023]; characterize inputs and outputs at scale instead of reading everything *should* [B01-025].
    - Rare-but-recurring failures still matter: they make the product feel unreliable. *heuristic* [B01-024]
  - **Gulf of Specification** (developer vs agent): intent is only partly captured in the prompt or agent logic.
    - Make every task-relevant choice explicit (format, which field/representation counts, implicit vs explicit scope, length); otherwise the model guesses and guesses drift between runs. *should* [B01-026]
    - Tie those expectations to the data the agent will really receive. *should* [B01-027]
    - Assume natural-language instructions leave gaps; small wording gaps can swing behavior a lot. *heuristic* [B01-058]
  - **Gulf of Generalization** (data vs agent): even with good comprehension and a clear prompt, the model applies instructions inconsistently.
    - Unavoidable however advanced the model: some inputs will always get wrong output. *heuristic* [B01-028]
    - They mostly surface only under the full variety of real inputs. *heuristic* [B01-029]
    - A wrong entity under a clear instruction may come from bias toward names seen in training (offered only as a possibility). *heuristic* [B01-062]

- **Analyze-Measure-Improve lifecycle** [figure not in extracted text: Figure 1-2 cycle labels]
  - When: the standing process, in development and production.
  - How:
    1. **Analyze**: read real traces and ask users or domain experts how they recognize a correct response. List the failure modes before measuring their frequency. *should* [B01-037, B01-038] One reading session usually exposes all three gulfs at once, so Analyze is not comprehension-only. *heuristic* [B01-039]
    2. **Measure**: fix obvious specification gaps directly and aim measurement at generalization failures. *should* [B01-040] Clarify the prompt first so the measured rate reflects generalization, not a missing requirement. *heuristic* [B01-059] For each failure mode, estimate its frequency and ask whether that frequency is acceptable for real use. *should* [B01-041] Build automated evaluators (code rules or an LLM judge) that score traces with no human in the loop. *should* [B01-043] The rate separates an occasional annoyance from a systemic defect. *heuristic* [B01-044]
    3. **Improve**: decide from what Analyze and Measure found; specification gaps usually get a prompt or agent-logic fix. *should* [B01-045] Generalization failures may need heavier levers: more examples, better retrieval, fine-tuning on labels. *may* [B01-046] Or redesign so a deterministic source (e.g. metadata) supplies the value instead of LLM parsing. *may* [B01-047] Chapter 12 groups these options by effort, from a prompt edit to changing the model. *heuristic* [B01-061]
    4. **Loop**: push results back into the next Analyze round. *should* [B01-052] Each pass tells you which gulfs dominate and how much rigor the app needs. *heuristic* [B01-048]

- **Evaluation integration modes**
  - Monitoring: background checks for drift or degradation. *may* [B01-010]
  - Guardrails: checks on the critical path that block, retry or fall back. *may* [B01-011]
  - Improvement mechanisms: labeled training data, few-shot examples, failure cases that motivate architecture changes. *may* [B01-012]
  - Model migration: compare model versions to decide when to switch. *may* [B01-013]
  - Purposes served: catching errors, keeping user trust, enforcing safety constraints, tracking behavior over time and steering improvement. *heuristic* [B01-055]

- **Evaluation across LLM lifecycle stages**: pretraining (intrinsic: perplexity, scaling-law loss), post-training (provider benchmarks: QA, reasoning, safety/bias, coding), application (your goals, your data). No single framework spans all three. *heuristic* [B01-057]

- **Agent vs application**: the agent reasons, calls tools and emits output; the application is UI, database, API and infra around it. The split helps attribute a failure; the book itself covers agent-level evaluation. *heuristic* [B01-001]

## Key Concepts
- **LLM agent**: the LLM-driven component, from one tool-less call to a multi-tool loop.
- **Trace**: complete per-request record of the agent's actions.
- **Failure mode**: a recurring, named way the system goes wrong, found in Analyze.
- **Specification failure** vs **generalization failure**: requirement unstated vs stated but not followed.
- **Perplexity**: mean negative log-likelihood per held-out token; lower is better.
- **"Vibes are off"**: output that is factually right yet inappropriate.

## Mental Models
- **Triage by gulf, then act** [B01-033, B01-049, B01-050, B01-051]:
  - Inputs or behavior not yet understood -> comprehension -> read more traces before changing anything. *should*
  - Requirement never stated -> specification -> rewrite prompt/agent logic until explicit. *should*
  - Requirement stated, still fails on some inputs -> generalization -> measure frequency, then consider stronger levers. *should*
- **Shared vocabulary**: in team debugging, say "specification failure" or "generalization failure" instead of "the model isn't working". *heuristic* [B01-032]
- **Rigor follows stakes and user agency**: ask, per gulf, whether users can state needs precisely and spot bad output themselves *should* [B01-034]; raise rigor where they cannot or where errors are costly *should* [B01-036]; for low-agency users the app may ask clarifying questions *may* [B01-035]. Early on, informal checks are fine; production wants defined rubrics and systematic sampling. *heuristic* [B01-008]
- **Metric vs judgment**: compute a number for objective qualities (e.g. share of results meeting stated constraints); use expert or team ratings for clarity, tone, usefulness. *may* [B01-056] One app usually needs several evaluations, one per quality dimension. *should* [B01-009]
- **Not classic testing, not classic ML**: outputs vary across runs and there is no formal spec *heuristic* [B01-004]; accuracy/F1 alone do not fit open-ended output *heuristic* [B01-054].

## Anti-patterns
- **Shipping unevaluated**: Air Canada's chatbot invented a bereavement-refund policy a customer relied on; a systematic check of common policy questions could have flagged it. *heuristic* [B01-002]
- **Stopping at launch**: prelaunch evaluation and production monitoring catch different problems; do both. *should* [B01-003] Requirements only clarify through contact with real outputs, so evaluation is iterative. *should* [B01-031]
- **Fluency taken as correctness**: watch for confident-but-wrong and right-but-inappropriate outputs. *heuristic* [B01-005]
- **Judging from a handful of traces**: a few examples mislead in either direction. *should* [B01-042] Passing a few test cases says little about real input variety. *heuristic* [B01-020]
- **Trusting leaderboards or perplexity for your app**: pretraining metrics do not show downstream usefulness *heuristic* [B01-014]; where an existing benchmark overlaps your task you can use it, but most apps are absent from leaderboards and need their own methods. *may / heuristic* [B01-017]
- **Outsourcing the definition of success**: application evaluation is tailored to your goals and data *must* [B01-016]; defining success, metrics and monitoring is the app team's job *should* [B01-018].
- **Analyzing before anything exists**: get a rough prototype running first, then analyze it. *should* [B01-053]
- **Accepting a vague objective at face value**: inspect real outputs to expose hidden choices (detail, format, exclusions). *heuristic* [B01-019]
- Aside: knowing the model's post-training method helps anticipate its error types. *heuristic* [B01-015]

## Code Examples
Own sketch (not from the book): triage failures by gulf, then rate generalization modes.

```python
def gulf_of(failure):
    if not failure["understood_inputs"]:
        return "comprehension"   # read more traces first
    if not failure["requirement_stated"]:
        return "specification"   # fix the prompt / agent logic
    return "generalization"      # measure, then stronger levers

def mode_rates(traces, evaluators):
    # evaluators: {mode: fn(trace) -> True if failure present}
    return {m: sum(map(bool, map(f, traces))) / len(traces)
            for m, f in evaluators.items()}
```
- Shows: diagnosis before counting; one rate per named failure mode [B01-033, B01-043, B01-009].

## Reference Tables

| Gulf | Gap between | Typical symptom | First move | Measure it? |
|---|---|---|---|---|
| Comprehension | developer and data | designing for an imagined input set | read more traces | not yet |
| Specification | developer and agent | format/scope/length varies run to run | make choices explicit | usually not; fix directly |
| Generalization | data and agent | clear instruction, still wrong on some inputs | automated evaluator | yes, rate per mode |

## Worked Example
Running case: an agent extracts the sender, summarizes the requests and categorizes incoming organizational email.
1. **Comprehension**: tidy samples miss forwards, quoted chains, multilingual signatures, PDF-pasted text. Possible effects: summarizing the quoted thread, treating the signature as the request, wrong name among several, dropped details, copied confidentiality boilerplate.
2. **Specification**: "get the sender and summarize the requests" leaves open bullets vs prose, display name vs address, implicit asks, length; runs disagree.
3. **Generalization**: with a clear header-based sender rule, the model still sometimes returns a public figure named in the body.
4. **Analyze**: batch review finds two modes: signature text leaking into summaries; main request omitted.
5. **Measure**: after clarifying the prompt, a boilerplate-phrase rule over thousands of outputs finds leakage in 8% (illustrative, not a threshold).
6. **Improve**: omitted requests trace to unspecified detail level, so ask for three short bullets (specification). Name confusion survives the clear prompt (generalization): labeled training data, or read the sender from metadata.

Other cases: support bot (comprehension: multilingual/typo queries; specification: apologizes instead of escalating; generalization: billing fine, product questions weak); stylist users cannot tell that casual-winter advice may not hold for a winter wedding (low agency) [B01-034].

## Key Takeaways
1. Name failure modes before counting; focus counting on what survives a clear prompt [B01-037, B01-040, B01-059].
2. Classify each failure by gulf; the fix differs by gulf [B01-033, B01-021].
3. Generalization error never reaches zero; measure its rate with automated evaluators, not impressions [B01-028, B01-041, B01-043, B01-042].
4. Raise rigor where users cannot catch mistakes or errors are costly; keep looping past launch [B01-036, B01-052, B01-003].

## Connects To
- Ch 2 prototype and first prompts; Ch 3 trace reading (Analyze); Ch 5 LLM-as-judge (Measure); Ch 9 production monitoring; Ch 12 improvement by effort. Norman (1988) inspired the gulf framing.

## Data-agent lens (ADAPTATION)
- ADAPTATION: Mode A (`data-agent-selfcheck`) runs before the host reports a number. An open N-class failure blocks the value. If only T-class failures remain, report the value and name those checks [B01-011]. Before deploying it as a hard guardrail, verify a false-alarm rate below 1% on passing production traces [B09-041].
- ADAPTATION: Mode A's core checklist targets the **Specification gulf** on its own output: were metric definition, time window, filters, grain and join path stated or silently assumed [B01-026, B01-050]? A fluent narrative around a number is not evidence the number is right [B01-005].
- ADAPTATION: data consumers are low-agency like the stylist's users: they rarely spot a wrong aggregate, so checks should be stricter [B01-034, B01-036]; on an ambiguous metric, Mode A may ask a clarifying question [B01-035].
- ADAPTATION: when the agent repeatedly misreads a definition, it can look up the value in schema metadata or a semantic layer [B01-047].
- ADAPTATION: Mode B (`data-agent-evals`) runs Analyze-Measure-Improve on text-to-SQL traces (question, SQL, result, answer): list failure modes first [B01-037], tag each as specification (ambiguous metric, missing date range) or generalization (wrong join under a clear spec, NULL mishandling, wrong dialect function) [B01-033], and focus evaluators on the latter [B01-040].
- ADAPTATION: in Mode B, favor code checks (execution success, result-set comparison, row counts), an LLM judge for subjective parts; one rate per mode [B01-043, B01-009, B01-041].
- ADAPTATION: comprehension means sampling the real question mix and messy schema (nulls, duplicate dimension tables, timezones), not demo questions [B01-022]. Ch 1 gives no thresholds or sample sizes.
