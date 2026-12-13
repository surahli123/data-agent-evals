import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _helpers import SCRIPTS
import compare_runs


HEADER = "task,model,trial,pass\n"
GAP = HEADER + "x,old,1,0\nx,new,1,1\ny,old,1,FAIL\ny,new,1,PASS\n"
CATEGORIZED = """task,category,model,trial,pass,cost,latency_s
join,lookup,old,1, p ,1,10
join,lookup,old,2,f,3,30
join,lookup,new,3,YeS,2,3
join,lookup,new,4, TrUe ,8,3
join,lookup,new,5,0,14,12
sum,rollup,old,1,1,8,50
sum,rollup,new,3,false,4,4
sum,rollup,new,4, NO ,,18
old-extra,lookup,old,1,PASS,1000,1000
new-extra,unmatched,new,1,FAIL,2000,2000
third-only,lookup,third,1,FAIL,9999,9999
"""


def run_cli(contents, *flags, a="old", b="new"):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "runs.csv"
        path.write_bytes(contents if isinstance(contents, bytes) else contents.encode("utf-8"))
        return subprocess.run(
            [sys.executable, "-I", "-B", "-X", f"pycache_prefix={directory}/pycache",
             str(Path(SCRIPTS) / "compare_runs.py"), "--runs", str(path),
             "--a", a, "--b", b, *flags],
            capture_output=True, text=True,
        )


def trial_csv(*tasks):
    rows = [HEADER]
    for task, old, new in tasks:
        for model, outcomes in (("old", old), ("new", new)):
            for trial, outcome in enumerate(outcomes):
                rows.append(f"{task},{model},{trial},{outcome}\n")
    return "".join(rows)


class CompareRuns(unittest.TestCase):
    def report(self, contents, *flags, **models):
        result = run_cli(contents, "--format", "json", *flags, **models)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_equal_task_weight_with_unequal_trials(self):
        result = self.report(CATEGORIZED, "--B", "200")
        overall = result["overall"]
        # B - A by task: join = 2/3 - 1/2, sum = 0 - 1. Trial counts differ.
        self.assertAlmostEqual(overall["difference"], -5 / 12)
        self.assertAlmostEqual(overall["rate_a"], 3 / 4)
        self.assertAlmostEqual(overall["rate_b"], 1 / 3)
        self.assertEqual(overall["n_tasks"], 2)
        self.assertEqual(overall["trials"], {
            "old": {"min": 1, "median": 1.5, "max": 2},
            "new": {"min": 2, "median": 2.5, "max": 3},
        })
        self.assertEqual(overall["dropped_tasks"], {"old": ["old-extra"], "new": ["new-extra"]})
        for metric, model, weighted, raw, median, count in [
            ("cost", "old", 5, 4, 3, 3), ("cost", "new", 6, 7, 6, 4),
            ("latency_s", "old", 35, 30, 30, 3), ("latency_s", "new", 8.5, 8, 4, 5),
        ]:
            with self.subTest(metric=metric, model=model):
                self.assertEqual(overall[metric][model], {
                    "mean": weighted, "trial_mean": raw, "median": median, "n_observations": count,
                })

    def test_unequal_trial_counts_cannot_reverse_cost_and_latency_ranking(self):
        contents = "task,model,trial,pass,cost,latency_s\n"
        for task, model, count, cost in [("x", "old", 1, 1), ("x", "new", 9, 2),
                                         ("y", "old", 9, 101), ("y", "new", 1, 102)]:
            for i in range(count):
                contents += f"{task},{model},{i},PASS,{cost},{cost * 10}\n"

        overall = self.report(contents, "--B", "1")["overall"]
        for key, factor in [("cost", 1), ("latency_s", 10)]:
            for model, task_mean, trial_mean in [("old", 51, 91), ("new", 52, 12)]:
                with self.subTest(key=key, model=model):
                    summary = overall[key][model]
                    self.assertEqual(summary["mean"], task_mean * factor)
                    self.assertEqual(summary["trial_mean"], trial_mean * factor)
                    self.assertEqual(summary["n_observations"], 10)

        md = run_cli(contents, "--B", "1")
        self.assertEqual(md.returncode, 0, md.stderr)
        self.assertIn("Equal-task mean cost | Raw trial mean cost | Trial median cost"
                      " | cost observations", md.stdout)
        self.assertIn("| Overall | old | 1 / 5 / 9 | 0 | 51 | 91 | 101 | 10"
                      " | 510 | 910 | 1010 | 10 |", md.stdout)
        self.assertIn("| Overall | new | 1 / 5 / 9 | 0 | 52 | 12 | 2 | 10"
                      " | 520 | 120 | 20 | 10 |", md.stdout)

    def test_equal_task_metric_requires_coverage_of_every_shared_task(self):
        contents = ("task,model,trial,pass,cost\n"
                    "x,old,1,0,1\nx,new,1,0,2\ny,old,1,1,\ny,new,1,1,102\n")
        summary = self.report(contents, "--B", "1")["overall"]["cost"]
        self.assertEqual(summary["old"], {"mean": None, "trial_mean": 1, "median": 1,
                                          "n_observations": 1})
        self.assertEqual(summary["new"]["mean"], 52)
        md = run_cli(contents, "--B", "1")
        self.assertEqual(md.returncode, 0, md.stderr)
        self.assertIn("| Overall | old | 1 / 1 / 1 | 0 | n/a | 1 | 1 | 1 |", md.stdout)
        self.assertIn("every shared task", md.stdout)

    def test_script_documents_sibling_dependency(self):
        doc = " ".join(compare_runs.__doc__.lower().split())
        self.assertIn("imports helpers from success_rate.py in the same folder", doc)
        self.assertIn("keep both scripts together", doc)

    def test_docstring_explains_insufficient_trials(self):
        doc = " ".join(compare_runs.__doc__.split())
        self.assertIn('"insufficient trials"', doc)
        self.assertIn("at least three trials for each model", doc)
        self.assertIn("outcomes are constant within each task", doc)

    def test_single_task_interval_includes_trial_variation(self):
        contents = (HEADER + "x,old,1,PASS\nx,old,2,FAIL\nx,old,3,FAIL\n"
                    "x,new,1,PASS\nx,new,2,FAIL\nx,new,3,PASS\n")
        overall = self.report(contents)["overall"]
        self.assertAlmostEqual(overall["difference"], 1 / 3)
        self.assertEqual(overall["ci"], [-1 / 3, 1])
        self.assertEqual(overall["verdict"], "no clear difference")

    def test_swapping_models_mirrors_review_interval_and_verdict(self):
        contents = trial_csv(("x", "0000011", "00111111"))
        forward = self.report(contents)["overall"]
        reverse = self.report(contents, a="new", b="old")["overall"]
        self.assertEqual(reverse["ci"], [-forward["ci"][1], -forward["ci"][0]])
        self.assertEqual(reverse["difference"], -forward["difference"])
        self.assertEqual(forward["verdict"], "no clear difference")
        self.assertEqual(reverse["verdict"], "no clear difference")

    def test_swapping_identical_trial_distributions_mirrors_interval(self):
        contents = trial_csv(("x", "001", "001"))
        forward = self.report(contents, "--B", "19")["overall"]
        reverse = self.report(contents, "--B", "19", a="new", b="old")["overall"]
        self.assertEqual(reverse["ci"], [-forward["ci"][1], -forward["ci"][0]])

    def test_two_trials_each_are_insufficient_even_with_a_complete_gap(self):
        result = self.report(trial_csv(("x", "00", "11")), "--B", "100")["overall"]
        self.assertEqual(result["ci"], [1, 1])
        self.assertEqual(result["verdict"], "insufficient trials")

    def test_minimum_trial_counts_must_coincide_on_one_shared_task(self):
        for tasks in [(("x", "01", "11"),), (("x", "01", "111"), ("y", "000", "11"))]:
            with self.subTest(tasks=tasks):
                result = self.report(trial_csv(*tasks), "--B", "100")["overall"]
                self.assertEqual(result["verdict"], "insufficient trials")

    def test_between_task_variation_cannot_replace_within_task_variation(self):
        contents = trial_csv(("x", "000", "111"), ("y", "111", "111"))
        report = self.report(contents, "--level", "0.1", "--B", "2000")["overall"]
        self.assertEqual(report["ci"], [0.5, 0.5])
        self.assertEqual(report["verdict"], "insufficient trials")

    def test_repeated_task_occurrences_get_independent_trial_draws(self):
        contents = HEADER
        for task in ("x", "y"):
            contents += f"{task},old,1,0\n{task},new,1,0\n{task},new,2,1\n"
        # Four independent fair binary trials give probability 1/16 at either
        # extreme. Reusing a draw on repeated tasks puts 5/32 at each extreme.
        overall = self.report(contents, "--level", "0.8", "--B", "4000")["overall"]
        self.assertEqual(overall["ci"], [0.25, 0.75])

    def test_bootstrap_resamples_task_pairs(self):
        # Both models fail the hard task and pass the easy one. Every paired
        # draw has difference zero; independent draws can select different tasks.
        contents = HEADER + "hard,old,1,0\nhard,new,9,0\neasy,old,1,1\neasy,new,9,1\n"
        result = self.report(contents, "--seed", "23", "--B", "200")
        self.assertEqual(result["overall"]["ci"], [0, 0])
        self.assertEqual(result["overall"]["verdict"], "insufficient trials")
        self.assertNotIn("categories", result)
        self.assertNotIn("cost", result["overall"])
        self.assertNotIn("latency_s", result["overall"])

    def test_requested_level_changes_interval_and_verdict(self):
        contents = trial_csv(("gain", "000", "011"))
        for level, ci, verdict in [("0.1", [2 / 3, 2 / 3], "B better"),
                                   ("0.95", [0, 1], "no clear difference")]:
            with self.subTest(level=level):
                result = self.report(contents, "--B", "2000", "--seed", "23", "--level", level)
                self.assertEqual(result["overall"]["ci"], ci)
                self.assertEqual(result["overall"]["verdict"], verdict)
                self.assertEqual(result["level"], float(level))

        # For two draws the 5th and 95th percentiles interpolate the endpoints.
        # Seed 0 draws two ties then two gains; seed 1 draws a tie and a gain twice.
        contents = trial_csv(("tie", "0", "0"), ("gain", "0", "1"))
        for seed, ci in [("0", [0.05, 0.95]), ("1", [0.5, 0.5])]:
            with self.subTest(seed=seed):
                result = self.report(contents, "--B", "2", "--seed", seed, "--level", "0.9")
                self.assertEqual(result["overall"]["ci"], ci)

    def test_clear_gap_verdict_in_both_directions(self):
        contents = trial_csv(("x", "000", "011111"), ("y", "0", "1"))
        for a, b, verdict in [("old", "new", "B better"), ("new", "old", "A better")]:
            with self.subTest(a=a, b=b):
                result = self.report(contents, a=a, b=b)
                low, high = result["overall"]["ci"]
                self.assertGreater(low if a == "old" else -high, 0)
                self.assertEqual(result["overall"]["verdict"], verdict)
                self.assertEqual((result["a"], result["b"]), (a, b))
                self.assertEqual((result["B"], result["seed"], result["level"]), (20000, 0, 0.95))

    def test_category_tables_include_unmatched_tasks(self):
        categories = self.report(CATEGORIZED, "--B", "100")["categories"]
        self.assertEqual(set(categories), {"lookup", "rollup", "unmatched"})
        lookup = categories["lookup"]
        self.assertEqual(lookup["n_tasks"], 1)
        self.assertAlmostEqual(lookup["difference"], 1 / 6)
        self.assertLess(lookup["ci"][0], 0)
        self.assertGreater(lookup["ci"][1], 0)
        self.assertEqual(lookup["verdict"], "insufficient trials")
        self.assertEqual(lookup["trials"]["new"], {"min": 3, "median": 3, "max": 3})
        self.assertEqual(lookup["dropped_tasks"], {"old": ["old-extra"], "new": []})
        self.assertEqual(lookup["cost"]["new"], {"mean": 8, "trial_mean": 8, "median": 8,
                                                 "n_observations": 3})
        self.assertEqual(lookup["latency_s"]["new"], {"mean": 6, "trial_mean": 6, "median": 3,
                                                      "n_observations": 3})
        self.assertEqual(categories["rollup"]["ci"], [-1, -1])
        self.assertEqual(categories["rollup"]["verdict"], "insufficient trials")
        unmatched = categories["unmatched"]
        self.assertEqual(unmatched["n_tasks"], 0)
        self.assertIsNone(unmatched["ci"])
        self.assertIsNone(unmatched["verdict"])
        self.assertEqual(unmatched["dropped_tasks"], {"old": [], "new": ["new-extra"]})

    def test_default_markdown_prints_plain_verdict_and_categories(self):
        result = run_cli(CATEGORIZED, "--B", "100")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("insufficient trials", result.stdout.splitlines())
        self.assertIn("even an interval excluding zero cannot establish a winner", result.stdout)
        for term in ("lookup", "rollup", "old-extra", "new-extra", "trial", "cost", "latency"):
            self.assertIn(term, result.stdout.lower())

    def test_markdown_distinguishes_a_dropped_task_named_none_from_no_drops(self):
        contents = HEADER + "x,old,1,1\nx,new,1,1\nnone,old,1,0\n"
        overall = self.report(contents, "--B", "1")["overall"]
        self.assertEqual(overall["dropped_tasks"], {"old": ["none"], "new": []})
        result = run_cli(contents, "--B", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| Overall | old | 1 / 1 / 1 | 1: none |", result.stdout)
        self.assertIn("| Overall | new | 1 / 1 / 1 | 0 |", result.stdout)

    def test_optional_metric_columns_work_independently(self):
        for present, absent, category in [("cost", "latency_s", "lookup"), ("latency_s", "cost", "")]:
            with self.subTest(metric=present):
                contents = (f"\ufefftask,model,trial,pass,category,{present}\n"
                            f"x,old,1,0,{category},\nx,new,1,1,,-0.0\n")
                result = self.report(contents, "--B", "1")
                self.assertEqual(result["categories"][category]["ci"], [1, 1])
                summary = result["overall"]
                self.assertNotIn(absent, summary)
                self.assertEqual(summary[present], {
                    "old": {"mean": None, "median": None, "trial_mean": None, "n_observations": 0},
                    "new": {"mean": 0, "median": 0, "trial_mean": 0, "n_observations": 1},
                })

    def test_negative_metric_cells_exit_two(self):
        for metric in ("cost", "latency_s"):
            for value in ("-0.5", "-1e-400"):
                with self.subTest(metric=metric, value=value):
                    contents = f"task,model,trial,pass,{metric}\nx,old,1,0,0\nx,new,1,1,{value}\n"
                    self.check_invalid(contents, rf"line 3: {metric}.*non-negative")

    def test_invalid_cli_options_exit_two(self):
        for flags, models, message in [
            ([], {"b": "old"}, r"distinct|different|same"),
            (["--B", "0"], {}, "--B"), (["--B", "-1"], {}, "--B"),
            *[(["--level", level], {}, "--level") for level in ("0", "1", "-0.5", "1.5", "nan")],
        ]:
            with self.subTest(flags=flags, models=models):
                self.check_invalid(GAP, message, *flags, **models)

    def test_invalid_csv_exits_two(self):
        cases = [
            ("task,model,pass\nx,old,0\nx,new,1\n", "trial"),
            ("task,trial,pass\nx,1,0\nx,1,1\n", "model"),
            ("model,trial,pass\nold,1,0\nnew,1,1\n", "task"),
            ("task,model,trial\nx,old,1\nx,new,1\n", "pass"),
            (GAP + ",new,2,1\n", "task"),
            (GAP + "x,,2,1\n", "model"),
            (GAP + "x,new,,1\n", "trial"),
            (GAP + "x,new,2,maybe\n", "maybe"),
            (HEADER + "x,old,1,0\ny,new,1,1\n", "shared|common|paired|overlap"),
            (GAP.encode() + b"broken,new,2,\xff\n", "utf-8|decode"),
            (GAP + 'broken,new,2,"PASS\n', "csv|quote|unexpected end"),
            (GAP + "broken,new,2,1,extra\n", "column|field|row"),
            (GAP + "broken,new,2\n", "column|field|row"),
            ("task,model,trial,pass,pass\nx,old,1,0,0\nx,new,1,1,1\n", "duplicate"),
            (GAP + "x,new,1,1\n", "duplicate"),
            ("task,model,trial,pass,cost\nx,old,1,0,nan\nx,new,1,1,1\n", "cost"),
            ("task,model,trial,pass,cost\nx,old,1,0,1__0\nx,new,1,1,1\n", "invalid cost"),
            ("task,model,trial,pass,category\nx,old,1,0,join\nx,new,1,1,sum\n", "categor"),
        ]
        for contents, message in cases:
            with self.subTest(contents=contents):
                self.check_invalid(contents, message)

    def check_invalid(self, contents, message, *flags, **models):
        result = run_cli(contents, *flags, **models)
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertRegex(result.stderr.lower(), message.lower())
        self.assertNotIn("Traceback", result.stderr)
