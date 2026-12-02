# Plan: data-agent-evals (book + Hamel evals-skills → enhanced, portable eval skills)

## 0. Anchor

Owner's first request, verbatim:

> 我想造一个自己的evaluation skill，请使用https://github.com/virgiliojr94/book-to-skill 帮我把这个pdf和 这几个skill结合起来build我自己的evaluation skill
>
> 我的应用场景是我想造一个针对data agent的lightweight evaluation skill，给personal agent（比如meta muse, codex dots）或者Claude cloud session使用

How this plan serves it: book-to-skill distills *Evals for AI Engineers* (Shankar & Husain, 188 pp, 12 ch). The distilled layer is merged with the local hamelsmu evals-skills (v0.2.0, MIT, 7 skills) into two lightweight, portable entry skills for data agents.

## 1. Decisions locked in grilling (2026-12-01)

| # | Topic | Decision |
|---|---|---|
| 1 | Agent under test | Analytics/SQL agent first (type 1); extend to analysis/report agents later (type 2) |
| 2 | Modes | **Mode A**: runtime self-check before reporting a number. **Mode B**: offline eval-harness builder |
| 3 | Relation to Hamel | Merge into an enhanced version. Input skills = hamelsmu evals-skills only |
| 4 | Shape | **Two entry skills**: `data-agent-selfcheck` (Mode A) + `data-agent-evals` (Mode B router, references/ = Hamel's 7 upgraded + new book modules) |
| 5 | Dependencies | Mode A = pure Markdown, never shells out. Mode B = python3 stdlib scripts, CSV/JSONL I/O |
| 6 | Size | Each entry SKILL.md ≤ 4k tokens; everything else on demand |
| 7 | Book scope | All 12 chapters, tiered: ch3/5/8/9 foregrounded for SQL agents; ch6/7/10–12 in refs for the type-2 extension |
| 8 | Self-check dimensions | Metric definition · Tool-call stages (ch8, 4 stages) · Result sanity · Answer faithfulness. Binary PASS/FAIL each |
| 9 | Fidelity | Every rule cited; independent verifier per chapter reads the PDF span; n-gram script flags ≥12-word overlap. Gate: 0 DISTORTED, 0 NEAR-VERBATIM; OVERREACH → owner. Samples: `notes/fidelity-samples.md` |
| 10 | Conflicts | Book wins; every conflict logged in `CONFLICTS.md` |
| 11 | Validity proof | Mode A: seeded SQL-agent defect set vs no-skill baseline. Mode B: dogfood on SMA_v3 runs (read-only) |
| 12 | Hosts | Claude Code local, Codex, Claude cloud session (Muse deferred) |
| 13 | Executor | This session via dynamic Workflow; Fable 5.2 = advisor + adversarial reviewer; Codex (`handoff-codex`, config default `gpt-6.2-sol` xhigh) = second adversarial reviewer |
| 14 | Hard cap | 5 fix rounds per loop, then stop and report |
| 15 | Repo | `~/Documents/projects/data-agent-evals`, private GitHub repo, feature branch only |

### G1 decisions (2026-12-01)

| # | Decision |
|---|---|
| G1.1 | `analysis/extraction-report.md` accepted as the basis (788 critic-corrected rules, ids `B<ch>-<seq>`) |
| G1.2 | Full conversion = book-to-skill **Mode 3** (generate from prior analysis), slug `evals-book` at `vendor/evals-book` |
| G1.3 | Mode A items are tagged **ADAPTATION** and cite parent book rule ids; the verifier checks they do not contradict or overstate those parents |
| G1.4 | Mode A stays at 4 dimensions: ambiguity → Metric definition; cross-turn consistency → Answer faithfulness; scope/read-only → Tool-call stages |

### Process additions (owner, 2026-12-01, mid-run)

| # | Decision |
|---|---|
| R1 | Every stage ends with two reviews: `/code-review` (in-session) and a Codex adversarial review (`codex exec -m gpt-6.2-astra -c model_reasoning_effort=ultra -c service_tier=fast --sandbox read-only`, 600 s cap). Output saved in `.work/reviews/` |
| R2 | Division of labor: concrete execution tasks (code, scripts, tests, fixes, data building, mechanical checks) go to Codex `gpt-6.2-astra`, ultra effort, fast tier. Claude Code owns final writing (skill prose, reports), planning and orchestration, and reviews every Codex diff |
| R4 | Verification skills per stage: P4 `interrogate` + `correct` (pstack); P5 `principle-explain-the-number` + `benchmark-checklist` (pstack) + Hamel `validate-evaluator` + `eval-audit` (dogfood); P7 `create-verification-skill` (pstack) + `skill-creator` trigger evals. Decision trail: `designs/decisions.tsv` (pstack `show-me-your-work`), committed |
| R3 | Layout change for portability: the book layer lives at `skills/data-agent-evals/book/` (entry renamed `INDEX.md`), not `vendor/evals-book` |

### P5 amendment (owner, 2026-12-02)

| # | Decision |
|---|---|
| P5.1 | Effectiveness is proven by real end-to-end tests, not by synthetic or seeded items. The pass/fail gate is a held-out set of **new real traces** (≥ 40 questions), never the SMA_v3 runs already used to derive Mode A (leakage). |
| P5.2 | Mode A: the same data agent runs the same real questions **with and without** the skill (A/B). Score answers by execution result against gold; also count real defects caught and false alarms on correct answers. Bootstrap CI on the difference. |
| P5.3 | Two environments, both required: SMA_v3 (new runs, read-only; realism) and Claude + the public BIRD dev databases (gold SQL; reproducibility). |
| P5.4 | The seeded defect set is kept only for development and for defect classes too rare in real traces; it no longer gates. |
| P5.5 | Mode B: SMA_v3 dogfood on real traces with owner labels; judge TPR/TNR on held-out (unchanged). |

### Prototype framing (owner, 2026-12-02, supersedes P5.1-P5.3 sizes)

This build is a prototype; the final proof is dogfood in the real production environment.

| # | Decision |
|---|---|
| P5.6 | P5 shrinks to a pre-production smoke check: Claude + BIRD dev, small reproducible with/without-skill A/B (about 20 questions), plus a small set of new SMA_v3 traces. It decides "good enough to put in production", not final effectiveness. |
| P8 | New phase after P7: production dogfood. Log every Mode A verdict with its trace; the owner reviews a weekly sample; measure real catch rate and false-alarm rate on production traces, with CIs. This is the effectiveness proof. |
| P4.1 | P4 fix loop fixes all 125 OVERREACH items as well as every DISTORTED and NEAR-VERBATIM (owner chose "fix all"); judgment calls still go to the owner at G2. |
| P5.7 | The owner already has labeled eval sets. Build the capability first (P4 → P7); in P5 and P8 use those labels as held-out data (Mode A smoke A/B, Mode B judge test split) after confirming with the owner where they live, the label definitions, the size, and which items were ever seen or used for tuning (leakage). Do not touch them before P5. |

## 2. Constraints

- **Terminology**: "Mode A / Mode B", "failure mode", "PASS/FAIL", "TPR/TNR", "Rogan-Gladen", "transition failure heatmap" — use the book's names exactly.
- **Will NOT**: copy book text (≤12 consecutive words); modify SMA_v3 (read-only, outputs go to the new repo); modify the installed Hamel plugin cache; add third-party deps; publish publicly; push or commit to main without approval.
- **In scope**: new repo `data-agent-evals` only; book-to-skill installed to `~/.agents/skills/book-to-skill`.

## 3. Phases and owner gates

| Phase | Work | Owner gate |
|---|---|---|
| P0 Pre-flight | Repo + branch, copy this plan + `notes/fidelity-samples.md` into the repo's `designs/` and `notes/`, 4-line PASS/FLAG table, install book-to-skill (note: `gh` is missing from the default Bash PATH; use `/opt/homebrew/bin`) | — |
| P1 Distill | book-to-skill **analyze-only**, then full conversion (DEPTH=study, technical) into `vendor/evals-book/` | **G1: review the extraction report** |
| P2 Map | Coverage matrix: 12 chapters × 7 Hamel skills → overlap / gap / conflict | — |
| P3 Build | Per-Hamel-skill merge agents → `data-agent-evals/references/*.md`. New modules: tool-use eval + heatmap (ch8), multi-turn (ch6), eval CI + judge drift (ch9), trace analysis (ch11), improvement (ch12). Write both entry SKILL.md files. Stdlib scripts: `kappa.py`, `success_rate.py` (Rogan-Gladen + bootstrap CI), `sample_traces.py`, `transition_heatmap.py`, `ngram_overlap.py`, each with tests that fail when the logic is reverted | — |
| P4 Fidelity | Per-chapter verifiers + n-gram scan → `FIDELITY.md`; fix loop ≤ 5 rounds | **G2: rule on OVERREACH items** |
| P5 Validate | Seeded set (dev/held-out split) with baseline; SMA_v3 Mode B dogfood | **G3: review the seeds; accept or reject the SMA_v3 failure taxonomy** |
| P6 Adversarial | Fable 5.2 + Codex, independent contexts, goal-test column per blocker; fix loop ≤ 5 rounds | **G4: blockers that fail the goal test** |
| P7 Hosts | Trigger + run checks on Claude Code, Codex; cloud after push | **G5: OK to commit and push the private repo** |

## 4. Finish line (evidence = done)

1. `FIDELITY.md`: 100% of rules cited and verified; 0 DISTORTED, 0 NEAR-VERBATIM.
2. Mode A on the **held-out** seeded set: ≥ 90% defect catch, ≤ 10% false alarms, bootstrap CI reported, beats the no-skill baseline. Per-defect-class table.
3. Mode B on SMA_v3: owner-accepted failure taxonomy; judge TPR and TNR ≥ 0.85 on a held-out split; bias-corrected pass rate with CI.
4. Both entry SKILL.md files ≤ 4k tokens (measured).
5. Trigger log per host: should-fire and should-not-fire prompts, with observed behavior.
6. Script tests pass; revert-test output pasted.

---

## 5. be-delusional pass

1. **Tame ceiling.** "Combine a book and 7 skills into one skill" invites a summary-merge: chapter recaps pasted beside Hamel's text, a generic checklist, and "looks good" as the test.
2. **Lever: total systematization + exhaustive proof.** *Every* normative rule in the book and in Hamel's 7 skills becomes either (a) a cited rule in the skill, verified against the source span, or (b) an explicit exclusion with a reason. Not a sample: 100% coverage, with a coverage ledger as proof. Compression target: ~72k words of book + ~7.8k words of Hamel → two entry files of ≤ 4k tokens each, roughly 10x denser, with nothing lost that the ledger cannot account for.
3. **Hard invariant.** No rule says more than its source (0 DISTORTED). No book text is reproduced. No Hamel procedure is silently dropped: each one is kept, upgraded, or logged as a conflict. SMA_v3 is untouched.
4. **Proof bar + honest floor.** Proof: coverage ledger (rules in = rules accounted for) + the held-out seeded-set catch rate. Honest floor: if Mode A misses 90% on some defect class, report the per-class catch rate. Show which classes cannot be detected by a Markdown-only check (e.g., join fan-out without re-running the query). Name what that class would need. Do not inflate the overall number.

## 6. be-ambitious pass

**Field:** LLM evaluation engineering (applied measurement for AI systems).

1. **What a top practitioner would do that wasn't asked.** (a) Derive Mode A's checklist from error analysis of real data-agent failures (open coding → axial coding on SMA_v3 runs and on the documented error categories of the BIRD and Spider text-to-SQL benchmarks), not from intuition. This is the book's own core thesis. (b) Treat Mode A as a judge and validate it like one: TPR/TNR against labels, not "it seems to work". (c) Split the seeded set into dev and held-out before tuning anything, so the checklist is not fitted to the test.
2. **Rawest material.** The PDF text itself (`pdftotext` output), not book-to-skill's summaries, for every fidelity check. Hamel's SKILL.md source in the plugin cache. Raw SMA_v3 run artifacts in `runs/` and `evals/fixtures/`, not its docs.
3. **Methods and tools.** Open/axial coding (ch3). Cohen's kappa for any two-labeler agreement (ch4). Rogan-Gladen correction + bootstrap CI (ch5). Four-stage tool-call evaluation + transition failure heatmap (ch8). N-gram overlap for verbatim detection. No-skill ablation baseline. Should-fire / should-not-fire trigger prompts per host.
4. **External check.** Seeded labels are known by construction. The owner reviews the seeds and accepts the SMA_v3 taxonomy. Two independent model families review adversarially (Fable 5.2, Codex gpt-6.2-sol). Real hosts load the skill. **Pass** = finish line §4. **Fail** = any DISTORTED or NEAR-VERBATIM rule, held-out catch < 90%, false alarms > 10%, or the skill loses to the no-skill baseline.

*Note (added by me, not the owner):* the agreed "~30 seeded items" grows to ≥ 40 (20 dev / 20 held-out). With only 15 held-out items, a 90% target cannot be told apart from 75%. Owner can veto.

---

## 7. Final prompt

```text
Build `data-agent-evals`: two portable, lightweight eval skills for data agents, distilled from
"Evals for AI Engineers" (Shankar & Husain; /Users/surahli/Downloads/Evals for AI Engineers.pdf)
via book-to-skill, and merged with my local hamelsmu evals-skills v0.2.0
(~/.claude/plugins/cache/hamelsmu-evals-skills/evals-skills/0.2.0, MIT).
Decisions and gates: designs/2026-12-01-data-agent-evals-plan.md. Follow them exactly.

My request, verbatim: "我想造一个自己的evaluation skill，请使用 book-to-skill 帮我把这个pdf和这几个skill结合起来
build我自己的evaluation skill … 针对data agent的lightweight evaluation skill，给personal agent（比如meta muse,
codex dots）或者Claude cloud session使用"

TARGET (total systematization, not a summary-merge):
- Every normative rule in the book and in all 7 Hamel skills ends up either as a cited rule
  ([Book N §Section] / [Hamel <skill> S<step>]) or as a logged exclusion with a reason. COVERAGE.md proves rules-in = rules-accounted-for.
- Two entry skills, each ≤ 4k tokens (measured):
  `data-agent-selfcheck`: Mode A, pure Markdown, never shells out. Binary PASS/FAIL on metric definition,
  the ch8 tool-call stages (selection, arguments, execution, output handling), result sanity, and answer faithfulness.
  `data-agent-evals`: Mode B router. references/ = Hamel's 7 skills upgraded with book content, plus new
  modules for ch6, ch8 (incl. transition failure heatmap), ch9, ch11, ch12. All 12 chapters are kept as on-demand refs.
- python3 stdlib scripts only: kappa, Rogan-Gladen + bootstrap CI, trace sampler, transition heatmap,
  n-gram overlap. Each script has a test that fails when its logic is reverted. Paste both runs.

DERIVE, DON'T INVENT: build Mode A's checklist from open → axial coding of real failures: SMA_v3 `runs/` and
`evals/fixtures` (READ-ONLY), plus the documented error categories of BIRD/Spider text-to-SQL.

HARD INVARIANTS:
- No rule stronger than its source. Verify against the raw pdftotext span, never against book-to-skill summaries.
- No reproduced book text (≥ 12 consecutive matching words = fail).
- No Hamel procedure silently dropped. When the book and Hamel conflict, the book wins and the conflict goes in CONFLICTS.md.
- No writes to SMA_v3 or the Hamel plugin cache. No third-party deps. Never commit to main. Commit and push only with my OK.

EXECUTION: this session, dynamic Workflow. Phases P0–P7 as in the plan. Stop at gates G1–G5 for me.
Fable 5.2 is the advisor and adversarial reviewer. Codex via handoff-codex (config default gpt-6.2-sol, xhigh) is the
second, independent adversarial reviewer. Give both my verbatim request, and add a goal-test column per blocker.
Each verify/fix loop stops at 5 rounds; anything unresolved goes to "Blocked on me".

PROOF BAR (done = all of these, with evidence pasted):
1. FIDELITY.md: 100% of rules verified; 0 DISTORTED, 0 NEAR-VERBATIM; OVERREACH items ruled on by me.
2. Mode A on a seeded SQL-agent set of ≥ 40 items, split 20 dev / 20 held-out before any tuning. On held-out:
   ≥ 90% defect catch, ≤ 10% false alarms, bootstrap CI, beats the same host with no skill. Per-defect-class table.
3. Mode B on SMA_v3: failure taxonomy accepted by me; judge TPR and TNR ≥ 0.85 on held-out; bias-corrected pass rate with CI.
4. Trigger log on Claude Code, Codex and Claude cloud: should-fire and should-not-fire prompts, with observed behavior.
HONEST FLOOR: if a defect class can't reach 90% with a Markdown-only check, report its real catch rate,
explain why, and name what it would need. Never pool classes to hide it.

End with: Blocked on me / Changed / Found.
```
