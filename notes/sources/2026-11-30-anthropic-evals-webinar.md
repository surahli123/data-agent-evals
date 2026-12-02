# Source note: "Evals for AI Agents: How to Get the Most Out of Every New Model" (Anthropic webinar)

- **Source**: Anthropic on-demand webinar (Goldcast), 2580 s, given by Anthropic applied-AI engineer @anmoltukrel with two colleagues in Q&A. URL: https://anthropic.ondemand.goldcast.io/on-demand/097d2ea4-05cc-4e8b-b41d-5041a744307f
- **Retrieved**: 2026-12-01 via `agent-reach read` (web channel, Jina backend). No sign-in needed. Raw auto-transcript (about 8k words, complete through closing remarks) is kept at `.work/sources/goldcast-transcript.txt` (gitignored, never commit).
- **Kind of source**: practitioner talk, not peer-reviewed. Slides were not captured; only the spoken transcript. The auto-transcript garbles some words (for example "emails" for "evals", "table" for "Fable").
- **Rule of use**: everything below is paraphrased. Ids `W-nn` are for citation if the owner admits this source. The book wins any conflict.

## Notes by talk chapter (start time)

### Why evals matter (144 s)
- **W-01** A silent agent failure: the agent tells the user an action was done but never called the tool that does it. Nothing errors and the reply reads well, so the failure is hard to spot from logs or user feedback alone.
- **W-02** Without measurement, a team either ships a new model on spot checks or waits weeks to gain confidence.

### Agentic evaluation framework (378 s)
- **W-03** Agent evals differ from single-turn golden-answer evals: the agent reasons, calls tools and changes state over several turns, so errors compound. Strong models may also take a wrong branch and recover. The talk concludes that checking text alone is not enough and recommends also checking the end state in the real system.
- **W-04** The loop: an incident becomes one task, tasks form a suite, each task runs as repeated trials, and the results drive a decision (ship, hold, tune). Add harder tasks as models improve.

### Building test cases (515 s)
- **W-05** A task = prompt + frozen starting state + conditions that must hold at the end. Freezing the input lets a rerun next month test only the agent, not data drift.
- **W-06** Write assertions in code wherever the right answer is deterministic. Pair a positive end-state assertion with a negative one; the talk's example is "refund issued" plus "not issued twice", because the first alone passes a double refund.
- **W-07** In the refund example the test checks the end state, not the reply wording; qualities like tone go to a separate judge-based eval.

### Evaluation set design (684 s)
- **W-08** Cluster incidents into distinct failure patterns and write a couple of tasks per pattern, not one task per ticket, so one frequent pattern does not dominate. Add tasks for failures you anticipate but have not seen (for example a new product line).
- **W-09** Aim for the smallest set that covers every failure kind you care about; around 50 tasks that include some real failures is called a good start.

### Eval harness testing (804 s)
- **W-10** Point the harness at the agent as deployed, with its production code, tools and prompts; a stripped-down copy measures something you never ship.
- **W-11** Run each task several times; agent behavior varies between runs.
- **W-12** Between runs the harness should change only what is under test (the model or a prompt), not the context passed in.

### Evaluation methods (918 s)
- **W-13** Three grader types: deterministic code (for example, does the expected row exist in the database), an LLM judge against a rubric for open-ended qualities, and human spot checks for hard tasks. A judge itself needs evaluating.
- **W-14** Write one assertion per reasoning step (inputs extracted, rule chosen, arithmetic, final answer) so a wrong final answer can be traced to the step that broke.
- **W-15** For tasks with no golden answer, write a rubric of specific yes/no criteria rather than a 1–100 score; this makes the judge more precise and more predictable.
- **W-16** Gate pass/fail on the outcome in the system, not on what the model says it did.

### Model selection criteria (1110 s)
- **W-17** Measure quality, cost and latency together when choosing a model. The weight depends on the task: offline research can trade latency for quality; customer-facing agents may accept a small quality loss for speed.

### Eval common pitfalls (1331 s)
- **W-18** Four common pitfalls: (a) testing something other than the real agent; (b) an unclean environment; the talk reports an internal case where the model scored better on some tasks because commit history from prior runs of that eval was still in the workspace; (c) grader errors, including grading in the same context as the agent ran in; (d) miscalibrated difficulty: a suite that always fails or sits at 100% is not informative.
- **W-19** Keep two suites: a capability suite with a deliberately low pass rate (the hill to climb) and a regression suite near 100% (the floor). A task that keeps passing in the capability suite moves to the regression suite, and harder tasks replace it.

### Model evaluation breakdown (1580 s)
- **W-20** A gap like 64% vs 71% on a small suite is often within run-to-run variance; repeated runs reduce the noise.
- **W-21** Do not stop at the aggregate; break results down by task type. The talk shows a third-party legal benchmark where one model's lead over the field varies widely by task type.

### Model upgrade playbook (1739 s)
- **W-22** Steps: point the harness at the new model with the same prompts, tools and graders; run the regression suite; run the capability suite; interpret with the per-task breakdown; decide (ship, hold, investigate, or tune prompts or context), weighing latency and cost as well as quality.
- **W-23** Prompts tuned for one model can behave differently on another, even within one vendor. Newer models may need less scaffolding; the talk reports that over-instruction hurt performance and that the Claude Code system prompt shrank by about 80% in a year.
- **W-24** Judge hygiene: binary criteria; hand-label some inputs; grade every model with the same judge on the same items; compare judge agreement with human raters.

### Action steps (1994 s)
- **W-25** Suggested first step: pull about 20 real production failures, wire them to the agent loop, run the newest models and read the regressions.

### Q&A (2097 s onward)
- **W-26** A common shortfall: LLM-as-judge output that no human reviews ("who watches the watcher"); keep a trusted golden set to fall back on.
- **W-27** Minimum viable start: about 20 tasks covering the failure-mode categories; panelists gave 20–100 as the range, depending on the product and traffic. High-traffic products can add online evals.
- **W-28** A smaller model that already saturates your evals needs no bigger replacement; fast product loops favor small models; costly-mistake offline batch work can afford big ones.
- **W-29** With no evals: log transcripts, describe what a successful result means for the user, turn 20–100 real tasks or failures into tests, then fill gaps with synthetic data.
- **W-30** For vague tasks, some teams evaluate how well the agent uncovers the unknowns before it starts, not only the end result.

## Relation to the book (first pass, not a fidelity check)

- Already covered by book rules in our skills: code checks where objective [B05-013]; multiple runs for nondeterminism [B09-004]; same pinned judge across versions [B09-009]; binary labels over scales [B04-029]; human labels to validate a judge [B05-038]; unchanged-prompt rerun and prompt stripping on upgrade [B09-065, B09-024]; golden set start of 20-50 [B09-020]; synthetic data to fill gaps [B03-003].
- Terminology clash to keep straight: the talk's "outcome" means the end state of the system the agent touched. The book's "final-outcome-only" warning [B08-005] is about scoring only end-to-end success and skipping per-stage scores. They are compatible: the talk also recommends per-step assertions (W-14).
- Not transferable as stated: W-07 skips reply wording in the refund example. For a data agent the reply carries the number, so answer faithfulness (Mode A dimension 4) stays.
