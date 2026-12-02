import unittest

import _helpers as h
import ngram_overlap as ng

# Source words, numbered:
#  1 the 2 quick 3 brown 4 fox 5 jumps 6 over 7 the 8 lazy 9 dog 10 while 11 the 12 cat
#  13 sleeps 14 on 15 the 16 warm 17 mat 18 today
SOURCE = "The quick brown fox jumps over the lazy dog while the cat sleeps on the warm mat today."
RUN12 = "the quick brown fox jumps over the lazy dog while the cat"   # words 1-12
RUN11 = "the quick brown fox jumps over the lazy dog while the"       # words 1-11
RUN14 = RUN12 + " sleeps on"                                          # words 1-14


class FindRuns(unittest.TestCase):
    def setUp(self):
        self.grams = ng.source_grams(SOURCE, 12)

    def test_positive_control_12_words(self):
        hits = ng.find_runs("alpha beta " + RUN12 + " omega", self.grams, 12)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0][1], 12)

    def test_negative_control_11_words(self):
        self.assertEqual(ng.find_runs("alpha " + RUN11 + " zzz", self.grams, 12), [])

    def test_run_broken_by_foreign_word_is_not_a_hit(self):
        broken = "the quick brown fox jumps XXX over the lazy dog while the cat"
        self.assertEqual(ng.find_runs(broken, self.grams, 12), [])

    def test_longer_run_reported_once_with_full_length(self):
        hits = ng.find_runs(RUN14, self.grams, 12)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0][1], 14)

    def test_case_and_punctuation_insensitive(self):
        text = "THE, quick; brown-fox (jumps) over the lazy dog! while the cat."
        self.assertEqual(len(ng.find_runs(text, self.grams, 12)), 1)

    def test_cross_line_run_found_by_default_not_per_line(self):
        text = "the quick brown fox jumps over\nthe lazy dog while the cat\n"
        hits = ng.find_runs(text, self.grams, 12)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0][0], 1)  # starts on line 1
        self.assertEqual(ng.find_runs(text, self.grams, 12, per_line=True), [])

    def test_reports_start_line(self):
        text = "intro line\n\n" + RUN12 + "\n"
        self.assertEqual(ng.find_runs(text, self.grams, 12)[0][0], 3)

    def test_custom_n(self):
        grams5 = ng.source_grams(SOURCE, 5)
        self.assertEqual(len(ng.find_runs("x the quick brown fox jumps y", grams5, 5)), 1)
        self.assertEqual(ng.find_runs("x the quick brown fox y", grams5, 5), [])


class Cli(unittest.TestCase):
    def test_exit_1_on_hit_and_0_on_clean(self):
        d = h.tmpdir(self)
        src = h.write(d, "src.txt", SOURCE)
        bad = h.write(d, "bad.md", "# Title\n\n" + RUN12 + "\n")
        good = h.write(d, "good.md", "# Title\n\n" + RUN11 + " different ending words\n")
        code, out, _ = h.run_cli("ngram_overlap.py", "--source", src, bad)
        self.assertEqual(code, 1)
        self.assertIn("bad.md:3: 12 words", out)
        code, out, _ = h.run_cli("ngram_overlap.py", "--source", src, good)
        self.assertEqual(code, 0)
        self.assertIn("runs=0", out)

    def test_directory_scan_and_missing_file(self):
        d = h.tmpdir(self)
        src = h.write(d, "src.txt", SOURCE)
        sub = h.tmpdir(self)
        h.write(sub, "a.md", RUN12)
        h.write(sub, "b.py", RUN12)  # not scanned: extension filter
        code, out, _ = h.run_cli("ngram_overlap.py", "--source", src, sub)
        self.assertEqual(code, 1)
        self.assertIn("files=1", out)
        code, _, err = h.run_cli("ngram_overlap.py", "--source", src, d + "/nope.md")
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
