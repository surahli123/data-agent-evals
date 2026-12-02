# Description suggestions (P7 prep)

Proposals only. No SKILL.md was edited: `skills/` belongs to the P4 fix loop right now. Apply after P4 lands, then run the trigger sets in this folder to test before and after. Token counts are cl100k_base, measured 2026-12-01 with `/opt/homebrew/bin/python3` + tiktoken on the description text alone.

| Skill | Current description | Proposed | Whole SKILL.md now |
|---|---|---|---|
| data-agent-selfcheck | 169 | 166 | 3,965 (cap 4,000) |
| data-agent-evals | 176 | 161 | 3,630 |

Both proposals are no longer than the current text, so they do not push Mode A over its 4k cap.

## Mode A: data-agent-selfcheck

### A1. Write and export: decided, option (a)

Owner decision, 2026-12-01: keep option (a). The CSV encodes it and the proposed text below implements it.

The P7 brief says Mode A must not handle write or export requests. The current description says to use it "when the answer says a requested write or export is done", and check 2.5 verifies such writes by read-back. These conflict.

| Option | Effect | Rows affected |
|---|---|---|
| **(a) Chosen.** Keep the read-back trigger, but only after the agent itself ran the write. Exclude authoring, migrating or explaining write or export code. | Mode A never performs or plans a write; it only checks a claim that one is done. Check 2.5 stays reachable. | `sc-fire-12`, `sc-fire-13` stay `fire`; `sc-none-06..08` stay `no-fire` |
| (b) Drop writes and exports from the trigger entirely. | Simpler description; check 2.5's write clause can only run when Mode A is already active for a reported value. | Flip `sc-fire-12` to `no-fire`; `sc-fire-13` stays `fire` (it also reports a value) |


### A2. Load at the request, run before the answer

"Use right BEFORE you report a number" names the moment of running, not of loading. Hosts usually decide which skill to load when they read the request, and the body asks for Dimension 1 before the SQL is written. Saying "load it as soon as a task asks for a value from data" should raise fire recall without widening scope. It also helps tools such as skill-creator's `run_eval.py`, which only look at the first tool call.

### A3. Spend words on when, not how

"Binary checks in four dimensions (...) ending in a PASS/FAIL verdict. Pure Markdown, no scripts." describes the mechanism. The host only needs a short version of it. The words freed go to the boundaries below.

### A4. Sharper exclusions for the near-misses

- Prose editing "even prose with numbers" (`sc-none-04`, `sc-none-05`).
- "Numbers the user supplied" and estimates from given assumptions (`sc-none-12`, `sc-none-13`).
- SQL "you will not run" instead of "explaining SQL syntax", which also covers writing and tuning (`sc-none-02`, `sc-none-03`).
- "Measuring this check" as an offline task for Mode B (`sc-other-05`).

Open boundary, not in the CSV: a value computed from a CSV the user pasted into the chat. "Other data queries" may or may not cover it. Owner to decide; add a row once decided.

### Proposed text

```yaml
description: >
  Runtime self-check for data agents. Load it as soon as a task asks for a number,
  rate, table, chart value or conclusion you will get from data (SQL or other data
  queries: text-to-SQL, analytics, A/B readouts), and run it right before you report
  it; also when the query failed or never ran, and when you ran a requested write or
  export and say it is done. Binary PASS/FAIL checks on metric definition, tool calls,
  result sanity and answer faithfulness. Do NOT use for writing, explaining or tuning
  SQL you will not run; authoring code that writes, migrates or exports data; editing
  prose, even prose with numbers; or numbers the user supplied. For offline evaluation
  (trace sets, judges, eval CI, measuring this check), use data-agent-evals.
```

## Mode B: data-agent-evals

### B1. Plain-language entry

"Offline eval-harness builder" is the builder's term. Users say "why does our SQL bot keep getting it wrong", "is model Y better", "I don't trust the 95%". skill-creator notes that skills tend to under-trigger and advises a slightly pushy description. Add "measure, audit or improve how well a data agent answers, even without the word 'eval'" (`ev-fire-01`, `ev-fire-08`, `ev-fire-15`).

### B2. Fewer method names, more stages

Rogan-Gladen, transition heatmap and train/dev/test are precise but rarely typed by users. Keep the stage words (traces, failure taxonomy, judge, corrected pass rate, golden set, monitoring) and add one missing stage: "compare agent or model versions" (`ev-fire-07`, which `compare_runs.py` serves but the description never names).

### B3. Exclusions for the near-misses

- "Check one answer before it is reported" instead of "a runtime self-check before the agent reports a number". It matches how users ask (`ev-other-02`, `ev-other-07`).
- "Write, review or tune a SQL query": "review" covers "evaluate this SQL" (`ev-none-01`).
- "Software unit tests or generic CI" (`ev-none-04`, `ev-none-05`, `ev-none-13`).

### B4. Scope of non-data LLM apps: decided, data agents only

Owner decision, 2026-12-01: Mode B covers data agents only. `ev-none-08` (an LLM judge for a support chatbot's tone) stays `no-fire`. The proposed text keeps "for data agents" as the scope and adds no explicit "not for non-data LLM apps" exclusion, to save tokens. If `ev-none-08` fails in the runs, add that exclusion.

### Proposed text

```yaml
description: >
  Offline evals for data agents (analytics, BI, text-to-SQL). Use when the user wants
  to measure, audit or improve how well a data agent answers, even without the word
  "eval": find why it fails from traces (error analysis, open and axial coding, failure
  taxonomy), write code checks or a binary LLM judge, validate the judge (TPR/TNR on
  splits), report a bias-corrected pass rate with CI, compare agent or model versions,
  or set up a golden set, eval CI, monitoring or guardrails. Python3 stdlib scripts,
  CSV/JSONL in. Do NOT use to check one answer before it is reported (use
  data-agent-selfcheck), to write, review or tune a SQL query, or for software unit
  tests or generic CI.
```

## How to test a change

1. Before any tuning, split each CSV by id into a dev half and a held-out half, then freeze the split.
2. Run the current descriptions on both halves (README protocol) as the baseline.
3. Apply a proposal, run again, and report held-out fire recall, false-fire rate and sibling confusion next to the baseline. Keep a change only if it does not lower held-out results on any of the three.
