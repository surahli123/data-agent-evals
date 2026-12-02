# Source note: X threads on the Anthropic evals webinar

Retrieved 2026-12-01 with `agent-reach twitter thread` (OpenCLI backend, no sign-in prompt). Raw JSON: `.work/sources/x-thread.json`, `.work/sources/x-shao-thread.json` (gitignored). All text below is paraphrased. Ids `X-nn` are for citation if the owner admits this source.

## 1. @anmoltukrel, "top 5 takeaways" (2026-11-30)

URL: https://x.com/anmoltukrel/status/2127533657036366246. The author is the webinar speaker (bio: member of technical staff at Anthropic). The thread has 5 numbered posts plus replies.

- **X-01** Favorite tooling: two Claude Code skills. `/claude-api build-eval` asks you questions, then generates an eval inside your repository. `/claude-api hillclimb` improves the agent one change at a time and holds back test cases to catch overfitting.
- **X-02** Judge both the text reply and the outcome. Agents sometimes claim they did something they did not; inspect the table or file the task should have changed.
- **X-03** LLM-as-judge is powerful but hard to trust. Use deterministic code checks where you can; where you cannot, give the judge a very clear rubric of what "good" means.
- **X-04** Keep capability evals (hard, mostly failing, they show progress) and regression evals (near-certain passes). Once a model passes a capability task consistently, transfer it to the regression set and write a harder replacement. In a reply, the author says there is no fixed schedule for this: move tasks once they are reliably solved.
- **X-05** Cost and latency matter as much as quality for real model decisions; evaluate all three.

### Replies worth keeping

- **X-06** (@ogouschan, practitioner report, unverified) Switching the judge to a different model raised agreement with experts (75% to 80%) while the pass rate fell (58% to 38%). They asked where a "re-grade saved answers only" step belongs in the loop. No answer in the thread. Lesson for us: a judge change alone can move the pass rate a lot, so compare agent versions only under the same judge.
- Ignored: a vendor reply promoting a specific judge model (promotional, unverified), courtesy replies, and an off-topic post.

## 2. @shao__meng, Chinese summary (2026-12-02)

URL: https://x.com/shao__meng/status/2127950527266959466. A Chinese summary of the talk and thread; it adds no first-hand content except:

- **X-07** (secondary, NOT VERIFIED against the original) It says an Anthropic blog post describes the two commands this way: build-eval stops for human confirmation on examples, grading method and cost; hillclimb splits cases into a training set and a held-out set, and undoes a change when the score falls or overfitting is suspected.
- One reply asks how to export the 20 real failures from production; no answer in the thread.
