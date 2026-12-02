# Chapter 9: Continuous Integration and Deployment for LLM Agents

## Core Idea
CI checks a curated set of known behaviors before deployment. Production monitoring samples live requests to discover failures that CI missed. Use error analysis to diagnose production incidents. For a new failure mode, add a representative regression case, update or create its evaluator, and verify the fix in CI. [B09-001, B09-003, B09-052, B09-068]

## Frameworks Introduced
- **Two roles of continuous evaluation** (Table 9-1)
  - CI = "unit tests for known unknowns": blocks regressions on failure modes already found; runs before deploy. CD = "online monitoring for unknown unknowns": watches live traffic for failures nobody predicted. Should use both; neither is enough by itself. [B09-001]
- **CI/CD pipeline with a deploy gate** (Figure 9-1) [figure not in extracted text; the prose describes it]
  - Golden-set tests and LLM-judge evals run in parallel; a change must clear both to ship (must). Monitors sample and score production traffic, and new failure modes go back into the golden set (should). [B09-002, B09-003]
- **Golden dataset**
  - What: hand-curated inputs with reference outputs, produced by human review and labeling, often using collaborative evaluation (Ch 4) to settle what "correct" means. [B09-006]
  - How:
    1. For each input drawn from production, specify at least a few criteria. This resembles the "assertion-based unit tests" described in the Applied LLMs guide. [B09-008]
    2. Cover four kinds: core features; past critical failures (as regression tests); hard edge cases from error analysis; items that hit distinct components or paths (specific tool calls, RAG cases, prompt branches). [B09-010]
    3. Build it on purpose, not as a random sample. Heuristic sizes: start near 20-50, mature sets typically 100-200. [B09-011, B09-020]
    4. On every change (prompt edit, model swap, new tool), run all golden inputs and score them with automated evaluators, reference-based against each gold output. [B09-007, B09-012]
    5. If any check fails, fail the build (should). [B09-014]
    6. New failure modes and critical edge cases must be added. Add when error analysis or monitoring confirms a failure mode, rather than simply because more data exists (should). [B09-013, B09-021]
    7. Audit periodically and retire or replace items that no longer match the system or no longer reach live code paths (must). [B09-016]
  - Failure mode: leakage. A golden item copied into an agent few-shot or a judge prompt no longer measures generalization, which quietly invalidates CI. [B09-018, B09-019]
- **Model upgrade process (4 steps)**. Prompts must be reevaluated on a new model version, not just pushed through CI as-is. [B09-022] Steps (should):
  1. Rerun current prompts on the new model in CI; note which checks regress and which pass. [B09-023]
  2. For passing prompts, delete the most prescriptive instructions and rerun; keep the leaner prompt if quality holds or rises. [B09-024]
  3. For failing prompts, separate genuine regressions from mere formatting shifts the evaluators react to. [B09-025]
  4. Redo error analysis on a sample of new-model outputs; upgrades can add failure modes as well as remove them. [B09-026]
  - Why it works: prompts pile up workarounds for an older model's gaps. Removing them can cut tokens and latency and sometimes raise accuracy.
- **Model version lifecycle policy**: pin exact versions in production and route every upgrade through CI like a code change (must). Cap how old a pinned version may get (the book's example: six months once a successor exists) (should). [B09-027, B09-028]
- **Observability**: the authors log all requests or a representative sample. Records include input and metadata, model calls (prompts, responses, reasoning), tool calls (names, arguments, responses, errors), retrieved documents, final output and any feedback or evaluator results (heuristic) [B09-031]. These records let you reconstruct the interaction [B09-069]. Structure (may): trace = one request, span = one step, session = related traces in a multi-turn chat [B09-062]. Review a sample of traces daily (should) [B09-032].
- **Online evaluators.** Reuse development checks as monitors [B09-067]. A starting configuration might use five to seven checks, each targeting a known failure mode [B09-033], and run judges asynchronously on roughly 1%–5% of traffic [B09-034]. Report what a deterministic check observed directly. When using an imperfect judge to estimate production quality, report the success rate adjusted for its TPR/TNR with a bootstrap 95% interval [B09-035]. Monitor that interval against the chosen alert threshold [B09-036].
- **Guardrails** (synchronous, in the critical path)
  - Guardrails must add little latency and rarely flag valid output. [B09-037]
  - Should not be LLM judges in most cases: a 2-3 s call per output is latency users notice. [B09-038]
  - Should be millisecond deterministic checks: regex, JSON schema validation, block/allow lists, length/format sanity, light parsers (sqlparse for SQL, ast.parse for Python). A check may be a schema validator on tool-call args or a parse-and-catch wrapper where an exception trips it. [B09-039, B09-064]
  - Shape (should): a function on every output before it is forwarded; log each trip; return a safe fallback. [B09-040]
  - Layers (may): inter-step checks on tool args and intermediate context; output checks on the final response. [B09-043]
  - Baseline guardrails can screen inputs for prompt injection, scan generated responses for PII and classify final answers for toxicity or safety. They can also check output structure, for example by parsing generated SQL before execution (heuristic) [B09-042].
  - Trigger response (must, predefined): reject with a safe fallback; retry (nondeterminism often yields a clean output); or drop to a simpler model or logic path. SQL example (may): one retry, then ask the user to rephrase. [B09-046, B09-047]
  - Pre-deploy check (must): false-positive rate under 1% on a sample of passing production traces. An over-firing guardrail is worse than none. [B09-041]
  - Set non-negotiable safety and correctness thresholds before tuning tone or brevity (heuristic) [B09-044]. A verbosity check can be tuned. The safeguard that keeps PII out of outgoing email is non-negotiable and should never be weakened [B09-045 should].
- **Judge drift: three practices**
  1. Pin exact judge identifiers in CI and production, never "-latest" aliases (must). [B09-048, B09-009]
  2. Every few weeks, have reviewers label a sample of recent production traces and use the new labels to recalculate TPR and TNR. If a rate slips below its threshold, revise the prompt or few-shot examples, then validate the revised judge before rollout (should; the book lists it beside the two must-level practices). [B09-049]
  3. Swap the judge's LLM, rerun full validation (must). [B09-050]
  - Second cause (heuristic): criteria drift. Calibration reflects the team's standard at labeling time, so a shifted standard makes scores stale until recalibrated. [B09-051]
- **Continuous Improvement Flywheel** (Figure 9-2) [figure not in extracted text]: deploy with monitoring, then detect, diagnose via error analysis, improve the agent and update evaluators, verify in CI, redeploy (should). Each cycle also refines existing evaluators, not only adds cases (heuristic). [B09-052, B09-068]

## Key Concepts
- **CI pass**: "nothing we know about broke"; not a production accuracy estimate. [B09-005]
- **API behavioral drift**: provider changes behavior behind the same version string. [B09-029]
- **Corrected success rate**: pass rate adjusted for judge TPR/TNR, with bootstrapped 95% CI (method defined in an earlier chapter). [B09-035]
- **Judge drift / criteria drift**: silent loss of judge accuracy from model updates or from the team's standard moving. [B09-051]

## Mental Models
- Think of CI as a smoke test: red means definitely broken; green proves nothing about general quality. [B09-017]
- Think of a judge as a measuring instrument calibrated to one model version and one moment in the team's standards. Pinning both agent and judge matters because aliases can move both at once and make regressions almost impossible to localize (must). [B09-030]
- Think of a guardrail as a circuit breaker: instant, cheap, and trusted only if it almost never trips on good output. [B09-037, B09-041]
- Use the gap between product metrics and evaluator metrics as a detector: corroborate a monitor spike with session length and task completion before diagnosing; if engagement falls while evaluator metrics stay flat, an issue has probably gone undetected (heuristics). [B09-054, B09-059]

## Anti-patterns
- **CI pass rate as production quality**: the book calls it the most common mistake; a curated set says nothing about the bulk of traffic. [B09-005, B09-017]
- **Golden/prompt leakage.** Keep golden examples in a separate file or repository from agent and judge prompts and audit them regularly for overlap (must) [B09-018]. Automate the comparison of golden inputs with prompt content on each commit (should) [B09-019].
- **Bloated golden set**: costly to maintain, slow to debug; every item should guard one behavior worth keeping. [B09-021]
- **Drop-in model swap**: Voiceflow (late 2023) lost about 10 points of intent-classifier accuracy on an unchanged prompt after a GPT-3.5 version change. Test the new version on your own data with the old prompt first (heuristic). [B09-065, B09-022]
- **Unversioned aliases**: an Oct 2024 swap behind the gpt-4o alias made function calls come back as plain text; teams pinned to gpt-4o-2024-05-13 were fine. [B09-027, B09-030]
- **Inline LLM judge as guardrail**: user-visible latency. [B09-038]
- **Frozen golden set**: should add examples from real failures every cycle. [B09-055]
- **Unresolved metric conflicts** (e.g. brevity vs factual accuracy): should rank metrics explicitly, safety first, and decide conflict handling in advance. [B09-056]
- **Disconnected AI and product metrics**: investigate both output quality and UX when satisfaction falls. If traces reveal a previously unknown agent failure mode, define it and evaluate it. An incident in a known category may already have a suitable check. [B09-057, B09-003]
- **Only reading flagged traces**: judges miss subtle failures; should review random traces too and keep humans in the loop. [B09-058, B09-060]

## Code Examples (own code)
```python
# ADAPTATION. The SQL tool checks scope and parses its dialect before execution.
# Its preflight returns None on success or the reason for blocking the query.
def answer(question, generate, preflight, run, log):
    for attempt in (1, 2):
        sql = generate(question)
        reason = preflight(sql)
        if reason is None:
            return run(sql)
        log("guardrail_trip", reason=reason, attempt=attempt)
        if reason != "syntax":
            return f"Query blocked ({reason})."
    return "I could not generate valid SQL. Please rephrase the question."
```
- This example logs the guardrail result and allows one regeneration for invalid syntax. A scope violation stops immediately. [B09-039, B09-040, B09-046, B09-047]

```python
import re

def overlap_candidates(golden_inputs, prompt_texts, k=8):
    if k < 1:
        raise ValueError("k must be positive")
    prompts = [re.findall(r"\w+", prompt.casefold()) for prompt in prompt_texts]
    candidates = []
    for question in golden_inputs:
        words = re.findall(r"\w+", question.casefold())
        if not words:
            continue
        width = min(k, len(words))
        fragments = {tuple(words[i:i + width]) for i in range(len(words) - width + 1)}
        for prompt_index, tokens in enumerate(prompts):
            for i in range(len(tokens) - width + 1):
                phrase = tuple(tokens[i:i + width])
                if phrase in fragments:
                    candidates.append((question, prompt_index, " ".join(phrase)))
                    break
    return candidates
```
- Compare the golden inputs with all prompts automatically on each commit (should) [B09-019]. The function returns a matching phrase and the prompt index for review. Inspect its context to establish whether a test example was included, since common phrases can coincide.

## Reference Tables
**Traditional ML vs LLM agents (Table 9-2, reworded)**

| Aspect | Traditional ML | LLM agents |
|---|---|---|
| Test data | Large labeled sets after retraining | Few examples curated around failure modes; logic lives in prompts + base model |
| Failure modes | Data drift, concept drift, feature bugs | Prompt sensitivity, silent provider updates, hallucination, judge drift, multi-step reasoning errors |
| Quality | Accuracy/F1/AUC on clear labels | Subjective, multidimensional; custom evaluators, often judges, on sampled traffic |
| Determinism | Fixed version, same output | temperature > 0 varies output; CI must tolerate variation or repeat runs (must); nondeterministic tests may be marked flaky and rerun (may) [B09-004, B09-061] |

**CI check types (Table 9-3, real estate assistant)**: code validators can cover objective checks (tool-arg schema conformance; recipient email exists in the client DB); an LLM judge can cover tone against a human-verified persona reference (may). [B09-015]

**Numbers**

| Item | Value |
|---|---|
| Golden set start / mature | 20-50 / 100-200 [B09-020, B09-011] |
| Examples per new failure mode | 5-10 (example) [B09-053] |
| Production evaluators | 5-7 [B09-033] |
| Judge sample rate | 1%-5%, async [B09-034] |
| Guardrail FP rate before deploy | < 1% [B09-041] |
| Judge latency ruled out inline | 2-3 s [B09-038] |
| Max model version age | e.g. 6 months after newer exists [B09-028] |
| Judge revalidation | every few weeks [B09-049] |

## Worked Example
**ADAPTATION. A month-end billing regression.** Finance sees that February totals from the SQL agent disagree with the close report. Repeated requests to reconcile the same month corroborate the alert. [B09-054]

The metric assigns invoices to months in Los Angeles. Two test invoices posted on March 1, 2026 at 07:59 and 08:01 UTC for $80 and $20, respectively. Only the $80 invoice belongs to February locally. Inspection shows that the SQL buckets by UTC date and counts both in March.

The team adds this boundary case to its existing result-set evaluator. It also adds the local time zone to the metric definition used for SQL generation. A catalog check could catch an invented zone name [B09-066]. Both zone names in this incident are valid, so the regression checks the February dollar amount. After the fix passes CI, the team monitors the same reconciliation in production. [B09-053, B09-052]

Side case, drift diagnosis: the chapter opens with GPT-4 prime-identification accuracy dropping from 84% to 51% between March and June 2023 behind an unchanged endpoint. A regression run on a fixed schedule (nightly in the book) against current prompts would surface this (heuristic). If CI shifts with no change on your side, suspect API behavioral drift and confirm by rerunning the golden set on the pinned version (heuristic). [B09-063, B09-029]

## Key Takeaways
1. Gate deploys on golden tests and judge evals [B09-002]. A passing build establishes coverage of the tested cases. Overall production accuracy requires separate evidence [B09-005, B09-017].
2. Curate the golden set by failure mode, keep it out of every prompt, audit it, and cover newly confirmed failure modes and critical edge cases. [B09-010, B09-016, B09-018, B09-013]
3. Pin agent and judge versions; treat every model change as a CI-gated change plus fresh error analysis. [B09-027, B09-030, B09-026]
4. For production estimates based on judge labels, report corrected rates and confidence intervals [B09-035]. A 1%–5% sample is one starting point for asynchronous judging [B09-034]. Continue reviewing random traces daily [B09-032, B09-058].
5. Deterministic checks that take milliseconds can work well as guardrails [B09-039]. Before deployment, check that the guardrail flags fewer than 1% of sampled passing traces [B09-041]. Set its trigger response in advance [B09-046].

## Connects To
- **Ch 3**: error analysis feeds new failure modes and golden examples; real estate Example 3-1 is the running case.
- **Ch 4**: collaborative labeling defines "correct"; criteria drift drives judge recalibration.
- **Ch 5**: the evaluators reused as CI checks and online monitors; TPR/TNR validation and corrected rates.
- **Ch 6**: traces, spans, sessions.
- **Ch 8**: prompt-injection detection as a baseline guardrail.
- **Ch 10**: review interfaces that make the human steps of the flywheel practical.

## Data-agent lens (ADAPTATION)
- **ADAPTATION, Mode A.** Score each of the 23 checks PASS or FAIL. The checks cover four dimensions. **Metric definition** checks that the business meaning is settled. **Tool-call stages** checks selection, arguments and authorization, execution, and use of the result. **Result sanity** examines the observed values in context. **Answer faithfulness** checks the claims against the results and any calculations. If the trace leaves a check unresolved, mark that check FAIL and name the missing evidence. The agent can use deterministic evidence already available, such as a parser result. Interpreting the metric and the answer also requires semantic judgment. [B09-037, B09-038, B09-039, B08-006, B08-022]
- **ADAPTATION, Mode A response to FAIL.** Choose the action by cause. A recoverable SQL generation error may warrant one retry. Stop an unauthorized operation, and ask for clarification if a missing definition determines the answer. Apply the verdict in `data-agent-selfcheck` after any correction. An open N-class FAIL means `NO VALID ANSWER`. If only T-class checks still fail, use `REPORT WITH CONDITIONS` and name each failed check beside the value. When all checks pass, use `REPORT`. [B09-046, B09-047, B09-045]
- **ADAPTATION, existence checks**: the client-email and neighborhood-name checks generalize to verifying filter values against known dimension values and table/column names against the schema. [B09-015, B09-066]
- **ADAPTATION, Mode B.** For a check deployed as a synchronous guardrail, verify its false-positive rate on passing production traces before deployment. The book's guardrail threshold is below 1% [B09-041]. The project plan sets the acceptance thresholds for the four-dimension Mode A checklist on its seeded holdout.
- **ADAPTATION, Mode B golden set for text-to-SQL**: core question types, past wrong-number incidents, error-analysis edge cases (null handling, time windows, join fan-out), and items hitting different tools; score reference-based on result sets or gold SQL; store questions outside agent and judge prompts. [B09-010, B09-012, B09-018]
- **ADAPTATION, Mode B reports** should describe CI results as regression coverage. For a production pass rate estimated from an imperfect judge, report the corrected rate and confidence interval. [B09-017, B09-035]
- **ADAPTATION, trace logging for SQL agents**: question, generated SQL per attempt, tool errors, result-set shape, final narrative, user feedback. [B09-031, B09-069]
