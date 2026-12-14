"""Video bingo: 75-ball cards, 30 balls are called, each card pays its best pattern."""
import random

BALLS = 75
CALLS = 30
LETTERS = "BINGO"
FREE = 0  # the free middle square

ROWS = [[(r, c) for c in range(5)] for r in range(5)]
COLS = [[(r, c) for r in range(5)] for c in range(5)]
DIAGS = [[(i, i) for i in range(5)], [(i, 4 - i) for i in range(5)]]
LINES = ROWS + COLS + DIAGS

# Pattern and its pay, in times the bet on that card. Each card pays its best one.
# Standard pays back about 90%; Lucky Mode pays the bigger LUCKY_PAYS and now and then
# gives a losing game one more look.
PAYS = [
    ("BLACKOUT", 5000),
    ("FRAME", 1000),
    ("X", 150),
    ("THREE LINES", 75),
    ("TWO LINES", 14),
    ("FOUR CORNERS", 7),
    ("ONE LINE", 4),
]
LUCKY_PAYS = [
    ("BLACKOUT", 5000),
    ("FRAME", 1000),
    ("X", 150),
    ("THREE LINES", 75),
    ("TWO LINES", 16),
    ("FOUR CORNERS", 8),
    ("ONE LINE", 4),
]
PAY = dict(PAYS)
LUCKY_PAY = dict(LUCKY_PAYS)


def pays_for(lucky=False):
    return LUCKY_PAYS if lucky else PAYS

CORNERS = [(0, 0), (0, 4), (4, 0), (4, 4)]
FRAME_SQ = [(r, c) for r in range(5) for c in range(5) if r in (0, 4) or c in (0, 4)]
X_SQ = DIAGS[0] + DIAGS[1]
ALL_SQ = [(r, c) for r in range(5) for c in range(5)]


def letter(n):
    return LETTERS[(n - 1) // 15]


def make_card(rng=random):
    cols = []
    for c in range(5):
        lo = c * 15 + 1
        cols.append(rng.sample(range(lo, lo + 15), 5))
    card = [[cols[c][r] for c in range(5)] for r in range(5)]
    card[2][2] = FREE
    return card


def marked(card, called):
    called = set(called)
    return {(r, c) for r in range(5) for c in range(5)
            if card[r][c] == FREE or card[r][c] in called}


def best_pattern(card, called):
    """Returns (name, squares) for the best-paying pattern, or (None, set())."""
    m = marked(card, called)
    full = [ln for ln in LINES if all(p in m for p in ln)]
    if all(p in m for p in ALL_SQ):
        return "BLACKOUT", set(ALL_SQ)
    if all(p in m for p in FRAME_SQ):
        return "FRAME", set(FRAME_SQ)
    if all(p in m for p in X_SQ):
        return "X", set(X_SQ)
    if len(full) >= 3:
        return "THREE LINES", set(p for ln in full for p in ln)
    if len(full) == 2:
        return "TWO LINES", set(p for ln in full for p in ln)
    if all(p in m for p in CORNERS):
        return "FOUR CORNERS", set(CORNERS)
    if full:
        return "ONE LINE", set(full[0])
    return None, set()


def score(cards, called, bet_per_card, lucky=False):
    pay = LUCKY_PAY if lucky else PAY
    results = []
    for card in cards:
        name, sq = best_pattern(card, called)
        results.append((name, sq, pay.get(name, 0) * bet_per_card))
    return results


def play(cards, bet_per_card, luck=0.0, rng=random):
    """Draws the 30 balls. With Lucky Mode (luck > 0) the bigger pays apply, and a
    losing game now and then gets one more look."""
    lucky = luck > 0
    balls = rng.sample(range(1, BALLS + 1), CALLS)
    results = score(cards, balls, bet_per_card, lucky)
    if sum(r[2] for r in results) == 0 and rng.random() < luck:
        balls = rng.sample(range(1, BALLS + 1), CALLS)
        results = score(cards, balls, bet_per_card, lucky)
    return balls, results
