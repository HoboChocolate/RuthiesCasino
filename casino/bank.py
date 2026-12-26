"""The universal bank: every player has their own credit balance, shared by every game,
and their own settings (sound levels, card style, Lucky Mode and how each game was left), all
saved to disk. Only full screen belongs to the computer rather than the player."""
import json
import os

from . import config

MAX_PLAYERS = 8
NAME_LEN = 12


def _new_stats(credits):
    return {
        "bought": credits,  # credits taken at the cashier
        "cashed_out": 0,
        "total_bet": 0,
        "total_won": 0,
        "biggest_win": 0,
        "biggest_win_game": "",
        "games_played": 0,
        "jackpots": 0,
    }


SHARED_PREFS = ("fullscreen",)          # belong to the computer, not a player


def _new_prefs():
    return {"sound": True, "volumes": dict(config.VOLUMES), "deck_style": 0,
            "lucky_mode": False, "games": {}}


def _new_player(name, credits=None, prefs=None):
    credits = config.START_CREDITS if credits is None else credits
    mine = _new_prefs()
    mine.update({k: v for k, v in (prefs or {}).items() if k not in SHARED_PREFS})
    return {"name": name, "credits": credits, "stats": _new_stats(credits), "prefs": mine}


class Bank:
    def __init__(self, path=config.SAVE_FILE):
        self.path = path
        self.players = [_new_player(config.FIRST_PLAYER)]
        self.current = 0
        self.shared = {"fullscreen": False}
        self.load()

    # ----- the player at the machines right now -----
    @property
    def player(self):
        return self.players[self.current]

    @property
    def name(self):
        return self.player["name"]

    @property
    def credits(self):
        return self.player["credits"]

    @credits.setter
    def credits(self, value):
        self.player["credits"] = int(value)

    @property
    def stats(self):
        return self.player["stats"]

    @property
    def prefs(self):
        """This player's settings plus the computer's (read only; change with set_pref)."""
        return {**self.player["prefs"], **self.shared}

    def volumes(self):
        """This player's slider settings, 0 to 100; anything missing or odd gets the default."""
        saved = self.player["prefs"].get("volumes")
        saved = saved if isinstance(saved, dict) else {}
        out = {}
        for kind, start in config.VOLUMES.items():
            v = saved.get(kind, start)
            out[kind] = max(0, min(100, int(v))) if isinstance(v, (int, float)) else start
        return out

    def game_memory(self, game):
        return dict(self.player["prefs"]["games"].get(game, {}))

    def remember_game(self, game, memory):
        if memory is not None:
            self.player["prefs"]["games"][game] = memory

    def switch(self, index):
        if 0 <= index < len(self.players):
            self.current = index
            self.save()

    def add_player(self, name):
        name = clean_name(name)
        if not name or len(self.players) >= MAX_PLAYERS or self.find(name) is not None:
            return None
        # A new player starts with the same sound settings as whoever is playing now.
        prefs = {"sound": self.prefs.get("sound", True), "volumes": self.volumes()}
        self.players.append(_new_player(name, prefs=prefs))
        self.switch(len(self.players) - 1)
        return self.current

    def rename(self, index, name):
        name = clean_name(name)
        other = self.find(name)
        if not name or (other is not None and other != index):
            return False
        self.players[index]["name"] = name
        self.save()
        return True

    def find(self, name):
        for i, p in enumerate(self.players):
            if p["name"].lower() == name.lower():
                return i
        return None

    # ----- persistence -----
    def load(self):
        try:
            with open(self.path) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return
        old = data.get("prefs", {})     # settings saved before they were per player
        for k in SHARED_PREFS:
            if k in old:
                self.shared[k] = old[k]
        self.shared.update({k: v for k, v in data.get("shared", {}).items()
                            if k in SHARED_PREFS})
        players = data.get("players")
        if isinstance(players, list) and players:
            self.players = []
            for p in players:
                one = _new_player(clean_name(p.get("name", "")) or "Player",
                                  int(p.get("credits", 0)), p.get("prefs") or old)
                one["stats"].update(p.get("stats", {}))
                self.players.append(one)
            self.current = min(max(0, int(data.get("current", 0))), len(self.players) - 1)
        elif "credits" in data:
            # A save from before players existed: it all belongs to the first player.
            self.players = [_new_player(config.FIRST_PLAYER, int(data["credits"]), old)]
            self.player["stats"].update(data.get("stats", {}))

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w") as f:
                json.dump({"players": self.players, "current": self.current,
                           "shared": self.shared}, f, indent=2)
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
        if key in SHARED_PREFS:
            self.shared[key] = value
        else:
            self.player["prefs"][key] = value
        self.save()


def clean_name(name):
    """Letters, numbers, spaces and a little punctuation, at most NAME_LEN long."""
    keep = "".join(ch for ch in str(name) if ch.isalnum() or ch in " .'-&")
    return " ".join(keep.split())[:NAME_LEN].strip()
