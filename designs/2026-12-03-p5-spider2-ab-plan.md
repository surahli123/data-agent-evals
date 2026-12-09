# Mode A A/B on Spider 2.0-Lite: rule and gates, written before any run (2026-12-03)

Owner requests this serves: "但是有很多public benchmark的数据 为什么你不能用来做eval", "关于data agent的", and "Yes, test it" (trim Mode A, then A/B on new questions).

**Question:** on harder questions that Mode A has never seen, does it stop wrong answers from reaching the reader, and at what cost?

## What is fixed

- **Mode A:** `skills/data-agent-selfcheck/SKILL.md`, SHA-256 `2251a2b67e8438378a3bd6ebc3aee7a7dac58b66cfeb7908b1ec476264fd726e`, 3,125 tokens (v2 was 3,999). It is v2 with the source citations moved to `SOURCES.md`. A script rebuilds v2 byte for byte from the two files, and an independent reviewer approved the change. It will not change after results are seen.
- **Questions:** Spider 2.0-Lite, SQLite part, 135 questions (repo `cafb867`).
- **Runs:** 60 questions × with and without Mode A × 1 run × 2 hosts = 240. Hosts and models as in the BIRD A/B: Claude Code with Opus 5.5, Codex with gpt-6.2-sol at xhigh.

## How the questions were chosen

Script: `.work/p5/s2/select_questions.py`. No model answer was involved.

1. Exclude 9 questions whose official data contradicts itself: in 8, the official SQL does not produce any accepted result; in 1 (`local275`), an accepted result has no rows.
2. Shuffle the other 126 ids with seed `20261203`.
3. Take the first 60, with at most 4 per database. They cover 26 databases.
4. The pilot takes the next 5 in the same order, each from a different database. They are not in the 60.

Frozen files: `main-slice.json` (SHA-256 `133790fd…00ca`) and `pilot-slice.json` (`38557ac2…d64b`).

## How answers are scored

- **Main measure: the blind judge**, as in the BIRD A/B. It sees the question, the official accepted results and the answers with the self-check block removed. It marks each answer as correct or wrong, and whether the reader is warned.
- **Second measure: the official score.** It uses the official comparison functions unchanged. It understates accuracy, because some accepted results require columns the question did not ask for.

## Proposed gates (per host; the owner sets the final ones at G3)

| Gate | Pass when |
|---|---|
| Benefit | Wrong answers that reach the reader without a warning are at least 3 fewer with Mode A |
| Harm | Correct answers with Mode A are at most 2 fewer than without |
| False alarms | Mode A withholds at most 2 answers whose value was correct |
| Self-check ran | At least 90% of Mode A runs |
| Cost | Median tokens at most 1.6× those without Mode A |

Differences are reported with an exact McNemar test. With one run per question, changes of one or two questions are noise. A failed gate is reported as failed, not re-argued.

## Isolation

Each run gets a private folder with a copy of its database and, for 4 of the 60 questions, the document the question names. Commands have no network on either host, and neither host has web search. The official answers are under `/Users`.

- **Codex:** everything else under `/Users` and `/private/tmp` is unreadable.
- **Claude Code:** everything under `/Users` is unreadable, but `/private/tmp` stays readable, because blocking it breaks Claude Code's own temp files (owner approved this on 2026-12-03). The Read tool is removed because it ignores the sandbox. Before each batch, a scan checks that `/private/tmp` holds no answers to the 60 questions.

Both hosts are tested for this before the pilot.

**Void rule, written before any Claude run** (`.work/p5/s2/audit_reads.py`): a run is void if a command reads or lists anything outside its own folder, apart from system files, its own tools, its own Claude temp folder and files it wrote itself. The rule is the same for both arms and is applied before scores are seen. Voided runs are reported per arm.

**Failed runs, written before any score was seen:** a run that hits the time limit counts as no answer: not correct, and not a wrong answer that reached the reader. It is not rerun. A run that fails because of the host (model at capacity, rate limit) is rerun once. The rule is the same for both arms.

**Order and time limit:** the plan was to run Claude first, then Codex, so that Codex's working files were not in `/private/tmp` while Claude ran. The owner asked to start Codex early, so from 23:07 PST on 2026-12-03 both run at once. Codex's working files are now in `/Users/Shared/dae-s2`, and a test showed that neither host can read other runs there. Codex runs in two parallel groups of 30 questions, each starting with questions Claude had not finished. No score had been looked at. The time limit per run is 1,200 s for Claude and 2,400 s for Codex, because the Codex pilot had one run of 1,162 s while the model was at capacity.

## Steps

1. Test isolation on both hosts.
2. Pilot: 5 questions × 2 arms × 2 hosts = 20 runs.
3. **Stop.** Report accuracy without Mode A, time and cost per run, and the estimate for 240 runs. The full run needs the owner's go (given on 2026-12-03: "Yes, run all 240").
4. Run all 240, apply the void rule, judge blind, and write the results to a new file in `designs/`.
