"""Check published command examples and CLI behavior relied on by the skill."""
import argparse
import importlib
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import unittest
from unittest.mock import patch

import _helpers as h
import sample_traces


SKILL = Path(h.SCRIPTS).parent
# Commands occur in inline code (including tables) and on standalone shell lines.
COMMAND = re.compile(
    r"(?:^|`)[ \t]*(?:\$[ \t]+)?((?:[\w./-]+[ \t]+)*(?:\.{1,2}/)?(?:scripts/)?)"
    r"([\w-]+\.py)[ \t]+([^`\n]+)", re.MULTILINE,
)


def documented_commands():
    docs = [SKILL / "SKILL.md", *sorted((SKILL / "references").glob("*.md"))]
    for doc in docs:
        markdown = doc.read_text(encoding="utf-8").replace("\\\n", " ")
        for prefix, name, args in COMMAND.findall(markdown):
            yield doc.name, prefix, name, args


class DocCommands(unittest.TestCase):
    def test_documented_commands_use_python3(self):
        for doc, prefix, name, args in documented_commands():
            with self.subTest(doc=doc, command=f"{prefix}{name} {args}"):
                self.assertEqual(prefix, "python3 scripts/", "use python3 scripts/ from the skill root")

    def test_documented_commands_use_concrete_options(self):
        for doc, _, name, args in documented_commands():
            with self.subTest(doc=doc, script=name):
                self.assertNotRegex(args, r"\[\s*-{1,2}\w", "write the example without optional brackets")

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
        with patch.object(argparse.ArgumentParser, "parse_args", parse_only):
            for doc, _, name, args in documented_commands():
                with self.subTest(doc=doc, command=f"{name} {args}"):
                    self.assertTrue((SKILL / "scripts" / name).is_file(), name)
                    script = importlib.import_module(Path(name).stem)
                    with self.assertRaises(Parsed):
                        script.main(shlex.split(args))
                count += 1
        self.assertGreater(count, 0, "no documented commands found")

    def test_documented_commands_run_on_fixtures(self):
        directory = Path(h.tmpdir(self))
        trace = '{"id":1,"failed":true,"score":0.5,"from_state":"SelectTables","in_state":"GenerateSQL"}\n'
        production = "judge\nPass\nFail\n"
        inputs = {
            "traces.jsonl": trace,
            "sessions.jsonl": trace,
            "failed.jsonl": trace,
            "failed-sessions.jsonl": trace,
            "labels.csv": "criterion,rater_a,rater_b\nsql,Pass,Pass\nsql,Fail,Fail\n",
            "test.csv": "human,judge\nPass,Pass\nFail,Fail\n",
            "prod.csv": production,
            "unlabeled.csv": production,
            "runs.csv": "task,model,trial,pass\nsql,model_a,1,Pass\nsql,model_b,1,Pass\n",
            "source.txt": "The north garden has red tulips and yellow roses along its stone walkway.\n",
        }
        paths = {name: h.write(directory, name, content) for name, content in inputs.items()}
        output_dir = directory / "out"
        output_dir.mkdir()
        h.write(output_dir, "result.md", "Both invoices were paid on Friday and entered in the ledger on Monday.\n")
        paths["out/"] = str(output_dir)

        output_markers = {
            "sample_traces.py": '"_population_sample"',
            "kappa.py": "sql",
            "success_rate.py": "pass[ _]rate",  # Markdown or JSON
            "transition_heatmap.py": "Failed traces counted: 1",
            "compare_runs.py": "no clear difference",
            "ngram_overlap.py": "files=1 runs=0",
        }
        for index, (doc, prefix, name, args) in enumerate(documented_commands()):
            command = f"{prefix}{name} {args}"
            with self.subTest(doc=doc, command=command):
                _, script, *tokens = shlex.split(command)
                argv = [paths.get(token, token) for token in tokens]
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-X", f"pycache_prefix={directory / str(index)}", script, *argv],
                    cwd=SKILL, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
                self.assertRegex(result.stdout, output_markers[name])


class ReferenceGuidance(unittest.TestCase):
    """The reference a user opens should carry the full grading rule."""

    def reference(self, name):
        return (SKILL / "references" / f"{name}.md").read_text(encoding="utf-8").lower()

    def test_stream_gates_explain_conditional_interval(self):
        for name in ("eval-ci", "eval-audit", "validate-evaluator", "improve", "trace-analysis"):
            with self.subTest(reference=name):
                doc = self.reference(name)
                for term in ("conditional", "labeled test pairs"):
                    self.assertIn(term, doc)
                if name != "trace-analysis":  # Trace analysis reports prevalence without a gate.
                    for term in ("fixed", "small random sample", "larger random sample", "lower bound"):
                        self.assertIn(term, doc)
                    self.assertRegex(doc, r"understates [^.]*uncertainty")

    def test_result_comparators_declare_order_and_multiplicity(self):
        references = (
            "build-review-interface", "error-analysis", "eval-audit", "eval-ci", "evaluate-rag",
            "generate-synthetic-data", "improve", "multi-turn-eval", "tool-use-eval", "trace-analysis",
            "validate-evaluator", "write-judge-prompt",
        )
        for name in references:
            with self.subTest(reference=name):
                doc = self.reference(name)
                comparison = next((p for p in doc.split("\n\n") if "multiset" in p), "")
                for field in ("sort key", "direction", "tie", "numeric tolerance", "unordered", "duplicate"):
                    self.assertIn(field, comparison, "missing comparison rule at the point of grading")
                self.assertIn("only", comparison)
                self.assertNotRegex(doc, r"\bignore (?:the )?row order\b")

    def test_rollback_requires_confirmed_regression(self):
        doc = self.reference("improve")
        for term in ("before iterating", "tolerated drop", "number of repeated runs", "decision method",
                     "confirmed regression", "dev data", "never used for selection", "b09-004 must"):
            self.assertIn(term, doc)
        self.assertRegex(doc, r"inconclusive[^.]*rerun")
        self.assertIn("(should) [x-01]", doc)
        self.assertRegex(doc, r"unverified secondary.*?\[x-07\]")
        self.assertNotRegex(doc, r"\((?:should|must)\)\s*\[x-07\]|\[x-07 (?:should|must)\]")

    def test_ambiguous_items_share_one_grading_field(self):
        for name in ("generate-synthetic-data", "multi-turn-eval", "validate-evaluator",
                     "write-judge-prompt", "improve"):
            with self.subTest(reference=name):
                doc = self.reference(name)
                for term in ("`expected_behavior`", "`must ask`", "`default allowed (state the definition)`"):
                    self.assertIn(term, doc)
                # The same stated default should fail a case that calls for clarification.
                self.assertRegex(doc, r"fails\s+(?:a\s+)?`must ask`")
                self.assertNotRegex(doc, r"pass (?:only )?if the agent asks (?:instead of|or states its assumption)")
                self.assertNotIn('"ask, or state the assumption"', doc)
        ui = self.reference("build-review-interface").splitlines()
        for heading in ("**verdict criterion.", "**golden-set export."):
            with self.subTest(panel=heading):
                line = next(line for line in ui if heading in line)
                self.assertIn("`expected_behavior`", line)
                self.assertRegex(line, r"permitted (?:default )?definition")

    def test_golden_items_allow_equivalent_sql_sources(self):
        for name in ("eval-ci", "tool-use-eval", "generate-synthetic-data", "eval-audit",
                     "evaluate-rag", "build-review-interface"):
            with self.subTest(reference=name):
                doc = self.reference(name)
                for field in ("authorized scope", "required business conditions", "allowed equivalent sources"):
                    self.assertIn(field, doc)
                if name != "build-review-interface":  # The UI exports the conditions for the grader.
                    self.assertIn("base table", doc)
                    self.assertIn("authorized view", doc)
                    self.assertRegex(doc, r"physical table[^.]*\bonly (?:if|when|for)\b")
        for name in ("tool-use-eval", "eval-ci"):
            with self.subTest(intermediate_checks=name):
                self.assertRegex(self.reference(name), r"intermediate[^.]*condition|intermediate[^.]*filter")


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
