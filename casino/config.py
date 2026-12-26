"""Settings for Ruthie's Casino. Safe to tweak."""
import os

# The game draws on a 1600 x 1000 canvas and scales it to fit the screen.
WIDTH, HEIGHT = 1600, 1000
STATUS_H = 92
FPS = 60
FLOOR_FPS = 60               # how often the lobby's fan and smoke move (the web version uses 30)

START_CREDITS = 1000          # credits on the very first run
FIRST_PLAYER = "Ruthie"      # name for the first player (and for credits saved before players)
SAVE_DIR = os.path.join(os.path.expanduser("~"), ".ruthies_casino")
SAVE_FILE = os.path.join(SAVE_DIR, "bank.json")

# Standard rules are the default: real full-pay casino tables, straight odds.
# Standard play is tuned like a friendly real casino (about 90% back on keno, slots
# and bingo; "short pay" video poker). LUCKY MODE (the button in the top bar) turns
# on the friendly house: full-pay poker tables, bigger keno and bingo pays, and,
# after a losing result, this chance that the game quietly takes one more look
# (fresh cards, fresh balls). Slots set their own odds in games/slots_logic.py.
LUCK = {
    "poker": 0.25,
    "keno": 0.05,
    "slots": 0.03,
    "bingo": 0.10,
}

DORIS_VOLUME = 0.3         # her voice, 0.0 to 1.0 (kept soft)
AMBIENCE_VOLUME = 0.22     # the lobby's background casino sound (made by tools/make_ambience.py)
MUSIC_VOLUME = 0.15        # the background music (made by tools/make_music.py)
# Where the Sound menu's sliders start (0 to 100). The game sounds are at their full level
# at 100; ambience and music are at the levels above at 50, with room to go louder.
VOLUMES = {"game": 100, "ambience": 50, "music": 50}


def luck(game, prefs):
    """The extra-chance for a game: only when Lucky Mode is switched on."""
    return LUCK.get(game, 0.0) if prefs.get("lucky_mode", False) else 0.0

# Look of the game machines ("modern", "retro" or "tower") and of Doris
# ("classic", "beehive" or "visor").
CABINET_STYLE = "tower"
DORIS_LOOK = "visor"
DORIS_EVERY = (25, 70)     # seconds between Doris's strolls (random in this range)

# Colors: a bright, warm casino floor.
GOLD = (255, 205, 60)
GOLD_DARK = (190, 140, 20)
CREAM = (255, 248, 225)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 30, 45)
DEEP_RED = (150, 15, 35)
GREEN = (30, 170, 80)
FELT = (20, 120, 75)
BLUE = (40, 110, 220)
NAVY = (18, 30, 80)
PURPLE = (120, 50, 170)
GREY = (120, 120, 130)
