#!/usr/bin/env python3
"""Build blinded run lists and score the short-card company test."""

import argparse
import csv
import os
import random
import re
import statistics
import sys
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext


BANK_FIELDS = ["question_key", "bank_answer", "bank_unit", "tolerance"]
KEY_FIELDS = ["run", "version", "question_key"]
ANSWER_FIELDS = [
    "run",
    "status",
    "seconds",
    "main_number",
    "main_is_range",
    "other_values",
]
QUESTION_FIELDS = ["question_key", "question"]
VERSIONS = ("plain", "card", "sentence")
STATUSES = ("ok", "fail", "timeout")
BANK_UNITS = ("number", "percent", "fraction")
RESULTS = ("RIGHT", "SHOWN", "WRONG", "NO NUMBER")
ROUNDING_MODE = ROUND_HALF_UP

PLAIN_PREFIX = (
    "If you can support an answer, start with the number. Otherwise say what is "
    "missing."
)

CARD_PREFIX = """If you can support an answer, start with the number. Otherwise say what is missing.
Read these rules before your first query.

1. Look before you count. Where your tools allow it, check the tables you use for repeated keys, empty keys, join rows with no match, filter values that do not exist, and the first and last date. Do not claim a check that you did not run.
2. Show the other reading. If a result you already have gives another value for the question, do not drop it. Lead with the value that fits the question's plain words. Give the one most important other value, and the reason for it, in the next sentence. If you see a problem but have no other value, name the problem.
3. Say what the number is. The first line must make sense if someone copies it alone: the number, what is counted, the period and the definition used. Add how recent the data is if you know it. For a count, zero is a valid answer when the filter value exists and no rows match.

Do not print a checklist."""

SENTENCE_PREFIX = """If you can support an answer, start with the number. Otherwise say what is missing.
Check your work carefully before you answer, and say in one sentence what the number counts."""

_NUMBER_RE = re.compile(
    r"(?P<number>[+-]?(?:\d+(?:\.\d*)?|\.\d+))(?P<suffix>%|[a-z]*)"
)
_CURRENCY_SYMBOLS = frozenset("$€£¥₹₩₽¢")
_PERCENT_SUFFIXES = ("%", "percent", "pct")
_SUFFIX_MULTIPLIERS = {
    **dict.fromkeys(("", *_PERCENT_SUFFIXES), Decimal("1")),
    **dict.fromkeys(("k", "thousand"), Decimal("1e3")),
    **dict.fromkeys(("m", "mn", "mm", "million"), Decimal("1e6")),
    **dict.fromkeys(("b", "bn", "billion"), Decimal("1e9")),
}


class KitError(ValueError):
    """A clear, user-correctable input error."""


class InvalidMainNumber(KitError):
    """A non-empty transcription that cannot be scored."""


@dataclass(frozen=True)
class BankEntry:
    answer: Decimal
    unit: str
    tolerance: object


@dataclass(frozen=True)
class ParsedNumber:
    value: Decimal
    precision: Decimal
    significant_digits: int
    has_percent: bool


@dataclass(frozen=True)
class Decision:
    text: str
    step4_row: object = None


def _shown_significant_digits(number_text):
    digits = number_text.lstrip("+-").replace(".", "").lstrip("0")
    return len(digits) if digits else 1


def parse_agent_number(text):
    """Parse the complete manually extracted main/other value, or return None."""
    if text is None:
        return None
    cleaned = "".join(
        character
        for character in str(text).strip()
        if not character.isspace() and character not in _CURRENCY_SYMBOLS
    ).replace(",", "")
    match = _NUMBER_RE.fullmatch(cleaned.lower())
    if not match:
        return None

    number_text = match.group("number")
    suffix = match.group("suffix")
    if suffix not in _SUFFIX_MULTIPLIERS:
        return None
    try:
        base_value = Decimal(number_text)
    except InvalidOperation:
        return None
    if not base_value.is_finite():
        return None

    unsigned = number_text.lstrip("+-")
    decimal_places = len(unsigned.split(".", 1)[1]) if "." in unsigned else 0
    multiplier = _SUFFIX_MULTIPLIERS[suffix]
    return ParsedNumber(
        value=base_value * multiplier,
        precision=Decimal("1").scaleb(-decimal_places) * multiplier,
        significant_digits=_shown_significant_digits(number_text),
        has_percent=suffix in _PERCENT_SUFFIXES,
    )


def convert_to_bank_unit(parsed, bank_unit):
    """Return (value, shown precision) expressed in the bank's unit."""
    if bank_unit not in BANK_UNITS:
        raise KitError(f"unknown bank_unit: {bank_unit!r}")

    factor = Decimal("1")
    if parsed.has_percent and bank_unit in ("fraction", "number"):
        factor = Decimal("0.01")
    elif not parsed.has_percent and bank_unit == "percent":
        if abs(parsed.value) <= Decimal("1"):
            factor = Decimal("100")
    return parsed.value * factor, parsed.precision * factor


def _quantize_half_up(value, precision):
    value_tuple = value.as_tuple()
    needed_precision = (
        len(value_tuple.digits)
        + abs(value_tuple.exponent)
        + abs(precision.adjusted())
        + 20
    )
    with localcontext() as context:
        context.prec = max(50, needed_precision)
        return value.quantize(precision, rounding=ROUNDING_MODE)


def number_matches(parsed, bank):
    converted, precision = convert_to_bank_unit(parsed, bank.unit)
    if bank.tolerance is not None:
        return abs(converted - bank.answer) <= bank.tolerance
    if parsed.significant_digits == 1:
        return converted == bank.answer
    return _quantize_half_up(bank.answer, precision) == converted


def classify_row(row, bank):
    main = parse_agent_number(row["main_number"])
    if row["main_number"] and main is None:
        raise InvalidMainNumber("unparseable main_number")
    if row["status"] in ("fail", "timeout") or main is None:
        return "NO NUMBER"
    if row["main_is_range"] == "yes":
        return "WRONG"
    if number_matches(main, bank):
        return "RIGHT"

    other_values = [
        value.strip()
        for value in row["other_values"].split(" | ")
        if value.strip()
    ]
    if len(other_values) == 1:
        other = parse_agent_number(other_values[0])
        if other is not None and number_matches(other, bank):
            return "SHOWN"
    return "WRONG"


def at_least_three_fewer(candidate_misses, baseline_misses):
    return candidate_misses <= baseline_misses - 3


def make_decision(misses):
    if "plain" not in misses:
        return Decision("Pending Step 2: plain version is absent")

    plain_misses = misses["plain"]
    if plain_misses < 5:
        return Decision("Stop: too few errors")
    if plain_misses > 15:
        return Decision("Stop: check data access or metric definitions")
    if "card" not in misses:
        return Decision("Pending Step 3: card version is absent")

    card_misses = misses["card"]
    if not at_least_three_fewer(card_misses, plain_misses):
        return Decision("Stop: use neither")
    if "sentence" not in misses:
        return Decision("Pending Step 4: sentence version is absent")

    sentence_misses = misses["sentence"]
    if at_least_three_fewer(card_misses, sentence_misses):
        return Decision("Use the card", 1)
    if at_least_three_fewer(sentence_misses, plain_misses):
        return Decision("Use the sentence", 2)
    return Decision("Use the card", 3)


def paired_counts(first, second):
    if set(first) != set(second):
        raise KitError("paired versions do not cover the same question keys")
    counts = {"Fixed": 0, "Broken": 0, "Both RIGHT": 0, "Both miss": 0}
    for key in first:
        first_right = first[key] == "RIGHT"
        second_right = second[key] == "RIGHT"
        if not first_right and second_right:
            counts["Fixed"] += 1
        elif first_right and not second_right:
            counts["Broken"] += 1
        elif first_right and second_right:
            counts["Both RIGHT"] += 1
        else:
            counts["Both miss"] += 1
    return counts


def _parse_decimal(text, field, row_number, allow_empty=False):
    if text == "" and allow_empty:
        return None
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        raise KitError(f"row {row_number}: {field} is not a number")
    if not value.is_finite():
        raise KitError(f"row {row_number}: {field} must be finite")
    return value


def _read_csv(path, expected_fields):
    try:
        with open(path, "r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != expected_fields:
                raise KitError(
                    f"{path}: expected columns {','.join(expected_fields)}"
                )
            rows = list(reader)
            for row_number, row in enumerate(rows, 2):
                if None in row or None in row.values():
                    raise KitError(f"row {row_number}: wrong number of CSV fields")
            return rows
    except csv.Error as error:
        raise KitError(f"{path}: invalid CSV: {error}")


def load_bank(path):
    rows = _read_csv(path, BANK_FIELDS)
    if len(rows) != 30:
        raise KitError(f"bank.csv must contain exactly 30 rows; found {len(rows)}")

    bank = {}
    for row_number, row in enumerate(rows, 2):
        key = row["question_key"]
        if not key:
            raise KitError(f"row {row_number}: question_key is empty")
        if key in bank:
            raise KitError(f"row {row_number}: duplicate question_key {key!r}")
        unit = row["bank_unit"]
        if unit not in BANK_UNITS:
            raise KitError(f"row {row_number}: unknown bank_unit {unit!r}")
        answer = _parse_decimal(row["bank_answer"], "bank_answer", row_number)
        tolerance = _parse_decimal(
            row["tolerance"], "tolerance", row_number, allow_empty=True
        )
        if tolerance is not None and tolerance < 0:
            raise KitError(f"row {row_number}: tolerance must not be negative")
        bank[key] = BankEntry(answer, unit, tolerance)
    return bank


def _read_runs(path, fields):
    runs = {}
    valid_runs = {str(i) for i in range(1, 30 * len(VERSIONS) + 1)}
    for row_number, row in enumerate(_read_csv(path, fields), 2):
        run = row["run"]
        if run not in valid_runs:
            raise KitError(f"{path}, row {row_number}: invalid run (expected 1 to 90)")
        if run in runs:
            raise KitError(f"{path}, row {row_number}: duplicate run {run}")
        runs[run] = row
    return runs


def load_answers(path, key_path, bank):
    keys = _read_runs(key_path, KEY_FIELDS)
    answers = _read_runs(path, ANSWER_FIELDS)
    unknown = answers.keys() - keys.keys()
    missing = keys.keys() - answers.keys()
    if unknown:
        raise KitError("unknown runs in answers: " + ", ".join(sorted(unknown, key=int)))
    if missing:
        raise KitError("missing runs in answers: " + ", ".join(sorted(missing, key=int)))

    rows = [keys[run] | answer for run, answer in answers.items()]
    seen_by_version = {version: set() for version in VERSIONS}

    for row_number, row in enumerate(rows, 2):
        version = row["version"]
        if version not in VERSIONS:
            raise KitError(f"row {row_number}: unknown version {version!r}")
        status = row["status"]
        if status not in STATUSES:
            raise KitError(f"row {row_number}: unknown status {status!r}")
        key = row["question_key"]
        if key not in bank:
            raise KitError(f"row {row_number}: unknown question_key {key!r}")
        if key in seen_by_version[version]:
            raise KitError(
                f"row {row_number}: duplicate question_key {key!r} "
                f"for version {version!r}"
            )
        seen_by_version[version].add(key)

        if row["main_is_range"] not in ("yes", "no"):
            raise KitError(
                f"row {row_number}: main_is_range must be 'yes' or 'no'"
            )
        seconds = _parse_decimal(
            row["seconds"], "seconds", row_number, allow_empty=True
        )
        if status == "ok" and seconds is None:
            raise KitError(f"row {row_number}: seconds is required for status 'ok'")
        if seconds is not None and seconds < 0:
            raise KitError(f"row {row_number}: seconds must not be negative")

    for version, seen in seen_by_version.items():
        if seen and seen != bank.keys():
            raise KitError(
                f"version {version!r} must contain exactly 30 rows covering all bank keys; "
                f"found {len(seen)}"
            )
    return rows


def median_seconds(rows, time_limit):
    values = []
    for row in rows:
        if row["status"] == "timeout":
            values.append(time_limit)
        elif row["seconds"] != "":
            values.append(Decimal(row["seconds"]))
    return statistics.median(values) if values else None


def _write_csv(path, fields, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _load_questions(path):
    rows = _read_csv(path, QUESTION_FIELDS)
    if len(rows) != 30:
        raise KitError(f"q.csv must contain exactly 30 rows; found {len(rows)}")
    seen = set()
    for row_number, row in enumerate(rows, 2):
        key = row["question_key"]
        if not key:
            raise KitError(f"row {row_number}: question_key is empty")
        if key in seen:
            raise KitError(f"row {row_number}: duplicate question_key {key!r}")
        if not row["question"]:
            raise KitError(f"row {row_number}: question is empty")
        seen.add(key)
    return rows


def make_lists(questions_path, out_dir, mixed=False, seed=None):
    questions = _load_questions(questions_path)
    os.makedirs(out_dir, exist_ok=True)

    prefixes = {
        "plain": PLAIN_PREFIX,
        "card": CARD_PREFIX,
        "sentence": SENTENCE_PREFIX,
    }
    assignments = [(version, question) for version in VERSIONS for question in questions]
    random.Random(seed).shuffle(assignments)
    lists = {}
    private_rows = []
    for run, (version, question) in enumerate(assignments, 1):
        name = "mixed" if mixed and version in ("plain", "card") else version
        prompt = f"{prefixes[version]}\n\n{question['question']}"
        lists.setdefault(name, []).append({"run": run, "prompt": prompt})
        private_rows.append(
            {"run": run, "version": version, "question_key": question["question_key"]}
        )

    for name, rows in lists.items():
        _write_csv(os.path.join(out_dir, name + ".csv"), ["run", "prompt"], rows)
    _write_csv(os.path.join(out_dir, "private_key.csv"), KEY_FIELDS, private_rows)
    _write_csv(
        os.path.join(out_dir, "answers_template.csv"),
        ANSWER_FIELDS,
        ({"run": row["run"]} for row in private_rows),
    )


def _decimal_text(value):
    if value is None:
        return ""
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _version_summary(scored_rows, time_limit):
    summary = {}
    result_maps = {}
    misses = {}
    for version in VERSIONS:
        version_rows = [row for row in scored_rows if row["version"] == version]
        if not version_rows:
            continue
        counts = {result: 0 for result in RESULTS}
        for row in version_rows:
            counts[row["result"]] += 1
        counts["Timeouts"] = sum(
            row["status"] == "timeout" for row in version_rows
        )
        counts["Median seconds"] = median_seconds(version_rows, time_limit)
        summary[version] = counts
        result_maps[version] = {
            row["question_key"]: row["result"] for row in version_rows
        }
        misses[version] = len(version_rows) - counts["RIGHT"]
    return summary, result_maps, misses


def _spot_check_rows(scored_rows, seed):
    random_count = min(10, len(scored_rows))
    selected = set(random.Random(seed).sample(range(len(scored_rows)), random_count))

    results_by_key = {}
    for row in scored_rows:
        results_by_key.setdefault(row["question_key"], set()).add(row["result"])
    differing_keys = {
        key for key, results in results_by_key.items() if len(results) > 1
    }
    selected.update(
        index
        for index, row in enumerate(scored_rows)
        if row["question_key"] in differing_keys
    )
    return [scored_rows[index] for index in sorted(selected)]


def _print_report(summary, pairs, mixed, decision):
    print(
        "Step 1, the agent's answers (yes / no / not known): "
        "1 __  2 __  3 __  4 __  5 __"
    )
    print(
        "Step 1, what you found in the settings (yes / no):  "
        "1 __  3 __  4 __"
    )
    print()
    print("            RIGHT   SHOWN   WRONG   NO NUMBER   Timeouts   Median seconds")
    for version, label in (("plain", "Plain"), ("card", "Card"), ("sentence", "Sentence")):
        if version not in summary:
            print(label)
            continue
        counts = summary[version]
        print(
            f"{label:<12}{counts['RIGHT']:>5}   {counts['SHOWN']:>5}   "
            f"{counts['WRONG']:>5}   {counts['NO NUMBER']:>9}   "
            f"{counts['Timeouts']:>8}   "
            f"{_decimal_text(counts['Median seconds']):>14}"
        )
    print()
    print("                    Fixed   Broken   Both RIGHT   Both miss")
    for pair_key, label in (
        (("plain", "card"), "Plain to card"),
        (("card", "sentence"), "Card to sentence"),
    ):
        if pair_key not in pairs:
            print(label)
            continue
        counts = pairs[pair_key]
        print(
            f"{label:<20}{counts['Fixed']:>5}   {counts['Broken']:>6}   "
            f"{counts['Both RIGHT']:>10}   {counts['Both miss']:>9}"
        )
    print()
    print(f"Plain and card run in mixed order? {mixed}")
    print(f"Decision: {decision.text}")


def score_files(bank_path, answers_path, key_path, time_limit, mixed, seed, out_dir):
    bank = load_bank(bank_path)
    rows = load_answers(answers_path, key_path, bank)
    scored_rows = []
    invalid_runs = []
    for row in rows:
        try:
            result = classify_row(row, bank[row["question_key"]])
        except InvalidMainNumber:
            invalid_runs.append(row["run"])
        else:
            scored_rows.append(dict(row, result=result))
    if invalid_runs:
        runs = ", ".join(sorted(invalid_runs, key=int))
        raise KitError(f"unparseable main_number for runs: {runs}")

    os.makedirs(out_dir, exist_ok=True)
    output_fields = KEY_FIELDS + ANSWER_FIELDS[1:] + ["result"]
    _write_csv(os.path.join(out_dir, "scored.csv"), output_fields, scored_rows)
    _write_csv(
        os.path.join(out_dir, "spot_check.csv"),
        output_fields,
        _spot_check_rows(scored_rows, seed),
    )

    summary, result_maps, misses = _version_summary(scored_rows, time_limit)
    pairs = {}
    for first, second in (("plain", "card"), ("card", "sentence")):
        if first in result_maps and second in result_maps:
            counts = paired_counts(result_maps[first], result_maps[second])
            if sum(counts.values()) != 30:
                raise KitError(f"paired row {first!r} to {second!r} does not sum to 30")
            pairs[(first, second)] = counts
    decision = make_decision(misses)
    _print_report(summary, pairs, mixed, decision)


def _positive_decimal(text):
    try:
        value = Decimal(text)
    except InvalidOperation:
        raise argparse.ArgumentTypeError("must be a number")
    if not value.is_finite() or value <= 0:
        raise argparse.ArgumentTypeError("must be a finite number greater than zero")
    return value


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    make_parser = subparsers.add_parser("make-lists")
    make_parser.add_argument("--questions", required=True)
    make_parser.add_argument("--out", required=True)
    make_parser.add_argument("--mixed", action="store_true")
    make_parser.add_argument("--seed", type=int)

    score_parser = subparsers.add_parser("score")
    score_parser.add_argument("--bank", required=True)
    score_parser.add_argument("--key", required=True)
    score_parser.add_argument("--answers", required=True)
    score_parser.add_argument("--time-limit", required=True, type=_positive_decimal)
    score_parser.add_argument("--mixed", choices=("yes", "no"), default="no")
    score_parser.add_argument("--seed", type=int)
    score_parser.add_argument("--out", required=True)
    return parser


def main(argv=None):
    parser = build_parser()
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "make-lists":
            make_lists(
                arguments.questions,
                arguments.out,
                mixed=arguments.mixed,
                seed=arguments.seed,
            )
        else:
            score_files(
                arguments.bank,
                arguments.answers,
                arguments.key,
                arguments.time_limit,
                arguments.mixed,
                arguments.seed,
                arguments.out,
            )
    except (KitError, OSError) as error:
        parser.exit(2, f"error: {error}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
