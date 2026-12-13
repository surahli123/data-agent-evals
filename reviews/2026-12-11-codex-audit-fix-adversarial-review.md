# Adversarial review of the Codex audit fix (2026-12-11)

**Verdict: no blocker, but fix items 1-3 before the commit.** The three script fixes do what the plan asked, and no corrected P5 number is wrong. The main weakness is the new import checklist. It repeats a rule the skill already has, but in a weaker form that can lead to a wrong gate result.

- Owner's request for this review: "这是codex改的，你可以让codex完成大部分工作，你的任务是adversarial review"
- Owner's original request: "我想造一个自己的evaluation skill ... 针对data agent的lightweight evaluation skill"
- Reviewed: the uncommitted diff on `feat/v1-distill` against `2ba4986` (11 files, +121/-23). It is Codex's diff plus one BIRD correction by Claude.
- Method: four reviewers tried to break the change, and four others tried to refute each finding with their own commands. One critic then looked for gaps. All were Claude models. Of the first 25 findings, 18 were confirmed and 7 refuted. The critic added 7. Claude's main session reproduced items 1, 2 and 4 and the line-number part of item 5.

## Fix before the commit

| # | Severity | Problem | Evidence | Fix | Serves the original request? |
|---|---|---|---|---|---|
| 1 | CONCERN, new | `eval-audit.md:25-27` says to keep timeouts "in the denominator as no answer" and to mark unknowns, but not how to record them. `eval-ci.md:28` already has the rule: an agent timeout is a FAIL. The checklist does not point to it. | Same data, two timeouts. Rows left out: "B better", +0.33 [0.08, 0.58]. Rows scored 0: "no clear difference", +0.17 [-0.17, 0.50]. The label `unknown` is an input error. The drop column shows 0 in both cases. | Replace the timeout, denominator and "pause affected claims" sentences with a pointer to `eval-ci.md` section 2, item 7: score an agent timeout as FAIL and never leave the row out. In `eval-ci.md:55`, also check the trial counts, because a missing trial is not listed as a dropped task. | Yes. It prevents a wrong result and shortens the text. |
| 2 | CONCERN, old bug only partly fixed | The ID check runs only with `--id-field`. Without it, `sample_traces.py` still writes rounded IDs and exits 0. None of the six documented commands passes the flag. The new test runs this path but checks only the row count. | IDs `1700000000.000000001` and `...002` both come out as `1700000000.0`. | Say in the docstring and at `SKILL.md:58` that high-precision IDs must be strings, with or without the flag. No more code. | Yes, in one sentence. The case is rare. |
| 3 | CONCERN, new | The checklist uses "arm" and "P5" without defining them. It uses "host" for the agent being tested, but elsewhere in the skill "host" is the environment that runs the skill. `eval-ci.md:55` says "Split by host first" in a section that compares two models. | "Arm" and "P5" appear nowhere else in the skill folder. | Define the terms in one line, or use "agent under test" and "condition". Replace "P5" with a short description. | Yes. The skill must work from its own folder. |

## Owner decision: one small addition outside the plan

**4. `kappa.py` does not say when it stops matching `Pass` with `1` (CONCERN, old behaviour).** One `unsure` in a criterion that mixes spellings turns the matching off. In my test, 40 agreeing pairs give kappa 1.00. Adding one `Pass`/`unsure` pair gives 0.31 with an empty note. This needs both mixed spellings and a third label in the same criterion.

Recommendation: fill the existing `note` column when this happens. Do not add an option. Claude listed this in mailbox entry 10 as a known limit with no change requested. That was too lenient, because the report gives no sign of the problem.

## Smaller corrections for the same pass

5. **Import checklist.**
   - It is 303 words, against about 90 for the plan's five checks. Cut each check to one line and at most one example.
   - Restore the plan's sentence "Give the judge everything the reader saw, not only the last message".
   - Say that the 239 shared IDs came from using the same seed twice.
   - Say how to tell the two kinds of field apart: a value that falls in the second result record is per segment, so add it up. In the Claude traces this includes turns and duration as well as tokens.
   - Add the audit to `SOURCES.md`.
   - Move the checklist to the end of `eval-audit.md`. Its current place makes all six `eval-audit.md` line references in `FIDELITY.md` wrong. They were right before the change.
6. **BIRD results.**
   - The 25/48 sentence is Claude's and is too strong. For `codex-215-selfcheck-r2`, the judge had already seen a similar note and still said "no". Call 25/48 an upper limit and say that about 23/48 is more plausible, because only `codex-1053-selfcheck-r2` and `codex-1038-selfcheck-r1` would probably change.
   - State the rule for a "substantive note": it names a trap or an ambiguity, and is not only a plan. `codex-215-selfcheck-r1` and `codex-1267-selfcheck-r2` also have extra messages and were left out under that rule.
   - Line 99 still says "Tokens per question". The figures are medians per run.
   - The judge's verdict on question 772 is in `report/adjudication/labels.csv`, not `results.jsonl`.
7. **Spider results.**
   - Replace the field name `verdict_has_fail` in the bold sentence with plain words, and restore the lost conclusion that a FAIL did not point to wrong answers on Codex.
   - Use 32,620 → 71,100 in the table, as planned, and keep the exact medians in the note.
   - Say that time and cost did not change.
   - If `local096` is counted (42 → 47), p is 0.23, still not significant.
8. **Tests.** Four deliberate errors in the changed scripts pass all 156 tests. Add cases to the existing tests:
   - one criterion with a `pass`/`maybe` pair
   - `--no-normalize` with lowercase `pass`/`1`
   - a list as the top-level ID
   - valid IDs such as `0.10` and `1e2`
9. **Plan file.** The status line should list what went beyond the plan:
   - edits to `SKILL.md` and `eval-ci.md`
   - the rewritten Spider FAIL paragraph and Evidence section
   - the question 772 changes
   - the 25/48 text, which Claude wrote
   - the changed expected output in two existing tests

## Attacks that failed

- 9,000 generated files for `sample_traces.py`, old against new: no lossy ID accepted, no valid ID rejected, no crash. Accepted runs give the same output as before.
- Claude tokens, the five runs with two results, the FAIL counts and question 772 all match the raw records.
- No P5 gate changes.

## Findings refuted

- The ID check is too strict. The plan asked for this.
- Task names that contain a comma are ambiguous in Markdown. This is an old and harmless limit, and JSON is exact.
- The checklist heading cannot be found.
- "Of the 60 Codex answers" is right only by chance.
- The BIRD file must say that Claude's counts are unaffected.
- The `local096` check cannot be reproduced. The skeptic reproduced it.
- The judge's reason for `local067` is contradicted by the first message.

## Not needed now

Reported by the critic, and not checked by a second reader:

- `success_rate.py` pools criteria if the file holds more than one.
- `kappa.py` reports skipped rows for the whole file, not per criterion.

## Limits of this review

- All reviewers were Claude models, so they may share blind spots.
- Nobody tested the checklist in a real session with a small agent.

## Round 2: accepted

A new Codex CLI session (`gpt-6.3-astra`) implemented all nine items. One Claude session reviewed the result with its own scripts. **No item needs more work before the commit.**

| Check | Result |
|---|---|
| Full tests | 157/157 on Python 3 and on `/usr/bin/python3` |
| New tests on the scripts from before this round | The new kappa note test fails in all three formats. The added ID cases pass there, because they cover code that was already right |
| Nine deliberate errors, including the four that survived before | All caught |
| Checklist length | 116 words, down from 303 |
| `FIDELITY.md` line references | All six are right again |
| Strength lint, n-gram check, skill validator, `git diff --check` | Clean |
| `local096` note | 8 gains, 3 losses, p = 0.227 |
| Turns and duration restart in the second result, and cost keeps rising | True in all five runs |
| Mode A and `dist/` | Not changed |

Old limit, not part of this change: `kappa.py` does not treat `y`/`n` as `yes`/`no`, and gives no note. Three agreeing pairs written `yes`/`y`, `no`/`n` and `maybe`/`maybe` give kappa 0.25. Fix it the next time someone edits the script.
