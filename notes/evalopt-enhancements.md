# What EvalOpt could add to our evaluation skills

Status: **APPLIED** (2026-12-03). The owner chose the four recommended items ("用推荐的 4 条"), E13 to E16. The rest of this file is the proposal as written on 2026-12-02; the skill files hold the final wording.

## Review of the applied text

One independent review (`code-reviewer`, Sonnet) read the diff. The fixes made afterwards were not reviewed again.

| Finding | Serves the owner's request? | Response |
|---|---|---|
| F1: unclear whether a case with no score blocks a deploy | Yes, E16 is unusable without it | Fixed: hold the deploy until it is scored |
| F2: the crash and timeout rule goes beyond V-17 | Yes | Fixed: marked ADAPTATION |
| F3: the pass-rate range is ambiguous | Yes | Fixed: reports scored cases, missing cases and the range over all cases |
| F4: no consequence when a protected verdict turns wrong | Yes, this is the core of V-11 | Fixed. The extra few-shot warning was skipped because Step 3 already has it |
| F5: "drop the idea" is too strong after one edit | Yes | Fixed: refine or drop, as in V-09 |
| F6: "fix the PASS/FAIL rule" is vague | Slightly | Reworded. The `reasoning` field is already in `write-judge-prompt.md` |
| F7: checks 2.8 and 2.9 need a link and "many" needs a number | Slightly | Skipped: the parent bullet names the skill, and no source gives a number |

The parent session also asked that E15 count FAILs fixed before the answer, and consider cutting only checks that stay silent across many faulty runs. Both are in.

Owner request (verbatim):

> 你能开一个新session，研究学习怎么把微软这个EvalOpt distill融入到我们的evaluation skill里：
> https://microsoft.github.io/EvalOpt/?ref=explainx
> https://arxiv.org/html/2612.02431v1
> https://github.com/microsoft/EvalOpt?ref=explainx

How this list serves it: each item is one possible change to `data-agent-selfcheck` (Mode A) or `data-agent-evals` (Mode B), traced to a `V-nn` claim in the [EvalOpt source note](sources/evalopt.md).

## Bottom line

**Little of EvalOpt fits a lightweight skill. Take a few working habits for improving a judge, and leave the tool.**

- The full method needs human choices between pairs of outputs and up to the equivalent of 10,000 pair evaluations per search [V-32]. We have no such pairs.
- Its tests cover open-ended outputs such as slides, images and summaries. None covers SQL or pass/fail judges [V-28].
- When it may edit only text, it is no better than SkillOpt on the same four domains: 67.9% against 68.2% [V-22]. Text is all our Markdown skills contain.

**Recommendation: apply E13 to E16**, about 280 tokens in two Mode B reference files. They need no new dependency and no paid run. Mode A's text stays unchanged.

## Trial run (2026-12-02)

The owner asked to run the real code ("为什么你不去跑真代码，叫subagent或者开/workflows 去试一下"). It ran on our P5 answers, and its result is **not safe to adopt**: it learned to reward answers that explain alternatives, not answers that are correct.

**Setup**
- 56 comparisons from 14 P5 questions. A correct answer beats a wrong one. When both are right or both are wrong, the one that warned the reader about a data trap wins.
- Starting evaluator: nine Mode A checks that a reader can judge from the answer and its SQL.
- Subagents stood in for the model API, so there was no paid API call. 12 subagents answered 136 requests and reported about 1.1 million tokens in total.
- The 29 offline tests in the repo all passed.

**What happened**
1. Round 1 stopped without a change. In 9 of the 12 errors shown, both answers had the same result on all nine checks, so no weighting could separate them.
2. EvalOpt then refused to continue. It needs 40 failed or tied comparisons to open a new direction [V-33], and we had 15. I lowered that number to 10 in a copy of the code.
3. Round 2 added one field: does the answer say what result another reading of the question would give? EvalOpt kept it after its own validation.
4. Round 3 ended the search because two remaining ties were too little to act on.

| Comparisons judged right / tied / wrong | Mode A checks | After EvalOpt | "The longer answer wins" |
|---|---:|---:|---:|
| Validation, 4 questions EvalOpt did not learn from | 2 / 12 / 2 | 14 / 2 / 0 | **16 / 0 / 0** |
| All 14 questions | 13 / 35 / 8 | 46 / 6 / 4 | 44 / 0 / 12 |

**Why not to trust the gain**
- Picking the longer answer does better on the validation questions.
- 54 of the 56 comparisons are between Claude and Codex, and Claude's answer wins 46 of them. The field may measure writing style.
- The labels come from P5's blind judge, a subagent, not from people. They reward warning the reader, which is close to what the new field measures.
- Only two questions compare a correct answer with a wrong one. The result picks the correct answer in 281, but picks the **wrong** one in all four comparisons from 1391.

**What it does tell us**
- The nine checks failed 19 of 504 times (4%), and two of them never failed. This supports E15: count which checks ever catch something.
- The loop needs far more labeled questions than we have. This supports skipping E21.
- The trial did not test E13, E14 or E16.

The scripts, inputs and logs are in the sessions' shared notes folder, under `evalopt-trial/`.

## Ranked candidates

"Already covered" compares with the current skill files. Token counts are for the draft wording below. Only E15's count needs later work, and it can use runs you already plan to label. None of E13 to E17 adds a dependency or a paid run.

| Rank | Idea | Source | File to change | Already covered? | Conflict with the book? | Tokens | Verdict |
|---|---|---|---|---|---|---:|---|
| **E13** | When a judge edit does not help, find out whether the edit took effect before dropping the idea | V-08, V-09, V-10 | `data-agent-evals/references/validate-evaluator.md`, Step 6 | Partly. Steps 5 and 6 say to read disagreements and revise, but not how to tell a failed edit from a bad idea | No. It adds to manual iteration [B05-030, B05-036] | 99 | **Adopt** |
| **E14** | Before each edit, name the cases it should fix and the cases it must not break. Keep a log of failed edits | V-11, V-12, V-23 | Same step | Partly. The split manifest exists, but not a log of edits | No | 50 | **Adopt** |
| **E15** | Count how often each Mode A check fails an answer, and how often it is right | V-18 | `data-agent-evals/references/eval-ci.md`, "Mode A self-check" bullet | Partly. The bullet measures Mode A as a whole, not each check | No, if the safety checks stay [B09-045] | 72 | **Adapt**; use in P8 |
| **E16** | Report cases with no score, and show the pass rate as a range | V-16, V-17 | `data-agent-evals/references/eval-ci.md` §2 | No rule found | No | 60 | **Adopt** |
| **E17** | When counting disagreements, judges that share a model get one vote | V-06 | `data-agent-evals/references/trace-analysis.md`, step 12 | Mostly. The pool must already include a rule-based check [B10-059] | Keep the book's broader definition: it also counts mixed results across criteria [B10-030], which EvalOpt does not [V-05] | 25 | **Adapt**, low priority |
| E18 | Second reader who does not know the human label | V-19 | `validate-evaluator.md`, Step 5 | No | No | not drafted | **Skip for now.** In the code only, with no test of its effect. Adds model calls |
| E19 | Stricter threshold each time you select on the same validation set | V-20 | `validate-evaluator.md`, Step 7 | Yes. We already require a fresh holdout, which is stricter | No | 0 | **Skip** |
| E20 | Evaluator learned from pairwise choices, for agents that write reports | V-01, V-05, V-21 | A new reference file | No | Partly. The book allows pairwise comparison for cheap early decisions [B02-043] | not drafted | **Defer** until that work starts and about 100 labeled comparisons exist |
| E21 | Run or port the EvalOpt loop | V-04, V-13, V-32 | New scripts | No | Yes. The book uses one binary judge per failure mode [B05-052] and manual iteration first [B05-036] | not drafted | **Skip.** Also breaks our standard-library-only rule, and the trial above shows that we have too few labeled questions |

### Draft wording

Every item is "may", because no EvalOpt test covers our kind of judge.

**E13** (`validate-evaluator.md`, Step 6)
> After each edit, read the judge's `reasoning` on the dev traces the edit targeted before you keep or drop the idea (may) [V-09, V-10]:
> - The new distinction does not appear: reword it and rerun. The idea is still untested.
> - It appears, but the verdict ignores it: fix the PASS/FAIL rule.
> - It appears and decides the verdict, but TPR and TNR do not improve: drop the idea.

Caveat: a judge's stated reasoning does not prove how it decided.

**E14** (same step)
> Before each edit, list the dev traces it should fix and the correct ones it must not flip. Log the edit, both lists and the result. Keep the row when you undo the edit (may) [V-11, V-12].

**E15** (`eval-ci.md`, "Mode A self-check" bullet)
> ADAPTATION. Over labeled runs, count how often each Mode A check FAILs and how often that FAIL was right. A check that never fires is a candidate to shorten or merge. Keep the permission and untrusted-text checks (2.8, 2.9) whatever their count (may) [V-18, B09-045].

**E16** (`eval-ci.md` §2)
> Report how many cases have no score because the harness or judge failed. Give the pass rate as a range, from all of them failing to all of them passing. An agent that times out or crashes is a FAIL, not a missing score (may) [V-16, V-17].

**E17** (`trace-analysis.md`, step 12)
> When you count disagreeing evaluators, judges that share a model count as one vote (may) [V-06].

## Does EvalOpt fix the weaknesses found in P5?

**Mostly no.** It helps explain three of the six weaknesses in [the P5 results](../designs/2026-12-02-p5-ab-results.md) and suggests one way to look for savings. v2 of Mode A already changed the relevant checks.

| P5 weakness | What EvalOpt adds | Fixed by EvalOpt? |
|---|---|---|
| Mode A notices the problem but keeps the wrong headline (question 1275) | This is V-09's second case: the evidence was found but not used | No. v2 changed what happens after a FAIL. The retest improved on Claude; Codex now declines to answer |
| Check 2.5 passes a meaningless zero (1275) | The check records the wrong thing, so its wording needs repair | No. v2 changed 2.5 |
| No check for a hint that contradicts the question (281) | A needed distinction was missing | No. v2 added it to 2.3 |
| Mode A breaks its own verdict rule (1 of 120 runs) | Nothing specific. The host could recompute the verdict in code and flag a mismatch. It should not withhold the answer: in that run the answer was correct | No |
| Mode A takes 2 to 3 times as long | E15 can show which checks might be cut | Not directly |
| The test had few errors to catch | Nothing | No |

### What the P5 traces say about E15

I counted verdicts in the existing Mode A v1 traces without running anything new:

- 120 runs × 23 checks gave 2,760 verdicts, of which 12 were FAIL (0.4%).
- Nine of the 12 were check 1.1. The P5 results file calls all nine misreadings. The others were 3.1 (twice) and 1.2 (once).
- Codex ended every run with no FAIL. The blind judge rated 6 of its 60 Mode A answers wrong, and all 6 had passed every check.
- Two more checks, 2.3 and 2.5, were each reported once as failed and then fixed. So 18 of the 23 checks never reported a problem.

**Do not cut checks from this alone.** The 20 questions were fairly easy, and these numbers are for v1. P8's production review is the better place to count.

## Options

| Option | What changes | Cost |
|---|---|---|
| A. Smallest useful version | E13 and E14 in `validate-evaluator.md` | About 150 tokens |
| **B. Recommended** | A, plus E15 and E16 in `eval-ci.md` | About 280 tokens |
| C. Everything that fits | B, plus E17 in `trace-analysis.md` | About 305 tokens |
| D. Nothing | Keep the source note for reference | None |

The tokens are added to reference files that load only when needed, so the two `SKILL.md` files do not grow.

## Decisions for the owner

1. **Which items to apply?** Recommendation: option B.
2. **How should EvalOpt rank as a source?** Recommendation: the same tier as the webinar and X threads, so the book wins any conflict and nothing is stronger than "should". The items above stay at "may".
3. **When?** Recommendation: after the P5 session has finished its own edits.

Applying any item also needs `V-nn` entries in the skill's `SOURCES.md` and id legend, and a small change to `.work/strength_lint.py`, which does not recognise `V` ids yet.
