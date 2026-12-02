from pathlib import Path
import subprocess
import sys
import tempfile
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

    def test_adjacent_hits_require_consecutive_source_positions(self):
        target = RUN14.split()
        first = " ".join(target[:7])
        second = " ".join(target[7:])
        # At N=1 all 14 target windows match, but the two passages are disjoint.
        source = second + " unrelated " + first
        for n in (1, 7):
            with self.subTest(n=n):
                hits = ng.find_runs(RUN14, ng.source_grams(source, n), n)
                self.assertEqual(hits, [(1, 7, first), (1, 7, second)])

    def test_repeated_source_windows_keep_all_maximal_target_runs(self):
        source = "a b c stop a b c d e gap b c d e f"
        hits = ng.find_runs("a b c d e f", ng.source_grams(source, 3), 3)
        self.assertEqual(hits, [(1, 5, "a b c d e"), (1, 5, "b c d e f")])

    def test_reference_links_and_definition_lines(self):
        for suffix, label in (("[see  docs]", "SEE DOCS"), ("[]", "ow")):
            with self.subTest(suffix=suffix):
                linked = RUN12.replace("brown", f"br[ow]{suffix}n")
                target = linked.replace(" over", f'\n\n[{label}]:\n  notes.md\n  "Title"\n\nover')
                self.assertEqual(ng.find_runs("[other]:\n  file.txt\n\n" + target, self.grams, 12),
                                 [(4, 12, RUN12)])

    def test_reference_definitions_keep_visible_prose(self):
        plain = " ".join("abcdefghijkl")
        grams = ng.source_grams(plain, 12)
        linked = plain.replace(" f ", " [f](url) ")
        cases = [
            ("[note]:\n  " + linked, 2),
            ('[note]: notes.md\n  "' + linked + '"', 2),
            ("[note]: notes.md " + linked, 1),
            ('[summary][note]\n\n[note]:\n  notes.md\n  "' + linked + '"', 5),
        ]
        referenced = plain.replace(" f ", " [f][note] ")
        for title in ("", ' "Details"', " 'Details'", " (Details)"):
            cases.append(("[note]: notes.md" + title + "\n" + referenced, 2))
        for target, line in cases:
            with self.subTest(target=target):
                self.assertEqual(ng.find_runs(target, grams, 12), [(line, 12, plain)])

    def test_unused_wrapped_path_cannot_bridge_an_overlap(self):
        target = RUN12.replace(" over", '\n\n[unused]:\n  notes.md\n  "Title"\n\nover')
        self.assertEqual(ng.find_runs(target, self.grams, 12), [])

    def test_html_entities_and_nonbreaking_spaces(self):
        for sep in ("&nbsp;", "&amp;", "&#160;", "&#xA0;", "&Tab;", "&#10;", "\u00a0"):
            with self.subTest(separator=sep):
                text = "Header\nintro&#10; " + RUN12.replace(" ", sep, 1)
                self.assertEqual(ng.find_runs(text, self.grams, 12, per_line=True),
                                 [(2, 12, RUN12)])

    def test_multi_character_entity_offsets(self):
        plain = RUN12.replace("brown", "fjord")
        target = "İntro\n" + plain.replace("fjord", "&fjlig;&#111;rd")
        self.assertEqual(ng.find_runs(target, ng.source_grams(plain, 12), 12),
                         [(2, 12, plain)])

    def test_code_entities_and_escaped_tags_stay_literal(self):
        for markup in ("br`&#111;`wn", "br&lt;em&gt;ow&lt;/em&gt;n"):
            with self.subTest(markup=markup):
                self.assertEqual(ng.find_runs(RUN12.replace("brown", markup), self.grams, 12), [])


class Cli(unittest.TestCase):
    def scan(self, *args):
        with tempfile.TemporaryDirectory() as cache:
            result = subprocess.run(
                [sys.executable, "-I", "-B", "-X", f"pycache_prefix={cache}",
                 str(Path(h.SCRIPTS) / "ngram_overlap.py"), *args],
                capture_output=True, text=True, timeout=10,
            )
        return result.returncode, result.stdout, result.stderr

    def test_exit_1_on_hit_and_0_on_clean(self):
        d = h.tmpdir(self)
        src = h.write(d, "src.txt", SOURCE)
        hidden = "[link](https://example.org/" + RUN12.replace(" ", "-") + ")"
        visible = RUN12.replace("fox", "[fox](https://unrelated.example)")
        bad = h.write(d, "bad.md", hidden + " / " + visible + "\n\n" + RUN12 + "\n")
        good = h.write(d, "good.md", "# Title\n\n" + RUN11 + " different ending words\n")
        code, out, _ = self.scan("--source", src, bad)
        self.assertEqual(code, 1)
        self.assertEqual(out.count("bad.md:1: 12 words"), 2)
        self.assertIn("bad.md:3: 12 words", out)
        self.assertIn("runs=3", out)
        code, out, _ = self.scan("--source", src, good)
        self.assertEqual(code, 0)
        self.assertIn("runs=0", out)

    def test_directory_scan_and_missing_file(self):
        d = h.tmpdir(self)
        src = h.write(d, "src.txt", SOURCE)
        sub = h.tmpdir(self)
        h.write(sub, "a.md", RUN12)
        h.write(sub, "b.py", RUN12)
        code, out, _ = self.scan("--source", src, sub)
        self.assertEqual(code, 1)
        self.assertIn("b.py:1: 12 words", out)
        self.assertIn("files=2", out)
        code, _, err = self.scan("--source", src, d + "/nope.md")
        self.assertEqual(code, 2)

    def test_no_scannable_files_is_an_input_error(self):
        src = h.write(h.tmpdir(self), "source.txt", SOURCE)
        sub = h.tmpdir(self)
        h.write(sub, "asset.svg", RUN12)
        code, _, err = self.scan("--source", src, sub)
        self.assertEqual(code, 2)
        self.assertIn("no scannable files", err.lower())

    def test_markdown_visible_words(self):
        d = h.tmpdir(self)
        src = h.write(d, "source.txt", SOURCE)
        for marked in ("[brown](notes.md)", "[brown](docs/(v1)/notes)", "![brown](chart.png)",
                       "br`ow`n", "br**ow**n", "br<span>ow</span>n"):
            with self.subTest(marked=marked):
                text = "Header\n" + RUN12.replace("brown", marked)
                target = h.write(d, "wrapped.md", text)
                code, out, _ = self.scan("--source", src, target)
                self.assertEqual(code, 1)
                self.assertIn("wrapped.md:2: 12 words", out)
                self.assertIn("runs=1", out)

        literal = RUN12.replace("brown", "`[brown](notes.md)`")
        target = h.write(d, "literal.md", literal)
        code, out, _ = self.scan("--source", src, target)
        self.assertEqual(code, 0)
        self.assertIn("runs=0", out)

    def test_non_utf8_inputs_exit_2(self):
        d = h.tmpdir(self)
        invalid = Path(d) / "invalid.txt"
        invalid.write_bytes(b"\xff")
        valid = h.write(d, "valid.txt", SOURCE)
        for src, target in ((invalid, valid), (valid, invalid)):
            with self.subTest(source=src, target=target):
                code, _, err = self.scan("--source", src, target)
                self.assertEqual(code, 2)
                self.assertIn("utf-8", err.lower())
                self.assertIn(str(invalid), err)
                self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
