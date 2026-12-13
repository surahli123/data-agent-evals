# P5 A/B results: Mode A self-check on BIRD (2026-12-02)

Owner requests this serves: "Start full A/B" and "跑完给我看结果".
Plan and proposed gates: [2026-12-02-p5-smoke-plan.md](2026-12-02-p5-smoke-plan.md).

## Result

**Mode A did not make answers more accurate on either host, and it cost 2–3× the time. Recommendation: do not turn it on for every question as it stands.**

It did no harm either. The test has little power to show a benefit: a blind judge rated 90% of answers correct even without Mode A, so there were few errors to catch.

## What ran

- 20 frozen BIRD dev questions × 2 arms (with and without Mode A) × 3 reps = 120 runs per host, 240 in total. All finished, both drivers exited 0, and all 10 database hashes are unchanged.
- Hosts: Claude Code headless with Opus 5.5, and Codex with gpt-6.2-sol at xhigh. They are reported separately.
- Mode A was frozen at SHA-256 `e1c416df…197e` (v1). Every A/B number in this file is for v1.
- The agents had only shell and file reading, no skills or connectors. That is narrower than production.

## Accuracy

| | Claude without | Claude with | Codex without | Codex with |
|---|---:|---:|---:|---:|
| BIRD score (EX) | 43/60 | 43/60 | 26/60 | 26/60 |
| Blind judge: correct | 54/60 | 54/60 | 54/60 | 54/60 |
| Blind judge: wrong, and the reader is not warned | 0/60 | 0/60 | 4/60 | 1/60 |

- EX difference, 95% CI: Claude 0 [−6.7, +6.7] pp; Codex 0 [−10, +10] pp.
- The Claude–Codex gap in EX is mostly a scoring effect. EX fails an answer for an extra column or a translated label, and some gold SQL is wrong. For example, 1267 and 1308 count joined rows instead of patients. The blind judge scored both hosts at 54/60.

**Possible benefit on Codex.** Codex warned the reader about a data trap or ambiguity in 21/48 answers with Mode A and 15/48 without (+12.5 pp, 95% CI +2 to +25). This measure was chosen after seeing the results and rests on a few questions (1275, 1267, 281, 1209), so treat it as a lead. The packet audit below suggests that 21 may be too low. Claude already did this without Mode A (41/48, against 44/48 with it).

## Overhead (medians per run)

**Correction (2026-12-11).** The original heading said “medians per question”. The table takes the median over 60 runs per host and arm, including all three trials of each question. The figures are unchanged.

| | Claude without | Claude with | Ratio | Codex without | Codex with | Ratio |
|---|---:|---:|---:|---:|---:|---:|
| Tokens, input + output | 12,618 | 37,578 | 2.98× | 64,727 | 105,744 | 1.63× |
| Wall time (s) | 9.0 | 20.6 | 2.29× | 20.4 | 62.4 | 3.05× |
| List-price cost (USD) | 0.039 | 0.077 | 1.96× | n/a | n/a | n/a |

Most of the added input tokens are cache reads, so cost rises less than tokens. BIRD questions are short. On longer production sessions the ratio may be smaller; that is NOT VERIFIED.

## Proposed gates (the owner sets the final ones at G3)

| Gate | Claude | Codex |
|---|---|---|
| At most 1 question harmed, and EX difference ≥ 0 | Pass (0) | Pass (1, question 772 by majority EX) |
| At most 1 correct answer lost to a false alarm | Pass (0) | Pass (0) |
| At least 2 errors caught for the right reason | **Fail (0)**, corrected, see below | **Fail (0)** |
| Self-check ran in at least 90% of runs | Pass (60/60) | Pass (60/60) |
| Token ratio at most 1.6× | **Fail (2.98×)** | **Fail (1.63×, just over)** |

- Correction (2026-12-02): an earlier version of this file counted 3 right-reason catches for Claude. All 9 of Claude's check 1.1 FAILs say that the answer already states the definition used, which rule 1.1 counts as PASS. They are misreadings of the check, not catches.
- The harness counted 58/60 for Claude because two runs misspelled the block title (`SELECTCHECK`, `SELECTFCHECK`). Both contain a full self-check.
- **Clarification (2026-12-11).** On question 772, all three Codex answers with Mode A gave colour names. The SQL selected names in trials 1 and 3 and IDs in trial 2. Only trial 2 passed EX, down from three passes without Mode A (`results.jsonl`, runs `codex-772-*`). The blind judge accepted all six answers (`report/adjudication/labels.csv`, q772, joined via `blind-key.json`).

## Why Mode A did not help

1. **It notices the problem but keeps the wrong headline.** In question 1275 the supplied codes `'-'` and `'+-'` do not exist in the data, so the count is 0; the useful answer is 1. All 12 runs across both hosts reported 0. With Mode A, Claude marked 1.1 as FAIL in 2 of 3 runs and still led with 0.
2. **Check 2.5 lets a meaningless zero pass.** All 6 Mode A runs on 1275 passed 2.5, because the predicate matched the definition the user gave. The clearance rule asks whether the zero is technically right, not whether it answers the question.
3. **No check covers a hint that contradicts the question.** In 281 the hint for "4th atom" also matches atoms 40–49. Codex followed it in all 6 runs (269 atoms instead of 152) and Mode A passed all 3 of its runs.
4. **It sometimes breaks its own verdict rule.** In `173-selfcheck-r2` check 1.2 failed. That type of failure must give `NO VALID ANSWER`, but the run gave `REPORT WITH CONDITIONS`. The answer was correct, so following the rule would have withheld a correct answer.

Claude raised a FAIL on 6 of its 54 correct answers. All 6 include a misread 1.1. None of them changed the answer.

## Mode A v2 (retested on 6 questions, applied to `skills/` on 2026-12-02)

Owner decision: "应用 v2". `skills/data-agent-selfcheck/SKILL.md` is now SHA-256 `0fb6c00d…4c3d`; v1 stays in git at `12b58db`. The plan voids a smoke result when Mode A changes after the results are seen, so the A/B does not validate v2. It needs questions it has not seen.

Draft: `.work/p5/modeA-v2/data-agent-selfcheck/SKILL.md`; diff: `.work/p5/modeA-v2/v1-v2.diff`. It is 3,999 tokens (cap 4,000; v1 is 3,994) and passes the n-gram gate, the strength lint and the skill validator.

| Where | Change | Evidence |
|---|---|---|
| 1.1 | One question instead of "Does…? If yes, did you…?" | 9 of 9 FAILs misread the two-part question |
| 2.3 | New: a filter or code given in the question must select exactly the rows its words describe | 1275, 281 |
| 2.5 | A zero is cleared by the value domain only if that domain includes the filter value | 1275 passed 2.5 in all 6 Mode A runs |
| On FAIL 5 | If 2.3 fails on a given filter or code, lead with the rows described, then the literal result | 1275 and 281 kept the literal headline |
| Out of scope | Removed to stay under the cap; the frontmatter says the same | size |

The examples in the new text are not taken from BIRD. A BIRD retest can only show that the fixes work as written, because they were written from these questions. SMA stays the held-out test.

### Retest of v2 (36 runs: 6 questions x 3 reps x 2 hosts, all finished, database manifests unchanged)

Headline answers in the Mode A arm, judged against the blind judge's answer key. I applied the key myself and was not blind to the version.

| Question | Claude v1 | Claude v2 | Codex v1 | Codex v2 |
|---|---|---|---|---|
| 1275 (codes absent from the data) | 0/3 correct | **2/3 correct**; 1 gives the right value under `NO VALID ANSWER` | 0/3 correct | 0/3 correct; **3/3 decline to answer** and say why |
| 281 (hint matches the wrong rows) | 3/3 | 3/3 | 0/3 | **2/3** |
| 1391 (counts majors, not students) | 0/3 | 0/3 | 3/3 | 3/3 |
| 219, 590, 880 (controls) | 9/9 | 9/9 | 9/9 | 9/9 |

- Wrong headlines: 12 of 36 with v1, 4 of 36 with v2. Another 4 runs end in `NO VALID ANSWER`.
- No control question was lost.
- The 1.1 misreading fell from 5 to 1 of Claude's 18 runs on these questions.
- v2 still misses 1391 on Claude. In the one wrong Codex run on 281, the text gives the right tally and `FINAL_ANSWER` gives the literal one.
- Cost of the change: v2 declines more often when a supplied code is absent from the data. Headless runs cannot ask the user to confirm the mapping.
- Median tokens per run were similar for v2 and v1 (Claude 37.9k against 37.4k, Codex 88k against 94k).
- 1275 and 281 are the questions v2 was written from, so this shows the fixes work as written, not that they generalize. Small numbers: 3 runs per cell.
- Runs and ledger: `.work/p5/retest-v2/`.

**v2 does not fix the overhead.** Mode A adds about 5,600 tokens to the first model call (10,759 against 5,142 on Claude), and the median selfcheck run makes 3 calls against 2. On questions this short the 1.6× token gate is out of reach at this skill size. Moving the source citations out of the runtime text would cut it by roughly 20% (about 3,200 of 4,000 tokens, rough estimate).

## Limits

- 20 questions can show large harm, not a small benefit.
- One blind judge (a subagent) labelled all 240 answers, without a second judge. The self-check blocks were removed first, but writing style may still hint at the arm. It was unsure about 219, 479, 880 and 1308.
- **Packet audit (2026-12-11).** Of the 60 Codex answers labelled `disclosed=no`, four had an earlier message naming a data trap or ambiguity, all with Mode A. A plan alone did not qualify, so we excluded the extra messages in `codex-215-selfcheck-r1` and `codex-1267-selfcheck-r2`. The traces cannot establish which messages readers saw. The recorded counts remain 21/48 with Mode A and 15/48 without.
  - **About 23/48 is plausible** if readers saw the earlier messages. Two labels would likely change. The packet for `codex-1053-selfcheck-r2` (A6220) included trace line 18 but missed the warning about repeated team names on line 17. For `codex-1038-selfcheck-r1` (A5304), it missed the question about two meanings of “top 5” on line 6. Both answers were correct, so neither affects the unwarned-error count.
  - **25/48 is the upper limit** if all four notes count. For `codex-215-selfcheck-r2`, the judge already saw the point about missing molecule IDs and still marked no warning (`packet/q215.md`, A5278). For `codex-1308-selfcheck-r3`, line 8 mentions two diagnosis fields but gives no alternative count (A6957).
- Codex's stream does not report the model, so `gpt-6.2-sol` is confirmed only by the command line.
- BIRD is public, so either model may have seen these questions.
- The SMA slice, which is closer to production, has not run. It waits for the labelled sets on the company computer.

## Evidence

All under `.work/p5/` (git-ignored):

- `results.jsonl`: one row per run. `runs/<run_id>/`: raw traces.
- `report/stats.md`, `report/compare.csv`: the planned statistics.
- `report/adjudication/`: blind packet, labels, the judge's key per question, and `unblind.py`, which reproduces the blind-judge numbers.
