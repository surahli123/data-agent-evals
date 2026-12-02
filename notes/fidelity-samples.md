# Fidelity samples: how book-to-skill fits in, and what "cited rules + verifier" looks like

## 1. Where book-to-skill sits in the pipeline

book-to-skill is the **distillation stage**, not the final skill. It turns the PDF into a raw knowledge layer; we then merge that layer with Hamel's 7 skills.

| Step | Tool | Output |
|---|---|---|
| 1. Install | `git clone virgiliojr94/book-to-skill ~/.agents/skills/book-to-skill` (it symlinks into `~/.claude/skills`) | `/book-to-skill` available |
| 2. Analyze only | `/book-to-skill "<pdf>" analyze` | Extraction report: frameworks, principles, anti-patterns, chapter map. **You review this first.** |
| 3. Full conversion | Purpose answer = "4. All of the above" → `DEPTH=study`, `BOOK_TYPE=technical` | `evals-book/` = SKILL.md + `chapters/ch01..ch12` + glossary + patterns + cheatsheet (~75k-token book → ~35k tokens of distilled refs) |
| 4. Merge (our step, not book-to-skill's) | Merge agent, per Hamel skill | `data-agent-evals/references/<hamel-skill>.md`, each upgraded with book content + cites |
| 5. Fidelity verify (our step) | Independent verifier per chapter, reads the PDF text, not the summary | `FIDELITY.md` ledger + `CONFLICTS.md` |

Why not use the Fold-in mode: it merges a *new book* into an *existing book-skill*. Hamel's skills are procedures, not chapter summaries, so its merge logic doesn't fit.

## 2. Sample: a merged, cited rule (in `references/validate-evaluator.md`)

Hamel's current text says the correction is invalid when TPR + TNR − 1 is near 0. The book makes it operational.

```markdown
### Step 7: Estimate true success rate (Rogan-Gladen)
- Compute theta_hat = (p_obs + TNR - 1) / (TPR + TNR - 1); clip to [0, 1].  [Book 5 §Step 3; Hamel validate-evaluator S7]
- Refuse the correction when TPR + TNR - 1 < 0.05; report "judge no better than chance" instead.  [Book 5 §Step 3]
- Read the direction of bias before trusting the number:  [Book 5, Table 5-4]
  - TPR high, TNR low -> raw rate overstates success; corrected estimate moves down, CI widens.
  - TPR low, TNR high -> raw rate understates success; corrected estimate moves up, CI widens.
- Always report the bootstrap CI next to theta_hat, never the point estimate alone.  [Book 5 §Step 4]
```

## 3. Sample: fidelity ledger rows (`FIDELITY.md`)

The verifier gets the rule + the cited PDF span, and must return one verdict per rule. VE-7.2, TU-2.1 and TU-2.2 were checked against the PDF text for this sample; EA-3.4 is illustrative only (ch3 not yet read).

| Rule id | Rule (as written in skill) | Cite | Verdict | Verifier note |
|---|---|---|---|---|
| VE-7.2 | Refuse correction when TPR+TNR−1 < 0.05 | Book 5 §Step 3 | PASS | Threshold matches the book's bootstrap code |
| TU-2.1 | Check every SQL tool call's args for schema and type violations | Book 8 §Stage 2 | PASS | Book splits structural vs semantic; rule covers structural |
| TU-2.2 | Arguments that pass the schema are correct | Book 8 §Stage 2 | **DISTORTED** | Book says schema-valid args can still carry wrong values (e.g., date format); rule drops the semantic check |
| EA-3.4 | "Read traces until no new failure modes appear" | Book 3 §Iteration | **OVERREACH?** | Book frames saturation as a guideline, not a hard stop; soften wording |
| any | (any rule with ≥ 12 consecutive words matching the PDF) | — | **NEAR-VERBATIM** | Auto-flagged by an n-gram script; must be rewritten |

Gate: 0 DISTORTED, 0 NEAR-VERBATIM before v1 ships; OVERREACH goes to you.

## 4. Sample: conflict log row (`CONFLICTS.md`)

| Topic | Hamel says | Book says | Adopted | Cite |
|---|---|---|---|---|
| Invalid-correction threshold | "near 0" (no number) | 0.05 denominator floor | Book | Hamel validate-evaluator S7 vs Book 5 §Step 3 |

## 5. Sample: a Mode A self-check item (`data-agent-selfcheck/SKILL.md`)

```markdown
**2. Tool-call stages** — answer each PASS/FAIL before reporting a number:
- [ ] Selection: queried the table that owns this metric, not a lookalike.  [Book 8 §Stage 1]
- [ ] Arguments: WHERE/date bounds/join keys match the question; schema-valid is not enough.  [Book 8 §Stage 2]
- [ ] Execution: query ran without error or silent truncation (LIMIT, timeout).  [Book 8 §Stage 3]
- [ ] Output handling: nulls, duplicates from join fan-out, units handled before summarizing.  [Book 8 §Stage 4]
Any FAIL -> fix and rerun, or report the number with the failed check named.
```
