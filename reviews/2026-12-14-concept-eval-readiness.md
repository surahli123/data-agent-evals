# Concept-question eval: readiness verdict

Date: 2026-12-14. Branch `feat/concept-eval-adjudication`, worktree at HEAD `d153597`, rounds 1-7 uncommitted.

Owner request: "我现在需要的是我们新造的针对concept question的eval能不能ready，你和codex 一起work把这个彻底弄好"

## Verdict

**Ready**, within the agreed definition:

1. Verdicts are reliable on the synthetic development questions.
2. A maintainer can add a question by following the README.

**Not shown.** These need the owner's real answers:

- That two people label the same real answers the same way.
- That the verdicts match expert judgment on real answers.

The scope is one fictional metric: enterprise search click-through rate under dashboard A v1, official O1 and event literal L1. The primary denominator is 0, and no real agent pass rate has been measured.

## Evidence

| Claim | Evidence | Who ran it |
|---|---|---|
| Tests pass | 82/82 on Python 3.14.4 and 3.9.6; `demo.py --check`: "Rejected 8 injected errors ... Replay matched." | Claude, in the worktree |
| No false PASS / FAIL | 2,868,616 inputs, 0 / 0 | Independent oracle, written from the README, not from Codex (wf5, adapted in wf7) |
| No unintended verdict change, round 6 to 7 | 507,455 rows identical; 11,520 route rows identical | Claude, using the round-6 acceptance agent's own enumeration (`wf7/zc/tools`) |
| Every earlier change classified | Round 3 to 4: 414 changes, all V1. Round 4 to 5 and 5 to 6: 0 decision changes, reason text only | Independent enumerations in each acceptance |
| Tests catch real bugs | 15/15 independent mutants killed by named tests; Codex set 410/413, 3 equivalent | Acceptance agent / Codex, kills verified by name |
| Annotators reach the same verdicts | Blind labelling from the English contract: 161/165, 0 false PASS, 0 false FAIL, rescored on round-6 code | 3 Claude annotators; scorer `cea2/agree2.py` |
| Adding a question from the README works | 3 separate cold dry runs added 9 questions, including a holdout family, a follow-up, a text override with no `source`, and an unscoped event question. All green, no test edits | Fresh agents, README only |
| Bad input is caught | 23 deliberate mistakes; each gives a one-line error naming the file, exit 2, on both entry points and both Pythons | Round-7 check agent, own repros |
| Protected files unchanged | 8 pinned files identical to `d153597` | Claude, `git diff --quiet` |

## Known limits left as they are (minor, no verdict impact)

- `evidence/replies.json` has no schema checks. It is used only to render `report.md`.
- A duplicate-key error names only the file and the key, and the README says so.
- A holdout audit is self-reported, and the README says so.
- Three mutants survive. All are equivalent under the input contract.
- `report.md` is about half Chinese because the fictional data is Chinese. This is an owner decision and was not changed.
- The English contract adds rules that need owner sign-off: `cannot_verify_official` and `no_visible_results` are known REVIEW labels, and a question with no fixed scope routes to `pending` when the two definitions agree.

## Mistakes in this run

- My round-2 brief asked for two wrong rules. Round 3 reverted them.
- Codex adapting the reviewer's oracle does not count as independent evidence. Each acceptance used a fresh oracle.
