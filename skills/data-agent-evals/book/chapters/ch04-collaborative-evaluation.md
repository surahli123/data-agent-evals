# Chapter 4: Collaborative Evaluation Practices

Strength tags: **must / should / may / heuristic**, as the book states them (critic-corrected). Rule ids are in brackets.

## Core Idea
Error-analysis labels (Ch 3) are only as reliable as the people assigning them; their noise flows into failure-mode counts, judges and decisions. Either name one trusted expert as the single source of truth, or run a loop of per-criterion rubrics, independent labels, chance-corrected agreement and rubric-fixing alignment sessions. Criteria drift as the team sees more data and people revise earlier labels, so rubrics must evolve too (must) [B04-001].

## Frameworks Introduced
- **Benevolent dictator model** (term borrowed from open-source governance): one principal domain expert's verdict is ground truth. Examples: a psychologist for a mental-health assistant, a lawyer for legal-document AI, a founder in a small startup.
  - First question: do you need several annotators at all? In small and mid-sized companies one expert is often the more effective choice (heuristic) [B04-002]. What decides it is whether authority can really be delegated to one person, not headcount. A single expert can clear the labeling bottleneck, but this is not always feasible or appropriate (heuristic) [B04-009].
  - When to use: a trusted authority exists, the criteria sit inside their expertise, and the labeling volume fits one person (should) [B04-003]. In short: narrow domain, clear criteria, an expert with time. Move to the collaborative workflow when subjectivity, complexity or scale call for several views (should) [B04-057].
  - How:
    - Keep the expert in trace review throughout, so preferences they could not articulate in advance come out (should) [B04-004].
    - A solo developer should recognize the limits of their expertise and regularly test assumptions against user feedback (should) [B04-005]. If leadership acts as the expert, confirm its calls reflect what users need, not personal taste (must) [B04-006].
    - Avoid casting yourself, or a handy stand-in such as your manager, as the expert by default; the book warns this can be a recipe for disaster (should) [B04-007].
  - Why it works: opinions across an organization conflict and cannot all be satisfied; one arbiter removes the conflict. It is also fast and simple, and the expert gains a stake in the product and tends to champion it (heuristic) [B04-062].
  - Limits: bring in several annotators when the work exceeds one expert’s range, stakeholders dispute the criteria, or you need to demonstrate rigor and impartiality (should) [B04-008].
- **Nine-step collaborative annotation workflow** (Figure 4-1 groups these into phases [figure not in extracted text]; the steps themselves are complete in the text):
  1. Assemble two or more annotators with domain expertise or a stakeholder view; settle roles and scope at the start (should) [B04-013]. Larger organizations may draw people from engineering, product, legal and support (may) [B04-060].
  2. Draft one rubric per criterion: a working definition plus a few Pass/Fail examples, often formalized from failure modes found in error analysis (should) [B04-014].
  3. Pick a shared set of 20-50 representative traces relevant to the criteria, and include borderline and ambiguous ones on purpose (should) [B04-015]. Agreement on easy cases with disagreement on hard ones means the rubric needs work.
  4. Label independently, with no discussion during labeling (must) [B04-016].
  5. Compute IAA for each criterion separately. Low agreement flags a vague or variously read rubric; only high-agreement criteria move on (should) [B04-017].
  6. Hold alignment sessions on one criterion at a time; mixing, say, factual accuracy with tone confuses the discussion (must) [B04-012].
  7. Revise each rubric after every discussion: sharper definitions, better examples, adjusted criteria (should) [B04-059].
  8. Repeat on fresh examples until each criterion you care about reaches acceptable agreement, typically Cohen's κ ≥ 0.6 (should) [B04-018].
  9. Finalize the rubrics and a consensus "gold standard" set. The set helps verify that reviewers can apply the rubric consistently and supplies ground truth for LLM judges (should) [B04-019]. Use the same labels to measure how well the system performs and whether it improves (should) [B04-061].
  - Labeling several criteria (correctness, tone, completeness) in one pass is fine and common (may) [B04-010]. But measure agreement per criterion, never as one pooled score, which hides which rubric is broken (must) [B04-011].
- **Alignment session protocol**:
  - Before the session, choose an impartial moderator, calculate and circulate agreement scores for each criterion, and flag the cases where labels differ (must) [B04-034]. Write a summary of every disputed trace with each annotator's label and notes, and let the IAA numbers choose the focus criterion (should) [B04-035]. The moderator should be a non-annotator who knows the product, e.g. a project lead or someone from a neighboring team (should) [B04-036].
  - Purpose: learn why readings diverged and fix the rubric, not force agreement on old labels (should) [B04-037].
  - Per disagreement, three questions (should) [B04-038]: (1) What did each annotator think? Each explains, uninterrupted. (2) Where does the rubric fail? Name the exact word, phrase or gap. (3) What forward-looking change would make future annotators agree?
  - A short timebox, often around five minutes, can help the group cover more cases. Record unresolved questions for a later discussion (heuristic) [B04-039].
  - If annotators acted in good faith and each reading is defensible, the disagreement is a rubric gap, not an annotator error (heuristic) [B04-067].
  - Escalation: when discussion cannot settle it, a project lead or senior domain expert makes a binding call, which is documented and added to the rubric (should) [B04-048]. Persistent disagreement often signals a poorly defined criterion or genuinely different annotator values; surface either (heuristic) [B04-049].
- **Techniques for Improving the Rubric** (five repair moves):
  - *Clarify wording*: vague or overloaded terms drive most disagreements (heuristic) [B04-064]. State explicit Pass/Fail boundaries (should) [B04-040]. You may list, per user segment, which content types count as Pass, admitting borderline content only when it is tied to that segment's goal (may) [B04-065].
  - *Add examples*: turn each surfaced edge case into a concrete Pass/Fail example; examples often beat abstract definitions (should) [B04-041].
  - *Add decision rules*: explicit if/then rules for recurring tricky situations (should) [B04-042].
  - *Split the criterion*: when people agree on one aspect and disagree on another, consider separate criteria with separate IAA (may) [B04-043].
  - *Acknowledge irreducible ambiguity*: for true borderline cases, document the ambiguity and set a tiebreaker default (should) [B04-044].
  - Pre-labeling audit of a draft rubric: how are mixed responses labeled? What does the vague key term concretely require? Is one relevant detail enough, or must the whole response fit? Is a neutral, generic response different from a mismatched one? (heuristic) [B04-063]

## Key Concepts
- **Inter-annotator agreement (IAA)**: how consistently different people apply the same rubric to the same items.
- **Po / Pe**: observed share of identical labels / chance agreement from each rater's own label mix; kappa corrects Po for Pe.
- **Criteria drift**: what "good" means shifts as the team understands users and edge cases better.
- **Gold-standard dataset**: human reference labels for validating a judge. One trusted expert can supply them directly. A team can establish them by applying its agreed rubric after alignment. [B04-003, B04-019, B05-029]
- **Groupthink**: agreement produced by discussion before labeling; it measures coordination, not rubric clarity.

## Mental Models
- **Label together, measure separately**: one labeling pass may cover many criteria, but IAA and alignment are per criterion [B04-010, B04-011].
- **Peers versus truth**: Kappa answers "do two peers read the rubric the same way?" Once gold labels exist, judge-vs-gold is classification with a direction. Judge Pass / human Fail is a false positive (lenient judge, bad outputs slip through); judge Fail / human Pass is a false negative (strict judge, good outputs sent to needless review). Diagnose each direction separately (should) [B04-066].
- **Human agreement is a soft ceiling**: if humans agree at κ = 0.7, do not expect a judge to reliably beat that, since its yardstick is itself noisy; keep human IAA in view when judging evaluator performance (heuristic) [B04-024].
- **Skew rises as quality rises**: chance agreement is about 50% with an even Pass/Fail mix and about 82% when 90% of traces Pass (0.9×0.9 + 0.1×0.1), so raw agreement says less and less as the system improves (heuristic) [B04-068].
- **Facts agree more readily than judgments**: factual criteria tend to reach high agreement; tone, persona fit and "appropriateness" often do not. Consider splitting a low-agreement compound criterion into parts measured separately (heuristic) [B04-026].

## Anti-patterns
- **Percent agreement alone**: teams celebrate 90% when chance gives about 80%. Always add Cohen's κ or a suitable alternative, especially when labels lean Pass (must) [B04-020].
- **Labeling more while κ is low**: if κ is well under 0.6, stop and study the traces annotators disagreed on (must) [B04-025].
- **Kappa for judge vs gold**: hides leniency vs strictness. Use precision, recall and true/false positive rates instead (must) [B04-033].
- **Majority vote as rubric repair**: a 2-1 vote settles one trace and teaches nothing. Vote only as a last resort to finalize labels once the rubric is stable (must) [B04-045].
- **Adversarial sessions**: arguing over who was right. Frame disagreement as information about the rubric (must) [B04-046].
- **No change log**: record every rubric change and why; future annotators need it (must) [B04-047].
- **Skipping independent annotation**: with several annotators, first labels must be independent; avoid long discussion of traces or rubric beforehand (not relevant to the single-expert model) (must) [B04-051]. Clarity test: would a newcomer holding only the rubric read it the same way? Coordinated agreement is groupthink, not evidence (heuristic) [B04-058].
- **Vague first rubric**: low first-round agreement and frustrated annotators. Put clear definitions and a few concrete examples in before labeling (should) [B04-052]. Some gaps cannot be foreseen; the loop closes them (heuristic) [B04-071].
- **Ignoring temporal drift**: after hundreds of traces, annotators often become stricter or more lenient. Periodically relabel the 10-15 trace anchor set and adjust labels if needed (should) [B04-053].
- **Synthetic-annotator collusion**: high κ between humans who share an LLM assistant reflects the model agreeing with itself, so treat it as misleading (heuristic) [B04-054].
- **Relitigating past labels**: ask "which rubric change would have made us agree here?", not "should this have been Pass?" (should) [B04-055].
- **Premature ordinal scales**: people disagree on what separates a 3 from a 4. Start with binary Pass/Fail; add granularity only for a specific need such as ranking acceptable responses (should) [B04-029].
- **Discarding the gold set once a judge exists**: keep gold data and rubric docs for judge validation, fine-tuning, methodology audits and future rubric iteration (must) [B04-050].

## Code Examples
Own minimal code (not the book's listing). Kappa follows the book's stated edge-case behavior.
```python
from collections.abc import Mapping


def cohen_kappa(a, b):
    """Two raters, same items in the same order, categorical labels."""
    if len(a) != len(b):
        raise ValueError("Cohen's kappa needs complete overlap")
    n = len(a)
    if n == 0:
        return 1.0  # book's convention for an empty set
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    if pe == 1.0:
        if po == 1.0:
            return 1.0
        raise ValueError("Pe == 1 but Po < 1: inspect the labels")
    return (po - pe) / (1 - pe)

def judge_vs_gold(judge, gold, pos="Pass"):
    """Match case IDs before scoring. For ordered label lists, IDs are positions."""
    if isinstance(judge, Mapping) != isinstance(gold, Mapping):
        raise ValueError("supply two case-ID mappings or two aligned label sequences")
    if not isinstance(judge, Mapping):
        judge, gold = dict(enumerate(judge)), dict(enumerate(gold))
    missing = [case for case in gold if case not in judge or judge[case] is None]
    unexpected = [case for case in judge if case not in gold]
    unlabeled = [case for case, label in gold.items() if label is None]
    if missing or unexpected or unlabeled:
        raise ValueError(f"missing predictions: {missing}; unexpected case IDs: {unexpected}; "
                         f"missing gold labels: {unlabeled}")
    pairs = [(judge[case], gold[case]) for case in gold]
    tp = sum(j == pos and g == pos for j, g in pairs)
    fp = sum(j == pos and g != pos for j, g in pairs)  # too lenient
    fn = sum(j != pos and g == pos for j, g in pairs)  # too strict
    tn = len(pairs) - tp - fp - fn
    rate = lambda x, y: x / (x + y) if x + y else None
    return {"precision": rate(tp, fp), "recall_tpr": rate(tp, fn),
            "fpr": rate(fp, tn), "false_pass": fp, "false_fail": fn}

# Two reviewers check the metric definition in the same twelve SQL reports.
analyst = ["P"] * 9 + ["F"] * 3
steward = ["P"] * 8 + ["F", "P", "F", "F"]
assert round(cohen_kappa(analyst, steward), 2) == 0.56
```
- **What it demonstrates**: chance-corrected peer agreement [B04-032] versus directional judge-vs-gold metrics [B04-033, B04-066].

## Reference Tables
**Interpreting κ.** Landis & Koch (1977) name descriptive bands for kappa. For an evaluation decision, use the purpose-specific targets below. A value of 1 denotes complete agreement, while 0 denotes the agreement expected by chance. A negative value can indicate that reviewers read a criterion in opposite ways (heuristic) [B04-070].

**Agreement bar by purpose**

| Use of labels | Target |
|---|---|
| Default before trusting labels | κ ≥ 0.6; below that the rubric probably needs work (should) [B04-021] |
| Rubric iteration (split/merge failure categories) | κ ≈ 0.5 workable (should) [B04-022] |
| Validating an LLM judge | κ ≥ 0.6 (should) [B04-022] |
| Model training or regulatory reporting | κ ≥ 0.7 (should) [B04-022] |
| Subjective tasks, reality check | κ ≥ 0.6 is very hard; ≈ 0.4 is already meaningful progress (heuristic) [B04-023] |

**Which metric**

| Setup | Metric | Formula / note |
|---|---|---|
| 2 raters, binary/categorical, complete overlap | Cohen's κ (should) [B04-032] | (Po − Pe)/(1 − Pe); binary Pe = P_Pass,1·P_Pass,2 + P_Fail,1·P_Fail,2. Requires both raters on the same full item set (must) [B04-069] |
| 3+ raters on the same traces | Fleiss's κ (should) [B04-027] | (P̄o − P̄e)/(1 − P̄e); P̄o = mean per-item agreement, P̄e from the pooled label mix; > 0.6 substantial |
| Ordinal labels (e.g. 1-5) | Weighted κ, often quadratic weights (should) [B04-028] | (Po(w) − Pe(w))/(1 − Pe(w)); quadratic: 1-vs-5 costs 16× a 1-vs-2 |
| Missing labels, many raters, mixed scales | Krippendorff's α (should) [B04-030] | 1 − Do/De, using only label pairs that exist. ≥ 0.8 reliable, 0.67-0.8 tentative; data clearing κ 0.6 can miss α 0.8 (heuristic) [B04-031] |
| LLM judge vs gold labels | Classification metrics, not κ (must) [B04-033] | precision, recall, TPR/FPR |

## Worked Example
**ADAPTATION — labeling a business metric.** Two reviewers independently check whether twelve SQL reports use Finance's definition of monthly refund rate. In the labels above they agree on eight passes and two failures. Each reviewer passes nine reports. Observed agreement is 10/12, chance agreement is (9/12)² + (3/12)² = 0.625, and κ is about 0.56. They revisit the disputed traces before using these labels to validate a judge. [B04-016, B04-021, B04-022]

One query assigns a January payment refunded in February to February. Both reviewers can reproduce the count. They disagree because the draft rubric says “in the month” and leaves the date field unspecified. Finance defines this report by payment cohort, with refunds attributed back to the original payment. The reviewers add that definition and a cross-month example to the rubric. For the January report the payment belongs in January's denominator and, once refunded, in January's numerator. They record the decision and independently label fresh traces containing month-end payments. [B04-018, B04-040, B04-041, B04-047]

## Key Takeaways
1. Decide governance first: one real domain expert if authority can be delegated; the nine-step loop otherwise [B04-002, B04-003, B04-008].
2. For a team, collect independent labels and measure agreement separately for each criterion with a statistic suited to the raters and scale. Raw percent agreement alone can hide chance agreement [B04-011, B04-016, B04-020].
3. When κ is well below 0.6, pause labeling to examine disagreements and clarify boundaries or tiebreakers [B04-025, B04-040, B04-044].
4. Kappa is for human peers; score a judge against gold with directional classification metrics [B04-033].
5. A team finishing alignment should have a rubric that a newcomer can use, consensus labels, and a record of edge-case decisions [B04-056]. Keep these for later judge validation [B04-050].

## Connects To
- **Ch 3** supplies the failure modes that become draft rubrics. **Ch 5** builds LLM judges and calibrates them against this chapter's gold labels.

## Data-agent lens (ADAPTATION)
- **ADAPTATION, Mode A (runtime self-check)**: in `data-agent-selfcheck`, each of the 23 checks has a binary rubric. In Result sanity, test whether a key is unique when the metric assumes one row per entity. In Answer faithfulness, check whether the narrative covers the requested comparisons. Give each check its own PASS or FAIL [B04-026, B04-029, B04-043].
- **ADAPTATION, Mode A**: a working definition and examples of PASS and FAIL help clarify each check. Summing revenue amounts across currencies without conversion is an example of FAIL [B04-014, B04-041, B04-052].
- **ADAPTATION, Mode A**: document how the Metric definition rubric handles ambiguity. For example, a documented fiscal calendar can resolve “last quarter.” If two plausible definitions give materially different numbers, ask the user which to use when reachable. Otherwise state the assumption beside the value. Check 1.1 fails when the choice is neither clarified nor disclosed. An agreed tiebreaker can settle routine boundary cases [B04-042, B04-044].
- **ADAPTATION, Mode B (offline harness)**: a trusted domain expert can label gold traces alone when the scope and volume fit. No inter-rater statistic exists for that path. A solo owner should check assumptions about the metric against the people who use it [B04-003, B04-005].
- **ADAPTATION, Mode B**: for two people assigning binary labels to the same complete trace set, report Cohen's κ per criterion. Around 0.5 can be useful while revising the taxonomy. Aim for at least 0.6 for judge-validation labels. For other setups, choose a metric from the table above. An owner revisiting anchor cases can check personal drift [B04-011, B04-022, B04-053, B04-069].
- **ADAPTATION, Mode B**: if most SQL traces pass, chance alone can produce high agreement between reviewers. Report the applicable chance-corrected statistic in the team workflow. For either source of gold labels, score a judge's errors by direction. A false Pass can release a wrong number and a false Fail can send a sound result to review [B04-020, B04-066, B04-068].
- **ADAPTATION, Mode B**: if reviewers see the same LLM suggestion before labeling, their agreement may reflect that shared influence [B04-054].
- **ADAPTATION, Mode B**: retain the rubric, gold traces and edge-case decisions. The rubric history should explain each change so the team can revisit it after a schema or agent update [B04-047, B04-050, B04-056].
