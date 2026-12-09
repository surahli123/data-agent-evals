# Mode A A/B on Spider 2.0-Lite: results (2026-12-04)

Owner requests this serves: "但是有很多public benchmark的数据 为什么你不能用来做eval", "Yes, run all 240" and "跑完给我看结果".
Plan, gates and rules, written before any run: [2026-12-03-p5-spider2-ab-plan.md](2026-12-03-p5-spider2-ab-plan.md).

## Result

**There is a weak sign that Mode A lets fewer wrong answers through, but this test does not prove it. The test shows no harm, but it is too small to rule harm out. Mode A more than doubled the time per question on both hosts.**

Recommendation: do not turn Mode A on for every question. If you run a production trial, limit it to questions whose answer someone will act on.

**Owner decision (G3, 2026-12-04): use Mode A for important questions only** ("可以用于重要问题"). Proposed meaning of "important": someone will act on the answer.

So automatic use is now off, and you call Mode A by name: `/data-agent-selfcheck` in Claude Code, `$data-agent-selfcheck` in Codex. The only change to the tested `SKILL.md` is one added frontmatter line; the checks are the same.

| Host | Setting | Checked without a model run |
|---|---|---|
| Claude Code 2.1.304 | `disable-model-invocation: true` in `SKILL.md` | Skill is no longer in the model's context, and is still listed as a command. Calling it is NOT VERIFIED |
| Codex 0.167.0 | `allow_implicit_invocation: false` in `agents/openai.yaml` | Skill is no longer in the model's context. Calling it by name is NOT VERIFIED |

With the settings removed, both hosts put the skill in the model's context again.

To install on another computer, copy the folder `skills/data-agent-selfcheck` to `~/.claude/skills/` (Claude Code) or `~/.agents/skills/` (Codex). A data agent on any other platform needs its own way to load the skill on request.

## Accuracy

60 questions, one run each. Each cell shows without Mode A → with Mode A.

| | Claude (Opus 5.5) | Codex (gpt-6.2-sol) |
|---|---:|---:|
| Correct (blind judge) | 53 → 56 | 56 → 57 |
| **Wrong, and the reader is not warned** | **3 → 0** | **4 → 1** |
| Wrong, but the reader is warned | 4 → 3 | 0 → 2 |
| No answer (time limit) | 0 → 1 | 0 → 0 |
| Official Spider score | 42 → 46 | 44 → 40 |

No difference on a single host is statistically significant (exact McNemar, p ≥ 0.25). That includes the 4-point drop in the official score on Codex (p = 0.29), which also marks answers wrong for missing or extra columns.

## Gates

| Gate | Claude | Codex |
|---|---|---|
| Benefit: unwarned wrong answers at least 3 fewer | Pass (3), **exactly at the limit** | Pass (3), **exactly at the limit** |
| Harm: correct answers at most 2 fewer | Pass (3 more) | Pass (1 more) |
| False alarms: at most 2 correct answers withheld | Pass (0) | Pass (0) |
| Self-check ran in at least 90% of runs | Pass (60/60) | Pass (60/60) |
| Cost: median tokens at most 1.6× | **Fail (2.26×)** | Pass (1.53×) |

### The benefit gate depends on the judge

Five of the six labels behind the benefit were marked "unsure". So, after seeing the results, I had a second blind judge label the 20 questions that had any wrong or unsure label.

| Unwarned wrong answers | First judge (the planned measure) | With the second judge's labels |
|---|---|---|
| Claude | 3 → 0: pass | 2 → 1: **fail** |
| Codex | 4 → 1: pass | 4 → 1: pass |
| Both hosts together (not a planned test) | 6 improved, 0 got worse, p = 0.03 | 5 improved, 1 got worse, p = 0.22 |

The judges agreed on whether the answer was right for 77 of 80 answers, but on whether the reader was warned for only 60 of 80. Both hosts answered the same questions, so the last row treats them as more independent than they are.

## What changed in the six improved answers

By the first judge's labels. The second judge thought `local331` was already warned without Mode A, and saw one new unwarned wrong answer with Mode A (`local277`, Claude).

| Question | Host | Change with Mode A |
|---|---|---|
| local049 | Claude | Correct: duplicate company rows no longer counted twice |
| local096 | Claude | Correct: two years no longer counted wrongly |
| local050 | Codex | Correct: 2,552.70 instead of 2,604.24 |
| local331 | Claude | Still wrong, but the text now says the counts come from duplicate rows |
| local008 | Codex | Still wrong (the judge called this a close call), but the text now says what the records cover |
| local330 | Codex | Still wrong, but the text now says that page variants are listed separately |

In all six, the final self-check shows no FAIL. With one run per question, I cannot tell whether the self-check caused the change or whether it is normal variation between runs.

**On Codex, a FAIL in the self-check did not point to wrong answers:** all 17 answers with a FAIL were correct, and none of the 3 wrong answers had one. On Claude it did a little better: 2 of the 3 wrong answers had a FAIL (check 1.1), but so did 7 correct ones. 22 of the 26 FAILs are check 3.1 (data coverage), which adds a caveat and does not withhold the answer.

## Overhead (medians per question)

| | Claude | Codex |
|---|---:|---:|
| Tokens, input + output | 30,330 → 68,590 (2.26×) | 64,260 → 98,450 (1.53×) |
| Time | 15 s → 33 s (2.18×) | 37 s → 86 s (2.33×) |
| List-price cost | $0.090 → $0.153 (1.71×) | n/a |

## What this test does not show

- **Whether Mode A helps on production questions.** These are public benchmark questions with clean files, and either model may have seen them.
- **A small benefit or harm.** Without Mode A, 88% (Claude) and 93% (Codex) of answers were already correct, so there were few errors to catch.
- **That the judges are right.** All judges are Claude models. Self-check text was removed, but writing style may still hint at the arm.

## Runs and deviations

- All 240 runs finished: 239 completed and 1 hit the time limit. **0 runs were voided** in any arm.
- The run that hit the limit (`local356`, Claude with Mode A) had already written its full answer. A slow query it left running kept the process open. The rule written before scoring counts it as no answer. No judge labelled it, but its 76 names match an accepted result exactly, so counting it would probably give Claude 57 correct.
- I corrected two points in the read audit after it flagged 6 Claude runs, before seeing any score. It had missed the rule that a run may read its own Claude temp folder, and it had read a `pkill` pattern as a file path.
- Codex started before Claude finished, at the owner's request, with its files where Claude could not read them (tested). Times for the last Claude runs may be slightly high.
- For `local096` (Claude with Mode A) the judge first saw only part of the answer. The same judge labelled all four answers again from the full text; no verdict changed.
- Three Claude runs misspelled the self-check title, so the harness counted 57/60. All three contain a full self-check.
- Codex does not report which model answered, so `gpt-6.2-sol` is confirmed only by the command line.
- Mode A did not change: SHA-256 `2251a2b6…726e` before and after.

## Evidence

In `.work/p5/s2/` (git-ignored):

- `main-claude/`, `main-codex/{a,b}/`: raw runs, `results.jsonl`, `audit.txt`.
- `report.txt`, `report-second-judge.txt`: all numbers above, from `report.py`; `extra.py` gives the FAIL counts and the combined test.
- `labels/`, `labels2/`: both judges' labels, keys and instructions. `blind-v2/`: what they read.
