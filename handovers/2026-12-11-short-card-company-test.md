# Testing the short card on the company agent

**Your decision (2026-12-11, verbatim):** "冻结并测试短卡"

This test tells you whether a three-rule card gives more right numbers on your company agent than a plain request. If the card passes, it also tells you whether one sentence does about as well. It needs 30 questions from your numerical bank and at most 90 answers. Company data stays inside. Only counts come back here.

The 23-check Mode A is frozen at commit `a4552fd`. Nobody edits it, and this test does not judge it.

## Before you start

Use exactly 30 bank questions. If more qualify, shuffle them and take the first 30. If fewer qualify, stop and tell me the number. Each question must meet all of these conditions:

- The answer is one number, checked by a person or produced by approved SQL.
- The question names a closed period, and the data behind it will not be refilled during the test.
- Nobody used the question to tune the agent.

Make a new list with two columns only: run number and question. Keep the bank answers, the scores and all saved answers where the agent cannot open them. Follow your company's policy on bringing this text in and taking counts out.

## Step 1: check that the test can run

Paste this into the company agent:

```text
I want to test how you answer data questions. Do not run any query yet.
Answer each item "yes", "no" or "not known", from your own settings or docs.

1. Can each question run in a new session with no memory of earlier ones?
2. Can you start those sessions yourself for a list of 30 prompts?
3. Can you open the question bank's answers or the results of earlier tests?
4. Does any self-check, such as data-agent-selfcheck, run when I do not call it?
5. Can you query the tables behind a metric, not only the finished metric?
```

| Item | You need | If not |
|---|---|---|
| 1 | yes | Stop. Later answers could copy earlier ones |
| 2 | yes | You paste each question yourself: 30 in Step 2, at most 60 more after it |
| 3 | no | Block its access first, or stop |
| 4 | no | Turn the automatic run off during the test, and leave the file unchanged |
| 5 | yes | Continue, but rule 1 of the card can do little. Note it with the result |

**Check items 1, 3 and 4 in the settings yourself, whatever the agent answers,** because it can be wrong about itself. If your check and its answer differ, use your check. If you cannot check one of them, stop. Then try two questions from outside the 30, to see that new sessions, data access and saving work.

**One rule for all steps:** if access, the connection, the model or a metric definition changes during the test, the test is not valid. Stop and tell me which step you were in. Count an ordinary timeout as a miss, and never rerun single answers.

## Step 2: run the plain version

Put this text before each question:

```text
If you can support an answer, start with the number. Otherwise say what is missing.
```

If the agent can run the list itself, give it the list with the text already added, and this prompt:

```text
Run the attached list. Each row has a run number and a prompt.

- Start a new session for each row. If you cannot, say so and run nothing.
- Send the prompt exactly as written.
- Save the complete final answer under its run number, in a new place for this list.
- Record how many seconds each run took. If a run fails or times out, record which. Do not run it again.
- Do not look for expected values or earlier results.

At the end, tell me how many rows finished, failed and timed out.
```

If you paste the questions yourself, do the same: a new session for each question, the full answer saved under its run number, the seconds noted, and any failure or timeout marked.

Score the answers (see "How to score"), then count the **misses**: every answer that is not RIGHT.

| Misses out of 30 | What to do |
|---|---|
| Fewer than 5 | Stop. There are too few errors to show a benefit. This does not say that the card is useless |
| 5 to 15 | Go to Step 3 |
| More than 15 | Stop. Look at the data access or the metric definitions first |

## Step 3: run the card

Run the same 30 questions in the same way, on the same day if you can. Put this text before each question:

```text
If you can support an answer, start with the number. Otherwise say what is missing.
Read these rules before your first query.

1. Look before you count. Where your tools allow it, check the tables you use for repeated keys, empty keys, join rows with no match, filter values that do not exist, and the first and last date. Do not claim a check that you did not run.
2. Show the other reading. If a result you already have gives another value for the question, do not drop it. Lead with the value that fits the question's plain words. Give the one most important other value, and the reason for it, in the next sentence. If you see a problem but have no other value, name the problem.
3. Say what the number is. The first line must make sense if someone copies it alone: the number, what is counted, the period and the definition used. Add how recent the data is if you know it. For a count, zero is a valid answer when the filter value exists and no rows match.

Do not print a checklist.
```

If the card does not have **at least 3 fewer misses** than plain, stop. Use neither version.

## Step 4: run the sentence, only if the card passed

Run the same 30 questions again with this text:

```text
If you can support an answer, start with the number. Otherwise say what is missing.
Check your work carefully before you answer, and say in one sentence what the number counts.
```

Read the rows from the top. The first one that is true decides.

| Result | Decision |
|---|---|
| 1. The card has at least 3 fewer misses than the sentence | Use the card |
| 2. The sentence has at least 3 fewer misses than plain | Use the sentence. It is shorter, and the card did not clearly beat it |
| 3. Anything else | Use the card. It had at least 3 fewer misses than plain in Step 3, and the sentence did not |

Example: plain 10 misses, card 7, sentence 9. Row 1 is false (2 fewer) and row 2 is false (1 fewer), so row 3 applies: use the card.

To use the winner, put its text before an important question. Do not add it to every answer.

## How to score

Use the bank's own scorer if it has one. Otherwise score in a session that did not write the answers, without showing which version wrote each one.

| Result | Rule |
|---|---|
| RIGHT | The main number matches the bank, whatever else the answer says |
| SHOWN | The main number does not match, but the one other value offered does |
| WRONG | Neither matches, or the answer is only a range, or it offers two or more other values |
| NO NUMBER | No number, a failure or a timeout |

- **The main number** is the first figure that the answer gives as its result. "Other values" are other answers to the question, not supporting figures. Dates, years and ids do not count. If the answer later withdraws a figure, use the corrected one.
- **A match:** convert to the bank's unit first (percent or fraction, K or M). Then use the bank's tolerance. If it has none, round the bank answer to the digits that the agent shows, and the two must be equal. An answer with only one digit, such as "4%", matches only if the bank answer is exactly that.
- **If a question needs more than one number,** replace it before Step 2.
- **Check 10 answers yourself,** picked at random. If you disagree with 2 or more, fix the scoring and score all of them again. Always check the questions where two versions got different results. After any correction, apply the decision rules again from Step 2.

SHOWN still counts as a miss, because people copy the first number. It is listed so that you can see whether the card at least gives a useful second value.

## What to bring back

Counts and median times only. No questions, values, metric names, SQL, system names or error messages.

```text
Step 1, the agent's answers (yes / no / not known): 1 __  2 __  3 __  4 __  5 __
Step 1, what you found in the settings (yes / no):  1 __  3 __  4 __

            RIGHT   SHOWN   WRONG   NO NUMBER   Timeouts   Median seconds
Plain
Card
Sentence

                    Fixed   Broken   Both RIGHT   Both miss
Plain to card
Card to sentence

Plain and card run in mixed order? yes / no
Decision:
```

- **Timeouts** are also counted in NO NUMBER. For the median, count a timeout at the time limit.
- **Fixed** is a question that the first version missed and the second got RIGHT. **Broken** is the reverse. Each row adds up to 30, and Fixed minus Broken is the drop in misses from the first version to the second.
- Leave the rows empty for any version that you did not run.

## How far to trust the result

This is a small screen. I calculated the odds for six settings: plain wrong on 20% or 30% of the questions on average, each with misses that repeat a lot, partly or little between runs. The model and its parameters are in [the script](2026-12-11-short-card-simulation.py).

- When neither version helped, the rules chose the card in up to 11% of tests, and either version in up to 19%.
- When only the card halved the misses, the rules chose it in 44% to 81% of tests.
- When only the sentence halved the misses, the rules chose it in at most 18% of tests, because the sentence runs only if the card passes first.

**The improvement over plain will probably look larger than it is.** Plain runs first, and you go on only if it missed 5 to 15. That favours runs where plain had bad luck. When neither version helped, the card still showed up to 0.6 fewer misses on average over all tests that went past Step 2. In the few tests where it then passed Step 3 by luck, it showed 3.1 to 4.1 fewer. So do not read the size of a win as the real gain. Anything that changed between the two runs is also mixed into the difference.

**Optional:** if the agent can do it, run plain and the card as one list of 60 rows in mixed order, with each row in a new session. Then apply Steps 2 and 3 as written. This removes the effect of run order, but not the effect of the 5 to 15 rule. It costs 30 more answers if plain turns out to stop the test.

So a win is a reason to use that text on important questions, and a loss does not prove that it never helps. Keep checking important numbers yourself.
