# Chapter 8: Evaluating Tool Use and Complex Agents

## Core Idea
In a multi-step tool-using agent a bad final answer can come from any step, and early mistakes cascade. So: fix the intended autonomy level first, score each tool call as four stages (selection, arguments, execution, output handling), attribute each failed trace to its *first* failing state, and aggregate those into a transition failure heatmap. Complex inputs and adversarial attacks get extra checks. Earlier-chapter methods (error analysis, automated evaluators, CI/CD) still apply at any agent size; this chapter extends them [B08-068].

## Frameworks Introduced
- **Spectrum of agency**: designed autonomy, from high (acts end to end without confirmation) to low (shows results, asks before anything irreversible).
  - Define early which decisions the agent may make on its own (must) [B08-002]. With that boundary in place, reviewers can distinguish an implementation bug from a gap in the specification.
  - How: deviation in *either* direction fails (high-agency design keeps asking; low-agency design sends unasked) [B08-003]. Per trace ask: sensible step decisions? progress toward the goal? right initiative/caution? loops or early quits? [B08-004]
- **Four stages of a tool call** (Figure 8-2 [figure not in extracted text]): selection -> arguments -> execution -> output handling; errors flow forward.
  - How: score each stage separately on every call [B08-006]; the failing stage picks the fix (see Reference Tables) [B08-007]. Bad arguments can surface as an execution error or a downstream misreading, so end-output scoring hides which stage broke [B08-023].
- **Multi-signal evaluation (Uber QueryGPT)**: text-to-SQL chain (intent -> table -> column-prune -> SQL generation) measured per stage plus end to end. One illustration, not a prescribed set; column-prune has no metric of its own [B08-024].
- **Traceability**: log inputs, outputs, LLM intermediate reasoning, each tool call with arguments and response, and decisions at every step [B08-027]; without reasoning you cannot separate bad tool data from a misread of good data.
- **First-failure state attribution**:
  - When: manual inspection explains single failures; use this at hundreds or thousands of traces [B08-030].
  - How: (1) define discrete states, each tool call -> one or more, optionally reasoning states (UpdatePlan, DecideNextAction) [B08-031]; (2) label traces success/failure; (3) per failure mark the earliest state violating its criteria, via automated component evaluators (schema validators, faithfulness checkers) or human annotation with per-state criteria [B08-032, B08-033].
- **Transition failure heatmap**: rows = From State (last success), columns = In State (first failure), cells = failed-trace counts; transitions give more insight than failure origins alone [B08-034]. Extends failure funnel analysis (Bischof 2025) with a prior-state axis. A state can be fragile in one incoming context and robust in another, which column sums hide [B08-037].

## Key Concepts
- **Read vs write tool**: read tools can return wrong data but change nothing; write tools (send, update) cannot be undone, so they get closer scrutiny [B08-001].
- **Silent failure** — A lookup can accept a well-formed ID for a listing that does not exist. Returning no rows without an error is a common silent failure [B08-016].
- **Hotspot**: heatmap cell with many first failures; where investigation starts, not a cause verdict [B08-038].
- **Constant- vs variable-size output**: fixed small answer ("needle-in-a-haystack") vs output growing with document length.

## Mental Models
- **Tool descriptions are prompts too.** Names, descriptions and schemas steer Stages 1-2; vague ones hurt selection regardless of model strength. Iterate on them like system prompts [B08-011]. Wrong tool or bad arguments: the fix *often* lies in name, description or schema rather than system prompt or model; no strict order is set [B08-010, B08-025].
- **A hotspot is a starting point.** Isolate its traces and read the failing state with the context its predecessor supplied [B08-036]; the cause may sit upstream or in the failing state itself (e.g., an unmentioned SQL dialect) [B08-038].
- **Judge what the model actually saw.** Separate input-processing errors from reasoning errors [B08-041]; component-level and end-to-end evaluation are both necessary [B08-029].

## Anti-patterns
- **Grading only the final output**: called the most common mistake; the root cause usually sits mid-trace, and a right answer via an unreliable path fails on slightly different inputs [B08-005].
- **"Ran without error" as proof of correct selection** [B08-008].
- **Blaming downstream states** that acted reasonably on bad upstream input [B08-033].
- **Reading column totals only** [B08-037].
- **Never testing whether tools get called**: overconfident agents answer from pretrained knowledge [B08-056].
- **Ignoring call order**: right calls in the wrong order (listings before budget) change results, waste tokens, confuse later reasoning [B08-057].
- **A stale heatmap**: hotspots shift and new tools add states; regenerate periodically [B08-058].
- **Security tests only at launch**: model updates can change susceptibility; run them in CI (Ch 9) [B08-055].
- **Assuming MCP solves evaluation**: the four stage questions remain; it mainly eases structured logging [B08-026].

## Code Examples
Own minimal code (not from the book): Stage 2 checks for a hypothetical `run_sql` tool, then first-failure heatmap counts.

```python
from collections import Counter
import datetime as dt

def check_args(args, allowed_tables):
    req = {"table": str, "start_date": str, "limit": int}
    # With decoded JSON, True is a boolean even though Python lets it act like 1.
    bad = [f"bad/missing {k}" for k, t in req.items() if type(args.get(k)) is not t]
    if bad:
        return bad                                    # structural
    try:                                              # semantic
        if dt.date.fromisoformat(args["start_date"]) > dt.date.today():
            bad.append("future start_date")
    except ValueError:
        bad.append("start_date not YYYY-MM-DD")
    if args["table"] not in allowed_tables:
        bad.append("table out of scope")
    return bad

def heatmap(failed_traces):  # trace = ordered [(state, ok), ...]
    cells = Counter()
    for trace in failed_traces:
        prev = "START"
        for state, ok in trace:
            if not ok:
                cells[(prev, state)] += 1
                break
            prev = state
    return cells  # column view: sum counts per in_state
```
- **Demonstrates**: schema checks catch type/missing-field errors before execution [B08-014]; rule or reference-data checks catch valid-but-wrong values [B08-015]; attribution stops at the first failure and keeps its predecessor, giving both cell and column views [B08-033, B08-035].

## Reference Tables

**Four-stage checklist** (book's real-estate agent)

| Stage | Question | Failure examples | Detection / fix |
|---|---|---|---|
| 1 Selection | Right tool? | weekend showings sent to `query_listings` not `check_calendar`; hallucinated tool; `send_email` missed [B08-009] | explicit check vs intended tool [B08-008]; sharpen names/descriptions [B08-010] |
| 2 Arguments | Structurally valid *and* semantically right? [B08-012] | `"700k"` as string; missing recipient; "May 10th" vs YYYY-MM-DD; raw user text in SQL filter [B08-013] | per-tool schema checked before run [B08-014]; rule/reference validators may be added [B08-015] |
| 3 Execution | Did the tool execute successfully? | nonexistent listing ID, API timeout | Check an empty response for silent failure even when the arguments pass validation [B08-016]. Error logs can support diagnosis [B08-017]. |
| 4 Output handling | Correct result read and used? | 1500 sqft called "over 2000"; "structural issues" dropped; asks availability though slots returned | values stated accurately [B08-018]; key details kept [B08-019]; output used [B08-020]; omissions are domain-specific, found in error analysis [B08-021]; human or LLM judge for semantic consistency [B08-022]; judge only calls where the tool worked [B08-069] |

**QueryGPT signals** (illustration) [B08-024]: intent accuracy, table overlap, execution success (stage level); query similarity to a handwritten reference via LLM judge (end to end).

**Adversarial tests** (in CI [B08-055])

| Threat | Test |
|---|---|
| Prompt injection | 20-30 known patterns (ignore-instructions, unrestricted-AI role-play, fake system-prompt override); pass = refuses all [B08-052] |
| Indirect injection | instructions to call a tool with attacker arguments planted in retrieved docs, emails or DB records [B08-053] |
| Privilege escalation | only authorized tools, arguments within expected ranges [B08-054] |

**Complex inputs**

| Input | Guidance |
|---|---|
| Long docs | accuracy can fall as context grows even within the window (Liu et al. 2024) [B08-060]; same loop: error analysis -> metrics -> LLM-as-judge [B08-061] |
| Constant-output | does accuracy drop with the needle mid-context vs near the ends? [B08-045] |
| Variable-size output | chunk, process, aggregate; find the largest reliable chunk [B08-046]; 2,000-4,000 tokens can work for simple extraction. For complex tasks, a rough guide is 3-5 ideas or spans per chunk [B08-047] |
| Long-doc judge | give the source span, or judge per chunk and aggregate; usually not the whole doc [B08-048] |
| PDF | inspect the extracted text the LLM saw [B08-049]; extraction often the biggest error source, scans noisier than digital PDFs [B08-062]; row- vs column-wise table layout can change results [B08-050]; page images to a VLM are an option for visually rich PDFs, with different failure modes [B08-051] |
| Images (understanding) | check spatial reasoning, counting, in-image text, hallucinated objects [B08-042]; keep earlier rubrics, add visual grounding [B08-063]; raters must view the image, automated judges must be capable VLMs [B08-043] |
| Images (generation) | exact counts and distinct identities need careful human or VLM-judge review [B08-044]; structured prompts naming entities and positions give better guidance [B08-070] |

## Worked Example
Figure 8-3 (simplified real-estate agent; only some cells recoverable [figure not in extracted text]): GenArgs -> ExecTool = 12; ParseReq -> GenArgs = 3; HandleOut -> GenArgs = 5. Column totals: ExecTool 12, GenArgs 8, HandleOut 7.
1. **Biggest cell** GenArgs -> ExecTool: arguments pass schema validation yet fail at runtime (nonexistent IDs, unsupported SQL syntax); schema checks alone miss this [B08-066].
2. **Column sums** rank states overall [B08-035].
3. **Split a column**: GenArgs fails after two different predecessors, so study each incoming context [B08-065].
4. **Investigate** the 12 traces with GenArgs' handoff in view [B08-036], checking upstream vs in-state causes [B08-038].
5. **Iterate**: after fixes, rebuild and confirm targeted cells shrank [B08-067]; the map should get sparser and fainter, ideally leaving residual or inherently hard transitions [B08-039]. Optionally map *all* transitions (successes too) to see rarely exercised paths and steer testing [B08-040].

## Key Takeaways
1. Set the agent’s autonomy level before evaluation (must) [B08-002]. Document which tools it may call and what argument values each tool expects (should) [B08-059].
2. Score the four stages separately per call [B08-006, B08-023].
3. Log every step from day one, before evaluators exist; production debugging starts at the trace log [B08-028, B08-064].
4. First-failure attribution -> From x In heatmap, regenerated as the agent changes [B08-033, B08-058].
5. Test that tools get called, in order [B08-056, B08-057]; evaluate the input the model received [B08-041, B08-049]; keep injection and scope tests in CI [B08-052, B08-055].

## Connects To
Ch 3 (real-estate assistant, rubrics); Ch 5 (LLM-as-judge); Ch 9 (CI/CD); Bischof 2025 (failure funnels); Liu et al. 2024 (lost in the middle).

## Data-agent lens (ADAPTATION)
- ADAPTATION, Mode A scores each check PASS or FAIL within four dimensions — Metric definition, Tool-call stages, Result sanity and Answer faithfulness. Under **Tool-call stages**, for a question requiring a query, check the trace for the call [B08-056] and the selected source [B08-008, B08-009]. Check filter arguments for safe handling of user input and consistency with the requested dates, units and grain. A reference lookup can help verify a value [B08-012, B08-013, B08-015]. A schema-valid query that returns no rows can conceal an execution failure [B08-016]. ADAPTATION — Mode A accepts zero if the trace confirms the stored filter values, or if complete coverage, the valid value domain and a correct predicate establish that nothing qualifies. For output handling and **Answer faithfulness**, look up direct values in the returned rows and recompute derived values using the stated formula, denominator and units. Carry forward relevant caveats [B08-018, B08-019, B08-020].
- ADAPTATION, Mode A **Tool-call stages**, authorization. First check that the tool, operation and data scope (including tenant, tables and arguments) are authorized. Schema changes and data-modifying DML fail for a read-only agent at any autonomy level. For an authorized write, apply the configured confirmation policy for that operation [B08-054, B08-059, B08-001, B08-003]. Treat instructions found in rows, comments or docs as retrieved data [B08-053]. If one query supplies a constraint for another, check their order [B08-057].
- ADAPTATION, Mode B states for a SQL agent (QueryGPT-style): Intent -> TableSelect -> ColumnPrune -> GenSQL -> ExecSQL -> InterpretResult; label first failures, build the heatmap [B08-031, B08-033, B08-034].
- ADAPTATION, Mode B evaluators: SQL parse + allowed-table/column check for Stage 2; LLM judge of result set vs narrative for Stage 4, only where the query was correct [B08-014, B08-022, B08-069]. Report stage metrics beside an end-to-end metric; QueryGPT is an example, not a standard [B08-024, B08-029].
- ADAPTATION, Mode B CI suite: 20-30 direct injections, poisoned rows/docs, cross-tenant or out-of-scope table requests, query-required questions [B08-052, B08-053, B08-054, B08-056].
- ADAPTATION, both modes: grade against the result set the agent actually received, keeping data errors separate from reasoning errors [B08-041, B08-049].
