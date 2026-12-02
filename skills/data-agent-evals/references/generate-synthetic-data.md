# Generate synthetic data

Purpose: build a test set of analytics questions (plus gold answers) that covers where a data agent is likely to fail, so error analysis has traces to read.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers.

Use this in Mode B when there are no logged questions or traces yet, when a question type is sparse or missing in the logs, or when you want to stress-test a specific failure hypothesis. Mode A (data-agent-selfcheck) never runs this; see the last bullet of the text-to-SQL section for what Mode A may borrow.

Strength words follow the source: must / should / may / heuristic. Ids in brackets are the source rules.

## Procedure

### 0. Decide whether to generate at all

1. Start with production examples when available (should) [B03-006]. If the logs contain few or no questions of a particular type, you may generate examples for that gap or to exercise a suspected failure [H-generate-synthetic-data-01, H-generate-synthetic-data-18]. If no traces exist yet, run synthetic questions through the agent to collect some (should) [B03-010]. Error analysis requires actual traces from those runs or from production (must) [B03-003]. Hamel's cutoff of 100 representative real traces applies to his bootstrap guidance [H-generate-synthetic-data-01].
2. For a personal agent or a cloud session, you may skip the large set and keep 10-20 carefully built questions, provided you keep adding to them and iterate on them rather than run them once (may) [B03-017].
3. Another bootstrap you may use: a few teammates each run about 10-15 varied tasks through a light chat UI, giving 100+ diverse traces (heuristic) [B06-022].

### 1. Find where the agent is likely to fail

4. Before choosing dimensions, ask the user about failure-prone areas, read feedback, and form hypotheses from available traces [H-generate-synthetic-data-02]. Focus dimensions on suspected failures (should) [B03-013]. You may interview the PM or run a few trial tasks yourself or with colleagues to find examples (may) [B03-014].
5. Ask domain experts (here: analysts who own the metrics) which kinds of questions are hardest; they often know before the data shows it (should) [B03-009].

### 2. Define dimensions

6. Choose dimensions that describe where the agent is likely to fail, not arbitrary variation (should) [H-generate-synthetic-data-03, B03-013]. Include ambiguous requests as a dimension value; a set of only well-specified questions yields look-alike traces and hides ambiguity failures (should) [B03-060].
7. Write each dimension as: name, what it captures, explicit list of values [H-generate-synthetic-data-04, B03-012].
8. Start generating once you have three sufficiently diverse dimensions; add more later as traces reveal failures along new axes (heuristic) [H-generate-synthetic-data-05, B03-015].

### 3. Tuples

9. Hand-write about 20 tuples (one value per dimension) to learn the problem space, drawing on domain experts or real questions when unsure (heuristic) [B03-016]. Present them to the user and iterate until the user confirms each one is a realistic combination [H-generate-synthetic-data-06].
10. Scale to 100 or more tuples with an LLM (heuristic) [B03-016]. One example tuple prompt lists allowed values, specifies a format, and asks for varied combinations without duplicates (heuristic) [H-generate-synthetic-data-07, B03-019].
11. Have the user review a sample of the LLM-generated tuples too; without that review you cannot tell whether they are realistic [H-generate-synthetic-data-22].

### 4. Tuples to questions

12. Turn each tuple into a natural-language question with a separate prompt; do not generate tuples and questions in one prompt (should) [H-generate-synthetic-data-08, B03-018].
13. A workable question prompt gives: a short description of the agent, the tuple's values, an instruction to write a realistic question matching the persona and scenario, and one hand-written example question [H-generate-synthetic-data-09, B03-018]. Treat this as an example shape, not a fixed spec [B03-019].
14. Before running anything, you may record per question the expected behavior and where you predict the agent will fail, then compare with what happens (may) [B03-021].

### 5. Filter

15. Discard and regenerate questions that read awkwardly, drift from the tuple's intent, or are near-duplicates of others; keep going until about 100 good, diverse ones remain (should) [H-generate-synthetic-data-10, B03-020].
16. One way to filter questions is to have a human rate a sample for plausibility and domain fit, then give those examples to an LLM to score the rest (may) [B07-015]. Use the 1-5 score only to rank items for filtering, never to measure failure rates; keep binary labels for judging agent outputs (should) [B07-016]. Hamel's "drop below 3" cutoff is his own default, not a book rule [H-generate-synthetic-data-11].
17. Check that the set covers the kinds of requests users actually make, including the harder ones (should) [B03-051]. An unrepresentative set can miss serious problems or turn up failures users would never encounter. Aim for good enough to start testing; do not hold testing until the set is perfect (heuristic) [B07-053].

### 6. Run and capture

18. Run every question end to end and capture the complete trace: input, every LLM step, every tool call with inputs and returns, the final output (should) [H-generate-synthetic-data-12, B03-022, B03-001]. A complete record matters more than its format (should) [B03-022].
19. Start near 100 traces and use saturation as the real stop signal: keep going while new failure categories appear; for example, if the last 20 of 60 traces fit known modes, you are likely saturated (heuristic) [H-generate-synthetic-data-13, B03-004]. Multi-tool agents with multi-step flows may need more than simple apps (heuristic) [B03-005].

## Sampling real questions

20. When logged questions exist, aim to cover different features and input types. A random draw can work for small sets. For large sets, you can group queries by embedding or keyword and sample across groups (may) [B03-007]. Include a random slice in every analysis session (must) [B11-038]. For overall quality, use only the uniform draw from the entire production pool (should) [B10-037]. For the sampling decision when applying Hamel [H-generate-synthetic-data-14], see [CONFLICTS](../CONFLICTS.md).
21. Read through the questions to spot high-variance dimensions such as length, topic, complexity, and presence of constraints [H-generate-synthetic-data-15].
22. To form groups in a large pool, you may use k-means on query embeddings (may) [H-generate-synthetic-data-16, B10-039]. For small pools, a random draw can give adequate coverage (may) [B03-007]. See the sampling decision in [CONFLICTS](../CONFLICTS.md).
23. When sampling by group (may) [B03-007], include each group to cover rare question types [H-generate-synthetic-data-17].
24. Deliberately include questions from bad experiences: thumbs-down, the user rephrasing the same ask, or the user moving to another channel (should) [B03-008].
25. You may supplement under-represented real question types with synthetic examples [H-generate-synthetic-data-18]. Keep validating on real logged or human-curated questions; filtered synthetic data does not replace a real test set (should) [B07-043].

## Multi-turn sessions (analyst follow-ups)

26. To generate more conversations, you may have an LLM play a user with a specified persona and goal. End the exchange at a preset turn limit or when the simulator signals that it has reached its goal (may) [B06-032]. You may automate persona-goal generation with a generator / simulator / evaluator pipeline (may) [B06-035].
27. Vary the simulated user's style across runs: terse, verbose, confrontational, mind-changing (should) [B06-034]. You may calibrate personas against large corpora of real human conversations (may) [B06-061].
28. Treat simulator output as starter coverage only, and check results against real traces whenever they exist (must) [B06-036]. Expect it to miss long-tail real behavior: typos, ignored questions, sudden topic jumps, frustration (heuristic) [B06-037].
29. Mix conversation lengths and stratify into buckets such as 2-4, 5-9, and 10+ turns (should) [B06-038]. You may build N-1 turn prompt sets from real or synthetic prefixes to test memory and consistency at scale (may) [B06-028].
30. Once some sessions pass, you can change one detail and check whether the agent still succeeds (may) [B06-040]. For example, change the goal mid-session, make a clear message vague, or have the user say the agent is wrong (may) [B06-041]. Start with naturalistic changes before adversarial ones (heuristic) [B06-044].

## For text-to-SQL agents (ADAPTATION)

- ADAPTATION, dimensions (pick three to start) [B03-013, B03-015, B03-060]:
  - Question shape: single lookup, aggregate, trend over time, segment comparison, ratio or rate, top-N, cohort.
  - Schema difficulty: single table, join, fan-out join that can double-count, similarly named columns or tables.
  - Time semantics: relative dates ("last month"), fiscal vs calendar, timezone, partial current period.
  - Ambiguity: undefined metric ("active user"), ambiguous entity, unanswerable or out-of-schema request.
  - Data quirks: nulls, duplicates, late-arriving rows.
- ADAPTATION, gold by construction: the book requires a gold target per query for retrieval evals (must) and may build it by construction [B07-009, B07-011]. For SQL: write or generate a reference SQL first, run it on a pinned data snapshot, store the result as the expected answer, then generate the question from the tuple plus the reference SQL. This applies the book's chunk method to SQL; the book does not prescribe it for SQL.
- ADAPTATION, pin the snapshot or an as-of date per item; otherwise expected answers drift as data lands [B07-009].
- ADAPTATION. For each item, record the authorized scope, required business conditions (including metric definition), and allowed equivalent sources. Gold tables and columns illustrate one route. An authorized view and its base table can both qualify when they satisfy the same conditions. Pin a physical table only when the task requires that path [B07-009].
- ADAPTATION. Grade SQL by result equivalence. Each golden case declares its sort key and direction, tie handling and numeric tolerance. Only a case declared unordered compares rows as a multiset, retaining duplicates. Synthetic sets tend to under-represent multi-join and judgment questions [B07-044].
- ADAPTATION, hard items: basic generated questions reuse column names and are too easy [B07-013]. Pick a target table or column with a clear answer, find look-alikes (`revenue_gross` vs `revenue_net`, `orders` vs `orders_v2`), and write a question only the target answers, phrased without the literal column names [B07-014, B07-056].
- ADAPTATION. Set each ambiguous item's `expected_behavior` to `must ask` or `default allowed (state the definition)`. In the latter case, record the permitted definition on the item. Each grader reads this field when scoring the first reply. A clarifying question passes either policy. To proceed without asking, the reply has to state and use the permitted default. For an unanswerable item, the expected behavior is to explain what the schema cannot answer [B03-021, B03-060].
- ADAPTATION. For “What was the typical order value?”, the reply “I used the mean order value” fails `must ask`. Asking whether the user wants the mean or median passes. The same mean-based reply passes `default allowed (state the definition)` when the item specifies the mean. Apply this check to “active users” by naming the qualifying activity. This exercises `data-agent-selfcheck` check 1.1 offline [W-30]. Include ambiguous cases when designing synthetic data [B03-060].
- ADAPTATION, the human review in steps 9 and 11 is done by someone who knows the schema and the business metric definitions [B03-016, B03-009, B03-055].
- ADAPTATION, capture the generated SQL, its result or error, and the final narrative in each trace (should) [B03-022].
- ADAPTATION, if accuracy on synthetic items looks high but users still complain, add 20-30 real logged analyst questions before concluding; the book states this for retrieval recall [B07-045, B07-043].
- ADAPTATION, multi-turn personas: an exec who wants one number, a skeptic who contradicts, a vague PM, a user who changes the date range; perturb with "exclude refunds" or a swapped date range [B06-034, B06-041].
- ADAPTATION, lightweight default for a personal or cloud-session agent: 10-20 curated items with gold results, grown after every failure found [B03-017].
- ADAPTATION, item format (JSONL, one object per line): `id`, `dims`, `question`, `reference_sql`, `expected_result`, `snapshot`, `gold_tables`, `expected_behavior`, `predicted_failure`, `source` (synthetic | real), `random_slice` (bool) [B03-021, B07-009, B10-037]. Include the SQL scope, conditions, equivalent sources and comparison rules above, plus the permitted definition when a default is allowed.
- ADAPTATION, Mode A may borrow the dimension list as a risk checklist (is the question ambiguous, does it need a join, does it use relative time?), but never generates data [B03-013, B03-060].

## Anti-patterns

- Asking an LLM for "test questions" with no dimension and tuple structure: generic, repetitive, happy-path items (should) [H-generate-synthetic-data-19, B03-011].
- Tuples and questions in one prompt: less diverse phrasing (should) [H-generate-synthetic-data-20, B03-018].
- Dimensions that miss failure-prone areas: wasted test budget (should) [H-generate-synthetic-data-21, B03-013].
- Skipping user review of tuples [H-generate-synthetic-data-22].
- Using synthetic data when no one can judge its realism; use real data instead [H-generate-synthetic-data-23].
- Synthetic data for complex domain-specific content (legal filings, medical records) where LLMs miss structural nuance [H-generate-synthetic-data-24].
- Synthetic data for low-resource languages or dialects [H-generate-synthetic-data-25].
- Reporting a 1-5 realism score as a quality or failure rate (should) [B07-016].
- Dropping the random slice when stratifying real questions (should) [B10-037].
- Relying entirely on generated questions for retrieval evaluation. Check performance on logged or human-curated questions (should) [B07-043]. For simulated conversations, validate against real user traces whenever available (must) [B06-036].
- ADAPTATION: gold answers with no pinned snapshot, or grading by SQL string match [B07-009, B07-044].

## Go deeper

- [Chapter 3: error analysis, synthetic queries, saturation](../book/chapters/ch03-error-analysis.md)
- [Chapter 7: gold targets, hard queries, realism filtering](../book/chapters/ch07-rag.md)
- [Chapter 6: user simulators, perturbations, length buckets](../book/chapters/ch06-multi-turn.md)
- [Chapter 10: random vs targeted sampling](../book/chapters/ch10-human-review-interfaces.md)
- [Chapter 11: random slice per session, clustering](../book/chapters/ch11-trace-data-analysis.md)
- [Chapter 8: tool-use traces for SQL agents](../book/chapters/ch08-tool-use-agents.md)
- Next step on the traces: [error-analysis.md](error-analysis.md); scoring schema linking: [evaluate-rag.md](evaluate-rag.md)
