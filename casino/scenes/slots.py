"""Old-school slot machines: pick a machine, pull the handle."""
import math

import pygame

from .. import art
from .. import config as C
from .. import ui
from ..games import slots_logic as SL

CELL = 124
REEL_W = 240
REEL_GAP = 22
REELS_X = 400
REELS_Y = 438
WINDOW_H = CELL * 3
SPIN_SPEED = 26.0          # symbols per second
STOP_TIMES = [1.0, 1.45, 1.9]
STOP_DUR = 0.45

THEMES = {
    "sevens": {"body": (200, 30, 45), "trim": (255, 210, 60), "bg": ((210, 60, 70), (90, 10, 30))},
    "doubler": {"body": (110, 40, 170), "trim": (255, 210, 60), "bg": ((150, 80, 210), (40, 10, 80))},
    "fruit": {"body": (20, 140, 80), "trim": (255, 210, 60), "bg": ((60, 190, 120), (10, 70, 40))},
}
LINE_COLORS = [(255, 40, 40), (40, 120, 255), (255, 160, 0), (30, 180, 60), (200, 40, 200)]


def ease_out_back(t):
    c1 = 1.3
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


class Reel:
    def __init__(self, strip):
        self.strip = strip
        self.pos = 0.0
        self.state = "stopped"
        self.target = 0

    def start(self):
        self.state = "spin"

    def begin_stop(self, target):
        n = len(self.strip)
        end = target
        while end > self.pos - 5:
            end -= n
        self.start_pos = self.pos
        self.end_pos = end
        self.target = target
        self.t = 0
        self.state = "stopping"

    def update(self, dt):
        if self.state == "spin":
            self.pos -= SPIN_SPEED * dt
        elif self.state == "stopping":
            self.t += dt / STOP_DUR
            if self.t >= 1:
                self.pos = float(self.target)
                self.state = "stopped"
                return True
            k = ease_out_back(min(1, self.t))
            self.pos = self.start_pos + (self.end_pos - self.start_pos) * k
        return False


class SlotsScene(ui.Scene):
    title = "Slots"

    def __init__(self, app):
        super().__init__(app)
        self.mode = "menu"
        self.machine = None
        self.coins = 1
        self.win = 0
        self.win_lines = []
        self.spinning = False
        self.message = ""
        self.lever_t = 1.0
        self.flash_t = 0
        self.menu_rects = []
        for i in range(3):
            self.menu_rects.append(pygame.Rect(70 + i * 500, 210, 460, 620))
        y, h = 880, 105
        self.b_machines = ui.Button((40, y, 250, h), "MACHINES", self.to_menu,
                                    color=(150, 40, 160), size=34)
        self.b_betone = ui.Button((310, y, 250, h), "BET ONE", self.bet_one, color=(200, 60, 40),
                                  size=38, sound="bet")
        self.b_betmax = ui.Button((580, y, 250, h), "BET MAX", self.bet_max, color=(200, 60, 40),
                                  size=38, sound="bet", sub="AND SPIN")
        self.b_spin = ui.Button((860, y, 700, h), "SPIN", self.spin, color=(25, 150, 75),
                                size=60, sound=None)
        self.b_spin.lit = True
        self.b_menu_back = ui.Button((C.WIDTH - 420, 880, 380, 95), "BACK TO FLOOR",
                                     lambda: app.go("lobby"), color=(150, 40, 160), size=36)
        self._sync()

    # ------------------------------------------------------------------ state
    def _sync(self):
        if self.mode == "menu":
            self.buttons = [self.b_menu_back]
            return
        self.buttons = [self.b_machines, self.b_betone, self.b_betmax, self.b_spin]
        for b in (self.b_machines, self.b_betone, self.b_betmax, self.b_spin):
            b.enabled = not self.spinning

    def busy(self):
        return self.spinning

    def to_menu(self):
        self.mode = "menu"
        self.title = "Slots"
        self._sync()

    def start(self, machine):
        self.machine = machine
        self.title = machine.name
        self.mode = "play"
        self.coins = machine.max_coins if machine.max_coins <= 3 else 1
        self.reels = [Reel(s) for s in machine.strips]
        for i, r in enumerate(self.reels):
            r.pos = float((i * 5) % len(r.strip))
        self.win = 0
        self.win_lines = []
        self.message = "Press SPIN or pull the handle!"
        self._sync()

    def bet_one(self):
        self.coins = self.coins % self.machine.max_coins + 1
        self.win_lines = []

    def bet_max(self):
        self.coins = self.machine.max_coins
        self.spin()

    def spin(self):
        if self.spinning:
            return
        bet = self.machine.bet_for(self.coins)
        if not self.app.bank.bet(bet):
            self.app.need_credits()
            return
        self.app.status.shown = self.app.bank.credits
        self.stops, self.pending_win, self.pending_lines = self.machine.spin(self.coins,
                                                                             C.LUCK["slots"])
        for r in self.reels:
            r.start()
        self.spin_t = 0
        self.spinning = True
        self.lever_t = 0
        self.win = 0
        self.win_lines = []
        self.message = "Good luck!"
        self.app.sounds.play("lever")
        self.app.sounds.play("spin")
        self._sync()

    def _finish(self):
        self.spinning = False
        self.win = self.pending_win
        self.win_lines = self.pending_lines
        self.flash_t = 0
        if self.win:
            bet = self.machine.bet_for(self.coins)
            big = self.win >= 40 * bet
            jackpot = any(w >= 500 * self.coins for _, w in self.win_lines)
            self.app.bank.win(self.win, self.machine.name, jackpot=jackpot)
            self.message = f"WINNER!  You win {ui.fmt(self.win)}!"
            self.app.sounds.play("bigwin" if big else "win")
            if big:
                self.app.toast.show(f"BIG WIN!  {ui.fmt(self.win)}", 3.0)
        else:
            self.message = "Spin again!"
        self._sync()

    # ------------------------------------------------------------------ events
    def handle(self, ev):
        if super().handle(ev):
            return True
        if self.mode == "menu":
            if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                for m, r in zip(SL.MACHINES, self.menu_rects):
                    if r.collidepoint(ev.pos):
                        self.app.sounds.play("bet")
                        self.start(m)
                        return True
            return False
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self._lever_rect().collidepoint(ev.pos):
            self.spin()
            return True
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.spin()
        return False

    def update(self, dt):
        self.lever_t = min(1.0, self.lever_t + dt * 2.2)
        self.flash_t += dt
        if self.mode != "play" or not self.spinning:
            return
        self.spin_t += dt
        for i, r in enumerate(self.reels):
            if r.state == "spin" and self.spin_t >= STOP_TIMES[i]:
                r.begin_stop(self.stops[i])
            if r.update(dt):
                self.app.sounds.play("reel")
        if all(r.state == "stopped" for r in self.reels):
            self._finish()

    # ------------------------------------------------------------------ drawing
    def draw(self, surf):
        if self.mode == "menu":
            self._draw_menu(surf)
        else:
            self._draw_play(surf)
        self.draw_buttons(surf)

    def _bg(self, key):
        name = "_bg_" + key
        if not hasattr(self, name):
            top, bot = THEMES[key]["bg"] if key in THEMES else ((230, 120, 60), (110, 20, 40))
            setattr(self, name, ui.vgradient((C.WIDTH, C.HEIGHT), top, bot))
        return getattr(self, name)

    def _draw_menu(self, surf):
        surf.blit(self._bg("menu"), (0, 0))
        ui.text(surf, "Choose a Slot Machine", 56, C.GOLD, center=(C.WIDTH // 2, 150), outline=2,
                outline_color=(80, 20, 0))
        t = self.app.time
        for m, r in zip(SL.MACHINES, self.menu_rects):
            hover = r.collidepoint(self.app.mouse)
            th = THEMES[m.key]
            rr = r.move(0, -8 if hover else 0)
            if hover:
                ui.glow(surf, rr, (255, 240, 140), spread=24, radius=30, strength=170)
            surf.blit(ui.rounded_gradient(rr.size, ui.lighten(th["body"], 60),
                                          ui.darken(th["body"], 30), 28), rr)
            pygame.draw.rect(surf, th["trim"], rr, 6, border_radius=28)
            top = pygame.Rect(rr.x + 20, rr.y + 20, rr.w - 40, 100)
            ui.panel(surf, top, color=(255, 245, 215), border=C.GOLD_DARK, radius=16, alpha=255)
            ui.bulbs(surf, top.inflate(-8, -8), t + rr.x, spacing=26, r=4, color_on=(255, 90, 90),
                     color_off=(150, 60, 60))
            ui.fit_text(surf, m.name, 46, th["body"], top.inflate(-30, 0), outline=2,
                        outline_color=(255, 255, 255))
            win = pygame.Rect(rr.x + 30, rr.y + 150, rr.w - 60, 200)
            pygame.draw.rect(surf, (20, 20, 30), win.inflate(14, 14), border_radius=12)
            sample = {"sevens": ["seven", "seven", "seven"], "doubler": ["wild", "seven", "wild"],
                      "fruit": ["cherry", "melon", "bell"]}[m.key]
            rw = (win.w - 20) // 3
            for i, s in enumerate(sample):
                reel = pygame.Rect(win.x + i * (rw + 10), win.y, rw, win.h)
                surf.blit(art.reel_bg(*reel.size), reel)
                img = art.symbol(s, rw - 14)
                surf.blit(img, img.get_rect(center=reel.center))
            pygame.draw.line(surf, (230, 30, 40), (win.x, win.centery), (win.right, win.centery), 3)
            blurb = pygame.Rect(rr.x + 20, rr.y + 380, rr.w - 40, 110)
            words = m.blurb.split()
            lines, cur = [], ""
            for w in words:
                trial = (cur + " " + w).strip()
                if ui.font(32).size(trial)[0] > blurb.w - 20:
                    lines.append(cur)
                    cur = w
                else:
                    cur = trial
            lines.append(cur)
            for i, ln in enumerate(lines[:3]):
                ui.text(surf, ln, 32, C.WHITE, center=(blurb.centerx, blurb.y + 20 + i * 42))
            play = pygame.Rect(rr.x + 60, rr.bottom - 110, rr.w - 120, 80)
            surf.blit(ui.rounded_gradient(play.size, (110, 240, 140), (20, 130, 60), 18), play)
            pygame.draw.rect(surf, C.WHITE, play, 3, border_radius=18)
            ui.text(surf, "PLAY", 46, C.WHITE, center=play.center)

    def _lever_rect(self):
        return pygame.Rect(REELS_X + 3 * REEL_W + 2 * REEL_GAP + 60, 300, 120, 520)

    def _draw_play(self, surf):
        m = self.machine
        th = THEMES[m.key]
        surf.blit(self._bg(m.key), (0, 0))
        # cabinet
        cab = pygame.Rect(REELS_X - 50, 100, 3 * REEL_W + 2 * REEL_GAP + 100, 770)
        surf.blit(ui.rounded_gradient(cab.size, ui.lighten(th["body"], 50), ui.darken(th["body"], 40),
                                      30), cab)
        pygame.draw.rect(surf, th["trim"], cab, 6, border_radius=30)
        self._draw_paytable(surf, pygame.Rect(cab.x + 24, cab.y + 20, cab.w - 48, 300))
        # reel window
        win = pygame.Rect(REELS_X - 14, REELS_Y - 14, 3 * REEL_W + 2 * REEL_GAP + 28, WINDOW_H + 28)
        pygame.draw.rect(surf, (20, 15, 25), win, border_radius=16)
        pygame.draw.rect(surf, th["trim"], win, 5, border_radius=16)
        clip = surf.get_clip()
        for i, reel in enumerate(self.reels):
            rx = REELS_X + i * (REEL_W + REEL_GAP)
            rr = pygame.Rect(rx, REELS_Y, REEL_W, WINDOW_H)
            surf.blit(art.reel_bg(REEL_W, WINDOW_H), rr)
            surf.set_clip(rr)
            n = len(reel.strip)
            base = math.floor(reel.pos)
            frac = reel.pos - base
            for k in range(-2, 3):
                idx = (base + k) % n
                y = rr.y + CELL * 1.5 + (k - frac) * CELL - CELL / 2
                sym = reel.strip[idx]
                img = art.symbol(sym, CELL - 14)
                surf.blit(img, img.get_rect(center=(rr.centerx, int(y + CELL / 2))))
            surf.set_clip(clip)
            # glassy shade
            shade = pygame.Surface((REEL_W, WINDOW_H), pygame.SRCALPHA)
            for yy in range(0, 60):
                a = int(110 * (1 - yy / 60))
                pygame.draw.line(shade, (0, 0, 0, a), (0, yy), (REEL_W, yy))
                pygame.draw.line(shade, (0, 0, 0, a), (0, WINDOW_H - 1 - yy), (REEL_W, WINDOW_H - 1 - yy))
            surf.blit(shade, rr)
        self._draw_lines(surf)
        self._draw_lever(surf)
        # meters
        left = pygame.Rect(30, 300, 290, 440)
        ui.panel(surf, left, color=(10, 5, 30), border=C.GOLD, radius=16, alpha=235)
        bet = m.bet_for(self.coins)
        items = [("BET", ui.fmt(bet), C.WHITE)]
        if len(m.lines) > 1:
            items.append(("LINES", str(len(m.lines)), C.WHITE))
            items.append((m.coin_label, str(self.coins), C.WHITE))
        else:
            items.append(("COINS", f"{self.coins} of {m.max_coins}", C.WHITE))
        for i, (k, v, col) in enumerate(items):
            y = left.y + 60 + i * 130
            ui.text(surf, k, 32, (255, 230, 150), center=(left.centerx, y), shadow=False)
            ui.fit_text(surf, v, 56, col, pygame.Rect(left.x + 10, y + 20, left.w - 20, 64),
                        shadow=False)
        right = pygame.Rect(1370, 300, 200, 300)
        ui.panel(surf, right, color=(10, 5, 30), border=C.GOLD, radius=16, alpha=235)
        ui.text(surf, "WIN", 36, (255, 230, 150), center=(right.centerx, right.y + 60), shadow=False)
        wcol = (120, 255, 140) if self.win else (200, 200, 220)
        ui.fit_text(surf, ui.fmt(self.win), 64, wcol,
                    pygame.Rect(right.x + 8, right.y + 110, right.w - 16, 90), shadow=False)
        msg = pygame.Rect(1370, 620, 200, 220)
        ui.panel(surf, msg, color=(10, 5, 30), border=C.GOLD, radius=16, alpha=200)
        ui.wrap_text(surf, self.message, 30, C.WHITE, msg.inflate(-10, -10))

    def _draw_lines(self, surf):
        m = self.machine
        cx = [REELS_X + i * (REEL_W + REEL_GAP) + REEL_W // 2 for i in range(3)]
        ry = [REELS_Y + CELL // 2 + r * CELL for r in range(3)]
        if len(m.lines) == 1:
            col = (255, 40, 40)
            pygame.draw.line(surf, col, (REELS_X - 14, ry[1]), (REELS_X + 3 * REEL_W + 2 * REEL_GAP + 14,
                                                                ry[1]), 4)
        show = []
        if not self.spinning and self.win_lines:
            # cycle through winning lines
            idx = int(self.flash_t * 1.2) % len(self.win_lines)
            show = [self.win_lines[idx][0]] if len(self.win_lines) > 1 else [self.win_lines[0][0]]
            if int(self.flash_t * 4) % 2 == 0:
                for li in show:
                    rows = m.lines[li]
                    for i in range(3):
                        r = pygame.Rect(0, 0, REEL_W - 16, CELL - 8)
                        r.center = (cx[i], ry[rows[i]])
                        pygame.draw.rect(surf, (255, 230, 60), r, 6, border_radius=14)
        if len(m.lines) > 1:
            for li, rows in enumerate(m.lines):
                if show and li not in show:
                    continue
                col = LINE_COLORS[li]
                pts = [(REELS_X - 14, ry[rows[0]])] + [(cx[i], ry[rows[i]]) for i in range(3)] + \
                      [(REELS_X + 3 * REEL_W + 2 * REEL_GAP + 14, ry[rows[2]])]
                pygame.draw.lines(surf, col, False, pts, 5 if show else 3)
                tag = pygame.Rect(0, 0, 34, 34)
                tag.center = (REELS_X - 32, ry[rows[0]] + (li - 2) * 9 if li >= 3 else ry[rows[0]])
                pygame.draw.circle(surf, col, tag.center, 17)
                ui.text(surf, str(li + 1), 22, C.WHITE, center=tag.center, shadow=False)

    def _draw_lever(self, surf):
        lr = self._lever_rect()
        base = pygame.Rect(lr.x, lr.y + 300, 60, 140)
        pygame.draw.rect(surf, (150, 150, 160), base, border_radius=14)
        pygame.draw.rect(surf, (90, 90, 100), base, 4, border_radius=14)
        # lever goes down then comes back up
        t = self.lever_t
        pull = math.sin(min(1, t) * math.pi) if t < 1 else 0
        pivot = (base.centerx, base.y + 40)
        top_y = lr.y + 40 + int(pull * 380)
        knob = (pivot[0] + 30, top_y)
        pygame.draw.line(surf, (210, 210, 220), pivot, knob, 14)
        pygame.draw.line(surf, (255, 255, 255), (pivot[0] - 3, pivot[1]), (knob[0] - 3, knob[1]), 4)
        pygame.draw.circle(surf, (150, 10, 20), knob, 40)
        pygame.draw.circle(surf, (230, 30, 40), knob, 36)
        pygame.draw.circle(surf, (255, 150, 150), (knob[0] - 12, knob[1] - 12), 11)
        if not self.spinning and pull == 0:
            ui.text(surf, "PULL!", 30, C.GOLD, center=(knob[0], knob[1] - 62), outline=2,
                    outline_color=(80, 20, 0))

    def _draw_paytable(self, surf, box):
        m = self.machine
        ui.panel(surf, box, color=(15, 10, 40), border=C.GOLD, radius=16, alpha=245)
        rows = m.pay_rows()
        half = (len(rows) + 1) // 2
        rh = (box.h - 16) // half
        sz = min(52, rh - 6)
        coins = self.coins
        for i, (syms, label, pays) in enumerate(rows):
            col, row = divmod(i, half)
            x = box.x + 18 + col * (box.w // 2)
            y = box.y + 8 + row * rh
            for k, s in enumerate(syms):
                img = art.symbol(s, sz)
                surf.blit(img, (x + k * (sz + 2), y + (rh - sz) // 2))
            if label:
                ui.text(surf, label, 20, (255, 230, 150), midleft=(x + len(syms) * (sz + 2) + 6,
                                                                   y + rh // 2), shadow=False)
            pay = pays[min(coins, len(pays)) - 1]
            ui.text(surf, ui.fmt(pay), 32, (120, 255, 150),
                    midright=(x + box.w // 2 - 40, y + rh // 2), shadow=False)
