# Chapter 7: Evaluating Retrieval-Augmented Generation

> Reference layer for `data-agent-selfcheck` (Mode A) and `data-agent-evals` (Mode B). Paraphrased from Shankar & Husain, *Evals for AI Engineers*, Ch. 7. Strength tags: must / should / may / heuristic. Text marked ADAPTATION is ours, not the book's.

## Core Idea
Do not grade a RAG system only by final-answer correctness. Query construction, retrieval, reranking and generation each fail in their own ways, and an upstream miss hands later stages a bad starting point. So test retrieval alone first (against gold chunks), grade generation separately on faithfulness and relevance, then attribute each failure to its stage. [B07-001, B07-002, B07-007, B07-033]

## Frameworks Introduced
- **Analyze + Measure for RAG**. Analyze: place each failure in retrieval, generation, or their interaction. Measure: Recall@k, MRR, NDCG@k for retrieval; faithfulness and relevance for generation. (should) [B07-001, B07-002]
- **Two-stage retrieval (retrieve broadly, then rerank)**
  - Why: the LLM reads many passages at once, so a miss hurts more than noise and recall becomes critical; but retrieving everything hits context limits, lets irrelevant text degrade output, and costs tokens. (should) [B07-003, B07-004]
  - Stage 1 (whole corpus; ANN over embeddings or BM25): optimise recall, even at some cost in precision; the right chunk just needs to be in the candidate set. (should) [B07-005]
  - Stage 2 (cross-encoder or LLM-as-reranker scoring query and document jointly): optimise precision and ordering, not coverage; run it only on the small candidate set because each call is costly. (should; heuristic) [B07-006, B07-051]
  - Agentic RAG (model decides when/what to retrieve, rewrites queries): keep the two-stage questions (right documents? faithful output?) and add "retrieved at the right time? good query?" (Ch. 8). (heuristic; may) [B07-052, B07-008]
  - Hybrid retrieval (BM25 + dense embeddings fused with RRF) is described as the default in many production systems, covering exact-match and semantic cases. (may) [B07-055]
- **Gold-chunk dataset** (input to every retrieval metric)
  1. Queries paired with the chunk(s) holding the correct answer are required. (must) [B07-009]
  2. Best supervision: hand-curated realistic questions mapped to exact chunks; costly. (should) [B07-010]
  3. To scale: chunk documents exactly as the retriever indexes them; an LLM extracts one self-contained fact per chunk and writes a question that fact answers; the chunk is the gold target by construction. The book's JSON prompt is an example, not required wording. (may) [B07-011, B07-012]
  4. Harden, optionally filter, and aim for "good enough to start testing", not perfect. (heuristic) [B07-053]
- **Discriminative (harder) synthetic questions** -- Why: single-chunk questions reuse the chunk's wording, so keyword retrievers find them easily; real queries rephrase, touch topics spread over several documents, and compare across chunks. (should; heuristic) [B07-013, B07-056]
  - How: (1) pick target chunk A with a clear factual answer; (2) find look-alike chunks B, C (embeddings or keywords) that do not answer it; (3) have the LLM write a question only A answers but using B/C vocabulary. (may) [B07-014]
- **Few-shot realism filter** (optional, as in Ch. 3): a human rates a subset for realism and domain fit. An LLM can use those examples to rank the remaining questions from 1 to 5. Use that ranking to select synthetic questions. For system outputs, binary labels are usually easier for reviewers to apply consistently. [B07-015, B07-016]
- **Faithfulness / relevance split** -- even with perfect retrieval, an answer can reflect the evidence accurately yet miss the user's question. Grade both dimensions separately. (should) [B07-033, B07-036]
- **One workflow ("Putting It Together")**: (1) gold-chunk dataset; (2) coverage = hit rate@k or Recall@k, ranking = MRR or NDCG@k; (3) faithfulness and relevance graded separately; (4) split retrieval errors from generation errors; (5) vary chunking (size, overlap, structural boundaries) and watch retrieval metrics. (heuristic) [B07-050]

## Key Concepts
- **Gold chunk**: labelled chunk(s) a query should retrieve. [B07-009]
- **Precision@k / Recall@k**: relevant-in-top-k / k; relevant-in-top-k / all relevant. Binary relevance only: binarize graded labels first (e.g., grade >1 on 0-3). (should) [B07-019]
- **Hit rate@k (Success@k)**: share of queries with at least one relevant doc in the top k; often the most practical starting metric. [B07-023]
- **MRR@k**: (1/|Q|) sum of 1/rank of the first relevant doc; 0 if none in top k. [B07-024]
- **NDCG@k**: DCG@k = sum_{i=1..k} rel_i / log2(i+1) on graded relevance (0..3); NDCG@k = DCG@k / IDCG@k, where IDCG re-sorts the same retrieved docs ideally (1.0 = perfect order). Rank 2 keeps ~63% of its grade, rank 9 ~30% (Figure 7-3). [B07-026, B07-054]
- **Lost in the middle** (N. F. Liu et al. 2024): U-shaped accuracy; LLMs use the start and end of context better than the middle, so position matters, not just inclusion. [B07-021]
- **Faithfulness**: output rests on retrieved context, not parametric (weights-stored) knowledge, even when the model "knows". Failure forms: hallucination (not in docs), omission (relevant doc content ignored), misinterpretation (doc content distorted); the book's judge checks claim support only. (should; heuristic) [B07-034, B07-035, B07-037]
- **Relevance (generation)**: the answer addresses what was asked. [B07-036]
- **Context swapping**: replace retrieved docs with off-topic ones and rerun; a roughly unchanged answer exposes a grounding problem. [B07-039]
- **Contextual augmentation**: prefix a chunk with doc title and section headings before embedding so it stands alone. [B07-032]

## Mental Models
- **Retrieval caps generation.** If the gold chunk never arrives, no prompt or model tuning downstream fixes the answer; confirm the retriever finds the right context before judging answers. (should) [B07-007]
- **Recall@k = "did it get in?", NDCG@k = "did it end up on top?"** When unsure, Recall@k for stage 1, NDCG@k for reranking. (heuristic) [B07-022]
- **Metric follows the information need.** One fact -> hit rate or MRR (a top-ranked fact cuts noise even when several chunks are passed); multi-hop or synthesis -> Recall@k or NDCG@k. The wrong metric optimises behaviour that does not improve answers. (should; heuristic) [B07-017, B07-023, B07-024, B07-025, B07-046]
- **Noise is cheaper than a miss, but order still counts.** Favour recall in stage 1, yet track where relevant content sits (lost in the middle). (heuristic; should) [B07-020, B07-021]
- **Faithful is not relevant.** Fully supported can still answer the wrong part (asked HOA fees, answered taxes). (should) [B07-036]

## Anti-patterns
- **End-to-end score only**: cannot tell retrieval from generation fault; avoid relying on it alone, measure components (Recall@k, faithfulness). (should) [B07-042]
- **Retrieve everything**: context limits, degrading noise, token cost. (should) [B07-004]
- **Overfitting to synthetic data**: too easy, source-worded, extractive-skewed, short on multi-hop and judgment questions; the gold chunk may be neither unique nor best. Regularly validate on real logged or human-curated queries; filtering does not fully replace them. (should; heuristic) [B07-043, B07-044]
- **Trusting high synthetic Recall@k**: if users still get poor answers, test another 20–30 questions drawn from user logs before interpreting the score. (should) [B07-045]
- **Reading NDCG@k alone**: perfectly ordered marginal docs can outscore a highly relevant doc ranked lower, and since IDCG covers only retrieved docs, never-retrieved relevant docs go unpenalised. Always read it with recall; do not compare raw DCG across queries. (must; should) [B07-027, B07-054]
- **Ignoring chunking**: Recall@k can vary significantly from chunking alone, same retriever. (should) [B07-047]
- **Judging generation by fluency or reference overlap alone**: use context-sensitive checks against the evidence. (should) [B07-048]
- **Not crossing retrieval correctness with answer correctness**: you cannot tell where to invest. (should) [B07-049]
- **Treating a realism score as an output failure rate.** Binary decisions are the default for output evaluation. An offline rubric can use ordered levels for a specific purpose such as prioritizing acceptable answers for improvement. Give reviewers an example at each level. [B07-016, B04-029, B05-022]
- **Context swapping as a scaled metric**: it is a targeted debugging probe. (should) [B07-040]

## Code Examples
Own minimal implementation (not from the book).
```python
import math
from collections import Counter

def recall_at_k(ranked, rel, k):
    """At least one document has been labeled relevant to this query."""
    relevant = set(rel)
    return len(relevant.intersection(ranked[:k])) / len(relevant)

def precision_at_k(ranked, rel, k):
    return len(set(ranked[:k]).intersection(rel)) / k
def hit_at_k(ranked, rel, k): return float(any(d in rel for d in ranked[:k]))
def rr_at_k(ranked, rel, k):  # mean over queries -> MRR@k
    return next((1 / p for p, d in enumerate(ranked[:k], 1) if d in rel), 0.0)
def binarize(grades, t=1): return {d for d, g in grades.items() if g > t}

def ndcg_at_k(ranked, grades, k):
    rels = [grades.get(d, 0) for d in ranked[:k]]
    dcg = lambda xs: sum(r / math.log2(i + 2) for i, r in enumerate(xs))
    ideal = dcg(sorted(rels, reverse=True))  # same retrieved docs, best order
    return dcg(rels) / ideal if ideal else 0.0

def attribution(rows):  # rows: {"gold_retrieved": bool, "answer_ok": bool}
    return Counter((r["gold_retrieved"], r["answer_ok"]) for r in rows)
```
Covers every retrieval metric from one ranked list plus gold labels, and the retrieval-vs-answer 2x2. [B07-019, B07-024, B07-026, B07-049, B07-054]

## Reference Tables

| Need | First metric | k | Notes |
|---|---|---|---|
| Single fact | hit rate@k, MRR@k | ~1-2 (factoid) | MRR rewards rank 1 [B07-018, B07-023, B07-024] |
| Multi-hop / synthesis | Recall@k, NDCG@k | ~5-10 | MRR under-informs [B07-018, B07-025] |
| Stage 1 | Recall@k | | coverage [B07-005, B07-022] |
| Reranking | NDCG@k | | graded, finite context; pair with recall [B07-026, B07-027] |

**ADAPTATION — retrieving a metric definition for SQL.** A catalog entry defines “net bookings” in one paragraph and lists excluded test accounts in the next. A chunk boundary can separate the formula from its exception. Try fixed windows with and without overlap, or keep each metric's definition and exclusions in one section. [B07-028, B07-031, B07-032]

Hold the analyst questions and their required evidence fixed. For each layout, rebuild the catalog index and map the annotated source passages to the new chunks. With the same retriever and cutoff, compare Recall@k and NDCG@k. Inspect whether questions about exclusions now retrieve their supporting passages. A layout that helps on this catalog is a candidate to test on the next one. [B07-029, B07-030]

## Worked Example
**ADAPTATION — testing schema retrieval for a SQL agent.**
1. The glossary defines the booked-renewal rate by contract end date. A nearby entry defines the forecast-renewal rate by the opportunity's expected close date. Both entries mention renewals and quarters.
2. Ask “Which date puts a completed renewal into our quarterly booked-rate calculation?” The booked-rate entry supplies the gold evidence. The forecast definition makes a plausible distractor even though its date cannot answer the question. [B07-013, B07-014]
3. An analyst can rate whether such questions resemble actual reporting requests. A few rated examples can help sort new synthetic questions for inclusion. [B07-015, B07-016]
4. *Score* (own numbers): reranked grades [1, 3, 0, 2] at k=4. DCG = 1 + 3/1.585 + 0 + 2/2.322 = 3.754; IDCG on [3, 2, 1, 0] = 4.762; NDCG@4 = 0.79. A rival returning only grade-1 docs scores 1.0 while missing every highly relevant doc, so read NDCG beside recall. [B07-026, B07-027, B07-054]
5. *Grade generation*: LLM judge sees context + answer and checks every claim is supported (faithfulness); relevance separately (a code check that the asked entity is named can suffice; open-ended asks usually need an LLM judge). [B07-037, B07-038]
6. *Debug grounding*: try replacing the glossary entries with unrelated material. An unchanged answer suggests the agent may be relying on prior knowledge. Consider adjusting the prompt to ask for support from retrieved definitions and to acknowledge missing evidence. [B07-039, B07-040, B07-041]

## Key Takeaways
1. Evaluate retrieval alone against gold chunks before generation. [B07-007, B07-009]
2. Synthetic questions can seed a gold set. Options include making them harder with distractor chunks and filtering them for realism. (may) [B07-011, B07-014, B07-015] Check real queries regularly, especially if synthetic recall is high while users get poor answers. [B07-043, B07-045]
3. Pick metrics by information need; default Recall@k (stage 1), NDCG@k (rerank), never NDCG without recall. [B07-022, B07-027, B07-046]
4. Treat chunking as a tuned variable. [B07-028, B07-047]
5. Grade faithfulness and relevance separately; cross retrieval success with answer success to find the bottleneck. [B07-034, B07-049]

## Connects To
Ch 3 (synthetic queries, realism filter); Ch 4 (binary labels); Ch 5 (LLM-as-judge for faithfulness/relevance); Ch 8 (agentic retrieval, attribution). IR metrics: Precision/Recall@k, MRR, NDCG; RRF (Cormack et al. 2009), ColBERT (Khattab and Zaharia 2020).

## Data-agent lens (ADAPTATION)
- ADAPTATION: for text-to-SQL agents, "retrieval" = schema/table/column linking plus metric-definition and semantic-layer lookup; "generation" = SQL plus narrative; "context" = the executed result set. Linking errors cap answer quality as missed chunks do. [B07-001, B07-007]
- ADAPTATION, Mode A **Answer faithfulness**. Trace reported values to executed rows or recompute them from those rows. If comparable monthly counts rise from 100 to 120, growth of 20% is supported by (120 − 100) / 100. Check the formula, denominator, units and any omitted qualification that changes the claim. Record FAIL and name the missing evidence when a claim cannot be verified. [B07-034, B07-035, B07-037, B07-016]
- ADAPTATION, within **Answer faithfulness**, check that the result answers the request about the specified metric, entity and time window. A name match can support this check. If the data answer a different question, mark the affected check FAIL and describe the gap. [B07-036, B07-038, B07-041]
- ADAPTATION, Mode B dataset: label each question with its gold tables, columns or metric definitions. Synthetic questions can target look-alikes such as `revenue_gross` and `revenue_net`. When synthetic recall looks strong but users still see poor results, try 20–30 logged analyst questions. [B07-009, B07-011, B07-014, B07-045]
- ADAPTATION, Mode B metrics: hit rate/MRR for single-table lookups, Recall@k/NDCG@k for multi-join questions (joins = multi-hop); report NDCG beside recall. [B07-025, B07-027]
- ADAPTATION, Mode B attribution: 2x2 of right-tables x right-number. Right tables + wrong number = SQL/narrative bug; wrong tables + right number = coincidence, not a pass. Avoid relying on end-to-end accuracy alone. [B07-049, B07-042]
- ADAPTATION, Mode B debug: context-swap the result set or schema context on a few cases; an unchanged narrative means answering from priors. Not a scaled metric. For agents retrieving docs or data dictionaries, chunking/augmentation of table descriptions (prefix table name and domain) is the tunable analogue. [B07-039, B07-040, B07-032]
