# Improve: choose, apply and verify a fix (Mode B)

Turn measured failure modes into agent changes, cheapest first, and prove each with the harness. Sources: book chapters 12, 1, 9; Hamel's skills do not cover this step.

**Use when** the harness reports per-failure-mode rates and the owner asks what to change, whether a fix worked, or how to run cheaper.
**Inputs**: a taxonomy with prevalence (`error-analysis.md`), a golden set in CI, validated judges (`validate-evaluator.md`). Missing any of them: measure first, since without evaluators you cannot tell help from harm [B12-001 should, H-eval-audit-29].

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

- Give each ambiguous user term an explicit default definition in the prompt [B12-005 should].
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
- You may add cheap synchronous checks such as a regex or a SQL parser [B12-020 may, B09-039 should].

### 5. High tier: model-level changes

- Fine-tuning is an option only with hundreds of good labeled examples and an issue prompting cannot fix [B12-022 may]; start with PEFT [B12-023 heuristic]. Preference tuning (DPO, KTO) fits style or quality failures, not correctness [B12-025 heuristic].
- Before fine-tuning, confirm that savings from a smaller tuned model exceed training, serving and upkeep cost [B12-026 must, B12-067 should].
- Automated prompt optimizers (DSPy, TextGrad, OPRO) need a well-defined evaluation function and enough labels to measure gains [B12-029 must]. For prompts reused at volume you may test variants on held-out golden sets [B12-028 may].

### 6. Verify each change

1. Run every golden input through the changed agent and score it [B09-007 should]; tolerate variation or run each case several times [B09-004 must].
2. Report the before/after rate per failure mode, corrected for judge TPR/TNR with a bootstrap interval, not the raw judge pass rate [B09-035 should]:
   `python3 scripts/success_rate.py --test test.csv --unlabeled unlabeled.csv`
   Run it on old and new outputs with the same pinned judge [B09-009 must].
3. Assume the failure distribution moved: draw a fresh trace sample and analyze again [B12-056 should, B03-048 should]:
   `python3 scripts/sample_traces.py --traces traces.jsonl -n 50 --mix 0.5,0.3,0.2`
4. Add any newly confirmed failure mode to the golden set [B09-013 must].

### 7. Cost work, only after accuracy

Start only once accuracy meets requirements [B12-031 should]. Target the largest cost drivers and confirm with evaluators that quality held [B12-032 should].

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
- **Logprobs (single-token answers)**: convert the logprobs of the valid answers (e.g. pass/fail) to probabilities, normalize them, and use the larger one as confidence [B12-047 should]. Single-token classification is the best case for a cascade [B12-061 heuristic].
- **Verbalized (multi-token answers)**: top-token logprobs give no whole-answer probability, so request structured output with an answer field and a numeric confidence field [B12-062 should, H-write-judge-prompt-15]. Caution: fair on classification, much weaker on open-ended output; instruction-tuned models tend to calibrate worse than base models [B12-048 heuristic].

### 9. Cascade: offline threshold calibration

For an expensive step at volume, typically this harness's LLM judge.

1. Set the target as the minimum agreement rate between cascade output and oracle output (the book's example: 95%) [B12-043 should]. The oracle is your best current system and its answers count as ground truth; the cascade can match it, not beat it [B12-064 heuristic].
2. The proxy must return a binary verdict plus a confidence you can threshold; for open-ended tasks, structured output with both [B12-044 must].
3. Decide agreement for open-ended outputs with a judge you already trust, offline, or human labels if you have none; not string matching [B12-049 should].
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
| hundreds of labels | before fine-tuning is an option | may | [B12-022] |
| 50-200 examples | often enough for PEFT on a narrow task | heuristic | [B12-024] |
| 95% agreement | example cascade target, not a fixed bar | should (example value) | [B12-043] |
| 70%-80% proxy share | cascade latency acceptable | heuristic | [B12-053] |
| 10% price, up to 85% lower latency | Anthropic-reported cache hits (2024); check your provider | should (check docs) | [B12-039] |
| half price within 24 h | OpenAI Batch API example | may | [B12-040] |

## For text-to-SQL agents (ADAPTATION)

- ADAPTATION: treat undefined business terms ("active user", "revenue", "last month", fiscal quarter, timezone) as specification errors; write the default definition into the prompt or semantic layer before scoring the mode [B12-002 must, B12-005 should, B01-026 should].
- ADAPTATION, schema in context: when the agent invents or misuses tables or columns, put the relevant schema (columns, types, join keys, grain) in context and check generated identifiers against it in code [B09-066 heuristic]. You may let catalog metadata supply values instead of the model [B01-047 may].
- ADAPTATION, few-shot SQL disjoint from the CI set: keep NL-to-SQL examples apart from golden cases, deduplicate by normalized SQL and question text, and check overlap automatically on every commit [B12-007 should, B09-018 must, B09-019 must].
- ADAPTATION, decomposition: split into question parsing, schema linking, SQL generation, execution and narrative, and score each [B12-013 should]. Locate the failing stage with the transition failure heatmap [B08-034 heuristic]:
  `python3 scripts/transition_heatmap.py --traces traces.jsonl --from-field from_state --in-field in_state`
- ADAPTATION, tool descriptions: state the SQL dialect, date format and any row-limit convention in the query tool's description [B12-017 may, B08-011 should].
- ADAPTATION, guardrail: parse generated SQL before it runs [B12-020 may, B09-039 should]; on a parse failure you may retry once, then ask the user to rephrase [B09-047 may].
- ADAPTATION, self-consistency for high-stakes numbers: sample several SQL candidates, execute them, and take the majority by result set, not by SQL text [B12-018 may, B12-049 should].
- ADAPTATION, cascade for a SQL-correctness judge: a pass/fail judge is single-token, so logprob confidence applies [B12-061 heuristic]; define proxy-oracle agreement on executed result sets, not SQL strings [B12-049 should].
- ADAPTATION, cost: keep schema docs and rules as a static prefix and the user question last [B12-037 must]; batch offline eval runs [B12-040 may].
- ADAPTATION, model swap: rerun the golden set and review fresh traces before trusting old pass rates [B09-022 must, B12-056 should].

## Anti-patterns

- Evaluator for a failure a prompt fix removes [B12-003 should, B05-002 should].
- CI or golden cases reused as few-shot examples [B12-007 should, B09-018 must].
- Fine-tuning or prompt optimization before cheaper rows are used up [B12-030 should, B12-059 must].
- Cost work while accuracy misses its bar [B12-031 should].
- High confidence read as correctness [B12-045 must]; top-token logprobs for a multi-token answer [B12-062 should].
- Free-form proxy output, or string matching to score agreement [B12-044 must, B12-049 should].
- Variable content before static instructions [B12-037 must, B12-038 should].
- A fix declared done without re-measuring and re-reading traces [B12-001 should, B12-056 should].

## Go deeper

- [Chapter 12: Improving LLM Agents](../book/chapters/ch12-improving-agents.md)
- [Chapter 1: Introduction (Three Gulfs, lifecycle)](../book/chapters/ch01-introduction.md)
- [Chapter 9: CI/CD (golden set, guardrails, model upgrades)](../book/chapters/ch09-ci-cd.md)
- [Chapter 8: Tool-use agents (four stages, heatmap)](../book/chapters/ch08-tool-use-agents.md)
- [Glossary](../book/glossary.md) and [Cheatsheet](../book/cheatsheet.md)
- Related modules: `error-analysis.md`, `validate-evaluator.md`, `write-judge-prompt.md`
