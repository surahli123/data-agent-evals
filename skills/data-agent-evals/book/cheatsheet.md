# Cheatsheet: Evals for AI Engineers

Tags keep the book's force: (must) / (should) / (may) / (heuristic). Ids → `.work/analyze/rules.tsv`. **ADAPTATION** = ours.

## Decision rules
| When | Do | Because | Ids |
|---|---|---|---|
| A failure shows up | Unstated requirement → edit prompt; stated but violated → build an evaluator (should) | evals on vague tasks measure guessing | B01-033, B05-001, B05-005 |
| No traces exist | Build dimension → tuple → query sets before any analysis (must: traces first) | LLM-only query lists are repetitive | B03-003, B03-012 |
| Criterion is objective | Code check (should) | cheap, deterministic | B05-013 |
| Criterion needs judgment | Use a judge model distinct from the agent's (should), usually with a binary verdict. Validate against human labels. **ADAPTATION** — If only the agent's model is available, record the departure and check for self-preference against those labels. | A model can favor its own answers | B05-015, B05-016, B05-017, B05-053 |
| Exactly one answer is right | Reference-based (should) | multiple valid outputs break it | B02-035 |
| Raw judge pass rate on new traces | Correct with test TPR/TNR + bootstrap CI (should). **ADAPTATION** — For a stream-wide gate, include production sampling error in the lower bound or report insufficient evidence (should) | judge errors bias the rate | B05-040, B05-044, B05-048 |
| CI lower bound < bar | Get more labels or improve the judge; ship-and-monitor only if low stakes (should) | point estimate hides risk | B05-048 |
| κ well under 0.6 | Stop labeling; study disagreements (must) | the rubric likely needs revision | B04-025 |
| Scoring a judge vs gold | Precision/recall, TPR/TNR, not κ (must) | κ hides lenient vs strict | B04-033 |
| Suspected multi-turn failure | Establish whether the fault needs multiple turns. Try a condensed single-turn request to check. | A simpler reproduction can reveal a simpler fix | B06-024, B06-025 |
| Bad answer in RAG / SQL agent | Score retrieval before generation (should) | retrieval caps the answer | B07-007 |
| Failed agent trace | Blame first failing state, not later ones (should) | errors cascade | B08-033 |
| An application guardrail sits in the critical path | Prefer a cheap deterministic check for properties it can verify | A judge call adds latency | B09-038, B09-039 |
| Cluster looks like a mode | Read 20, need ~70-80% fit before adding (heuristic) | clusters mix failures | B11-016, B11-018 |
| "X drives failure" | Stratify confounders (must); one-variable change on golden set (must) | correlation ≠ cause | B11-037, B11-034 |
| Fix needed | Prompt → architecture → model-level (must) | cheap rows first | B12-059, B12-021 |

## Choosing a metric
- Single fact → hit rate@k or MRR; multi-hop / synthesis → Recall@k or NDCG@k (should) [B07-017, B07-025].
- Unsure → Recall@k stage 1, NDCG@k reranking (heuristic) [B07-022]; NDCG never alone (must) [B07-027].
- 2 raters, same items → Cohen's κ (should) [B04-032]; 3+ → Fleiss's κ (should) [B04-027]; ordinal → weighted κ (should) [B04-028]; missing labels → Krippendorff's α (should) [B04-030].
- Prefer binary labels for outputs. When severity levels serve a concrete decision, define the scale and give an example for each level [B03-053, B04-029, B05-022].

## Thresholds & defaults
| Item | Value | Ids |
|---|---|---|
| Traces to start error analysis | ~100; saturation decides (heuristic) | B03-004 |
| Open-coding stop | ≥ 20 problem traces and no new modes (heuristic) | B03-031 |
| Two raters labeling gold examples for judge validation | Aim for κ ≥ 0.6. A single trusted expert can produce gold without an agreement statistic. | B04-021, B04-022, B05-029 |
| κ for rubric iteration | ≈ 0.5 workable (should) | B04-022 |
| κ for training or regulatory use | ≥ 0.7 (should) | B04-022 |
| Shared annotation set | 20-50 traces (should) | B04-015 |
| Judge splits train/dev/test | Example allocation of 10% / 45% / 45% (heuristic) | B05-026 |
| Class coverage for judge validation | Aim for 30–50 Pass and 30–50 Fail in dev, and the same in test | B05-027 |
| Judge TPR/TNR stop | e.g. > 90%, set by cost (heuristic) | B05-034 |
| TPR and TNR both < 0.7 | fix judge first (should) | B05-043 |
| Golden set for judge validation | For example, 50–100 human-labeled cases (heuristic) | B02-039 |
| CI golden set | 20-50 start (heuristic), 100-200 mature (heuristic) | B09-020, B09-011 |
| Online evaluators / judge sample | 5-7 / 1-5% async (heuristic) | B09-033, B09-034 |
| Guardrail FP before deploy | < 1% (must) | B09-041 |
| Review mix failure/uncertainty/random | 50/30/20 start (heuristic) | B10-034 |
| LLM-extracted feature accuracy | < 90% → unreliable (should) | B11-020 |
| Agent loop | always step-capped (must) | B02-013 |
| Eval sampling | temp 0, or multi-sample + CI (must) | B02-005 |
| Cascade agreement target | Example target of 95%. Divide final answers matching the oracle by all cases, including escalations. | B12-043 |
| Proxy cutoff on held-out cases | Divide matching proxy answers among accepted cases by the number accepted. If no nonempty group meets the target, route all cases to the oracle. | B12-046, B12-050, B12-052 |

## Tells & smells
- With mostly-Pass labels, chance may explain much of a 90% agreement rate. Use κ or another suitable chance-adjusted measure (must) [B04-020].
- Judge examples also sit in dev/test: leakage (must avoid) [B05-024].
- A golden case reused in a prompt no longer tests generalization. Check for leakage on each commit (should) [B09-019].
- Green CI quoted as accuracy (should avoid) [B09-005].
- Only flagged traces reviewed: no recall on unknown failures (must avoid) [B10-032].
- A call can succeed with the wrong tool [B08-008]. Flag an empty result from a schema-valid call as a possible silent execution failure [B08-016].
- Model confidence quoted as correctness (must avoid) [B12-045].
- `-latest` model or judge alias in CI or prod (must avoid) [B09-048].
- **ADAPTATION**: a number not traceable to an executed query result; a dropped user filter; causal wording with no stratified check [B08-056, B07-034, B11-037].
