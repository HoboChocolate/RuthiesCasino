"""The universal bank: one credit balance shared by every game, saved to disk."""
import json
import os

from . import config


class Bank:
    def __init__(self, path=config.SAVE_FILE):
        self.path = path
        self.credits = config.START_CREDITS
        self.stats = {
            "bought": config.START_CREDITS,  # credits taken at the cashier
            "cashed_out": 0,
            "total_bet": 0,
            "total_won": 0,
            "biggest_win": 0,
            "biggest_win_game": "",
            "games_played": 0,
            "jackpots": 0,
        }
        self.prefs = {"sound": True, "deck_style": 0, "fullscreen": False,
                      "lucky_mode": False}
        self.load()

    # ----- persistence -----
    def load(self):
        try:
            with open(self.path) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        self.credits = int(data.get("credits", self.credits))
        self.stats.update(data.get("stats", {}))
        self.prefs.update(data.get("prefs", {}))

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w") as f:
                json.dump({"credits": self.credits, "stats": self.stats,
                           "prefs": self.prefs}, f, indent=2)
            os.replace(tmp, self.path)
        except OSError:
            pass

    # ----- money -----
    def can_bet(self, amount):
        return 0 < amount <= self.credits

    def bet(self, amount):
        if not self.can_bet(amount):
            return False
        self.credits -= amount
        self.stats["total_bet"] += amount
        self.stats["games_played"] += 1
        self.save()
        return True

    def win(self, amount, game="", jackpot=False):
        if amount <= 0:
            return
        self.credits += amount
        self.stats["total_won"] += amount
        if amount > self.stats["biggest_win"]:
            self.stats["biggest_win"] = amount
            self.stats["biggest_win_game"] = game
        if jackpot:
            self.stats["jackpots"] += 1
        self.save()

    def buy(self, amount):
        self.credits += amount
        self.stats["bought"] += amount
        self.save()

    def cash_out(self):
        amount = self.credits
        self.stats["cashed_out"] += amount
        self.credits = 0
        self.save()
        return amount

    def set_pref(self, key, value):
        self.prefs[key] = value
        self.save()
