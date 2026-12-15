# Review: `feat/concept-eval-adjudication` (`d153597`)

**Your request (verbatim):** "review 一下 feat/concept-eval-adjudication 这个分支"

**Verdict: do not merge yet. Fix findings 1 to 3 first.** The main rule works: one wrong extra claim fails an otherwise correct answer, and I found no wrong answer that passes. But the program also fails a correct answer that the branch itself lists as a pass.

The branch adds one commit with 28 files under `prototypes/metric_definition_benchmark/`. It does not touch Mode A or Mode B. All the data in it is made up.

## What the program does

A person reads an answer and lists its claims as labels, such as `O.in` ("the official definition counts it"). The program looks up each label in a table and returns PASS, FAIL or REVIEW. It does not read the answer text. So the person does the hard part, and the result is only as good as the labels.

## Findings

| # | Severity | Finding | Does the fix serve a lightweight evaluation skill? |
|---|---|---|---|
| 1 | Fix before merge | A correct official-definition answer fails | Yes. Rejecting right answers makes the result useless |
| 2 | Fix before merge | A new question can get the opposite verdict with no error | Yes, if you plan to add questions |
| 3 | Fix before merge | The approved sample answers are never run through the program | Yes. This is why finding 1 was missed |
| 4 | Should fix | The rule table is not checked against the SQL | Yes, if a rule or the SQL changes |
| 5 | Should fix | Answers that give only a reason are treated unevenly | Small |
| 6 | Minor | Eight code changes that break behaviour pass all tests | Small |
| 7 | Minor | No instructions for a legitimate change. The docs and comments are in Chinese, and your rule asks for English | Small |

### 1. A correct official-definition answer fails

`evidence/rubrics.json` lists this answer as a pass for `official`: "算。即便候选全部被拒，这个 query_id 也计入一次。" The README defines `blocked.in` as "全拒计入", so a careful reader adds that label:

```text
official  O.in + O.unique + blocked.in  ->  FAIL  "A1 有候选且全拒时没有保留位置"
official  O.in + all_blocked            ->  FAIL
both      O.in + A.out + all_blocked    ->  PASS
```

The program applies the dashboard rule to a question about the official definition. In my blind test, two of three annotators used `blocked.in` here, and both got FAIL.

**Fix:** give `blocked.in` and `empty.out` a scope (dashboard or official). Do not treat a restated question premise (`all_blocked`) as a dashboard claim.

### 2. A new question can get the opposite verdict with no error

`adjudicate.py` uses fixed question ids. Only `rebuild`, `empty` and `probe_why` need an explanation. Every saved question except `empty` is judged with the records of `q20`, where all candidates are blocked (lines 55 and 159).

- I copied `rebuild` under a new id. The bare answer "不算" changed from FAIL to PASS.
- I added a question with one allowed and one blocked candidate. The correct label `A.in` got FAIL, and the wrong label `A.out` got PASS.

**Fix:** store the query id and "needs an explanation" with each question, and stop with an error if either is missing.

### 3. The approved sample answers are never run

The report says that the veto rule applies to all the samples. Only the 29 rows in `examples.json` are run. The pass and fail answers in `rubrics.json` are only checked for being present. A reviewer swapped a pass and a fail there, refreshed the hash, and every check still passed.

**Fix:** add labels to the `rubrics.json` answers and run them too.

### 4. The rule table is not checked against the SQL

The table in `judge()` is written by hand. If the SQL starts to count previews, `q50` enters the numerator, but the program still fails "preview also counts". The table and the SQL agree today. The gap is that nothing would warn you if they stopped agreeing.

**Fix:** add one test that compares the table with the executed SQL and the official member list.

### 5. Answers that give only a reason

The README sends these to REVIEW when the conclusion is unclear. `C1.some` alone gets REVIEW, but the stronger reason `all_blocked` alone gets FAIL. `O.unique` alone on `official` also gets FAIL.

### 6. Test gaps

I made 79 small breaking changes to `adjudicate.py` and refreshed the hash each time. The tests caught 69. Two of the other 10 cannot change a verdict today. The remaining 8 are real gaps. The two that matter most:

- `O.out` can be marked true, so an answer that says both "counts" and "does not count" would pass.
- A history of `["block", "grant"]` can be read wrongly, because the tests always put `grant` first.

The others are input checks (unconfirmed or blank labels, extra fields, wrong scope, unknown question id) and the query id shown as evidence.

## What works

- All 20 tests pass on Python 3.14.4 and 3.9.6. `demo.py --check` passes, and the report regenerates byte for byte.
- `open_hit` plus `preview_hit` fails. An unknown extra claim goes to REVIEW.
- A reviewer tried every combination of up to 5 labels on the 8 questions and found no false PASS.
- The dashboard verdicts match the real SQL for all 15 allow/block histories of up to 3 candidates.
- Git reports no conflict with the current `feat/v1-distill`, and the documentation links work.

## Blind annotation test

Three model annotators labelled 55 answers without seeing the expected results: the 29 examples and 26 more from `rubrics.json`.

| Annotator | Examples | Rubric answers |
|---|---|---|
| A | 29/29 | 24/26 |
| B | 29/29 | 23/26 |
| C | 29/29 | 23/26 |

- All three got the same verdict on 54 of 55 answers. The exception is finding 1.
- Two wrong answers went to REVIEW instead of FAIL for all three. That is the safe direction, and the README allows it.
- **Limit:** the annotators are Claude models, not people. The answers are short, and the same project wrote them. This does not show that real answers can be labelled reliably.

## Before you merge

Your checkout has an older, untracked copy of this folder. Seven of its files differ from the branch, so Git will refuse to merge or switch until you move that copy. It also holds four files that the branch does not have: `discussion.md`, `sql-only-discussion.md`, `walkthrough.md` and `evidence/verification.txt`. Keep those if you want them.

## Recommendation

1. Let Codex fix findings 1 to 5 on this branch. They are small.
2. Do not add a second made-up metric. More made-up questions cannot show whether this helps.
3. Next, test whether two people label the same 10 to 20 real answers in the same way. If they do not agree, the program cannot help.

## How this was checked

I ran the code, the breaking changes and the reproductions of findings 1, 2, 4 and 5 in a scratch copy. Two reviewers worked separately, one on wrong verdicts and one on use and extension. The rubric swap in finding 3, the search for a false PASS, and the 15 histories are their results, and I did not repeat them. An earlier Claude session approved this commit for made-up development data only. I did not rely on that approval.
