# How to improve the evaluation skill: brainstorm, 2026-12-11

**Your request (verbatim):** "在codex探索新idea的同时，你能自己brainstorm我们可以怎么提高我们的evaluation skill"

**Recommendation: stop improving the 23-check Mode A. Test a three-rule card against one plain sentence on your company's numerical bank, and give Mode B two short paths you can use this month.** Nothing here is built. No skill file changed.

**Update, same day:** you chose "冻结并测试短卡". Mode A is frozen at `a4552fd`. The final card text and the test are in [the company test guide](../handovers/2026-12-11-short-card-company-test.md), which replaces the draft card and the test steps in section 2. Two reviews changed the test: it now counts only whether the first number is right, and it runs in stages (at most 90 answers). The "can see / cannot see" inventory in section 1 became five yes or no questions, because the 23 checks are frozen.

How it was made: I rewrote your question with the three skills you linked, and ran one idea generator on each, plus one on outside research and one on daily use. They gave 25 ideas. Two critics then tried to kill them, one on evidence and one on your time. I recomputed the figures marked "checked". The rest come from the agents' reports.

## What the records show

1. **The printed checklist did almost nothing (checked).** In 237 of 240 Mode A runs, the agent made no tool call after it first wrote the check block. The other 3 read a slow query that finished late and kept their answer.
2. **Mode A does change the work before the answer (checked).** Runs that query distinct or repeated keys rose from 25 to 54 of 60 on Claude and from 49 to 59 of 60 on Codex (Spider).
3. **More checking queries did not always mean better answers.** The same queries rose on BIRD, where wrong answers stayed at 6 of 60 per arm and host. On Spider, 8 of 11 wrong answers without Mode A already had such a query.
4. **Most unwarned errors were facts that the agent saw and did not report.** In 6 of the 7 Spider cases without Mode A, the important fact was already in the query results.
5. **Wrong answers repeat.** On BIRD, all 24 wrong answers come from 4 question and host pairs, and each pair was wrong in all 6 runs. Asking the same model again would have caught none of them.
6. **We still cannot say why Mode A helped on Spider.** No arm spent the same effort without the checklist. One sentence might do as well.

**Correction.** I told you earlier that only 5 of the 23 checks left a record of an open or fixed failure. The right number is **7** (1.1, 1.2, 2.3, 2.4, 2.5, 3.1, 3.2). The parser missed two runs because the model misspelled the block title.

## Shortlist

| # | Idea | Critic 1 (evidence) | Critic 2 (your time) | Your cost |
|---|---|---|---|---|
| 1 | Ask the company agent which checks it can do | Do now | Test first | 5 real questions |
| 2 | Three-rule card instead of 23 checks | Test first | Test first | Approve the text, then about 30 questions |
| 3 | After a semantic layer change, show only the answers that moved | Test first | Test first | 20 questions run twice, then 10 minutes per change |
| 4 | One wrong number becomes one test | Do now | Test first | 10 minutes per real error |
| 5 | Reproduce a published total before giving a new number | Test first | Test first | 30 minutes to see if such totals exist |

### 1. Ask the company agent what it can do

For 5 real questions, the agent marks each of the 23 checks "can see", "cannot see" or "does not apply". You bring back only the counts, so no company data leaves. Check two or three marks against a real run, because an agent can be wrong about itself.

This also tests a fault in the text (checked): check 2.8 treats "permission not shown" as a failure, and that failure forces `NO VALID ANSWER`. A host that never shows its permissions could have to withhold correct numbers.

### 2. A three-rule card

The final text is 223 tokens, against 3,133 for the current file. First draft:

> Read this before you write the first query.
>
> 1. **Look before you count.** With your first aggregate, also check for repeated keys, empty keys, join rows with no match, filter values that do not exist, and the first and last date.
> 2. **Show the other reading.** If a result you already have gives another value, or shows something that could move the number, do not drop it. Lead with the value that fits the question. Give the other value and the reason in the next sentence.
> 3. **Say what the number is.** Open with one line that can be copied alone: the number, what is counted, the period, how recent the data is, and the definition used. If the query failed or a code is not in the data, give no number and say what is missing.
>
> Do not print a checklist.

**Test it on the numerical bank, inside the company.** Both critics named this independently as the best idea that no generator proposed. Public benchmark answers were already about 90% right, so they leave little to improve.

1. Run the plain agent once on each bank question. If fewer than 5 are wrong, stop work on Mode A, because no checklist can show a benefit there.
2. Otherwise run three versions in random order: plain, one sentence ("check carefully, and say in one sentence what you counted"), and the card.
3. If the sentence does as well as the card, ship the sentence.

The agent must not be able to read the bank's answers or remember earlier runs. The size of the bank, and whether its answers are verified, are NOT VERIFIED. About 30 questions can reject a bad card but cannot prove a small benefit.

### 3. Show only the answers that moved

Run 20 real questions twice on the current semantic layer, for a closed period, and save the results. After a change, run them once more and look only at the answers that moved. It needs no labels and no judge. Today `compare_runs.py` cannot do this, because it requires a pass label for every run (checked).

First count how many answers already differ between the two runs. Above 4 of 20, fix the question wording or dates before you compare anything. On Spider, about 30% of answers differed between two runs on the same host, although one of the two used Mode A. "Did not move" does not mean "correct".

### 4. One wrong number becomes one test

Mode B starts near 100 traces, but you will first meet one wrong number. One short page: the wrong and right answers and who confirmed them, the rule that was broken and where it was fixed, and one related question that the agent never sees in advance. Try it on the next real error.

### 5. Reproduce a published total first

The agent drops the extra filters, reproduces a number the company already publishes, then adds the filters back. This is the only runtime idea that uses a truth from outside the model. Drop it if fewer than 5 of 10 real questions have such a total, or if the published number comes from the same semantic layer.

## Small text fixes

- **Company setup guide (checked).** It tells other platforms to read the skill "before giving the final answer". Every test loaded it before the first query. Change it to "before you write the first query".
- **`improve.md` lines 52 and 145.** Add that agreement between runs of one model does not show that a number is right.
- **`eval-ci.md` line 141.** Add that a check can work without ever recording a failure, so its failure count alone is no reason to delete it.

## Dropped or later

- **Planted data faults (two versions).** Later. Your plan already says that planted faults cannot prove a benefit. They can only reject a bad version cheaply.
- **Table facts in the semantic layer** (real key, duplicate count, date range). Later, and the strongest long-term direction: pay once per table, not once per answer. Try one metric with its analyst when the layer is stable.
- **Test whether a bank question can catch wrong SQL.** Later. Codex's prototype already plans deliberately wrong SQL.
- **Dropped:** deleting checks by failure count, replaying only the last message, penalty-weighted scores, rechecking old labels on changed data, a second model family as a reading queue, and running the check only when someone shares a number.

## The three rewritten prompts

**be-delusional**

```text
Cut Mode A by 10x: from 23 checks and about 4,000 tokens to at most 3 checks and 400 tokens, with total token cost at most 1.1x of a plain run. Keep every one of the six Spider answers that improved, and let no new wrong answer go out without a warning. Read every Mode A trace, not a sample. For each check, find every time it changed what the agent did. Delete every check that cannot show one, except the two safety checks, which the host should enforce. If 10x is impossible, show which part needs the tokens and what the true minimum is.
```

Its honest floor: 10x less text is possible, 1.1x cost probably is not. The agent estimates 1.5x, because most of the cost is extra model calls.

**be-ambitious**

```text
Before improving the skill, find out what it really measures. State the decision it serves: should a person act on this number? Start from the raw traces and the executed SQL, not from our summaries. Use the methods a professional would use: a placebo arm with equal effort, known defects planted in correct SQL, related questions whose answers must fit together, altered databases where wrong SQL gives a different result, and hit rate against false alarm rate per check. The result is right only if something other than us or the model says so: execution against a known answer. Fail any number that rests only on a model's opinion.
```

**be-superintelligent**

```text
We plan weeks of production use before we know if this skill works. Make it one day. Sort every blocker: which are real, which are inherited habits, and which are missing checks? Build the missing checks first. Then ask what a two-person startup would ship in two weeks to make this skill irrelevant, what they would refuse to build, and whether we should build that instead. Define done by evidence, set a kill date, and log what is impossible now, with the reason.
```

## Limits

- The same model family wrote the ideas and judged them.
- The failures in section 1 were studied after the results were known, so treat them as leads.
- The correct and wrong labels come from a Claude judge.
- Outside papers support two points: self-correction without outside feedback does little (Huang et al., arXiv 2310.01798), and long skills can hurt (SkillsBench, arXiv 2602.12670). One agent read them, and I did not.

## Local check of the final card text

Four public Spider questions that were not used to write the card, on Claude and Codex, once each. This shows only whether agents follow the text. It says nothing about accuracy.

- All 8 card answers opened with the result, or with a figure and its definition, and none printed a checklist.
- On one question, Codex led with 265 (by purchase date) with an early version of the sentence and with 205 (by delivery date) with the card. Both readings were accepted in the earlier A/B, so the card can change which definition comes first.
- Claude's first numbers were the same with the card and with the sentence on 3 of the 4 questions. On the fourth, a table question, both listed the same April count first.
- **The card does not stop false checks.** On `local197`, Claude wrote that counting empty months as zero gives the same result. It does not: the drop from 87.82 to 0 is larger than 77.83 (checked in the database). Codex reported this correctly.
- In a failed first setup the database could not be read. All 8 Claude answers said so and gave no number.
