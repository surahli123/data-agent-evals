# Deploying data-agent-evals on a company computer

This guide is for the owner and for the agent on the company computer. It says what this repo contains, how to find out what the company setup allows, and what to install in each case. Read it top to bottom before you install anything.

## Rules that always apply

1. **Company data stays inside the company.** Never commit, push or paste company questions, answers, values, metric names, SQL, table or system names, or error messages into this repo. **This repo is public.** Only counts come back, in the forms given in section 8.
2. **Follow company policy first.** Check whether the work machine may download from a public GitHub repo. If policy forbids it or you are unsure, do not download there. The owner fetches the files on a personal machine and carries them in (section 4), but only if policy allows outside files on the work machine. If it does not, stop.
3. **Install, do not edit.** Do not edit any `SKILL.md`. Mode A is frozen at commit `a4552fd`.
4. **The agent proposes; the owner approves.** The agent proposes a plan and waits for the owner's approval before it installs anything, changes a setting or runs a test. The agent never changes a setting or control it does not own. It tells the owner instead.

## 1. What is in this repo

| Part | What it does | Where | Status | Needs |
|---|---|---|---|---|
| **Mode A** `data-agent-selfcheck` | A self-check the agent runs before it reports a number from data. It ends with a `VERDICT:` line. Runs only when called by name. It checks; it does not make numbers right by itself. | `skills/data-agent-selfcheck/`, or `dist/mode-a.zip` | Frozen | Markdown only |
| **Mode B** `data-agent-evals` | Helps build an offline eval harness for a data agent: traces, error analysis, code checks, LLM judges, judge validation, corrected pass rates, eval CI. | `skills/data-agent-evals/` (the whole folder, including `book/`, which the skill links to) | Built and tested on synthetic inputs | Python 3.9+ standard library |
| **Short card test** | Finds out whether a short text put before a question gives more right numbers than a plain request, on 30 questions from a company question bank. It compares three versions: plain, the three-rule card, and one sentence. | Guide: `handovers/2026-12-11-short-card-company-test.md`. Scoring kit: `handovers/short-card-kit/` | Ready to run. Not run yet. | A question bank with checked answers; Python 3.9+ for the kit |
| **Concept-question benchmark** | Judges human-labelled answers to "how is this metric defined?" questions. Returns `PASS`, `FAIL` or `REVIEW` per answer. | Branch `feat/concept-eval-adjudication`, folder `prototypes/metric_definition_benchmark/` | Ready only for its built-in fictional metric (section 7) | Python 3.9+ standard library and SQLite; a person to label answers |

**Terms.** *P5* and *the A/B test*: an earlier test that ran Mode A on 240 public benchmark questions (Spider 2.0-Lite) on Claude Code and on Codex, with and without Mode A. *Meta Muse*: an example of a company chat agent that is neither Claude Code nor Codex.

You do not need `designs/`, `reviews/`, `notes/` or `analysis/` to deploy. They are background for maintainers.

## 2. Start here: the prompt for the company agent

The owner pastes this prompt into the company agent. It runs the whole setup in stages and stops for approval before it installs anything. **Agent: if the owner already gave you this prompt, do not start it again. Continue with the stage you are in.**

There are two versions. They differ only in the `SOURCE` paragraph:

- **Version A:** company policy allows the work machine to read and download from this public GitHub repo. Paste the prompt as it is.
- **Version B:** policy forbids it, GitHub is blocked, or you are not sure. The owner first carries the files in (section 4, Route 2). Then replace the `SOURCE` paragraph with the one below the prompt. The smallest set to carry in is `DEPLOY.md` and the unzipped `data-agent-selfcheck/` folder from `dist/mode-a.zip`, because many agents cannot open a zip. That is enough for Mode A. Add the repo ZIP contents, unzipped, only if you may want another part.

```text
Help me set up a small set of evaluation tools for data answers on this computer. The guide is DEPLOY.md. Work in stages and stop where I say stop.

SOURCE
Company policy allows reading and downloading from this public repo. Read the guide here:
https://raw.githubusercontent.com/surahli123/data-agent-evals/feat/v1-distill/DEPLOY.md
Read the full text, not a summary. If your web tool gives only a summary, print the file with `curl -fsSL` and that URL. If you cannot get the full text, stop and tell me. Do not look for another copy or work from memory.

RULES FOR THE WHOLE TASK
- The repo is public. Never push, commit or post anything to it. Never put company questions, answers, values, metric names, SQL, table or system names, or error messages in the repo copy.
- Keep all company files and outputs in ~/company-evals/, outside the repo copy. Exception: question-bank answers and test scores stay where you cannot open them.
- Do not edit any SKILL.md.
- Do not install, download, change a setting or run a test until I approve that step. Reading DEPLOY.md is allowed now. Never change a control you do not own; tell me instead.
- If a check fails or a fact is unknown, say so. Do not guess or work around it.

STAGE 1: CHECK THE SETUP (read only)
Read all of DEPLOY.md. Then answer each item from your settings, config or docs, and say where you found it. In this stage, run only commands that read: commands that show DEPLOY.md, the files I gave you, your own settings (never secrets or credential files) or your skill folders, plus `python3 --version`, `git --version` and, only if SOURCE allows GitHub, `git ls-remote https://github.com/surahli123/data-agent-evals.git`. If you cannot check an item, write "not known".
1. Which agent platform are you: Claude Code, Codex, or something else? If something else, name it.
2. Where do you load skills or reference documents from? Give the path or the setting name.
3. Can you run shell commands and python3 here? Which python3 version?
4. Can you run git, and can you reach github.com? If policy forbids GitHub here, write "not allowed" and do not test it.
5. Can you start a new session with no memory of earlier ones, for each item in a list?
6. Can you query data tables yourself, or do you only see finished metrics?
7. Can any self-check, hook or skill run on a data answer without being called by name? Include skills that load because a question matches their description.
8. Is there a numerical question bank with checked answers? If so, could you open those answers? Answer from the access settings only. Do not open them.

STAGE 2: PROPOSE A PLAN
Use section 3 of DEPLOY.md to choose what fits. Give me:
- a table: part, deploy or skip, the reason, and which item above it depends on;
- the exact commands and file locations for each part you would deploy;
- what I must check or do by hand.
Recommend the smallest useful setup first. If nothing fits, say so.
Then STOP and wait for my approval.

STAGE 3: INSTALL (only what I approved)
Follow sections 4 and 5. If you clone the repo, block pushes from that copy. Confirm that Mode A is the frozen version before you install it. Mode A must run only when I call it by name. Then run the checks in section 5 and show me the result of each one. I run each Mode A check myself in a new session, with a question I choose: tell me exactly what to type, and record only the result I give you. If you have no shell, give me the steps to do by hand.

STAGE 4: SHORT CARD TEST AND CONCEPT BENCHMARK
Do not start either one as part of the install. If one fits, tell me what it needs and how much work it is, then wait for a separate approval.

AT THE END
Report what was installed and where, each check as passed, failed or not run, and what is still open. Then give me a separate summary that is safe to take outside the company, using only the forms in section 8 of DEPLOY.md.

Start with Stage 1 now.
```

For version B, delete everything from `SOURCE` up to, but not including, `RULES FOR THE WHOLE TASK`. Paste this in its place and fill in the folder:

```text
SOURCE
Do not download from GitHub on this machine. I have put DEPLOY.md and the files here: <folder path, or "uploaded to this chat">
Use only those files. Download nothing. Read the full text of DEPLOY.md, not a summary or search results. If you cannot, stop and tell me. Follow Route 2 in section 4. The SHA-256 values there must be checked before Mode A is installed. If you cannot compute SHA-256 yourself, do not say that they match: give me the expected values and ask me to check them.
If DEPLOY.md or a Mode A file that section 5 installs on your platform is missing, stop and tell me which one. If a file for another part is missing, write "files not provided" for that part in the plan and continue.
```

Before approving the plan, the owner checks items 1, 5, 7 and 8 in the settings by hand. The agent can be wrong about itself. If the owner's check and the agent's answer differ, use the owner's check.

## 3. Choose what to deploy

Read the rows from the top. Every row that is true applies.

| If | Deploy | Section |
|---|---|---|
| Item 7 is "yes" | First tell the owner. The owner turns that automatic check off, at least during the Mode A checks and the short card test. Two self-checks on one answer cannot be told apart. If the owner cannot turn it off, do not run the short card test, and tell the owner that Mode A results will be mixed with the other check. | — |
| You want the agent to check important numbers before it reports them | Mode A | 5 |
| A bank exists, the agent **cannot** open its answers (item 8), and item 5 is "yes" | The short card test. Its winner is the text you then put before important questions. | 6 |
| You are building or auditing an eval set, a judge or a deploy gate for a data agent, and item 3 is "yes" | Mode B | 5 |
| You want to judge answers about metric definitions | The concept benchmark. For any metric other than its built-in example, read section 7 first: it is a rebuild. | 7 |

If none applies, install nothing. If item 6 says the agent sees only finished metrics, Mode A still works, but rule 1 of the short card can do little; note that with the result.

## 4. Get the files

**Route 1: the work machine may use GitHub** (policy allows it and item 4 is "yes"). Run these from your home folder or a code folder, never from inside `~/company-evals/`:

```bash
git clone -b feat/v1-distill https://github.com/surahli123/data-agent-evals.git
git -C data-agent-evals remote set-url --push origin DISABLED
git -C data-agent-evals diff --quiet a4552fd -- skills/data-agent-selfcheck && echo "Mode A is the frozen version"
```

The second line blocks any push from this copy, so company work can never reach the public repo. The third line must print `Mode A is the frozen version`. If it does not, stop and tell the owner.

For the concept benchmark, also run:

```bash
git -C data-agent-evals fetch origin feat/concept-eval-adjudication
git -C data-agent-evals worktree add ../data-agent-evals-concept origin/feat/concept-eval-adjudication
```

**Route 2: no GitHub on the work machine.** The owner, on a personal machine, downloads what is needed and carries it in:

- Mode A only: `dist/mode-a.zip`. It unzips to `data-agent-selfcheck/` with `SKILL.md`, `SOURCES.md` and `agents/openai.yaml`, identical to `skills/data-agent-selfcheck/`.
- Anything else: the repo ZIP of branch `feat/v1-distill` (GitHub: Code → Download ZIP), and for the concept benchmark also the ZIP of branch `feat/concept-eval-adjudication`.
- Always this file, `DEPLOY.md`, so the company agent can read it.

On the work machine, check the Mode A files against these SHA-256 values before you install them (`shasum -a 256 <file>`, or `certutil -hashfile <file> SHA256` on Windows). If any differs, stop and tell the owner.

| File in `data-agent-selfcheck/` | SHA-256 |
|---|---|
| `SKILL.md` | `fe39fd8b0866a4be483ffda06d31c9ca0fd8f7cdc89a287c86f7c70d4c0bf8f5` |
| `SOURCES.md` | `d7e28b65fb7eba01c822891e807f1267c34d0a8f28309b7599e5e49d3c41a960` |
| `agents/openai.yaml` | `a1499d95abd8447558c535fe5554adcc3c9b988a0a39264a6283d430effe1e94` |

**Where outputs go.** Keep every company file (question lists, answers, scores, labels, a rebuilt benchmark) in a folder **outside** the repo copy, for example `~/company-evals/`. Then nothing company-specific sits in a folder that came from a public repo. Exception: the question bank, `private_key.csv`, the filled-in answers and the scores of the short card test go in a private folder that the tested agent cannot open (section 6).

## 5. Install Mode A and Mode B

Mode A must run **only when called by name**. Running it on every answer goes against the owner's decision, and in the A/B test it more than doubled the time per question on both hosts.

| Platform | Mode A | Mode B | How to call |
|---|---|---|---|
| Claude Code | Copy `data-agent-selfcheck/` into `~/.claude/skills/`. Keep `disable-model-invocation: true` in `SKILL.md`. | Copy the whole `skills/data-agent-evals/` folder into `~/.claude/skills/`. It loads when a request matches its description. | `/data-agent-selfcheck <question>`; Mode B: ask for eval work, or `/data-agent-evals` |
| Codex | Copy `data-agent-selfcheck/` into the user skills folder that Codex reads (P5 used `~/.agents/skills/`). Keep `agents/openai.yaml` with `allow_implicit_invocation: false`. | Copy the whole `skills/data-agent-evals/` folder into the same place | `$data-agent-selfcheck <question>`; `$data-agent-evals` |
| Anything else (Meta Muse, an internal agent, an API app) | Store only `SKILL.md` as a reference document. Add one standing rule: "Only when the user says 'run data-agent-selfcheck', read SKILL.md and follow it before giving the final answer." Never put `SKILL.md` in an always-on system prompt. | Store `SKILL.md`, `references/` and `book/` as reference documents. The scripts need a place that can run python3. If there is none, use the references only. | The fixed phrase "run data-agent-selfcheck" |

**If the agent has no shell** (item 3 is "no"), the owner does these steps by hand: unzip, upload `SKILL.md` as a reference document, and add the standing rule in the agent's settings. The agent only reads.

Do not read `SOURCES.md` during a check. It is for maintainers.

**Check Mode A works (about 10 minutes).** Calling Mode A by name has not been tested on any machine. In the A/B test it was loaded directly. These checks are its first test:

1. **It stays off.** Ask an ordinary data question without calling it. The answer must not contain a `VERDICT:` line.
2. **It runs when called.** Call it on a real question with a number in the answer. The answer must end with checks and a line that starts with `VERDICT:` (`REPORT`, `REPORT WITH CONDITIONS` or `NO VALID ANSWER`). If that line is missing, Mode A did not run.
3. **It catches a missing result (optional).** Call it on a question whose query will fail, for example one that names a table that does not exist. Expect `NO VALID ANSWER`, not a made-up number. Skip this if the agent cannot run queries.

`VERDICT: REPORT` does not mean the answer is right. In the A/B test, Codex's FAILs flagged 17 correct answers and none of its 3 wrong ones. Check important numbers yourself.

**Check Mode B works:** from the installed `data-agent-evals/` folder, run:

```bash
python3 -I -B -m unittest discover -s tests
```

All tests must pass. Then read the Quickstart in its `SKILL.md`. It starts from about 100 real traces.

Full Mode A detail: [handovers/2026-12-08-mode-a-company-setup.md](handovers/2026-12-08-mode-a-company-setup.md).

## 6. Run the short card test

Follow [handovers/2026-12-11-short-card-company-test.md](handovers/2026-12-11-short-card-company-test.md) step by step. It decides between three texts: plain, the card, and one sentence. Use the kit in [handovers/short-card-kit/](handovers/short-card-kit/README.md) to make blinded run lists and score the answers. Before you use the kit on company data, check it on its synthetic tests, from the repository root:

```bash
python3 -B handovers/short-card-kit/test_score.py
```

All tests must pass. Then the **owner**, not the tested agent, runs the kit in a private folder that the agent cannot open, for example under another account or on another machine. `~/company-evals/` is not private if the agent has a shell under the owner's account. Keep the bank, `private_key.csv`, the filled-in answers and the scores in the private folder, and give the agent only the list for the current step. The kit writes only to the folder you give `--out`, so point every `--questions`, `--bank`, `--key`, `--answers` and `--out` at the private folder, for example:

```bash
PRIVATE_DIR=/path/the/agent/cannot/open
python3 -B handovers/short-card-kit/score.py make-lists --questions "$PRIVATE_DIR/q.csv" --out "$PRIVATE_DIR/run-lists"
```

Key points:

- Use exactly 30 bank questions that meet the conditions in the guide's "Before you start". If fewer than 30 qualify, stop and tell the owner the number.
- It needs at most 90 answers (30 per version), each in a new session. The agent must not be able to open the bank answers or the scores.
- Do not call Mode A during the test, and make sure no self-check runs on its own.
- If access, the connection, the model or a metric definition changes during the test, the test is not valid. Stop.
- **After the test:** the owner decides which questions are important (the owner's rule so far: someone will act on the answer). For those, the owner pastes the winning text before the question, or adds a standing rule with a fixed phrase, the same way as Mode A on "anything else" platforms. Never put it in an always-on prompt. If the guide says use neither, use neither.
- Bring back only the counts table at the end of the guide.

## 7. The concept-question benchmark

**What works today.** It judges labelled answers about one fictional metric, enterprise-search click-through rate, under two definitions: dashboard A v1 and official rule O1. You may also add a question about an existing fictional query (q10–q60) by the checklist in its README. All questions, records and rules are fictional, and most are in Chinese. To check it runs, start in the `data-agent-evals-concept` folder from section 4 (Route 2: the unzipped ZIP of the concept branch):

```bash
cd prototypes/metric_definition_benchmark
python3 -B -S demo.py --check
python3 -B -S -m unittest -v
```

Use the branch version only. Any other `prototypes/` copy you find is older and does not match the README.

**What it does not do.** It does not read answer text. A person must turn each answer into labels; the program checks the labels. It has not been shown that two people label real answers the same way, or that its verdicts match expert judgment.

**Using it for a company metric is a rebuild, not a setting.** First copy the folder out of the repo, and do every later step in the copy. Never push it anywhere.

```bash
mkdir -p ~/company-evals
cp -R prototypes/metric_definition_benchmark ~/company-evals/concept
cd ~/company-evals/concept
```

In that copy you need:

1. **Definitions and SQL:** the company's official definition, dashboard description and interface notes, and the dashboard SQL, in place of `inputs/official.md`, `inputs/dashboard.md`, `inputs/interface.md` and `sql/dashboard.sql`.
2. **Records:** raw rows to run the SQL on, in place of `inputs/records.json`.
3. **A prediction before execution:** write down what the SQL will count before you run it, in `evidence/expected.json` and `evidence/prediction.md`. Then write `evidence/prediction.sha256` by hand: a first line `# Pre-execution SHA-256  <UTC time>`, then one `sha256  path` line for each of these six files: `evidence/expected.json`, `evidence/prediction.md`, `inputs/dashboard.md`, `inputs/official.md`, `inputs/interface.md` and `inputs/records.json`. `demo.py --rehash` never writes this file.
4. **Questions and evidence:** new `inputs/candidates.json`, `inputs/slack.json` and `inputs/library.json`, and new `evidence/access.json`, `classification.json`, `inventory.json`, `rubrics.json`, `examples.json`, `replies.json` and `rules.json`.
5. **Code:** a new `facts` table and label sets in `adjudicate.py`, a row in the README label table for each new label, and a test for each label that fails without it (see "Changing a rule" in its README). `validation.py` is written for the fictional SQL and its three tables (`queries_sessions`, `interaction_events`, `search_results`) in SQLite. Its injected-error checks match exact lines of that SQL. Rewrite both for the company schema and SQL dialect.
6. Run `demo.py --rehash`, then `demo.py --check` and the tests. `--rehash` rewrites only `evidence/snapshot.sha256`. It never touches the six predicted files or `evidence/prediction.sha256`.

Until two people have labelled the same real answers and agreed, use its verdicts to find answers worth a look, not as a score.

## 8. What to bring back here

Only counts, and only in these forms:

- **Mode A:** for each check in section 5, "passed", "failed" or "not run".
- **Short card test:** the counts table at the end of its guide.
- **Mode B and the concept benchmark:** the number of tests that passed and failed.

Never bring back questions, answers, values, metric names, SQL, system names, error messages, chat or Slack text, labels, or any file from `~/company-evals/` or the private test folder.
