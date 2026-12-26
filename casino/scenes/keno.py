"""Video keno: pick up to 10 numbers, 20 balls are drawn."""
import random

import pygame

from .. import config as C
from .. import ui
from ..games import keno_logic as K

COLS, ROWS = 10, 8
CELL_W, CELL_H = 92, 78
BOARD_X, BOARD_Y = 44, 128
BETS = [1, 2, 5, 10, 25, 50, 100]
BALL_TIME = 0.16


def cell_rect(n):
    i = n - 1
    return pygame.Rect(BOARD_X + (i % COLS) * CELL_W, BOARD_Y + (i // COLS) * CELL_H,
                       CELL_W - 6, CELL_H - 6)


CELLS = [cell_rect(n) for n in range(1, K.NUMBERS + 1)]


class KenoScene(ui.Scene):
    title = "Video Keno"
    SCREEN = pygame.Rect(22, 106, 1556, 752)
    SIDE = pygame.Rect(992, 116, 566, 648)
    glass_rects = (SCREEN,)
    unseen = ("timer", "shown", "hits")

    def __init__(self, app):
        super().__init__(app)
        self.picks = []
        self.balls = []        # all 20 for this game
        self.shown = 0         # how many have been revealed
        self.timer = 0
        self.state = "pick"    # pick -> drawing -> done
        self.bet = 1
        self.power = False
        self.win = 0
        self.hits = 0
        self.message = "Touch up to 10 numbers, then press PLAY."
        y, h = 880, 105
        self.b_quick = ui.Button((40, y, 230, h), "QUICK PICK", self.quick_pick,
                                 color=(130, 50, 190), size=34, sub="PICK FOR ME")
        self.b_clear = ui.Button((290, y, 170, h), "CLEAR", self.clear, color=(150, 40, 60),
                                 size=36)
        self.b_less = ui.Button((480, y, 100, h), "-", self.bet_down, color=(200, 60, 40), size=60,
                                sound="bet")
        self.b_more = ui.Button((760, y, 100, h), "+", self.bet_up, color=(200, 60, 40), size=60,
                                sound="bet")
        self.b_mode = ui.Button((880, y, 290, h), "CLASSIC", self.toggle_mode,
                                color=(20, 120, 150), size=34, sub="TOUCH FOR POWER KENO")
        self.b_play = ui.Button((1190, y, 370, h), "PLAY", self.play, color=(25, 150, 75), size=54,
                                sound=None)
        self.b_play.lit = True
        self.buttons = [self.b_quick, self.b_clear, self.b_less, self.b_more, self.b_mode,
                        self.b_play]
        self._sync()

    # ------------------------------------------------------------------ memory
    def get_memory(self):
        return {"picks": list(self.picks), "bet": self.bet, "power": self.power}

    def set_memory(self, mem):
        picks = [n for n in mem.get("picks", []) if isinstance(n, int) and 1 <= n <= K.NUMBERS]
        self.picks = list(dict.fromkeys(picks))[:K.MAX_SPOTS]
        self.bet = mem.get("bet", 1) if mem.get("bet", 1) in BETS else 1
        self.power = bool(mem.get("power", False))
        self.state, self.balls, self.shown, self.win = "pick", [], 0, 0
        self.message = f"{len(self.picks)} numbers picked." if self.picks else \
            "Touch up to 10 numbers, then press PLAY."
        self._sync()

    def busy(self):
        return self.state == "drawing"

    def _sync(self):
        drawing = self.state == "drawing"
        for b in (self.b_quick, self.b_clear, self.b_less, self.b_more, self.b_mode):
            b.enabled = not drawing
        self.b_clear.enabled = not drawing and bool(self.picks)
        self.b_play.enabled = not drawing and len(self.picks) > 0
        self.b_mode.label = "POWER KENO" if self.power else "CLASSIC"
        self.b_mode.sub = "TOUCH FOR CLASSIC" if self.power else "TOUCH FOR POWER KENO"
        self.title = "Power Keno" if self.power else "Video Keno"

    # ------------------------------------------------------------------ actions
    def _reset_draw(self):
        if self.state == "done":
            self.state = "pick"
            self.balls = []
            self.shown = 0
            self.win = 0

    def toggle_number(self, n):
        self._reset_draw()
        if n in self.picks:
            self.picks.remove(n)
            self.app.sounds.play("click")
        elif len(self.picks) < K.MAX_SPOTS:
            self.picks.append(n)
            self.app.sounds.play("hold")
        else:
            self.app.toast.show("10 numbers is the most", 1.4, C.WHITE)
        self.message = f"{len(self.picks)} numbers picked." if self.picks else \
            "Touch up to 10 numbers, then press PLAY."
        self._sync()

    def quick_pick(self):
        self._reset_draw()
        count = len(self.picks) if 0 < len(self.picks) < K.MAX_SPOTS else random.choice([5, 6, 7, 8])
        if len(self.picks) == K.MAX_SPOTS:
            count = K.MAX_SPOTS
        self.picks = random.sample(range(1, K.NUMBERS + 1), count)
        self.message = f"{count} lucky numbers picked for you!"
        self._sync()

    def clear(self):
        self._reset_draw()
        self.picks = []
        self.message = "Touch up to 10 numbers, then press PLAY."
        self._sync()

    def bet_up(self):
        i = BETS.index(self.bet)
        self.bet = BETS[min(len(BETS) - 1, i + 1)]

    def bet_down(self):
        i = BETS.index(self.bet)
        self.bet = BETS[max(0, i - 1)]

    def toggle_mode(self):
        self.power = not self.power
        self._sync()

    def play(self):
        if not self.picks:
            return
        if not self.app.bank.bet(self.bet):
            self.app.need_credits()
            return
        self.app.status.shown = self.app.bank.credits
        self.balls, self.hits_final, self.pay = K.play(self.picks, C.luck("keno", self.app.bank.prefs), self.power)
        self.shown = 0
        self.timer = 0.2
        self.hits = 0
        self.win = 0
        self.state = "drawing"
        self.message = "Here come the balls..."
        self._sync()

    def _finish(self):
        self.state = "done"
        self.win = self.pay * self.bet
        if self.win:
            power_hit = self.power and self.balls[-1] in self.picks
            big = self.pay >= 50
            self.app.bank.win(self.win, "Power Keno" if self.power else "Video Keno",
                              jackpot=self.pay >= 1000)
            extra = "  POWER 4X!" if power_hit else ""
            self.message = f"{self.hits} hits!  You win {ui.fmt(self.win)}!{extra}"
            self.app.sounds.play("bigwin" if big else "win")
            if big:
                self.app.toast.show(f"WINNER!  {ui.fmt(self.win)}", 3.0)
        else:
            self.message = f"{self.hits} hits. Press PLAY to try the same numbers again!"
        self._sync()

    # ------------------------------------------------------------------ events
    def handle(self, ev):
        if super().handle(ev):
            return True
        if self.state != "drawing" and ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            for n in range(1, K.NUMBERS + 1):
                if cell_rect(n).collidepoint(ev.pos):
                    self.toggle_number(n)
                    return True
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_SPACE, pygame.K_RETURN):
            if self.state != "drawing":
                self.play()
        return False

    def update(self, dt):
        if self.state != "drawing":
            return
        self.timer -= dt
        if self.timer <= 0:
            self.timer = BALL_TIME
            b = self.balls[self.shown]
            self.shown += 1
            if b in self.picks:
                self.hits += 1
                self.app.sounds.play("hit")
            else:
                self.app.sounds.play("ball")
            if self.shown >= len(self.balls):
                self._finish()

    # ------------------------------------------------------------------ drawing
    def moment(self):
        """The number under the mouse, which lights up."""
        if self.state == "drawing":
            return None
        return pygame.Rect(self.app.mouse, (1, 1)).collidelist(CELLS)

    def parts(self):
        parts = super().parts()
        if self.shown:
            parts["ball"] = (self.shown, CELLS[self.balls[self.shown - 1] - 1].inflate(12, 12))
        parts["side"] = ((self.shown, self.hits), self.SIDE)
        return parts

    def draw(self, surf):
        from .. import cabinets
        surf.blit(cabinets.machine_front(C.CABINET_STYLE, (130, 50, 190), [self.SCREEN],
                                         (0, 872, C.WIDTH, C.HEIGHT - 872),
                                         fills=[((100, 40, 150), (35, 12, 70))]), (0, 0))
        drawn = set(self.balls[:self.shown])
        last = self.balls[self.shown - 1] if self.shown else None
        board = pygame.Rect(BOARD_X - 14, BOARD_Y - 14, COLS * CELL_W + 22, ROWS * CELL_H + 22)
        ui.panel(surf, board, color=(15, 10, 45), border=C.GOLD, radius=16, alpha=240)
        mouse = self.app.mouse
        picks = set(self.picks)
        clip = surf.get_clip()
        for n in range(1, K.NUMBERS + 1):
            r = CELLS[n - 1]
            if not clip.colliderect(r.inflate(12, 12)):
                continue
            picked, hit = n in picks, n in drawn
            if picked and hit:
                pygame.draw.rect(surf, (40, 200, 90), r, border_radius=12)
                pygame.draw.rect(surf, (255, 255, 255), r, 4, border_radius=12)
                col = C.WHITE
            elif picked:
                pygame.draw.rect(surf, (255, 205, 50), r, border_radius=12)
                col = (60, 20, 0)
            else:
                base = (230, 225, 245)
                if self.state != "drawing" and r.collidepoint(mouse):
                    base = (255, 255, 255)
                pygame.draw.rect(surf, base, r, border_radius=12)
                col = (40, 30, 90)
            if hit and not picked:
                from .. import gfx
                b = gfx.ball(35, (40, 100, 220))
                surf.blit(b, b.get_rect(center=r.center))
                col = C.WHITE
            if n == last:
                pygame.draw.rect(surf, (255, 60, 60), r.inflate(6, 6), 5, border_radius=14)
            ui.text(surf, str(n), 40, col, center=r.center, shadow=False)
        self._draw_side(surf, last)
        y = 838
        ui.fit_text(surf, self.message, 36, C.WHITE, pygame.Rect(40, y - 28, 940, 56))
        ui.text(surf, f"WIN {ui.fmt(self.win)}", 42, (120, 255, 140) if self.win else (210, 200, 230),
                midright=(C.WIDTH - 50, y))
        betbox = pygame.Rect(590, 880, 160, 105)
        ui.panel(surf, betbox, color=(10, 5, 30), border=C.GOLD, radius=14, alpha=255)
        ui.text(surf, "BET", 26, (255, 230, 150), center=(betbox.centerx, betbox.y + 28),
                shadow=False)
        ui.text(surf, ui.fmt(self.bet), 46, C.WHITE, center=(betbox.centerx, betbox.y + 70),
                shadow=False)
        self.draw_buttons(surf)

    def _draw_side(self, surf, last):
        side = self.SIDE
        if not surf.get_clip().colliderect(side):
            return
        ui.panel(surf, side, color=(15, 10, 45), border=C.GOLD, radius=16, alpha=240)
        spots = len(self.picks)
        table = K.table_for(self.power, self.app.lucky)
        if spots:
            ui.text(surf, f"PAYS FOR {spots} SPOT{'S' if spots > 1 else ''}", 34, C.GOLD,
                    center=(side.centerx, side.y + 34))
            rows = sorted(table[spots].items(), reverse=True)
            ui.text(surf, "HITS", 26, (200, 190, 255), midleft=(side.x + 50, side.y + 76), shadow=False)
            ui.text(surf, "WIN", 26, (200, 190, 255), midright=(side.right - 50, side.y + 76),
                    shadow=False)
            for i, (h, p) in enumerate(rows):
                y = side.y + 112 + i * 44
                if self.state != "pick" and h == self.hits:
                    pygame.draw.rect(surf, (40, 160, 80), (side.x + 24, y - 20, side.w - 48, 40),
                                     border_radius=8)
                ui.text(surf, str(h), 34, C.WHITE, midleft=(side.x + 60, y), shadow=False)
                ui.text(surf, ui.fmt(p * self.bet), 34, (120, 255, 150), midright=(side.right - 50, y),
                        shadow=False)
        else:
            ui.text(surf, "VIDEO KENO", 44, C.GOLD, center=(side.centerx, side.y + 60))
            lines = ["Pick 1 to 10 numbers.", "20 balls are drawn.",
                     "Match numbers to win!"]
            if self.power:
                lines += ["", "POWER KENO:", "If the LAST ball is", "one of yours, your",
                          "win pays 4 TIMES!"]
            for i, ln in enumerate(lines):
                ui.text(surf, ln, 34, C.WHITE, center=(side.centerx, side.y + 140 + i * 50))
        # ball display
        if self.state != "pick" or self.shown:
            cy = side.bottom - 110
            if last is not None:
                hit = last in self.picks
                from .. import gfx
                b = gfx.ball(76, (40, 190, 90) if hit else (40, 100, 220), band=(255, 255, 255))
                surf.blit(b, b.get_rect(center=(side.x + 110, cy)))
                ui.text(surf, str(last), 60, (20, 20, 50), center=(side.x + 110, cy), shadow=False)
            ui.text(surf, f"BALL {self.shown} OF 20", 34, C.WHITE, midleft=(side.x + 210, cy - 26))
            ui.text(surf, f"HITS {self.hits}", 44, (120, 255, 150), midleft=(side.x + 210, cy + 26))
        elif self.power and self.picks:
            ui.text(surf, "Last ball hit = 4X WIN!", 32, (255, 200, 80),
                    center=(side.centerx, side.bottom - 60))
