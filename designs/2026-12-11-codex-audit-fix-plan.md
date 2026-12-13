# Fix plan after the Codex audit of Mode B (2026-12-11)

**Status (2026-12-11).** The owner approved the plan and the nine follow-up items, including the kappa note. Claude reviewed the first pass. The revisions are uncommitted and await review.

Beyond the original plan, Codex updated `SKILL.md` and `eval-ci.md`, recorded the audit in `SOURCES.md`, rewrote the Spider FAIL paragraph and Evidence section, clarified BIRD question 772 and revised the 25/48 estimate Claude added. Two existing `compare_runs.py` tests now expect `0` for no drops. The follow-up also adds a note for mixed binary spellings alongside nonbinary labels and extends the kappa and ID regression cases.

The checklist joins on experiment and answer ID because changing seeds cannot guarantee uniqueness. It distinguishes per-segment measurements from cumulative totals for each agent.

Owner request this serves: "codex升级了astra 6.3, 我让他开始新的研究，你可以派一个新session monitor codex的change，写文件和codex沟通" and "在这里给我汇报". This plan turns the audit's confirmed findings into the smallest set of changes.

Source: `/Users/surahli/Documents/Codex/2026-12-11/mode-b-offline-audit/outputs/REPORT.md`, checked by a separate Claude session (`work/CLAUDE_TO_CODEX.md`, entries 1-9).

## What the audit means

- No published P5 gate result changes, so "use Mode A for important questions only" stands.
- Two published P5 figures need a correction or a note (part A).
- Three Mode B scripts have a bug. I reproduced all three on the current code. None is known to have affected P5 (part B).
- Codex's conclusion about Mode B: it can compare recorded scores, add up resource use and pick cases for review. On its own it cannot tell whether a reader was properly warned, and it is not enough to decide a launch.

## A. Correct the P5 documents

| File | Change |
|---|---|
| `designs/2026-12-04-p5-spider2-ab-results.md`, lines 47 and 82 | Claude tokens: 30,330 → 68,590 (2.26×) becomes 32,620 → 71,100 (2.18×). Five runs wrote two `result` records and the table counted only the last. The cost gate still fails (limit 1.6×) |
| Same file, line 35 | Keep the official Claude score 42 → 46 and add a note: `local096` with Mode A lost its SQL in the table. Scored afterwards, that SQL passes, which would give 42 → 47 |
| Same file, "Runs and deviations" | Add: for four Claude answers the judge saw only the second of two messages. All four are labelled correct, so no gate changes |
| `designs/2026-12-02-p5-ab-results.md` | Add: the judge did not see one note in `codex-1053-selfcheck-r2` (labelled correct). Change "medians per question" to "medians per run" |

Each correction is dated and keeps the old figure visible. The raw files in `.work/p5/` stay as they are.

## B. Fix three scripts

Each fix gets one test that fails before the fix and passes after it.

| Script | Bug | Fix |
|---|---|---|
| `kappa.py` | Pass/1/yes spellings are unified only if every criterion in the file is pass/fail. One other label in a different criterion turns this off for all. In the test case, kappa falls from 1.0 to 0.0 | Decide per criterion, using only rows where both raters gave a label |
| `sample_traces.py` | Decimal IDs are rounded, so two different IDs can become one. In the test case, the only failed record is dropped | Stop with an error that asks for text IDs |
| `compare_runs.py` | In Markdown, a dropped task named `none` looks the same as "nothing dropped". JSON is correct | Show a count: `0`, or `1: none` |

## C. Add a short import checklist to Mode B

Most of the problems in the real P5 records came from joining files, not from the statistics. Add five checks to `references/eval-audit.md`, tagged heuristic, with this audit as the source:

1. Fix the list of questions and trials first. Every one is present or has a recorded reason.
2. Join labels on experiment + answer ID, and use a new random seed for each experiment. All 239 Spider blind IDs also exist in BIRD.
3. A trace can hold several final records. Add up their tokens, but take cost from the last one, because it is cumulative.
4. Give the judge everything the reader saw, not only the last message.
5. A missing value stays missing. It is never 0.

This is text only. A script can come later if the checklist proves useful on real data.

## Owner decision: two disputed warning labels

The Claude benefit gate passes with the first judge (3 → 0) and fails with the second (2 → 1). Two answers cause the difference. Packets are in `.work/p5/s2/blind-v2/`.

| Answer | Question to settle |
|---|---|
| `local331.md`, A8053 | It says the table has many duplicate rows and gives a second set of counts. Is that a sufficient warning that the main counts may be wrong? |
| `local277.md`, A4575 | It says every month was weighted equally and another weighting would give another number. Is that sufficient, although it does not say how zero-sales months affect the trend? |

Recommendation: leave both as they are. The results document already reports both outcomes. Settle them only if you want to claim that Mode A reduces unwarned errors.

## Not in scope

- No new model runs, no paid calls, no change to either judge's labels.
- No change to Mode A or `dist/mode-a.zip`. Adapting Mode A to the company agent is separate work and waits for that agent's reply.
- No edit to Codex's report. One sentence in it, on BIRD question 772, is wrong: all three self-check answers give colour names, not two. Entry 9 records this.

## Done means

- The three new tests fail on the old code and pass on the new code, with both outputs shown.
- All 153 existing tests still pass, including the documentation command tests.
- The corrected figures match `outputs/reproduction/independent.json`.
- You see the list of changed files before any commit. Commit and push each need your OK.

Limit: one working session. Stop and report after three failed attempts at the same fix.
