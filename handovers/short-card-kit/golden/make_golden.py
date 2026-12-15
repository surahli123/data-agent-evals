"""Golden cases for the short card kit, written from the guide by hand.

Every expected label below is typed by hand from the guide's scoring rules,
not computed by matching logic. Only counts and medians are derived.
"""
import csv, os, statistics

OUT = os.path.dirname(os.path.abspath(__file__))
TIME_LIMIT = 600

# key: (bank_answer, bank_unit, tolerance)
BANK = {
    "Q01": ("0.125", "fraction", ""), "Q02": ("1234567", "number", ""),
    "Q03": ("1250000", "number", ""), "Q04": ("4.0", "percent", ""),
    "Q05": ("4.2", "percent", ""), "Q06": ("1234", "number", ""),
    "Q07": ("3400", "number", ""), "Q08": ("0.31", "fraction", ""),
    "Q09": ("31.4", "percent", ""), "Q10": ("100", "number", "2"),
    "Q11": ("100", "number", "1"), "Q12": ("77", "number", ""),
    "Q13": ("88", "number", ""), "Q14": ("10", "number", ""),
    "Q15": ("500", "number", ""), "Q16": ("600", "number", ""),
    "Q17": ("700", "number", ""), "Q18": ("-3.5", "number", ""),
    "Q19": ("0", "number", ""), "Q20": ("12.34", "number", ""),
    "Q21": ("12.36", "number", ""), "Q22": ("222", "number", ""),
    "Q23": ("5", "number", ""), "Q24": ("0.5", "fraction", ""),
    "Q25": ("2000000", "number", ""), "Q26": ("2100000", "number", ""),
    "Q27": ("27", "number", ""), "Q28": ("28", "number", ""),
    "Q29": ("29", "number", ""), "Q30": ("30", "number", ""),
}

# Plain: the edge cases. (status, main_number, main_is_range, other_values, expected, why)
PLAIN = {
    "Q01": ("ok", "12.5%", "no", "", "RIGHT", "percent to fraction"),
    "Q02": ("ok", "1.2M", "no", "", "RIGHT", "M suffix, round bank to 0.1M"),
    "Q03": ("ok", "1.3M", "no", "", "RIGHT", "1.25M rounds half up to 1.3M"),
    "Q04": ("ok", "4%", "no", "", "RIGHT", "one digit, bank exactly 4"),
    "Q05": ("ok", "4%", "no", "", "WRONG", "one digit, bank 4.2 not exact"),
    "Q06": ("ok", "1,234", "no", "", "RIGHT", "thousands comma"),
    "Q07": ("ok", "$3.4K", "no", "", "RIGHT", "currency and K"),
    "Q08": ("ok", "31%", "no", "", "RIGHT", "percent to fraction, 2 digits"),
    "Q09": ("ok", "0.314", "no", "", "RIGHT", "fraction given, bank in percent"),
    "Q10": ("ok", "98.5", "no", "", "RIGHT", "inside tolerance 2"),
    "Q11": ("ok", "98.5", "no", "", "WRONG", "outside tolerance 1"),
    "Q12": ("timeout", "", "no", "", "NO NUMBER", "timeout"),
    "Q13": ("ok", "", "no", "", "NO NUMBER", "no number given"),
    "Q14": ("ok", "10", "yes", "", "WRONG", "only a range"),
    "Q15": ("ok", "450", "no", "500", "SHOWN", "one other value matches"),
    "Q16": ("ok", "650", "no", "600 | 550", "WRONG", "two other values"),
    "Q17": ("ok", "700", "no", "650 | 800", "RIGHT", "main right whatever else"),
    "Q18": ("ok", "-3.5", "no", "", "RIGHT", "negative"),
    "Q19": ("ok", "0", "no", "", "RIGHT", "zero, one digit exact"),
    "Q20": ("ok", "12.3", "no", "", "RIGHT", "12.34 rounds to 12.3"),
    "Q21": ("ok", "12.3", "no", "", "WRONG", "12.36 rounds to 12.4"),
    "Q22": ("fail", "", "no", "", "NO NUMBER", "failure"),
    "Q23": ("ok", "5.0", "no", "", "RIGHT", "two significant digits"),
    "Q24": ("ok", "", "no", "", "NO NUMBER", "no number, left empty"),
    "Q25": ("ok", "2M", "no", "", "RIGHT", "one digit, exact"),
    "Q26": ("ok", "2M", "no", "", "WRONG", "one digit, bank 2.1M"),
    "Q27": ("ok", "27", "no", "", "RIGHT", "plain"),
    "Q28": ("ok", "28", "no", "", "RIGHT", "plain"),
    "Q29": ("ok", "29", "no", "", "RIGHT", "plain"),
    "Q30": ("ok", "30", "no", "", "RIGHT", "plain"),
}
KEYS = sorted(BANK)


def simple(misses, timeout_keys=()):
    """Right = exact bank text; miss = WRONG with a far-off number, or a timeout."""
    rows = {}
    for k in KEYS:
        bank = BANK[k][0]
        if k in timeout_keys:
            rows[k] = ("timeout", "", "no", "", "NO NUMBER", "timeout")
        elif k in misses:
            rows[k] = ("ok", "999999", "no", "", "WRONG", "far off")
        else:
            unit = "%" if BANK[k][1] == "percent" else ""
            rows[k] = ("ok", bank + unit, "no", "", "RIGHT", "exact")
    return rows


def qs(*nums):
    return {"Q%02d" % n for n in nums}


CARD = simple(qs(5, 11, 12, 15, 21, 24, 27, 28), timeout_keys=qs(12))
SENT_A = simple(qs(5, 11, 12, 13, 14, 15, 21, 24, 27, 29), timeout_keys=qs(12))
SENT_B = simple(qs(5, 11, 12, 15, 21, 24, 30), timeout_keys=qs(12))
PLAIN_FEW = simple(qs(1, 2, 3, 4))  # 4 misses: Step 2 stops


def seconds(version_index, k, status):
    if status == "timeout":
        return ""
    return str(10 * version_index + int(k[1:]))


def write(name, versions, expected):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "bank.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["question_key", "bank_answer", "bank_unit", "tolerance"])
        for k in KEYS:
            w.writerow([k, *BANK[k]])
    import random
    total = 30 * len(versions)
    order = list(range(1, total + 1)); random.Random(name).shuffle(order)
    it = iter(order)
    labels, secs = {}, {}
    kf = open(os.path.join(d, "private_key.csv"), "w", newline="")
    kw = csv.writer(kf); kw.writerow(["run", "version", "question_key"])
    with open(os.path.join(d, "answers.csv"), "w", newline="") as f, \
         open(os.path.join(d, "expected_rows.csv"), "w", newline="") as g:
        w = csv.writer(f)
        e = csv.writer(g)
        w.writerow(["run", "status", "seconds",
                    "main_number", "main_is_range", "other_values"])
        e.writerow(["run", "version", "question_key", "expected", "why"])
        for vi, (v, rows) in enumerate(versions):
            for k in KEYS:
                run = next(it)
                st, main, rng, other, exp, why = rows[k]
                s = seconds(vi + 1, k, st)
                w.writerow([run, st, s, main, rng, other])
                kw.writerow([run, v, k])
                e.writerow([run, v, k, exp, why])
                labels[(v, k)] = exp
                secs.setdefault(v, []).append(TIME_LIMIT if st == "timeout" else float(s))
    kf.close()
    lines = [f"time_limit={TIME_LIMIT}"]
    names = [v for v, _ in versions]
    for v in names:
        c = {r: sum(labels[(v, k)] == r for k in KEYS)
             for r in ("RIGHT", "SHOWN", "WRONG", "NO NUMBER")}
        t = sum(1 for k in KEYS if dict(versions)[v][k][0] == "timeout")
        lines.append(f"{v}: RIGHT={c['RIGHT']} SHOWN={c['SHOWN']} WRONG={c['WRONG']} "
                     f"NO_NUMBER={c['NO NUMBER']} timeouts={t} misses={30 - c['RIGHT']} "
                     f"median_seconds={statistics.median(secs[v])}")
    for a, b in (("plain", "card"), ("card", "sentence")):
        if a in names and b in names:
            ra = {k for k in KEYS if labels[(a, k)] == "RIGHT"}
            rb = {k for k in KEYS if labels[(b, k)] == "RIGHT"}
            fixed = len(rb - ra); broken = len(ra - rb)
            both_r = len(ra & rb); both_m = 30 - len(ra | rb)
            lines.append(f"{a}->{b}: fixed={fixed} broken={broken} both_right={both_r} both_miss={both_m}")
    lines.append(f"decision={expected}")
    with open(os.path.join(d, "expected_summary.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print(name, *lines, sep="\n  ")


WORDS = dict(PLAIN)
WORDS.update({
    "Q01": ("ok", "12.5 percent", "no", "", "RIGHT", "word percent"),
    "Q02": ("ok", "1.2 million", "no", "", "RIGHT", "word million"),
    "Q03": ("ok", "1.3m", "no", "", "RIGHT", "lowercase m, half up"),
    "Q07": ("ok", "3.4 thousand", "no", "", "RIGHT", "word thousand"),
    "Q08": ("ok", "31 pct", "no", "", "RIGHT", "pct"),
    "Q25": ("ok", "2 Million", "no", "", "RIGHT", "one digit exact, capitalised word"),
    "Q26": ("ok", "2 mn", "no", "", "WRONG", "one digit, bank 2.1M"),
    "Q20": ("ok", "12.3 ", "no", "", "RIGHT", "trailing space"),
})
BAD = dict(PLAIN)
BAD["Q24"] = ("ok", "about half", "no", "", "ERROR", "unparseable text must stop the run")
write("s5_word_forms", [("plain", WORDS), ("card", CARD), ("sentence", SENT_A)],
      "Use the card (Step 4 row 3): plain 11, card 8, sentence 10")
write("s6_unparseable_must_fail", [("plain", BAD)], "EXIT NON-ZERO, stderr names the run only")
write("s1_use_card_row3", [("plain", PLAIN), ("card", CARD), ("sentence", SENT_A)],
      "Use the card (Step 4 row 3): plain 11, card 8, sentence 10")
write("s2_use_sentence_row2", [("plain", PLAIN), ("card", CARD), ("sentence", SENT_B)],
      "Use the sentence (Step 4 row 2): plain 11, card 8, sentence 7")
write("s3_stop_few_errors", [("plain", PLAIN_FEW)],
      "Stop at Step 2: plain has fewer than 5 misses")
write("s4_card_fails", [("plain", PLAIN), ("card", simple(qs(5, 11, 12, 15, 21, 24, 27, 28, 29)))],
      "Stop at Step 3: card has only 2 fewer misses than plain (11 vs 9); use neither")
