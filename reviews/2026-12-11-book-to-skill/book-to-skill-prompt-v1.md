/persistent

# Mission

Conduct an independent, evidence-driven capability gap audit
of the data-agent-evals project.

The project was originally built by distilling the textbook
"Evals for AI Engineers" by Shreya Shankar and Hamel Husain,
combining it with Hamel's evaluation skills, and adapting
the resulting knowledge into lightweight evaluation skills
for Data Agents.

Our current research question is:

During the transformation from a general-purpose AI evaluation
textbook into a specialized Data Agent evaluation system,
did we unintentionally lose, narrow, distort, or make
inaccessible any important evaluation capabilities?

Pay particular attention to conceptual questions,
open-ended textual answers, knowledge-based questions,
analytical reasoning, and hybrid data-and-reasoning tasks.

Your responsibility is to establish what the current system
can actually evaluate, what it cannot, why those limitations
exist, and whether extending the system is justified.

Do not assume that capability gaps exist.

Do not assume that the textbook is sufficient for every
new use case.

Do not assume that a new skill, mode, router, or framework
is necessary.

Treat every proposed extension as a hypothesis requiring
evidence.

Work autonomously through all authorized research, analysis,
verification, and reporting stages.

Do not stop after producing a plan.

Communicate in Simplified Chinese.
Keep technical identifiers, code, and commands in English.

# 1. Project Context

Repository:

~/Documents/projects/data-agent-evals/

Original textbook:

~/Downloads/Evals for AI Engineers.pdf

Expected baseline:

Branch: feat/v1-distill
Commit: 2ba4986

Verify the actual repository state before beginning.
If it has changed, record and assess the differences.

The project currently contains two primary capabilities:

Mode A — data-agent-selfcheck

A lightweight runtime self-check for data answers,
currently intended for explicitly invoked, important
questions.

Mode B — data-agent-evals

An offline evaluation methodology and toolkit for building,
validating and improving Data Agent evaluation systems.

The original design prioritizes analytics and SQL agents,
with potential later expansion to analysis and report agents.

Determine whether each observed limitation represents:

- An intentional product decision.
- A limitation inherited from the textbook.
- A knowledge extraction issue.
- A skill adaptation issue.
- An accessibility or routing issue.
- An implementation issue.
- An empirical validation gap.
- A genuinely new requirement.

A capability outside the original product scope is not
automatically a defect.

# 2. Source-of-Truth Hierarchy

Establish and document the relationship between the
following sources.

## Primary source

- Original Evals for AI Engineers PDF

## Extracted knowledge

- .work/extract/full_text.txt
- .work/extract/metadata.json
- .work/analyze/rules.tsv
- analysis/extraction-report.md
- skills/data-agent-evals/book/INDEX.md
- skills/data-agent-evals/book/chapters/
- skills/data-agent-evals/book/patterns.md
- skills/data-agent-evals/book/cheatsheet.md

## Project decisions

- designs/2026-12-01-data-agent-evals-plan.md
- designs/decisions.tsv
- FIDELITY.md
- CONFLICTS.md
- skills/data-agent-evals/CONFLICTS.md
- skills/data-agent-evals/SOURCES.md
- Relevant reviews and handovers

## Actual skill implementation

- skills/data-agent-selfcheck/
- skills/data-agent-evals/SKILL.md
- skills/data-agent-evals/references/
- skills/data-agent-evals/scripts/
- skills/data-agent-evals/tests/
- evals/triggers/
- dist/mode-a.zip

## Existing empirical evidence

- BIRD P5 experiment plan and results
- Spider 2.0-Lite P5 experiment plan and results
- Relevant existing validation and review records

Verify that each source exists.

The original textbook takes precedence when determining
what the textbook actually teaches.

The latest applicable owner decisions determine the
authorized product contract.

The implementation determines what currently happens.

Empirical evidence determines what has been demonstrated.

Keep these four questions separate.

Do not treat the extracted rules as proof that the
extraction was complete.

Do not treat FIDELITY.md as independent proof of
functional capability.

# 3. Research Hypotheses

Investigate the following hypotheses independently.

H1. Knowledge preservation

The extraction retained the textbook's important
evaluation principles, including those applicable to
open-ended answers.

H2. Specialization loss

Adapting the methodology to analytics and SQL agents
may have narrowed its applicability beyond what the
original textbook requires.

H3. Accessibility loss

Some capabilities may exist in the reference materials
but remain difficult or impossible to discover through
the current skill entry points and routing instructions.

H4. Operationalization gap

Some principles may be documented correctly but lack
an actionable workflow, evaluation procedure, example,
or usable implementation.

H5. Validation gap

Some capabilities may be implemented and accessible
but have never been empirically demonstrated.

H6. Conceptual question coverage

The existing evaluation framework may already support
conceptual and open-ended questions through a combination
of existing mechanisms.

H7. Unnecessary expansion

A new evaluation mode or architecture may add complexity
without providing meaningful additional capability.

For each hypothesis, explicitly identify what evidence
would support it and what evidence would falsify it.

Report the outcome as:

- SUPPORTED
- PARTIALLY_SUPPORTED
- CONTRADICTED
- INSUFFICIENT_EVIDENCE

Do not force a conclusion where evidence is insufficient.

# 4. Phase A — Reconstruct the Textbook Capability Model

Start from the original textbook.

Read the table of contents and reconstruct its overall
evaluation methodology before inspecting how well our
implementation matches it.

Cover all 12 chapters at the capability level.

Perform deeper examination of:

- Chapter 1: Evaluation fundamentals
- Chapter 2: LLM evaluation basics
- Chapter 3: Error analysis
- Chapter 4: Collaborative evaluation
- Chapter 5: Automated evaluators
- Chapter 6: Multi-turn evaluation
- Chapter 7: RAG evaluation
- Chapter 8: Tool-use evaluation
- Chapter 10: Human review
- Chapter 12: Improving agents

Inspect Chapters 9 and 11 for relevant capabilities
and dependencies as well.

Verify chapter names against the original source.

Specifically investigate how the textbook handles:

- Open-ended outputs
- Multiple valid answers
- Reference-based evaluation
- Reference-free evaluation
- Factual accuracy
- Completeness
- Relevance
- Faithfulness
- Reasoning quality
- Ambiguity
- Missing information
- Misinterpretation
- Uncertainty
- Subjective quality
- Human judgment
- Domain expertise
- Evaluation criteria development
- Judge calibration
- Evaluation of multi-turn explanations
- Specification versus generalization failures

This list is a research guide, not a predetermined
failure taxonomy.

Identify additional relevant capabilities found in
the textbook.

For every capability, record:

- Capability ID
- Capability definition
- Intended evaluation problem
- Preconditions
- Required evidence
- Recommended procedure
- Human involvement
- Automation suitability
- Limitations
- Source chapter
- PDF page or page range
- Source section
- Strength of recommendation
- Related extracted rule IDs

Distinguish explicit textbook guidance from your own
interpretation.

Freeze this initial capability inventory before mapping
it to the current implementation.

Preserve later amendments with a reason.

# 5. Phase B — Audit Knowledge Extraction Fidelity

Audit the transformation from the original textbook
into our extracted knowledge layer.

The existing inventory is expected to contain 788 rules.
Verify the actual count.

Perform a complete inventory-level review of all rules.

Check for:

- Missing rule IDs
- Duplicate rules
- Broken source references
- Incorrect chapter attribution
- Inconsistent requirement strength
- Unexplained exclusions
- Inconsistent applicability tags
- Conflicts between rules
- Rules that cannot be traced to a source
- Rules that are cited but operationally unused

Perform source-level semantic verification of all rules
material to the research question.

Include a stratified random sample of other rules to
detect problems outside the expected areas.

Document the random seed and sampling method.

Use both directions of verification:

Forward audit:
Original textbook → extracted rules → distilled references.

Reverse audit:
Distilled references → extracted rules → textbook evidence.

The forward audit must look for concepts that were never
extracted and therefore have no rule ID.

A reverse audit alone cannot establish completeness.

Classify extraction findings as appropriate:

- PRESERVED
- PARTIALLY_PRESERVED
- OMITTED
- DISTORTED
- OVERSTATED
- UNDERSTATED
- INTENTIONAL_EXCLUSION
- UNVERIFIABLE

Do not equate paraphrasing with distortion.

Do not claim full semantic verification of all 788 rules
unless each has actually been checked against its source.

Report inventory coverage and semantic verification
coverage separately.

# 6. Phase C — Audit Skill Operationalization

Trace each relevant textbook capability through the
following layers:

Original textbook
    → Extracted rule
    → Distilled book reference
    → Skill reference
    → Skill entry point
    → Routing instructions
    → Executable procedure or usable workflow
    → Existing test or validation evidence

Evaluate Mode A and Mode B separately.

For each capability, assess:

1. Knowledge availability
   Is the principle preserved anywhere?

2. Discoverability
   Can the appropriate skill find the guidance?

3. Reachability
   Would a relevant user request lead to that guidance
   under the current documented routing?

4. Actionability
   Can an agent follow the instructions to perform
   the evaluation?

5. Preconditions
   Does execution require human labels, domain expertise,
   additional data, tools, or external systems?

6. Verification
   Is there evidence that the workflow works?

7. Generalization
   Has it been demonstrated beyond the original SQL
   and analytics use cases?

Distinguish the following:

- Documented knowledge
- Documented workflow
- Implemented capability
- Statically reachable capability
- Observed runtime behavior
- Empirically validated capability

Do not merge these into a single pass/fail result.

A Markdown methodology may be fully actionable without
a standalone Python implementation.

The absence of a script is not automatically a gap.

Likewise, the presence of a script is not evidence that
the end-to-end skill works.

# 7. Phase D — Investigate Conceptual Question Coverage

Investigate whether the existing system can evaluate
the quality of answers to the following question families.

These are exploratory task families, not an approved
production taxonomy.

## Family A — Pure conceptual explanation

Examples:

- What is selection bias?
- Why does CUPED reduce variance?
- What is sample ratio mismatch?
- What is Simpson's paradox?

## Family B — Concept comparison

Examples:

- What is the difference between precision and recall?
- How does a confidence interval differ from a
  credible interval?
- How do confounding and selection bias differ?

## Family C — Methodology and assumptions

Examples:

- When should I use difference-in-differences?
- When is a randomized experiment inappropriate?
- What assumptions does inverse propensity weighting
  require?

## Family D — Decision-oriented reasoning

Examples:

- Should we launch an experiment with an SRM issue?
- Which metric should be the primary success metric?
- When should we prioritize recall over precision?

## Family E — Knowledge-grounded explanation

Examples:

- According to a supplied metric definition,
  how should active users be counted?
- Explain a policy using provided documentation.
- Identify ambiguity or conflicting definitions across
  supplied documents.

Use synthetic documentation only where a controlled
example is required. Never access company documents.

## Family F — Hybrid data and conceptual reasoning

Examples:

- CTR increased while conversion decreased.
  What could explain this pattern?
- Our experiment is statistically significant.
  Should we launch?
- Search success improved but retention declined.
  How should we interpret the result?

## Family G — Multi-turn conceptual reasoning

Examples:

- A user challenges a previous statistical explanation.
- The user supplies a new assumption that changes the
  appropriate method.
- The agent must reconcile two apparently contradictory
  explanations.

For each family determine:

- Whether it falls within the current product scope.
- Whether Mode A should be invoked.
- Whether Mode B can build an evaluator for it.
- Which textbook capabilities apply.
- Which existing references provide actionable guidance.
- Which capabilities are unavailable or unverified.
- Whether a human domain expert is required.
- Whether the limitation is fundamental or repairable.

Pay particular attention to the difference between:

A. Answering a conceptual question.

B. Evaluating an answer to a conceptual question.

C. Building a reusable evaluator for conceptual answers.

D. Performing a runtime self-check on a conceptual answer.

A trigger test showing that Mode B should not answer
a conceptual question is not evidence that Mode B cannot
build an evaluator for such answers.

# 8. Phase E — Controlled Capability Probes

Design small, reproducible diagnostic probes to test
the capability mapping.

Use approximately 2–3 representative questions per
exploratory task family, including boundary cases.

Construct contrasting answer variants where useful:

- Correct and concise.
- Correct using an alternative explanation.
- Factually correct but missing an essential condition.
- Fluent but conceptually incorrect.
- Confident but unsupported.
- Verbose but uninformative.
- Relevant facts that fail to answer the question.
- Faithful to a supplied source that is itself incomplete.
- Correct facts unsupported by the supplied source.
- Correct numerical result with invalid reasoning.
- Incorrect numerical result with otherwise sound reasoning.

Include cases where the appropriate response is to
ask for clarification or acknowledge insufficient evidence.

For each probe:

1. State what capability it tests.
2. Identify the source-backed evaluation principle.
3. Define the expected distinction before examining
   the candidate workflow.
4. Trace how the existing skill would handle it.
5. Identify the exact point at which support succeeds,
   becomes ambiguous, or fails.
6. Record what evidence would establish actual runtime
   behavior.

Use existing deterministic scripts where applicable.

For Markdown-only workflows, perform structured walkthroughs
and explicitly label them as static analysis.

Do not present your own simulated judgment as an observed
skill execution.

Do not treat synthetic probes as evidence of real-world
accuracy or as a human-validated gold dataset.

Do not introduce new production evaluation criteria
during these probes.

# 9. Phase F — Examine the Evaluation Methodology

Investigate the following design questions using the
textbook as the primary methodological authority.

## 9.1 Reference-based versus reference-free

When is a single reference answer appropriate?

When should multiple valid approaches be accepted?

How should domain facts be verified when there is
no supplied reference answer?

Does reference-free evaluation still require expert
validation of the evaluator?

## 9.2 Failure-specific versus universal rubrics

Does the textbook support a universal conceptual
quality rubric?

Would a predefined six-dimensional rubric conflict
with human-led error analysis?

Can broad dimensions be used as review lenses without
becoming a premature failure taxonomy?

## 9.3 Correctness versus usefulness

Can the existing methodology distinguish:

- Correct but incomplete answers.
- Correct but irrelevant answers.
- Helpful-sounding but misleading answers.
- Correct answers at an inappropriate level of detail.
- Answers that omit a decision-critical assumption.

Determine which judgments require human expertise.

## 9.4 Faithfulness versus factual correctness

Investigate whether our current treatment of faithfulness
appropriately distinguishes:

- Agreement with provided evidence.
- Agreement with external facts.
- Conceptual correctness.
- Relevance to the question.
- Completeness relative to the user's intent.

Do not assume that RAG faithfulness directly measures
general conceptual correctness.

## 9.5 Judge design and validation

Determine whether the existing Mode B workflow can
support conceptual-answer judges while respecting:

- Human-led failure analysis.
- Binary evaluation criteria.
- One well-scoped failure mode per judge.
- Appropriate train/dev/test separation.
- Positive and negative examples.
- Human-labeled validation.
- TPR and TNR reporting.
- Uncertainty in judge-derived rates.
- Appropriate treatment of judge bias.

Identify missing prerequisites separately from
missing methodology.

# 10. Phase G — External Benchmark Crosswalk

Only after completing the textbook-first analysis,
review relevant external benchmarks.

Start with:

- DAComp
- InsightEval
- ResearchRubrics
- ResearchQA
- StatEval
- HardML

Identify additional relevant benchmarks if justified,
especially those directly evaluating conceptual,
explanatory, or methodological answers from data agents.

Prioritize:

1. Original research papers.
2. Official evaluation repositories.
3. Actual scoring implementations.
4. Published example questions and rubrics.
5. Human validation procedures.

For each benchmark investigate:

- What task it actually evaluates.
- Whether the answer is free-form or constrained.
- Whether the evaluation requires reference answers.
- How multiple valid answers are handled.
- How correctness and completeness are distinguished.
- Whether unsupported additional claims are penalized.
- How judges are validated.
- Whether human labels are used.
- What limitations the authors acknowledge.

Classify each external technique as:

- Already covered by the textbook.
- Already covered by our implementation.
- Compatible extension.
- Conflicting methodology.
- Outside our intended scope.
- Insufficient evidence.

Do not import a benchmark technique simply because it
is recent, popular, or published at a major conference.

Do not treat external benchmarks as substitutes for
our own domain-specific error analysis.

Do not silently override the textbook's methodology.

Use public research sources only.
Do not transmit private repository content to external
research services.

# 11. Phase H — Historical Decision Audit

Investigate whether apparent losses originated from
intentional design decisions.

Review the original implementation plan, decision trail,
relevant fidelity reports, and subsequent owner decisions.

Pay particular attention to:

- SQL-first specialization.
- Mode A portability constraints.
- The Markdown-only runtime design.
- The original token budget.
- Manual-only invocation for Mode A.
- Separation of runtime self-check and offline evaluation.
- Human ownership of failure taxonomy.
- Known limitations accepted during earlier phases.

For every significant gap, determine:

- Was it deliberately excluded?
- Was it deferred?
- Was it accidentally lost during distillation?
- Was it lost during adaptation?
- Does the documentation support it but the routing
  fail to expose it?
- Does it require empirical evidence rather than new code?

Preserve established decisions unless a concrete
contradiction or new requirement exists.

# 12. Phase I — Adversarial Review

Perform a separate adversarial review of your findings.

Attempt to disprove your own major conclusions.

For every significant gap:

- Find the strongest counterexample showing that
  the capability may already exist.
- Search alternative entry paths and reference files.
- Check whether the limitation belongs to the host,
  the skill, the available data, or the evaluator.
- Check whether your expectation is supported by
  the original textbook.
- Check whether you confused missing documentation
  with missing functionality.
- Check whether you confused missing validation
  with demonstrated failure.

Challenge the following assumptions explicitly:

- More evaluation dimensions improve evaluation.
- More detailed rubrics improve judge reliability.
- More automated evaluation is always preferable.
- More comprehensive skills are always more useful.
- A separate conceptual mode is necessarily justified.
- A successful synthetic demonstration proves capability.
- Full rule citation coverage proves capability preservation.

Record which findings survived review, which were revised,
and which were withdrawn.

Do not count self-review as independent external review.

# 13. Phase J — Architecture Options

Only after establishing the evidence, evaluate these
possible outcomes.

Option 0 — No change

Existing capabilities are sufficient for the defined use
case. Additional documentation or user education may be
unnecessary.

Option 1 — Documentation and discoverability improvements

Expose existing capabilities more clearly without changing
the underlying evaluation methodology.

Option 2 — Extend Mode B

Add guidance, references, examples or workflows for
conceptual and open-ended answer evaluation.

Option 3 — Extend Mode A

Introduce an optional conceptual self-check while preserving
the existing manual-only invocation and portability constraints.

Option 4 — Separate conceptual evaluation skill

Create an independent skill only if the existing architecture
cannot support the required behavior cleanly.

Option 5 — Broader evaluation framework

Consider generalizing beyond Data Agents only if the evidence
demonstrates sufficient value and the owner explicitly
approves the scope expansion.

Evaluate every option against the same criteria:

- Demonstrated capability gaps addressed
- Textbook fidelity
- User value
- Implementation complexity
- Runtime token cost
- Human annotation requirements
- Validation burden
- Maintenance cost
- Compatibility with existing workflows
- Risk of regression

Recommend the smallest intervention that addresses the
verified problem.

Include the strongest argument against your recommendation.

Do not implement any option during this audit.

# 14. Required Deliverables

Create an isolated audit workspace.

Do not write audit drafts into the canonical repository.

Deliver the following:

## 01_EXECUTIVE_SUMMARY.md

A concise Chinese-language summary covering:

- What was audited.
- What is already supported.
- What is missing.
- What remains uncertain.
- Whether conceptual evaluation is currently feasible.
- Whether architecture changes are justified.
- The recommended next decision.

## 02_BOOK_CAPABILITY_INVENTORY.csv

One row per identified textbook capability, including
source location, prerequisites, applicability and intended
evaluation procedure.

## 03_RULE_COVERAGE.csv

Inventory and verification status for every extracted rule,
including semantic verification status.

## 04_CAPABILITY_TRACEABILITY_MATRIX.csv

One row per capability, covering:

- Book source
- Rule IDs
- Distilled reference
- Skill entry point
- Routing
- Workflow
- Implementation
- Tests
- Empirical evidence
- Gap classification
- Confidence
- Recommended action

## 05_CONCEPTUAL_QUESTION_COVERAGE.md

Detailed assessment of the seven exploratory question
families with concrete examples and limitations.

## 06_DIAGNOSTIC_PROBES.md

Controlled examples, expected behavior, observed evidence,
and the distinction between static and runtime verification.

## 07_EXTERNAL_BENCHMARK_CROSSWALK.md

Source-backed comparison with relevant external benchmark
methods, including direct links and implementation evidence.

## 08_FINDINGS_AND_COUNTEREVIDENCE.md

Prioritized findings, supporting evidence, opposing evidence,
remaining uncertainty and review outcomes.

## 09_ARCHITECTURE_DECISION.md

Consistent comparison of all applicable architecture options,
including the no-change option.

## 10_NEXT_EXPERIMENT.md

A concrete proposal for the smallest empirical experiment
needed to resolve the most important remaining uncertainty.

Include:

- Research question
- Hypothesis
- Dataset requirements
- Human involvement
- Evaluation criteria
- Positive and negative controls
- Contamination risks
- Acceptance criteria
- Stopping conditions
- Estimated effort and cost

Do not run that experiment during this audit.

## 11_AUDIT_RECEIPT.md

Record:

- Exact source versions and hashes
- Chapters reviewed
- Rule inventory denominator
- Rules semantically verified
- Unverified rules
- Files inspected
- Tests executed
- Failed and skipped checks
- Reproduction commands
- Remaining evidence gaps

Provide machine-readable supporting evidence where useful.

Avoid duplicating the same findings across documents.

# 15. Evidence Standards

Every material conclusion must include:

- A specific claim.
- Source evidence.
- The relevant source location.
- Interpretation.
- Counterevidence where applicable.
- Confidence level.
- Practical impact.

Use precise citations:

- PDF chapter, section and page.
- Extracted rule ID.
- Repository path and line number.
- Test name and observed result.
- Research paper section or official implementation URL.

Distinguish explicitly:

- Verified fact
- Interpretation
- Design hypothesis
- Recommendation
- Unverified assumption

Do not invent missing evidence.

Do not claim that a capability is absent solely because
a keyword search did not find it.

Do not create numerical maturity scores without a
defensible measurement model.

Do not manufacture findings to justify the audit.

# 16. Execution Boundaries

This is a research and audit task.

Authorized:

- Read the original textbook and extracted materials.
- Read the current repository and relevant project history.
- Inspect existing public benchmark implementations.
- Conduct bounded public web research.
- Write isolated audit scripts and reports.
- Run relevant deterministic offline checks.
- Create small synthetic diagnostic fixtures.
- Run existing tests in an isolated copy where safe.

Not authorized:

- Modifying the original repository.
- Modifying installed skills.
- Modifying global configuration.
- Accessing company data.
- Accessing private labels or unused benchmark holdouts.
- Accessing hidden SMA_v3 acceptance cases.
- Launching paid model experiments.
- Calling external LLM APIs.
- Installing new dependencies.
- Creating commits, branches or worktrees.
- Pushing, deploying or publishing.
- Spawning additional agents.
- Sending messages to external parties.

Respect the project's existing copyright and
source-reproduction constraints.

Paraphrase the textbook.
Do not reproduce substantial textbook passages.

# 17. Persistent Execution Behavior

Maintain a lightweight progress ledger in the isolated
audit workspace.

Track each phase as:

- NOT_STARTED
- IN_PROGRESS
- COMPLETE
- PARTIAL
- BLOCKED

Continue across phases without waiting for me to say
"continue".

If I ask a question during execution, answer it and
resume the audit.

If a source is missing, document the impact and continue
independent work.

If an initial approach fails, diagnose the failure and
try another authorized approach.

Do not repeatedly revisit settled findings without
new evidence.

Do not spend time generating unnecessary documents
or cosmetic improvements.

Keep the full research objective in view throughout
the execution.

Use your available context efficiently.
Preserve evidence and checkpoints before context
compaction.

Maximum active execution time: 4 hours.

This is a ceiling, not a target.

Stop earlier when the evidence is sufficient.

If the time limit is reached, deliver all completed
findings, preserve the original denominators and list
remaining work explicitly.

# 18. Definition of Done

The audit is complete when:

1. All textbook chapters have been examined at the
   capability level.

2. The complete extracted rule inventory has been
   accounted for.

3. All material rules relevant to conceptual evaluation
   have been traced back to the original source, or
   explicitly marked unverified.

4. Relevant capabilities have been mapped through
   the actual skill architecture.

5. Conceptual question coverage has been assessed
   across all seven exploratory task families.

6. Controlled diagnostic probes have been performed
   with clear evidence boundaries.

7. Relevant external benchmark practices have been
   compared against the textbook and implementation.

8. Major findings have undergone adversarial review.

9. Architecture recommendations are tied to verified
   findings.

10. The next empirical experiment has been specified.

11. All deliverables have been checked for consistency
    and traceability.

The final report must answer these five questions clearly:

A. What did the textbook teach that we already preserved?

B. What did we accidentally lose or narrow?

C. What did we intentionally exclude?

D. Can the current solution evaluate conceptual questions,
   and under exactly what conditions?

E. What is the smallest justified next step?

Begin with source verification and proceed autonomously.
