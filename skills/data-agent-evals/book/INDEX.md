---
name: evals-book
description: "Distilled reference layer of \"Evals for AI Engineers\" by Shreya Shankar & Hamel Husain (O'Reilly). Loaded on demand by data-agent-selfcheck (Mode A, runtime self-check) and data-agent-evals (Mode B, offline eval harness) when they need the book's frameworks: error analysis, open/axial coding, binary LLM judges, Rogan-Gladen correction, tool-call stage evaluation, CI/CD for agents, improvement strategy. Not a standalone workflow; start from one of those two skills."
---

<!-- argument-hint: [topic, framework name, or chapter number] -->

# Evals for AI Engineers — reference layer
**Authors**: Shreya Shankar, Hamel Husain | **Pages**: ~188 | **Chapters**: Preface + 12 | **Generated**: 2026-12-01

Paraphrased, never quoted. Force tags keep the book's strength: (must) / (should) / (may) / (heuristic). Ids → `.work/analyze/rules.tsv` (788 critic-corrected rules, `B<chapter>-<seq>`). **ADAPTATION** = our extension for data agents (analytics / text-to-SQL), not the book's.

## How to Use This Skill

- **Called from Mode A (`data-agent-selfcheck`)**: read only Core Frameworks below plus [cheatsheet.md](cheatsheet.md). Mode A is pure Markdown; do not open chapters at runtime unless a check is ambiguous.
- **Called from Mode B (`data-agent-evals`)**: read Core Frameworks, then open the chapter for the harness step you are building (Chapter Index). [patterns.md](patterns.md) has each pattern as When / How / Trade-offs.
- **With a topic** (`kappa`, `heatmap`, `golden set`): look it up in the Topic Index and read that chapter file before answering.
- **With a chapter** (`ch05`): load `chapters/ch05-*.md`.
- Every chapter ends with a **Data-agent lens (ADAPTATION)** section; that is where SQL-specific guidance lives.

---

## Core Frameworks & Mental Models

### 1. Analyze → Measure → Improve (the spine)
- **Analyze**: read real traces and name failure modes; no counting yet (should) [B01-037, B00-008].
- **Measure**: close obvious spec gaps, then build automated evaluators for what remains and ask whether each rate is acceptable (should) [B01-040, B01-043].
- **Improve**: choose fixes from what the first two steps found, then loop (should) [B01-045].
- Skipping Analyze gives evaluators for generic qualities that miss the app's real failures [B03-052].

### 2. Three Gulfs — triage every failure before fixing it
| Gulf | Symptom | Lever |
|---|---|---|
| Comprehension | you do not yet understand what the system does on real inputs | read more traces |
| Specification | the requirement was never written down | edit prompt / agent logic |
| Generalization | requirement stated clearly, still violated | measure with an evaluator; heavier fixes |

Use the Gulfs to pick the fix (should) [B01-021, B01-033]. Fix specification failures first (must) [B12-002]. Resolve ambiguous instructions by editing the prompt before measuring (should) [B05-001]; skip evaluators for failures a prompt fix already resolves (should) [B05-002]; point evals at generalization failures (should) [B05-005].
Set an explicit policy for ambiguous requests (should) [B01-026, B02-032]. **ADAPTATION** — Under Metric definition, check the metric, time window and grain against the request or an agreed default. If two definitions would give different answers, ask which one to use. If you cannot ask, state the definition you used. Check 1.1 fails if you did neither.

### 3. Error analysis: open coding → axial coding → label matrix
- Start with ~100 traces; saturation (no new categories) is the real stop (heuristic) [B03-004]. No traces yet → synthesize via dimensions → tuples → queries first (must: traces before analysis) [B03-003].
- **Open coding**: short free-form note per trace on the first, most upstream failure (should) [B03-024, B03-026].
- **Axial coding**: cluster notes into distinct failure modes; split look-alikes whose fixes differ (should) [B03-032, B03-033]. An LLM never invents the taxonomy from scratch (must) [B03-035].
- **Label matrix**: one 0/1 column per mode per trace (should) [B03-042]; prevalence = column mean.
- First-failure labels undercount late modes; label every instance of a mode you are fixing (should) [B03-049].
- A trusted domain expert can define the rubric and label the gold set directly [B04-003, B05-029]. When several people supply labels, they must label shared cases independently and measure agreement for each criterion [B04-016, B04-011]. Choose a measure suited to the raters, scale and missing labels. With two raters and complete binary labels, κ of about 0.6 is a usual target for judge validation (should) [B04-018, B04-022, B04-032].

### 4. Validated binary judges + Rogan-Gladen
- Give each failure mode a dedicated check and consider metrics both with and without a reference [B05-012, B05-006]. For an objective criterion, code can report what it directly measured [B05-013]. For a criterion that needs interpretation, choose a judge model distinct from the agent's (should) [B05-015] and prefer a binary verdict [B05-016]. Validate the judge against human labels [B05-017, B05-053]. **ADAPTATION** — If the host offers only the agent's model, record the departure and use those labels to check whether it favors its own answers.
- Each judge prompt must address one criterion, define its verdicts from error analysis and include clear examples of both outcomes [B05-018, B05-019, B05-020]. Specify a consistent machine-readable verdict format (should) [B05-021]. A typical JSON object gives a brief `reasoning` field followed by an `answer` of Pass or Fail.
- Keep train, dev and test disjoint [B05-023]. One example allocation is 10% / 45% / 45% [B05-026]. Use dev TPR/TNR to refine the prompt [B05-030]. Keep test data out of prompt tuning and measure held-out TPR/TNR after freezing the judge [B05-025, B05-039]. Recheck on freshly labeled traces as the data or model changes [B05-061].
- **Correct the observed rate** (should) [B05-040]: `θ̂ = (p_obs + TNR − 1) / (TPR + TNR − 1)`, clipped to [0,1]. Unreliable when `TPR + TNR − 1` ≈ 0 (should) [B05-041]; if TPR and TNR are both < 0.7, fix the judge first (should) [B05-043].
- Bootstrap the test (label, prediction) pairs for a 95% CI (should) [B05-044]; weigh the point estimate, the lower bound relative to your bar and the cost of a mistaken release (should) [B05-048]. **ADAPTATION** — For a decision about the wider stream, include production sampling error in the lower bound or report insufficient evidence (should) [B05-048].
- Evaluation runs at temperature 0, or multi-sample with a CI (must) [B02-005].
**ADAPTATION**: for SQL correctness, execute gold and generated queries and compare result sets; this is a code evaluator, no judge needed.

### 5. Stage-level decomposition for tool-using agents
- Fix the intended autonomy level before evaluating (must) [B08-002]. Evaluate the path as well as the final answer; a right answer via a fragile path breaks nearby (should) [B08-005].
- **Four stages of a tool call**, scored apart (should) [B08-006]:
  1. **Tool selection** — right tool, or none needed.
  2. **Argument generation** — schema-valid, values faithful to the request (schema-check before running) [B08-014].
  3. **Tool execution** — did the call complete, and does the result fit the request? An ID can pass the schema check and refer to no record. The call then returns no rows without reporting an error, a common silent failure [B08-016].
  4. **Output handling** — result read correctly and actually used.
- **First-failure attribution**: blame the earliest state that broke criteria, not downstream states acting on bad input (should) [B08-033].
- **Transition failure heatmap**: rows = last successful state, columns = first failing state, cells = failed-trace counts; transitions reveal more than origin counts (heuristic) [B08-034]. Hotspots are where to look, not verdicts; regenerate as the agent changes [B08-038, B08-058].
**ADAPTATION** — [Mode A](../../data-agent-selfcheck/SKILL.md) scores 23 individual checks across **Metric definition**, **Tool-call stages**, **Result sanity** and **Answer faithfulness**. Selection, arguments, execution and output handling are evidence within Tool-call stages. Check the authorized operation and data scope before applying its confirmation policy [B08-054, B08-059]. Read the executed results and verify any calculation behind the answer [B08-056, B07-034]. Record PASS or FAIL for each check. If the trace cannot settle one, mark that check FAIL and name the missing evidence. Any open N-class FAIL gives `NO VALID ANSWER`. Otherwise, any open T-class FAIL gives `REPORT WITH CONDITIONS`, with the failed checks named beside the value. If all checks pass, use `REPORT`.

Retrieval is a stage too: score retrieval before generation (should) [B07-007]; grade faithfulness and relevance separately [B07-034, B07-036]. **ADAPTATION**: schema / metric-definition lookup is retrieval; the executed result set is the context the answer must stay faithful to.

### 6. CI vs CD + the Continuous Improvement Flywheel
| | CI (pre-deploy) | CD (production) |
|---|---|---|
| Catches | known failure modes, regressions | modes nobody anticipated |
| Data | golden set, 20-50 to start (heuristic) [B09-020] | sampled live traces; online judges async on 1-5% (heuristic) [B09-034] |
| Reads as | smoke test, not accuracy (should) [B09-005] | corrected rates with CIs [B09-035] |

Use both, not either alone (should) [B09-001]. Gate every deploy on golden tests and judge evals (must) [B09-002]. Automate a per-commit check for golden inputs in prompts (should) [B09-019]. Pin agent and judge model versions; no `latest` aliases (must) [B09-027, B09-048]. Guardrails must be fast with false positives < 1% on passing traces (must) [B09-041].
**Flywheel**: deploy with monitoring → detect → diagnose with error analysis → improve agent and update evaluators → verify in CI → redeploy (should) [B09-052]; new production modes feed the golden set (should) [B09-003].

### 7. Effort-tiered improvement
Work from cheap to heavy, exhausting each tier first (must) [B12-059]:
- **Low**: prompt refinement — spec gaps, format slips, missing constraints [B12-002].
- **Medium**: architecture — split one monolithic call into evaluable steps (should) [B12-013]; retrieval, tools; automated prompt optimization.
- **High**: model-level (PEFT, fine-tuning, distillation + cascade) only after the lower tiers fail (should) [B12-021].
Cost work can start once accuracy meets the bar (may) [B12-031]. Model confidence is not correctness (must) [B12-045].

### 8. Reading aggregates (EDA)
Clusters, correlations and charts are pointers to traces, never failure modes themselves (must) [B11-003]. Stratify by confounders before claiming a driver (must) [B11-037]; a causal claim needs a one-variable change checked on a golden set (must) [B11-034]. For human review, blend targeted cases with a uniform draw from all production traces. Estimate the overall pass rate from that draw [B10-033, B10-037]. Also inspect a random selection of automatically passed cases for missed failures [B10-058].

---

## Chapter Index

| # | Title | Key Frameworks |
|---|---|---|
| [ch00](chapters/ch00-preface.md) | Preface | Analyze-Measure-Improve, durable principles vs fast techniques |
| [ch01](chapters/ch01-introduction.md) | Introduction | Three Gulfs, lifecycle, evaluation integration modes |
| [ch02](chapters/ch02-llm-eval-basics.md) | LLMs and Evaluation Basics | component ladder, autonomy spectrum, reference-based vs free |
| [ch03](chapters/ch03-error-analysis.md) | Error Analysis | open/axial coding, dimension→tuple→query, saturation, label matrix |
| [ch04](chapters/ch04-collaborative-evaluation.md) | Collaborative Evaluation Practices | benevolent dictator, 9-step annotation workflow, κ, rubric repair |
| [ch05](chapters/ch05-automated-evaluators.md) | Implementing Automated Evaluators | code vs judge, judge prompt, splits, TPR/TNR, Rogan-Gladen, bootstrap |
| [ch06](chapters/ch06-multi-turn.md) | Evaluating Multi-Turn Conversations | session→turn→coherence drill-down, memory evaluation |
| [ch07](chapters/ch07-rag.md) | Evaluating RAG | retrieval vs generation, gold chunks, Recall/NDCG, faithfulness |
| [ch08](chapters/ch08-tool-use-agents.md) | Evaluating Tool Use and Complex Agents | four tool-call stages, first failure, transition heatmap |
| [ch09](chapters/ch09-ci-cd.md) | CI/CD for LLM Agents | golden set, deploy gate, guardrails, judge drift, flywheel |
| [ch10](chapters/ch10-human-review-interfaces.md) | Interfaces for Human Review | blended sampling, review-tool heuristics, maturity ladder |
| [ch11](chapters/ch11-trace-data-analysis.md) | Data Analysis for Traces | EDA hypothesis loop, confirmation protocol, confounders |
| [ch12](chapters/ch12-improving-agents.md) | Improving LLM Agents | effort tiers, Table 12-1, cost levers, model cascade |

## Topic Index

- **Alignment session / rubric repair** → ch04
- **Anchor set / annotator drift** → ch04, ch10
- **Autonomy level / spectrum of agency** → ch02, ch08
- **Axial coding** → ch03, ch10
- **Benevolent dictator** → ch04
- **Bootstrap confidence interval** → ch05, ch09
- **Cascade (proxy / oracle)** → ch12
- **CI golden set / deploy gate** → ch09
- **Code-based vs LLM-judge evaluators** → ch05
- **Cohen's / Fleiss's κ, Krippendorff's α** → ch04
- **Confounders / stratification** → ch11
- **Context swapping, faithfulness, relevance** → ch07
- **Cost optimization (caching, batching, right-sizing)** → ch12
- **Criteria drift / judge drift** → ch04, ch09, ch10
- **Data leakage (golden set, judge splits)** → ch05, ch09
- **Dimensions → tuples → synthetic queries** → ch03, ch07
- **EDA / clustering of traces** → ch11
- **Executability check (run the SQL)** → ch05, ch08
- **Failure mode / failure taxonomy** → ch01, ch03
- **First-failure attribution** → ch03, ch08
- **Flywheel (continuous improvement)** → ch09
- **Guardrails** → ch09
- **Memory (storage / retrieval / update / staleness)** → ch06
- **Model upgrades / version pinning** → ch09
- **Multi-turn, session-level success** → ch06
- **NDCG, Recall@k, MRR** → ch07
- **Open coding** → ch03
- **Prompt refinement / decomposition / fine-tuning** → ch12
- **Reference-based vs reference-free** → ch02, ch05
- **Review interface / sampling mix** → ch10
- **Rogan-Gladen correction** → ch05, ch09
- **Saturation** → ch03
- **Three Gulfs** → ch00, ch01, ch05, ch12
- **Tool-call stages** → ch08
- **TPR / TNR, train/dev/test splits** → ch05
- **Transition failure heatmap** → ch08

## Supporting Files

- [glossary.md](glossary.md) — key terms, one line each, with chapter pointers
- [patterns.md](patterns.md) — 16 techniques as When / How / Trade-offs with rule ids
- [cheatsheet.md](cheatsheet.md) — decision rules, metric choice, thresholds, tells & smells
- Rules: `.work/analyze/rules.tsv` (id, strength, relevance `modeA`/`modeB`/`both`, section, rule) — local, not shipped
- Full text: `.work/extract/full_text.txt` — grep it for depth the chapter files omit (local extraction, not shipped; copyrighted, never quote it into outputs)

---

## Scope & Limits

- Covers the book only, paraphrased. Everything marked **ADAPTATION** (SQL states, Mode A checklist, result-set comparison, schema-as-retrieval) is ours and untested by the authors.
- v1 targets analytics / text-to-SQL agents. Multi-turn (ch06), RAG (ch07) and human-review tooling (ch10) are kept for Mode B but are not Mode A runtime checks.
- Thresholds are the book's starting points, mostly heuristics; tune them to stakes and cost.
- **Extraction caveats** (pdftotext, no layout model): 33 source images were not read. Figure 8-3 (transition heatmap) is only partly recovered from prose, so ch08 lists just the cells the text states. The extracted “Best for” column in Table 12-1 supplies the use cases in the ch12 strategy comparison [B12-063]. Formulas came out flattened and were checked against the surrounding prose before writing them here (e.g. Rogan-Gladen, κ).
- Not legal, statistical or vendor advice beyond what the book states; for tooling specifics, check current docs.
