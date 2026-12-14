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

* **Casino floor** – touch a machine to play, or the cashier's window set into the back
  wall, where the cashier reads the racing form behind the bars. Keep an eye out for
  Doris, a life-long regular who shuffles by now and then (sometimes with a cocktail)
  and stops at the cage to do business.
* **Top bar (on every screen)** – your credits, plus LUCKY MODE, LOBBY, CASHIER, SOUND
  and EXIT buttons.
* **Cashier's cage** – get more credits, cash out, and see your lucky numbers.
* **Video poker** – Jacks or Better, Tens or Better, Bonus Poker, Double Bonus,
  Double Double Bonus, Triple Double Bonus, Deuces Wild and Joker Poker, with six
  card designs. Winning hands are held for you after the deal.
* **Video keno** – pick 1 to 10 numbers. Classic or Power Keno (a win whose last
  ball is a hit pays 4x).
* **Slots** – Lucky Sevens, Wild Doubler (wild 2X symbol), and Fruit Frenzy (5 lines).

Credits are saved automatically in `~/.ruthies_casino/bank.json`.

## Odds and Lucky Mode

The games play by standard rules: the best "full pay" tables found in real casinos,
with straight odds. Press **LUCKY MODE** in the top bar to switch on the friendly
house: after a losing result the game sometimes takes one more quiet look (fresh
cards, balls or spin). The chances are the `LUCK` numbers in `casino/config.py`.
`python3 tools/rtp_check.py` prints rough payback numbers (add `lucky` for Lucky Mode).

## Looks

`casino/config.py` picks the machine style (`CABINET_STYLE`: modern, retro or tower)
and Doris's look (`DORIS_LOOK`: classic, beehive or visor), and how often she strolls by.
Doris's pictures are drawn in the background the first time and kept in
`~/.ruthies_casino/cache`. `python3 tools/mockups.py OUT_DIR` draws comparison sheets of all of them, and
`python3 tools/make_logo.py` redraws the sign in `assets/logo.png`.

## For developers

* `python3 -m unittest discover tests` – rules checks
* `python3 tools/snap.py lobby out.png` – headless screenshot of a room
