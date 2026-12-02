# FIDELITY — P4 verification of the distilled skills

22 verifier units reviewed the distilled skills against *Evals for AI Engineers* (Shankar & Husain), the rule strengths in `.work/analyze/rules.tsv` and the W/X practitioner sources. PASS records a supported claim. DISTORTED marks a change in meaning, OVERREACH a stronger or broader claim, and NEAR-VERBATIM wording too close to the source. The release gate requires zero open DISTORTED and NEAR-VERBATIM findings and a fix or owner ruling for every OVERREACH finding.

## Fix rounds

Round 0 repaired the strength ledger after critic notes had displaced rule text. The decision log records 134 rule IDs reviewed and 82 strength changes. B05-023 and B05-039 received `should` in review. The next strength scan found 91 violations. [Decision log](designs/decisions.tsv) · [Strength ledger](.work/p4/rules-col2-changes.tsv) · [Lint output](.work/p4/lint-after-p4c.txt)

| Round | Change-log rows (including holds) | Verifier groups | Re-verified entries (PASS) | Distinct verified `file:line` locations |
|---|---:|---|---:|---:|
| 1 | 240 | v1, v2, v3, v4, v5 | 228 | 216 |
| 2 | 3 | v6 | 3 | 3 |
| 3 | 30 | v7 | 30 | 30 |
| 4 | 90 | None recorded | 0 | 0 |

**Rounds 1–3 cover 261 re-verified entries at 247 distinct `file:line` locations.** The location count uses the paths and line numbers in the verifier manifests and removes duplicates within and across rounds. [Change logs](.work/p4/) · [Manifests and results](.work/p4/reverify/)

- Round 1 covered the book layer, references and entry files. The logs include 11 hold rows. The B12-002 edit to Mode B step 5 was logged with the entry edits and checked in round 2. The verifier results record 0 DISTORTED, 0 OVERREACH, 0 NEAR-VERBATIM, 0 BROKEN entries.
- Round 2 restored B09-013 to `must`, reworded the B10-021 Defer sentence and narrowed B12-002 to evaluator construction. The v6 input locations were B09-013 at `skills/data-agent-evals/references/improve.md:75`, B10-021 at `skills/data-agent-evals/references/build-review-interface.md:42`, B12-002 at `skills/data-agent-evals/SKILL.md:46`. The B12-002 round-0 finding at entry line 71 had already passed in v1. [Entry edits](.work/p4/round1-entries.tsv) · [Round 2 edits](.work/p4/round2-r2s.tsv) · [v6 inputs](.work/p4/reverify/v6-rows.tsv)
- Round 3 applied 5 owner decisions. B05-015 sets the distinct-judge default. B08-016 describes empty results, with Mode A’s true-zero clearance labelled ADAPTATION. B06-043 supplies an example. Mode A keeps FAIL for missing evidence as an explicit departure from B10-021. B09-045 has strength `should`. [Owner decision record](designs/decisions.tsv) · [G2 recommendations](reviews/2026-12-01-p4-g2.md)
- The round-3 handover records 149 passing tests, 0 runs at the 12-word overlap threshold and 0 strength-lint violations. [Historical gate record](handovers/2026-12-01-p4-g2.md)
- Round 4 records edits at 90 distinct logged locations in the book layer and references. [Round 4 change log](.work/p4/round4-r1b.tsv)

### Re-verification gaps

- **NOT VERIFIED** — B11-019 at `trace-analysis.md:78, error-analysis.md:47`. v3 questioned the ledger’s `must` strength and left its resolution outside round 1. [v3 result](.work/p4/reverify/v3-result.md)
- **NOT VERIFIED** — B12-002 at `SKILL.md:46`. v6 records a later ADAPTATION label for the semantic-layer wording. [v6 result](.work/p4/reverify/v6-result.md)
- **NOT VERIFIED** — B08-016 at `tool-use-eval.md:107`. v7 found no book source for the over-tight filter example. [v7 result](.work/p4/reverify/v7-result.md)
- **NOT VERIFIED** — round 2 edit for X-07 at `skills/data-agent-evals/tests/test_doc_commands.py:149` has no matching independent re-verification.
- **NOT VERIFIED** — all 90 round-4 change-log entries await independent re-verification. [Full edit list](.work/p4/round4-r1b.tsv)

## Totals (round 0, before fixes)

PASS counts retain each original verifier’s unit. The reports summarize passing claims without listing every passing citation. Each other column counts original finding rows, including rows that group several IDs or locations. [Original verifier reports](.work/p4/results/)

| Unit | Scope | PASS (reported unit) | DISTORTED rows | OVERREACH rows | NEAR-VERBATIM rows |
|---|---|---|---:|---:|---:|
| book-aux | (INDEX, cheatsheet, patterns, glossary) | 294 claims | 6 | 6 | 0 |
| ch00-preface |  | 95 claims | 0 | 11 | 0 |
| ch01-introduction |  | 91 claims | 0 | 2 | 0 |
| ch02-llm-eval-basics |  | 93 claims | 1 | 10 | 1 |
| ch03-error-analysis |  | 96 claims | 0 | 7 | 0 |
| ch04-collaborative-evaluation |  | 115 claims | 0 | 3 | 1 |
| ch05-automated-evaluators |  | 152 claims | 1 | 2 | 1 |
| ch06-multi-turn |  | 110 claims | 0 | 0 | 1 |
| ch07-rag |  | 125 claims | 0 | 2 | 1 |
| ch08-tool-use-agents |  | 124 claims | 0 | 1 | 0 |
| ch09-ci-cd |  | 130 claims | 2 | 5 | 2 |
| ch10-human-review-interfaces |  | 120 claims | 0 | 3 | 0 |
| ch11-trace-data-analysis |  | 105 claims | 0 | 3 | 0 |
| ch12-improving-agents |  | 116 claims | 0 | 3 | 1 |
| entries | (Mode A SKILL, Mode B SKILL, CONFLICTS) | 207 citations | 2 | 6 | 0 |
| ref-build-review-interface+trace-analysis |  | 220 claims | 0 | 13 | 1 |
| ref-error-analysis+generate-synthetic-data |  | 253 claims | 1 | 8 | 0 |
| ref-eval-ci+eval-audit |  | 364 claims | 1 | 10 | 1 |
| ref-evaluate-rag+multi-turn-eval |  | 255 claims | 2 | 13 | 2 |
| ref-tool-use-eval+improve |  | 171 distinct IDs | 0 | 7 | 0 |
| ref-write-judge-prompt+validate-evaluator |  | 272 claims | 0 | 7 | 0 |
| wx-sources |  | 71 claims | 0 | 3 | 0 |
| **Total** | | 3,201 claims<br>207 citations<br>171 distinct IDs | **16** | **125** | **12** |

The 153 non-PASS findings below reproduce the original detail rows. All per-unit non-PASS counts above come from those rows. The following source headers differ.

- **entries** — The header reports 7 OVERREACH and the detail lists 6 OVERREACH finding rows. B06-043 groups two selfcheck locations in one row. [Unit report](.work/p4/results/entries.md)
- **ref-evaluate-rag+multi-turn-eval** — The header reports 11 OVERREACH and the detail lists 13 OVERREACH finding rows. **NOT VERIFIED** — the report gives no basis for the difference. It declares 271 checked claims, but its verdict counts sum to 270. The table retains the source’s PASS count. [Unit report](.work/p4/results/ref-evaluate-rag+multi-turn-eval.md)
- **wx-sources** — The header reports 4 OVERREACH and the detail lists 3 OVERREACH finding rows. The first row covers two IDs, W-19 and X-04, at one location. [Unit report](.work/p4/results/wx-sources.md)

## Items the original verifiers left unchecked

- **NOT VERIFIED** by ref-tool-use-eval+improve — `W-05,W-06,W-14,X-01,X-07` (covered by wx-sources unit). [Unit report](.work/p4/results/ref-tool-use-eval+improve.md)
- **NOT VERIFIED** by wx-sources — `SOURCES.md:3` ("November 2026" date unverifiable from raw files). [Unit report](.work/p4/results/wx-sources.md)

## Status of round-0 finding rows

Each fixed row uses the last round that verified its correction. The original location stays with the finding. Shifted line numbers and later edits to the verified wording appear beside the status. The status ledger links each row to its verifier input. [Status ledger](.work/p4/status.tsv)

| Verdict | Open rows | Fixed rows | G2 pending rows | NOT VERIFIED rows |
|---|---:|---:|---:|---:|
| DISTORTED | 0 | 16 | 0 | 0 |
| NEAR-VERBATIM | 0 | 12 | 0 | 0 |
| OVERREACH | 0 | 125 | 0 | 0 |

## Non-PASS rows

| Unit | Verdict | Id | Original location | Raw lines | Finding | Verification of original finding |
|---|---|---|---|---|---|---|
| book-aux | DISTORTED | B08-016 | `book/INDEX.md:63` | 4347-4350 | "zero matches can be correct"; source: empty result from valid call is a silent failure | fixed r3 (G2) |
| book-aux | DISTORTED | B08-016 | `book/cheatsheet.md:61` | 4347-4350 | same precondition | fixed r3 (G2) |
| book-aux | DISTORTED | B08-016 | `book/patterns.md:57` | 4347-4350 | same | fixed r3 (G2) |
| book-aux | DISTORTED | B08-016 | `book/glossary.md:60` | 4347-4350 | same | fixed r3 (G2) |
| book-aux | DISTORTED | B05-021 | `book/INDEX.md:51` | 2832-2834 | "identifying evidence" vs "reasoning" | fixed r1 · r4 revised the wording at `skills/data-agent-evals/book/INDEX.md:51` (NOT VERIFIED) |
| book-aux | DISTORTED | B05-021 | `book/patterns.md:37` | 2832-2834 | same | fixed r1 · r4 revised the wording at `skills/data-agent-evals/book/patterns.md:37` (NOT VERIFIED) |
| book-aux | OVERREACH | B02-039 | `book/cheatsheet.md:44` | 1450-1456 | 50-100 (should) | fixed r1 |
| book-aux | OVERREACH | B04-025 | `book/cheatsheet.md:15` | 2219-2220,2228-2230 | "rubric is broken" | fixed r1 |
| book-aux | OVERREACH | B04-020 | `book/cheatsheet.md:56` | 2158-2161,2559-2562 | "likely near chance" | fixed r1 |
| book-aux | OVERREACH | B05-048 | `book/INDEX.md:54` | 3267-3275 | "not the point estimate" | fixed r1 · r4 added wording beside the verified text at `skills/data-agent-evals/book/INDEX.md:54` (NOT VERIFIED) |
| book-aux | OVERREACH | B05-048 | `book/patterns.md:42` | 3267-3275 | rule without stakes | fixed r1 · r4 added wording beside the verified text at `skills/data-agent-evals/book/patterns.md:42` (NOT VERIFIED) |
| book-aux | OVERREACH | B06-038 | `book/patterns.md:47` | 3644-3649 | buckets (should) | fixed r1 |
| ch00-preface | OVERREACH | B00-011 | `ch00-preface.md:13` | 249-254 | "each change starts a fresh round"; source only says iterative | fixed r1 |
| ch00-preface | OVERREACH | B00-031 | `ch00-preface.md:15` | 243-245 | maps three questions onto phases; source does not | fixed r1 |
| ch00-preface | OVERREACH | B00-008 | `ch00-preface.md:26` | 252 | defines failure mode as "recurring"; Preface gives no definition | fixed r1 |
| ch00-preface | OVERREACH | B00-009 | `ch00-preface.md:27` | 253 | adds "code-based" and "at scale" to automated evaluator | fixed r1 |
| ch00-preface | OVERREACH | B00-013 | `ch00-preface.md:35` | 240-241 | "tone as zero evidence"; source: persuasive can be wrong | fixed r1 |
| ch00-preface | OVERREACH | B00-013 | `ch00-preface.md:108` | 240-241 | "not evidence of correctness" categorical | fixed r1 |
| ch00-preface | OVERREACH | B00-015 | `ch00-preface.md:40` | 241-242 | conventional tests "miss" failures; source: "fundamentally different" | fixed r1 |
| ch00-preface | OVERREACH | B00-015 | `ch00-preface.md:118` | 241-242 | "not enough on their own"; source: "fundamentally different" | fixed r1 |
| ch00-preface | OVERREACH | B00-004 | `ch00-preface.md:62` | 294-298 | evaluators come from analyzed failures cited to B00-004 (wrong parent) | fixed r1 |
| ch00-preface | OVERREACH | B00-026 | `ch00-preface.md:77` | 262,340-342 | "each architecture gets its own approach" | fixed r1 |
| ch00-preface | OVERREACH | B00-021/022/024 | `ch00-preface.md:127` | 305-309 | ADAPTATION: every technique "validated before use" | fixed r1 |
| ch01-introduction | OVERREACH | B01-061 | `skills/data-agent-evals/book/chapters/ch01-introduction.md:29` | raw 756 | skill orders options cheap-first as advice; source only describes Ch12's organization by effort | fixed r1 |
| ch01-introduction | OVERREACH | B01-055 | `skills/data-agent-evals/book/chapters/ch01-introduction.md:37` | raw 524-525 | skill adds "check which your app actually needs"; source lists purposes only | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-008 | `ch02:11` | 1022-1023 | "evaluated separately" tagged should | fixed r1 |
| ch02-llm-eval-basics | DISTORTED | B02-008 | `ch02:37` | 1022-1023 | "two numbers", "can hide" not in source | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-017 | `ch02:22` | 1195,1224 | element list tagged should; source "usually includes" | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-014 | `ch02:45` | 1175-1176 | timeouts tagged should; source "consider" | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-023 | `ch02:97` | 1224-1227 | template tagged should; descriptive | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-039 | `ch02:100` | 1454-1456 | "label 50-100" drops "e.g." | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-039 | `ch02:117` | 1454-1456 | ADAPTATION makes example size the spec | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-045 | `ch02:102` | 1464-1466 | contrast with generic "which is better" not in source | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-042 | `ch02:116` | 1474-1477 | "only once" vs "becomes useful once" | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B05-010 | `ch02:121` | 2719-2723 | result sanity imperative; parent may-level; "units and counts" added | fixed r1 |
| ch02-llm-eval-basics | OVERREACH | B02-038 | `ch02:122` | 1449-1450 | "trace each number" required; source "might also check" | fixed r1 |
| ch02-llm-eval-basics | NEAR-VERBATIM | B02-005 | `ch02:41` | 885-887 | temperature sentence follows source order | fixed r1 |
| ch03-error-analysis | OVERREACH | B03-058 | `ch03-error-analysis.md:13` | 1726-1730 | flag clause tagged should; source "might note" | fixed r1 |
| ch03-error-analysis | OVERREACH | B03-043 | `ch03-error-analysis.md:30` | 1912-1920 | prevalence/slicing should; source "can" | fixed r1 |
| ch03-error-analysis | OVERREACH | B03-007 | `ch03-error-analysis.md:54` | 1595-1598 | sampling method should; source optional | fixed r1 |
| ch03-error-analysis | OVERREACH | B03-009 | `ch03-error-analysis.md:54` | 1599-1601 | unconditional; source "if you have access" | fixed r1 |
| ch03-error-analysis | OVERREACH | B03-004 | `ch03-error-analysis.md:94` | 1585-1588 | 60/20 example presented as threshold | fixed r1 |
| ch03-error-analysis | OVERREACH | B03-026 | `ch03-error-analysis.md:113` | 1734-1738,1944-1953 | "note only first upstream failure"; source "start with" | fixed r1 |
| ch03-error-analysis | OVERREACH | B03-043 | `ch03-error-analysis.md:115` | 1918-1920 | "sets priorities"; source "useful for deciding focus" | fixed r1 |
| ch04-collaborative-evaluation | OVERREACH | B04-019 | `ch04-collaborative-evaluation.md:27` | 2132-2134 | "proves" vs source "validates" | fixed r1 |
| ch04-collaborative-evaluation | NEAR-VERBATIM | B04-034 | `ch04-collaborative-evaluation.md:30` | 2362-2366 | "Prepare" list repeats source bullets; 8-word run | fixed r1 |
| ch04-collaborative-evaluation | OVERREACH | B04-053 | `ch04-collaborative-evaluation.md:67` | 2564-2568 | annotators drift stated flatly; source "often" | fixed r1 |
| ch04-collaborative-evaluation | OVERREACH | B04-064 | `ch04-collaborative-evaluation.md:37` | 2450 | adds "so fix them first" priority | fixed r1 |
| ch05-automated-evaluators | OVERREACH | B05-008 | `ch05-automated-evaluators.md:15` | 2708-2709 | "best for" dev/CI; source "invaluable"/"often key" | fixed r1 |
| ch05-automated-evaluators | OVERREACH | B05-069 | `ch05-automated-evaluators.md:38` | 2752 | "not as a stream of per-trace verdicts" excludes what source doesn't | fixed r1 |
| ch05-automated-evaluators | DISTORTED | B05-036 | `ch05-automated-evaluators.md:161` | 2992-2993; fn 3419-3420 | "which also lets you revise labels" attaches to DSPy; source: manual iteration allows it | fixed r1 |
| ch05-automated-evaluators | NEAR-VERBATIM | B05-070 | `ch05-automated-evaluators.md:152` | 3290 | precision/recall sentence ~10 of 12 words shared | fixed r1 |
| ch06-multi-turn | NEAR-VERBATIM | B06-051 | `skills/data-agent-evals/book/chapters/ch06-multi-turn.md:36` | raw 3717..3718 | 8-word run "then drill into a handful of representative traces"; meaning and strength match | fixed r1 |
| ch07-rag | NEAR-VERBATIM | B07-045 | `ch07-rag.md:50` | 4165-4168 | same words/order as WARNING box | fixed r1 |
| ch07-rag | OVERREACH | B07-036 | `ch07-rag.md:24` | 4111-4128 | "fail independently"; book shows faithful-but-irrelevant only | fixed r1 |
| ch07-rag | OVERREACH | B07-014 | `ch07-rag.md:111` | 3831,3862-3870,3887-3889 | imperatives "make discriminative, filter"; book offers options | fixed r1 |
| ch08-tool-use-agents | OVERREACH | B08-047 | `ch08-tool-use-agents.md:103` | 4547-4550 | "2,000-4,000 tokens for simple extraction" as flat guidance; source: example that can work | fixed r1 |
| ch09-ci-cd | DISTORTED | B09-003 | `ch09-ci-cd.md:4` | 4970-4987 | adds "first check whether an existing mode explains it" step not in flywheel | fixed r1 |
| ch09-ci-cd | DISTORTED | B09-008 | `ch09-ci-cd.md:14` | 4727-4731 | "a few" vs "at least a few"; "calls this" vs "similar to" | fixed r1 |
| ch09-ci-cd | OVERREACH | B09-006 | `ch09-ci-cd.md:12` | 4724-4726 | drops "often" | fixed r1 |
| ch09-ci-cd | OVERREACH | B09-069 | `ch09-ci-cd.md:29` | 4862 | "completeness test" framing | fixed r1 |
| ch09-ci-cd | OVERREACH | B09-045 | `ch09-ci-cd.md:40` | 4933-4935 | tagged must; source "should never be relaxed" (rules.tsv col2 = must) -> OWNER: strength of "should never"; also cited must in Mode A | fixed r3 (G2) |
| ch09-ci-cd | OVERREACH | B09-059 | `ch09-ci-cd.md:58` | 5007-5009 | "assume a hidden issue"; source "likely" | fixed r1 |
| ch09-ci-cd | OVERREACH | B09-039 | `ch09-ci-cd.md:152` | 4886-4889,4928-4930 | "deterministic, millisecond" drops "most" | fixed r1 |
| ch09-ci-cd | NEAR-VERBATIM | B09-037 | `ch09-ci-cd.md:32` | 4885-4886 | 10-word phrase | fixed r1 |
| ch09-ci-cd | NEAR-VERBATIM | B09-049 | `ch09-ci-cd.md:43` | 4960-4962 | same order and words | fixed r1 |
| ch10-human-review-interfaces | OVERREACH | B10-026 | `ch10-human-review-interfaces.md:22` | 5179-5182,5186-5189 | "or drift silently corrupts" extended to categories and rubric updates; source warns only about lack of label revision | fixed r1 |
| ch10-human-review-interfaces | OVERREACH | B10-042 | `ch10-human-review-interfaces.md:35` | 5279-5281 | "volume measures friction"; source hedges "probably" | fixed r1 |
| ch10-human-review-interfaces | OVERREACH | B10-021/B10-009 | `ch10-human-review-interfaces.md:124` | 5138-5140,5089 | ADAPTATION: Mode A insufficient evidence = FAIL; book keeps low-confidence guesses out of labels (Defer) | fixed r3 (G2) · r4 revised the wording at `skills/data-agent-evals/book/chapters/ch10-human-review-interfaces.md:124` (NOT VERIFIED) |
| ch11-trace-data-analysis | OVERREACH | B11-007 | `ch11-trace-data-analysis.md:21 (and :122)` | 5450-5452 | tagged should; source describes authors' habit | fixed r1 · r4 revised the wording at `skills/data-agent-evals/book/chapters/ch11-trace-data-analysis.md:21` (NOT VERIFIED) |
| ch11-trace-data-analysis | OVERREACH | B11-004 | `ch11-trace-data-analysis.md:47` | 5441-5442 | tagged should; source describes what authors do | fixed r1 |
| ch11-trace-data-analysis | OVERREACH | B11-025 | `ch11-trace-data-analysis.md:123` | 5510,5514-5515 | "mostly cluster by table/topic name" stated as fact | fixed r1 |
| ch12-improving-agents | OVERREACH | B12-030 | `ch12-improving-agents.md:13` | 6077-6078,5606-5612 | medium+high tiers "harder to debug"; source: only prompt optimization/fine-tuning; decomposition easier | fixed r1 |
| ch12-improving-agents | OVERREACH | B12-064 | `ch12-improving-agents.md:29` | 5825-5826,5948-5950 | cascade "never beat" oracle; not in source | fixed r1 |
| ch12-improving-agents | OVERREACH | B12-036 | `ch12-improving-agents.md:112` | 5735-5738 | YAML unconditional; source: known output structures | fixed r1 |
| ch12-improving-agents | NEAR-VERBATIM | B12-055 | `ch12-improving-agents.md:42` | 5993-5994 | router/cascade sentence order and words | fixed r1 |
| entries | OVERREACH | B05-014 | `data-agent-evals/SKILL.md:47` | 2765-2770,2739-2741 | "Only for modes needing interpretation" | fixed r1 |
| entries | OVERREACH | B05-025 | `data-agent-evals/SKILL.md:48` | 2927-2931,3348-3353,3371-3372 | "run test once (must)"; book: don't look during dev; recompute later | fixed r1 |
| entries | OVERREACH | B03-043 | `data-agent-evals/SKILL.md:45` | 1912-1920 | "sorted descending" not prescribed | fixed r1 |
| entries | OVERREACH | B05-010 | `data-agent-evals/SKILL.md:72` | 2719-2723,2730-2733,2755-2761 | exclusive "executed result sets, not SQL text"; parent may; book lists parsing/AST | fixed r1 |
| entries | OVERREACH | B12-002 | `data-agent-evals/SKILL.md:71` | 5601,5609-5610 | "before measuring anything else"; source: before building evaluators | fixed r1 |
| entries | OVERREACH | B06-043 | `data-agent-selfcheck/SKILL.md:44,:93` | 3661-3663 | perturbation example tagged should for asking | fixed r3 (G2) at `skills/data-agent-selfcheck/SKILL.md:43`, `skills/data-agent-selfcheck/SKILL.md:92` |
| entries | DISTORTED | B05-015 | `data-agent-evals/CONFLICTS.md:18` | 2765-2768,2812-2814 | says reuse of model family "permissible"; book directs a distinct judge LLM | fixed r3 (G2) |
| entries | DISTORTED | B02-012 | `data-agent-selfcheck/SKILL.md:113` | 1116-1119 | "blocking is the host's job" cited must B02-012 | fixed r1 at `skills/data-agent-selfcheck/SKILL.md:112` |
| ref-build-review-interface+trace-analysis | OVERREACH | B10-033 | `build-review-interface.md:60` | 5236-5237 | "blend (should)"; source "can blend" | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B10-033 | `trace-analysis.md:65` | 5236-5237 | same | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B10-038 | `build-review-interface.md:67` | 5254 | group (should); source "we can cluster" | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B10-038 | `trace-analysis.md:41` | 5254 | same | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B11-021 | `trace-analysis.md:53` | 5497-5499 | semantic search (should); authors' habit | fixed r1 · r4 revised the wording at `skills/data-agent-evals/references/trace-analysis.md:53` (NOT VERIFIED) |
| ref-build-review-interface+trace-analysis | OVERREACH | B11-008 | `trace-analysis.md:28` | 5449-5456 | histogram (should); "techniques we found useful" | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B11-009 | `trace-analysis.md:28` | 5449-5456 | split at modes (should); descriptive | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B11-010 | `trace-analysis.md:30` | 5458-5461 | segment hypothesis (should); example | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B08-034 | `trace-analysis.md:96` | 4460-4466 | (should) covers B08-033+B08-034; B08-034 is "more insight" | fixed r1 at `skills/data-agent-evals/references/trace-analysis.md:97` |
| ref-build-review-interface+trace-analysis | OVERREACH | B10-006 | `build-review-interface.md:44` | 5079 | "exact wording"; source "familiar terms" | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B03-007 | `build-review-interface.md:57` | 1596-1598 | clustering should; source optional | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B10-035 | `build-review-interface.md:60` | 5239-5240 | "below about 5%" drops "e.g." | fixed r1 |
| ref-build-review-interface+trace-analysis | OVERREACH | B10-036 | `build-review-interface.md:60` | 5240-5241 | "above about 20%" drops "e.g." | fixed r1 |
| ref-build-review-interface+trace-analysis | NEAR-VERBATIM | B10-021 | `build-review-interface.md:42` | 5138-5139 | 8-word Defer-button stretch | fixed r2 |
| ref-error-analysis+generate-synthetic-data | DISTORTED | B03-031 | `references/error-analysis.md:41` | 1814-1815 | adds "no fixed minimum" to the 20+ heuristic | fixed r1 |
| ref-error-analysis+generate-synthetic-data | OVERREACH | B03-019 | `references/generate-synthetic-data.md:33` | 1664-1683 | tuple-prompt shape (should); book example only | fixed r1 |
| ref-error-analysis+generate-synthetic-data | OVERREACH | B06-051 | `references/error-analysis.md:93` | 3714-3718,3702-3708 | "no per-turn evaluators"; book: not for every turn | fixed r1 |
| ref-error-analysis+generate-synthetic-data | OVERREACH | B06-040 | `references/generate-synthetic-data.md:68` | 3653-3655,3683-3685 | perturbation (should); book "we can" | fixed r1 |
| ref-error-analysis+generate-synthetic-data | OVERREACH | B07-015 | `references/generate-synthetic-data.md:45` | 3886-3889 | filter scorer (should); book optional | fixed r1 |
| ref-error-analysis+generate-synthetic-data | OVERREACH | B03-007 | `references/error-analysis.md:22` | 1595-1598 | clustering (should) | fixed r1 |
| ref-error-analysis+generate-synthetic-data | OVERREACH | B03-007 | `references/generate-synthetic-data.md:55` | 1595-1598 | same | fixed r1 |
| ref-error-analysis+generate-synthetic-data | OVERREACH | B03-043 | `references/error-analysis.md:60` | 1917-1920 | "most frequent mode is where to focus first" | fixed r1 |
| ref-error-analysis+generate-synthetic-data | OVERREACH | B03-052 | `references/error-analysis.md:110` | 1958-1966,1940-1946 | "confirmation bias" not in book | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B09-067 | `references/eval-ci.md:57` | 4662-4665,4869-4875 | "no second stack" ban | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B09-019 | `references/eval-ci.md:17` | 4783-4786 | "fail CI" (must); book: automated diff each commit | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B05-048 | `references/eval-ci.md:65` | 3267-3275 | "not the point estimate" | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B09-036 | `references/eval-ci.md:65,:118` | 4876-4881 | dashboard/alert (should); "might look like" | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B09-045 | `references/eval-ci.md:78,:124` | 4933-4935 | (must); "should never be relaxed" -> OWNER G2 item | fixed r3 (G2) |
| ref-eval-ci+eval-audit | NEAR-VERBATIM | B09-041 | `references/eval-ci.md:79` | 4924-4927 | 7-word run + same order | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B05-058 | `references/eval-audit.md:34` | 3354-3357 | "needs" vs "may need"; omits temperature > 0 | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B03-053 | `references/eval-audit.md:29` | 1971-1975 | drops "early annotation" scope | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B10-003 | `references/eval-audit.md:52` | 5064-5066 | drops "if you already use one" | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B05-020 | `references/eval-audit.md:30` | 2828-2830,2918-2920 | "from train split (must)" | fixed r1 |
| ref-eval-ci+eval-audit | OVERREACH | B05-021 | `references/eval-audit.md:30` | 2832-2834 | JSON (should); "typically" | fixed r1 · r4 revised the wording at `skills/data-agent-evals/references/eval-audit.md:30` (NOT VERIFIED) |
| ref-eval-ci+eval-audit | DISTORTED | B03-031 | `references/eval-audit.md:57` | 1814-1815 | "roughly 20" vs "at least 20" | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-003/004/007 | `references/multi-turn-eval.md:13` | 3468-3488 | "Always, first" | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-006 | `references/multi-turn-eval.md:23` | 3477-3480 | (should); source "we might" | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-053 | `references/multi-turn-eval.md:21` | 3726-3735 | workflow (should) | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-013 | `references/multi-turn-eval.md:32` | 3514-3517 | (should); "useful to" | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-012 | `references/multi-turn-eval.md:40` | 3503-3512 | "three types" closed set (should) | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-040 | `references/multi-turn-eval.md:43` | 3652-3655 | (should); "we can" | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-060 | `references/multi-turn-eval.md:44` | 3657-3659 | adds unrelated constraints still hold | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-043 | `references/multi-turn-eval.md:45` | 3661-3663 | must-ask/default policy untagged | fixed r3 (G2) |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B06-033 | `references/multi-turn-eval.md:60` | 3630-3633 | (should); "you can" | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B07-050 | `references/evaluate-rag.md:22` | 4189-4199 | chunking-last (should) | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B07-044,B07-035 | `references/evaluate-rag.md:42,:69` | 4156-4161,4116-4124 | "add by hand"; "distinguish" (should) | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B09-031 | `references/evaluate-rag.md:19` | 4851-4860 | drops "or a representative sample" | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | OVERREACH | B08-032 | `references/evaluate-rag.md:74` | 4452-4454 | (should); source allows human annotation | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | DISTORTED | B07-041 | `references/evaluate-rag.md:68` | 4142-4145 | fix "ask for supporting evidence"; source: answer only from docs / say when missing | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | DISTORTED | B08-038 | `references/multi-turn-eval.md:41` | 4491-4493 | "does not prove the cause"; source "not necessarily the sole cause" | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | NEAR-VERBATIM | B07-045 | `references/evaluate-rag.md:84` | 4165-4168 | 9-word run | fixed r1 |
| ref-evaluate-rag+multi-turn-eval | NEAR-VERBATIM | B06-045 | `references/multi-turn-eval.md:48` | 3684-3687 | 10-word run | fixed r1 |
| ref-tool-use-eval+improve | OVERREACH | B08-017 | `references/tool-use-eval.md:42` | 4351-4353 | keep error (should); source "helpful" | fixed r1 |
| ref-tool-use-eval+improve | OVERREACH | B08-024 | `references/tool-use-eval.md:102` | 4374-4400 | stage metrics (should); QueryGPT example | fixed r1 |
| ref-tool-use-eval+improve | OVERREACH | B08-034 | `references/tool-use-eval.md:59` | 4461-4466 | (from,in) pair (should); "more insight" | fixed r1 |
| ref-tool-use-eval+improve | OVERREACH | B02-032,B12-005 | `references/improve.md:40` | 1420-1423,5601-5608 | "agent should state" default not in sources | fixed r1 |
| ref-tool-use-eval+improve | OVERREACH | B12-022 | `references/improve.md:58,:129` | 5686-5688,5698 | fine-tuning "only" with hundreds | fixed r1 |
| ref-tool-use-eval+improve | OVERREACH | B12-031 | `references/improve.md:79,:155` | 5715 | cost work "only once" accuracy met + anti-pattern | fixed r1 |
| ref-tool-use-eval+improve | OVERREACH | B09-013 | `references/improve.md:75` | 4744 | (must); source describes practice | fixed r2 |
| ref-write-judge-prompt+validate-evaluator | OVERREACH | B02-039 | `references/validate-evaluator.md:12` | 1452-1456 | 50-100 (should) | fixed r1 |
| ref-write-judge-prompt+validate-evaluator | OVERREACH | B04-007 | `references/validate-evaluator.md:26` | 2054-2057,2070-2073 | "never name yourself expert"; solo dev is expert by default | fixed r1 |
| ref-write-judge-prompt+validate-evaluator | OVERREACH | B04-020 | `references/validate-evaluator.md:54,:125` | 2148-2162,2559-2562 | extends "no percent agreement alone" to judge accuracy (must) | fixed r1 |
| ref-write-judge-prompt+validate-evaluator | OVERREACH | B05-062 | `references/write-judge-prompt.md:23` | 2794-2799 | "not fine-tuned" (should); observation | fixed r1 |
| ref-write-judge-prompt+validate-evaluator | OVERREACH | B05-021 | `references/write-judge-prompt.md:39` | 2832-2834,2862-2865 | reasoning-first rationale cited to book | fixed r1 |
| ref-write-judge-prompt+validate-evaluator | OVERREACH | B10-064 | `references/write-judge-prompt.md:34` | 5210-5222 | disagreement traces as few-shots | fixed r1 |
| ref-write-judge-prompt+validate-evaluator | OVERREACH | B05-017 | `references/write-judge-prompt.md:53` | 2800-2817 | self-preference procedure untagged | fixed r1 · r4 revised the wording at `skills/data-agent-evals/references/write-judge-prompt.md:53` (NOT VERIFIED) |
| wx-sources | OVERREACH | W-19,X-04 | `references/eval-ci.md:36` | transcript capability/regression passage; X post 4 | "use golden set as regression suite" is an unlabelled adaptation | fixed r1 |
| wx-sources | OVERREACH | X-07 | `references/improve.md:65` | x-shao point 1 | (should) on a "report, no directive" source; revert rule differs | fixed r1 |
| wx-sources | OVERREACH | X-06 | `references/eval-ci.md:87` | ogouschan reply | (should) directive from "report, no directive" source; "validated" added | fixed r1 |

## PASS coverage as reported by each unit

- **ch00-preface**: B00-001..B00-034 (each has >=1 PASS location; raw 236-350)
- **ch01-introduction**: B01-001..B01-054, B01-056..B01-060, B01-062 (raw 443-786)
- **ch02-llm-eval-basics**: B02-001..B02-054 (see non-PASS rows above), B08-059
- **ch03-error-analysis**: B03-001..B03-062 (see non-PASS rows above; B03-009, B03-058 have no passing location), B08-003, B08-054, B07-037
- **ch04-collaborative-evaluation**: B04-001..B04-071 (all), B05-029
- **ch05-automated-evaluators**: B05-001..B05-071 (see non-PASS rows above)
- **ch06-multi-turn**: B06-001..B06-061 (all 61), except B06-051 at line 36.
- **ch07-rag**: B07-001..B07-056 (all), B04-029, B05-022
- **ch08-tool-use-agents**: B08-001..B08-046, B08-048..B08-070 (raw 4211-4641)
- **ch09-ci-cd**: B09-001..B09-069 (see non-PASS rows above), B08-006, B08-022
- **ch10-human-review-interfaces**: B10-001..B10-070 (all 70)
- **ch11-trace-data-analysis**: B11-001..B11-041 (all; see non-PASS rows above)
- **ch12-improving-agents**: B12-001..B12-067 (see non-PASS rows above)
- **ref-build-review-interface+trace-analysis**: 126 distinct B ids; all-flagged: B03-007, B08-034, B10-038, B11-008, B11-009
- **ref-error-analysis+generate-synthetic-data**: 158 distinct (see agent report); none-pass: B06-040, B06-051, B07-015
- **wx-sources**: SOURCES.md W/X lines; Mode A 2.5 (W-16,X-02), 4.2 (W-01,W-16,X-02); refs listed in report

## Original verifier notes

- book-aux: B08-016 interacts with Mode A 2.5 true-zero wording (Codex round 3 #10 asked for it); check Mode A against raw 4347-4350 in the fix loop
- ch01-introduction: B01-054 · accuracy/F1 inference from footnote, passed as heuristic
- ch06-multi-turn: B06-048 · ch06-multi-turn.md:103 · looser than source ("user message" -> "prior message"); hedged, PASS; optional restore "user message"
- ch08-tool-use-agents: ch08:125 · "lost in the middle" title not in book (author/year only)
- ch08-tool-use-agents: B08-057 ch08:36, B08-066 ch08:111 · dropped source hedges; restore optional
- ch10-human-review-interfaces: B10-029 · ch10:23 · "same chance of selection"/"even for a small draw" are skill additions; passed
- ch10-human-review-interfaces: B10-055 · ch10:19 · "LLM suggests" -> book says "tool suggests"; passed
- ch12-improving-agents: B06-043 · ledger text "should ask" stronger than raw (perturbation test only); check where cited (Mode A 1.1, ch06)
