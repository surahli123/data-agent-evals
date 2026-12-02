"""Check published command examples and CLI behavior relied on by the skill."""
import argparse
import importlib
import json
from pathlib import Path
import re
import shlex
import unittest
from unittest.mock import patch

import _helpers as h
import sample_traces


SKILL = Path(h.SCRIPTS).parent
# Commands occur in inline code (including tables) and on standalone shell lines.
COMMAND = re.compile(
    r"(?:^|`)[ \t]*(?:\$[ \t]+)?(?:python3?[ \t]+)?(?:\.{1,2}/)?(?:scripts/)?"
    r"([\w-]+\.py)[ \t]+([^`\n]+)", re.MULTILINE,
)


class DocCommands(unittest.TestCase):
    def test_documented_arguments_parse(self):
        class Parsed(Exception):
            """Stop after the real parser accepts the example, before any file I/O."""

        parse_args = argparse.ArgumentParser.parse_args

        def parse_only(parser, argv):
            parser.allow_abbrev = False
            parser.error = self.fail
            parse_args(parser, argv)
            raise Parsed

        count = 0
        docs = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
        with patch.object(argparse.ArgumentParser, "parse_args", parse_only):
            for doc in docs:
                markdown = doc.read_text(encoding="utf-8").replace("\\\n", " ")
                for name, args in COMMAND.findall(markdown):
                    with self.subTest(doc=doc.name, command=f"{name} {args}"):
                        self.assertTrue((SKILL / "scripts" / name).is_file(), name)
                        script = importlib.import_module(Path(name).stem)
                        with self.assertRaises(Parsed):
                            script.main(shlex.split(args))
                    count += 1
        self.assertGreater(count, 0, "no documented commands found")


class KappaLabels(unittest.TestCase):
    def verdicts(self, rows, *flags):
        path = h.write(h.tmpdir(self), "labels.csv", "rater_a,rater_b\n" + rows)
        code, out, err = h.run_cli("kappa.py", "--csv", path, "--a", "rater_a", "--b", "rater_b",
                                   "--format", "json", *flags)
        self.assertEqual(code, 0, err)
        return json.loads(out)["criteria"]["(all)"]

    def test_binary_aliases_agree(self):
        rows = " Pass ,pass\npass,1\nTRUE,yes\np,PASS\n FaIL ,0\nFalse,NO\nF,fail\n"
        self.assertEqual(self.verdicts(rows)["kappa"], 1.0)

    def test_nonbinary_columns_only_strip_and_casefold(self):
        result = self.verdicts("1,pass\npass,1\n  Straße ,STRASSE\n")
        self.assertEqual(result["agree"], 1)

    def test_no_normalize_compares_verbatim(self):
        result = self.verdicts("Pass,pass\npass,1\nFail, Fail\nF,F\n", "--no-normalize")
        self.assertEqual(result["agree"], 1)


class TraceSampling(unittest.TestCase):
    def test_random_bucket_matches_population_failure_share(self):
        # Failure and uncertainty both target failures, so drawing random last exhausts them.
        traces = [{"id": i, "failed": i < 30, "score": int(i < 30)} for i in range(100)]
        failed = 0
        for seed in range(50):
            selected, report = sample_traces.sample(
                traces + traces[:30], 40, [0.5, 0.3, 0.2], seed, "failed", "score", id_field="id",
            )
            random_rows = [r for r in selected if r["_bucket"] == "random"]
            self.assertEqual(len(random_rows), 8)
            self.assertEqual(report["buckets"]["random"]["backfilled"], 0)
            failed += sum(r["failed"] for r in random_rows)
        self.assertAlmostEqual(failed / (50 * 8), 0.30, delta=0.05)

    def test_nonpositive_n_rejected(self):
        path = h.write(h.tmpdir(self), "traces.jsonl", '{"id": 1}\n')
        for n in ("0", "-1"):
            with self.subTest(n=n):
                code, out, err = h.run_cli("sample_traces.py", "--traces", path, "-n", n)
                self.assertEqual(code, 2)
                self.assertIn("-n must be at least 1", err)
                self.assertEqual(out, "")


class BootstrapArguments(unittest.TestCase):
    def test_invalid_level_and_resample_count(self):
        directory = h.tmpdir(self)
        test = h.write(directory, "test.csv", "human,judge\nPass,Pass\nFail,Fail\n")
        prod = h.write(directory, "prod.csv", "judge\nPass\n")
        for flags, message in [
            (["--level", "95", "--B", "20"], "--level must be strictly between 0 and 1"),
            (["--level", "0", "--B", "20"], "--level must be strictly between 0 and 1"),
            (["--B", "0"], "--B must be at least 1"),
        ]:
            with self.subTest(flags=flags):
                code, out, err = h.run_cli("success_rate.py", "--test", test, "--unlabeled", prod,
                                           *flags)
                self.assertEqual(code, 2)
                self.assertIn(message, err)
                self.assertEqual(out, "")
