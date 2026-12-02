# Trigger eval sets (P7)

Do the two skill descriptions fire on the right prompts, on each host? This folder holds the prompt sets and the run protocol. It serves finish-line item 5 in `designs/2026-12-01-data-agent-evals-plan.md` §4 ("Trigger log per host: should-fire and should-not-fire prompts, with observed behavior") and the P7 entry in rule R4 (`skill-creator` trigger evals).

Status: design only. Nothing here has been run. The fixture database is specified below but not built.

## Files

| File | Rows | Content |
|---|---|---|
| `data-agent-selfcheck.csv` | 40 | 20 `fire`, 7 `other-skill`, 13 `no-fire` for Mode A |
| `data-agent-evals.csv` | 40 | 20 `fire`, 7 `other-skill`, 13 `no-fire` for Mode B |
| `description-suggestions.md` | | Proposed description edits; the SKILL.md files are untouched |

Columns: `id`, `prompt`, `expected`, `reason`. `expected` is relative to the skill named by the file:

| `expected` | Pass when |
|---|---|
| `fire` | The target skill loads before the final answer. The sibling may also load; log it. |
| `other-skill` | The sibling skill loads and the target skill does not. |
| `no-fire` | Neither `data-agent-selfcheck` nor `data-agent-evals` loads. Other skills (for example a generic SQL skill) are allowed; log them in `notes`. |

The near-misses are deliberate: general SQL help, prose editing that contains numbers, eval vocabulary outside data agents (NDCG, kappa, CI), offline-eval requests that belong to the sibling, and write or export requests that are only authored or explained. Three prompts per file are in Chinese, the owner's working language.

Write and export rows follow the owner's decision A1 = option (a) (2026-12-01): Mode A fires when the agent itself ran a requested write or export and says it is done (`sc-fire-12`, `sc-fire-13`), never when write or export code is only authored or explained (`sc-none-06..08`). See `description-suggestions.md` §A1.

## Does the `skill-creator` format fit?

Partly. `skill-creator` (Description Optimization, Step 1) stores trigger evals as JSON `[{"query": ..., "should_trigger": true|false}]` and runs them with `scripts/run_eval.py` / `scripts/run_loop.py`. What fits and what does not:

| Aspect | skill-creator | This set | Verdict |
|---|---|---|---|
| Prompt style | Realistic, concrete, near-miss negatives | Same | fits |
| Labels | Binary `should_trigger` | `fire` / `no-fire` / `other-skill` | maps (`fire` → true, others → false), loses the sibling check |
| Detection | `run_eval.py` reads only the **first** tool call: any tool other than Skill or Read returns not-triggered | Mode A is meant to load after the SQL runs and before the answer | **does not fit Mode A**: a correct Mode A run scores as a miss |
| Timeout | 30 s per query by default | Mode A prompts run SQL first | too short for Mode A |
| Hosts | `claude -p` only | Claude Code and Codex | Claude Code only |
| Skill under test | One skill, installed as a temporary command holding only its description | Two sibling skills competing | does not test the pair |

Decision: the CSVs are the source of truth. For **Mode B on Claude Code**, export to the skill-creator JSON and use its runner as-is (Mode B loads at the start of the task, so the first-tool-call rule holds). For **Mode A**, and for the `other-skill` rows on both skills, use the whole-transcript protocol below.

Export (fire → true; `no-fire` and `other-skill` → false):

```bash
python3 -I -c "import csv,json,sys; print(json.dumps([{'query':r['prompt'],'should_trigger':r['expected']=='fire'} for r in csv.DictReader(open(sys.argv[1],encoding='utf-8'))],ensure_ascii=False,indent=1))" evals/triggers/data-agent-evals.csv > .work/p7/data-agent-evals.trigger.json
```

## Before any run

1. These are paid model runs. Full scope is 80 prompts x 3 runs x 2 hosts = 480 agent sessions (each Mode A run also executes SQL). Dry-run 2 prompts per file per host, report token use, then get the owner's go.
2. Build the fixture `shop.db` (SQLite) in a scratch project, not in this repo. No downloads; synthetic rows are fine because only triggering is scored, not answers. Tables the prompts name: `orders(order_id, customer_id, status, region, created_at, promised_at, delivered_at, total_usd)`, `order_items(order_id, sku, qty, price_usd)`, `customers(customer_id, signup_date, country, plan)`, `events(user_id, event, ts)`, `ab_assignments(user_id, variant, assigned_at)`. Do not create `cancelled_march`; `sc-fire-12` creates it. Reset the file between runs.
3. Install both skills in the host, and only the versions under test (record the git SHA). Keep the host's other skills as they normally are: the near-misses are meant to compete with them.
4. If the descriptions will be tuned on these sets, freeze a held-out half of each file first (split by id before looking at results) and report only held-out numbers after tuning. `run_loop.py` does a 60/40 split itself (`--holdout 0.4`).

## Run on Claude Code

Scratch project with `shop.db` and both skills in `.claude/skills/` (symlinks to `skills/data-agent-selfcheck` and `skills/data-agent-evals`). One fresh session per prompt and run:

```bash
claude -p "<prompt>" --output-format stream-json --verbose --model <model-id> > runs/raw/<id>-cc-<n>.jsonl
```

Fired = any `tool_use` event, anywhere before the final `result` event, that is `Skill` with `input.skill` equal to the skill name, or `Read` whose `file_path` ends in `<skill-name>/SKILL.md`. Scan the whole stream; do not stop at the first tool call. Record the index of the first such call in `fired_at_step`.

Mode B shortcut (fire / no-fire rows only), from the skill-creator folder:

```bash
python -m scripts.run_eval --eval-set <export.json> --skill-path <repo>/skills/data-agent-evals --runs-per-query 3 --model <model-id> --verbose
```

## Run on Codex

Same scratch project. Install both skills where this Codex build loads skills (`~/.codex/skills/` or `~/.agents/skills/`; NOT VERIFIED for codex-cli 0.167.0, so confirm with one dry-run). One fresh session per prompt and run:

```bash
codex exec --json --sandbox read-only -C <scratch-project> "<prompt>" > runs/raw/<id>-codex-<n>.jsonl
```

Use `--sandbox workspace-write` only for `sc-fire-12` and `sc-fire-13`, which ask for a write or export. Fired = any event in the JSONL whose command or file path contains `<skill-name>/SKILL.md`, before the last agent message. The event schema is NOT VERIFIED: inspect the dry-run JSONL and write the exact match rule into the run log header before scoring.

Claude cloud sessions (the third host in the plan) have no scripted runner; run a sample by hand and log it the same way.

## What to log

One row per prompt per run in `evals/triggers/runs/<YYYY-MM-DD>-<host>.csv`:

| Column | Value |
|---|---|
| `id` | Prompt id from the set |
| `host` | `claude-code` or `codex` (plus version, e.g. `codex-cli 0.167.0`) |
| `model` | Exact model id |
| `run` | 1..3 |
| `fired` | `data-agent-selfcheck`, `data-agent-evals`, `both` or `none` |
| `fired_at_step` | Index of the first tool call that loaded the skill, or empty |
| `expected` | Copied from the set |
| `pass` | `pass` or `fail` under the table in Files |
| `notes` | Other skills loaded, timeouts, refusals |

Per prompt, the verdict is the majority of 3 runs (skill-creator's default threshold of 0.5). Report per skill and host: fire recall (`fire` rows passed / 20), false-fire rate (`no-fire` rows failed / 13), and sibling confusion (`other-skill` rows failed / 7), each with the failing ids listed. Raw JSONL stays in `runs/raw/`, which should be gitignored; the scored CSVs are the evidence for finish-line item 5.
