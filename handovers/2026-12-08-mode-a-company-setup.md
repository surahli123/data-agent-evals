# Setting up Mode A on the company computer

Owner decision (2026-12-04): use Mode A only for important questions, meaning questions whose answer someone will act on. It must run only when called by name, never on every answer.

## What you carry over

Three files, identical in both sources (SHA-256 checked against commit `a4552fd`):

- `mode-a.zip`: `dist/mode-a.zip` in this repo. It unzips to a `data-agent-selfcheck/` folder.
- The same files unzipped: `skills/data-agent-selfcheck/` in this repo.

Both are on GitHub (private): `surahli123/data-agent-evals`, branch `feat/v1-distill`.

| File | Purpose | Does the agent read it? |
|---|---|---|
| `SKILL.md` | The checks and the `VERDICT:` line | Yes, only when called |
| `SOURCES.md` | Citations for maintainers | No |
| `agents/openai.yaml` | Turns off automatic use in Codex | Codex only |

There are no scripts. Check your company's policy before you bring files from a personal GitHub account onto a work machine. If in doubt, use the zip.

## Which setup applies

The company agent may not be the same as your local one. Ask it which platform it runs on, then follow one row.

| The company agent is | Install | Call it by name | What keeps it off by default |
|---|---|---|---|
| Claude Code | Unzip into `~/.claude/skills/` | `/data-agent-selfcheck <question>` | `disable-model-invocation: true` in `SKILL.md` |
| Codex | Unzip into the skills folder that Codex reads. P5 used `~/.agents/skills/`. | `$data-agent-selfcheck <question>` | `allow_implicit_invocation: false` in `agents/openai.yaml` |
| Anything else (Meta Muse, an internal agent, an API app) | Save `SKILL.md` as a reference document the agent can read | A fixed phrase, e.g. "run data-agent-selfcheck" | One standing instruction: read `SKILL.md` only when that phrase appears |

For the last row, do not paste `SKILL.md` into an always-on system prompt. That makes it run on every answer, which goes against your decision, and the A/B showed it more than doubles the time per question.

## Prompt to paste into the company agent

```text
I want to install a manual-only self-check for data answers, called data-agent-selfcheck.
The files are in <PATH TO mode-a.zip or the data-agent-selfcheck folder>.

1. Tell me which agent platform you are (Claude Code, Codex, or something else) and
   where you load skills or reference documents from. Check your own docs or config;
   do not guess.
2. Install it so it runs ONLY when I call it by name, never on its own:
   - Claude Code: put the folder in ~/.claude/skills/. Keep
     "disable-model-invocation: true" in SKILL.md.
   - Codex: put the folder in your user skills directory. Keep agents/openai.yaml
     with allow_implicit_invocation: false.
   - Other platforms: store SKILL.md as a reference document, and add one standing
     rule: "Only when the user says 'run data-agent-selfcheck', read SKILL.md and follow
     it before giving the final answer." Do not put SKILL.md in an always-on prompt.
3. Do not edit SKILL.md. Do not read SOURCES.md; it is for maintainers.
4. Tell me the exact command or phrase I use to call it, and the path you installed to.
```

## Check it works (about 10 minutes)

1. **It stays off.** Ask an ordinary data question without calling it. The answer must not contain a self-check or a `VERDICT:` line.
2. **It runs when called.** Call it by name on a real question with a number in the answer. The answer must end with checks and a line that starts with `VERDICT:` (`REPORT`, `REPORT WITH CONDITIONS` or `NO VALID ANSWER`). If that line is missing, Mode A did not run.
3. **It catches a missing result (optional).** Call it on a question whose query will fail, such as one naming a table that does not exist. Expect `NO VALID ANSWER`, not a made-up number.

Calling it by name has not been run yet on any machine. These steps are its first test.

## What it does not do

- `VERDICT: REPORT` does not mean the answer is right. In the A/B, Codex's FAILs flagged 17 correct answers and none of its 3 wrong ones. Check important numbers yourself.
- The A/B used public benchmark questions. Whether it helps on company questions is what the production trial (P8) will show.
