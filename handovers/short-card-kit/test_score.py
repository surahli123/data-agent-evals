import csv
import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal, ROUND_DOWN
from unittest import mock

import score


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


def write_csv(path, fieldnames, rows):
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def bank_rows(answer="10", unit="number", tolerance=""):
    return [
        {
            "question_key": f"Q{index:02d}",
            "bank_answer": answer,
            "bank_unit": unit,
            "tolerance": tolerance,
        }
        for index in range(1, 31)
    ]


def read_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def key_rows(version="plain", offset=0):
    return [
        {"run": str(offset + i), "version": version, "question_key": f"Q{i:02d}"}
        for i in range(1, 31)
    ]


def answer_rows(main_number="10", offset=0):
    return [
        {
            "run": str(offset + index),
            "status": "ok",
            "seconds": "1",
            "main_number": main_number,
            "main_is_range": "no",
            "other_values": "",
        }
        for index in range(1, 31)
    ]


class ParsingAndMatchingTests(unittest.TestCase):
    def entry(self, answer, unit="number", tolerance=None):
        return score.BankEntry(Decimal(answer), unit, tolerance)

    def assert_matches(self, text, answer, unit="number", tolerance=None):
        parsed = score.parse_agent_number(text)
        self.assertIsNotNone(parsed)
        self.assertTrue(score.number_matches(parsed, self.entry(answer, unit, tolerance)))

    def assert_misses(self, text, answer, unit="number", tolerance=None):
        parsed = score.parse_agent_number(text)
        self.assertIsNotNone(parsed)
        self.assertFalse(score.number_matches(parsed, self.entry(answer, unit, tolerance)))

    def test_parser_strips_currency_spaces_and_commas(self):
        parsed = score.parse_agent_number(" - $ 1,234.50 K ")
        self.assertEqual(parsed.value, Decimal("-1234500"))
        self.assertEqual(parsed.precision, Decimal("10"))
        self.assertEqual(parsed.significant_digits, 6)
        self.assertFalse(parsed.has_percent)

    def test_parser_accepts_every_suffix_and_scale(self):
        cases = {
            "2K": Decimal("2000"),
            "2k": Decimal("2000"),
            "2M": Decimal("2000000"),
            "2B": Decimal("2000000000"),
            "2bn": Decimal("2000000000"),
            ".5": Decimal("0.5"),
            "+5": Decimal("5"),
            "12.5%": Decimal("12.5"),
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(score.parse_agent_number(text).value, expected)

    def test_suffix_aliases_preserve_value_precision_and_digits(self):
        for aliases, scale, percent in (
            (("k", "thousand"), "1e3", False),
            (("m", "mn", "mm", "million"), "1e6", False),
            (("b", "bn", "billion"), "1e9", False),
            (("%", "percent", "per cent", "pct"), "1", True),
        ):
            for alias in aliases:
                for suffix in (alias, " " + alias, alias.upper(), " " + alias.title()):
                    with self.subTest(suffix=suffix):
                        self.assertEqual(
                            score.parse_agent_number("1.2" + suffix),
                            score.ParsedNumber(Decimal("1.2") * Decimal(scale),
                                               Decimal("0.1") * Decimal(scale), 2, percent),
                        )

    def test_word_forms_follow_rounding_percent_and_one_digit_rules(self):
        self.assert_matches("1.2 million", "1249999")
        self.assert_misses("1.2m", "1250000")
        self.assert_matches("12.5 percent", "0.125", "fraction")
        self.assert_matches("3 thousand", "3000")
        self.assert_misses("3 thousand", "3100")

    def test_parser_rejects_unparseable_or_nonfinite_text(self):
        for text in ("", "about 4", "1.2.3", "NaN", "Infinity", "3trillion", "2BN%"):
            with self.subTest(text=text):
                self.assertIsNone(score.parse_agent_number(text))

    def test_percent_agent_converts_to_fraction(self):
        self.assert_matches("12.5%", "0.125", "fraction")

    def test_percent_agent_converts_to_number(self):
        self.assert_matches("12.5%", "0.125", "number")

    def test_percent_agent_stays_in_percent_points_for_percent_bank(self):
        self.assert_matches("12.5%", "12.5", "percent")

    def test_bare_fraction_converts_to_percent_points(self):
        self.assert_matches("0.125", "12.5", "percent")
        self.assert_matches("-0.125", "-12.5", "percent")

    def test_bare_value_over_one_is_already_percent_points(self):
        self.assert_matches("12.5", "12.5", "percent")

    def test_bare_value_at_one_uses_fraction_conversion(self):
        self.assert_matches("1.0", "100", "percent")

    def test_suffix_precision_is_scaled(self):
        parsed = score.parse_agent_number("1.2M")
        converted, precision = score.convert_to_bank_unit(parsed, "number")
        self.assertEqual(converted, Decimal("1200000"))
        self.assertEqual(precision, Decimal("100000"))
        self.assertTrue(
            score.number_matches(parsed, self.entry("1249999", "number"))
        )

    def test_precision_rounds_bank_half_up(self):
        self.assert_matches("1.3", "1.25")
        self.assert_misses("1.2", "1.25")

    def test_precision_is_converted_with_percent_to_fraction(self):
        parsed = score.parse_agent_number("12%")
        converted, precision = score.convert_to_bank_unit(parsed, "fraction")
        self.assertEqual(converted, Decimal("0.12"))
        self.assertEqual(precision, Decimal("0.01"))
        self.assertTrue(
            score.number_matches(parsed, self.entry("0.124", "fraction"))
        )

    def test_one_significant_digit_requires_exact_bank_value(self):
        for text, answer, unit in (
            ("4%", "4.4", "percent"),
            ("0.3", "0.31", "number"),
            ("5", "5.4", "number"),
            ("2M", "2100000", "number"),
        ):
            with self.subTest(text=text):
                self.assert_misses(text, answer, unit)
        self.assert_matches("4%", "4", "percent")
        self.assert_matches("2M", "2000000", "number")

    def test_tolerance_wins_over_one_digit_rule(self):
        self.assert_matches("4%", "4.4", "percent", Decimal("0.5"))
        self.assert_misses("4%", "4.6", "percent", Decimal("0.5"))

    def test_precision_mutation_is_observable(self):
        parsed = score.parse_agent_number("1.3")
        entry = self.entry("1.25")
        self.assertTrue(score.number_matches(parsed, entry))
        with mock.patch.object(score, "ROUNDING_MODE", ROUND_DOWN):
            self.assertFalse(score.number_matches(parsed, entry))


class ClassificationTests(unittest.TestCase):
    def setUp(self):
        self.bank = score.BankEntry(Decimal("10"), "number", None)
        self.row = {
            "status": "ok",
            "main_number": "10",
            "main_is_range": "no",
            "other_values": "",
        }

    def classify(self, **changes):
        row = dict(self.row)
        row.update(changes)
        return score.classify_row(row, self.bank)

    def test_fail_timeout_and_empty_are_no_number(self):
        cases = (
            {"status": "fail"},
            {"status": "timeout"},
            {"main_number": ""},
        )
        for changes in cases:
            with self.subTest(changes=changes):
                self.assertEqual(self.classify(**changes), "NO NUMBER")

    def test_range_is_wrong_even_if_main_number_matches(self):
        self.assertEqual(self.classify(main_is_range="yes"), "WRONG")

    def test_matching_main_is_right_regardless_of_other_values(self):
        self.assertEqual(
            self.classify(other_values="3 | 4 | 5"),
            "RIGHT",
        )

    def test_one_matching_other_value_is_shown(self):
        self.assertEqual(
            self.classify(main_number="9", other_values="0.01 thousand"),
            "SHOWN",
        )

    def test_nonmatching_other_value_is_wrong(self):
        self.assertEqual(
            self.classify(main_number="9", other_values="8"),
            "WRONG",
        )

    def test_two_other_values_are_wrong_even_when_one_matches(self):
        self.assertEqual(
            self.classify(main_number="9", other_values="10 | 8"),
            "WRONG",
        )

    def test_empty_other_parts_do_not_count(self):
        self.assertEqual(
            self.classify(main_number="9", other_values=" | 10 | "),
            "SHOWN",
        )


class DecisionTests(unittest.TestCase):
    def assert_decision(self, misses, text, row=None):
        decision = score.make_decision(misses)
        self.assertEqual(decision.text, text)
        self.assertEqual(decision.step4_row, row)

    def test_plain_with_too_few_errors_stops(self):
        self.assert_decision({"plain": 4}, "Stop: too few errors")

    def test_plain_with_too_many_errors_stops(self):
        self.assert_decision(
            {"plain": 16},
            "Stop: check data access or metric definitions",
        )

    def test_plain_boundaries_continue_to_step_three(self):
        for misses in (5, 15):
            with self.subTest(misses=misses):
                self.assert_decision(
                    {"plain": misses},
                    "Pending Step 3: card version is absent",
                )

    def test_absent_plain_leaves_step_two_pending(self):
        self.assert_decision({}, "Pending Step 2: plain version is absent")

    def test_card_without_three_fewer_misses_uses_neither(self):
        self.assert_decision(
            {"plain": 10, "card": 8},
            "Stop: use neither",
        )

    def test_passing_card_without_sentence_leaves_step_four_pending(self):
        self.assert_decision(
            {"plain": 10, "card": 7},
            "Pending Step 4: sentence version is absent",
        )

    def test_step_four_row_one_uses_card_at_exact_margin(self):
        self.assert_decision(
            {"plain": 12, "card": 6, "sentence": 9},
            "Use the card",
            1,
        )

    def test_step_four_row_two_uses_sentence_at_exact_margin(self):
        self.assert_decision(
            {"plain": 10, "card": 7, "sentence": 7},
            "Use the sentence",
            2,
        )

    def test_worked_example_reaches_row_three_and_uses_card(self):
        self.assert_decision(
            {"plain": 10, "card": 7, "sentence": 9},
            "Use the card",
            3,
        )

    def test_step_four_mutation_is_observable_at_exact_margins(self):
        strict_mutation = lambda candidate, baseline: candidate < baseline - 3
        with mock.patch.object(score, "at_least_three_fewer", strict_mutation):
            row_one = score.make_decision(
                {"plain": 12, "card": 6, "sentence": 9}
            )
            row_two = score.make_decision(
                {"plain": 10, "card": 7, "sentence": 7}
            )
        self.assertNotEqual(row_one.step4_row, 1)
        self.assertNotEqual(row_two.step4_row, 2)


class AggregationTests(unittest.TestCase):
    def test_paired_counts_cover_all_thirty_questions(self):
        first = {}
        second = {}
        for index in range(1, 31):
            key = f"Q{index:02d}"
            if index <= 3:
                first[key], second[key] = "WRONG", "RIGHT"
            elif index <= 5:
                first[key], second[key] = "RIGHT", "NO NUMBER"
            elif index <= 15:
                first[key], second[key] = "RIGHT", "RIGHT"
            else:
                first[key], second[key] = "SHOWN", "WRONG"
        counts = score.paired_counts(first, second)
        self.assertEqual(
            counts,
            {"Fixed": 3, "Broken": 2, "Both RIGHT": 10, "Both miss": 15},
        )
        self.assertEqual(sum(counts.values()), 30)

    def test_median_counts_timeout_at_limit_and_fail_as_documented(self):
        rows = [
            {"status": "ok", "seconds": "1"},
            {"status": "timeout", "seconds": ""},
            {"status": "fail", "seconds": "3"},
            {"status": "fail", "seconds": ""},
        ]
        self.assertEqual(
            score.median_seconds(rows, Decimal("10")),
            Decimal("3"),
        )

    def test_median_is_empty_when_no_row_has_a_time(self):
        rows = [{"status": "fail", "seconds": ""}]
        self.assertIsNone(score.median_seconds(rows, Decimal("10")))


class CsvValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.bank_path = os.path.join(self.temp.name, "bank.csv")
        self.answers_path = os.path.join(self.temp.name, "answers.csv")
        self.key_path = os.path.join(self.temp.name, "private_key.csv")

    def write_valid_bank(self):
        write_csv(self.bank_path, BANK_FIELDS, bank_rows())

    def assert_bank_error(self, rows, message_part):
        write_csv(self.bank_path, BANK_FIELDS, rows)
        with self.assertRaisesRegex(score.KitError, message_part):
            score.load_bank(self.bank_path)

    def assert_answer_error(self, rows, message_part, keys=None):
        self.write_valid_bank()
        bank = score.load_bank(self.bank_path)
        write_csv(self.answers_path, ANSWER_FIELDS, rows)
        write_csv(self.key_path, KEY_FIELDS, key_rows() if keys is None else keys)
        with self.assertRaisesRegex(score.KitError, message_part):
            score.load_answers(self.answers_path, self.key_path, bank)

    def test_bank_requires_exactly_thirty_rows(self):
        self.assert_bank_error(bank_rows()[:-1], "exactly 30 rows")

    def test_bank_rejects_duplicate_keys(self):
        rows = bank_rows()
        rows[-1]["question_key"] = "Q01"
        self.assert_bank_error(rows, "duplicate question_key")

    def test_bank_rejects_unknown_unit(self):
        rows = bank_rows()
        rows[0]["bank_unit"] = "ratio"
        self.assert_bank_error(rows, "unknown bank_unit")

    def test_bank_rejects_unparseable_answer(self):
        rows = bank_rows()
        rows[0]["bank_answer"] = "not-a-number"
        self.assert_bank_error(rows, "bank_answer")

    def test_bank_rejects_nonfinite_answer(self):
        rows = bank_rows()
        rows[0]["bank_answer"] = "NaN"
        self.assert_bank_error(rows, "bank_answer")

    def test_bank_rejects_invalid_tolerance(self):
        rows = bank_rows()
        rows[0]["tolerance"] = "-1"
        self.assert_bank_error(rows, "tolerance")

    def test_answers_require_thirty_rows_per_present_version(self):
        self.assert_answer_error(answer_rows()[:-1], "exactly 30 rows", key_rows()[:-1])

    def test_answers_reject_duplicate_keys_within_version(self):
        rows = key_rows()
        rows[-1]["question_key"] = "Q01"
        self.assert_answer_error(answer_rows(), "duplicate question_key", rows)

    def test_answers_reject_unknown_key(self):
        rows = key_rows()
        rows[-1]["question_key"] = "Q99"
        self.assert_answer_error(answer_rows(), "unknown question_key", rows)

    def test_answers_reject_unknown_version(self):
        rows = key_rows()
        rows[0]["version"] = "brief"
        self.assert_answer_error(answer_rows(), "unknown version", rows)

    def test_missing_or_extra_run_in_either_file_is_rejected(self):
        self.assert_answer_error(answer_rows()[:-1], "missing.*30")
        self.assert_answer_error(answer_rows(), "unknown run.*30", key_rows()[:-1])
        rows = answer_rows()
        rows[-1]["run"] = "88"
        self.assert_answer_error(rows, "unknown run.*88")

    def test_duplicate_or_empty_run_in_either_file_is_rejected(self):
        for source in ("answers", "key"):
            for run, error in (("1", "duplicate run"), ("", "invalid run")):
                with self.subTest(source=source, run=run):
                    rows, keys = answer_rows(), key_rows()
                    target = rows if source == "answers" else keys
                    target[-1]["run"] = run
                    self.assert_answer_error(rows, error, keys)

    def test_run_outside_generated_range_cannot_be_in_both_files(self):
        rows, keys = answer_rows(), key_rows()
        rows[0]["run"] = keys[0]["run"] = "91"
        self.assert_answer_error(rows, "invalid run", keys)

    def test_old_unblinded_answer_schema_is_rejected(self):
        self.write_valid_bank()
        write_csv(self.key_path, KEY_FIELDS, key_rows())
        write_csv(self.answers_path, KEY_FIELDS + ANSWER_FIELDS[1:], [])
        with self.assertRaisesRegex(score.KitError, "expected columns"):
            score.load_answers(self.answers_path, self.key_path, score.load_bank(self.bank_path))

    def test_score_requires_key_argument(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit) as err:
            score.main(["score", "--bank", self.bank_path, "--answers", self.answers_path,
                        "--time-limit", "20", "--out", self.temp.name])
        self.assertNotEqual(err.exception.code, 0)
        self.assertIn("--key", stderr.getvalue())

    def test_wrong_field_count_is_rejected_before_joining(self):
        self.write_valid_bank()
        write_csv(self.key_path, KEY_FIELDS, key_rows())
        with open(self.answers_path, "w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerow(ANSWER_FIELDS)
            writer.writerow(["1", "ok", "2", "1", "234", "no", ""])
        with self.assertRaisesRegex(score.KitError, "wrong number of CSV fields"):
            score.load_answers(self.answers_path, self.key_path, score.load_bank(self.bank_path))

    def test_invalid_main_numbers_report_only_affected_runs(self):
        self.write_valid_bank()
        write_csv(self.key_path, KEY_FIELDS, key_rows())
        rows = answer_rows()
        rows[1].update(status="fail", main_number="private failed answer")
        rows[8].update(status="timeout", main_number="private timeout")
        rows[12]["main_number"] = "secret 87424.99"
        rows[13]["main_number"] = ""
        write_csv(self.answers_path, ANSWER_FIELDS, rows[::-1])
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr), self.assertRaises(SystemExit) as err:
            score.main(["score", "--bank", self.bank_path, "--key", self.key_path,
                        "--answers", self.answers_path, "--time-limit", "10",
                        "--out", self.temp.name])
        self.assertNotEqual(err.exception.code, 0)
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "error: unparseable main_number for runs: 2, 9, 13\n")
        for name in ("scored.csv", "spot_check.csv"):
            self.assertFalse(os.path.exists(os.path.join(self.temp.name, name)))

    def test_answers_reject_unknown_status(self):
        rows = answer_rows()
        rows[0]["status"] = "error"
        self.assert_answer_error(rows, "unknown status")

    def test_answers_reject_unknown_range_flag(self):
        rows = answer_rows()
        rows[0]["main_is_range"] = "maybe"
        self.assert_answer_error(rows, "main_is_range")

    def test_answers_reject_missing_ok_seconds(self):
        rows = answer_rows()
        rows[0]["seconds"] = ""
        self.assert_answer_error(rows, "seconds")

    def test_answers_reject_nonnumeric_seconds(self):
        rows = answer_rows()
        rows[0]["seconds"] = "fast"
        self.assert_answer_error(rows, "seconds")

    def test_cli_validation_failure_exits_nonzero_with_clear_message(self):
        write_csv(self.bank_path, BANK_FIELDS, bank_rows()[:-1])
        write_csv(self.answers_path, ANSWER_FIELDS, answer_rows())
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
            score.main(
                [
                    "score",
                    "--bank",
                    self.bank_path,
                    "--key",
                    self.key_path,
                    "--answers",
                    self.answers_path,
                    "--time-limit",
                    "10",
                    "--out",
                    self.temp.name,
                ]
            )
        self.assertNotEqual(raised.exception.code, 0)
        self.assertIn("exactly 30 rows", stderr.getvalue())


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

    def test_prefix_texts_are_verbatim_from_the_guide(self):
        self.assertEqual(
            score.PLAIN_PREFIX,
            "If you can support an answer, start with the number. Otherwise say what is missing.",
        )
        self.assertEqual(
            score.CARD_PREFIX,
            """If you can support an answer, start with the number. Otherwise say what is missing.
Read these rules before your first query.

1. Look before you count. Where your tools allow it, check the tables you use for repeated keys, empty keys, join rows with no match, filter values that do not exist, and the first and last date. Do not claim a check that you did not run.
2. Show the other reading. If a result you already have gives another value for the question, do not drop it. Lead with the value that fits the question's plain words. Give the one most important other value, and the reason for it, in the next sentence. If you see a problem but have no other value, name the problem.
3. Say what the number is. The first line must make sense if someone copies it alone: the number, what is counted, the period and the definition used. Add how recent the data is if you know it. For a count, zero is a valid answer when the filter value exists and no rows match.

Do not print a checklist.""",
        )
        self.assertEqual(
            score.SENTENCE_PREFIX,
            """If you can support an answer, start with the number. Otherwise say what is missing.
Check your work carefully before you answer, and say in one sentence what the number counts.""",
        )

    def test_empty_report_layout_matches_the_guide_template(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            score._print_report(
                {},
                {},
                "no",
                score.Decision("Pending Step 2: plain version is absent"),
            )
        self.assertEqual(
            stdout.getvalue(),
            """Step 1, the agent's answers (yes / no / not known): 1 __  2 __  3 __  4 __  5 __
Step 1, what you found in the settings (yes / no):  1 __  3 __  4 __

            RIGHT   SHOWN   WRONG   NO NUMBER   Timeouts   Median seconds
Plain
Card
Sentence

                    Fixed   Broken   Both RIGHT   Both miss
Plain to card
Card to sentence

Plain and card run in mixed order? no
Decision: Pending Step 2: plain version is absent
""",
        )

    def make_lists(self, mixed=False, seed=7):
        questions = os.path.join(self.temp.name, "questions.csv")
        out = os.path.join(self.temp.name, f"lists-{mixed}-{seed}")
        write_csv(questions, ["question_key", "question"], [
            {"question_key": f"Q{i:02d}", "question": f"Question {i}?"}
            for i in range(1, 31)
        ])
        args = ["make-lists", "--questions", questions, "--out", out, "--seed", str(seed)]
        score.main(args + (["--mixed"] if mixed else []))
        return out

    def test_run_assignment_changes_with_seed_and_repeats_with_same_seed(self):
        def mapping(seed):
            keys = read_csv(os.path.join(self.make_lists(seed=seed), "private_key.csv"))
            return {row["run"]: (row["version"], row["question_key"]) for row in keys}

        first = mapping(7)
        self.assertEqual(first, mapping(7))
        second = mapping(11)
        for index in (0, 1):
            self.assertTrue(any(first[run][index] != second[run][index] for run in first))

    def test_run_ranges_do_not_identify_versions(self):
        for mixed in (False, True):
            with self.subTest(mixed=mixed):
                keys = read_csv(os.path.join(self.make_lists(mixed), "private_key.csv"))
                for version in ("plain", "card", "sentence"):
                    runs = [int(row["run"]) for row in keys if row["version"] == version]
                    self.assertEqual({(run - 1) // 30 for run in runs}, {0, 1, 2})

    def test_sorted_lists_match_key_and_blank_blind_template(self):
        prefixes = {"plain": score.PLAIN_PREFIX, "card": score.CARD_PREFIX,
                    "sentence": score.SENTENCE_PREFIX}
        for mixed in (False, True):
            with self.subTest(mixed=mixed):
                out = self.make_lists(mixed)
                template = read_csv(os.path.join(out, "answers_template.csv"))
                self.assertEqual(list(template[0]), ANSWER_FIELDS)
                self.assertEqual(template, [
                    dict.fromkeys(ANSWER_FIELDS, "") | {"run": str(i)} for i in range(1, 91)
                ])
                keys = read_csv(os.path.join(out, "private_key.csv"))
                self.assertEqual(list(keys[0]), KEY_FIELDS)
                self.assertEqual(len(keys), 90)
                by_run = {row["run"]: row for row in keys}
                self.assertEqual(
                    {(k["version"], k["question_key"]) for k in keys},
                    {(v, f"Q{i:02d}") for v in prefixes for i in range(1, 31)},
                )
                names = ["mixed", "sentence"] if mixed else list(prefixes)
                seen = []
                for name in names:
                    rows = read_csv(os.path.join(out, name + ".csv"))
                    self.assertEqual(list(rows[0]), ["run", "prompt"])
                    self.assertEqual(len(rows), 60 if name == "mixed" else 30)
                    runs = [int(row["run"]) for row in rows]
                    self.assertEqual(runs, sorted(runs))
                    seen.extend(runs)
                    for row in rows:
                        key = by_run[row["run"]]
                        version = key["version"]
                        self.assertIn(version, ("plain", "card") if name == "mixed" else (name,))
                        number = int(key["question_key"][1:])
                        self.assertEqual(row["prompt"], f"{prefixes[version]}\n\nQuestion {number}?")
                self.assertEqual(sorted(seen), list(range(1, 91)))
                if mixed:
                    for name in ("plain.csv", "card.csv"):
                        self.assertFalse(os.path.exists(os.path.join(out, name)))

    def test_score_joins_generated_key_by_run_across_stages(self):
        out = self.make_lists(mixed=True)
        bank = bank_rows()
        for i, row in enumerate(bank, 1):
            row["bank_answer"] = str(i * 1000)
        bank_path = os.path.join(out, "bank.csv")
        write_csv(bank_path, BANK_FIELDS, bank)
        keys = read_csv(os.path.join(out, "private_key.csv"))
        template = read_csv(os.path.join(out, "answers_template.csv"))
        by_run = {k["run"]: k for k in keys}
        for row in template:
            key = by_run[row["run"]]
            i = int(key["question_key"][1:])
            miss = i <= {"plain": 10, "card": 7, "sentence": 9}[key["version"]]
            row.update(status="ok", seconds="2", main_number="" if miss else f"{i} thousand",
                       main_is_range="no")
        for versions, expected in [
            (("plain",), "Pending Step 3"),
            (("plain", "card"), "Pending Step 4"),
            (("plain", "card", "sentence"), "Use the card"),
        ]:
            with self.subTest(versions=versions):
                key_path = os.path.join(out, "stage_key.csv")
                answers_path = os.path.join(out, "answers.csv")
                stage = [k for k in keys if k["version"] in versions]
                write_csv(key_path, KEY_FIELDS, reversed(stage))
                write_csv(answers_path, ANSWER_FIELDS,
                          [r for r in template if by_run[r["run"]]["version"] in versions])
                stdout = io.StringIO()
                with redirect_stdout(stdout):
                    score.main(["score", "--bank", bank_path, "--key", key_path,
                                "--answers", answers_path, "--time-limit", "10", "--out", out])
                self.assertIn("Decision: " + expected, stdout.getvalue())
                results = read_csv(os.path.join(out, "scored.csv"))
                self.assertEqual(len(results), len(stage))
                for row in results:
                    self.assertEqual({f: row[f] for f in KEY_FIELDS}, by_run[row["run"]])
                    self.assertEqual(row["result"], "RIGHT" if row["main_number"] else "NO NUMBER")

    def test_score_writes_outputs_report_and_never_prints_values(self):
        bank_path = os.path.join(self.temp.name, "bank.csv")
        answers_path = os.path.join(self.temp.name, "answers.csv")
        out_dir = os.path.join(self.temp.name, "out")
        banks = bank_rows(answer="987654321.1234")
        answers = answer_rows(main_number="$3.4K")
        key_path = os.path.join(self.temp.name, "private_key.csv")
        write_csv(key_path, KEY_FIELDS, key_rows())
        write_csv(bank_path, BANK_FIELDS, banks)
        write_csv(answers_path, ANSWER_FIELDS, answers)

        stdout = io.StringIO()
        with redirect_stdout(stdout):
            score.main(
                [
                    "score",
                    "--bank",
                    bank_path,
                    "--key",
                    key_path,
                    "--answers",
                    answers_path,
                    "--time-limit",
                    "20",
                    "--mixed",
                    "no",
                    "--seed",
                    "2",
                    "--out",
                    out_dir,
                ]
            )
        report = stdout.getvalue()
        self.assertIn("Step 1, the agent's answers", report)
        self.assertIn("RIGHT   SHOWN   WRONG   NO NUMBER", report)
        self.assertIn("Plain and card run in mixed order? no", report)
        self.assertIn("Decision: Stop: check data access or metric definitions", report)
        self.assertNotIn("987654321.1234", report)
        self.assertNotIn("$3.4K", report)

        for filename in ("scored.csv", "spot_check.csv"):
            self.assertTrue(os.path.exists(os.path.join(out_dir, filename)))
        with open(
            os.path.join(out_dir, "scored.csv"),
            encoding="utf-8",
            newline="",
        ) as handle:
            scored_rows = list(csv.DictReader(handle))
        self.assertEqual(len(scored_rows), 30)
        self.assertEqual(scored_rows[0]["result"], "WRONG")
        self.assertEqual(list(scored_rows[0]), KEY_FIELDS + ANSWER_FIELDS[1:] + ["result"])

    def test_spot_check_adds_all_rows_for_questions_with_different_results(self):
        bank_path = os.path.join(self.temp.name, "bank.csv")
        answers_path = os.path.join(self.temp.name, "answers.csv")
        out_dir = os.path.join(self.temp.name, "out")
        write_csv(bank_path, BANK_FIELDS, bank_rows(answer="10"))
        key_path = os.path.join(self.temp.name, "private_key.csv")
        write_csv(key_path, KEY_FIELDS, key_rows() + key_rows("card", offset=30))
        plain = answer_rows()
        card = answer_rows(offset=30)
        card[0]["main_number"] = "9"
        write_csv(answers_path, ANSWER_FIELDS, plain + card)

        with redirect_stdout(io.StringIO()):
            score.main(
                [
                    "score",
                    "--bank",
                    bank_path,
                    "--key",
                    key_path,
                    "--answers",
                    answers_path,
                    "--time-limit",
                    "20",
                    "--seed",
                    "17",
                    "--out",
                    out_dir,
                ]
            )
        with open(
            os.path.join(out_dir, "spot_check.csv"),
            encoding="utf-8",
            newline="",
        ) as handle:
            spot_rows = list(csv.DictReader(handle))
        q01_versions = {
            row["version"]
            for row in spot_rows
            if row["question_key"] == "Q01"
        }
        self.assertEqual(q01_versions, {"plain", "card"})


if __name__ == "__main__":
    unittest.main()
