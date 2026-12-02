# Improve: choose, apply and verify a fix (Mode B)

Choose a fix for an observed failure, starting with the cheapest option, and check its effect. This workflow draws on book chapters 12, 1 and 9.

**Use when** a trace reveals a missing requirement, measured failures need prioritizing, or the owner wants to verify a fix or reduce cost.

**Inputs depend on the decision.** If a trace shows that the agent never received a metric definition or instruction, supply it first, even before a judge exists [B12-002 must, B12-003 should]. For an objective SQL regression, check the expected result on a fixed data snapshot [B05-007 should, B05-013 should]. If a judge-estimated rate will guide the choice or verify the fix, first validate that judge on held-out human labels [B05-059 must]. Use its test TPR and TNR to correct the rate [B05-040 should]. See [error analysis](error-analysis.md) for prioritization and [evaluator validation](validate-evaluator.md) for calibration.

Strength labels follow the book (**must / should / may / heuristic**); never state a step more strongly than its label.

## Procedure

### 1. Triage each failure mode by gulf

1. Assign each failure mode a gulf [B01-021 should]:
   - **Comprehension** (inputs or behavior not yet understood): read more traces before changing anything [B01-049 should].
   - **Specification** (requirement never stated): fix the prompt or agent logic [B01-050 should, B01-033 should].
   - **Generalization** (clear requirement, still fails on some inputs): measure its rate, then consider stronger interventions [B01-051 should].
2. Fix specification errors before any other accuracy work [B12-002 must], and before building evaluators for them [B12-003 should, B05-001 should, H-error-analysis-26].
3. Read the 10 worst traces and ask whether the prompt said what you meant; the authors find about half of early failures are specification errors [B12-004 heuristic, H-write-judge-prompt-30].
4. Re-measure a mode only after its prompt is clear, so the rate reflects generalization and not a missing instruction [B01-059 heuristic].

### 2. Pick the cheapest strategy that fits

Work down the table, using up cheaper rows first [B12-059 must], and match the row to the failure type [B12-063 heuristic]. Model-level changes come only after prompt and architecture changes fail [B12-021 should, B12-030 should].

Table 12-1, paraphrased [B12-063 heuristic]:

| Tier | Strategy | Data needed | Fits |
|---|---|---|---|
| Low | Prompt refinement | a few failing cases | unstated spec, format slips, missing constraints |
| Medium | Architecture: decompose, retrieval, tools | understanding of the failure pattern | multi-step errors, missing information, complex flows |
| Medium | Automated prompt optimization | 50+ labels and an evaluation function | manual prompt iteration has plateaued |
| High | PEFT (LoRA/QLoRA) | 50 to 200+ labels | narrow task, generalization failure prompting cannot fix |
| High | Full fine-tune or preference tuning | 500+ labels or preference pairs | style, tone or format across many tasks |
| High | Distillation plus cascade | large labeled set plus an oracle | cost on high-volume, well-understood tasks |

### 3. Low tier: prompt refinement

- Define the ambiguity policy and any default metric definitions in the production prompt [B02-032 should, B12-005 should]. ADAPTATION. Give the grader each item's `expected_behavior` from that policy: `must ask` or `default allowed (state the definition)`.
- Add two or three few-shot input/output pairs aimed at failures found in error analysis [B12-006 should]. Keep them disjoint from CI cases; reused CI cases inflate scores without better behavior on new inputs [B12-007 should, H-validate-evaluator-43].
- With a large library of good examples, you may pick the nearest examples per query by embedding similarity [B12-008 may].
- For logic or multi-step tasks you may ask for step-by-step reasoning [B12-010 may]. For reasoning models, prefer adjusting the thinking budget where the provider exposes one; an explicit reasoning instruction can interfere [B12-011 should, hedged in the source].
- Validate every prompt edit against the CI golden set [B12-012 should].

### 4. Medium tier: change how the agent works

- Split one monolithic call into focused, separately scored steps, so a failure maps to one step [B12-013 should].
- Tune retrieval (query rewriting, chunking, chunk count, a light reranker); in many agents retrieval drives quality more than generation does [B12-014 heuristic, H-evaluate-rag-03].
- You may summarize raw context into a structured form before the model sees it [B12-015 may].
- You may rewrite a misused tool's description, e.g. to state the argument format [B12-017 may]; iterate on tool definitions like system prompts [B08-011 should].
- You may use self-consistency (several samples at temperature above 0, majority answer) [B12-018 may]; keep it for high-stakes calls [B12-018 heuristic].
- A second verifier call checks output against source data, usually only on the most important outputs [B12-019 heuristic].
- You may add cheap synchronous checks such as a regex or a SQL parser [B12-020 may, B09-039 heuristic].

### 5. High tier: model-level changes

- If prompting hasn't fixed the issue and you have hundreds of good labeled examples, you may try fine-tuning [B12-022 may]. Teams often start with PEFT [B12-023 heuristic]. Preference tuning (DPO, KTO) fits style or quality failures, not correctness [B12-025 heuristic].
- Before fine-tuning, confirm that savings from a smaller tuned model exceed training, serving and upkeep cost [B12-026 must, B12-067 should].
- Automated prompt optimizers (DSPy, TextGrad, OPRO) need a well-defined evaluation function and enough labels to measure gains [B12-029 must]. For prompts reused at volume you may test variants on held-out golden sets [B12-028 may].

### 6. Verify each change

- Change one thing per iteration and reserve cases for comparison (should) [X-01]. The checks must allow for run-to-run variation or repeat the trials [B09-004 must].
- ADAPTATION [B09-004]. Before iterating, specify the tolerated drop, the number of repeated runs per version on the same cases, and the decision method. For example, call a regression only when the interval for the score loss (baseline minus candidate) lies wholly above the tolerated drop. Revert only on a confirmed regression. If evidence is inconclusive, rerun according to the repeat plan before deciding. The [unverified secondary summary](../SOURCES.md) reports rollbacks when scores fall or overfitting is suspected [X-07].
- A held-out set becomes dev data as soon as its scores influence which version you choose, even if the cases stay hidden. Run the final check on a sample never used for selection. The book allows held-out comparisons for frequently reused prompts (may) [B12-028].

1. Run every golden input through the changed agent and score it [B09-007 should]; tolerate variation or run each case several times [B09-004 must].
2. For each judge-scored criterion, compare the corrected production pass rate (`theta`) before and after the change. If tracking the failure mode, report its failure rate (`1 - theta`). A 95% bootstrap interval `[L, U]` for the production pass rate gives `[1 - U, 1 - L]` for the failure rate [B09-035 should, B05-044 should].
   `python3 scripts/success_rate.py --test test.csv --unlabeled unlabeled.csv`
   Run the command for each version using that version's production predictions and the same pinned judge. Its held-out human/judge pairs in `test.csv` supply the judge TPR and TNR [B09-009 must, B05-059 must].
   The bootstrap resamples the labeled test pairs and holds each version's scored production batch fixed. Its interval is conditional on that batch. When the batch is a small random sample from a larger stream, the interval understates stream uncertainty. Scoring a larger random sample reduces the sampling error. **ADAPTATION.** Before using the lower bound as a release gate for the whole stream, include production sampling error alongside judge calibration uncertainty or report insufficient evidence for that gate (should) [B05-048]. See [eval-ci.md](eval-ci.md) for an all-Pass example.
3. Assume the failure distribution moved: draw a fresh trace sample and analyze again [B12-056 should, B03-048 should]:
   `python3 scripts/sample_traces.py --traces traces.jsonl -n 50 --mix 0.5,0.3,0.2`
4. Add a case to the golden set for each newly confirmed failure mode or critical edge case [B09-013 must].

### 7. Cost work

Once the agent meets its accuracy target, you may turn to cost reduction [B12-031 may]. Target the largest cost drivers and confirm with evaluators that quality held [B12-032 should].

| Lever | Directive | Ids |
|---|---|---|
| Right-size models | smallest model that meets each step's accuracy bar; large models for hard or high-stakes steps | [B12-033 should] |
| Fewer input tokens | concise instructions; tune how many retrieved documents enter the prompt | [B12-034 should] |
| Summarize once | a cheaper model condenses a long shared document for later calls | [B12-035 may] |
| Compact output | ask for brevity; YAML for known structures | [B12-036 may] |
| Cache-friendly prompts | static instructions first, variable data last [B12-037 must]; identical phrasing and whitespace [B12-038 should]; check provider cache pricing [B12-039 should] | see cell |
| Batching | for calls that are not time-sensitive (judge runs over traces, CI scoring), not real-time requests | [B12-040 may] |
| Distillation | mainly at high volume; at lower volume a cascade may fit better | [B12-042 heuristic] |

Check a distilled student like any change and compare its error profile with the teacher's [B12-041 should].

### 8. Confidence estimates

- Never treat model confidence, from logprobs or verbalized, as a measure of correctness [B12-045 must].
- **Verdict-token logprobs.** Use a consistent machine-readable verdict format [B05-021 should]. In the typical JSON example, `reasoning` precedes the Pass/Fail `answer`. Locate the verdict in the output. Use logprobs only when each allowed label is one token at that position for the proxy's tokenizer and the API returns both alternatives there. Convert the two logprobs to probabilities, normalize over the labels and take the larger probability as the confidence score [B12-047 should, B12-061 heuristic]. Otherwise, request a numeric `confidence` field and calibrate its routing threshold on held-out examples [B12-062 should, B12-050 should].
- **Verbalized (multi-token answers)**: top-token logprobs give no whole-answer probability, so request structured output with an answer field and a numeric confidence field [B12-062 should, H-write-judge-prompt-15]. Caution: fair on classification, much weaker on open-ended output; instruction-tuned models tend to calibrate worse than base models [B12-048 heuristic].

### 9. Cascade: offline threshold calibration

For an expensive step at volume, typically this harness's LLM judge.

1. Set the target as the minimum agreement rate between cascade output and oracle output (the book's example: 95%) [B12-043 should]. The oracle is your best current system and its answers count as ground truth; the cascade can match it, not beat it [B12-064 heuristic].
2. The proxy must return a binary verdict plus a confidence you can threshold; for open-ended tasks, structured output with both [B12-044 must].
3. For a judge cascade, give both judges the same input and rubric, parse their `answer` fields and record a match when both say PASS or both say FAIL [B12-043 should, B12-046 should]. For open-ended answers, have a trusted evaluator or a human assess agreement offline [B12-049 should].
4. Calibrate offline on a held-out set before deploying [B12-050 should]: run proxy and oracle on every example, mark agree/disagree, sort by proxy confidence descending, track the running agreement rate, and choose the lowest threshold that still meets the target [B12-060 should]. The threshold comes from how confidence tracks proxy-oracle agreement, not from validating confidence against human labels [B12-046 should].
5. ADAPTATION: with integer verbalized scores (e.g. 0-10), test candidate thresholds only at distinct score values and count every tied example, because at runtime all ties pass `conf >= t` [B12-051 must, B12-060 should].
6. ADAPTATION: keep the calibration set disjoint from any few-shot examples in the proxy or oracle prompt [B05-054 must, B12-007 should].
7. If no threshold reaches the target, route everything to the oracle: no savings, nothing broken [B12-052 should, B12-065 heuristic].
8. At runtime, answer with the proxy when confidence is at or above t, otherwise escalate [B12-051 must]. With three or more models, give each its own threshold calibrated the same way [B12-054 should].
9. Escalated queries pay both latencies; that is acceptable when the proxy alone handles about 70%-80% of traffic [B12-053 heuristic].

Our own stdlib sketch (not book code): [ch12 Code Examples](../book/chapters/ch12-improving-agents.md#code-examples). It does not group tied scores; apply step 5 when you adapt it.

### 10. Routing

A trade-off, not a default [B12-055 heuristic]: a classifier picks the model up front, avoiding cascade latency, but needs to be reliable, and a misrouted query gets no retry. Some teams route obvious cases and cascade the ambiguous middle.

### 11. Keep the loop running

Revisit datasets and taxonomies, add evaluators for new modes, push fixes through CI [B12-057 should]. Even an informal weekly pass compounds [B12-058 heuristic].

## Thresholds and their strength

| Number | Meaning | Strength | Id |
|---|---|---|---|
| 10 worst traces, about half | spec-error quick test and authors' estimate | heuristic | [B12-004] |
| 2-3 few-shot pairs | per targeted failure set | should | [B12-006] |
| hundreds of good labels | one setting for fine-tuning if prompting has fallen short | may | [B12-022] |
| 50-200 examples | often enough for PEFT on a narrow task | heuristic | [B12-024] |
| 95% agreement | example cascade target, not a fixed bar | should (example value) | [B12-043] |
| 70%-80% proxy share | cascade latency acceptable | heuristic | [B12-053] |
| 10% price, up to 85% lower latency | Anthropic-reported cache hits (2024); check your provider | should (check docs) | [B12-039] |
| half price within 24 h | OpenAI Batch API example | may | [B12-040] |

## For text-to-SQL agents (ADAPTATION)

- ADAPTATION. Resolve the specification gap for undefined terms such as “active user” before scoring the mode [B12-002 must]. Follow §3 and give every grader the item's `expected_behavior`. For example, “I’ll count customers with a login this week” fails `must ask` and passes the clarification check under `default allowed (state the definition)` if a login this week is the permitted definition [B12-005 should, B01-026 should].
- ADAPTATION, schema in context: when the agent invents or misuses tables or columns, put the relevant schema (columns, types, join keys, grain) in context and check generated identifiers against it in code [B09-066 heuristic]. You may let catalog metadata supply values instead of the model [B01-047 may].
- ADAPTATION, few-shot SQL disjoint from the CI set: keep NL-to-SQL examples apart from golden cases [B12-007 should, B09-018 must]. Deduplicate by normalized SQL and question text and check overlap automatically on every commit [B09-019 should].
- ADAPTATION, decomposition: split into question parsing, schema linking, SQL generation, execution and narrative, and score each [B12-013 should]. Locate the failing stage with the transition failure heatmap [B08-034 heuristic]:
  `python3 scripts/transition_heatmap.py --traces traces.jsonl --from-field from_state --in-field in_state`
- ADAPTATION, tool descriptions: state the SQL dialect, date format and any row-limit convention in the query tool's description [B12-017 may, B08-011 should].
- ADAPTATION, guardrail: you may parse generated SQL before it runs [B12-020 may, B09-039 heuristic]. On a parse failure you may retry once, then ask the user to rephrase [B09-047 may].
- ADAPTATION, self-consistency for high-stakes numbers. You may execute several SQL candidates and take the majority by equivalent result [B12-018 may, B12-049 should]. For voting and golden comparisons, each case declares the sort key and direction, tie handling and numeric tolerance. Compare rows as a multiset (duplicates kept) only when the case declares them unordered.
- ADAPTATION, judge cascade for narrative faithfulness. Give the cheap and expensive judges the same answer and supporting rows. Use a consistent machine-readable format for their verdicts [B05-021 should]. In the JSON example from §8, compare their `answer` fields. Two PASS verdicts match even if the explanations differ [B12-046 should]. Use the verdict-position checks in §8 before scoring confidence from logprobs [B12-047 should]. For the agent's SQL, apply the case's comparison rules above to the expected and returned rows in code [B05-007 should, B05-010 may].
- ADAPTATION, cost: keep schema docs and rules as a static prefix and the user question last [B12-037 must]; batch offline eval runs [B12-040 may].
- ADAPTATION, model swap: rerun the golden set and review fresh traces before trusting old pass rates [B09-022 must, B12-056 should].

## Anti-patterns

- Evaluator for a failure a prompt fix removes [B12-003 should, B05-002 should].
- CI or golden cases reused as few-shot examples [B12-007 should, B09-018 must].
- Fine-tuning or prompt optimization before cheaper rows are used up [B12-030 should, B12-059 must].
- Cutting cost without checking that the agent still meets its accuracy target [B12-032 should].
- High confidence read as correctness [B12-045 must]; top-token logprobs for a multi-token answer [B12-062 should].
- Proxy output without a usable verdict and confidence score [B12-044 must]. Requiring identical wording when comparing open-ended answers [B12-049 should].
- Variable content before static instructions [B12-037 must, B12-038 should].
- A fix declared done without re-measuring and re-reading traces [B12-001 should, B12-056 should].

## Go deeper

- [Chapter 12: Improving LLM Agents](../book/chapters/ch12-improving-agents.md)
- [Chapter 1: Introduction (Three Gulfs, lifecycle)](../book/chapters/ch01-introduction.md)
- [Chapter 9: CI/CD (golden set, guardrails, model upgrades)](../book/chapters/ch09-ci-cd.md)
- [Chapter 8: Tool-use agents (four stages, heatmap)](../book/chapters/ch08-tool-use-agents.md)
- [Glossary](../book/glossary.md) and [Cheatsheet](../book/cheatsheet.md)
- Related modules: `error-analysis.md`, `validate-evaluator.md`, `write-judge-prompt.md`
