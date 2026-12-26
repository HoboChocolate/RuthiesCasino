"""The Bingo Hall: video bingo with up to four cards. 30 balls are called and every
card pays its best pattern."""
import pygame

from .. import cabinets
from .. import config as C
from .. import gfx
from .. import ui
from ..games import bingo_logic as B

BETS = [1, 2, 5, 10, 25]
BALL_TIME = 0.30
CELL = 54
HEAD = 42
CARD_W, CARD_H = 5 * CELL + 16, HEAD + 5 * CELL + 14
CARD_POS = [(46, 122), (46 + CARD_W + 18, 122), (46, 122 + CARD_H + 16),
            (46 + CARD_W + 18, 122 + CARD_H + 16)]
CARD_COLORS = [(210, 40, 60), (40, 100, 210), (30, 150, 80), (225, 120, 20)]
DAUB = (235, 40, 150)
BOARD = pygame.Rect(676, 122, 882, 236)
LETTER_COLORS = [(40, 100, 220), (210, 40, 60), (240, 240, 245), (30, 160, 80), (240, 160, 20)]
THEME = (200, 50, 140)


def cell_rect(card_i, r, c):
    x, y = CARD_POS[card_i]
    return pygame.Rect(x + 8 + c * CELL, y + HEAD + 6 + r * CELL, CELL - 4, CELL - 4)


# The board's rows fit inside the gold border with room to spare at the bottom, so the
# border never shows between the numbers.
BOARD_CW, BOARD_CH, BOARD_GAP = 54, 41, 3
BOARD_TOP = BOARD.y + (BOARD.h - (5 * BOARD_CH + 4 * BOARD_GAP)) // 2


def board_rect(n):
    """Where a number sits on the board of called balls."""
    row, k = divmod(n - 1, 15)
    return pygame.Rect(BOARD.x + 62 + k * BOARD_CW, BOARD_TOP + row * (BOARD_CH + BOARD_GAP),
                       BOARD_CW - 4, BOARD_CH)


class BingoScene(ui.Scene):
    title = "Bingo Hall"
    SCREEN = pygame.Rect(22, 106, 1556, 752)
    BALL = pygame.Rect(676, 374, 300, 420)
    PAYS = pygame.Rect(992, 374, 566, 420)
    glass_rects = (SCREEN,)
    unseen = ("timer", "flash", "shown")

    def __init__(self, app):
        super().__init__(app)
        self.n_cards = 2
        self.cards = [B.make_card() for _ in range(4)]
        self.bet = 1
        self.balls = []
        self.shown = 0
        self.timer = 0
        self.state = "ready"      # ready -> calling -> done
        self.results = []
        self.win = 0
        self.flash = 0.0
        self.message = "Pick how many cards, then press PLAY. Every card plays itself!"
        y, h = 880, 105
        self.b_cards = ui.Button((40, y, 230, h), "CARDS 2", self.more_cards,
                                 color=(150, 40, 160), size=36, sub="TOUCH FOR MORE")
        self.b_new = ui.Button((290, y, 230, h), "NEW CARDS", self.new_cards,
                               color=(20, 120, 150), size=34, sub="NEW NUMBERS")
        self.b_less = ui.Button((540, y, 100, h), "-", self.bet_down, color=(200, 60, 40),
                                size=60, sound="bet")
        self.b_more = ui.Button((820, y, 100, h), "+", self.bet_up, color=(200, 60, 40),
                                size=60, sound="bet")
        self.b_play = ui.Button((1190, y, 370, h), "PLAY", self.play, color=(25, 150, 75),
                                size=54, sound=None)
        self.b_play.lit = True
        self.buttons = [self.b_cards, self.b_new, self.b_less, self.b_more, self.b_play]
        self._sync()

    # ------------------------------------------------------------------ state
    # ------------------------------------------------------------------ memory
    def get_memory(self):
        return {"n_cards": self.n_cards, "bet": self.bet, "cards": self.cards}

    def set_memory(self, mem):
        self.n_cards = min(4, max(1, int(mem.get("n_cards", 2))))
        self.bet = mem.get("bet", 1) if mem.get("bet", 1) in BETS else 1
        cards = mem.get("cards")
        ok = (isinstance(cards, list) and len(cards) == 4 and
              all(isinstance(c, list) and len(c) == 5 and all(len(r) == 5 for r in c)
                  for c in cards))
        self.cards = cards if ok else [B.make_card() for _ in range(4)]
        self.state, self.balls, self.shown, self.results, self.win = "ready", [], 0, [], 0
        self._sync()

    def busy(self):
        return self.state == "calling"

    def _sync(self):
        calling = self.state == "calling"
        for b in (self.b_cards, self.b_new, self.b_less, self.b_more):
            b.enabled = not calling
        self.b_play.enabled = not calling
        self.b_cards.label = f"CARDS {self.n_cards}"
        self.b_cards.sub = "TOUCH FOR MORE" if self.n_cards < 4 else "TOUCH FOR 1"

    def _reset(self):
        if self.state == "done":
            self.state = "ready"
            self.balls, self.shown, self.results, self.win = [], 0, [], 0

    def more_cards(self):
        self._reset()
        self.n_cards = self.n_cards % 4 + 1
        self.message = f"Playing {self.n_cards} card{'s' if self.n_cards > 1 else ''}."
        self._sync()

    def new_cards(self):
        self._reset()
        self.cards = [B.make_card() for _ in range(4)]
        self.message = "Fresh cards! Good luck!"
        self._sync()

    def bet_up(self):
        self._reset()
        i = BETS.index(self.bet)
        self.bet = BETS[min(len(BETS) - 1, i + 1)]
        self._sync()

    def bet_down(self):
        self._reset()
        i = BETS.index(self.bet)
        self.bet = BETS[max(0, i - 1)]
        self._sync()

    def total_bet(self):
        return self.bet * self.n_cards

    def play(self):
        if self.state == "calling":
            return
        self._reset()
        if not self.app.bank.bet(self.total_bet()):
            self.app.need_credits()
            return
        self.app.status.shown = self.app.bank.credits
        cards = self.cards[:self.n_cards]
        self.balls, self.final = B.play(cards, self.bet, C.luck("bingo", self.app.bank.prefs))
        self.shown = 0
        self.timer = 0.3
        self.results = []
        self.win = 0
        self.state = "calling"
        self.message = "Here come the balls..."
        self.app.sounds.play("bet")
        self._sync()

    def _finish(self):
        self.state = "done"
        self.results = self.final
        self.flash = 0.0
        self.win = sum(r[2] for r in self.results)
        if self.win:
            best = max(self.results, key=lambda r: r[2])[0]
            big = best in ("X", "FRAME", "BLACKOUT", "THREE LINES")
            self.app.bank.win(self.win, "Bingo", jackpot=best in ("FRAME", "BLACKOUT"))
            self.message = f"BINGO!  {best.title()}  -  you win {ui.fmt(self.win)}!"
            self.app.sounds.play("bigwin" if big else "win")
            if big:
                self.app.toast.show(f"BINGO!  {ui.fmt(self.win)}", 3.0)
        else:
            self.message = "No bingo this time. Press PLAY to try again!"
        self._sync()

    # ------------------------------------------------------------------ events
    def handle(self, ev):
        if super().handle(ev):
            return True
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.play()
        return False

    def update(self, dt):
        self.flash += dt
        if self.state != "calling":
            return
        self.timer -= dt
        if self.timer <= 0:
            self.timer = BALL_TIME
            b = self.balls[self.shown]
            self.shown += 1
            if any(b in sum(card, []) for card in self.cards[:self.n_cards]):
                self.app.sounds.play("hit")
            else:
                self.app.sounds.play("ball")
            if self.shown >= len(self.balls):
                self._finish()

    # ------------------------------------------------------------------ drawing
    def moment(self):
        return bool(self.win) and int(self.flash * 2) % 2

    def parts(self):
        parts = super().parts()
        parts["ball"] = (self.shown, self.BALL)
        if self.shown:
            n = self.balls[self.shown - 1]
            parts["board"] = (self.shown, board_rect(n).inflate(8, 8))
            for i in range(self.n_cards):       # the square this ball marks on each card
                for r in range(5):
                    if n in self.cards[i][r]:
                        parts[f"card {i}"] = (n, cell_rect(i, r, self.cards[i][r].index(n)))
        return parts

    def draw(self, surf):
        surf.blit(cabinets.machine_front(C.CABINET_STYLE, THEME, [self.SCREEN],
                                         (0, 872, C.WIDTH, C.HEIGHT - 872),
                                         fills=[((150, 40, 110), (50, 10, 45))]), (0, 0))
        called = set(self.balls[:self.shown])
        for i in range(4):
            self._draw_card(surf, i, called)
        self._draw_board(surf, called)
        self._draw_ball(surf)
        self._draw_pays(surf)
        y = 838
        ui.fit_text(surf, self.message, 34, C.WHITE, pygame.Rect(40, y - 26, 1080, 52))
        ui.text(surf, f"WIN {ui.fmt(self.win)}", 42,
                (120, 255, 140) if self.win else (225, 200, 225), midright=(C.WIDTH - 50, y))
        box = pygame.Rect(650, 880, 160, 105)
        ui.panel(surf, box, color=(10, 5, 30), border=C.GOLD, radius=14, alpha=255)
        ui.text(surf, "BET / CARD", 20, (255, 230, 150), center=(box.centerx, box.y + 24),
                shadow=False)
        ui.text(surf, ui.fmt(self.bet), 46, C.WHITE, center=(box.centerx, box.y + 68), shadow=False)
        tb = pygame.Rect(935, 880, 240, 105)
        ui.panel(surf, tb, color=(10, 5, 30), border=C.GOLD, radius=14, alpha=255)
        ui.text(surf, "TOTAL BET", 22, (255, 230, 150), center=(tb.centerx, tb.y + 26),
                shadow=False)
        ui.text(surf, ui.fmt(self.total_bet()), 46, C.WHITE, center=(tb.centerx, tb.y + 68),
                shadow=False)
        self.draw_buttons(surf)

    def _draw_card(self, surf, i, called):
        x, y = CARD_POS[i]
        r = pygame.Rect(x, y, CARD_W, CARD_H)
        clip = surf.get_clip()
        if not clip.colliderect(r.inflate(40, 40)):
            return
        active = i < self.n_cards
        col = CARD_COLORS[i]
        gfx.draw_shadow(surf, r, 14, 10, 120, (4, 8))
        surf.blit(gfx.kept(gfx.round_grad, r.size,
                           [(0, ui.lighten(col, 30)), (1, ui.darken(col, 40))], 14), r)
        for k, ch in enumerate(B.LETTERS):
            ui.text(surf, ch, 34, C.WHITE, center=(x + 8 + k * CELL + CELL // 2 - 2, y + 24),
                    outline=2, outline_color=ui.darken(col, 70))
        card = self.cards[i]
        win_sq = set()
        if active and self.results and i < len(self.results):
            win_sq = self.results[i][1]
        glow_on = int(self.flash * 2) % 2 == 0
        for rr in range(5):
            for cc in range(5):
                cr = cell_rect(i, rr, cc)
                if not clip.colliderect(cr.inflate(8, 8)):
                    continue
                n = card[rr][cc]
                pygame.draw.rect(surf, (255, 250, 235), cr, border_radius=8)
                daubed = active and (n == B.FREE or n in called) and \
                    (self.shown or self.state != "ready")
                if daubed:
                    d = gfx.ball(cr.w // 2 - 1, DAUB)
                    surf.blit(d, d.get_rect(center=cr.center))
                tc = C.WHITE if daubed else (40, 30, 60)
                if n == B.FREE:
                    ui.text(surf, "FREE", 17, tc if daubed else (150, 40, 110), center=cr.center,
                            shadow=False)
                else:
                    ui.text(surf, str(n), 30, tc, center=cr.center, shadow=daubed)
                if (rr, cc) in win_sq and glow_on:
                    pygame.draw.rect(surf, (255, 225, 60), cr.inflate(4, 4), 5, border_radius=10)
        if not active:
            ui.panel(surf, r, color=(20, 10, 30), border=None, radius=14, alpha=220)
            ui.wrap_text(surf, "Touch CARDS to add this card", 30, (230, 220, 240), r.inflate(-30, 0))
        elif self.results and i < len(self.results) and self.results[i][2]:
            name, _, pay = self.results[i]
            tag = pygame.Rect(0, 0, CARD_W - 16, HEAD - 2)
            tag.midtop = (r.centerx, r.y + 2)
            ui.panel(surf, tag, color=(20, 120, 50), border=C.GOLD, radius=14, alpha=245, width=3)
            ui.fit_text(surf, f"{name.title()}  +{ui.fmt(pay)}", 28, C.WHITE, tag)

    def _draw_board(self, surf, called):
        clip = surf.get_clip()
        if not clip.colliderect(BOARD):
            return
        ui.panel(surf, BOARD, color=(15, 8, 35), border=C.GOLD, radius=14, alpha=240)
        last = self.balls[self.shown - 1] if self.shown else None
        for row in range(5):
            lab = pygame.Rect(BOARD.x + 10, BOARD_TOP + row * (BOARD_CH + BOARD_GAP), 46, BOARD_CH)
            pygame.draw.rect(surf, LETTER_COLORS[row], lab, border_radius=8)
            ui.text(surf, B.LETTERS[row], 30, (20, 20, 30) if row == 2 else C.WHITE,
                    center=lab.center, shadow=False)
            for k in range(15):
                n = row * 15 + k + 1
                cr = board_rect(n)
                if not clip.colliderect(cr.inflate(8, 8)):
                    continue
                on = n in called
                pygame.draw.rect(surf, (255, 205, 60) if on else (55, 45, 85), cr, border_radius=6)
                if n == last:
                    pygame.draw.rect(surf, (255, 60, 60), cr.inflate(4, 4), 4, border_radius=8)
                ui.text(surf, str(n), 22, (50, 20, 0) if on else (175, 165, 205), center=cr.center,
                        shadow=False)

    def _draw_ball(self, surf):
        area = self.BALL
        if not surf.get_clip().colliderect(area):
            return
        ui.panel(surf, area, color=(15, 8, 35), border=C.GOLD, radius=14, alpha=240)
        cx, cy = area.centerx, area.y + 160
        if self.shown:
            n = self.balls[self.shown - 1]
            row = (n - 1) // 15
            b = gfx.ball(100, LETTER_COLORS[row] if row != 2 else (200, 200, 210),
                         band=(255, 255, 255))
            surf.blit(b, b.get_rect(center=(cx, cy)))
            ui.text(surf, B.letter(n), 40, (30, 30, 50), center=(cx, cy - 32), shadow=False)
            ui.text(surf, str(n), 64, (30, 30, 50), center=(cx, cy + 22), shadow=False)
            ui.text(surf, f"BALL {self.shown} OF {B.CALLS}", 34, C.WHITE,
                    center=(cx, area.bottom - 90))
        else:
            b = gfx.ball(100, (200, 50, 140), band=(255, 255, 255))
            surf.blit(b, b.get_rect(center=(cx, cy)))
            ui.text(surf, "BINGO", 40, (150, 30, 100), center=(cx, cy), shadow=False)
            ui.text(surf, f"{B.CALLS} BALLS", 32, C.WHITE, center=(cx, area.bottom - 110))
            ui.text(surf, "ARE CALLED", 26, (255, 220, 160), center=(cx, area.bottom - 70))

    def _draw_pays(self, surf):
        area = self.PAYS
        if not surf.get_clip().colliderect(area):
            return
        ui.panel(surf, area, color=(15, 8, 35), border=C.GOLD, radius=14, alpha=240)
        ui.text(surf, "PAYS FOR EACH CARD", 30, C.GOLD, center=(area.centerx, area.y + 30))
        best = {r[0] for r in self.results if r[2]}
        for i, (name, mult) in enumerate(B.pays_for(self.app.lucky)):
            y = area.y + 78 + i * 48
            if name in best:
                pygame.draw.rect(surf, (40, 160, 80), (area.x + 14, y - 22, area.w - 28, 44),
                                 border_radius=8)
            self._mini(surf, name, area.x + 26, y - 18)
            ui.text(surf, name.title(), 30, C.WHITE, midleft=(area.x + 80, y), shadow=False)
            ui.text(surf, ui.fmt(mult * self.bet), 32, (120, 255, 150),
                    midright=(area.right - 26, y), shadow=False)

    def _mini(self, surf, name, x, y):
        """A tiny 5x5 picture of the pattern."""
        sq = {"BLACKOUT": B.ALL_SQ, "FRAME": B.FRAME_SQ, "X": B.X_SQ,
              "THREE LINES": B.ROWS[0] + B.ROWS[2] + B.ROWS[4],
              "TWO LINES": B.ROWS[1] + B.ROWS[3], "FOUR CORNERS": B.CORNERS,
              "ONE LINE": B.ROWS[2]}[name]
        sq = set(sq)
        for r in range(5):
            for c in range(5):
                col = DAUB if (r, c) in sq else (80, 70, 110)
                pygame.draw.rect(surf, col, (x + c * 8 - 2, y + r * 8 - 2, 7, 7))
