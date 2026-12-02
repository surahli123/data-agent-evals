# Evaluate retrieval (RAG) for data agents

Purpose: separate lookup failures from answer-writing failures in a data agent, then measure each with its own metric.

Sources: Hamel Husain, evals-skills v0.2.0 (MIT) + Shankar & Husain, Evals for AI Engineers.

When to use (Mode B): the agent looks something up before answering (schema cards, column descriptions, metric glossary, few-shot SQL, docs) and the offline harness must say whether a wrong answer came from the lookup or from the SQL and narrative. Finish [error-analysis](error-analysis.md) first.

Tags: (must / should / may / heuristic) = book strength. (Hamel) = Hamel-only, no book counterpart. ADAPTATION = our extension for data agents; it cites the parent ids.

## Procedure

Order follows the book's RAG workflow: gold set, coverage and ranking metrics, generation grading, failure attribution, chunking last (should) [B07-050]. Trace reading comes before all of it [B01-037].

### A. Attribute failures before picking metrics

1. Run error analysis on end-to-end traces first. Label each failure as retrieval, generation, or the interaction of the two. Pick no metric until this is done. (should) [H-evaluate-rag-01, H-evaluate-rag-32, B07-002, B01-037, B08-061]
2. Treat query construction, retrieval, reranking and generation as separate failure sources; when an upstream stage failed, note that later stages worked from bad input. (should) [B07-001]
3. Log the retrieved items with every request. In the review view, show per trace: number of retrieved results, whether any were used, and the rank of the one used. (should) [B09-031, B10-052]
4. For each failing trace, compare what was retrieved with what the answer needed, and place it in a 2x2: retrieval right/wrong x answer right/wrong. Count "retrieval wrong, answer right" as a coincidence, not a pass. Use the cell counts to choose between retrieval work and generation work. (should) [H-evaluate-rag-02, B07-049]
5. Fix retrieval first; generation tuning cannot recover an item that was never retrieved. Exception: when a context-swap probe (step 32) shows the model ignoring correct context, fix the prompt before the retriever. (should; exception heuristic) [H-evaluate-rag-03, B07-007, B07-041]
6. When retrieval is the bottleneck, try these levers: query rewriting, number of retrieved items, lightweight reranking, chunking. Run chunking experiments after metrics and generation grading exist. (heuristic) [H-evaluate-rag-03, B12-014, B07-050]

### B. Measure components separately

7. Measure retrieval and generation independently, each with its own metric. Keep an end-to-end evaluation as well; component metrics complement it and do not replace it. (should; both levels: must) [H-evaluate-rag-04, B07-033, B02-008, B08-029]
8. First-pass retrieval: optimize Recall@k and accept noise in the candidate set. Do not retrieve everything; retrieve broadly, then rerank, because of context limits, degradation from irrelevant text, and token cost. (should; heuristic) [H-evaluate-rag-05, B07-003, B07-005, B07-020, B07-004]
9. Even when recall is the priority, record where the relevant item sits in the prompt (lost-in-the-middle). (should) [B07-021]
10. Reranking: evaluate with Precision@k, MRR or NDCG@k. If unsure, default to Recall@k for stage 1 and NDCG@k for reranking. (should; default heuristic) [H-evaluate-rag-06, B07-006, B07-022]
11. Agentic retrieval (the agent decides when to look up and writes its own query): keep the two base questions (right items retrieved? output faithful to them?) and add two more: did it retrieve when it needed to, and was its query good? (heuristic; may) [B07-052, B07-008]
12. After cutting the number of items placed in the prompt to save tokens, re-run Recall@k. (should; re-run is ADAPTATION) [B12-034, B07-005]

### C. Build the retrieval eval set

13. Build a dataset that pairs each query with the gold chunk(s) holding its answer. (must) [H-evaluate-rag-07, B07-009]
14. Highest-quality supervision: hand-written realistic questions mapped to exact chunks. Use them when affordable; scale with synthetic data. (should) [H-evaluate-rag-08, B07-010]
15. Synthetic scaling: chunk documents exactly as the retriever indexes them. For each chunk, have an LLM pull one self-contained fact and write a question only that fact answers, returned as JSON `{fact, question}`; the source chunk is the gold label. Write your own prompt; no wording is prescribed. (may) [H-evaluate-rag-09, B07-011, B07-012] See [generate-synthetic-data](generate-synthetic-data.md).
16. Harden the set; single-chunk questions echo their chunk's wording. Pick target chunk A, find look-alike chunks that do not answer it (embeddings or keyword search), and have the LLM write a question in the look-alikes' vocabulary that only A answers. Also generate rephrasings, topics spread across several documents, and cross-chunk comparisons. (should; may; heuristic) [H-evaluate-rag-10, B07-013, B07-014, B07-056]
17. Optional realism filter: humans rate a subset first; those become few-shot anchors for an LLM that rates the rest 1-5; keep the ones rated realistic. Hamel's cutoff is 4-5; the book sets no number. (may; cutoff Hamel) [H-evaluate-rag-11, B07-015]
18. Use the 1-5 score only to rank synthetic candidates. Label system outputs binary. (should) [H-evaluate-rag-12, B07-016, B03-053, B04-029]
19. Start testing once the filtered set is good enough; do not wait for a perfect set. (heuristic) [B07-053]
20. Do not assume a synthetic gold chunk is the only or the best answer source. Expect too few multi-hop and judgment questions; add them by hand. (heuristic) [B07-044]

### D. Compute retrieval metrics

21. Recall@k = relevant items in top k / all relevant items for the query. With graded labels (e.g. 0-3), binarize with a threshold (e.g. grade > 1) before Precision@k or Recall@k. (should) [H-evaluate-rag-13, B07-019]
22. Precision@k = relevant items in top k / k. Use it for reranking and read it next to Recall@k. (should; heuristic) [H-evaluate-rag-14, B07-006, B05-070]
23. Hit rate@k = share of queries with at least one relevant item in top k. Consider it first when one relevant item usually suffices. (heuristic) [B07-023]
24. MRR@k = mean over queries of 1 / rank of the first relevant item, scored 0 when none is in top k. Use it when one key fact answers the query; for multi-hop questions use Recall@k or NDCG@k instead. (should) [H-evaluate-rag-15, B07-024, B07-025]
25. NDCG@k = DCG@k / IDCG@k, with DCG@k = Σ_{i≤k} rel_i / log2(i+1) on graded labels. IDCG reorders only the retrieved items, so NDCG@k never penalizes relevant items that were not retrieved. Do not compare raw DCG across queries. (should) [H-evaluate-rag-16, B07-026, B07-054]
26. Always report NDCG@k with Recall@k: well-ordered marginal items can outscore a list that ranks a highly relevant item lower. (must) [H-evaluate-rag-17, B07-027]
27. Set k by query type: factoid about 1-2, synthesis about 5-10. (heuristic) [H-evaluate-rag-18, B07-018]
28. Choose the primary metric by what the answer needs downstream; the wrong metric optimizes behavior that does not improve answers. (should) [H-evaluate-rag-19, B07-017, B07-046]

| Information need | Primary metric | Ids |
|---|---|---|
| Single fact | hit rate@k or MRR@k | [H-evaluate-rag-19, B07-023, B07-024] |
| Broad coverage, stage 1 | Recall@k | [B07-005, B07-022] |
| Ranked quality | NDCG@k (with Recall@k) or Precision@k | [B07-022, B07-027] |
| Multi-hop | Recall@k or NDCG@k; Two-hop Recall@k optional (Hamel) | [B07-025, H-evaluate-rag-29] |

29. Multi-hop, optional: Two-hop Recall@k = share of two-hop queries with both gold chunks in top k. Classify each miss as hop-1 miss, hop-2 miss, or ranked outside top k. (Hamel) [H-evaluate-rag-29, H-evaluate-rag-30]

### E. Generation

30. Once retrieval passes, grade generation separately on faithfulness and relevance, even when retrieval was perfect. (should) [H-evaluate-rag-23, B07-033]
31. Faithfulness: the answer must rest on retrieved context. A correct fact drawn from the model's own knowledge counts as unfaithful. (should) [H-evaluate-rag-25, B07-034]
32. Debug grounding with context swapping (optional): on a handful of cases, replace retrieved context with off-topic items and rerun; an unchanged answer means the context was ignored. Use it as a probe, never as a scaled metric. Usual fix: tell the model to answer only from the provided material and to say when it lacks the answer. (may; should; heuristic) [B07-039, B07-040, B07-041]
33. Label faithfulness failures as hallucination / omission / misinterpretation (a taxonomy, not a required checklist). Judge: a binary LLM judge that receives context plus answer and checks that every claim is supported. That judge misses omissions; add a separate omission check only if error analysis shows them (ADAPTATION). (heuristic; judge should) [H-evaluate-rag-24, B07-035, B07-037, B05-016] See [write-judge-prompt](write-judge-prompt.md) and [validate-evaluator](validate-evaluator.md).
34. Relevance: a binary check that the answer addresses what was asked; a faithful answer can still cover the wrong part of the context. A code check (the asked entity or topic appears) may suffice; open-ended queries usually need an LLM judge. (should; may) [H-evaluate-rag-26, B07-036, B07-038]
35. Derive judge criteria from error analysis: record which kinds of information get invented and which constraints get dropped. Split look-alike failures with different causes into separate modes; do not stop at a generic "hallucination" label. (should) [H-evaluate-rag-27, B03-033, B03-052, B05-005]
36. Locate failures by pattern. Relevant context, faithful, off-target: generator used the wrong part of a correct item. Relevant context, unfaithful: invention or misreading. Irrelevant context: retrieval (chunking, embeddings, query preprocessing). The book has no context-relevance metric; confirm with the 2x2 from step 4. (Hamel; 2x2 should) [H-evaluate-rag-28, B07-049, B07-036]
37. If a condensed single-turn version of a multi-turn failure reproduces the error, treat it as a retrieval or grounding problem. (should) [B06-026]
38. In multi-step agent traces, run faithfulness checkers as component-level evaluators to find the first failing step. (should) [B08-032]

### F. Chunking (last)

39. Treat chunking as a tuned parameter; metrics move with chunking alone at a fixed retriever, and no size or overlap is best everywhere. (should) [H-evaluate-rag-20, B07-028, B07-047]
40. Grid search is one practical approach: a few size x overlap values, re-index per configuration, the same eval queries, compare Recall@k and NDCG@k. Do not reuse any example grid's winning values or assume overlap always helps. (heuristic; should; may) [H-evaluate-rag-21, B07-029, B07-030, B07-031]
41. Fixed-size chunks are an acceptable start. When they split related content, try structural boundaries (sections, paragraphs, steps) and contextual augmentation (prepend document title and section headings before embedding), compared on the same retrieval metrics. (may) [H-evaluate-rag-22, B07-032]

### G. Keep the set honest

42. Validate regularly on real logged or human-curated queries; filtered synthetic data does not replace them. If Recall@k is strong on synthetic data but users still get bad answers, add 20-30 real logged queries before concluding. (should) [H-evaluate-rag-33, B07-043, B07-045]
43. Include retrieval scenarios in the golden CI dataset. (should) [B09-010]
44. Test indirect injection: plant instructions in documents or database records the agent retrieves. (should) [B08-053]

## For text-to-SQL agents (ADAPTATION)

- Remap the stages. Retrieval = schema and table cards, column descriptions, metric-glossary or semantic-layer entries, few-shot SQL. Generation = SQL plus narrative. The executed result set is the context the narrative must be faithful to. [B07-001, B07-007]
- Gold set: label each natural-language question with the tables, columns and metric definitions it requires; add gold SQL or a gold result where you can. Score lookup with Recall@k or hit rate@k over those schema elements. [B07-009, B07-023]
- MRR only when one table card answers the question. Multi-table joins are multi-hop: use Recall@k or NDCG@k. [B07-024, B07-025]
- Distractors are look-alike schema elements: `orders` vs `orders_v2`, `revenue_gross` vs `revenue_net`, deprecated tables, one column name in two schemas. [B07-013, B07-014]
- Generate synthetic questions from table and column descriptions; validate on 20-30 real analyst questions from logs. [B07-011, B07-045]
- Chunking default: one table or one metric definition per chunk, prefixed with table name, domain and description. Skip size grids unless the agent retrieves long prose docs. [B07-032, B07-028]
- SQL faithfulness, code checks: parses; every referenced table and column exists in the schema; executes on a test database; every filter stated in the question appears in the SQL. [B05-010, B05-013, B09-039, B05-005]
- Narrative faithfulness: every reported number appears in, or is derivable from, the result set. Binary judge or code diff. Hallucination = number absent from the result; omission = dropped row, segment or caveat; misinterpretation = misread unit, sign, grain or time window. [B07-034, B07-035, B07-037]
- Relevance: the answer names the asked metric, entity and time window, not a neighbor; a string match is the cheap version. [B07-036, B07-038]
- Reference-based scoring is allowed here: compare the result set against the gold result, since the query has one correct answer. This does not reopen similarity metrics for prose. [B02-035, B09-012]
- An empty result from a valid query is a possible silent failure, not an answer. [B08-016]
- Context swap: on a few cases, substitute a wrong schema card or wrong result set; unchanged SQL or narrative means the agent answers from priors. Not a scaled metric. [B07-039, B07-040]
- Primary attribution table: right tables x right number. Wrong tables with the right number is a coincidence, not a pass. [B07-049]
- Agentic checks: did the agent consult the catalog when the question needed it, and did its lookup query name the right entity? [B07-008]
- Injection: a text column or table comment that carries instructions. [B08-053]

## Anti-patterns

- One end-to-end correctness score with no separate retrieval and generation measurement (avoid). [H-evaluate-rag-31, B07-042, B08-029]
- Choosing metrics before reading traces. [H-evaluate-rag-32, B01-037, B12-004]
- Tuning only against synthetic data. [H-evaluate-rag-33, B07-043]
- ROUGE, BERTScore or cosine similarity as the primary generation metric, or judging by fluency or reference overlap alone; use binary evaluators from error analysis. SQL result-set comparison is the exception above. [H-evaluate-rag-34, B07-048, B02-035, B05-016, B04-029]
- Grading generation without checking grounding in the retrieved context. [H-evaluate-rag-35, B07-048, B07-037]
- Retrieving everything to protect recall; NDCG@k without Recall@k; copied example chunk sizes. [B07-004, B07-027, B07-030]
- 1-5 ratings for system outputs; context swapping at scale; coincidental right answers counted as retrieval passes. [B07-016, B07-040, B07-049]

## Go deeper

- [Ch. 7: RAG](../book/chapters/ch07-rag.md): metric formulas, own stdlib metric code, worked NDCG example
- [Ch. 8: Tool-use agents](../book/chapters/ch08-tool-use-agents.md): agentic retrieval, first-failure attribution, injection
- [Ch. 3: Error analysis](../book/chapters/ch03-error-analysis.md) and [Ch. 5: Automated evaluators](../book/chapters/ch05-automated-evaluators.md)
- [Ch. 9: CI/CD](../book/chapters/ch09-ci-cd.md): golden datasets, logging
- Sibling references: [error-analysis](error-analysis.md), [generate-synthetic-data](generate-synthetic-data.md), [write-judge-prompt](write-judge-prompt.md), [validate-evaluator](validate-evaluator.md)
