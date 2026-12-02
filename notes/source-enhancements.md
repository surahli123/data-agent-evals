# Source enhancements: Anthropic evals webinar + X threads

Status: **APPROVED and APPLIED** (owner, 2026-12-02T04:13:57Z: all 12 items; W/X as a third source capped at should; applied after the Task 1 fixes and before P4). The proposal below is kept as the record; see `designs/decisions.tsv`.

Owner request (verbatim): "use /agent-reach to read this X: https://x.com/anmoltukrel/status/2127533657036366246?a=nl-nrlaX5UF_PZFruQI&s=20 plus extract the transcript from this video: https://anthropic.ondemand.goldcast.io/on-demand/097d2ea4-05cc-4e8b-b41d-5041a744307f To help enhance our skill" — plus the follow-up summary thread https://x.com/shao__meng/status/2127950527266959466.

How this list serves it: each item is one concrete change to `data-agent-selfcheck` (Mode A) or `data-agent-evals` (Mode B), traced to a source id.

Source notes: [webinar](sources/2026-11-30-anthropic-evals-webinar.md) (`W-nn`), [X threads](sources/2026-11-30-x-anmoltukrel-thread.md) (`X-nn`).

## Screening result

About two-thirds of the talk is already in our skills via book rules (code checks first, repeated runs, pinned judge, binary labels, human-validated judge, upgrade playbook, golden-set size, synthetic gap-fill). The items below are the gaps. One talk point does **not** transfer as a general rule: skipping the reply wording (W-07, refund example). For a data agent the reply carries the number, so Mode A dimension 4 stays.

## Proposed changes

Strength column: the talk's own wording. Proposed cap: no source item is stated more strongly than **should**, and a book rule wins any conflict.

| # | Mode | Idea | Source | Target file | Change | Size |
|---|---|---|---|---|---|---|
| E1 | A | Claimed action ≠ done action | W-01, W-16, X-02 | `data-agent-selfcheck/SKILL.md` check 4.2 | Extend 4.2: every method claim in the answer ("excluded test accounts", "deduplicated", "delivered orders only") points to the clause in the **final** SQL that does it. A claim with no clause = FAIL. Check count stays 23. | S |
| E2 | A | Requested writes need a read-back | W-05, W-16, X-02 | selfcheck check 2.5 + Evidence rule 4 | When the user asked for a write (table, export, file), "done" needs a read-back of the end state (row count, file present), not the tool's success message. Widen rule 4 to allow that one read-back. | S |
| E3 | B | Golden item = frozen state + positive and negative end-state asserts | W-05, W-06 | `references/eval-ci.md` §1 + SQL section; `references/tool-use-eval.md` SQL section | Item = question + pinned snapshot + expected result + forbidden side effects (no writes, no extra tables, no duplicate rows). A positive assert alone passes a double write. | S |
| E4 | B | One assert per reasoning step | W-14 | `references/tool-use-eval.md` Step 2/3 SQL section | Store gold intermediates per item (resolved metric definition, tables, filters, grain, arithmetic) and assert each, so a wrong number maps to the first failing step. Complements our first-failing-state labels. | S |
| E5 | B | Capability suite vs regression suite | W-18d, W-19, X-04 | `references/eval-ci.md` new §3a + Thresholds row | The book's golden set is the regression suite (near 100%, gate). Add a capability suite of hard items with a low pass rate on purpose. Promote items once reliably solved (no fixed schedule). A suite stuck near 0% or 100% says little. | M |
| E6 | B | Model-switch decision record: quality × cost × latency, per task type | W-17, W-20, W-21, W-22, X-05 | `references/eval-ci.md` §4 (new step 5) | On a model swap: same prompts, tools, graders; regression then capability suite; report per question type / failure mode, not just the aggregate; record cost and latency per run; decide ship / hold / tune. | S |
| E7 | B | Paired model comparison script | W-11, W-20, W-21 | new `scripts/compare_runs.py` + test + SKILL.md script row | Input: per-task, per-trial PASS/FAIL for model A and B. Output: paired bootstrap CI of the difference, overall and per category, plus mean cost and latency if present. Stdlib only. Codex builds it (R2). | M |
| E8 | B | Harness hygiene: real agent, clean environment per trial | W-10, W-12, W-18a/b | `references/eval-audit.md` §6 + SQL section | Audit items: the harness runs the production agent loop (same code, tools, prompts); each trial starts clean, with no scratch tables, cached results, memory notes or earlier outputs from prior runs. Matches Mode A failure mode M3 (reuse from an earlier run). | S |
| E9 | B | Re-grade stored baseline when the judge changes | X-06, W-24 | `references/eval-ci.md` §7 | Before comparing agent versions after a judge change, re-grade the old version's stored outputs with the new judge. Makes the book's same-pinned-judge rule [B09-009] operational. | S |
| E10 | B | Hill-climb discipline | X-01, X-07 (secondary) | `references/improve.md` §6 | One change per iteration; hold out a slice of the golden set that is not inspected during iteration; revert the change if the held-out score drops. | S |
| E11 | B | Test the clarifying step on vague questions | W-30 | `references/generate-synthetic-data.md` SQL section; `references/multi-turn-eval.md` | Add underspecified questions ("typical order value", "active users") whose expected behavior is to ask or state the definition; grade that step. Offline twin of Mode A check 1.1. | S |
| E12 | B | Keep one frequent pattern from dominating the set | W-08, W-27 | `references/eval-ci.md` §1 | Cap tasks per failure pattern (a couple each, not one per ticket); include anticipated failures. Mostly covered by [B09-020, B09-053]; one line. | XS |

Size: XS < 5 lines, S < 15 lines, M = a new subsection or script.

## Not adopted

| Item | Why not |
|---|---|
| Skipping reply wording, generalized (W-07) | For data agents the answer text carries the number; dimension 4 stays |
| Vendor judge-model reply in the X thread | Promotional and unverified |
| Online evals at high traffic (W-27) | Book ch9–10 already cover monitoring |
| Prompt audit on upgrade (W-23) | Already in eval-ci §4 via [B09-024] |
| Size guidance "~50 tasks", "20–100" (W-09, W-27) | Fits inside the book's 20-50 start / 100-200 mature range [B09-020, B09-011]; no change |

## Decisions for the owner

1. **Admit a non-book source at all?** Locked decision #3 lists Hamel's skills as the only input besides the book. This list would add the webinar and the X threads. Recommendation: yes, as a third, lower-ranked source.
2. **Citation and strength.** Recommendation: cite as `[W-nn]` / `[X-nn]`, cap at **should**, book wins conflicts and any conflict goes in `CONFLICTS.md`. P4 verifiers check W/X items against `.work/sources/goldcast-transcript.txt` the same way as book rules.
3. **Which items, and when.** Recommendation: all except E7 now (prose only, small). E7 is a new script; do it as part of P5 when Mode B dogfood needs model comparison. Apply after the Task 1 (P3 review) fixes and before P4, so the fidelity pass covers them.
