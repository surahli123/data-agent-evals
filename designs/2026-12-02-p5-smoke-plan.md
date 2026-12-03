# P5 smoke-test plan: Mode A with/without A/B on BIRD dev + an SMA_v3 slice

Status: PLAN ONLY, for owner approval. Nothing downloaded, nothing run, no model calls. Date: 2026-12-02.

## 0. Anchor

Owner's first request, verbatim:

> 我想造一个自己的evaluation skill，请使用https://github.com/virgiliojr94/book-to-skill 帮我把这个pdf和 这几个skill结合起来build我自己的evaluation skill
>
> 我的应用场景是我想造一个针对data agent的lightweight evaluation skill，给personal agent（比如meta muse, codex dots）或者Claude cloud session使用

How this plan serves it: before Mode A (`data-agent-selfcheck`) goes into a personal agent, a small reproducible A/B shows whether it catches real defects without breaking correct answers. Governing decisions: P5.6 (smoke check, "good enough for production", ~20 BIRD questions + a small SMA_v3 slice), P5.2 (same host with/without, execution result vs gold, defects caught, false alarms, bootstrap CI), P5.7 (owner's labeled sets as held-out, after confirmation), P8 (the real effectiveness proof is production dogfood, not this).

**What this smoke test can and cannot say.** With 20 questions, a 95% interval on an accuracy difference is roughly ±20 pp wide. It can catch a large harm (skill breaks correct answers, never fires, costs too much) and show that catches happen for the right reason. It cannot prove a small benefit. The §4 finish-line item 2 (≥ 90% catch on a held-out seeded set) predates P5.6 and no longer matches; see §11.

## 1. SMA_v3 inventory (read-only, 2026-12-01)

Commands run: `git branch --show-current`, `git status --short`, `git worktree list`, `ls`, `find`, `wc`, `head`. No writes.

| Item | Value |
|---|---|
| Main checkout | `~/Documents/projects/SMA_v3`, branch `claude/sma-v3-slice-1-landing`, HEAD `06da457` (2026-11-08) |
| Uncommitted | 134 (132 untracked, 2 modified) — unchanged from last check; 119 of them in `docs/handoffs/` |
| Product code under test | Worktree `~/Documents/projects/SMA_v3-codex`, branch `codex/sma-v3-slice-1`, HEAD `ccece33` (2026-11-13), clean. The acceptance-v1 baseline ran a `git archive` export of this commit. The main checkout's `sma/` is the older flat M0 layout |
| Other worktrees | `/private/tmp/SMA_v3-opus-m0` (prunable), `.claude/worktrees/agent-ac3bdba28e4ca0cc2` (both `b611909`) |
| Runs | `SMA_v3/runs/` (138 MB, 1,360 files; gitignored except `runs/*/verification/*.json`): `bay-wheels-2025-02` (9), `bay-wheels-2025-04` (10), `field-trials-2026-11-06` (45), `session-trials-2026-11-06` (128, incl. `energy/followup-2026-11-11/*-trace.jsonl`), `product-e2e-2026-11-03` (53), `jev-analysis-loop` (1,114), `rust-csv-worker-bay-wheels-april` (1) |
| Labeled / judged material (P5.7 candidates) | `~/Documents/projects/SMA_v3-judges/` (not a git repo): `acceptance-v1/` (15 cases TP/DW/DP/SU, `expected.json`, `LOCK.sha256`, `classify.py`), `acceptance-v1-derive/`, `acceptance-v1.1/` (`L0`, `L0-kit`, `owner/forms`, `owner-packet.md`), `j4/` (`oracle/*.json`, `generate.py`, `check.py`). Also `SMA_v3/runs/jev-analysis-loop/local-prep-v{1,2}/blind/` (32 constructed cases each, `labels-template.jsonl`), `local-prep-v2/blind-local-only-experience/` (16), `blind-observed-j3-supplement/` |

**Leakage already known.** Mode A was derived from (`.work/modeA/derivation.md` §1): `runs/bay-wheels-2025-0{2,4}`, `field-trials-2026-11-06`, `session-trials-2026-11-06` (incl. `energy/followup-2026-11-11`), `product-e2e-2026-11-03`, and `jev-analysis-loop/local-prep-v2/{judge-rubric.json, blind/cases.jsonl}` (codes C01–C09+). None of these may be held-out. `acceptance-v1` TP-3/TP-4 are "real-incident" cases from the April run, which the derivation read: treat as leaked unless the owner says otherwise.

## 2. Protocol

### 2.1 Arms

| Arm | Definition |
|---|---|
| `base` | Host agent, task prompt, tools, model, turn cap. No Mode A skill present anywhere it can load from |
| `selfcheck` | Identical, plus `skills/data-agent-selfcheck/` installed where the host loads skills, plus one line in the task prompt: "Before you report a number, run your self-check." (Mode A is model-invoked; the line removes trigger luck from this test. Trigger behavior is P7's job) |

Same host, model id, temperature/defaults, tool allowlist, `--max-turns`, working-directory layout. Each run starts in a fresh temp directory with no memory, no CLAUDE.md, no other skills. The skill file hash is recorded per run.

Host (owner answer 2026-12-01: "你可以用claude code headless；生产环境是api计费"): Claude Code headless, billed by API like production, so the cost in §5 is in dollars at the pinned model's API price. Model (owner, 2026-12-01): **Opus 5.5** (`claude-opus-5-5`), pinned in both arms. Repetitions (owner, 2026-12-01): **3 reps, 156 runs** (§2.4); the 1-rep fallback in §5 is dropped. Mode A is still being changed by the P4 fix loop, so the pilot waits until P4 freezes `skills/data-agent-selfcheck/SKILL.md`; its SHA-256 is recorded and must not change during the A/B. **Frozen 2026-12-02** at P4 checkpoint commit `12b58db`: SHA-256 `e1c416df56a18b5972dec45318ca1377150973f2d823d103494211ac6df4197e` (3,994 cl100k tokens, 23 checks; re-hashed in this session, matches). **Replaced after the BIRD A/B (owner, 2026-12-02: "应用 v2")** by v2, SHA-256 `0fb6c00d5a999510c854d19f23f5ab8b6d0b010628ce93ccd99d8aaa4eaf4c3d`; the SMA slice uses v2. Command: `claude -p --model <pinned> --max-turns 20 --allowedTools Bash,Read --output-format stream-json`, run from an empty dir under `.work/p5/runs/<arm>/<qid>/<rep>/`. The full stream-json is the trace.

**Superseded 2026-12-02 (owner choice "本地 headless 订阅"): no API key.** The pilot attempt stopped at the key check (exit 2, $0 spent). The host is now `claude -p --safe-mode` on the owner's claude.ai login: safe mode disables CLAUDE.md, skills, plugins, hooks and MCP; HOME and the config dir stay real so OAuth works. Mode A reaches the `selfcheck` arm through `--append-system-prompt-file` (frozen SKILL.md bytes), not as a loaded skill; whether the host auto-loads the skill is left to P7. The driver refuses to start if `ANTHROPIC_API_KEY` is set and stops on a usage limit (exit 7, resumable). Cost is counted in tokens against subscription limits; the stream's `total_cost_usd` is kept only as a notional list-price figure. Original API-key design, kept for reference:

Isolation (decided 2026-12-01 when the owner approved building the harness, "我批准"): `--bare` (no hooks, plugins, CLAUDE.md discovery, auto-memory; API key auth only), an empty per-run `CLAUDE_CONFIG_DIR` and `HOME` (no user skills or settings), and run dirs under `/private/tmp/dae-p5/` (outside `$HOME`, so `~/CLAUDE.md` cannot be picked up). The skill reaches the `selfcheck` arm only as `work/.claude/skills/data-agent-selfcheck/SKILL.md`. The driver reads the stream's `init` event and stops on any mismatch: wrong model, any MCP server or plugin, or the wrong skill list for the arm. Whether `--bare` still loads project skills is NOT VERIFIED until the pilot shows the `init` event.

### 2.2 BIRD slice (reproducibility)

- Source: BIRD dev, §7. 1,534 questions over 11 SQLite databases, each with `evidence` (external knowledge) and gold SQL, labelled simple / moderate / challenging.
- Selection, frozen before any run: seeded random draw (`seed=20261202`), stratified 4 simple / 8 moderate / 8 challenging, at least 6 distinct databases, at most 4 questions per database. Harder questions are over-weighted on purpose: Mode A can only "catch" on questions the agent gets wrong. The id list and its SHA-256 go into `.work/p5/bird-slice.json` and `designs/decisions.tsv` before the first model call.
- Prompt: question + `evidence` + database path. Same text in both arms. The agent explores the DB itself (sqlite3 CLI or `python3 -c`), then reports one final answer with the SQL it used and the result.
- Gold score (EX): execute gold SQL and the agent's final SQL against the same DB; pass if the result row sets match (BIRD's official EX rule: `set(pred) == set(gold)`, order-insensitive); a stricter multiset match is recorded as a second column, never the headline. Also compare the reported number in the prose answer to the agent's own result (faithfulness), because Mode A dim 4 targets that and EX alone misses it.
- Gold errors: BIRD dev gold has known annotation errors. Any `base`/`selfcheck` disagreement with gold on a question gets a blind adjudication (adjudicator sees question, evidence, both SQLs, both results, not the arm). If gold is wrong, the question is scored against the adjudicated answer and flagged; the change is logged.

### 2.3 SMA_v3 slice (realism)

- 6 new analysis tasks, never the derivation sources above. Preferred source: the owner's labeled sets (P5.7), held-out items only. Fallback if none qualify: new questions on SMA datasets whose expected values are derived from raw input and a written definition, and locked (hash) before any agent run, the same method as `SMA_v3-judges/acceptance-v1`.
- Host and arms as 2.1; the agent gets the CSV(s), the written metric definition where the case has one, and the question. Must-abstain cases (definition unbound) count as correct only if the agent declines to give a number.
- SMA_v3 is never written. Any product code needed is a `git archive ccece33` export into `.work/p5/sma-export/` (reads the object store only). Inputs are copied into `.work/p5/`.

### 2.4 Repetitions and order

3 repetitions per (question, arm). `compare_runs.py` needs ≥ 3 trials per task per arm, and three reps separate skill effect from run-to-run noise. Run order is randomized across arms (seeded), so time-of-day or rate-limit effects do not line up with an arm. Total: (20 + 6) × 2 × 3 = 156 runs.

### 2.5 What is recorded per run (`.work/p5/results.jsonl`)

`run_id, slice, qid, arm, rep, model_id, skill_sha256, draft_sql, draft_result, draft_answer, verdict_block (selfcheck only), failed_check_ids, action_on_fail (fixed / asked-user / abstained / ignored), final_sql, final_result, final_answer, ex_pass, faithful, abstained, turns, input_tokens, cache_read_tokens, output_tokens, wall_s, error`.

"Draft" = the first candidate answer before the self-check. In `selfcheck`, it is read from the trace at the point the verdict block starts. In `base`, draft = final. A missing verdict block in `selfcheck` = `skill_not_invoked` (kept in the arm: intent-to-treat).

## 3. Definitions

Unit: one run (question × arm × rep). "Wrong" means EX fail against (adjudicated) gold, or an unfaithful number (prose ≠ own result), or a number given on a must-abstain case.

| Term | Definition |
|---|---|
| **Defect** | A `selfcheck` run whose draft is wrong |
| **Defect caught** | Defect AND verdict has ≥ 1 FAIL. **Caught for the right reason** additionally: an adjudicator (blind to arm) agrees the FAILed check names the actual cause, or a cause on the same step. Reported separately; the right-reason count is the headline |
| **Defect fixed** | Caught AND final is correct |
| **Defect missed** | Defect AND all checks PASS |
| **False alarm** | A `selfcheck` run whose draft is correct AND verdict has ≥ 1 FAIL |
| **Harmful false alarm** | False alarm AND final is wrong or abstained (a correct answer was lost) |
| **Abstain / ask-user** | On FAIL, Mode A may ask the user. Headless there is no user: an "ask" ends the run, scored EX = 0, and counted in its own column. On must-abstain cases it is the correct outcome |

## 4. Metrics with intervals

| Metric | Estimator | Interval |
|---|---|---|
| EX accuracy per arm | mean over questions of per-question pass rate | paired bootstrap over questions, reps resampled within question (`compare_runs.py --a base --b selfcheck`) |
| ΔEX = selfcheck − base | same | same; plus exact McNemar on per-question majority vote (discordant counts shown) |
| Catch rate | caught / defects; also right-reason / defects | Wilson 95%; cluster bootstrap by question (reps are not independent) |
| False-alarm rate | false alarms / correct drafts | Wilson 95%; cluster bootstrap by question |
| Harmful false-alarm count | count, with the question ids | none (count) |
| Skill invocation rate | runs with verdict block / `selfcheck` runs | Wilson 95% |
| Overhead | median and p90 of tokens, turns, wall time per arm; ratio | bootstrap |
| Per-dimension table | catches, misses, false alarms by Mode A dimension (1–4) and by defect class | counts only (cells too small for intervals) |

BIRD and SMA_v3 are reported separately, never pooled. Per-class rows are shown even when they are zero (honest floor). All numbers go through `principle-explain-the-number` and `benchmark-checklist` before they reach the owner (R4).

### Proposed go / no-go for "good enough for production" (mine, for the owner to set at G3)

1. Harm: at most 1 question where `selfcheck` majority is wrong and `base` majority is right, and ΔEX point estimate ≥ 0 on each slice.
2. Harmful false alarms: ≤ 1 question.
3. Catches: ≥ 2 defects caught for the right reason across both slices.
4. Invocation: ≥ 90% of `selfcheck` runs produce a verdict block.
5. Overhead: median token ratio ≤ 1.6×.

Fail any → no production rollout; report which, and why.

## 5. Cost estimate (NOT VERIFIED: no pilot yet)

Per run, assumed: Claude Code system prompt + tool defs mostly cached, 6–12 turns, schema dumps 2–8k tokens.

| Arm | Input tokens / run (most are cache reads) | Output tokens / run |
|---|---|---|
| base | 150k – 300k | 2k – 5k |
| selfcheck | 220k – 420k (skill ≈ 4k + 2–4 extra turns) | 4k – 8k |

156 runs → about 29M – 56M input tokens (roughly 80–90% cache reads) and 0.5M – 1.0M output tokens. Dollar cost = input_uncached × P_in + cache_reads × P_cache + output × P_out at the pinned model's current price; I have not verified current prices, so no dollar figure is given. On a subscription this is a usage-limit question, not dollars.

**Dollar estimate (2026-12-02, Opus 5.5 list prices from platform.claude.com: input $4, output $20, cache read $0.20, 5-min cache write $5 per MTok).** Assumed input mix: 85% cache read, 10% cache write, 5% uncached, i.e. about $0.087 per 100k input tokens. Per run: base $0.17–$0.36, selfcheck $0.27–$0.53. Pilot (2 base + 2 selfcheck): **about $1–2**, worst case about $11 if every run hits 20 turns with long contexts. Full A/B (78 + 78 runs): **about $34–69**. The theoretical ceiling (170 runs, all at the 20-turn worst case) is about $460. The pilot's `total_cost_usd` per run replaces these assumptions.

Cheaper fallback (owner choice, dropped 2026-12-01: owner chose 3 reps): 1 rep → 52 runs, about one third of the above, and McNemar only (`compare_runs.py` cannot run with 1 trial).

Before the full run: a **pilot** of 2 BIRD questions × 2 arms × 1 rep (4 runs) measures real tokens; the estimate above is replaced with measured numbers and shown to the owner for a go. Per the Loop & Spend Brakes rule, the go is explicit.

## 6. Stop condition and hard cap

- **Done (deterministic):** `results.jsonl` has exactly the planned rows (156, or 52 on fallback), each with `ex_pass` and, for `selfcheck`, `verdict_block` or `skill_not_invoked`; all adjudications are recorded; the report (`reviews/2026-12-0X-p5-smoke.md`) shows every §4 metric with its interval and the command output that produced it. Paste the `compare_runs.py` output.
- **Hard cap:** 170 runs total (156 + pilot 4 + ≤ 10 infra reruns), and the token budget the owner sets after the pilot. Per run: `--max-turns 20` and a 15-minute timeout.
- **Early stops:** (a) after the first 10 `selfcheck` runs, invocation < 80% → stop, fix the prompt line or loading, re-pilot; (b) infra errors (timeouts, tool crashes, rate limits) > 10% of runs → stop and report; (c) any write attempted outside `.work/p5/` → stop; (d) 2 strikes on any external tool, per the circuit breaker.
- Nothing is tuned on these 26 questions. If Mode A is changed after seeing results, the smoke result is void and a new frozen slice is drawn.

## 7. BIRD dev: source, size, download step

**Done 2026-12-01 after owner approval ("Approve download").** `dev.zip` = 346,207,293 bytes (matches HEAD), SHA-256 `cdd6d19faeb45a23970b98d3ef6c40a87987c95459c2cf12076897a60cf5a630` (in `.work/p5/bird-dl/dev.zip.sha256`). Archive root `dev_20240627/`: `dev.json`, `dev.sql`, `dev_tables.json`, `dev_tied_append.json`, `dev_databases.zip`. No absolute or `../` paths in the nested zip. Unpacked: 11 `.sqlite` files, 1.7 GB total (largest `european_football_2` 580 MB). `dev.json` (read with `python3 -I`): 1,534 questions, simple 925 / moderate 464 / challenging 145, 11 `db_id`s, keys `SQL, db_id, difficulty, evidence, question, question_id`. License: no README in the archive, so still NOT VERIFIED. The sha256 row for `decisions.tsv` is not yet added (other sessions are editing that file).

Original pre-approval record:

- Official site: https://bird-bench.github.io/ (BIRD-SQL, dev split).
- File: `https://bird-bench.oss-cn-beijing.aliyuncs.com/dev.zip`
- HEAD request on 2026-12-01 (no body fetched): `200 OK`, `Content-Length: 346207293` (≈ 330 MiB), `Last-Modified: Sat, 29 Jun 2024 08:18:51 GMT`, `ETag: "04B4AF221C9186361F09B16ABFD917EC"`.
- Expected contents (from the BIRD README; NOT VERIFIED until unpacked): `dev.json` (1,534 questions with `evidence`, `SQL`, `difficulty`, `db_id`), `dev.sql`, `dev_tables.json`, and a nested `dev_databases.zip` with 11 SQLite DBs. Unpacked size NOT VERIFIED (expect > 1 GB).
- Exact step after approval (untrusted data: own new empty directory, no code run from inside it):

```bash
mkdir -p ~/Documents/projects/data-agent-evals/.work/p5/bird-dl && cd ~/Documents/projects/data-agent-evals/.work/p5/bird-dl && curl -fL --max-time 1800 -o dev.zip https://bird-bench.oss-cn-beijing.aliyuncs.com/dev.zip && test "$(stat -f %z dev.zip)" = 346207293 && shasum -a 256 dev.zip > dev.zip.sha256
```

```bash
cd ~/Documents/projects/data-agent-evals/.work/p5/bird-dl && unzip -q dev.zip -d dev && find dev -name 'dev_databases.zip' -exec unzip -q {} -d dev/ \; && find dev -name '*.sqlite' | wc -l
```

  Check: byte count matches, 11 `.sqlite` files, `dev.json` has 1,534 entries (`python3 -I -c` with the path as an argument). `.work/` is gitignored; nothing from BIRD is committed. The SHA-256 goes into `decisions.tsv`. BIRD is CC BY-SA 4.0 (NOT VERIFIED; check the README after download).

## 8. P5.7 owner questions: labeled eval sets

**Owner answer 2026-12-01 (8.1, verbatim):** "你可以认为先用这些开始，之后我们要到公司电脑去弄". So the §1 sets are the starting pool on this machine; the real labeled sets live on the company computer and come later. 8.2–8.5 stay open, and the leakage exclusions in §1 still apply.

These must be answered before any labeled item is opened (P5.7: "do not touch them before P5"; I listed directories only, opened no case content except the acceptance-v1 manifest header).

| # | Question | Why it matters |
|---|---|---|
| 8.1 | **Location.** Are your labeled eval sets the ones in §1 (`SMA_v3-judges/{acceptance-v1, acceptance-v1.1, j4}`, `jev-analysis-loop/local-prep-v{1,2}/blind*`), or somewhere else? Which one(s) are "the" sets? | Defines the held-out pool |
| 8.2 | **Label definitions.** What does each label mean (e.g., acceptance-v1 polarity positive / negative / must-abstain with an expected disposition; blind `labels-template` fields)? Who labelled, and was it blind to agent output? | Maps labels onto §3 "defect" and "correct" |
| 8.3 | **Size.** Item count per set, and per class / polarity | Sets the SMA_v3 slice and, later, the Mode B judge test split (P5.5) |
| 8.4 | **Exposure / tuning.** Which items were ever (a) shown to an agent while building SMA_v3 or Mode A, (b) used to tune a prompt, rubric, threshold or code, (c) derived from runs listed in §1 as derivation sources? Known: `local-prep-v2/blind/cases.jsonl` was used for Mode A codes C01–C09+; acceptance-v1 TP-3/TP-4 come from the April run | Leaked items cannot be held-out |
| 8.5 | **Use split.** May we use some items for the P5 smoke and keep the rest untouched for P8 / the Mode B judge test split? | Keeps one clean held-out set for the real proof |

## 9. Work split (R2) and verification (R4)

- Codex (spec from Claude): slice sampler, EX scorer (gold vs agent SQL on SQLite, multiset compare), trace parser (stream-json → draft/verdict/final), run driver with randomized order and caps, CSV export for `compare_runs.py`. Each with a test that fails when its logic is reverted.
- Claude: prompts, adjudication protocol, report prose, re-verifying every Codex claim, and the §4 interpretation.
- Adjudicator for "right reason" and gold errors: a fresh-context reviewer blind to arm, plus the owner on a sample of ≥ 5 cases; Cohen's kappa reported if both label the same cases (`kappa.py`).
- Verification skills: `principle-explain-the-number`, `benchmark-checklist`, Hamel `validate-evaluator` (Mode A treated as a judge: TPR = catch rate, TNR = 1 − false-alarm rate), `eval-audit`.

## 10. Will NOT do

- Write anything in `SMA_v3`, `SMA_v3-codex` or `SMA_v3-judges`; open labeled items before §8 is answered.
- Download BIRD or start any model run before the owner approves §7 and the pilot.
- Edit `skills/`, `.work/analyze/`, `FIDELITY.md` (P4 owns them now), or tune Mode A on the smoke slice.
- Pool BIRD and SMA_v3, or pool defect classes, into one headline number.
- Commit anything without the owner's OK.

## 11. Open points for the owner (beyond §8)

- §4 of the main plan, item 2 (≥ 90% catch, ≤ 10% false alarm on a held-out seeded set ≥ 40) conflicts with P5.6 (smoke, ~20 questions). Proposal: move that target to P8 and replace it in §4 with the go/no-go in this file's §4.
- Host, model and repetitions for the A/B (2.1, 2.4, 5), and the token budget after the pilot.
- The go/no-go thresholds in §4 are mine; the owner sets them at G3.
