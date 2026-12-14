"""Rough payback check with a simple strategy: python3 tools/rtp_check.py [lucky]"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from casino import config as C  # noqa: E402
from casino.games import keno_logic as K  # noqa: E402
from casino.games import poker_logic as PL  # noqa: E402
from casino.games import slots_logic as SL  # noqa: E402
from casino.scenes.poker import auto_holds  # noqa: E402

LUCK = C.LUCK if "lucky" in sys.argv[1:] else {k: 0.0 for k in C.LUCK}


def simple_holds(hand, v):
    holds = auto_holds(hand, v)
    if any(holds):
        return holds
    suits = Counter(c[1] for c in hand)
    s, n = suits.most_common(1)[0]
    if n >= 4:
        return [c[1] == s for c in hand]
    return [c[0] >= v.min_pair for c in hand]


def poker(key, n=100000):
    v = PL.VARIANTS_BY_KEY[key]
    paid = 0
    for _ in range(n):
        r = PL.PokerRound(v, LUCK["poker"])
        final = r.draw(simple_holds(r.hand, v))
        paid += v.payout(PL.evaluate(final, v), 5)
    return paid / (5 * n)


if __name__ == "__main__":
    import pygame  # noqa: F401  (auto_holds module imports pygame)
    for key in ("jacks", "double_double", "deuces", "joker"):
        print(f"poker {key:14s} {poker(key) * 100:6.1f}%")
    for spots in (4, 6, 8):
        n, paid = 100000, 0
        for _ in range(n):
            paid += K.play(list(range(1, spots + 1)), LUCK["keno"])[2]
        print(f"keno {spots} spots      {paid / n * 100:6.1f}%")
    for m in SL.MACHINES:
        n, paid = 100000, 0
        for _ in range(n):
            paid += m.spin(m.max_coins, LUCK["slots"])[1]
        print(f"slots {m.name:14s} {paid / (n * m.bet_for(m.max_coins)) * 100:6.1f}%")
