# Short card test: Claude and Codex split (plan, not started)

**Owner's request (2026-12-14, verbatim):** "你能和codex一起accelerate吗" → "不能一起做吗" → "放开，做短卡测试"

## What we can and cannot do

The test itself runs on the company agent with company data. Neither Claude nor Codex can run it: "Company data stays inside. Only counts come back here" (`handovers/2026-12-11-short-card-company-test.md:5`). What we can speed up is everything around the run, so the owner's part is short and hard to get wrong.

The Dec 13 final review gave the guide NO-GO with findings S1–S5. Commit `072f392` reads as a fix for all five (Step 4 rule, settings checks, paired counts, order bias, simulation script). That has not been checked line by line.

## Split

| Piece | Who | Output | Files |
|---|---|---|---|
| A. Scoring kit: one stdlib-only Python file. Input is a CSV the owner fills inside the company (run, version, main number, other value, bank answer, tolerance, status). Output is RIGHT/SHOWN/WRONG/NO NUMBER per row, the paired table, the decision row, and the "What to bring back" block. Also makes the blinded 60-row mixed-order list. Unit tests. | Codex, via `handoff-codex` in the background | `handovers/short-card-kit/score.py`, `handovers/short-card-kit/test_score.py` | Only these |
| B. Golden cases: 25–30 rows written from the guide's scoring and decision rules, before reading Codex's code, including the worked example (10/7/9) and edge cases (units, one-digit answers, withdrawn figures, timeouts) | Claude | `handovers/short-card-kit/golden.csv` | Only this |
| C. Guide check: confirm `072f392` closes S1–S5 line by line; rerun the simulation script and check every odds number the guide quotes | Claude | Findings appended to this file | Read only on the guide |
| D. Cross-check: run Codex's kit against B; send any mismatch to Codex by file; Codex fixes | Both | Pass/fail table | — |

A and B/C run at the same time. No file is written by both.

## Will not do

No company data, no query to any real agent, no model runs on BIRD or Spider, no edits to Mode A (frozen at `a4552fd`), no commits without your OK.

## Open for you

1. Does company policy let you bring a Python file in? If not, the kit becomes a spreadsheet template plus the same golden cases, and A changes.
2. Codex runs on your Codex plan. Go?

**Done means:** the kit passes every golden case, its tests pass, C has a verdict for S1–S5 and each odds number, and the output block matches the guide's template field for field. **Cap:** 2 fix rounds with Codex, then I report what is left.

## Result (2026-12-14)

- **A.** Codex built `handovers/short-card-kit/` (score.py, test_score.py, README.md) in two rounds. 67 tests pass under Python 3.14.4 and 3.9.6.
- **B.** Golden cases in `handovers/short-card-kit/golden/`, written from the guide without reading Codex's code (s1–s4 before the kit existed, s5–s6 for fix round 1): 6 scenarios, 360 scored rows plus one must-fail case. The kit matches every row label, every summary count and all five decisions, and exits 2 on unparseable text, naming only the run.
- **C.** `072f392` closes S1–S5 (Step 4 row 2 requires the sentence to beat plain by 3; items 1, 3, 4 always checked by hand; paired counts, timeouts and median seconds come back; order bias stated with the optional mixed run; script attached). The simulation script reproduces every odds number in the guide (11%, 19%, 44–81%, 18%, 0.6, 3.1–4.1), and an independent Monte Carlo (40,000 draws per setting) agrees (choice probabilities within 0.006, mean drops within 0.05).
- **D.** Fix round 1 after the cross-check: text-form numbers (`1.2 million`, `12.5 percent`, `1.2m`) were silently scored as misses; run numbers revealed the version (plain 1–30, card 31–60, sentence 61–90). Now words parse, unparseable text stops the run, run numbers are a seeded random permutation, and the blind scorer fills a template keyed by run only.
- **Seed:** the seed used for `make-lists` reproduces the run mapping, so keep it from the scorer.
