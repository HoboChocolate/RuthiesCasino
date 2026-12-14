"""Video poker rules: decks, hand evaluation and pay tables for every variation."""
import random

SUITS = "SHDC"  # spades, hearts, diamonds, clubs
RANK_NAMES = {11: "J", 12: "Q", 13: "K", 14: "A", 10: "10"}
JOKER = (0, "X")


def rank_label(rank):
    return RANK_NAMES.get(rank, str(rank))


def new_deck(jokers=0):
    deck = [(r, s) for s in SUITS for r in range(2, 15)]
    deck += [JOKER] * jokers
    random.shuffle(deck)
    return deck


# ---------------------------------------------------------------------------
# Hand categories (keys) and their display names
# ---------------------------------------------------------------------------
NAMES = {
    "royal": "ROYAL FLUSH",
    "natural_royal": "NATURAL ROYAL FLUSH",
    "four_deuces": "FOUR DEUCES",
    "wild_royal": "WILD ROYAL FLUSH",
    "five_kind": "FIVE OF A KIND",
    "straight_flush": "STRAIGHT FLUSH",
    "four_aces_kicker": "4 ACES + 2, 3 or 4",
    "four_low_kicker": "4 TWOS-FOURS + A-4",
    "four_aces": "FOUR ACES",
    "four_low": "FOUR 2s, 3s or 4s",
    "four_mid": "FOUR 5s THRU KINGS",
    "four_kind": "FOUR OF A KIND",
    "full_house": "FULL HOUSE",
    "flush": "FLUSH",
    "straight": "STRAIGHT",
    "three_kind": "THREE OF A KIND",
    "two_pair": "TWO PAIR",
    "jacks": "JACKS OR BETTER",
    "tens": "TENS OR BETTER",
    "kings": "KINGS OR BETTER",
}


class Variant:
    def __init__(self, key, name, blurb, table, short=None, wild=None, jokers=0, min_pair=11,
                 bonus_quads=False, kicker_quads=False, top_5coin=4000):
        self.key = key
        self.name = name
        self.blurb = blurb
        self.lucky_table = table    # ordered list of (category, pay per coin): full pay
        # Standard play uses the "short pay" version real casinos usually have, with a
        # few hands paying a little less; Lucky Mode gets the full-pay table.
        self.table = [(c, (short or {}).get(c, p)) for c, p in table]
        self.wild = wild            # None, "deuces" or "joker"
        self.jokers = jokers
        self.min_pair = min_pair
        self.bonus_quads = bonus_quads
        self.kicker_quads = kicker_quads
        self.top_5coin = top_5coin  # royal pays this at 5 coins (instead of 5 x 250)
        self.pays = dict(self.table)
        self.lucky_pays = dict(table)

    def table_for(self, lucky=False):
        return self.lucky_table if lucky else self.table

    def payout(self, category, coins, lucky=False):
        if category is None:
            return 0
        top = self.table[0][0]
        if category == top and coins == 5:
            return self.top_5coin
        return (self.lucky_pays if lucky else self.pays).get(category, 0) * coins


# Full-pay tables (the best versions found in real casinos) for Lucky Mode, with the
# common "short pay" changes that standard play uses.
VARIANTS = [
    Variant("jacks", "Jacks or Better", "The classic. Pair of Jacks or better wins.", [
        ("royal", 250), ("straight_flush", 50), ("four_kind", 25), ("full_house", 9),
        ("flush", 6), ("straight", 4), ("three_kind", 3), ("two_pair", 2), ("jacks", 1)],
        short={"full_house": 8, "flush": 5}),
    Variant("tens", "Tens or Better", "Even a pair of Tens wins!", [
        ("royal", 250), ("straight_flush", 50), ("four_kind", 25), ("full_house", 6),
        ("flush", 5), ("straight", 4), ("three_kind", 3), ("two_pair", 2), ("tens", 1)],
        short={"full_house": 5, "flush": 4}, min_pair=10),
    Variant("bonus", "Bonus Poker", "Bigger pays for Four of a Kind.", [
        ("royal", 250), ("straight_flush", 50), ("four_aces", 80), ("four_low", 40),
        ("four_mid", 25), ("full_house", 8), ("flush", 5), ("straight", 4),
        ("three_kind", 3), ("two_pair", 2), ("jacks", 1)],
        short={"full_house": 7}, bonus_quads=True),
    Variant("double_bonus", "Double Bonus", "Four Aces pay 160 a coin!", [
        ("royal", 250), ("straight_flush", 50), ("four_aces", 160), ("four_low", 80),
        ("four_mid", 50), ("full_house", 10), ("flush", 7), ("straight", 5),
        ("three_kind", 3), ("two_pair", 1), ("jacks", 1)],
        short={"full_house": 9, "flush": 6}, bonus_quads=True),
    Variant("double_double", "Double Double Bonus", "Four Aces with a kicker pay 400!", [
        ("royal", 250), ("straight_flush", 50), ("four_aces_kicker", 400),
        ("four_low_kicker", 160), ("four_aces", 160), ("four_low", 80), ("four_mid", 50),
        ("full_house", 9), ("flush", 6), ("straight", 4), ("three_kind", 3),
        ("two_pair", 1), ("jacks", 1)],
        short={"full_house": 8, "flush": 5}, bonus_quads=True, kicker_quads=True),
    Variant("triple_double", "Triple Double Bonus", "Four Aces with a kicker pay 800!", [
        ("royal", 250), ("straight_flush", 50), ("four_aces_kicker", 800),
        ("four_low_kicker", 400), ("four_aces", 160), ("four_low", 80), ("four_mid", 50),
        ("full_house", 9), ("flush", 7), ("straight", 4), ("three_kind", 2),
        ("two_pair", 1), ("jacks", 1)],
        short={"full_house": 8, "flush": 5}, bonus_quads=True, kicker_quads=True),
    Variant("deuces", "Deuces Wild", "All 2s are wild! Three of a Kind wins.", [
        ("natural_royal", 250), ("four_deuces", 200), ("wild_royal", 25),
        ("five_kind", 15), ("straight_flush", 9), ("four_kind", 5), ("full_house", 3),
        ("flush", 2), ("straight", 2), ("three_kind", 1)],
        short={"four_kind": 4}, wild="deuces"),
    Variant("joker", "Joker Poker", "A Joker is wild! Kings or better wins.", [
        ("natural_royal", 250), ("five_kind", 200), ("wild_royal", 100),
        ("straight_flush", 50), ("four_kind", 20), ("full_house", 7), ("flush", 5),
        ("straight", 3), ("three_kind", 2), ("two_pair", 1), ("kings", 1)],
        short={"four_kind": 17, "full_house": 6}, wild="joker", jokers=1, min_pair=13),
]
VARIANTS_BY_KEY = {v.key: v for v in VARIANTS}


def _is_wild(card, variant):
    if variant.wild == "deuces":
        return card[0] == 2
    if variant.wild == "joker":
        return card == JOKER
    return False


def _straight_possible(ranks, wilds):
    """ranks: list of distinct non-wild ranks. True if they + wilds can make 5 in a row."""
    if len(set(ranks)) != len(ranks):
        return False
    if not ranks:
        return True
    for rs in (ranks, [1 if r == 14 else r for r in ranks]):
        if max(rs) - min(rs) <= 4:
            return True
    return False


def evaluate(hand, variant):
    """Return the category key of the best paying hand, or None."""
    wild_n = sum(1 for c in hand if _is_wild(c, variant))
    natural = [c for c in hand if not _is_wild(c, variant)]
    ranks = [c[0] for c in natural]
    suits = [c[1] for c in natural]
    counts = {}
    for r in ranks:
        counts[r] = counts.get(r, 0) + 1
    by_count = sorted(counts.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    top = by_count[0][1] if by_count else 0
    flush = len(set(suits)) <= 1
    straight = _straight_possible(ranks, wild_n)
    royal_ranks = all(r >= 10 for r in ranks)
    pays = variant.pays

    if variant.wild:
        if wild_n == 0 and flush and straight and royal_ranks:
            return "natural_royal"
        if variant.wild == "deuces" and wild_n == 4:
            return "four_deuces"
        if flush and straight and royal_ranks:
            return "wild_royal"
        if top + wild_n >= 5:
            return "five_kind"
        if flush and straight:
            return "straight_flush"
        if top + wild_n >= 4:
            return "four_kind"
        pairs = [r for r, n in counts.items() if n >= 2]
        if (top == 3 and len(pairs) == 2) or (wild_n == 1 and len(pairs) == 2):
            return "full_house"
        if flush:
            return "flush"
        if straight:
            return "straight"
        if top + wild_n >= 3:
            return "three_kind"
        if wild_n == 0 and len(pairs) == 2 and "two_pair" in pays:
            return "two_pair"
        if "kings" in pays:
            if wild_n == 0 and pairs and pairs[0] >= variant.min_pair:
                return "kings"
            if wild_n == 1 and max(ranks) >= variant.min_pair:
                return "kings"
        return None

    # --- no wild cards ---
    if flush and straight and len(counts) == 5:
        return "royal" if min(ranks) == 10 else "straight_flush"
    if top == 4:
        quad = by_count[0][0]
        kicker = by_count[1][0]
        if variant.kicker_quads:
            if quad == 14 and 2 <= kicker <= 4:
                return "four_aces_kicker"
            if 2 <= quad <= 4 and (kicker == 14 or 2 <= kicker <= 4):
                return "four_low_kicker"
        if variant.bonus_quads:
            if quad == 14:
                return "four_aces"
            if quad <= 4:
                return "four_low"
            return "four_mid"
        return "four_kind"
    if top == 3 and len(counts) == 2:
        return "full_house"
    if flush:
        return "flush"
    if straight and len(counts) == 5:
        return "straight"
    if top == 3:
        return "three_kind"
    if top == 2 and len(counts) == 3:
        return "two_pair"
    if top == 2 and by_count[0][0] >= variant.min_pair:
        return "tens" if variant.min_pair == 10 else "jacks"
    return None


class PokerRound:
    """One hand of video poker: deal, hold, draw."""

    def __init__(self, variant, luck=0.0):
        self.variant = variant
        self.luck = luck
        self.deck = new_deck(variant.jokers)
        self.hand = [self.deck.pop() for _ in range(5)]

    def draw(self, holds):
        held = [c for c, h in zip(self.hand, holds) if h]
        need = 5 - len(held)
        fresh = [self.deck.pop() for _ in range(need)]
        final = self._merge(holds, fresh)
        if need and evaluate(final, self.variant) is None and random.random() < self.luck:
            # A friendly second look: swap in other replacement cards from the deck.
            spare = self.deck[:]
            random.shuffle(spare)
            final = self._merge(holds, spare[:need])
        self.hand = final
        return final

    def _merge(self, holds, fresh):
        out, it = [], iter(fresh)
        for c, h in zip(self.hand, holds):
            out.append(c if h else next(it))
        return out
