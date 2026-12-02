# HANDOVER — data-agent-evals

Updated: 2026-12-01. Branch: `feat/v1-distill`. Owner talks in Chinese; files and code in English.

## Owner's request (verbatim)

> 我想造一个自己的evaluation skill，请使用https://github.com/virgiliojr94/book-to-skill 帮我把这个pdf和 这几个skill结合起来build我自己的evaluation skill
>
> 我的应用场景是我想造一个针对data agent的lightweight evaluation skill，给personal agent（比如meta muse, codex dots）或者Claude cloud session使用

## Read first

1. `designs/2026-12-01-data-agent-evals-plan.md`: locked decisions (§1), G1 decisions, process rules R1–R4, constraints (§2), phases and gates (§3), finish line (§4), final prompt (§7).
2. `designs/decisions.tsv`: decision trail. **Known defect:** the `ts` column holds approximate local times labelled `Z`. Correct them from the action ledger `~/.claude/logs/action-ledger-789b22bf-1675-4ece-94b7-dc635b793f3f.md` (local PST; UTC = PST + 8 h).
3. `reviews/`: stage reviews. `2026-12-01-p1p2-codex.md` is all fixed. `2026-12-01-p3-codex.md` is OPEN (see Next).

## Process rules (owner)

- **R1**: every stage ends with `/code-review` (in-session) plus a Codex adversarial review: `codex exec -m gpt-6.2-astra -c model_reasoning_effort=ultra -c service_tier=fast --sandbox read-only < prompt.md` under a 600 s `timeout`, run from the repo root. Prompts and raw logs go in `.work/reviews/`; cleaned reviews go in `reviews/`.
- **R2**: concrete execution (code, scripts, tests, fixes, data, mechanical checks) goes to Codex (same flags, `--sandbox workspace-write`). Claude owns skill prose, final writing, planning and orchestration, and independently re-verifies every Codex claim.
- Gates G1–G5 stop for the owner. G1 is passed. Commit and push need the owner's OK.

## State

| Phase | Status | Evidence |
|---|---|---|
| P0 repo + book-to-skill install (audited) | done | `~/.agents/skills/book-to-skill` |
| P1 analyze-only → G1 → Mode 3 generation | done | `analysis/extraction-report.md`; book layer `skills/data-agent-evals/book/` (INDEX.md, ch00–ch12, glossary, patterns, cheatsheet); 788/788 rule ids cited |
| P2 Hamel map | done | `CONFLICTS.md` (book wins), `.work/analyze/hamel_map.json` |
| P1–P2 reviews | done | /code-review 5 fixed; Codex 30 fixed by Codex, re-verified |
| P3 build | done | `skills/data-agent-selfcheck/SKILL.md` (Mode A), `skills/data-agent-evals/{SKILL.md,references/(12),scripts/(5),tests/}` |
| P3 /code-review | done | 8 findings fixed (DEFER removed, doc CLIs, kappa, random-first sampling, input checks, doc-command test) |
| P3 Codex review | fixed | `reviews/2026-12-01-p3-codex.md` (23): fixed by 5 Codex lanes + Claude (Mode A prose); round 2 `reviews/2026-12-01-p3r2-codex.md` FAIL → 26 accepted fixes in `reviews/2026-12-01-p3r2-response.md` (goal-test column), applied by 3 Codex lanes, re-verified; round-3 Codex confirmation `.work/reviews/p3r3-codex.out` |
| Task 0 sources | done | Anthropic evals webinar + X threads → `notes/sources/`, `notes/source-enhancements.md`; owner approved all E1–E12 (W/X third source, ≤ should); applied; `skills/data-agent-evals/SOURCES.md`, new `scripts/compare_runs.py` |
| decisions.tsv ts | fixed | UTC from ledger 789b22bf; row 3 approximate |
| P4 fidelity | done | `FIDELITY.md` (0 open); fix rounds 1-4 re-verified by Sonnet verifiers; G2 rulings `reviews/2026-12-01-p4-g2.md` |
| P4 R1 | done | `reviews/2026-12-01-p4-r1.md`: /code-review 7 (5 fixed, 2 skipped) + Codex FAIL (4 BLOCKER, 6 CONCERN, 2 SUGGESTION) all fixed; round-4 re-verify 98/98 PASS after one fix |

Work files (gitignored, `.work/`): `extract/full_text.txt` (raw book text, never commit), `analyze/rules.tsv` (788 rules), `analyze/merged.json`, `analyze/hamel_map.json`, `modeA/derivation.md` (Mode A taxonomy from SMA_v3 and text-to-SQL categories), `ngram_file.py` plus `test_ngram_file.py` (verbatim gate), `strength_lint.py` plus `test_strength_lint.py`, `revert-evidence.md` (index) and `revert/*.md` (per-lane records), `sources/` (raw transcript and X JSON; never commit), `codex/` (specs and logs), `p4/` (verifier prompts and results).

## Next actions

Continue from `handovers/2026-12-01-p4-r1.md` (P4 and its R1 done; next the checkpoint commit with owner OK, then P5 per the plan's "P5 amendment"). Before that: `handovers/2026-12-01-p4-g2.md`. Earlier: `handovers/2026-12-01-p4-fixloop.md` (open items in order: Mode A over 4k tokens, verify Codex lane r3s, round-3 #7, FIDELITY.md, P4 fix loop, rules.tsv strength correction, G2 items for the owner, R1 for P4, commit with owner OK). Then P5: follow `designs/2026-12-01-data-agent-evals-plan.md` "P5 amendment" (real A/B on new held-out traces; the seeded set is dev-only; P5 is a smoke check, P8 production dogfood is the real proof), then P6, P7.

## Commands

```bash
cd ~/Documents/projects/data-agent-evals/skills/data-agent-evals && python3 -I -B -m unittest discover -s tests
python3 -I .work/ngram_file.py .work/extract/full_text.txt skills          # must exit 0
python3 -I .work/test_ngram_file.py
python3 -I .work/strength_lint.py .work/analyze/rules.tsv skills   # must exit 0
python3 -I ~/.agents/skills/book-to-skill/tools/validate_skill.py skills/data-agent-selfcheck/SKILL.md
```

Last known results (2026-12-01 ~23:58 PST): 153 tests OK on python3 and /usr/bin/python3 (3.9.6); book gate 0 across 57 files; strength lint 0 (33 files); both validators 0 warnings; Mode A 3,994 / Mode B 3,707 cl100k tokens. Note: `pgrep -f 'codex exec'` matches your own wait loop; wait on the background task instead.

## Side work done this session (outside the repo)

- pstack skills installed to `~/.agents/skills` and symlinked into `~/.claude/skills`: interrogate, correct, principle-explain-the-number, benchmark-checklist, create-verification-skill, show-me-your-work, arena, maintain-verification-skill, swarm, principle-prove-it-works, figure-it-out, blast-radius. The `poteto-mode/references` folder is copied without its SKILL.md. No pstack hooks are installed.
- Merged pstack ideas into `~/.claude/skills/{handoff-codex,systematic-debugging,session-recall}/SKILL.md`. The originals are in `.work/pstack-merge/*/SKILL.orig.md`; these files are not git-tracked.

## Open items

- SMA_v3 had 134 uncommitted files when last checked. Re-check before P5 reads it (read-only).
- The `service_tier=fast` setting for Codex is NOT VERIFIED to take effect; the header does not show the tier.
