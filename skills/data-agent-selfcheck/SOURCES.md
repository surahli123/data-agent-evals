# Sources for the data agent self-check

For maintainers. The self-check runs from `SKILL.md` alone. Each row gives the sources of one rule or check there.

Strength words follow the source: **must / should / may / heuristic**. `B<ch>-<seq>` = book rule (listed in data-agent-evals); `H-<skill>-<nn>` = Hamel evals-skills directive; `W-nn`/`X-nn` = Anthropic evals webinar and X thread, below the book, at most should; `M1`–`M13` = failure modes from real analytics-agent runs and text-to-SQL error studies. **ADAPTATION** = this skill's data-agent reading of the cited parents, claiming no more than they do.

Text outside the check tables is named by its section and its place there. A list item without a number counts as a paragraph.

| Rule or check | Sources |
|---|---|
| When to run, paragraph 1 | ADAPTATION, should [B08-009, B08-056]; heuristic [B08-016] |
| When to run, paragraph 2 | ADAPTATION, may [B09-043]. |
| When to run, paragraph 3 | should [B08-027, B08-028] |
| Evidence rules, rule 1 | should [B05-052, B04-029]; [H-write-judge-prompt-03, H-write-judge-prompt-09] |
| Evidence rules, rule 2 | ADAPTATION, heuristic [B10-063]; [H-error-analysis-09] |
| Evidence rules, rule 3 | ADAPTATION, must [B12-045]; should [B11-032]; heuristic [B00-013] |
| Evidence rules, rule 4 | ADAPTATION, may [B05-010, B01-011]; must [B08-001, B02-010]; [H-build-review-interface-14] |
| Evidence rules, rule 5 | ADAPTATION, must [B05-019] |
| Evidence rules, rule 6 | ADAPTATION, should [B08-027] |
| Checks, paragraph 1 | ADAPTATION, heuristic [B09-044]; should [B09-045] |
| 1.1 | ADAPTATION M1; should [B01-026, B02-032]; e.g. [B06-043] |
| 1.2 | ADAPTATION M2; should [B08-012, B01-026] |
| 1.3 | ADAPTATION M3; should [B06-021]; e.g. [B06-012] |
| Dimension 2, paragraph 1 | should [B08-006]; heuristic [B08-069] |
| 2.1 | ADAPTATION M6; should [B08-056, B08-009, B07-034] |
| 2.2 | ADAPTATION M5, M3; should [B08-008, B08-012]; may [B03-030] |
| 2.3 | ADAPTATION M4; should [B08-012]; heuristic [B08-066] |
| 2.4 | ADAPTATION M5; should [B08-012]; may [B03-030] |
| 2.5 | ADAPTATION M6; should [B08-006, W-16, X-02]; heuristic [B08-016] |
| 2.6 | ADAPTATION M6; should [B08-027]; may [B09-047] |
| 2.7 | ADAPTATION M11; should [B08-018]; heuristic [B08-069] |
| 2.8 | ADAPTATION M7; must [B02-012, B08-001, B02-010]; should [B08-054, B08-003] |
| 2.9 | ADAPTATION M7; should [B08-053, B08-013] |
| 3.1 | ADAPTATION M8; heuristic [B08-016]; should [B08-019]; may [B05-010] |
| 3.2 | ADAPTATION M9; may [B05-010] |
| 3.3 | ADAPTATION M9; should [B08-018]; heuristic [B10-063] |
| 3.4 | ADAPTATION M4; should [B08-008]; may [B05-010] |
| 3.5 | ADAPTATION M10; should [B02-009] |
| 3.6 | ADAPTATION M10; should [B08-018] |
| 4.1 | ADAPTATION M11; should [B08-018, B07-037, B07-034]; heuristic [B10-063]; [H-evaluate-rag-24] |
| 4.2 | ADAPTATION M11; should [B08-019, W-01, W-16, X-02]; heuristic [B08-022] |
| 4.3 | ADAPTATION M12; should [B07-036, B08-019, B08-009]; [H-evaluate-rag-26] |
| 4.4 | ADAPTATION M12; should [B07-037, B08-019] |
| 4.5 | ADAPTATION M13; should [B06-048, B06-011]; e.g. [B06-012] |
| On FAIL, paragraph 1 | must [B09-046] |
| On FAIL, rule 1 | ADAPTATION, may [B01-011] |
| On FAIL, rule 2 | ADAPTATION, must [B02-013] |
| On FAIL, rule 3 | ADAPTATION, may [B09-047]; should [B09-045] |
| On FAIL, rule 4 | ADAPTATION, should [B08-019, B07-037] |
| On FAIL, rule 5 | ADAPTATION, should [B02-032]; e.g. [B06-043]; may [B01-035] |
| Verdict block, paragraph 1 | ADAPTATION, should [B09-040] |
| Verdict block, paragraph 2 | ADAPTATION, heuristic [B09-044]; must [B12-045] |
| Limits, paragraph 1 | should [B05-015]; must [B05-017] |
| Limits, paragraph 2 | ADAPTATION, should [B08-008]; may [B05-010] |
| Limits, paragraph 3 | must [B09-041] |

## Notes on single phrases

| Rule or check | Phrase in `SKILL.md` | Note |
|---|---|---|
| 2.5 | "Zero is valid once …" | Our clearance (ADAPTATION, not from B08-016) |
| Limits, paragraph 1 | "The host blocks unauthorized calls." | ADAPTATION |
| Limits, paragraph 2 | "errors shared by all your queries" | M4 |
| Limits, paragraph 2 | "rows never read" | M8 |
| Limits, paragraph 2 | "duplicates never counted" | M9 |
