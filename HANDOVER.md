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
| P3 Codex review | **OPEN** | `reviews/2026-12-01-p3-codex.md`: FAIL, 23 findings (11 BLOCKER). #2, #6, #8, #11 are already fixed by the /code-review pass; re-check the rest |
| P4 fidelity | next | — |

Work files (gitignored, `.work/`): `extract/full_text.txt` (raw book text, never commit), `analyze/rules.tsv` (788 rules), `analyze/merged.json`, `analyze/hamel_map.json`, `modeA/derivation.md` (Mode A taxonomy from SMA_v3 and text-to-SQL categories), `ngram_file.py` plus `test_ngram_file.py` (verbatim gate, 19 tests), `revert-evidence.md`.

## Next actions

1. **Apply the Codex P3 review.** Skip #2/#6/#8/#11 after confirming they are fixed. Mode A prose (#1, #3, #4, #13, #14, #18 as it applies to Mode A) is Claude's to write. Scripts, references and tests (#5, #7, #9, #10, #12, #15–#17, #19–#23) go to Codex with a written spec. Re-verify everything, then re-run the R1 reviews for P3, or at least Codex on the changed files.
2. **P4 fidelity** (plan §3; R4 tools: pstack `interrogate` + `correct`):
   - One independent verifier per chapter and per reference file reads the raw `full_text.txt` span and returns PASS / DISTORTED / OVERREACH / NEAR-VERBATIM per rule, written to `FIDELITY.md`.
   - Sweep the ~30 strength-flagged lines.
   - Fix loop of at most 5 rounds.
   - A `correct`-style strength lint that fails on a past overstatement.
   - **Stop at G2** with the OVERREACH items for the owner.
3. Then P5 (seeded set ≥ 40, 20 dev / 20 held-out; SMA_v3 Mode B dogfood, read-only; R4 tools), P6 (Fable 5.2 + Codex adversarial), P7 (hosts; push only with OK).

## Commands

```bash
cd ~/Documents/projects/data-agent-evals/skills/data-agent-evals && python3 -I -B -m unittest discover -s tests
python3 -I .work/ngram_file.py .work/extract/full_text.txt skills          # must exit 0
python3 -I .work/test_ngram_file.py
python3 -I ~/.agents/skills/book-to-skill/tools/validate_skill.py skills/data-agent-selfcheck/SKILL.md
```

Last known results: 62 tests OK; overlap 0 across 43 files; Hamel ids 256/256; entry skills ~3.1k tokens each.

## Side work done this session (outside the repo)

- pstack skills installed to `~/.agents/skills` and symlinked into `~/.claude/skills`: interrogate, correct, principle-explain-the-number, benchmark-checklist, create-verification-skill, show-me-your-work, arena, maintain-verification-skill, swarm, principle-prove-it-works, figure-it-out, blast-radius. The `poteto-mode/references` folder is copied without its SKILL.md. No pstack hooks are installed.
- Merged pstack ideas into `~/.claude/skills/{handoff-codex,systematic-debugging,session-recall}/SKILL.md`. The originals are in `.work/pstack-merge/*/SKILL.orig.md`; these files are not git-tracked.

## Open items

- SMA_v3 had 134 uncommitted files when last checked. Re-check before P5 reads it (read-only).
- The `service_tier=fast` setting for Codex is NOT VERIFIED to take effect; the header does not show the tier.
