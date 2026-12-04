# Source note: EvalOpt (Microsoft and university authors)

- **Sources**, all opened on 2026-12-02:
  - Paper: "EvalOpt: Evolving Evaluators for Open-Ended Tasks with Human Feedback", arXiv 2612.02431v1, https://arxiv.org/html/2612.02431v1
  - Project page: https://microsoft.github.io/EvalOpt/
  - Code: https://github.com/microsoft/EvalOpt at commit `1e6243dc7e5d2f23642eca5473d4b9d7bafd2930` (2 Dec 2026)
- **Kind of source**: a preprint submitted on 1 Dec 2026, plus research code. I found no peer review or outside replication, but did not search for one.
- **License**: the code is MIT, © Microsoft Corporation (repo `LICENSE`). The paper uses the arXiv non-exclusive license, which gives no right to reuse its text (arXiv abstract page).
- **Rule of use**: everything below is paraphrased. `V-nn` ids are for citation if the owner admits this source. The book wins any conflict.
- **Trial**: the code was run later the same day on P5 answers; see [the proposal](../evalopt-enhancements.md#trial-run-2026-12-02).
- Citations: "§", "Table" and appendix letters refer to the paper. File names refer to the repo at the commit above. **My reading** marks my own arithmetic or inference.

## What it is

- **V-01** EvalOpt improves an automatic evaluator by using human choices between two outputs. It may rewrite the evaluator's prompts, tool use, component connections and scoring rules. The model weights stay fixed (§3.1).
- **V-02** The evaluator scores each output on its own. It never sees the competing output or the human's choice (§3.1).
- **V-03** Input groups are split into Train, Val and Test before any comparisons are selected. Train drives revisions, Val only picks which version to keep, and Test is used after the search is frozen (§3.1, A.3).
- **V-04** The code needs Python 3.10+, `requests`, `numpy`, `pillow` and a model endpoint that supports JSON schemas (`README.md`, `requirements.txt`). The only starting evaluator in the repo is for text-to-image (`configs/t2i_seed.json`).

## Part 1: choosing what to ask people

- **V-05** It ranks output pairs by how many quality dimensions have signals that prefer opposite outputs. Conflicts between different dimensions do not count (§3.2, Eq. 2).
- **V-06** Signals that share a model or an underlying metric form one group, and each group gets at most one vote per dimension (§3.2).
- **V-07** A random share, 20% in the experiments, is picked before ranking. It can expose errors that all the signals share (§3.2, Table A4).

## Part 2: improving the evaluator

- **V-08** The main idea: a failed edit does not prove that the idea behind it is wrong. Keeping an edit and continuing with an idea are separate decisions (§3, §3.3).
- **V-09** The diagnosis asks where the idea stopped working (§3.3, "Revising and diagnosing"):
  - The intended change did not happen: repair the edit.
  - The new evidence appeared, but scoring ignored it: fix how scoring uses it.
  - Both worked: use the gains and losses per case to refine the idea or reconsider it.
- **V-10** The repo states this as two checks, defined before the work starts. If the implementation check fails, keep repairing. If it passes but agreement with people does not improve, end that idea (`docs/overview.md` §2.4).
- **V-11** Each edit names the failures it targets, correct judgments that must not get worse, and the behavior it predicts. If a protected judgment gets worse, the edit cannot be confirmed (§3.3).
- **V-12** Undoing an edit does not delete what was learned from it (§3.3, §5).
- **V-13** There are three versions: one being edited, one to roll back to, and the best on Val (§3.3).
- **V-14** Val cases stay hidden from the agent that writes the edits. It learns only whether a version was promoted and the best score so far. The authors say this reduces the risk of overfitting to Val but does not remove it (§3.3, B.2).
- **V-15** An idea ends after 3 rejected edits in a row or 18 steps, or earlier if the agent decides to stop (Table A4, B.2).

## Missing results

- **V-16** Report accuracy on completed cases, the number completed, and a range that covers every possible outcome for the missing ones (A.3, Eq. 4).
- **V-17** In the downstream browser tests, a failure caused by the output counts as a failure. A service outage counts as missing (D.1).

## In the released code but not described in the paper

- **V-18** For each observation field, the code reports how much fitted value is lost without it, and an edit may remove a field (`evalopt/evolve.py`, `evalopt/directions.py`).
- **V-19** A second reader re-reads the cited examples without knowing which output people preferred (`README.md` "What is new in this version"; `evalopt/evolve.py` `blind_levels`).
- **V-20** Each further selection on the same validation set must pass a stricter threshold (`README.md`; `evalopt/evolve.py` `validate`).

## The authors' evidence

- **V-21** Average agreement with held-out human preferences across 19 domains (Table 1):

  | Starting evaluator | Signal fusion | SkillOpt | GEPA | Meta-Harness | EvalOpt |
  |---:|---:|---:|---:|---:|---:|
  | 61.5% | 63.0% | 63.9% | 64.1% | 63.7% | **69.6%** |

- **V-22** When EvalOpt may edit only text, it scores 67.9% on the four-domain subset, against 72.1% for the full method (Table A8). **My reading:** averaging the same four domains in Table A6 gives 65.5% for the starting evaluator and 68.2% for SkillOpt. So text-only EvalOpt improves on the start but is no better than SkillOpt.
- **V-23** Removing the record of earlier attempts lowers the four-domain score from 72.1% to 67.6%. Hiding case-level traces lowers it to 68.0% (Table A8).
- **V-24** In controlled cases, EvalOpt repaired an edit that had not taken effect 74% of the time and stopped a harmful idea 76% of the time. A policy with a fixed number of attempts did so 59% and 43% of the time (Table A9).
- **V-25** Choosing comparisons by disagreement added 1.8 points over random choice (70.3% to 72.1%). The authors report this as a description, not a significance claim (Table A10, §4.3).
- **V-26** In one slide-rating collection, disagreement-based choice gave 324 clear preferences from 400 questions. Random choice gave 236 (Table A11).
- **V-27** People preferred outputs revised with the evolved evaluator's critique over those revised with the starting evaluator's critique 60.8% of the time. The evolved critique still introduced a major regression in 7.5% of cases, against 10.0% (Table A16).

## Limits

- **V-28** None of the 19 domains covers SQL, analytics or numeric answers (Table A1). The main measure is which of two open-ended outputs is better, not whether an answer is correct (§4).
- **V-29** The authors did not test whether an evolved evaluator works in another domain. The downstream tests cover four domains (§5).
- **V-30** Test sets hold 30 to 200 pairs per domain (Table A6). The reported SDs cover repeated scoring blocks on the same Test pairs (§4, Table A7). **My reading:** they do not show how much results would change with new inputs.
- **V-31** The manuscript bundle does not include the full executable implementation, service configuration or raw experiment records (Reproducibility statement). **My reading:** the released code has parts the paper does not describe (V-18 to V-20), so running it would not exactly reproduce the paper.
- **V-32** One search costs up to the equivalent of 10,000 single-pass pair evaluations (Table A4). The paper's domains used 40 to 100 human-labeled input groups for revision, plus separate Val and Test labels (Table A2).
- **V-33** In the released code, EvalOpt opens a new direction from current errors only if at least 40 comparisons are judged wrong or tied. No command-line option changes this (`evalopt/directions.py` `diagnose`, `scripts/evolve.py`).
