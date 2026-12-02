# Patterns: Evals for AI Engineers (Shankar & Husain)

Reference layer for `data-agent-selfcheck` (Mode A) and `data-agent-evals` (Mode B). Paraphrased. Tags keep the book's force: (must) / (should) / (may) / (heuristic). Ids → `.work/analyze/rules.tsv`. **ADAPTATION** = ours, not the book's.

## Analyze-Measure-Improve loop
**When to use**: always; every other pattern plugs into it.
**How**: Analyze: read representative traces, name failure modes, no counting yet (should) [B00-008, B01-037]. Measure: fix obvious spec gaps, build automated evaluators for the rest, ask if each rate is acceptable (should) [B01-040, B01-041, B01-043]. Improve on that evidence, then loop (should) [B01-045, B00-011].
**Trade-offs**: skipping Analyze gives evaluators for generic qualities that miss real failures [B03-052].

## Three Gulfs triage
**When to use**: on every failure, before picking a fix.
**How**: behavior not understood → Comprehension → read more traces. Requirement unstated → Specification → edit prompt. Stated yet violated → Generalization → measure, heavier levers (should) [B01-021, B01-033]. Fix spec failures first (must) [B12-002]; aim evals at generalization (should) [B05-005].
**Trade-offs**: evals on underspecified tasks measure mind-reading [B05-002]. Specify how the agent should handle ambiguity [B01-026, B02-032]. **ADAPTATION** — Mode A can use an agreed default for a metric, window or grain. When the choice of definition changes the answer, ask the user which definition to use. If the user cannot be reached, state the assumption beside the value.

## Dimension → tuple → query synthesis
**When to use**: no production traces yet; with no traces there is no analysis (must) [B03-003].
**How**: dimensions where the app likely fails, start with 3 (heuristic) [B03-015]; ~20 hand tuples, scale to 100+ (heuristic) [B03-016]; tuples and queries in separate prompts (should) [B03-018]; include ambiguous cases (should) [B03-060]; filter to ~100 good queries (should) [B03-020].
**Trade-offs**: direct "give me user queries" prompts are repetitive (should avoid) [B03-011]; validate on real logs [B07-045].

## Open coding → axial coding → label matrix
**When to use**: Analyze on ~100 traces.
**How**: one free-form note per trace on the first upstream failure, user's view (should) [B03-024, B03-026]. Cluster into modes; split look-alikes with different fixes (should) [B03-032, B03-033]. Relabel all traces, one 0/1 column per mode; prevalence = column mean (should) [B03-042, B03-043]. Stop at saturation (heuristic) [B03-004].
**Trade-offs**: first-failure labels undercount late modes; label exhaustively for modes under repair (should) [B03-049]. LLMs never invent the taxonomy (must) [B03-035].

## Annotation governance and agreement
**When to use**: before labels become gold.
**How** — A trusted domain expert can label the whole set when the workload and subject fit [B04-003]. For multiple annotators, start with 20–50 shared traces including borderline cases [B04-015]. Collect labels independently and compute a suitable agreement measure per criterion [B04-016, B04-011]. Use disagreements to repair the rubric [B04-040 to B04-044]. With two raters and complete binary labels, a typical target for judge validation is κ ≥ 0.6 [B04-018, B04-022, B04-032].
**Trade-offs**: percent agreement alone misleads (must avoid) [B04-020]; voting does not repair a rubric (must) [B04-045]. **ADAPTATION** — A personal agent's owner can supply gold labels when they know the domain and check their judgments against user needs [B04-005].

## Choosing metrics for a failure mode
**When to use**: each generalization failure left after the prompt fix.
**How** — Give a failure mode a dedicated check [B05-012]. Try both a reference-based metric and one that can run without gold [B05-006]. Use code for an objective property and aggregate what it measures [B05-013]. When interpretation is needed, use a different model as the judge (should) [B05-015] and have it return a binary verdict [B05-016]. Validate its judgments against human labels [B05-017, B05-053]. **ADAPTATION** — If only the agent's model is available, record the departure and compare its verdicts with human labels for signs of self-preference.
**Trade-offs**: judges carry position, verbosity, self-enhancement bias [B05-017]. **ADAPTATION**: for SQL, execute gold and generated queries and compare result sets.

## Judge prompt + disjoint splits
**When to use**: any judge you will rely on.
**How** — Scope the judge to one criterion, define its verdicts from observed failures and include clear examples of both labels [B05-018, B05-019, B05-020]. Choose a stable, machine-readable format for the verdict (should) [B05-021]. JSON with brief reasoning followed by a Pass or Fail answer is typical. Keep the three splits disjoint [B05-023]. A 10% train, 45% dev, 45% test allocation is one example [B05-026]. Refine the prompt using dev TPR/TNR [B05-030]. Reserve held-out labels for measuring a frozen judge. Keep them out of decisions about the current prompt [B05-025, B05-039]. When the data or model shifts, revalidate on fresh labels [B05-061].
**Trade-offs**: dev items in the prompt (must avoid) [B05-024] or dev accuracy quoted as real (must avoid) [B05-055] inflate trust.

## Corrected pass rate
**When to use**: reporting a judge-based rate on unlabeled traces.
**How**: Rogan-Gladen θ̂ = (p_obs + TNR − 1)/(TPR + TNR − 1), clipped to [0,1] (should) [B05-040]; bootstrap test pairs for a 95% CI (should) [B05-044]; weigh the estimate and lower bound against the release target, taking the stakes into account (should) [B05-048]. **ADAPTATION** — If the gate covers the whole stream, account for the production sample's own variability in that lower bound or report insufficient evidence (should) [B05-048].
**Trade-offs**: unusable when TPR + TNR − 1 ≈ 0 (should) [B05-041].

## Session-first multi-turn drill-down
**When to use**: conversational agents.
**How**: concrete binary session success (must) [B06-029]; turns only inside failed sessions (should) [B06-003]. Check if truly multi-turn (must) [B06-024] via a condensed single-turn repro (should) [B06-025], else N-1 prefix sampling (may) [B06-027]. Group by turn count, e.g., 2–4 / 5–9 / 10+ turns (should) [B06-038]; perturb passing sessions (may) [B06-041].
**Trade-offs**: turn-level scoring is costly and noisy [B06-049].

## Retrieval vs generation split
**When to use**: RAG. **ADAPTATION**: schema/metric-definition lookup is retrieval; the result set is context.
**How**: gold chunks per query (must) [B07-009]; retrieval alone first (should) [B07-007]; Recall@k for stage 1, NDCG@k for rerank (heuristic) [B07-022], NDCG beside recall (must) [B07-027]; faithfulness and relevance graded apart (should) [B07-034, B07-036]; cross retrieval × answer correctness (should) [B07-049].
**Trade-offs**: end-to-end alone hides the faulty stage (should avoid) [B07-042].

## Four-stage tool call + first-failure heatmap
**When to use**: multi-step tool agents, SQL agents included.
**How** — Decide which actions the agent may take independently before evaluating it (must) [B08-002]. Specify the authorized tools and argument ranges (should) [B08-059]. Score selection, arguments, execution and output handling separately [B08-006]. Check the argument schema before execution [B08-014]. Inspect empty results even when the arguments pass validation. A lookup for a nonexistent ID can fail silently this way [B08-016]. For each trace, locate the first failing state [B08-033] and count transitions into it in a heatmap [B08-034].
**Trade-offs**: final-output-only grading hides causes (should avoid) [B08-005]. **ADAPTATION** states: Intent → TableSelect → GenSQL → ExecSQL → InterpretResult.

## CI golden set + CD monitoring
**When to use**: once the agent changes over time.
**How**: CI for known modes, CD for unknown (should) [B09-001]; deploy gate on golden tests and judge evals (must) [B09-002]; 20-50 items to start (heuristic) [B09-020]; per-commit golden-vs-prompt leakage diff (should) [B09-019]; online judges async on 1-5% (heuristic) [B09-034] with corrected rates (should) [B09-035]; pin agent and judge versions (must) [B09-027, B09-048].
**Trade-offs**: a CI pass is a smoke test, not accuracy (should) [B09-005].

## Guardrails
**When to use** — Checks that run before an application releases an output.
**How** — Guardrails must be fast and have few false alarms [B09-037]. For example, a parser can check SQL syntax cheaply [B09-039]. Most guardrails should avoid the delay of another judge call [B09-038]. Define the response to each trigger [B09-046] and check that false alarms stay below 1% on passing traces [B09-041]. **ADAPTATION** — Mode A scores each check on its own evidence. A parser result can support a syntax check. Verifying metric meaning or a claim in the answer requires reading the trace.
**Trade-offs**: an over-firing guardrail is worse than none [B09-041].

## Blended review sampling
**When to use**: choosing what humans read.
**How**: blend random, uncertainty and failure-driven sampling (may) [B10-033], start 50/30/20 failure/uncertainty/random (heuristic) [B10-034]; ≥ 1 rule-based voter for disagreement (must) [B10-059].
**Trade-offs** — Flagged traces miss failures that the checks cannot detect [B10-032]. For an overall estimate, use the labeled uniform draw from all production traces [B10-037]. Draw also from automatically passed cases to examine missed failures [B10-058].

## EDA → confirmation gate
**When to use**: clusters, distributions, correlations.
**How**: aggregates are pointers, not failure modes (must) [B11-003]; read 20 (should) [B11-016], promote if a criterion holds in ~70-80% (heuristic) [B11-018]; stratify confounders (must) [B11-037]; causal claims need a one-variable change on a golden set (must) [B11-034].
**Trade-offs**: clusters over-sample odd cases; add random traces (must) [B11-038].

## Effort-tiered improvement + cascade
**When to use**: fixing failures, then cutting cost.
**How**: cheap → heavy (must) [B12-059]: prompt, then decomposition (should) [B12-013], model-level last (should) [B12-021]; cost work can follow once accuracy meets its target (may) [B12-031]. Cascade threshold calibrated offline on proxy-oracle agreement (should) [B12-046, B12-050]; none found → all to oracle (should) [B12-052].
**Trade-offs**: CI cases reused as few-shots inflate scores (should avoid) [B12-007]; confidence is not correctness (must) [B12-045].
