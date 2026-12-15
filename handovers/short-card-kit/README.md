# Short card scoring kit

This kit prepares blinded run lists and scores the 30-question short-card test. It uses Python 3.9+ and the standard library only. Keep all inputs and generated CSV files inside the company environment.

## Keep the scorer blind

1. **Owner.** Prepare the lists in a private directory. Keep the bank, `private_key.csv`, the list-generation seed (if used), and all scored outputs away from the runner's agent and the blind scorer.
2. **Runner.** Use only the list for the current step. Start a fresh session per prompt. Save each complete final answer under its run number and record status and seconds. Give the scorer answers and timings labeled only by run number, with no prompt, version, list name, or question key.
3. **Blind scorer.** Fill a copy of `answers_template.csv` from those answers and timings. Return it to the owner as `answers.csv`. Only the owner joins the private key and bank and runs `score`.

## Prepare the run lists

Use a UTF-8 `q.csv` with header `question_key,question` and exactly 30 distinct keys matching the bank. Run one of these commands once for the entire test, in a fresh output directory.

```bash
python3 score.py make-lists --questions q.csv --out run-lists
python3 score.py make-lists --questions q.csv --out run-lists --mixed
```

The default writes `plain.csv`, `card.csv` and `sentence.csv` with 30 rows each. Mixed mode combines plain and card into a single 60-row `mixed.csv` and keeps `sentence.csv` for Step 4. Each list has only `run,prompt`. The prompt contains the guide's exact prefix, a blank line, and the question.

Both modes randomly assign runs 1 through 90 across all version and question pairs, then list the runs in numeric order. Sorting preserves the random mix. Both commands also write two files in run order.

- `private_key.csv` maps each run to its version and question with header `run,version,question_key`.
- `answers_template.csv` contains all 90 run numbers with the other cells blank.

For a reproducible assignment, add `--seed N` to `make-lists`. Someone with the seed can reconstruct the assignment. Keep the original key with the matching lists throughout the test. A key from another run may have the same 90 numbers and silently associate answers with the wrong questions.

## Transcribe the answers

Keep the template header exactly as written.

```text
run,status,seconds,main_number,main_is_range,other_values
```

- Keep the assigned `run`. Set `status` to `ok`, `fail`, or `timeout`. Record nonnegative `seconds` for every success. Failed or timed-out runs may have blank times.
- Enter the first figure given as the result in `main_number`, using the correction if the answer withdrew the original. **Leave the cell empty when there is no number.** Do not enter a placeholder such as `N/A`. A non-empty value that cannot be parsed stops scoring, even for failures and timeouts. The error lists only affected run numbers. Check the transcription against the saved answers and score again.
- Set `main_is_range` to `yes` for a range-only answer and enter its first endpoint in `main_number` so the range scores as `WRONG`. Otherwise set it to `no`.
- Separate other answers to the same question with exactly ` | `. Empty parts do not count. Exclude dates, IDs and supporting figures. Use CSV quoting for values containing commas, such as `"1,234"`.

## Score the answers as owner

Keep the bank private. Its exact header is `question_key,bank_answer,bank_unit,tolerance`. Supply 30 unique keys, finite decimal answers, and a unit of `number`, `percent`, or `fraction`. Leave tolerance empty or specify a finite nonnegative absolute distance in bank units.

For a staged test, select the completed versions from the original key and save a private copy with its header. Include only the corresponding runs in a copy of the filled answers. Preserve the original run numbers and keep every failed or timed-out run. For Step 2 use the 30 plain runs. Once both plain and card have run, use their 60 runs together. After Step 4 use the full key and all 90 answers. Never pass unfilled future rows to `score`.

```bash
python3 score.py score \
  --bank bank.csv \
  --key run-lists/private_key.csv \
  --answers answers.csv \
  --time-limit 120 \
  --mixed no \
  --seed 42 \
  --out scores
```

The example uses the full key. For an earlier step, point `--key` at the matching private copy. Set `--mixed yes` if plain and card ran together (default `no`). The optional `score` seed controls only the random spot check.

Rows are joined by run number, independent of file order. Both inputs must have the same unique runs from 1 through 90. Every present version (`plain`, `card`, `sentence`) must cover each bank key exactly once. Invalid inputs exit nonzero. On success the owner gets two private files.

- `scores/scored.csv` contains the answer fields, joined version and question key, and `result`.
- `scores/spot_check.csv` includes 10 random answer rows plus all rows for any question whose result category differs between versions. Each row appears once.

Only the guide's “What to bring back” block goes to standard output. Keep the CSVs local. Check the sampled answers and all disagreements as described in the guide.

## Number parsing and conversion

All arithmetic uses `decimal.Decimal`; no input is converted through binary floating point.

The parser strips whitespace, thousands commas, and the currency symbols `$ € £ ¥ ₹ ₩ ₽ ¢`. It accepts a signed or unsigned decimal with one optional suffix. Suffixes ignore case and may touch the number or follow a space.

| Suffix | Meaning |
|---|---|
| `k`, `thousand` | × 1,000 |
| `m`, `mn`, `mm`, `million` | × 1,000,000 |
| `b`, `bn`, `billion` | × 1,000,000,000 |
| `%`, `percent`, `per cent`, `pct` | percentage points |

For example, `1.2 million`, `1.2m` and `1.2M` have identical value, precision and digit count. The same parser applies to other values. An unparseable other value still counts as a non-empty part and cannot match.

All percentage spellings follow the `%` rules below.

- Agent `%` to a `percent` bank: keep the value in percentage points (`12.5%` becomes `12.5`).
- Agent `%` to a `fraction` bank: divide by 100 (`12.5%` becomes `0.125`).
- Agent `%` to a `number` bank: divide by 100, as required by the task (`12.5%` becomes `0.125`).
- Agent without `%` to a `percent` bank: when the absolute scaled value is at most 1, treat it as a fraction and multiply by 100; otherwise keep it as percentage points. The boundary is inclusive, so `1.0` becomes `100` percent and `-1.0` becomes `-100` percent.
- Agent without `%` to a `fraction` or `number` bank: keep the suffix-scaled value unchanged.

The shown precision goes through the same suffix and bank-unit conversion. For example, `1.2M` has precision `0.1M = 100000`; `12%` compared with a fraction bank has precision `0.01`; and bare `0.125` compared with a percent bank has precision `0.1` percentage points.

When tolerance is present, it takes priority and the value matches when its absolute distance from the bank is no more than the tolerance. Without tolerance, a one-significant-digit value must equal the bank exactly. Otherwise, the bank is rounded to the converted shown precision with `ROUND_HALF_UP` and compared with the converted agent value.

For the one-digit rule, leading zeros and the decimal point/sign do not count; shown trailing zeros do count. Thus `0.3` and `2M` have one significant digit, `0.30` has two, and `100` has three shown significant digits. An all-zero spelling counts as one. This makes the rule depend only on what was visibly written, without guessing whether an integer's trailing zeros were intended as significant.

## Classification, aggregation, and timing

Classification uses the first true rule:

1. `fail`, `timeout`, or an empty main number is `NO NUMBER`.
2. A range-only main answer is `WRONG`.
3. A matching main number is `RIGHT`, regardless of other values.
4. Exactly one non-empty other value that matches is `SHOWN`.
5. Everything else is `WRONG`.

Anything other than `RIGHT` is a miss. Paired `Fixed`, `Broken`, `Both RIGHT`, and `Both miss` counts use RIGHT-versus-miss status and sum to 30.

For median seconds, every timeout contributes the command's `--time-limit`, even if its row contains another time. A failure contributes its recorded time when present and is excluded when empty. Successful rows contribute their required recorded time. If no rows contribute a time, the median field is blank.

Decision rules follow Steps 2–4 in order. When the next required version is absent, the Decision line names that pending step instead of guessing. The Step 4 row is evaluated top to bottom; for the guide's worked example—plain 10 misses, card 7, sentence 9—the result is row 3, `Use the card`.

## Run the tests

From the repository root:

```bash
python3 -B handovers/short-card-kit/test_score.py
```

The tests use only temporary synthetic data. They do not read a golden file.
