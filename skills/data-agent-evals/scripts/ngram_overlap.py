#!/usr/bin/env python3
"""Find runs of N or more consecutive words shared with a source text.

    python3 ngram_overlap.py --source source.txt [-n 12] [--per-line] path [path ...]

Directories are searched recursively for .md, .txt and .py files. Explicit files
may have any extension. Words are lowercase alphanumeric tokens; code counts.
Each target is checked as written and as visible text, resolving Markdown links
and HTML character references while keeping inline code literal. A run
must be consecutive in both texts. Output gives its starting line and full length.
Runs may cross line breaks unless --per-line is set.
Exit 0 for a clean scan, 1 for overlap, or 2 for invalid arguments or input
(including invalid UTF-8, unreadable files and scans with zero target files).
"""
import argparse
from bisect import bisect_right
import html
import os
import re
import sys

EXTS = (".md", ".txt", ".py")
WORD = re.compile(r"[a-z0-9]+")
BRACKET = re.compile(r"\\.|[\[\]]")
LABEL = r" {0,3}\[([^\[\]\n]+)\]:"
URL = r"(?:<[^<>\n]*>|[^\s<>]+)"
TITLE = r"""(?:"[^"\n]*"|'[^'\n]*'|\([^)\n]*\))"""
REFERENCE_DEF = re.compile(rf"^{LABEL}[ \t]*{URL}(?:[ \t]+{TITLE})?[ \t]*$", re.MULTILINE)
# An extra scan can bridge a standalone, wrapped path used by an explicit reference.
WRAPPED_REFERENCE = re.compile(
    rf"(?:\A|^[ \t]*\n){LABEL}[ \t]*\n[ \t]+(?=[^\s]*[./:#]){URL}[ \t]*"
    rf"(?:\n[ \t]+{TITLE}[ \t]*)?(?=\Z|\n[ \t]*(?:\n|\Z))", re.MULTILINE
)
EXPLICIT_REFERENCE = re.compile(r"(?<!\\)\[([^\[\]\n]+)\]\[([^\[\]\n]*)\]")
REFERENCE_SUFFIX = re.compile(r"\[([^\[\]\n]*)\]")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)
STARS = re.compile(r"(?<![\\*])(\*{1,3})(?![\s*])(.+?)(?<![\s*])\1(?!\*)", re.DOTALL)
UNDERSCORES = re.compile(r"(?<![\w\\])(_{1,3})(?![\s_])(.+?)(?<![\s_])\1(?!\w)", re.DOTALL)
HTML_TAG = re.compile(r"""</?([A-Za-z][\w:-]*)(?:\s+(?:[^<>"']|"[^"]*"|'[^']*')*)?\s*/?>""")
ENTITY = re.compile(r"&(?:#[0-9]+|#[xX][0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]*);")
BLOCK_TAGS = {"br", "div", "h1", "h2", "h3", "h4", "h5", "h6", "hr", "li",
             "p", "pre", "td", "th", "tr"}


def words(text):
    return WORD.findall(text.lower())


def source_grams(text, n):
    ws = words(text)
    positions = {}
    for i in range(len(ws) - n + 1):
        positions.setdefault(tuple(ws[i:i + n]), []).append(i)
    return positions


def matching_spans(ws, grams, n):
    """Yield maximal (target start, length) pairs across all source positions."""
    lengths = [0] * (len(ws) - n + 1)
    following = {}
    for i in reversed(range(len(lengths))):
        positions = grams.get(tuple(ws[i:i + n]), ())
        # Extend a window only along the same occurrence in the source.
        following = {pos: 1 + following.get(pos + 1, n - 1) for pos in positions}
        lengths[i] = max(following.values(), default=0)

    farthest = 0
    for start, length in enumerate(lengths):
        if length and start + length > farthest:
            yield start, length
            farthest = start + length


def destination_end(text, start):
    """Find the closing parenthesis, allowing nested URLs and quoted titles."""
    depth = 1
    quote_end = ""
    pos = start + 1
    while pos < len(text):
        char = text[pos]
        if char == "\\":
            pos += 2
            continue
        if quote_end:
            if char == quote_end:
                quote_end = ""
        elif char == "<" and not text[start + 1:pos].strip():
            quote_end = ">"
        elif char in "\"'" and text[pos - 1].isspace():
            quote_end = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return pos + 1
        pos += 1
    return None


def visible_view(text, bridge_wrapped=False):
    """Render visible Markdown text, mapping each character to its input offset."""
    chars = list(text)

    def hide(start, end):
        for i in range(start, end):
            if text[i] != "\n":
                chars[i] = ""

    def mask_code(match):
        hide(match.start(), match.start(2))
        hide(match.end(2), match.end())
        # A code span displays its contents literally, including links and tags.
        return re.sub(r"\S", "x", match[0])

    markup = CODE.sub(mask_code, text)
    references = set()

    def reference_key(label):
        return " ".join(label.split()).casefold()

    def hide_definition(match):
        references.add(reference_key(match[1]))
        hide(*match.span())
        return re.sub(r"[^\n]", " ", match[0])

    markup = REFERENCE_DEF.sub(hide_definition, markup)

    if bridge_wrapped:
        uses = {reference_key(m[2] or m[1]) for m in EXPLICIT_REFERENCE.finditer(markup)}
        markup = WRAPPED_REFERENCE.sub(
            lambda m: hide_definition(m) if reference_key(m[1]) in uses else m[0], markup
        )
    openings = []
    consumed = 0
    for token in BRACKET.finditer(markup):
        pos = token.start()
        if pos < consumed:
            continue
        if token[0] == "[":
            openings.append(pos)
        elif token[0] == "]" and openings:
            opening = openings.pop()
            end = None
            if markup.startswith("(", pos + 1):
                end = destination_end(markup, pos + 1)
            else:
                suffix = REFERENCE_SUFFIX.match(markup, pos + 1)
                reference = suffix[1] if suffix and suffix[1] else text[opening + 1:pos]
                if reference_key(reference) in references:
                    end = suffix.end() if suffix else pos + 1
            if end is not None:
                hide(opening, opening + 1)
                if opening and text[opening - 1] == "!":
                    hide(opening - 1, opening)
                hide(pos, end)
                consumed = end

    for tag in HTML_TAG.finditer(markup):
        if chars[tag.start()]:
            hide(*tag.span())
            if tag[1].lower() in BLOCK_TAGS:
                chars[tag.start()] = " "
    for pattern in (STARS, UNDERSCORES):
        for marker in pattern.finditer(markup):
            hide(marker.start(), marker.start(2))
            hide(marker.end(2), marker.end())

    for entity in ENTITY.finditer(markup):
        if chars[entity.start()]:
            decoded = html.unescape(entity[0])
            if decoded != entity[0]:
                hide(*entity.span())
                # Encoded whitespace divides words on the same physical line.
                chars[entity.start()] = re.sub(r"\s", " ", decoded)

    return "".join(chars), [i for i, part in enumerate(chars) for _ in part]


def find_runs(text, grams, n, per_line=False):
    """Return (start line, word count, snippet) once per shared target span."""
    views = [(text, range(len(text)))]
    visible, offsets = visible_view(text)
    if visible != text:
        views.append((visible, offsets))
    if WRAPPED_REFERENCE.search(text):
        views.append(visible_view(text, bridge_wrapped=True))

    newlines = [m.start() for m in re.finditer("\n", text)]
    hits = {}
    for view, offsets in views:
        lower = view.lower()
        if len(lower) != len(view):
            offsets = [offset for ch, offset in zip(view, offsets) for _ in ch.lower()]
        chunks = lower.splitlines(keepends=True) if per_line else [lower]
        base = 0
        for chunk in chunks:
            tokens = list(WORD.finditer(chunk))
            ws = [token[0] for token in tokens]
            for i, length in matching_spans(ws, grams, n):
                first = base + tokens[i].start()
                last = base + tokens[i + length - 1].end() - 1
                first, last = offsets[first], offsets[last]
                run = tuple(ws[i:i + length])
                snippet = " ".join(run[:30]) + (" ..." if length > 30 else "")
                hits[first, last, run] = (bisect_right(newlines, first) + 1, length, snippet)
            base += len(chunk)
    return [hits[key] for key in sorted(hits)]


def collect(paths):
    def raise_error(error):
        raise error

    files = []
    for path in paths:
        if os.path.isdir(path):
            for d, _, fs in os.walk(path, onerror=raise_error):
                files += [os.path.join(d, f) for f in fs if f.endswith(EXTS)]
        else:
            files.append(path)
    if not files:
        raise ValueError(f"no scannable files in {', '.join(paths)} ({', '.join(EXTS)})")
    return sorted(files)


def read_utf8(path):
    with open(path, encoding="utf-8") as fh:
        try:
            return fh.read()
        except UnicodeDecodeError as error:
            raise ValueError(f"{path}: {error}") from error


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
        grams = source_grams(read_utf8(args.source), args.n)
        files = collect(args.paths)
        total = 0
        for path in files:
            for line, length, snippet in find_runs(read_utf8(path), grams, args.n, args.per_line):
                total += 1
                print(f"{path}:{line}: {length} words: {snippet}")
    except (OSError, ValueError) as error:
        print(f"input error: {error}", file=sys.stderr)
        return 2
    print(f"n={args.n} files={len(files)} runs={total}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
