"""Exact odds for the decision rules in 2026-12-11-short-card-company-test.md.

Run: python3 handovers/2026-12-11-short-card-simulation.py   (stdlib only)

Model. Each question has its own miss chance p for the plain version, drawn
from Beta(base * spread, (1 - base) * spread). A version with cut c misses the
question with chance p * (1 - c). Given p, the versions miss independently.
A small spread means that the same questions fail every time. A large spread
means that misses move around between runs.

No random draws: the script adds up the probability of every possible
(plain, card, sentence) miss count for 30 questions.
"""
from itertools import product

QUESTIONS = 30
BASES = (0.2, 0.3)          # share of questions that plain gets wrong on average
SPREADS = (0.1, 0.4, 2.0)
CASES = (                   # name, card cut, sentence cut
    ("neither helps", 0.0, 0.0),
    ("only the card halves misses", 0.5, 0.0),
    ("only the sentence halves misses", 0.0, 0.5),
    ("both halve misses", 0.5, 0.5),
)


def decide(plain, card, sentence):
    """Apply Steps 2 to 4 of the guide to three miss counts."""
    if plain < 5 or plain > 15:
        return "stop at step 2"
    if plain - card < 3:
        return "neither"
    if sentence - card >= 3:
        return "card"
    if plain - sentence >= 3:
        return "sentence"
    return "card"


def cell_chances(base, spread, card_cut, sentence_cut):
    """Chance of each (plain, card, sentence) miss pattern for one question."""
    a, total = base * spread, spread
    moments = [1.0]
    for k in range(3):
        moments.append(moments[-1] * (a + k) / (total + k))
    scale = (1.0, 1.0 - card_cut, 1.0 - sentence_cut)
    cells = {}
    for pattern in product((0, 1), repeat=3):
        poly = [1.0, 0.0, 0.0, 0.0]          # polynomial in p
        for miss, s in zip(pattern, scale):
            shifted = [0.0] + [c * s for c in poly[:3]]
            poly = shifted if miss else [c - d for c, d in zip(poly, shifted)]
        cells[pattern] = sum(c * m for c, m in zip(poly, moments))
    return cells


def count_chances(cells):
    """Chance of each (plain, card, sentence) miss total over all questions."""
    totals = {(0, 0, 0): 1.0}
    for _ in range(QUESTIONS):
        step = {}
        for (p, c, s), chance in totals.items():
            for (dp, dc, ds), q in cells.items():
                key = (p + dp, c + dc, s + ds)
                step[key] = step.get(key, 0.0) + chance * q
        totals = step
    return totals


def main():
    assert decide(10, 7, 9) == "card"
    assert decide(10, 7, 7) == "sentence"
    assert decide(10, 6, 9) == "card"
    assert decide(10, 8, 5) == "neither"
    print(f"{'case':32} base spread  stop2 neither   card  sentence  answers  drop|go on  drop|card passed")
    for name, card_cut, sentence_cut in CASES:
        for base, spread in product(BASES, SPREADS):
            totals = count_chances(cell_chances(base, spread, card_cut, sentence_cut))
            assert abs(sum(totals.values()) - 1) < 1e-9
            odds = dict.fromkeys(("stop at step 2", "neither", "card", "sentence"), 0.0)
            gain = passed_gain = 0.0  # average drop in misses, plain to card
            for (p, c, s), chance in totals.items():
                result = decide(p, c, s)
                odds[result] += chance
                if result != "stop at step 2":
                    gain += chance * (p - c)
                if result in ("card", "sentence"):
                    passed_gain += chance * (p - c)
            stop, neither, card, sentence = odds.values()
            answers = 30 + 30 * (1 - stop) + 30 * (card + sentence)
            print(f"{name:32} {base:4} {spread:6} {stop:6.3f} {neither:7.3f} {card:6.3f}"
                  f" {sentence:9.3f} {answers:8.0f} {gain / (1 - stop):11.2f}"
                  f" {passed_gain / (card + sentence):17.2f}")


if __name__ == "__main__":
    main()
