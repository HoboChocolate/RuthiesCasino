"""Settings for Ruthie's Casino. Safe to tweak."""
import os

# The game draws on a 1600 x 1000 canvas and scales it to fit the screen.
WIDTH, HEIGHT = 1600, 1000
STATUS_H = 92
FPS = 60

START_CREDITS = 1000          # credits on the very first run
SAVE_DIR = os.path.join(os.path.expanduser("~"), ".ruthies_casino")
SAVE_FILE = os.path.join(SAVE_DIR, "bank.json")

# "Friendly house" settings. After a losing result, this is the chance the game
# quietly takes one more look (fresh cards, fresh balls, a fresh spin). The pay
# tables are already the best real-casino versions, so this tips things a little
# further in the player's favor without anything looking different on screen.
# 0.0 = straight odds.
LUCK = {
    "poker": 0.25,
    "keno": 0.05,
    "slots": 0.03,
}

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
