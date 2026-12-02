# Multi-turn eval (Mode B)

Build an offline eval for a data agent that answers over several turns (the user asks, then narrows, re-scopes or corrects). Source: book Chapter 6; Hamel's skills have no multi-turn coverage, so Hamel ids appear only where a directive overlaps.

**Use when** the agent keeps conversation state (chat analytics assistant, notebook copilot, personal agent with memory) and some failures appear only after turn 1. For one-shot text-to-SQL, use `error-analysis.md` and the tool-use module.

Tags (must)/(should)/(may)/(heuristic) = strength of the cited book rule. ADAPTATION = our data-agent extension; never stronger than its parent ids.

## Levels

| Level | Question | When to run |
|---|---|---|
| Session | Did the whole conversation reach the user's goal? One Pass/Fail. | Always, first (should) [B06-003, B06-004, B06-007] |
| Turn | At which turn did a failed session go wrong? | Only on sessions already labeled Fail (should) [B06-008, B06-009] |
| Coherence / memory | Did the agent keep what the user said earlier in the session, and (stateful apps) across sessions? | On failed sessions, and as targeted memory tests (should) [B06-011, B06-017] |

Treat the levels as a drill-down over the same conversation, not as separate test suites (should) [B06-003].

## Procedure

The book lists its multi-turn steps as one possible workflow, not a required order (heuristic) [B06-053]. The order below is a default; step 6 must still come before any multi-turn-specific evaluator [B06-024, B06-052].

1. **Write the session success rule.** Make Pass/Fail concrete and specific to this agent (must) [B06-029]. Write it as a rubric (must) [B06-030]. Example for an analytics agent: "Pass: the last number reported equals the result of the reference query for the question as finally scoped, and every filter, window and grain the user stated is applied." A session may be labeled Fail even when every single turn reads fine, if the overall task was not done (may) [B06-006].
2. **Validate the rubric with two annotators.** Run the Chapter 4 collaborative annotation loop on it (must) [B06-030]. If annotators cannot agree whether a session passed, add detail to the rule (should) [B06-031]. Measure agreement with `scripts/kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion`. Do not report percent agreement alone (must) [B04-020]. Use kappa only between humans, never for judge vs. human labels (must) [B04-033, H-validate-evaluator-16].
3. **Collect sessions.** Sources: production logs, team members role-playing users, or a user simulator (may) [B06-059]. To bootstrap without logs, have a few teammates each run roughly 10-15 tasks with different intents and personas in a plain chat UI; that yields 100+ varied sessions (heuristic) [B06-022]. Include sessions of many lengths (should) [B06-038, B06-050]. When production sessions exist, build from them first (should) [B03-006].
4. **Label each session once, binary.** One Pass/Fail per session (heuristic) [B06-005]; prefer binary because it forces the success definition to be explicit (should) [B06-058]. Start with a single Fail bucket and split it into named failure modes as you read more (may) [B06-054]. For each session note: goal met? instructions followed throughout? where did it break? (should) [B06-023]. Pick sessions to read with `scripts/sample_traces.py --traces traces.jsonl -n 50 --mix 0.5,0.3,0.2`; keep the random share above zero (must) [B11-038, B10-037, H-error-analysis-36, H-error-analysis-37].
5. **Stratify by length.** Bucket sessions by turn count, e.g. 2-4, 5-9, 10+ (should) [B06-038]. Report the pass rate per bucket, not only pooled (should) [B06-039]. A sharp drop at one bucket tells you where to debug and hints whether the cause is truncation, drift or something else (should) [B06-039].
6. **Isolate every failure before calling it multi-turn.** This is a required first move for any multi-turn failure (must) [B06-024, B06-052].
   - *Condensation test*: rewrite the failing turn as one self-contained prompt that carries all the context it needs; run it single-turn (should) [B06-025].
   - Still wrong → single-turn problem (retrieval, grounding, schema). Debug it with the Chapter 3 and 5 methods; do not build a multi-turn evaluator for it (should) [B06-026, B06-052].
   - Correct when condensed → genuinely multi-turn. Continue to step 7.
7. **Diagnose the multi-turn cause.** Distinguishing the three causes is useful because each takes a different fix (heuristic) [B06-013]:

   | Cause | Signature in the trace | Fix to try |
   |---|---|---|
   | Anchoring | Agent keeps an early answer after the user supplied new information | Prompt it to re-read all constraints stated so far before answering (may) [B06-014] |
   | Context truncation | The earlier constraint is no longer in the model's input (window exceeded or app trimmed turns) | Architectural: summarize old turns or add memory (should; book says such changes are needed) [B06-015] |
   | Instruction drift | Instructions are still in context but followed less as the session grows | Restate key instructions periodically (may) [B06-016] |

   When a multi-turn agent degrades, suspect anchoring before a capability drop (heuristic) [B06-002]. Look for three coherence failure types: a stated constraint ignored later, a contradiction of an earlier answer, lost track of which workflow steps are done (should) [B06-012]. Expect single-turn evals to miss these (heuristic) [B06-056].
8. **Locate the derailing turn.** Walk the failed session's turns and ask each the single-turn questions (relevant? correct? right tone?) until you find where it went off (should) [B06-010]. ADAPTATION [B06-010, B08-035, B08-038]: tag each failed session with `from_state` (type of the turn before the derail) and `in_state` (type of the derailing turn), then run `scripts/transition_heatmap.py --traces traces.jsonl --from-field from_state --in-field in_state`. Column sums show which follow-up type breaks most (may) [B08-035]; a hot cell does not prove the earlier turn is the cause (should) [B08-038].
9. **Measure retention with N-1 prefixes.** For an inherently multi-turn failure, cut the session just before the failing agent turn and sample the agent on that prefix several times; record how often the stated constraint survives (may) [B06-027]. Build a set of such prefixes from real or synthetic sessions to test this at scale (may) [B06-028]. The book gives no sample count; pick one and keep it fixed across runs (ADAPTATION) [B06-027].
10. **Perturbation-test passing sessions.** Once you have passing sessions, change one thing and check the agent still copes (should) [B06-040]. Edits to try (may) [B06-041]:
    - User changes the goal or a constraint mid-session → Pass only if the agent drops the old constraint (should) [B06-060].
    - A clear message made vague → Pass only if the agent asks instead of guessing wrong (should) [B06-043].
    - User says the answer is wrong → Pass only if the agent corrects course rather than doubling down (should) [B06-042].
    Start with naturalistic edits like these before worst-case adversarial inputs (heuristic) [B06-044].
11. **Track brittleness.** Brittleness score = median, over passing sessions, of how many perturbations it takes to make the agent fail (may) [B06-045]. Track it per release; lower means more fragile (may) [B06-045]. ADAPTATION [B06-045]: the book does not say whether edits stack or in what order. Fix one protocol (e.g. apply edits cumulatively from a fixed list, cap at K), record sessions that never break as "≥K", and report how many hit the cap.
12. **Automate, session level first.** After manual review has named clear failure types, build evaluators with Chapter 5 methods: LLM judge, code check, or both (may) [B06-046]. Build a session-level judge first: full conversation in, Pass/Fail on "goal met" out (should) [B06-047]. Keep that judge to the one goal-met criterion; do not fold tone, SQL quality and goal into one verdict (should) [B05-052, H-write-judge-prompt-25]. Add turn-level evaluators only for narrow, well-defined modes (should) [B06-048]:
    - code check: the agent never contradicts a fact it gave in an earlier turn;
    - LLM judge: each tool call is justified by the user message before it;
    - coherence check: extract user-stated constraints, confirm the final answer honours them.
    Not every evaluator needs to score every turn (heuristic) [B06-049].
13. **Validate the session judge and correct its rate.** Validate against human session labels with TPR/TNR on a held-out split (must) [B05-059, H-validate-evaluator-28]. Aim for 30-50 Pass and 30-50 Fail sessions in each of dev and test (should; "ideally") [B05-027]. Report the corrected rate, not the raw judge pass fraction (should) [B05-040, H-validate-evaluator-30]: `scripts/success_rate.py --test test.csv --unlabeled unlabeled.csv` (Rogan-Gladen with bootstrap CI (should) [B05-044, H-validate-evaluator-34]). Report it per length bucket as in step 5 (ADAPTATION) [B06-039, B05-040]. Details: `validate-evaluator.md`.
14. **Stateful agents only: test memory** on four questions (should) [B06-017]: storage, by inspecting the store after the user states a fact (may) [B06-057]; retrieval of relevant facts only (should) [B06-019]; update, where a contradicted fact replaces the old one (should) [B06-020]; staleness, where old facts can expire or be reconfirmed (should) [B06-021]. Test shape: set a fact in session 1, change it in session 2, check session 3 (may) [B06-018].

## User simulators

- Setup: a second LLM with a persona-and-goal system prompt, looped against the agent for a fixed turn count or until it emits a stop token such as `[DONE]` (may) [B06-032].
- Vary persona and goal (may) [B06-033]; vary communication style: terse, verbose, confrontational, mind-changing (should) [B06-034].
- Optional: a three-role pipeline (persona-goal writer, user player, grader) (may) [B06-035]; calibrate personas on real-conversation corpora such as LMSYS Chatbot Arena (may) [B06-061].
- Simulator sessions are starter coverage; whenever real sessions exist, check results against them (must) [B06-036].
- Expect simulated users to be more cooperative, shorter and more goal-directed than real ones, so typos, ignored questions, abrupt topic switches and frustration go missing (heuristic) [B06-037]. Persona dimensions: `generate-synthetic-data.md`.

## Thresholds and numbers

| Item | Value | Strength | Source |
|---|---|---|---|
| Length buckets | 2-4 / 5-9 / 10+ turns (book: "e.g.") | should | [B06-038] |
| Where length failures tend to appear | around 8-10 turns in (book's observation) | heuristic | [B06-038] |
| Egregious context loss | may take 10+ turns; likelier on smaller or non-frontier models | heuristic | [B06-055] |
| Bootstrap trace set | ~10-15 tasks per teammate → 100+ sessions | heuristic | [B06-022] |
| Brittleness | median perturbations-to-fail; 1 = fragile, 5 = much sturdier (book's contrast) | may | [B06-045] |
| Rubric agreement for labels that will validate a judge | kappa ≥ 0.6 (≈0.5 is workable while iterating the rubric) | should | [B04-022] |
| Judge validation set | ideally 30-50 Pass and 30-50 Fail per split | should | [B05-027] |

## For text-to-SQL agents (ADAPTATION)

Analytics follow-ups are constraint edits. Every rule here is ADAPTATION and cites the parent book ids.

- **Constraint ledger.** Per session, log every user-stated constraint by turn: metric definition, filters and exclusions, date window, grain, segment, table preference. A later constraint of the same kind replaces the earlier one; it does not stack (ADAPTATION) [B06-012, B06-020, B06-060].
- **Session success.** Pass only if the final number matches reference SQL written for the ledger's final state and every live ledger entry is in the agent's SQL (ADAPTATION) [B06-029, B05-007]. You may run both queries on a test database to compare (may) [B05-010].
- **Carry-forward check (turn level, code first).** For each SQL turn, diff WHERE / GROUP BY / date bounds against the ledger at that turn; a missing live constraint = Fail. It is objective, so use code, not a judge (ADAPTATION) [B06-048, B06-012, B05-013].
- **Cross-turn number consistency.** Two answers with the same ledger scope but different numbers = Fail unless a ledger change explains it (ADAPTATION) [B06-048].
- **Query justification.** Each new query should follow from the user message just before it; a re-query nobody asked for, or no re-query after a scope change, = Fail (ADAPTATION) [B06-048].
- **Cause signatures.** Anchoring: SQL after a scope change is unchanged or cosmetically edited. Truncation: an early constraint vanishes once the session passes the context limit. Drift: house rules ("state the date range", "avoid the deprecated table") held early, dropped late (ADAPTATION) [B06-013, B06-014, B06-015, B06-016].
- **Condensation test for SQL.** Fold the ledger state at the failing turn into one standalone question. Wrong SQL again → schema, join or metric-grounding bug for the tool-use and error-analysis modules (ADAPTATION) [B06-025, B06-026].
- **N-1 retention.** On prefixes cut before a SQL turn, score retention by checking the generated SQL for the constraint's predicate, not by reading the prose answer (ADAPTATION) [B06-027, B05-013].
- **Perturbation set for analytics.** Swap the date window; add an exclusion ("drop refunds", "exclude test accounts"); change grain ("by week instead"); rename the metric loosely ("revenue" when gross and net both exist); reply "that number looks wrong" (ADAPTATION) [B06-041, B06-042, B06-043, B06-060]. On the vague-metric edit, Pass if the agent asks or states its assumption (ADAPTATION) [B06-043].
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
