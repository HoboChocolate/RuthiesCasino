# Ruthie's Casino

A bright, easy-to-play casino for Mom: video poker, video keno and old-school
slots, all sharing one bank of credits.

## How to play

* **Easiest:** double-click the **Ruthie's Casino** icon on the desktop.
  (To put the icon back, run `./install_desktop_icon.sh`.)
* **From a terminal:** `python3 ~/RuthiesCasino/ruthies_casino.py`
* **F11** switches full screen on and off (there's also a FULL SCREEN button on the floor).

Needs Python 3 and pygame (`sudo apt install python3-pygame`). Numpy is optional
and only used for the sound effects.

## What's inside

* **Casino floor** – touch a machine to play. The status bar on top always shows
  your credits, with LOBBY, CASHIER and SOUND buttons.
* **Cashier's cage** – get more credits, cash out, and see your lucky numbers.
* **Video poker** – Jacks or Better, Tens or Better, Bonus Poker, Double Bonus,
  Double Double Bonus, Triple Double Bonus, Deuces Wild and Joker Poker, with six
  card designs. Winning hands are held for you after the deal.
* **Video keno** – pick 1 to 10 numbers. Classic or Power Keno (a win whose last
  ball is a hit pays 4x).
* **Slots** – Lucky Sevens, Wild Doubler (wild 2X symbol), and Fruit Frenzy (5 lines).

Credits are saved automatically in `~/.ruthies_casino/bank.json`.

## Odds

Pay tables are the best "full pay" versions found in real casinos. On top of that,
`casino/config.py` has a `LUCK` setting per game: after a losing result the game
sometimes takes one more quiet look (fresh cards, balls or spin). Raise those
numbers to make the house friendlier, or set them to 0 for straight odds.
`python3 tools/rtp_check.py` prints rough payback numbers.

## For developers

* `python3 -m unittest discover tests` – rules checks
* `python3 tools/snap.py lobby out.png` – headless screenshot of a room
