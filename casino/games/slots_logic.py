"""Old-school slot machine rules: reel strips, pay rules and machine variations."""
import random
from itertools import product

BARS = ("bar1", "bar2", "bar3")

# Lines on a 3x3 window, as the row used on each reel (0 = top, 1 = middle, 2 = bottom).
LINES_5 = [(1, 1, 1), (0, 0, 0), (2, 2, 2), (0, 1, 2), (2, 1, 0)]
LINES_1 = [(1, 1, 1)]


def build_strip(counts, blanks_between=False, seed=0):
    """Spread symbols around a reel so the same ones don't bunch together."""
    rng = random.Random(seed)
    items = [s for s, n in counts.items() for _ in range(n)]
    rng.shuffle(items)
    # simple de-clumping pass
    for _ in range(200):
        for i in range(len(items)):
            j = (i + 1) % len(items)
            if items[i] == items[j]:
                k = rng.randrange(len(items))
                items[j], items[k] = items[k], items[j]
    if blanks_between:
        out = []
        for s in items:
            out += [s, "blank"]
        return out
    return items


class Machine:
    key = ""
    name = ""
    blurb = ""
    lines = LINES_1
    max_coins = 3
    coin_label = "COINS"

    def __init__(self):
        self.strips = [build_strip(c, self.blank_gaps, seed=i + 7 * len(self.key))
                       for i, c in enumerate(self.reel_counts)]

    def window(self, stops):
        """3 rows x 3 reels of symbols for the given stop positions."""
        cols = []
        for strip, s in zip(self.strips, stops):
            n = len(strip)
            cols.append([strip[(s - 1) % n], strip[s % n], strip[(s + 1) % n]])
        return cols

    def spin_stops(self):
        return [random.randrange(len(s)) for s in self.strips]

    def line_pay(self, symbols, coins):
        raise NotImplementedError

    def evaluate(self, stops, coins):
        """Return (total win, list of (line index, win))."""
        cols = self.window(stops)
        wins = []
        for li, rows in enumerate(self.lines):
            syms = [cols[r][rows[r]] for r in range(3)]
            w = self.line_pay(syms, coins)
            if w:
                wins.append((li, w))
        return sum(w for _, w in wins), wins

    def bet_for(self, coins):
        return coins * len(self.lines)

    # Like real slots, how often the reels land on a win is set inside the machine.
    # Standard play: now and then a win is replaced by a fresh spin (about 90% back).
    # Lucky Mode (luck > 0): now and then a loss gets a fresh spin (about 102% back).
    tight = 0.13
    boost = 0.03

    def spin(self, coins, luck=0.0):
        stops = self.spin_stops()
        win, lines = self.evaluate(stops, coins)
        if luck > 0:
            again = win == 0 and random.random() < self.boost
        else:
            again = win > 0 and random.random() < self.tight
        if again:
            stops = self.spin_stops()
            win, lines = self.evaluate(stops, coins)
        return stops, win, lines

    def payback(self, lucky=False, coins=None):
        """Exact payback including the standard / Lucky adjustment above."""
        coins = coins or self.max_coins
        total = wins = n = 0
        for stops in product(*[range(len(s)) for s in self.strips]):
            w = self.evaluate(stops, coins)[0]
            total += w
            wins += w > 0
            n += 1
        base = total / (n * self.bet_for(coins))
        hit = wins / n
        if lucky:
            return base * (1 + (1 - hit) * self.boost)
        return base * (1 - self.tight * (1 - hit))

    def return_rate(self, coins=None):
        coins = coins or self.max_coins
        total = 0
        n = 0
        for stops in product(*[range(len(s)) for s in self.strips]):
            total += self.evaluate(stops, coins)[0]
            n += 1
        return total / (n * self.bet_for(coins))

    def pay_rows(self):
        """Rows for the on-screen pay glass: (symbols, label, pays per coin count)."""
        raise NotImplementedError


def classic_pay(syms):
    """Pay per coin for a classic sevens-and-bars line (no wilds)."""
    a, b, c = syms
    if a == b == c:
        return {"seven": 200, "bar3": 100, "bar2": 50, "bar1": 20, "cherry": 10}.get(a, 0)
    if all(s in BARS for s in syms):
        return 5
    cherries = syms.count("cherry")
    return {1: 2, 2: 5}.get(cherries, 0)


class LuckySevens(Machine):
    key = "sevens"
    tight = 0.135
    boost = 0.035
    name = "Lucky Sevens"
    blurb = "Classic 3-reel. Line up the red 7s!"
    blank_gaps = True
    reel_counts = [
        {"seven": 2, "bar3": 3, "bar2": 4, "bar1": 6, "cherry": 3},
        {"seven": 2, "bar3": 3, "bar2": 4, "bar1": 6, "cherry": 3},
        {"seven": 2, "bar3": 3, "bar2": 5, "bar1": 6, "cherry": 3},
    ]
    top_award = 1000   # three 7s on max coins pays this instead of 3 x 200

    def line_pay(self, syms, coins):
        p = classic_pay(syms)
        if syms == ["seven"] * 3 and coins == self.max_coins:
            return self.top_award
        return p * coins

    def pay_rows(self):
        return [
            (["seven"] * 3, None, [200, 400, self.top_award]),
            (["bar3"] * 3, None, [100, 200, 300]),
            (["bar2"] * 3, None, [50, 100, 150]),
            (["bar1"] * 3, None, [20, 40, 60]),
            (["bar1", "bar2", "bar3"], "ANY 3 BARS", [5, 10, 15]),
            (["cherry"] * 3, None, [10, 20, 30]),
            (["cherry", "cherry"], "ANY 2", [5, 10, 15]),
            (["cherry"], "ANY 1", [2, 4, 6]),
        ]


class WildDoubler(Machine):
    key = "doubler"
    tight = 0.115
    boost = 0.025
    name = "Wild Doubler"
    blurb = "The 2X symbol is wild and doubles your win!"
    blank_gaps = True
    reel_counts = [
        {"wild": 1, "seven": 1, "bar3": 3, "bar2": 4, "bar1": 6, "blank": 4},
        {"wild": 1, "seven": 1, "bar3": 3, "bar2": 4, "bar1": 6, "blank": 4},
        {"wild": 1, "seven": 1, "bar3": 3, "bar2": 4, "bar1": 7, "blank": 5},
    ]
    top_award = 2500   # three wilds on max coins
    wild_pay = 800

    def line_pay(self, syms, coins):
        wilds = syms.count("wild")
        if wilds == 3:
            return self.top_award if coins == self.max_coins else self.wild_pay * coins
        if wilds == 0:
            return classic_pay(syms) * coins
        best = {1: 1, 2: 5}[wilds]   # any 1 wild pays 2, any 2 wilds pay 20 (after doubling)
        choices = ["seven", "bar3", "bar2", "bar1"]
        for sub in product(choices, repeat=wilds):
            it = iter(sub)
            trial = [next(it) if s == "wild" else s for s in syms]
            best = max(best, classic_pay(trial))
        return best * (2 ** wilds) * coins

    def pay_rows(self):
        return [
            (["wild"] * 3, None, [800, 1600, self.top_award]),
            (["seven"] * 3, None, [200, 400, 600]),
            (["bar3"] * 3, None, [100, 200, 300]),
            (["bar2"] * 3, None, [50, 100, 150]),
            (["bar1"] * 3, None, [20, 40, 60]),
            (["bar1", "bar2", "bar3"], "ANY 3 BARS", [5, 10, 15]),
            (["wild", "wild"], "ANY 2", [20, 40, 60]),
            (["wild"], "ANY 1", [2, 4, 6]),
        ]


FRUIT_PAYS = {"seven": 100, "melon": 50, "bell": 25, "plum": 15, "orange": 12,
              "lemon": 10, "cherry": 10}


class FruitFrenzy(Machine):
    key = "fruit"
    tight = 0.275
    boost = 0.16
    name = "Fruit Frenzy"
    blurb = "5 winning lines of juicy fruit!"
    blank_gaps = False
    lines = LINES_5
    max_coins = 5
    coin_label = "PER LINE"
    reel_counts = [
        {"seven": 2, "melon": 2, "bell": 3, "plum": 4, "orange": 4, "lemon": 4, "cherry": 6},
        {"seven": 2, "melon": 2, "bell": 3, "plum": 4, "orange": 4, "lemon": 4, "cherry": 5},
        {"seven": 2, "melon": 2, "bell": 3, "plum": 4, "orange": 4, "lemon": 4, "cherry": 5},
    ]

    def line_pay(self, syms, coins):
        a, b, c = syms
        if a == b == c:
            return FRUIT_PAYS[a] * coins
        if a == b == "cherry":
            return 5 * coins
        if a == "cherry":
            return 2 * coins
        return 0

    def pay_rows(self):
        rows = [([s] * 3, None, [p * k for k in range(1, 6)]) for s, p in FRUIT_PAYS.items()]
        rows.append((["cherry", "cherry"], "LEFT 2", [5 * k for k in range(1, 6)]))
        rows.append((["cherry"], "LEFT 1", [2 * k for k in range(1, 6)]))
        return rows


MACHINES = [LuckySevens(), WildDoubler(), FruitFrenzy()]
MACHINES_BY_KEY = {m.key: m for m in MACHINES}

if __name__ == "__main__":
    for m in MACHINES:
        print(m.name, [len(s) for s in m.strips], round(m.return_rate() * 100, 2),
              round(m.return_rate(1) * 100, 2))
