"""Quick rule checks. Run: python3 -m unittest discover tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from casino import config as C  # noqa: E402
from casino.games import keno_logic as K  # noqa: E402
from casino.games import poker_logic as PL  # noqa: E402
from casino.games import slots_logic as SL  # noqa: E402

V = PL.VARIANTS_BY_KEY


def h(s):
    """'AS KS QS JS 10S' -> cards; 'X' is the joker."""
    out = []
    m = {"A": 14, "K": 13, "Q": 12, "J": 11}
    for t in s.split():
        if t == "X":
            out.append(PL.JOKER)
        else:
            r, su = t[:-1], t[-1]
            out.append((m.get(r) or int(r), su))
    return out


class Poker(unittest.TestCase):
    def ev(self, key, s):
        return PL.evaluate(h(s), V[key])

    def test_jacks(self):
        self.assertEqual(self.ev("jacks", "AS KS QS JS 10S"), "royal")
        self.assertEqual(self.ev("jacks", "9S KS QS JS 10S"), "straight_flush")
        self.assertEqual(self.ev("jacks", "AS 2S 3S 4S 5S"), "straight_flush")
        self.assertEqual(self.ev("jacks", "AS 2D 3S 4S 5S"), "straight")
        self.assertEqual(self.ev("jacks", "QS KD AS 2S 3S"), None)
        self.assertEqual(self.ev("jacks", "9S 9D 9H 9C 3S"), "four_kind")
        self.assertEqual(self.ev("jacks", "9S 9D 9H 3C 3S"), "full_house")
        self.assertEqual(self.ev("jacks", "9S 2S 7S 3S KS"), "flush")
        self.assertEqual(self.ev("jacks", "9S 9D 9H 2C 3S"), "three_kind")
        self.assertEqual(self.ev("jacks", "9S 9D 4H 4C 3S"), "two_pair")
        self.assertEqual(self.ev("jacks", "JS JD 4H 5C 3S"), "jacks")
        self.assertEqual(self.ev("jacks", "10S 10D 4H 5C 3S"), None)
        self.assertEqual(self.ev("tens", "10S 10D 4H 5C 3S"), "tens")

    def test_bonus(self):
        self.assertEqual(self.ev("bonus", "AS AD AH AC 3S"), "four_aces")
        self.assertEqual(self.ev("bonus", "3S 3D 3H 3C KS"), "four_low")
        self.assertEqual(self.ev("bonus", "8S 8D 8H 8C KS"), "four_mid")
        self.assertEqual(self.ev("double_double", "AS AD AH AC 3S"), "four_aces_kicker")
        self.assertEqual(self.ev("double_double", "AS AD AH AC 9S"), "four_aces")
        self.assertEqual(self.ev("double_double", "3S 3D 3H 3C AS"), "four_low_kicker")
        self.assertEqual(self.ev("double_double", "3S 3D 3H 3C KS"), "four_low")

    def test_deuces(self):
        self.assertEqual(self.ev("deuces", "AS KS QS JS 10S"), "natural_royal")
        self.assertEqual(self.ev("deuces", "2S 2D 2H 2C 10S"), "four_deuces")
        self.assertEqual(self.ev("deuces", "2S KS QS JS 10S"), "wild_royal")
        self.assertEqual(self.ev("deuces", "2S 2D 9H 9C 9S"), "five_kind")
        self.assertEqual(self.ev("deuces", "2S 5S 6S 7S 9S"), "straight_flush")
        self.assertEqual(self.ev("deuces", "2S 2D 9H 4C 9S"), "four_kind")
        self.assertEqual(self.ev("deuces", "2S 4D 4H 9C 9S"), "full_house")
        self.assertEqual(self.ev("deuces", "2S 4S 7S 9S KS"), "flush")
        self.assertEqual(self.ev("deuces", "2S 4D 5H 6C 8S"), "straight")
        self.assertEqual(self.ev("deuces", "2S 2D 5H 9C KS"), "three_kind")
        self.assertEqual(self.ev("deuces", "2S 4D 5H 9C KS"), None)
        self.assertEqual(self.ev("deuces", "AS AD 5H 5C KS"), None)

    def test_joker(self):
        self.assertEqual(self.ev("joker", "X KS QS JS 10S"), "wild_royal")
        self.assertEqual(self.ev("joker", "X 9S 9D 9H 9C"), "five_kind")
        self.assertEqual(self.ev("joker", "X KS 4D 7H 9C"), "kings")
        self.assertEqual(self.ev("joker", "X QS 4D 7H 9C"), None)
        self.assertEqual(self.ev("joker", "KS KD 4D 7H 9C"), "kings")
        self.assertEqual(self.ev("joker", "QS QD 4D 7H 9C"), None)
        self.assertEqual(self.ev("joker", "X 4S 4D 7H 7C"), "full_house")

    def test_payout(self):
        v = V["jacks"]
        self.assertEqual(v.payout("royal", 5), 4000)
        self.assertEqual(v.payout("royal", 4), 1000)
        self.assertEqual(v.payout("full_house", 5), 40)              # standard 8/5
        self.assertEqual(v.payout("full_house", 5, lucky=True), 45)  # Lucky: full pay 9/6

    def test_lucky_never_pays_less(self):
        for v in PL.VARIANTS:
            self.assertNotEqual(v.table, v.lucky_table, v.key)
            for cat, pay in v.table:
                self.assertGreaterEqual(v.lucky_pays[cat], pay, (v.key, cat))

    def test_round(self):
        r = PL.PokerRound(V["joker"], luck=1.0)
        final = r.draw([True, False, True, False, False])
        self.assertEqual(len(final), 5)
        self.assertEqual(len(set(final)), 5)


class Keno(unittest.TestCase):
    def test_rates(self):
        luck = C.LUCK["keno"]
        for s in range(2, 11):
            for power in (False, True):
                std = K.return_rate(s, power)
                lucky = K.return_rate(s, power, True, luck)
                self.assertTrue(0.85 < std < 0.92, (s, power, std))
                self.assertTrue(0.97 < lucky < 1.06, (s, power, lucky))
                self.assertGreater(lucky - std, 0.07, (s, power))

    def test_zero_hits_never_pay(self):
        for table in K.ALL_TABLES:
            for spots, pays in table.items():
                self.assertNotIn(0, pays, spots)

    def test_play(self):
        balls, hits, pay = K.play([1, 2, 3, 4, 5], luck=0.5)
        self.assertEqual(len(set(balls)), 20)


class Slots(unittest.TestCase):
    def test_rates(self):
        for m in SL.MACHINES:
            self.assertTrue(0.88 < m.payback() < 0.92, m.name)
            self.assertTrue(1.0 < m.payback(lucky=True) < 1.05, m.name)

    def test_wild(self):
        m = SL.MACHINES_BY_KEY["doubler"]
        self.assertEqual(m.line_pay(["wild", "seven", "seven"], 1), 400)
        self.assertEqual(m.line_pay(["wild", "wild", "seven"], 1), 800)
        self.assertEqual(m.line_pay(["wild", "wild", "wild"], 3), 2500)
        self.assertEqual(m.line_pay(["wild", "blank", "blank"], 1), 2)


class Bingo(unittest.TestCase):
    def test_card(self):
        from casino.games import bingo_logic as B
        card = B.make_card()
        self.assertEqual(card[2][2], B.FREE)
        for c in range(5):
            col = [card[r][c] for r in range(5) if card[r][c]]
            self.assertTrue(all(c * 15 < n <= c * 15 + 15 for n in col))

    def test_patterns(self):
        from casino.games import bingo_logic as B
        card = [[r * 5 + c + 1 for c in range(5)] for r in range(5)]
        card[2][2] = B.FREE
        self.assertEqual(B.best_pattern(card, [])[0], None)
        self.assertEqual(B.best_pattern(card, [11, 12, 14, 15])[0], "ONE LINE")
        self.assertEqual(B.best_pattern(card, [1, 5, 21, 25])[0], "FOUR CORNERS")
        x = [card[r][c] for r, c in B.X_SQ if card[r][c]]
        self.assertEqual(B.best_pattern(card, x)[0], "X")
        allnums = [n for row in card for n in row if n]
        self.assertEqual(B.best_pattern(card, allnums)[0], "BLACKOUT")

    def test_play(self):
        from casino.games import bingo_logic as B
        balls, res = B.play([B.make_card(), B.make_card()], 2, luck=0.5)
        self.assertEqual(len(set(balls)), B.CALLS)
        self.assertEqual(len(res), 2)


class LuckyStandsOut(unittest.TestCase):
    def test_bingo_lucky_pays_at_least_standard(self):
        from casino.games import bingo_logic as B
        self.assertNotEqual(B.PAYS, B.LUCKY_PAYS)
        for name, pay in B.PAYS:
            self.assertGreaterEqual(B.LUCKY_PAY[name], pay, name)

    def test_luck_only_with_lucky_mode(self):
        self.assertEqual(C.luck("keno", {"lucky_mode": False}), 0.0)
        self.assertGreater(C.luck("keno", {"lucky_mode": True}), 0.0)


class WindowFit(unittest.TestCase):
    def test_fits_common_screens(self):
        from casino.app import fit_size
        for desk in [(1024, 768), (1280, 720), (1366, 768), (1440, 900),
                     (1536, 864), (1920, 1080), (2560, 1440), (3840, 2160)]:
            w, h = fit_size(desk)
            self.assertLessEqual(w, desk[0])
            self.assertLess(h, desk[1] * 0.9)
            self.assertLessEqual((w, h), (1600, 1000))
            self.assertAlmostEqual(w / h, 1.6, places=2)


class Players(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "bank.json")

    def test_each_player_has_own_credits(self):
        from casino.bank import Bank
        b = Bank(self.path)
        self.assertEqual(b.name, "Ruthie")
        b.bet(100)
        mom = b.credits
        b.add_player("Randy")
        self.assertEqual(b.name, "Randy")
        self.assertEqual(b.credits, 1000)
        b.bet(500)
        b.switch(0)
        self.assertEqual(b.credits, mom)
        again = Bank(self.path)          # survives a restart
        self.assertEqual([p["name"] for p in again.players], ["Ruthie", "Randy"])
        self.assertEqual(again.credits, mom)
        again.switch(1)
        self.assertEqual(again.credits, 500)

    def test_old_save_moves_to_first_player(self):
        import json
        from casino.bank import Bank
        with open(self.path, "w") as f:
            json.dump({"credits": 4321, "stats": {"jackpots": 3},
                       "prefs": {"deck_style": 2}}, f)
        b = Bank(self.path)
        self.assertEqual((b.name, b.credits, b.stats["jackpots"]), ("Ruthie", 4321, 3))
        self.assertEqual(b.prefs["deck_style"], 2)

    def test_settings_are_per_player(self):
        from casino.bank import Bank
        b = Bank(self.path)
        b.set_pref("deck_style", 3)
        b.set_pref("lucky_mode", True)
        b.set_pref("fullscreen", True)
        b.remember_game("keno", {"picks": [7, 11], "bet": 5, "power": True})
        b.add_player("Bob")
        self.assertEqual(b.prefs["deck_style"], 0)
        self.assertFalse(b.prefs["lucky_mode"])
        self.assertTrue(b.prefs["fullscreen"])          # full screen is the computer's
        self.assertEqual(b.game_memory("keno"), {})
        b.set_pref("sound", False)
        again = Bank(self.path)                        # survives close/open
        self.assertEqual(again.name, "Bob")
        self.assertFalse(again.prefs["sound"])
        again.switch(0)
        self.assertEqual(again.prefs["deck_style"], 3)
        self.assertTrue(again.prefs["lucky_mode"])
        self.assertTrue(again.prefs["sound"])
        self.assertEqual(again.game_memory("keno")["picks"], [7, 11])

    def test_v25_shared_prefs_copied_to_everyone(self):
        import json
        from casino.bank import Bank
        with open(self.path, "w") as f:
            json.dump({"players": [{"name": "Ruthie", "credits": 10},
                                   {"name": "Randy", "credits": 20}], "current": 1,
                       "prefs": {"deck_style": 4, "fullscreen": True, "sound": False}}, f)
        b = Bank(self.path)
        self.assertEqual((b.name, b.prefs["deck_style"], b.prefs["sound"]), ("Randy", 4, False))
        b.switch(0)
        self.assertEqual(b.prefs["deck_style"], 4)
        self.assertTrue(b.prefs["fullscreen"])

    def test_names(self):
        from casino.bank import Bank, clean_name
        self.assertEqual(clean_name("  Aunt   Bea!!  "), "Aunt Bea")
        b = Bank(self.path)
        self.assertIsNone(b.add_player("ruthie"))   # no duplicates
        self.assertIsNone(b.add_player("   "))
        b.add_player("Bob")
        self.assertFalse(b.rename(1, "Ruthie"))
        self.assertTrue(b.rename(1, "Robert"))


class CashoutTicket(unittest.TestCase):
    def test_amount_in_words(self):
        from casino.ticket import in_words
        for n, words in [(7, "seven"), (40, "forty"), (99, "ninety-nine"), (100, "one hundred"),
                         (1000, "one thousand"), (12750, "twelve thousand seven hundred fifty"),
                         (2000001, "two million one")]:
            self.assertEqual(in_words(n), words)

    def test_barcode_is_real_interleaved_2_of_5(self):
        from casino.ticket import Ticket, barcode_runs
        t = Ticket(500, "Ruthie")
        self.assertEqual(len(t.digits), 18)
        runs = barcode_runs(t.digits)
        self.assertEqual(len(runs), 4 + 9 * 10 + 3)
        self.assertEqual(sum(runs), 171)        # always the same width
        self.assertEqual(len(runs) % 2, 1)      # starts and ends with a bar


class SoundMenu(unittest.TestCase):
    def setUp(self):
        import tempfile
        os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
        from casino import app, bank
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        path = os.path.join(self.dir.name, "bank.json")
        make = lambda: bank.Bank(path)  # noqa: E731
        app.Bank, old = make, app.Bank
        self.addCleanup(setattr, app, "Bank", old)
        self.make = make
        self.app = app.App()
        self.app.open_sound_menu()
        self.menu = self.app.modal

    def send(self, kind, pos):
        import pygame
        extra = {"rel": (0, 0), "buttons": (1, 0, 0)} if kind == pygame.MOUSEMOTION \
            else {"button": 1}
        self.menu.handle(pygame.event.Event(kind, pos=pos, **extra), self.app.sounds)

    def test_drag_sets_and_saves_each_volume(self):
        import pygame
        game, amb, music = self.menu.sliders
        t = music.track
        self.send(pygame.MOUSEBUTTONDOWN, (t.centerx, t.centery))
        self.send(pygame.MOUSEMOTION, (t.x + t.w // 5, amb.track.centery))   # strays off
        self.send(pygame.MOUSEBUTTONUP, (t.x + t.w // 5, amb.track.centery))
        self.assertEqual(self.app.sounds.volumes, {"game": 100, "ambience": 50, "music": 20})
        for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.send(kind, game.b_less.rect.center)
        self.assertEqual(self.make().volumes(), {"game": 90, "ambience": 50, "music": 20})

    def test_zero_stops_a_loop_and_moving_a_slider_turns_sound_on(self):
        s, app = self.app.sounds, self.app
        app.background_sound()
        self.assertEqual(s._looping, {"ambience", "music"})
        self.menu._change("music", 0)
        app.background_sound()
        self.assertEqual(s._looping, {"ambience"})
        self.menu._toggle_all()
        app.background_sound()
        self.assertEqual((s._looping, self.make().prefs["sound"]), (set(), False))
        self.menu._change("music", 30)
        app.background_sound()
        self.assertTrue(s.enabled)
        self.assertEqual(s._looping, {"ambience", "music"})
        app.modal = None
        app.scene_name = "keno"
        app.background_sound()
        self.assertEqual(s._looping, {"music"})         # ambience is for the lobby

    def test_volumes_are_per_player_and_survive_bad_saves(self):
        b = self.app.bank
        b.set_pref("volumes", {"game": 40, "ambience": "loud", "music": 900})
        self.assertEqual(b.volumes(), {"game": 40, "ambience": 50, "music": 100})
        b.add_player("Bob")
        self.assertEqual(b.volumes()["game"], 40)       # starts like whoever was playing
        b.set_pref("volumes", {"game": 10})
        b.switch(0)
        self.app.player_changed()
        self.assertEqual(self.app.sounds.volumes["game"], 40)


if __name__ == "__main__":
    unittest.main()
