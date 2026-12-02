# Chapter 5: Implementing Automated Evaluators

> Reference layer for `data-agent-selfcheck` (Mode A) and `data-agent-evals` (Mode B). Paraphrased from *Evals for AI Engineers* (Shankar & Husain), Ch. 5. Rule ids in brackets point to `.work/analyze/rules.tsv`. Strength words (must / should / may / heuristic) follow the book; do not upgrade them.

## Core Idea
If a significant failure persists under clear instructions, try designing two metrics for it. One compares the output with a reference. The other checks it without a reference. For an objective check, report how often the measured condition held. Where interpretation matters, give a judge one criterion and validate it against human labels. To estimate a population pass rate from an imperfect judge, use its held-out TPR/TNR to correct the observed rate and report the uncertainty. [B05-005, B05-006, B05-013, B05-018, B05-040, B05-044]

## Frameworks Introduced
- **Fix ambiguity first, then measure generalization** (Three Gulfs applied to eval targeting)
  - When to use: right after error analysis, before writing any evaluator.
  - How: (1) label each failure mode Specification (instructions were vague or missing) or Generalization (instructions were clear and the model still failed). (2) Specification items get a prompt edit; unstated preferences such as concision get written into the prompt, and an evaluator is built only if the model still ignores them. (3) Obvious tool-spec gaps (e.g., no reschedule tool) are fixed directly. (4) Evaluators go to what remains. [B05-001, B05-002, B05-003, B05-004, B05-005]
  - Why it works: evals cost time to build and maintain, and an eval on an underspecified task scores the model's ability to guess intent, not its robustness.
- **Reference-based vs reference-free metric pair**
  - When to use: for every significant generalization failure; try to design one of each. [B05-006]
  - How: reference-based = curate inputs with an ideal output free of the failure (query + ideal SQL with every constraint), then score closeness. These metrics help during iterative development and often feature in CI checks. Reference-free = state intrinsic properties or rules tied to the failure and check adherence; can run on new unlabeled data at scale, even online. Either kind may add executability checks. [B05-007, B05-008, B05-009, B05-010]
- **Code vs LLM-as-judge selection**
  - Implement a check dedicated to the failure it measures. Code suits an objective condition such as a parse error or an invalid field. A judge can interpret evidence for a criterion such as faithfulness [B05-012, B05-013, B05-014]. Use a different model for the judge than for the agent (should) [B05-015]. Validate the judge against human labels [B05-017]. ADAPTATION — If only the agent’s model is available, record the departure and use those labels to check whether the model favors its own work.
- **Four-part judge prompt**: name one criterion, define its Pass and Fail boundaries from observed failures, and show clear examples on both sides, preferably from human-labeled training cases [B05-018, B05-019, B05-020]. Specify a consistent machine-readable verdict format (should) [B05-021]. A typical JSON response gives a short reason followed by the answer.
- **Judge development as classifier training** (prompt edits replace gradient descent, so overfitting and leakage still apply)
  - Develop the prompt using separate training and dev sets. Freeze the judge before evaluating it on held-out test cases. Keep those results out of prompt tuning. As data or models change, recheck alignment using fresh labels. [B05-023, B05-024, B05-025, B05-056]
- **Iterative refinement loop** (6 steps): baseline prompt → run on the full dev set → compute TPR/TNR vs human labels → read false passes and false fails → revise wording or swap examples → rerun on the same dev set. [B05-030, B05-031, B05-032, B05-033]
  - Failure mode: tuning against dev and then quoting dev numbers as the judge's accuracy (see Anti-patterns).
- **Estimating true success rate with an imperfect judge** (4 steps): test-set TPR/TNR → `p_obs = k/m` on unlabeled traces → Rogan-Gladen correction, clipped to [0,1] → bootstrap 95% CI. (Figure 5-2, not in extracted text). [B05-039, B05-040, B05-042, B05-044]
- **Putting It Together workflow**: choose metrics for the failures in the taxonomy. Aggregate a code check directly for the property it measures. Validate every judge on held-out labels and revisit its alignment as the system changes. Rogan–Gladen and the bootstrap apply when estimating population success from that judge's predictions. [B05-059, B05-060, B05-061, B05-040, B05-044]

## Key Concepts
- **Reference-free metric**: checks inherent properties or rule adherence with no golden answer.
- **Reference-based metric**: compares output to a curated golden output.
- **Executability check**: tests whether output works (SQL runs on a test DB and returns plausible rows; tool calls simulate consistently), not only whether it reads right. [B05-010]
- **Position / verbosity / self-enhancement bias**: a judge favoring an answer by slot order (Zheng et al. 2023 report ~26% of GPT-4 pairwise judgments), by length, or because it came from the judge's own model. [B05-017]
- **TPR**: share of human-labeled Pass items the judge calls Pass (Pass is the positive class). **TNR**: share of human-labeled Fail items it calls Fail. [B05-031]
- **p_obs**: k judged Pass out of m unlabeled traces.
- **Rogan-Gladen correction**: `θ̂ = (p_obs + TNR − 1) / (TPR + TNR − 1)`, clipped to [0,1]; with TNR = 1 it reduces to `p_obs / TPR`.
- **Bootstrap CI**: resample the N test (label, prediction) pairs with replacement B times, recompute TPR*/TNR* and θ̂*, take the 2.5th/97.5th percentiles; `p_obs` stays fixed. [B05-044] ADAPTATION — Before using the lower bound to gate the wider stream, account for sampling error in the scored batch as well, or report that the evidence is insufficient (should) [B05-048].
- **judgy**: the authors' numpy-only estimator library.

## Mental Models
- An evaluator estimates **prevalence**, the share of traces that exhibit its failure mode. [B05-069]
- Think of a judge as **a classifier you train with prose**: the training split is the few-shot pool, dev is your validation set, test is your untouched holdout. [B05-023, B05-024, B05-025]
- Prefer **code** where it applies (heuristic): it is fast, cheap, deterministic and interpretable, and works both reference-free (length limits) and reference-based (extract a value, compare to a gold set). Reach for a judge when code cannot capture the criterion, and budget for its bias, inconsistency and inference cost by investing in prompt design, clear criteria and calibration to humans. [B05-071, B05-063]
- **Judge quality affects uncertainty.** A small denominator, `TPR + TNR − 1`, makes the corrected rate sensitive to noise in calibration. In the special case TNR = 1, the correction scales the observed rate by `1/TPR`. At low TPR a small change in this estimate can widen the interval considerably. Improving TPR can help narrow it. [B05-047]
- Use **the CI lower bound vs your threshold**, weighted by the cost of being wrong, as the decision variable. [B05-048]

## Anti-patterns
- **Building evals for things the prompt never asked for** or for underspecified tasks: you measure mind-reading. [B05-002, B05-003]
- **Ungrounded metrics**: an evaluator not anchored to the human-defined failure criteria yields meaningless numbers. [B05-011]
- **Trusting raw judge scores**: the biases above are systematic; prompts and validation must control for them. [B05-017]
- **Vague criterion** ("is this email good?") instead of one scoped failure. [B05-018]
- **Open-ended ratings or feedback** from a judge: harder to supervise and align; binary outputs keep alignment tractable when judges are not fine-tuned. [B05-016]
- **No examples in the judge prompt**: the book names this the most common judge mistake; behavior turns vague or inconsistent. [B05-051, B05-020]
- **Several criteria in one Pass/Fail** (tone + correctness + next steps): ambiguous and hard to debug; split them. [B05-052]
- **Skipping alignment**: off-the-shelf judges may be fine for broad, familiar metrics such as sentiment polarity, but product-specific "vibe" criteria (luxury-client tone, listing-summary completeness, tool-call justification) need alignment work. [B05-053, B05-066]
- **Leakage**: a trace used as a few-shot example also sits in the alignment eval set, inflating TPR/TNR. [B05-054, B05-024]
- **Reporting dev accuracy, or no holdout at all**, as the judge's real performance. [B05-055]
- **Prompt tuning alone as proof of trust**: measure the frozen judge's accuracy against human labels. Apply the correction when estimating a population pass rate from judge labels. [B05-059, B05-040]
- **Context-free labelers** (people or LLMs without application context). [B05-038]
- **Correcting with a near-chance judge**: when `TPR + TNR − 1` approaches zero, small errors in the estimated rates can dominate the result. Avoid applying the correction (should) [B05-041].
- **One-off alignment**: data drifts, new failures appear, model updates shift behavior. [B05-056, B05-061]
- **Averaging diversity over every pair**: dilutes the comparison you care about and hides near-duplicates. [B05-050]

## Code Examples
Standard-library example for a frozen binary judge. The calibration inputs are labels and predictions for the same held-out cases in the same order.

```python
from collections import Counter
from fractions import Fraction
from random import Random
from statistics import quantiles


def corrected_pass_rate(human, judge, prod_judge, n_boot=20_000, min_denom=0.05, seed=0):
    """Return (corrected pass rate, lower bound, upper bound). Pass is 1."""
    if len(human) != len(judge) or len(prod_judge) == 0:
        raise ValueError("need paired calibration cases and production verdicts")
    if (set(human) | set(judge) | set(prod_judge)) - {0, 1}:
        raise ValueError("expected binary labels and predictions")
    pairs = list(zip(human, judge))
    observed = sum(prod_judge) / len(prod_judge)
    cutoff = Fraction(str(min_denom))

    def estimate(sample):
        counts = Counter(sample)
        passes = counts[1, 1] + counts[1, 0]
        fails = counts[0, 0] + counts[0, 1]
        if not passes or not fails:
            return None
        tpr = Fraction(counts[1, 1], passes)
        false_pass_rate = Fraction(counts[0, 1], fails)
        separation = tpr - false_pass_rate
        if separation <= 0 or separation < cutoff:
            return None
        adjusted = (observed - false_pass_rate) / separation
        return min(1.0, max(0.0, adjusted))

    point = estimate(pairs)
    if point is None:
        raise ValueError("calibration needs both classes and sufficient judge separation")
    rng = Random(seed)
    estimates = []
    for _ in range(n_boot):
        replicate = estimate(rng.choices(pairs, k=len(pairs)))
        if replicate is not None:
            estimates.append(replicate)
    if not estimates:
        raise RuntimeError("no usable bootstrap resamples")
    if len(estimates) == 1:
        return point, estimates[0], estimates[0]
    cutoffs = quantiles(estimates, n=40, method="inclusive")
    return point, cutoffs[0], cutoffs[-1]
```
- **What it demonstrates**: Steps 1-4 end to end. Skipping degenerate resamples and refusing when the denominator is below 0.05 mirror the book's reference implementation; the prose only says a near-zero denominator makes the correction unusable. [B05-041, B05-042, B05-044, B05-045]

## Reference Tables

**ADAPTATION — candidate metrics for an analytics agent.** The two columns use different evidence for the same failure. An invariant or a small fixture measures only the behavior it exercises. [B05-006, B05-007, B05-009, B05-012]

| Observed failure | Reference-based measure | Reference-free measure |
|---|---|---|
| Attaching account tags multiplies invoice revenue | On a labeled fixture with a two-tag customer, compare the reported total with the ledger total | For a tag-enrichment join that should preserve paid invoices, compare per-invoice amounts before and after enrichment |
| An incomplete reporting day is described as a full day | Compare the report's completeness label with an analyst's label on archived snapshots | Give a dedicated judge the data watermark, reporting window and answer. Ask whether the narrative correctly states how much of the day is covered |
| Ranking ignores the requested tie-break | On a fixture with tied totals at the cutoff, compare returned IDs in order with expected IDs | Within returned ties, check the requested secondary order. This check covers visible ordering only |

**Judge data splits.** Shares below are illustrative. [B05-026, B05-027, B05-028, B05-029]

| Split | Share (heuristic) | Role | Rule |
|---|---|---|---|
| Train | 10-20% | few-shot candidate pool | keep demos few; gains often plateau at 1-8 examples and more can hurt or overflow context |
| Dev | 40-45% | scored after every prompt edit | never in the prompt |
| Test | 40-45% | alignment measured only after the prompt is final | not looked at during development |

Dev and test each ideally hold 30-50 Pass and 30-50 Fail, even if that over-represents rare failures. Source labels: one trusted domain expert labels ~100-200 traces (no IAA to measure, so most efficient); if that is not feasible, refine the rubric on a 20-50 collaborative set until agreement is high, then one person labels the rest, giving a gold-standard set ready to split.

**Effect of judge quality on the corrected estimate** (Table 5-4; High > 0.85, Low < 0.7; the 0.70-0.85 band is not defined in the book) [B05-043]

| TPR | TNR | Effect |
|---|---|---|
| High | High | accurate, tight CI |
| High | Low | judge passes real fails, so the correction pulls the estimate down; CI wider |
| Low | High | judge fails real passes, so the correction pushes it up; CI wider |
| Low | Low | unreliable, very wide CI: fix the judge before concluding |

**Group-wise metrics** (optional; when the agent emits several candidates per input) [B05-049, B05-070, B05-050]

| Metric | Definition | Book example |
|---|---|---|
| Success@k / Pass@k | share of problems where ≥1 of the top k is correct | Pass@5 for a code generator |
| Precision@k | correct items in top k ÷ k | 3 valid of 5 API calls → 0.6 |
| Recall@k | relevant items found in top k ÷ all relevant | 3 of 10 in top 3 → 0.3 |
| Cosine similarity to a reference | relevance beyond exact wording | — |
| AvgSimilarity = (1/\|P\|) Σ₍ᵢ,ⱼ₎∈P cossim(eᵢ, eⱼ) | lower = more diverse; P chosen on purpose | stylist: today vs the past 7 days |

When precision is high and recall is low, most top-ranked items are relevant, yet many relevant items fall outside the top k.

## Worked Example
**ADAPTATION — the daily revenue brief.**

1. **Clarify the report.** The warehouse loads through 14:00. An analyst asked for a day-over-day comparison but never specified complete days. Agree on a cutoff policy and put it in the instructions. Once a cutoff is specified, treating today's partial data as a finished day is a generalization failure. [B05-001, B05-005]
2. **Test SQL against a fixture.** Use a snapshot with invoices on both sides of the cutoff and compute the expected totals for matched windows. A separate reference-free check can compare the query's two time windows with the available data watermark. An executing query can still cover unequal windows. [B05-006, B05-007, B05-010]
3. **Evaluate the narrative.** Code can measure durations from timestamps. An independent judge can assess whether a claim about the whole day follows from partial data. If the brief also has a requirement about language for an operations audience, that can have a separate judge comparing the report's register with the audience's needs. [B05-013, B05-014, B05-064]
4. **Define the evidence for the completeness judge.** With a 14:00 watermark, “through 14:00 revenue is down” can Pass, while “we ended the day down” should Fail. Use clear labeled examples on both sides of the boundary. Add difficult cases when they clarify it. Choose a consistent machine-readable verdict format (should) [B05-021]. For example, the judge’s JSON can identify the claim and watermark in `reasoning`, then give Pass or Fail in `answer`. If an offline task needs severity levels, illustrate every level. [B05-020, B05-022, B05-065]
5. **Align.** Iterate on dev until TPR and TNR clear a cost-dependent bar (the book's example is >90%); separate TPR/TNR targets are often more actionable than one F1, which is an option when relative error costs are well defined. Start by hand so you can revise labels if the failure definition changes. An optimizer such as DSPy can follow. If stuck: stronger model, split the criterion into atomic judges, or add diverse edge-case training examples. [B05-034, B05-035, B05-036, B05-037]
6. **Estimate and decide.** Suppose the team wants at least 92% of briefs to describe partial days accurately, and its estimated 95% interval is 89–96%. The lower bound still allows a miss large enough to affect a staffing decision. More held-out labels can improve precision in TPR/TNR, or the team can improve and revalidate the judge before trusting a narrower interval. [B05-048, B05-046, B05-067]
7. **Illustrative arithmetic (ADAPTATION, our numbers):** test TPR 0.90, TNR 0.95, production p_obs 0.82 → θ̂ = (0.82 + 0.95 − 1)/(0.90 + 0.95 − 1) = 0.77/0.85 ≈ 0.906.

The book's thought experiment (50 labeled passes + 50 fails, true rate 80%) shows the raw rate sitting far below 80% at low TPR and above it at low TNR while the corrected line holds at 80%; Figures 5-3 and 5-4 are [figure not in extracted text].

## Key Takeaways
1. Fix specification failures in the prompt or tool set; spend evaluators on generalization failures. [B05-001, B05-002, B05-005]
2. Focus each evaluator on the failure it measures. Code can check a precise property. For an interpretive criterion, choose a judge model distinct from the agent’s (should) [B05-015]. If only the agent’s model is available, record the departure and check its verdicts against human labels for self-preference (ADAPTATION). Use a binary verdict by default. A specific need for grading can justify an ordinal scale with an example at each level. [B05-012, B05-016, B05-022, B05-060]
3. Define one criterion from error analysis and show clear Pass and Fail cases, preferably from labeled training traces [B05-018, B05-019, B05-020]. Specify a consistent machine-readable verdict format (should) [B05-021]. One common JSON layout puts the supporting reason before the answer.
4. Keep train/dev/test disjoint, freeze before test, and never quote dev numbers as judge accuracy. [B05-023, B05-039, B05-055]
5. Do not report the raw judge pass rate as the true rate: correct it with test TPR/TNR and attach a bootstrap CI. [B05-040, B05-044]
6. Decide on the CI lower bound against the threshold and the cost of error. [B05-048]
7. Recheck alignment periodically on fresh labels. Track TPR/TNR and CI width. New failure modes can supply examples for all three splits. Running the same trace 3–5 times at a positive temperature can expose inconsistent interpretations. Targeted selection of traces may reduce labeling effort (Gligorić et al. 2024). [B05-056, B05-057, B05-058, B05-068]
8. Off-the-shelf judges aligned by prompting are the practical default; fine-tuning on human preference data (as Zheng et al. did) is rarely feasible early on. [B05-062]

## Connects To
- **Ch 1**: Three Gulfs model (Comprehension, Specification, Generalization) that decides what to evaluate.
- **Ch 2**: reference-free vs reference-based.
- **Ch 3**: error analysis and Example 3-1 supply the failure taxonomy and labeled traces.
- **Ch 4**: collaborative rubric and labeling that produce the gold-standard set split here.
- **Ch 6-8**: apply these evaluators to multi-turn conversations, retrieval, and tool use.
- **Ch 9**: reference-based metrics as CI checks.
- **External**: Rogan & Gladen (1978); MLOps monitoring; DSPy; judgy.

## Data-agent lens (ADAPTATION)
- ADAPTATION, Mode A. Use the SQL, tool trace and executed rows as evidence for individual checks across the four dimensions. Verify a user constraint by its SQL semantics. For “top 10 products by units sold,” grouping by product, sorting total units descending and applying `LIMIT 10` can satisfy the request. A limit alone does not establish the ranking. Parsing and execution evidence can support structural checks, while metric meaning and answer faithfulness need interpretation. [B05-010, B05-012, B05-013, B05-016]
- ADAPTATION, Mode A. Use explicit PASS/FAIL definitions [B05-019]. Use a model distinct from the agent’s for an offline judge (should) [B05-015]. Mode A departs from this default because the host checks its own answer. Record that departure and compare its decisions with human labels for signs of self-preference. During offline validation, repeating a judge call on the same trace can reveal an ambiguous rubric [B05-058].
- ADAPTATION, Mode A: check whether the SQL honors constraints the user stated. An unspoken preference needs clarification before it can become a criterion. An open N-class failure blocks reporting. If only T-class failures remain, report the value and name the failed checks. If all checks pass, report the value. [B05-005, B05-048]
- ADAPTATION, Mode B. Report deterministic checks directly, e.g., the number of SQL statements that parsed divided by the number tested. For a judge, use disjoint training, dev and test cases. One possible allocation is 15% / 42.5% / 42.5%. Aim for 30–50 positives and 30–50 negatives in each of dev and test. Refine on dev, freeze, then measure held-out TPR/TNR. When estimating a production pass rate from this imperfect judge, apply Rogan–Gladen and report a bootstrap interval. [B05-023, B05-026, B05-027, B05-030, B05-039, B05-040, B05-044]
- ADAPTATION, Mode B: enforce leakage guards mechanically, e.g., a split manifest keyed by trace-ID hash that fails the run if a few-shot trace appears in dev/test. [B05-024, B05-054, B05-055]
- ADAPTATION, Mode B: for text-to-SQL, pair golden-SQL AST comparison with result-set comparison by executing both queries; the book implies execution checks but does not spell out result equality. [B05-007, B05-010]
- ADAPTATION, Mode B: if the agent proposes several candidate queries, Pass@k and Precision@k can summarize their correctness. [B05-049]
- ADAPTATION, Mode B: judges for analysis narratives (faithfulness to the query result, summary completeness) are product-specific criteria and need the full alignment path. [B05-053, B05-066]
