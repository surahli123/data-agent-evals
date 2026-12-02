# Practitioner sources for data-agent evals

W identifiers refer to Anthropic's November 2026 webinar *Evals for AI Agents: How to Get the Most Out of Every New Model*. X-01 through X-05 refer to posts by the speaker, @anmoltukrel. X-06 comes from a practitioner replying to that thread. X-07 comes from @shao__meng's secondary summary. [Webinar](https://anthropic.ondemand.goldcast.io/on-demand/097d2ea4-05cc-4e8b-b41d-5041a744307f) · [Speaker's thread](https://x.com/anmoltukrel/status/2127533657036366246) · [Practitioner's reply](https://x.com/ogouschan/status/2127769701149229145) · [Secondary summary](https://x.com/shao__meng/status/2127950527266959466)

The book takes precedence over Hamel's skills, which take precedence over W and X. Practitioner guidance has a maximum strength of (should). If it conflicts with a book rule, apply the book rule and record the conflict in [CONFLICTS.md](CONFLICTS.md).

- (should) [W-01] Trace a claimed action to the tool call that would perform it. A plausible confirmation can hide a skipped call.
- (should) [W-05] Save the user's request, starting fixture and expected end state together so the task can be replayed.
- (should) [W-06] Use code for predictable outcomes. Check both the desired effect and an unwanted effect that could accompany it.
- (should) [W-08] Choose a few examples of each distinct failure. Include risks you expect to encounter for the first time.
- (should) [W-10] Exercise the deployed agent's code path with its usual tools and instructions.
- (should) [W-11] Run each item repeatedly to see how often the same agent succeeds.
- (should) [W-12] Keep the input context stable across trials unless context is the variable under study.
- (should) [W-14] Check each intermediate decision so a wrong answer can be traced to a specific step.
- (should) [W-16] Verify an action against the state of the system where its effect should be visible.
- (should) [W-17] Weigh answer quality, response time and expense according to what the task demands.
- (should) [W-18] Audit the agent under test, leftover trial data, grader mistakes and suites that always pass or always fail.
- (should) [W-19] Keep mastered behavior under regression tests. Use a harder suite to measure emerging capabilities.
- (should) [W-20] Repeat model comparisons to see whether a small observed lead survives variation across runs.
- (should) [W-21] Break out model scores by task type to expose gains or losses hidden in an average.
- (should) [W-22] Change only the model, run regression cases before capability cases, and use both results to decide on the upgrade.
- (should) [W-27] Start with enough tasks to cover the failure categories that matter for the product.
- (should) [W-30] For a vague request, grade how the agent establishes what it needs to know before doing the work.
- (should) [X-01] Isolate one edit per iteration and reserve unseen cases to detect overfitting.
- (should) [X-02] Inspect both the answer and the database or file where a claimed action should have taken effect.
- (should) [X-04] Move a hard item into regression coverage when repeated trials show reliable success. Timing depends on performance.
- (should) [X-05] Include cost and response time alongside quality in a model choice.
- (report, no directive) [X-06] One practitioner reported a large pass-rate shift after replacing the judge and asked about rescoring saved answers.
- (report, no directive) [X-07] A secondary summary describes reserving test cases and undoing edits when scores fall. The underlying claim is unverified.
