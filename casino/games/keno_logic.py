"""Video keno rules and pay tables."""
import random
from math import comb

MAX_SPOTS = 10
NUMBERS = 80
DRAWN = 20

# Pays per 1 credit bet, by spots picked -> {hits: pay}. Zero hits never pays.
# Standard tables pay back about 90% (a friendly real casino); Lucky Mode uses the
# bigger LUCKY tables below, plus a second draw now and then after a loss.
PAYTABLE = {
    1: {1: 3},
    2: {2: 15},
    3: {2: 2, 3: 45},
    4: {2: 2, 3: 4, 4: 100},
    5: {3: 3, 4: 16, 5: 700},
    6: {3: 1, 4: 7, 5: 110, 6: 1700},
    7: {3: 1, 4: 3, 5: 18, 6: 360, 7: 6000},
    8: {4: 1, 5: 15, 6: 100, 7: 1650, 8: 10000},
    9: {4: 1, 5: 6, 6: 46, 7: 310, 8: 4300, 9: 9000},
    10: {5: 5, 6: 25, 7: 130, 8: 900, 9: 4000, 10: 9000},
}

LUCKY_PAYTABLE = {
    1: {1: 3},
    2: {2: 16},
    3: {2: 2, 3: 50},
    4: {2: 2, 3: 5, 4: 110},
    5: {3: 3, 4: 18, 5: 800},
    6: {3: 1, 4: 8, 5: 120, 6: 1800},
    7: {3: 1, 4: 3, 5: 20, 6: 400, 7: 7000},
    8: {4: 2, 5: 15, 6: 100, 7: 1652, 8: 10000},
    9: {4: 1, 5: 7, 6: 50, 7: 335, 8: 4700, 9: 10000},
    10: {5: 5, 6: 28, 7: 142, 8: 1000, 9: 4500, 10: 10000},
}

POWER_MULT = 4  # "Power Keno": a win whose last ball is a hit pays 4x

# Power Keno uses its own tables, since the 4x last-ball bonus adds a lot.
POWER_PAYTABLE = {
    1: {1: 3},
    2: {2: 11},
    3: {2: 1, 3: 36},
    4: {2: 1, 3: 4, 4: 70},
    5: {3: 2, 4: 9, 5: 430},
    6: {3: 1, 4: 4, 5: 55, 6: 900},
    7: {3: 1, 4: 2, 5: 7, 6: 150, 7: 3300},
    8: {4: 1, 5: 8, 6: 47, 7: 750, 8: 4700},
    9: {4: 1, 5: 3, 6: 20, 7: 135, 8: 2000, 9: 4200},
    10: {5: 2, 6: 14, 7: 70, 8: 450, 9: 2200, 10: 4500},
}

LUCKY_POWER_PAYTABLE = {
    1: {1: 3},
    2: {2: 12},
    3: {2: 1, 3: 40},
    4: {2: 1, 3: 5, 4: 80},
    5: {3: 2, 4: 10, 5: 500},
    6: {3: 1, 4: 4, 5: 65, 6: 1000},
    7: {3: 1, 4: 2, 5: 9, 6: 180, 7: 4000},
    8: {4: 1, 5: 9, 6: 50, 7: 800, 8: 5000},
    9: {4: 1, 5: 3, 6: 24, 7: 160, 8: 2400, 9: 5000},
    10: {5: 2, 6: 16, 7: 76, 8: 500, 9: 2400, 10: 5000},
}

ALL_TABLES = (PAYTABLE, LUCKY_PAYTABLE, POWER_PAYTABLE, LUCKY_POWER_PAYTABLE)


def table_for(power, lucky=False):
    if power:
        return LUCKY_POWER_PAYTABLE if lucky else POWER_PAYTABLE
    return LUCKY_PAYTABLE if lucky else PAYTABLE


def hit_chance(spots, hits):
    return comb(DRAWN, hits) * comb(NUMBERS - DRAWN, spots - hits) / comb(NUMBERS, spots)


def return_rate(spots, power=False, lucky=False, luck=0.0):
    """Exact payback per credit; luck adds the second draw after a loss."""
    bonus = (POWER_MULT - 1) / DRAWN if power else 0
    table = table_for(power, lucky)[spots]
    rate = sum(hit_chance(spots, h) * p * (1 + bonus * h) for h, p in table.items())
    lose = sum(hit_chance(spots, h) for h in range(spots + 1) if not table.get(h))
    return rate * (1 + lose * luck)


def draw_balls():
    return random.sample(range(1, NUMBERS + 1), DRAWN)


def score(picks, balls, power=False, lucky=False):
    """Return (hits, pay multiplier per credit)."""
    picks = set(picks)
    hits = sum(1 for b in balls if b in picks)
    pay = table_for(power, lucky).get(len(picks), {}).get(hits, 0)
    if power and pay and balls[-1] in picks:
        pay *= POWER_MULT
    return hits, pay


def play(picks, luck=0.0, power=False):
    """Draw 20 balls. Lucky Mode (luck > 0) uses the bigger pay tables and gives an
    occasional friendly second draw after a loss."""
    lucky = luck > 0
    balls = draw_balls()
    hits, pay = score(picks, balls, power, lucky)
    if pay == 0 and random.random() < luck:
        balls = draw_balls()
        hits, pay = score(picks, balls, power, lucky)
    return balls, hits, pay


if __name__ == "__main__":
    for s in range(1, 11):
        from casino.config import LUCK
        print(s, *(round(return_rate(s, pw, lk, LUCK["keno"] if lk else 0) * 100, 1)
                   for pw in (False, True) for lk in (False, True)))
