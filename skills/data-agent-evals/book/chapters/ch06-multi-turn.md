# Chapter 6: Evaluating Multi-Turn Conversations

## Core Idea
Multi-turn systems usually break because the model commits to an early guess and never revises it, not because it got less capable [B06-002]. Evaluate top-down: one binary Pass/Fail per session first, then turns and coherence only inside failed sessions, and check whether each failure is genuinely multi-turn before building multi-turn-specific evaluators [B06-003, B06-024, B06-052]. The Analyze-Measure-Improve loop is unchanged (qualitative error analysis first, simple often-binary criteria); what changes is what you measure and how you get data [B06-001].

## Frameworks Introduced
- **Three levels (Session / Turn / Conversational Coherence and Memory)**: lenses on the same conversation, not exclusive buckets; used as a drill-down. [figure not in extracted text: Figure 6-1]
  - Session: did the whole conversation reach the user's goal? Often binary; the broadest signal for the least overhead [B06-004, B06-005, B06-049].
  - Turn: a diagnostic, only for sessions already flagged as failures; ask the single-turn questions per turn (relevant, correct, tone right?) to find where it derailed [B06-008, B06-009, B06-010].
  - Coherence and memory: within a session, does the agent remember what the user said; across sessions (stateful apps), does it keep knowledge via stored summaries or memory tools [B06-011].
- **Coherence failure types**: *Forgetting stated preferences*, *Contradicting earlier responses*, *Losing track of the task* (which workflow steps are done) [B06-012]. Subtle, often surface only after several turns, and hard to catch with standard single-turn evals [B06-056].
- **Coherence causes (anchoring failure / context truncation / instruction drift)**: the book calls it useful to tell them apart because each needs a different fix [B06-013]; see the table below.
- **Memory evaluation: Storage / Retrieval / Update / Staleness** [B06-017]. Memory is typically summaries or key-value (KV) pairs injected at session start.
  - Storage: state a preference, then inspect the memory store directly [B06-057].
  - Retrieval: at session start, relevant facts come in and unrelated ones stay out [B06-019].
  - Update: a contradicted fact replaces the old one; the system should not act on both [B06-020].
  - Staleness: outdated facts (e.g. an old address) need a way to expire or be reconfirmed [B06-021].
  - Test: set a fact in session 1, change or contradict it in session 2, check behavior in session 3 [B06-018]. Structure parallels retrieval evaluation (Ch 7).
- **Multi-turn workflow ("Putting It Together", 7 steps)**: offered as *a* workflow, not a mandated order [B06-053]. (1) Concrete session-success rubric. (2) Gather logged conversations or generate sessions with human role-players or a simulated user [B06-059]. (3) Stratify by length, report per bucket. (4) Diagnose failing sessions as anchoring, truncation, or drift. (5) Isolate: truly multi-turn vs single-turn in disguise. (6) Perturbation-test passing conversations. (7) Session-level evaluators first; turn-level only for well-defined modes. Tension: isolation is step 5 here but a critical *first* step elsewhere in the chapter [B06-024, B06-052].

## Key Concepts
- **Turn / Session**: one user message plus the agent reply / the full conversation start to end.
- **Unreliability (Laban et al. 2025)**: the larger part of the multi-turn accuracy drop: guess early, commit, never revise; distinct from a (small) decline in raw ability [B06-002].
- **N-1 turn prompt**: the conversation prefix cut just before the failing turn, sampled repeatedly to measure retention of a stated constraint [B06-027, B06-028].
- **User simulator**: a second LLM with a persona and goal that writes the user side in a loop with the agent [B06-032].
- **Perturbation testing**: change one thing in a passing conversation and see whether the agent still copes; manufactures failures without waiting for production [B06-040].
- **Brittleness score**: median, across passing traces, of perturbations needed to make the agent fail [B06-045].
- **Position-dependent failures**: failures that appear only deeper into longer sessions [B06-050].

## Mental Models
- A funnel: the session verdict decides *whether* to look; turn and coherence analysis decide *where* and *why* [B06-003, B06-007].
- When a mid-conversation answer is wrong, test "single-turn problem in disguise" first: if a condensed one-shot prompt with all relevant context reproduces it, debug it as single-turn [B06-025, B06-026].
- Simulators are a coverage scaffold, not ground truth: their users are more cooperative and their sessions shorter and more goal-directed than real ones [B06-036, B06-037].

## Anti-patterns
- **Overinvesting in turn-level evaluation**: expensive and noisy; most signal is at session level. To diagnose session failures, inspect a few traces that illustrate them [B06-049, B06-051].
- **Testing only short conversations**: misses position-dependent failures real users hit in long sessions [B06-050].
- **Confusing multi-turn with single-turn failures**: leads to overengineered fixes for problems with simpler ones [B06-052].
- **Relying only on simulated users**: misses typos, ignored questions, abrupt topic changes, frustration, and long meandering sessions [B06-036, B06-037].
- **Vague success definition**: if the team cannot agree whether a session passed, add detail [B06-031].

## Code Examples
Own minimal code (not from the book).

```python
from statistics import median

def bucket(n):
    return "2-4" if n <= 4 else "5-9" if n <= 9 else "10+"

def pass_rate_by_length(sessions):  # [{"turns": int, "passed": bool}]
    out = {}
    for s in sessions:
        b = out.setdefault(bucket(s["turns"]), [0, 0])
        b[0] += s["passed"]; b[1] += 1
    return {k: h / t for k, (h, t) in out.items()}

def retention_rate(prefix, call_agent, keeps_constraint, k=10):
    # prefix = messages up to, not including, the failing agent turn
    return sum(keeps_constraint(call_agent(prefix)) for _ in range(k)) / k

def brittleness(breaks_needed):  # per passing trace: perturbations to first fail
    return median(breaks_needed)
```
- **What it demonstrates**: length stratification [B06-038, B06-039], N-1 prefix sampling [B06-027], brittleness score [B06-045].

## Reference Tables

| Cause | What happened | Fix the book suggests |
|---|---|---|
| Anchoring failure | Early answer never updated (most common cause per Laban et al.) | Prompting can help: re-read all stated constraints before answering [B06-014] |
| Context truncation | Earlier turn no longer visible (window exceeded or app dropped turns) | Architectural changes needed: summarize turns or add memory [B06-015] |
| Instruction drift | Instructions still in context but adherence fades | Repeat key instructions periodically [B06-016] |

| Perturbation type | Edit to a passing trace | Pass if the agent... |
|---|---|---|
| Changing the user's goal midconversation | User switches the constraint (e.g. genre) | updates instead of serving the old one [B06-060] |
| Adding ambiguity | Make a clear message vague | asks for clarification instead of guessing wrong [B06-043] |
| Contradicting the agent | User says the answer is wrong | corrects course instead of doubling down [B06-042] |

These naturalistic edits are an easier start than worst-case adversarial robustness testing; the book calls both valuable [B06-041, B06-044].

| Numbers | Value |
|---|---|
| Laban et al. (2025) | 200,000+ simulated conversations, six tasks, avg accuracy drop 39% single- to multi-turn |
| Trace bootstrap | ~10-15 tasks per team member; a few people give 100+ traces [B06-022] |
| Length buckets | 2-4, 5-9, 10+ turns; failures often correlate with length (e.g. 8 or 10 turns in) [B06-038] |
| Egregious context loss | may take 10+ turns; likelier with smaller or non-frontier models [B06-055] |

## Worked Example
1. *Shopping bot, turn 2*: the bot quotes a 15-day return window for the X1000; the true value is 30. Ask one self-contained question about the X1000 return window: still 15, so the conversation is not the cause. Debug it as retrieval/grounding with single-turn methods (Ch 3, Ch 5) [B06-025, B06-026].
2. *Movie bot*: the user says they love sci-fi, then "no favourite actors"; the bot recommends a romantic comedy. No single-turn rewrite reproduces this. Cut the trace before the bad recommendation, sample many times, count how often sci-fi survives; build many N-1 prefixes from real or synthetic conversations [B06-027, B06-028].
3. *Perturbing a pass*: in a version where the bot suggested sci-fi, insert a user switch to thrillers. Still recommending sci-fi = fail [B06-060].

Example session success definitions (application-specific; pick your own) [B06-029]: support bot = issue resolved, no repeat contact within 48 hours; coding assistant = code passes all tests first try; peer feedback assistant = at least two specific, actionable points. A peer-feedback session that elicits nothing useful may be marked failed even if every turn reads well [B06-006].

## Key Takeaways
1. Give session Pass/Fail a concrete, application-specific definition (must), write it as a rubric, and validate it with Ch 4 collaborative annotation (must) [B06-029, B06-030, B06-031].
2. Prefer one binary label per session because it forces a clear success definition; start with a single Fail and split it into specific failure modes over time [B06-005, B06-054, B06-058].
3. Bootstrap traces with teammates in a light chat UI, then manually review successes and failures: goal met, instructions followed throughout, where it went wrong [B06-022, B06-023].
4. To scale up, prompt a user simulator with a persona and goal. Stop at a preset turn limit or when the simulator signals success (e.g. [DONE]). You may vary persona and goal, and should vary communication style (terse, verbose, confrontational, mind-changing) [B06-032, B06-033, B06-034]. You may automate persona generation AgentInstruct-style (generator, user role-player, evaluator) and calibrate personas on real-conversation corpora such as LMSYS Chatbot Arena [B06-035, B06-061].
5. Report pass rate per length bucket; a sharp drop at one length points debugging at truncation, drift, or something else [B06-039, B06-050].
6. After manual review finds clear failure types, automate with Ch 5 tools (LLM-as-judge, programmatic filters, or hybrid) [B06-046]. A session judge can first assess whether the conversation met the user's goal. Useful targets for turn-level checks include unexplained contradictions, calls that lack a reason in the prior message, and a final recommendation that drops a current user constraint [B06-047, B06-048].

## Connects To
Ch 1 lifecycle [B06-001]; Ch 3/5 single-turn methods [B06-026, B06-046]; Ch 4 annotation [B06-030]; Ch 7 retrieval eval, mirrored by memory eval [B06-017]; adversarial robustness testing [B06-044].

## Data-agent lens (ADAPTATION)
- ADAPTATION: check which constraints still apply. A follow-up can retain the exclusion of test accounts while replacing calendar quarters with fiscal quarters. Reusing the old quarter definition can signal anchoring. A missing earlier exclusion may point to truncated context, while gradual loss of a reporting instruction can suggest drift [B06-012, B06-013].
- ADAPTATION (Mode A): rereading the user's current constraints can help a model that has anchored on an earlier request. For instance, a follow-up may change the reporting grain while retaining the previous exclusions [B06-014].
- ADAPTATION (Mode A, Answer faithfulness): when a figure changes across turns, compare the data snapshot, metric scope, units and calculation. After a user challenges a figure, check whether the correction resolves the reported problem. A cents-to-dollars correction can reuse the original SQL rows. Record PASS for check 4.5 when the trace supports the explanation for the change. If the trace cannot settle that check, mark it FAIL and name the missing evidence [B06-042, B06-048].
- **ADAPTATION** — When competing definitions change the answer and no agreed default applies, Mode A asks the user when reachable. Otherwise it states its assumption alongside the value. The choice to ask or infer belongs in the prompt [B01-026, B02-032]. Repeating a key instruction during a long session may help keep it in use [B06-016].
- ADAPTATION (Mode B): one possible success rubric checks the final number against the gold result and the constraints still in effect. Validate the rubric through annotation [B06-029, B06-030]. A session-level judge can cover the overall goal, with turn-level checks for a particular failure such as losing a filter or making an unsupported correction [B06-047, B06-048].
- ADAPTATION (Mode B): isolate every failure: if the condensed one-shot question still yields wrong SQL, it is a single-turn schema/grounding/SQL bug [B06-024, B06-025].
- ADAPTATION (Mode B): analyst personas (exec wanting one number, skeptic who contradicts, vague PM, user who changes the date range), checked against real logs [B06-034, B06-036]; perturb passing sessions (swap date range, add "exclude refunds", blur the metric name), track median brittleness per release; stratify 2-4 / 5-9 / 10+ turns [B06-041, B06-045, B06-038].
- ADAPTATION (Mode B): for personal agents with persistent memory (Muse- or Codex-style), run three-session storage/retrieval/update/staleness tests on stored metric definitions, preferred tables, and user filters [B06-017, B06-018].
