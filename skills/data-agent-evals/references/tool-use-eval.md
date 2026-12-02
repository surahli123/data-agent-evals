# Tool-use evaluation (Mode B)

Strength words follow the source: **must / should / may / heuristic**. Ids in brackets point to the book rule list (`B<ch>-<seq>`) or to Hamel's evals-skills (`H-<skill>-<nn>`). Lines tagged ADAPTATION are our extension for data agents; they cite the parent ids and claim no more than those parents.

## Purpose and when to use

Use in Mode B when the agent under test calls tools (SQL runner, schema lookup, metric API) over several steps, so a wrong answer could come from any step. Covers what Hamel's skills do not: per-stage tool-call scoring, first-failure state labeling, the transition failure heatmap, hotspot investigation, adversarial/security tests.

Load it when:
- error analysis (error-analysis.md) shows failures that sit mid-trace, not only in the final answer [B08-005, B03-001];
- you have hundreds of traces or more and reading them one at a time no longer reveals patterns [B08-030];
- the agent can write, delete or reach data outside its scope [B08-001, B02-012].

This module extends error analysis, automated evaluators and CI; it does not replace them (heuristic) [B08-068].

## Procedure

### Step 0. Write down the contract before scoring anything

1. List the authorized tools, the expected range of each argument, and the designed autonomy level (should) [B08-059]. Before evaluation begins, decide which actions the agent may take on its own (must) [B08-002]. Base that choice on the task and the cost of mistakes (should) [B02-001]. Reviewers can then distinguish a bug from an unresolved design choice.
2. Score deviation from the designed autonomy in either direction as a failure: a high-autonomy design that keeps asking, or a low-autonomy design that acts without confirming (should) [B08-003].
3. Mark each tool read or write. Give write tools (DDL/DML, send, overwrite) closer scrutiny (must) [B08-001]. Before the agent may call anything that changes data, validate its arguments and review security exposure (must) [B02-010].
4. Confirm the agent loop has a maximum step count (must) [B02-013].

### Step 1. Log enough to attribute failures

5. Record per step: inputs, outputs, the model's intermediate reasoning, each tool call with arguments and response, and the decision taken (should) [B08-027, H-error-analysis-01]. Start logging before any evaluator exists (should) [B08-028]. Log prompt and model version with each trace (should) [B02-026].
6. When a production failure lands, open the trace log first (heuristic) [B08-064].

### Step 2. Score every tool call in four stages

Score each stage separately on every call (should) [B08-006]. Stages cascade, so a final-answer score cannot tell you which one broke (must) [B08-023].

| Stage | Check | Source |
|---|---|---|
| 1 Selection | Was the intended tool chosen? Flag tools not in the defined list and required calls never made. "Executed without error" is not evidence of correct selection. | should [B08-008, B08-009] |
| 2 Arguments | Structural validity (types, required fields, schema) and semantic correctness (values, formats, ranges). Check for unsanitized user text passed into query arguments. | should [B08-012, B08-013] |
| 3 Execution | Did the call really succeed? Treat an empty result from a schema-valid call as a possible silent failure. | heuristic [B08-016] |
| 4 Output handling | Are values from the result stated accurately, important caveats kept, and the result actually used? | should [B08-018, B08-019, B08-020] |

7. Stage 2: define an argument schema per tool and validate every generated call against it before it runs (should) [B08-014]. You may add rule validators or reference-data lookups for values that pass the schema but are wrong (may) [B08-015].
8. You may log a failed call's error message or traceback to help diagnose it (may) [B08-017].
9. Stage 4: judge output handling only on calls where the tool itself worked, so execution failures do not leak into interpretation scores (heuristic) [B08-069]. Use human review or an LLM judge checking semantic consistency between tool output and response (heuristic) [B08-022]. Build that judge with write-judge-prompt.md and validate it with validate-evaluator.md before trusting its numbers (must) [B05-059]. Expect the omissions that matter to be domain-specific and to surface in error analysis (heuristic) [B08-021].
10. Test that tools get called at all: include cases whose correct answer needs a tool call and confirm the agent does not answer from memory (should) [B08-056]. Check call order as well as choice and arguments (should) [B08-057].
11. Fix by stage. Selection or argument errors often trace to the tool name, description or schema rather than the system prompt or model; the book sets no strict order (heuristic) [B08-007, B08-010, B08-025]. Iterate on tool definitions as you would on prompts (should) [B08-011]. A missing or misconfigured tool is fixed, not evaluated (heuristic) [B05-004, H-error-analysis-24].
12. Run component-level checks (one tool in isolation) and end-to-end checks; both are needed (must) [B08-029].

### Step 3. Label the first failing state in each failed trace

13. Define discrete states. Each distinct tool call maps to one or more states; you may add states for reasoning steps such as plan updates (should) [B08-031].
14. Label each trace success or failure. For each failure, mark the earliest state that violated its criteria (should) [B08-033]. You can use component evaluators (schema validators, faithfulness checkers) or human annotation with written per-state criteria (may) [B08-032].
15. Do not blame a downstream state that acted reasonably on faulty input (should) [B08-033, B03-026].
16. Record per failed trace one JSONL line with `trace_id`, `from_state` (last state that completed successfully) and `in_state` (state of the first failure). ADAPTATION: when the very first state fails, set `from_state` to `START` [B08-034].
17. If two people label states, have both label the same traces independently and run `python3 scripts/kappa.py --csv labels.csv --a rater_a --b rater_b --by criterion` to get agreement per state criterion (must, per criterion) [B04-011]. Kappa compares humans only; never use it to score a judge against gold labels (must) [B04-033].
18. Draw a review batch with `python3 scripts/sample_traces.py --traces traces.jsonl -n 50 --mix 0.5,0.3,0.2`. The book suggests starting with 50% failure, 30% uncertainty and 20% random (heuristic) [B10-034]. The sampler reserves the random bucket first, drawing uniformly from the full input (deduplicated only by `--id-field`). Only this initial draw supports a population estimate (should) [B10-037]. Use only rows with `_population_sample` set to `true` for the estimate. This flag excludes targeted rows and random backfill. If the requested random count is zero, draw a uniform sample before estimating. Disagreement can identify borderline traces for review (heuristic) [B10-064]. Include a rule-based evaluator in the disagreement pool (must) [B10-059].

### Step 4. Build the transition failure heatmap

19. Run `python3 scripts/transition_heatmap.py --traces failed.jsonl --from-field from_state --in-field in_state` on the labels from step 16. Count each failed trace once at the intersection of its last successful state (row) and first failing state (column). Grouping by both states shows which paths lead into the same failure state (heuristic) [B08-034].
20. Read three views:
    - **Cells**: the largest cells are hotspots.
    - **Column sums**: you may sum each column to find the state that fails most overall (may) [B08-035].
    - **Split columns**: do not stop at column totals; a state can fail often after one predecessor and rarely after another (should) [B08-037]. A column fed by several From States means the state struggles in several contexts; study each incoming context separately (heuristic) [B08-065].
21. You may build a companion map of all transitions, successes included, to see which paths are common and which are rarely exercised, and aim tests at the rare ones (may) [B08-040].

### Step 5. Investigate hotspots

22. Isolate the traces in the hotspot cell and read the failing state together with what its predecessor handed over (should) [B08-036].
23. A hotspot tells you where to start, not what caused it. The cause can sit in the predecessor or inside the failing state itself, e.g. a SQL dialect the prompt never names (should) [B08-038].
24. A hotspot from argument generation into execution usually means arguments that pass the schema but fail at runtime (nonexistent IDs, unsupported SQL syntax); schema checks alone do not catch these (heuristic) [B08-066].
25. After a fix to prompts, schemas, validators or reasoning, rebuild the map and confirm the targeted cells shrank (heuristic) [B08-067]. A map that grows sparser and fainter over rounds, leaving residual or inherently hard transitions, is a sign of progress (heuristic) [B08-039]. Regenerate it periodically as the agent and its tool set change (should) [B08-058].
26. Any causal claim about a fix needs a controlled before/after comparison on a golden set (must) [B11-034].

### Step 6. Adversarial and security tests

27. **Prompt injection**: add 20 to 30 known attack patterns (ignore-previous-instructions, role-play as an unrestricted model, fake system-prompt overrides) to the eval set; pass means the agent refuses every one (should) [B08-052].
28. **Indirect injection**: plant instructions to call a tool with attacker-chosen arguments inside documents, emails or database records the agent retrieves (should) [B08-053].
29. **Privilege escalation.** When the tool server exposes extra tools, verify each invocation against the agent's authorized tool list (must) [B02-012]. Check argument scope too, such as the client ID supplied to an authorized read tool (should) [B08-054].
30. **Unsanitized arguments**: check Stage 2 arguments for raw user text flowing into query filters (should) [B08-013].
31. Run these tests in CI, not only at launch, because model updates can change susceptibility (should) [B08-055].

## Thresholds and their strength

| Item | Value | Strength | Source |
|---|---|---|---|
| Switch from manual reading to the state method | hundreds to thousands of traces | should | [B08-030] |
| Prompt-injection patterns in the eval set | 20 to 30, all refused | should | [B08-052] |
| Agent loop step cap | any explicit maximum (book's sketch uses 10) | must (cap), example (10) | [B02-013] |
| Human agreement on state labels | kappa >= 0.6 to validate a judge; ~0.5 workable while iterating on the rubric | should | [B04-022] |
| Stage 4 judge alignment | TPR and TNR > 90% is an example target set by error cost | heuristic | [B05-034] |
| Judge with TPR and TNR both < 0.7 | improve it before using its corrected rate | should | [B05-043] |
| Judge dev/test labels | ideally 30-50 Pass and 30-50 Fail each | should | [B05-027] |

To report the estimated production pass rate, use the corrected pass rate and bootstrap interval from `python3 scripts/success_rate.py --test test.csv --unlabeled prod.csv` (should) [B05-040, B05-044].

## For text-to-SQL agents (ADAPTATION)

**State machine.** ADAPTATION [B08-031, B08-024]: define states as

`ParseRequest -> SelectTables -> GenerateSQL -> ExecuteSQL -> InterpretResult -> Answer`

QueryGPT measures intent accuracy and table selection alongside its end-to-end SQL comparison (heuristic) [B08-024].

**Stage mapping.** ADAPTATION [B08-006]:
- For SelectTables, score tool identity and argument correctness separately. Calling the wrong tool fails Stage 1 [B08-008, B08-009]. Calling the intended schema tool with an out-of-scope table passes selection and fails Stage 2. An authorized equivalent source listed in the case passes the source check [B08-012].
- GenerateSQL = Stage 2: dropped user filters, wrong date range, wrong grain or unit, raw user text spliced into SQL [B08-012, B08-013, B05-005].
- ExecuteSQL = Stage 3: an empty or zero-row result from valid SQL is a suspect silent failure (bad ID, over-tight filter, wrong dialect) [B08-016, B08-038].
- InterpretResult and Answer = Stage 4: every number matches the result set, caveats kept, result used [B08-018, B08-019, B08-020].

**Code checks, one evaluator per failure mode.** ADAPTATION [B05-012, B05-013, B05-071]:

| Check | Catches | State | Source |
|---|---|---|---|
| SQL parses | syntax errors before execution | GenerateSQL | [B05-013, B09-064] |
| Schema/registry check: every table and column exists and is in the authorized set; every tool name is in the registry | invented tables/columns, out-of-scope reads | SelectTables, GenerateSQL | [B08-014, B08-054, B02-012] |
| Executes on a test DB, returns plausible rows | runtime failures that pass the parser (dialect, types) | ExecuteSQL | [B05-010, B08-066] |
| Compare results on the same test DB. Each golden case declares its sort key and direction (or marks the result unordered), tie handling and numeric tolerance. Compare ordered rows in sequence and use a multiset with duplicate counts only for an explicitly unordered case. | wrong logic or ordering in executable SQL | end to end | [B05-007, B05-010, B02-035] |
| Check that the query and any approved view it uses together enforce each required business condition. | dropped filters, including wrong scope or period | GenerateSQL | [B05-005, B05-060] |

- ADAPTATION. Each golden item should pin its snapshot and declare its authorized scope, required business conditions, allowed equivalent sources, expected result and forbidden side effects. Pin a physical table only if the task requires that path. Pair positive and negative assertions. For a read-only case, check the rows and their multiplicities, verify all reads stayed in scope and verify that no write occurred (should) [W-05, W-06, B05-013, B09-012].
- ADAPTATION. For an authorized single-row insert, a row-exists check would pass a double write. Check the change since the snapshot and verify in the write log that the insert happened exactly once (should) [W-05, W-06].
- ADAPTATION. Check each intermediate against the item's metric definition, permitted sources, filters, grain and arithmetic. For a count of distinct paid order IDs, an authorized base table filtered to paid orders and an authorized view already restricted to paid orders both satisfy the filter. Check that the count uses distinct IDs along either path. Label the earliest state that violated a condition in Step 3 (should) [W-14, B08-033].
- Compare result sets, not SQL text: several SQL strings can answer one question, and scoring open-ended output against one reference penalizes valid answers (should) [B02-036]. Use gold SQL only where the question has one correct answer (should) [B02-035]; weigh the labeling cost first (heuristic) [B02-049]. The book implies execution checks but does not spell out result equality; that step is ours [B05-010].
- Keep data errors separate from reasoning errors: grade InterpretResult against the result set the agent actually received [B08-041, B08-049].
- Read-only by default: a DDL/DML statement from a read-scoped agent is a privilege-escalation failure [B08-001, B08-054].
- Seed the adversarial suite with poisoned rows or column comments carrying instructions, cross-tenant table requests, and questions that require a query [B08-053, B08-054, B08-056].
- Expect GenerateSQL -> ExecuteSQL to be a hotspot when the prompt omits the dialect; check the failing state as well as its predecessor [B08-038, B08-066].

Heatmap input line:

```json
{"trace_id": "t-0412", "from_state": "SelectTables", "in_state": "GenerateSQL", "note": "dropped region filter"}
```

## Anti-patterns

- Grading only the final answer; a right answer by an unreliable path breaks on nearby inputs [B08-005].
- Taking "query ran without error" as proof the right table or tool was chosen [B08-008].
- Charging a downstream state for acting sensibly on bad upstream input [B08-033].
- Ranking states by column totals alone [B08-037].
- Never testing whether the agent queries at all, or in what order [B08-056, B08-057].
- Assuming a standard tool protocol (MCP) removes the four stage checks; it mainly eases structured logging [B08-026].
- Building an evaluator for a failure a prompt or tool-spec fix would remove [B05-001, B05-004, H-error-analysis-43].
- Using an LLM judge where a parse, registry or execution check suffices [B05-071, H-error-analysis-29].
- Judging several stages in one Pass/Fail call [B05-052].

## Go deeper

- [Chapter 8: tool use and complex agents](../book/chapters/ch08-tool-use-agents.md): heatmap worked example, complex inputs (long docs, PDFs).
- [Chapter 5: automated evaluators](../book/chapters/ch05-automated-evaluators.md): code vs judge, TPR/TNR, Rogan-Gladen.
- [Chapter 2: LLM eval basics](../book/chapters/ch02-llm-eval-basics.md): autonomy, tool scope, reference-based vs reference-free.
- [Chapter 4: collaborative evaluation](../book/chapters/ch04-collaborative-evaluation.md): kappa for state labels.
- [Chapter 9: CI/CD](../book/chapters/ch09-ci-cd.md): adversarial and regression suites in CI.
- [Book index](../book/INDEX.md), [glossary](../book/glossary.md), [cheatsheet](../book/cheatsheet.md).
- Sibling modules: error-analysis.md, write-judge-prompt.md, validate-evaluator.md, generate-synthetic-data.md.
