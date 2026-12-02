# Generate synthetic data

Purpose: build a test set of analytics questions (plus gold answers) that covers where a data agent is likely to fail, so error analysis has traces to read.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers.

When to use it in Mode B: at the start of an eval harness when there are no logged questions or traces yet, when the logged set misses whole question types, or when you want to stress-test a specific failure hypothesis. Mode A (data-agent-selfcheck) never runs this; see the last bullet of the text-to-SQL section for what Mode A may borrow.

Strength words follow the source: must / should / may / heuristic. Ids in brackets are the source rules.

## Procedure

### 0. Decide whether to generate at all

1. If logged user questions or production traces exist, build the starting set from them, not from synthetic data (should) [B03-006]. Generate synthetic questions only when no traces exist, then run the agent on them to get traces (should) [B03-010]. Hamel also uses synthetic data to stress-test failure hypotheses and stops once 100+ representative real traces exist; that cutoff is Hamel's, the book sets no number [H-generate-synthetic-data-01, B03-006, B03-010].
2. For a personal agent or a cloud session, you may skip the large set and keep 10-20 carefully built questions, provided you keep adding to them and iterate on them rather than run them once (may) [B03-017].
3. Another bootstrap you may use: a few teammates each run about 10-15 varied tasks through a light chat UI, giving 100+ diverse traces (heuristic) [B06-022].

### 1. Find where the agent is likely to fail

4. Before defining anything, collect failure hypotheses: ask the user about failure-prone areas, read user feedback, and form hypotheses from any traces you have [H-generate-synthetic-data-02]. Also use at least one of: talk to the PM, use the agent yourself, or have a few people use it and let their failures suggest dimensions (should) [B03-013, B03-014].
5. Ask domain experts (here: analysts who own the metrics) which kinds of questions are hardest; they often know before the data shows it (should) [B03-009].

### 2. Define dimensions

6. Choose dimensions that describe where the agent is likely to fail, not arbitrary variation (should) [H-generate-synthetic-data-03, B03-013]. Include ambiguous requests as a dimension value; a set of only well-specified questions yields look-alike traces and hides ambiguity failures (should) [B03-060].
7. Write each dimension as: name, what it captures, explicit list of values [H-generate-synthetic-data-04, B03-012].
8. Start generating once you have three sufficiently diverse dimensions; add more later as traces reveal failures along new axes (heuristic) [H-generate-synthetic-data-05, B03-015].

### 3. Tuples

9. Hand-write about 20 tuples (one value per dimension) to learn the problem space, drawing on domain experts or real questions when unsure (heuristic) [B03-016]. Present them to the user and iterate until the user confirms each one is a realistic combination [H-generate-synthetic-data-06].
10. Scale to 100 or more tuples with an LLM (heuristic) [B03-016]. A tuple prompt may list each dimension's allowed values, fix the output format, and ask for varied, non-duplicate combinations (may) [H-generate-synthetic-data-07, B03-019].
11. Have the user review a sample of the LLM-generated tuples too; without that review you cannot tell whether they are realistic [H-generate-synthetic-data-22].

### 4. Tuples to questions

12. Turn each tuple into a natural-language question with a separate prompt; do not generate tuples and questions in one prompt (should) [H-generate-synthetic-data-08, B03-018].
13. A workable question prompt gives: a short description of the agent, the tuple's values, an instruction to write a realistic question matching the persona and scenario, and one hand-written example question [H-generate-synthetic-data-09, B03-018]. Treat this as an example shape, not a fixed spec [B03-019].
14. Before running anything, you may record per question the expected behavior and where you predict the agent will fail, then compare with what happens (may) [B03-021].

### 5. Filter

15. Discard and regenerate questions that read awkwardly, drift from the tuple's intent, or are near-duplicates of others; keep going until about 100 good, diverse ones remain (should) [H-generate-synthetic-data-10, B03-020].
16. You may add an LLM realism scorer (may) [B07-015]. If you do: humans first rate a subset for realism and domain relevance, and those ratings become the scorer's few-shot examples [B07-015]. Use the 1-5 score only to rank items for filtering, never to measure failure rates; keep binary labels for judging agent outputs (should) [B07-016]. Hamel's "drop below 3" cutoff is his own default, not a book rule [H-generate-synthetic-data-11].
17. Check the set as a whole: it should reflect the diversity and difficulty of real user behavior, or traces will show no serious failures, or ones that never happen in production (should) [B03-051]. Aim for good enough to start testing; do not hold testing until the set is perfect (heuristic) [B07-053].

### 6. Run and capture

18. Run every question end to end and capture the complete trace: input, every LLM step, every tool call with inputs and returns, the final output (should) [H-generate-synthetic-data-12, B03-022, B03-001]. A complete record matters more than its format (should) [B03-022].
19. Start near 100 traces and use saturation as the real stop signal: keep going while new failure categories appear; for example, if the last 20 of 60 traces fit known modes, you are likely saturated (heuristic) [H-generate-synthetic-data-13, B03-004]. Multi-tool agents with multi-step flows may need more than simple apps (heuristic) [B03-005].

## Sampling real questions

20. When logged questions exist, cover different features and input types. For small sets, random sampling is fine; for large sets, cluster query-text embeddings or keyword matches and draw from each group (should) [B03-007]. In every case keep a random slice: it is the only unbiased estimate of overall quality (should) [B10-037], and each analysis session must include random traces (must) [B11-038]. (book over Hamel: see CONFLICTS.md) [H-generate-synthetic-data-14]
21. Read through the questions to spot high-variance dimensions such as length, topic, complexity, and presence of constraints [H-generate-synthetic-data-15].
22. For large sets you may group by k-means on embeddings or by keyword matches (may) [H-generate-synthetic-data-16, B03-007, B10-039]. For small sets, random sampling replaces Hamel's user-labeled groups (book over Hamel: see CONFLICTS.md) [B03-007].
23. Sample from every group so rare question types are covered, not just the most common (should) [H-generate-synthetic-data-17, B03-007].
24. Deliberately include questions from bad experiences: thumbs-down, the user rephrasing the same ask, or the user moving to another channel (should) [B03-008].
25. When real and synthetic data both exist, use synthetic questions to fill under-represented question types [H-generate-synthetic-data-18]. Keep validating on real logged or human-curated questions; filtered synthetic data does not replace a real test set (should) [B07-043].

## Multi-turn sessions (analyst follow-ups)

26. To scale conversations, you may use an LLM user simulator with a persona-and-goal prompt, looped for a fixed number of turns or until it signals done (may) [B06-032]. You may automate persona-goal generation with a generator / simulator / evaluator pipeline (may) [B06-035].
27. Vary the simulated user's style across runs: terse, verbose, confrontational, mind-changing (should) [B06-034]. You may calibrate personas against large corpora of real human conversations (may) [B06-061].
28. Treat simulator output as starter coverage only, and check results against real traces whenever they exist (must) [B06-036]. Expect it to miss long-tail real behavior: typos, ignored questions, sudden topic jumps, frustration (heuristic) [B06-037].
29. Mix conversation lengths and stratify into buckets such as 2-4, 5-9, and 10+ turns (should) [B06-038]. You may build N-1 turn prompt sets from real or synthetic prefixes to test memory and consistency at scale (may) [B06-028].
30. Once some sessions pass, perturb them one change at a time and check the agent still copes (should) [B06-040]: change the goal mid-session, make a clear message vague, have the user say the agent is wrong (may) [B06-041]. Start with naturalistic changes before adversarial ones (heuristic) [B06-044].

## For text-to-SQL agents (ADAPTATION)

- ADAPTATION, dimensions (pick three to start) [B03-013, B03-015, B03-060]:
  - Question shape: single lookup, aggregate, trend over time, segment comparison, ratio or rate, top-N, cohort.
  - Schema difficulty: single table, join, fan-out join that can double-count, similarly named columns or tables.
  - Time semantics: relative dates ("last month"), fiscal vs calendar, timezone, partial current period.
  - Ambiguity: undefined metric ("active user"), ambiguous entity, unanswerable or out-of-schema request.
  - Data quirks: nulls, duplicates, late-arriving rows.
- ADAPTATION, gold by construction: the book requires a gold target per query for retrieval evals (must) and may build it by construction [B07-009, B07-011]. For SQL: write or generate a reference SQL first, run it on a pinned data snapshot, store the result as the expected answer, then generate the question from the tuple plus the reference SQL. This applies the book's chunk method to SQL; the book does not prescribe it for SQL.
- ADAPTATION, pin the snapshot or an as-of date per item; otherwise expected answers drift as data lands [B07-009].
- ADAPTATION, also label gold tables, columns, and metric definition per item, so schema-linking errors can be scored apart from SQL errors [B07-009].
- ADAPTATION, do not assume the reference SQL is the only correct query; grade on result equivalence, not SQL text, and expect synthetic sets to under-represent multi-join and judgment questions [B07-044].
- ADAPTATION, hard items: basic generated questions reuse column names and are too easy [B07-013]. Pick a target table or column with a clear answer, find look-alikes (`revenue_gross` vs `revenue_net`, `orders` vs `orders_v2`), and write a question only the target answers, phrased without the literal column names [B07-014, B07-056].
- ADAPTATION, expected behavior for ambiguous and unanswerable items is "ask, or state the assumption" and "say it cannot be answered from this schema", not a number [B03-021, B03-060].
- ADAPTATION, the human review in steps 9 and 11 is done by someone who knows the schema and the business metric definitions [B03-016, B03-009, B03-055].
- ADAPTATION, traces must hold the generated SQL, the execution result or error, and the final narrative [B03-022].
- ADAPTATION, if accuracy on synthetic items looks high but users still complain, add 20-30 real logged analyst questions before concluding; the book states this for retrieval recall [B07-045, B07-043].
- ADAPTATION, multi-turn personas: an exec who wants one number, a skeptic who contradicts, a vague PM, a user who changes the date range; perturb with "exclude refunds" or a swapped date range [B06-034, B06-041].
- ADAPTATION, lightweight default for a personal or cloud-session agent: 10-20 curated items with gold results, grown after every failure found [B03-017].
- ADAPTATION, item format (JSONL, one object per line): `id`, `dims`, `question`, `reference_sql`, `expected_result`, `snapshot`, `gold_tables`, `expected_behavior`, `predicted_failure`, `source` (synthetic | real), `random_slice` (bool) [B03-021, B07-009, B10-037].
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
- Concluding from synthetic-only results without real questions (should) [B07-043, B06-036].
- ADAPTATION: gold answers with no pinned snapshot, or grading by SQL string match [B07-009, B07-044].

## Go deeper

- [Chapter 3: error analysis, synthetic queries, saturation](../book/chapters/ch03-error-analysis.md)
- [Chapter 7: gold targets, hard queries, realism filtering](../book/chapters/ch07-rag.md)
- [Chapter 6: user simulators, perturbations, length buckets](../book/chapters/ch06-multi-turn.md)
- [Chapter 10: random vs targeted sampling](../book/chapters/ch10-human-review-interfaces.md)
- [Chapter 11: random slice per session, clustering](../book/chapters/ch11-trace-data-analysis.md)
- [Chapter 8: tool-use traces for SQL agents](../book/chapters/ch08-tool-use-agents.md)
- Next step on the traces: [error-analysis.md](error-analysis.md); scoring schema linking: [evaluate-rag.md](evaluate-rag.md)
