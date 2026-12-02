#!/usr/bin/env python3
"""Find runs of N or more consecutive words shared with a source text.

    python3 ngram_overlap.py --source source.txt [-n 12] [--per-line] path [path ...]

Words are lowercase alphanumeric tokens. Each path is a file or a directory
(directories are searched for .md and .txt files). A run is reported once, at the
line where it starts, with its full length. Code blocks count on purpose.
By default runs may cross line breaks; --per-line restricts matching to one line.
Exit 1 when any run is found, 0 when none, 2 on a usage or read error.
"""
import argparse
import os
import re
import sys

EXTS = (".md", ".txt")


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def source_grams(text, n):
    ws = words(text)
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def find_runs(text, grams, n, per_line=False):
    """Return [(line_no, run_length_in_words, snippet)] for maximal shared runs."""
    units = [(ln, text_line) for ln, text_line in enumerate(text.splitlines(), 1)] if per_line \
        else [(None, text)]
    hits = []
    for ln, chunk in units:
        toks = [(m.group(), chunk.count("\n", 0, m.start()) + 1)
                for m in re.finditer(r"[a-z0-9]+", chunk.lower())]
        ws = [t for t, _ in toks]
        flagged = [tuple(ws[i:i + n]) in grams for i in range(len(ws) - n + 1)]
        i = 0
        while i < len(flagged):
            if not flagged[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(flagged) and flagged[j + 1]:
                j += 1
            length = j - i + n
            line = ln if ln is not None else toks[i][1]
            snippet = " ".join(ws[i:i + min(length, 30)]) + (" ..." if length > 30 else "")
            hits.append((line, length, snippet))
            i = j + 1
    return hits


def collect(paths):
    files = []
    for path in paths:
        if os.path.isdir(path):
            for d, _, fs in os.walk(path):
                files += [os.path.join(d, f) for f in fs if f.endswith(EXTS)]
        else:
            files.append(path)
    return sorted(files)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--source", required=True, help="source text file to compare against")
    p.add_argument("-n", type=int, default=12, help="minimum run length in words (default 12)")
    p.add_argument("--per-line", action="store_true", help="do not match across line breaks")
    p.add_argument("paths", nargs="+", help="files or directories to check")
    args = p.parse_args(argv)
    if args.n < 1:
        print("error: -n must be >= 1", file=sys.stderr)
        return 2
    try:
        with open(args.source, encoding="utf-8") as fh:
            grams = source_grams(fh.read(), args.n)
        files = collect(args.paths)
        total = 0
        for path in files:
            with open(path, encoding="utf-8") as fh:
                for line, length, snippet in find_runs(fh.read(), grams, args.n, args.per_line):
                    total += 1
                    print(f"{path}:{line}: {length} words: {snippet}")
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"n={args.n} files={len(files)} runs={total}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
