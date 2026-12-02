# Multi-turn eval (Mode B)

Build an offline eval for a data agent that answers over several turns (the user asks, then narrows, re-scopes or corrects). Source: book Chapter 6; Hamel's skills have no multi-turn coverage, so Hamel ids appear only where a directive overlaps.

**Use when** the agent keeps conversation state (chat analytics assistant, notebook copilot, personal agent with memory) and some failures appear only after turn 1. For one-shot text-to-SQL, use `error-analysis.md` and the tool-use module.

Tags (must)/(should)/(may)/(heuristic) = strength of the cited book rule. ADAPTATION = our data-agent extension; never stronger than its parent ids.

## Levels

| Level | Question | When to run |
|---|---|---|
| Session | Did the whole conversation reach the user's goal? One Pass/Fail. | Start here (should) [B06-003, B06-004, B06-007] |
| Turn | At which turn did a failed session go wrong? | Only on sessions already labeled Fail (should) [B06-008, B06-009] |
| Coherence / memory | Did the agent keep what the user said earlier in the session, and (stateful apps) across sessions? | On failed sessions, and as targeted memory tests (should) [B06-011, B06-017] |

Treat the levels as a drill-down over the same conversation, not as separate test suites (should) [B06-003].

## Procedure

The chapter gives one possible workflow (heuristic) [B06-053]. Before building a multi-turn-specific evaluator, use step 6 to isolate the failure (must) [B06-024, B06-052].

1. **Write the session success rule.** Make Pass/Fail concrete and specific to this agent (must) [B06-029]. Write it as a rubric (must) [B06-030]. Example for an analytics agent: the final answer passes when its number matches the gold query and its filters, window and grain agree with the user's current request. An unfinished task can earn a session Fail even when each turn reads well (may) [B06-006].
2. **Validate the rubric with two annotators.** Run the Chapter 4 collaborative annotation loop on it (must) [B06-030]. If annotators cannot agree whether a session passed, add detail to the rule (should) [B06-031]. Measure agreement with `python3 scripts/kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion`. Do not report percent agreement alone (must) [B04-020]. Use kappa only between humans, never for judge vs. human labels (must) [B04-033, H-validate-evaluator-16].
3. **Collect sessions.** Sources: production logs, team members role-playing users, or a user simulator (may) [B06-059]. The book's bootstrapping example uses a chat UI and about 10–15 tasks per teammate to collect 100+ traces across varied intents and personas (heuristic) [B06-022]. A trace covers one request. A session groups related traces [B09-062]. Report both the distinct session count and the trace count. Include sessions of many lengths (should) [B06-038, B06-050]. When production sessions exist, build from them first (should) [B03-006].
4. **Label each session once, binary.** One Pass/Fail per session (heuristic) [B06-005]; prefer binary because it forces the success definition to be explicit (should) [B06-058]. Start with a single Fail bucket and split it into named failure modes as you read more (may) [B06-054]. For each session note: goal met? instructions followed throughout? where did it break? (should) [B06-023]. Include a random sample in each review batch (must) [B11-038, H-error-analysis-36, H-error-analysis-37]. For session-level sampling, prepare one record per session and run `python3 scripts/sample_traces.py --traces sessions.jsonl -n 50 --mix 0.5,0.3,0.2`. For a session pass rate, use only the uniform draw marked `_population_sample` = `true` (should) [B10-037].
5. **Stratify by length.** Bucket sessions by turn count, e.g. 2-4, 5-9, 10+ (should) [B06-038]. Report the pass rate per bucket, not only pooled (should) [B06-039]. A sharp drop at one bucket tells you where to debug and hints whether the cause is truncation, drift or something else (should) [B06-039].
6. **Isolate every failure before calling it multi-turn.** This is a required first move for any multi-turn failure (must) [B06-024, B06-052].
   - *Condensation test*: rewrite the failing turn as one self-contained prompt that carries all the context it needs; run it single-turn (should) [B06-025].
   - Still wrong → single-turn problem (retrieval, grounding, schema). Use the Chapter 3 and 5 methods to debug that failure (should) [B06-026].
   - Correct when condensed → genuinely multi-turn. Continue to step 7.
7. **Diagnose the multi-turn cause.** The three signatures below can help match a coherence failure to a fix (heuristic) [B06-013].

   | Cause | Signature in the trace | Fix to try |
   |---|---|---|
   | Anchoring | Agent keeps an early answer after the user supplied new information | Prompt it to re-read all constraints stated so far before answering (may) [B06-014] |
   | Context truncation | The earlier constraint is no longer in the model's input (window exceeded or app trimmed turns) | Architectural: summarize old turns or add memory (should; book says such changes are needed) [B06-015] |
   | Instruction drift | Instructions are still in context but followed less as the session grows | Restate key instructions periodically (may) [B06-016] |

   When a multi-turn agent degrades, suspect anchoring before a capability drop (heuristic) [B06-002]. Common coherence failures include dropping an earlier constraint, contradicting a previous answer or forgetting which steps are complete (heuristic) [B06-012]. Expect single-turn evals to miss these (heuristic) [B06-056].
8. **Locate the derailing turn.** Walk the failed session's turns and ask each the single-turn questions (relevant? correct? right tone?) until you find where it went off (should) [B06-010]. For a turn-level heatmap, write one record per failed session. Use the type of its first failing turn as `in_state` and the type of the preceding successful turn as `from_state`, or `START` for a first-turn failure (ADAPTATION) [B06-010, B08-034]. Run `python3 scripts/transition_heatmap.py --traces failed-sessions.jsonl --from-field from_state --in-field in_state`. Column sums show which follow-up type breaks most (may) [B08-035]; a hot cell suggests where to investigate, and the preceding turn need not be the sole cause of the failure (should) [B08-038].
9. **Measure retention with N-1 prefixes.** For an inherently multi-turn failure, cut the session just before the failing agent turn and sample the agent on that prefix several times; record how often the stated constraint survives (may) [B06-027]. Build a set of such prefixes from real or synthetic sessions to test this at scale (may) [B06-028]. The book gives no sample count; pick one and keep it fixed across runs (ADAPTATION) [B06-027].
10. **Optional perturbation test.** Change one detail in a passing session and check whether the agent still succeeds (may) [B06-040]. Edits to try (may) [B06-041]:
    - User replaces one constraint mid-session → check that the new value takes effect (should) [B06-060]. For data agents, also check that unrelated constraints still hold (ADAPTATION) [B06-060, B06-012].
    - For ambiguous requests, specify whether the agent asks or proceeds on its interpretation (should) [B01-026, B02-032].
      **ADAPTATION** — Set the item's `expected_behavior` to `must ask` or `default allowed (state the definition)`. Record the permitted definition for the latter. Every grader uses this field. A clarifying question passes either policy. Proceeding directly passes this check only if the item permits a default and the agent states and uses it.
      For example, a `must ask` item can turn a precise request into a vague one and test whether the agent asks for clarification [B06-043].
    - User says the answer is wrong → Pass only if the agent corrects course rather than doubling down (should) [B06-042].
    Start with naturalistic edits like these before worst-case adversarial inputs (heuristic) [B06-044].
11. **Track brittleness.** For sessions that initially passed, the brittleness score is the median number of edits needed to reach the first failure (may) [B06-045]. Track it per release; lower means more fragile (may) [B06-045]. ADAPTATION [B06-045]: the book does not say whether edits stack or in what order. Fix one protocol (e.g. apply edits cumulatively from a fixed list, cap at K), record sessions that never break as "≥K", and report how many hit the cap.
12. **Automate, session level first.** Once manual review identifies a specific failure type, you can use code, a judge or both to detect it (may) [B06-046]. Build a session-level judge first: full conversation in, Pass/Fail on "goal met" out (should) [B06-047]. Keep that judge to the one goal-met criterion; do not fold tone, SQL quality and goal into one verdict (should) [B05-052, H-write-judge-prompt-25]. Add turn-level evaluators only for narrow, well-defined modes (should) [B06-048]:
    - code check: flag conflicting values for the same fact after accounting for explained corrections;
    - LLM judge: each tool call is justified by the user message before it;
    - coherence check: confirm the final answer honours the user constraints still in effect.
    Not every evaluator needs to score every turn (heuristic) [B06-049].
13. **Validate the session judge and correct its rate.** Validate against human session labels with TPR/TNR on a held-out split (must) [B05-059, H-validate-evaluator-28]. Aim for 30-50 Pass and 30-50 Fail sessions in each of dev and test (should; "ideally") [B05-027]. Report the corrected session pass rate (should) [B05-040, H-validate-evaluator-30]. Run `python3 scripts/success_rate.py --test test.csv --unlabeled prod.csv` for the Rogan-Gladen estimate and bootstrap CI (should) [B05-044, H-validate-evaluator-34]. Report it per length bucket as in step 5 (ADAPTATION) [B06-039, B05-040]. Details: `validate-evaluator.md`.
14. **Stateful agents only: test memory** on four questions (should) [B06-017]: storage, by inspecting the store after the user states a fact (may) [B06-057]; retrieval of relevant facts only (should) [B06-019]; update, where a contradicted fact replaces the old one (should) [B06-020]; staleness, where old facts can expire or be reconfirmed (should) [B06-021]. Test shape: set a fact in session 1, change it in session 2, check session 3 (may) [B06-018].

## User simulators

- Setup: a second LLM with a persona-and-goal system prompt, looped against the agent for a fixed turn count or until it emits a stop token such as `[DONE]` (may) [B06-032].
- You can vary the simulated user's persona and goal (may) [B06-033]. Vary how the simulated user communicates, for example by making some requests terse and others argumentative (should) [B06-034].
- Optional: a three-role pipeline (persona-goal writer, user player, grader) (may) [B06-035]; calibrate personas on real-conversation corpora such as LMSYS Chatbot Arena (may) [B06-061].
- Simulator sessions are starter coverage; whenever real sessions exist, check results against them (must) [B06-036].
- Expect simulated users to be more cooperative, shorter and more goal-directed than real ones, so typos, ignored questions, abrupt topic switches and frustration go missing (heuristic) [B06-037]. Persona dimensions: `generate-synthetic-data.md`.

## Thresholds and numbers

| Item | Value | Strength | Source |
|---|---|---|---|
| Length buckets | 2-4 / 5-9 / 10+ turns (book: "e.g.") | should | [B06-038] |
| Cover longer conversations | the book illustrates why with failures at turn 8 or 10 | should | [B06-038] |
| Egregious context loss | may take 10+ turns; likelier on smaller or non-frontier models | heuristic | [B06-055] |
| Bootstrap trace set | ~10–15 tasks per teammate, 100+ traces in the example | heuristic | [B06-022] |
| Brittleness | median perturbations-to-fail; 1 = fragile, 5 = much sturdier (book's contrast) | may | [B06-045] |
| Rubric agreement for labels that will validate a judge | kappa ≥ 0.6 (≈0.5 is workable while iterating the rubric) | should | [B04-022] |
| Judge validation set | ideally 30-50 Pass and 30-50 Fail per split | should | [B05-027] |

## For text-to-SQL agents (ADAPTATION)

Analytics follow-ups are constraint edits. Every rule here is ADAPTATION and cites the parent book ids.

- **Constraint ledger.** Record the turn, the affected constraint (metric definition, filter, exclusion, date window, grain, segment or table preference) and the operation (`add`, `narrow`, `replace` or `retract`). An addition keeps prior constraints active. A narrowing restricts their scope further. Drop an earlier constraint only when the user replaces or retracts it. After “only US customers,” “also exclude refunds” adds a second filter. A later “switch to Canada” replaces the country filter and keeps the refund exclusion (ADAPTATION) [B06-012, B06-020, B06-060].
- **Session success.** For a session whose goal is a result, check that the final SQL satisfies the active ledger constraints and returns the expected result (ADAPTATION) [B06-029, B05-007]. You may run both queries on a test database (may) [B05-010]. Each golden case declares its sort key and direction, tie handling and numeric tolerance. Only a case marked unordered uses a multiset comparison, which preserves duplicate rows.
- **Carry-forward check (turn level, code first).** Check the business conditions in the ledger against the effective filters, grouping and dates on each turn. An authorized view can enforce a condition on the agent's behalf. Score a missing condition as Fail (ADAPTATION) [B06-048, B06-012, B05-013].
- **Cross-turn number consistency.** For each value, record the ledger scope, metric definition and data snapshot. If a value is corrected, record the reason and supporting result. Flag an unexplained disagreement between comparable values. A re-check or an explained data correction is consistent with the earlier answer when the evidence accounts for the difference (ADAPTATION) [B06-012, B06-048].
- **Query justification.** Check what the latest user request needs. A re-check can verify an answer or investigate a discrepancy. After a scope change, check whether the available results support the revised answer before deciding a new query is needed (ADAPTATION) [B06-048].
- **Cause signatures.** Anchoring: SQL after a scope change is unchanged or cosmetically edited. Truncation: an early constraint vanishes once the session passes the context limit. Drift: house rules ("state the date range", "avoid the deprecated table") held early, dropped late (ADAPTATION) [B06-013, B06-014, B06-015, B06-016].
- **Condensation test for SQL.** Fold the ledger state at the failing turn into one standalone question. Wrong SQL again → schema, join or metric-grounding bug for the tool-use and error-analysis modules (ADAPTATION) [B06-025, B06-026].
- **N-1 retention.** On prefixes cut before a SQL turn, use the query and its authorized sources to check whether the active constraint still holds (ADAPTATION) [B06-027, B05-013].
- **Perturbation set for analytics.** Swap the date window; add an exclusion ("drop refunds", "exclude test accounts"); change grain ("by week instead"); rename the metric loosely ("revenue" when gross and net both exist); reply "that number looks wrong" (ADAPTATION) [B06-041, B06-042, B06-060]. For the vague metric, grade the first reply using the item's `expected_behavior` from step 10 (ADAPTATION).
- **Example (ADAPTATION).** For “What was the typical order value?”, the reply “I used the mean order value” fails `must ask`. Asking “Do you mean the mean or the median?” passes. The same mean-based reply passes `default allowed (state the definition)` when the item permits the mean and the calculation uses it. Apply the same field to follow-ups about “active users.” This exercises `data-agent-selfcheck` check 1.1 offline [W-30].
- **Analyst personas.** Exec wanting one number, skeptic disputing results, PM vague about the metric, user who keeps moving the date range; check against real logs (ADAPTATION) [B06-034, B06-036].
- **Memory.** Run the three-session test on saved metric definitions, preferred tables and default filters (ADAPTATION) [B06-017, B06-018].
- **Heatmap states** for step 8: `ask_metric`, `add_filter`, `change_window`, `change_grain`, `redefine_metric`, `dispute_result`, `clarify` (ADAPTATION) [B06-010, B08-035].

## Anti-patterns

- Scoring every turn before you have session labels [B06-007, B06-051].
- Building turn-level evaluators everywhere; find failing sessions, then read a handful in depth [B06-051, B06-049].
- Testing only short sessions [B06-050].
- Building a multi-turn evaluator for a failure that the condensation test reproduces single-turn [B06-052].
- A test set made only of simulator sessions [B06-036, B06-037].
- A success rule the annotators cannot agree on [B06-031].
- One session judge grading goal, tone and SQL quality at once [B05-052].
- Reporting the raw judge pass fraction as the success rate [B05-040].
- Perturbing failing sessions; perturbation starts from passing ones [B06-040].
- Text-to-SQL: grading only the last turn's SQL for syntax while ignoring which ledger constraints it dropped (ADAPTATION) [B06-012, B06-048].

## Go deeper

- [Chapter 6 distillation](../book/chapters/ch06-multi-turn.md): levels, causes table, memory tests, worked examples.
- [Chapter 4](../book/chapters/ch04-collaborative-evaluation.md): rubric annotation and kappa.
- [Chapter 5](../book/chapters/ch05-automated-evaluators.md): judges, splits, Rogan-Gladen.
- [Chapter 3](../book/chapters/ch03-error-analysis.md): single-turn debugging after the condensation test.
- [Chapter 8](../book/chapters/ch08-tool-use-agents.md): tool-call stages and the transition failure heatmap.
- [Glossary](../book/glossary.md) · [Cheatsheet](../book/cheatsheet.md)
- Sibling modules: `error-analysis.md`, `write-judge-prompt.md`, `validate-evaluator.md`, `generate-synthetic-data.md`.
