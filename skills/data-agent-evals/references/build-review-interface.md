# Build a Review Interface (data agents)

Purpose: build a lightweight browser tool in which a domain expert reads data-agent traces one at a time and records PASS/FAIL labels that feed error analysis, judge validation and the golden set.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers.

When to use (Mode B): before or during error analysis, when the owner must read and label more than a handful of traces and no existing tool shows SQL, query results and the final answer together. Mode A (runtime self-check) has no UI and does not use this file.

Strength words follow the book (must / should / may / heuristic). A line citing only an H id has no book counterpart.

## Procedure

### Step 0: Decide whether to build

1. If the team already has an observability platform that can browse traces, review in it for about a week first, write down each friction point, and fix those before building anything new (should) [B10-003].
2. If that platform already supports the review workflow you need, you may skip the custom build (may) [B10-065]. Off-the-shelf tools are a fair starting point; move to a custom UI with domain views as the process matures (heuristic) [B10-060].

### Step 1: Minimal build

3. Build one HTML page that loads traces from a file, shows one trace at a time with PASS and FAIL buttons, a free-text notes field and Next/Previous navigation, and saves labels to a local file (CSV, SQLite or JSON) [H-build-review-interface-01] [B10-049, B10-062]. Customize to the domain only after this works.
4. Accept traces from any source file (JSON, JSONL or CSV); do not hard-code one producer's format [H-build-review-interface-23].
5. Keep trace selection out of the app: a separate script writes the batch file the app loads [H-build-review-interface-24]. A scheduled job may build each batch and notify reviewers when it is ready (may) [B10-043].

### Step 2: Display each trace

6. Render every data type in its native, readable form: markdown rendered, code highlighted, JSON pretty-printed and collapsible, tables as HTML tables, URLs as clickable links [H-build-review-interface-02] [B10-004, B10-012]. Put the user query on top and context in a sidebar (heuristic) [B10-004].
7. Hide elements repeated on every trace, such as a shared system prompt, inside a `<details>` toggle [H-build-review-interface-03] [B10-013].
8. Pull key metadata out of the trace body and show it as a header or badges [H-build-review-interface-04]. Include agent version, user segment and automated evaluator verdicts, so reviewers see version-specific regressions (should) [B10-022]. For agents, also show per trace: tool-call count, tools run and their order, retrieval count and whether results were used, rank of results used, tokens and cost, per-step latency (should) [B10-052].
9. Give user, assistant, tool-call and system messages distinct left-border colors [H-build-review-interface-05].
10. Group a tool call's arguments and its result in one expandable panel. Indentation or a shared border can show that they belong together [H-build-review-interface-06] [B10-004]. Place tool returns next to the final output so the reviewer can check three things: the returns satisfy the query's constraints, the agent chose the right items from them, and the output states them correctly (heuristic) [B10-063].
11. Keep the request and output easy to find (should) [B10-012]. You may collapse verbose tool JSON, intermediate reasoning and debug details behind toggles (may) [H-build-review-interface-07, B10-013].
12. Make the part being judged, usually the final output, visually dominant; bold factual entities such as amounts, dates and names so errors stand out (should) [H-build-review-interface-08] [B10-017].
13. Show the full trace, intermediate steps included, not only the final output; collapse steps by default but keep them one click away [H-build-review-interface-09] [B10-013 (may); B10-050 (should, mature interface)].
14. Sanitize rendered LLM output: strip raw HTML and block markdown images that could act as tracking pixels [H-build-review-interface-10].
15. You may show the source input, the output and the prompt that produced it side by side (may) [B10-054].

### Step 3: Collect feedback

16. Record one verdict per trace; the reviewer judges the whole trace, not single spans [H-build-review-interface-11] [B03-029, B06-007]. On top of that verdict, let the reviewer highlight the exact sentence or step that failed (should) [B10-019].
17. Make binary PASS/FAIL the primary action [H-build-review-interface-12] [B04-029, B03-053]. At first offer only PASS, FAIL and Defer (should) [B10-018]. The book also allows a numeric quick rating (may) [B10-014]; keep binary as the default.
18. Provide a free-text notes field for open-coding observations [H-build-review-interface-13] [B03-024, B10-053]. Require a rationale whenever FAIL is chosen (should) [B10-009]. The note names the first, most upstream failure, not every downstream symptom (should) [B03-026]. Quick-select comment templates may be offered (may) [B10-020].
19. Make the Defer button easy to spot so reviewers can leave a trace unlabeled when they are unsure how to score it (should) [H-build-review-interface-14] [B10-021, B10-007].
20. Auto-save on every action [H-build-review-interface-15].
21. Do not ship failure-mode tags in the first build; add them as checkboxes, dropdowns or picklists only after error analysis has produced the categories [H-build-review-interface-16] [B03-039, B10-050]. When added: reveal the tag panel only after FAIL (should) [B10-018]; show each failure mode's definition on screen (should) [B10-010]; use familiar rubric terms in the UI (should) [B10-006]; store one binary column per failure mode per trace (should) [B03-042]. Structured tags cut label ambiguity and rank among the three highest-leverage features, with hotkeys and clustering (heuristic) [B10-069, B10-051].
22. Support undo of the last action [H-build-review-interface-22] [B10-007]. Also let reviewers edit earlier labels, add failure categories mid-session and update the rubric; without this, criteria drift silently corrupts the labels (should) [B10-026].

### Step 4: Navigation and status

23. Provide Next/Previous buttons and arrow-key navigation [H-build-review-interface-17] [B10-007].
24. Show position and progress, e.g. "12 of 87 remaining", plus the current trace's feedback status (should) [H-build-review-interface-18] [B10-005].
25. Allow jumping to a trace by ID [H-build-review-interface-19].
26. Show labeled vs unlabeled counts, grouped by the key dimensions so reviewers know when a slice is done (should) [H-build-review-interface-20] [B10-025].
27. Bind hotkeys before any other enhancement (should) [H-build-review-interface-21] [B10-015, B10-016]. Default map: arrows = navigate, `1` = PASS, `2` = FAIL, `D` = Defer, `U` = Undo, `Cmd+S` = save, `Cmd+Enter` = save and next [H-build-review-interface-21]. Once tags exist, add one hotkey per failure mode (should) [B10-015]. Keep every action reachable by mouse for novices (should) [B10-011].

### Step 5: Sampling script (outside the app)

28. For the first build, start with a random sample [H-build-review-interface-25]. A small uniform draw can give an imprecise estimate and miss rare failures (heuristic) [B10-029]. Aim to cover different features and input types. In a large initial dataset, you can sample across query clusters or keyword groups (may) [B03-007].
29. Once automated failure markers exist, send every flagged trace to the queue (should) [B10-031]. Never sample on failure markers alone (must) [B10-032].
30. Once two or more evaluators exist, add uncertainty sampling: a trace passes some criteria and fails others, a judge flips across repeated runs at temperature > 0, or a code check and an LLM judge disagree (may) [B10-030, B10-027]. The evaluator pool for disagreement must include at least one rule-based evaluator (must) [B10-059].
31. The queue can mix random, uncertainty and failure-driven samples (may) [B10-033]. One starting mix is 50% failure-driven / 30% uncertainty / 20% random (heuristic) [B10-034]. Rare failures (e.g., below 5%) favor more random and uncertainty sampling (heuristic) [B10-035]. Common failures (e.g., above 20%) favor more failure-driven sampling (heuristic) [B10-036].
32. Include a uniform draw from all production traces in each analysis session (must) [B11-038]. Reserve it first and use only this draw to estimate overall quality (should) [B10-037]. Each review session also needs a random sample from the traces that passed every automated check (must) [B10-058]. Report missed failures in that sample against its own denominator.

### Step 6: Additional features (after the core works)

33. Add a toggleable reference panel beside the trace with ground truth, expected answers or rubric definitions [H-build-review-interface-26] [B10-010, B10-006]. Show a reference answer only where the question has one correct answer (should) [B02-035, B02-036].
34. Add filters on product dimensions such as channel, user type and pipeline version [H-build-review-interface-27] [B10-023]. Add search by keyword, by metadata (agent version, user segment, failure tags) and by semantic similarity (should) [B10-040]. From one bad trace, search for rephrased siblings to confirm a systematic failure (heuristic) [B10-041].
35. Show representative traces for a group and let the reviewer open its members [H-build-review-interface-28]. You can group related traces by metadata or semantic similarity (may) [B10-038]. Embedding-based clustering is an option (may) [B10-039]. Cluster counts can overlap; do not read them as a partition (heuristic) [B10-068]. Treat cluster labels as hypotheses until traces are read (must) [B11-036]. Bulk-label a cluster only with care (may) [B10-024].
36. Turn findings into action (should) [B10-061]: send labeled traces, failures first, to the CI golden set (should) [B10-045]; one-click "add to golden set" and "file bug with trace prefilled" buttons are optional (may) [B10-047]; compare human labels with LLM-judge verdicts and revise the judge when humans keep failing what it passed (should) [B10-046]; a dashboard of top failure types and human-vs-judge disagreement is optional (may) [B10-048].

### Step 7: Design checklist

- [ ] Same layout, controls and terms on every trace (should) [H-build-review-interface-29] [B10-008, B10-006]
- [ ] PASS and FAIL differ in color and size; FAIL demands a rationale (should) [H-build-review-interface-30] [B10-009]
- [ ] Hotkeys trigger every primary action [H-build-review-interface-31] [B10-015, B10-016]
- [ ] Full trace reachable while sections are collapsed [H-build-review-interface-32] [B10-013]
- [ ] Labels persist with no explicit save [H-build-review-interface-33]
- [ ] One verdict per trace is the default, span highlights optional [H-build-review-interface-34] [B10-019, B06-007]
- [ ] Native rendering everywhere: markdown as HTML, highlighted code, pretty JSON, HTML tables, live links [H-build-review-interface-35] [B10-004]

### Step 8: Test the tool

37. Load representative traces, take Playwright screenshots, and check layout hierarchy, readability (no raw JSON blobs or unrendered markdown), visual polish and behavior at several window sizes [H-build-review-interface-36].
38. Write a Playwright script for the full workflow: load, PASS, FAIL with a note, Defer, navigation by buttons and keys, counter updates, expanding collapsed sections, every hotkey [H-build-review-interface-37].
39. Reload the page and confirm the saved labels are still there [H-build-review-interface-38].
40. If nobody uses the tool after rollout, friction is a likely explanation (heuristic) [B10-042].

## For text-to-SQL agents (ADAPTATION)

Each item is our adaptation for analytics agents; parent ids in brackets.

- **Trace layout.** Top to bottom: the question; the generated SQL, highlighted; the result as an HTML table with row count; the narrative answer. Flag an empty result from a valid query as a possible silent failure. Highlight every number in the answer and link it to its source cell or aggregate, so "number in prose = number in result" is a one-click check. Sidebar: tables and columns touched, the metric definition used, SQL dialect. ADAPTATION [B10-004, B10-063, B10-017, B08-016, B08-018]
- **Badges.** SQL attempts and retries, query errors, rows returned, rows or bytes scanned, tokens and cost, latency per step, agent version, and any Mode A self-check verdicts. ADAPTATION [B10-052, B10-022]
- **Reference panel.** For questions with a single correct result, show the gold SQL and compare the returned rows, columns and values. Use the case's declared sort key, direction, tie handling and numeric tolerance. Only a case marked unordered uses a multiset comparison, which keeps duplicate rows. ADAPTATION [H-build-review-interface-26, B02-035, B02-036]
- **Verdict criterion.** Grade the answer against the question and the item's conditions. For an ambiguous question, display its `expected_behavior` and any permitted default definition so the reviewer can grade the first response. The FAIL rationale names the first broken step, e.g. an out-of-scope source before a wrong total. A reviewer may tag the stage (selection, arguments, execution, output handling). ADAPTATION [B10-009, B03-026, B08-033, B08-006]
- **Candidate tags to test in error analysis, not to ship in v1:** wrong filter or time window; wrong join grain or row fan-out; wrong metric definition; null or duplicate handling; dialect error; number misreported from the result. Keep only those the traces confirm; one binary column each. ADAPTATION [H-build-review-interface-16, B03-039, B03-042]
- **Sampling signals.** Failure markers: SQL errors, empty results, repeated retries, individual Mode A checks marked FAIL. Uncertainty: a code-based result-match check disagrees with an LLM judge, which also puts a rule-based evaluator in the pool. Keep the random slice of passed traces. ADAPTATION [B10-031, B10-030, B10-059, B10-058]
- **Golden-set export.** Keep the question, gold SQL, expected result and its comparison rules, failure tags, and source trace ID together in one JSONL row. Include the authorized scope, required business conditions and allowed equivalent sources. For an ambiguous question, export the same `expected_behavior` and permitted definition that the reviewer saw. ADAPTATION [B10-047, B10-045]
- **Lightweight form.** One self-contained HTML file plus a python3 stdlib server (`http.server`) that appends each label to `labels.jsonl`. With no server available, auto-save to `localStorage` and add an "Export JSONL" button. No third-party dependencies. ADAPTATION [H-build-review-interface-01, H-build-review-interface-15]
- **Read-only.** Never execute SQL from the review UI; show SQL and result cells as escaped, inert text. ADAPTATION [H-build-review-interface-10]
- **Hosts without Playwright** (e.g. a cloud session): run at least the reload-persistence and hotkey checks by script, and report the visual review as NOT VERIFIED. ADAPTATION [H-build-review-interface-36, H-build-review-interface-37, H-build-review-interface-38]

## Anti-patterns

- Reviewing agent traces as raw JSON in a spreadsheet [B10-002]
- Showing only the final answer and hiding tool calls, SQL and results [H-build-review-interface-09] [B10-052]
- Shipping failure tags before error analysis has produced them [H-build-review-interface-16]
- Sampling only flagged failures, or dropping the random slice of passed traces [B10-032, B10-037, B10-058]
- Accepting FAIL with no rationale, or forcing a verdict where Defer belongs [B10-009, B10-021]
- Locking labels so reviewers cannot revise them as criteria sharpen [B10-026]
- Reading cluster names as failure modes before reading the traces [B11-036]
- Labels that never reach the golden set, the judge check or a bug ticket [B10-061]
- Executing SQL or rendering raw HTML from agent output inside the review page (ADAPTATION) [H-build-review-interface-10]

## Go deeper

- [Chapter 10: Interfaces for Human Review](../book/chapters/ch10-human-review-interfaces.md): heuristics, sampling blend, maturity ladder
- [Chapter 3: Error Analysis](../book/chapters/ch03-error-analysis.md): open and axial coding that produce the tags
- [Chapter 8: Tool-Use Agents](../book/chapters/ch08-tool-use-agents.md): four tool-call stages, silent failures, first-failure attribution
- [Chapter 11: Trace Data Analysis](../book/chapters/ch11-trace-data-analysis.md): clusters as hypotheses, random calibration slice
- [Error analysis](error-analysis.md): run the labeling session this tool supports
- [Validate evaluator](validate-evaluator.md): use the human labels to measure judge TPR/TNR
- [Book cheatsheet](../book/cheatsheet.md)
