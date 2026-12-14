"""Video keno rules and pay tables."""
import random
from math import comb

MAX_SPOTS = 10
NUMBERS = 80
DRAWN = 20

# Pays per 1 credit bet, by spots picked -> {hits: pay}. Zero hits never pays.
PAYTABLE = {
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

# Power Keno uses its own table, since the 4x last-ball bonus adds a lot.
POWER_PAYTABLE = {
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


def table_for(power):
    return POWER_PAYTABLE if power else PAYTABLE


def hit_chance(spots, hits):
    return comb(DRAWN, hits) * comb(NUMBERS - DRAWN, spots - hits) / comb(NUMBERS, spots)


def return_rate(spots, power=False):
    bonus = (POWER_MULT - 1) / DRAWN if power else 0
    return sum(hit_chance(spots, h) * p * (1 + bonus * h)
               for h, p in table_for(power)[spots].items())


def draw_balls():
    return random.sample(range(1, NUMBERS + 1), DRAWN)


def score(picks, balls, power=False):
    """Return (hits, pay multiplier per credit)."""
    picks = set(picks)
    hits = sum(1 for b in balls if b in picks)
    pay = table_for(power).get(len(picks), {}).get(hits, 0)
    if power and pay and balls[-1] in picks:
        pay *= POWER_MULT
    return hits, pay


def play(picks, luck=0.0, power=False):
    """Draw 20 balls, with an occasional friendly second draw after a loss."""
    balls = draw_balls()
    hits, pay = score(picks, balls, power)
    if pay == 0 and random.random() < luck:
        balls = draw_balls()
        hits, pay = score(picks, balls, power)
    return balls, hits, pay


if __name__ == "__main__":
    for s in range(1, 11):
        print(s, round(return_rate(s) * 100, 2), round(return_rate(s, True) * 100, 2))
