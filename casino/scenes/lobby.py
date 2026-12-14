"""The casino floor: big clickable machines and the cashier's cage."""
import math
import random

import pygame

from .. import art
from .. import config as C
from .. import ui


def floor_background():
    surf = pygame.Surface((C.WIDTH, C.HEIGHT)).convert()
    wall_bottom = 640
    surf.blit(ui.vgradient((C.WIDTH, wall_bottom), (120, 40, 140), (225, 95, 120)), (0, 0))
    # wall panels with soft pillars
    for x in range(0, C.WIDTH, 200):
        pygame.draw.rect(surf, (255, 255, 255), (x + 96, 0, 8, wall_bottom))
        p = pygame.Surface((8, wall_bottom), pygame.SRCALPHA)
        p.fill((255, 220, 150, 70))
        surf.blit(p, (x + 96, 0))
    # carpet
    carpet = pygame.Surface((C.WIDTH, C.HEIGHT - wall_bottom)).convert()
    carpet.fill((185, 35, 60))
    step = 80
    for j, y in enumerate(range(0, carpet.get_height() + step, step // 2)):
        for x in range(-step, C.WIDTH + step, step):
            cx = x + (step // 2 if j % 2 else 0)
            pts = [(cx, y - 22), (cx + 22, y), (cx, y + 22), (cx - 22, y)]
            pygame.draw.polygon(carpet, (235, 175, 50), pts)
            pygame.draw.polygon(carpet, (30, 150, 150), [(cx, y - 11), (cx + 11, y), (cx, y + 11),
                                                         (cx - 11, y)])
            pygame.draw.circle(carpet, (255, 230, 120), (cx + step // 2, y), 4)
    surf.blit(carpet, (0, wall_bottom))
    sh = pygame.Surface((C.WIDTH, 40), pygame.SRCALPHA)
    for i in range(40):
        pygame.draw.line(sh, (0, 0, 0, 120 - i * 3), (0, i), (C.WIDTH, i))
    surf.blit(sh, (0, wall_bottom))
    pygame.draw.rect(surf, (255, 215, 90), (0, wall_bottom - 6, C.WIDTH, 8))
    return surf


class Lobby(ui.Scene):
    title = "Casino Floor"

    def __init__(self, app):
        super().__init__(app)
        self.bg = floor_background()
        self.sparkles = [(random.randrange(C.WIDTH), random.randrange(C.STATUS_H + 10, 600),
                          random.random() * 6) for _ in range(70)]
        w, gap, top, h = 340, 36, 250, 570
        x0 = (C.WIDTH - (4 * w + 3 * gap)) // 2
        self.spots = []
        kinds = [("poker", "VIDEO POKER", (30, 90, 200)), ("keno", "VIDEO KENO", (130, 50, 190)),
                 ("slots", "SLOTS", (210, 40, 50)), ("cashier", "CASHIER", (20, 140, 80))]
        for i, (kind, label, color) in enumerate(kinds):
            r = pygame.Rect(x0 + i * (w + gap), top, w, h)
            self.spots.append((kind, label, color, r))
        self.hover = None
        self.press = None
        self.buttons = [
            ui.Button((C.WIDTH - 560, 915, 260, 70), "FULL SCREEN", app.toggle_fullscreen,
                      color=(60, 90, 160), size=30),
            ui.Button((C.WIDTH - 280, 915, 240, 70), "EXIT", app.quit, color=(170, 40, 50),
                      size=34),
        ]

    def handle(self, ev):
        if super().handle(ev):
            return True
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.press = self._spot_at(ev.pos)
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            k = self._spot_at(ev.pos)
            if k and k == self.press:
                self.app.sounds.play("bet")
                self.app.go(k)
            self.press = None
        return False

    def _spot_at(self, pos):
        for kind, _, _, r in self.spots:
            if r.inflate(0, 80).move(0, 40).collidepoint(pos):
                return kind
        return None

    def draw(self, surf):
        t = self.app.time
        surf.blit(self.bg, (0, 0))
        for x, y, ph in self.sparkles:
            a = (math.sin(t * 2 + ph) + 1) / 2
            if a > 0.6:
                r = int(2 + 3 * (a - 0.6) / 0.4)
                pygame.draw.circle(surf, (255, 250, 210), (x, y), r)
        # title marquee
        mr = pygame.Rect(330, 112, 940, 112)
        ui.panel(surf, mr, color=(90, 10, 40), border=C.GOLD, radius=22, alpha=255, width=5)
        ui.bulbs(surf, mr.inflate(-14, -14), t, spacing=30, r=5)
        ui.text(surf, "Ruthie's Casino", 74, C.GOLD, center=mr.center, kind="serif",
                outline=3, outline_color=(110, 30, 0))
        self.hover = self._spot_at(self.app.mouse)
        for kind, label, color, r in self.spots:
            self._cabinet(surf, kind, label, color, r, t, self.hover == kind)
        ui.text(surf, "Touch a game to play!", 40, C.WHITE, midleft=(50, 950), outline=2,
                outline_color=(90, 10, 40))
        self.draw_buttons(surf)

    # ------------------------------------------------------------------
    def _cabinet(self, surf, kind, label, color, r, t, hover):
        lift = -8 if hover else 0
        r = r.move(0, lift)
        if hover:
            ui.glow(surf, r, (255, 240, 140), spread=26, radius=30, strength=170)
        # floor shadow
        sh = pygame.Surface((r.w + 40, 40), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 110), sh.get_rect())
        surf.blit(sh, (r.x - 20, r.bottom - 18 - lift))
        if kind == "cashier":
            self._cage(surf, r, t, hover)
        else:
            body = ui.rounded_gradient(r.size, ui.lighten(color, 70), ui.darken(color, 30), 26)
            surf.blit(body, r)
            pygame.draw.rect(surf, C.GOLD, r, 5, border_radius=26)
            # marquee top
            top = pygame.Rect(r.x + 18, r.y + 16, r.w - 36, 88)
            ui.panel(surf, top, color=(255, 245, 210), border=C.GOLD_DARK, radius=16, alpha=255)
            ui.bulbs(surf, top.inflate(-8, -8), t + r.x, spacing=26, r=4,
                     color_on=(255, 90, 90), color_off=(150, 60, 60))
            ui.fit_text(surf, label, 42, color, top.inflate(-30, 0), outline=2,
                        outline_color=(255, 255, 255))
            screen = pygame.Rect(r.x + 26, r.y + 122, r.w - 52, 270)
            pygame.draw.rect(surf, (10, 10, 30), screen.inflate(12, 12), border_radius=14)
            pygame.draw.rect(surf, (20, 40, 70), screen, border_radius=10)
            if kind == "poker":
                self._screen_poker(surf, screen, t)
            elif kind == "keno":
                self._screen_keno(surf, screen, t)
            else:
                self._screen_slots(surf, screen, t, r)
            # button deck
            deck = pygame.Rect(r.x + 18, screen.bottom + 26, r.w - 36, 70)
            pygame.draw.rect(surf, ui.darken(color, 50), deck, border_radius=12)
            cols = [(255, 220, 60), (255, 90, 90), (90, 220, 120), (90, 170, 255)]
            for i in range(4):
                b = pygame.Rect(deck.x + 14 + i * (deck.w - 28) // 4, deck.y + 16,
                                (deck.w - 28) // 4 - 12, 38)
                lit = int(t * 3 + i) % 4 == 0
                pygame.draw.rect(surf, ui.lighten(cols[i], 40) if lit else cols[i], b,
                                 border_radius=8)
            # base
            base = pygame.Rect(r.x + 10, deck.bottom + 16, r.w - 20, r.bottom - deck.bottom - 26)
            pygame.draw.rect(surf, ui.darken(color, 60), base, border_radius=14)
            ui.text(surf, "PLAY", 38, (255, 240, 200), center=base.center, outline=2,
                    outline_color=ui.darken(color, 90))
        plate = pygame.Rect(r.x + 20, r.bottom + 14, r.w - 40, 60)
        ui.panel(surf, plate, color=(40, 10, 50), border=C.GOLD, radius=14, alpha=245)
        ui.fit_text(surf, label, 38, C.GOLD if not hover else (255, 255, 255), plate)

    def _screen_poker(self, surf, s, t):
        style = self.app.bank.prefs.get("deck_style", 0)
        cards = [(10, "S"), (11, "S"), (12, "S"), (13, "S"), (14, "S")]
        cw, ch = 54, 78
        x0 = s.centerx - (5 * cw + 4 * 6) // 2
        for i, c in enumerate(cards):
            img = art.card_face(c, style, cw, ch)
            surf.blit(img, (x0 + i * (cw + 6), s.y + 50))
        if int(t * 2) % 2:
            ui.text(surf, "ROYAL FLUSH!", 30, C.GOLD, center=(s.centerx, s.y + 175), shadow=False)
        ui.text(surf, "WIN 4,000", 26, (120, 255, 140), center=(s.centerx, s.y + 220),
                shadow=False)
        ui.text(surf, "JACKS OR BETTER", 18, (200, 220, 255), center=(s.centerx, s.y + 22),
                shadow=False)

    def _screen_keno(self, surf, s, t):
        cols, rows = 10, 8
        cw, ch = (s.w - 20) // cols, (s.h - 70) // rows
        lit = {3, 7, 12, 19, 24, 33, 38, 41, 46, 52, 57, 63, 66, 71, 75, 79}
        hit = {12, 33, 46, 66}
        blink = int(t * 2.5)
        for n in range(1, 81):
            i = n - 1
            cell = pygame.Rect(s.x + 10 + (i % cols) * cw, s.y + 10 + (i // cols) * ch, cw - 3, ch - 3)
            col = (60, 70, 110)
            if n in hit and blink % 2:
                col = (60, 220, 100)
            elif n in lit:
                col = (240, 200, 60)
            pygame.draw.rect(surf, col, cell, border_radius=4)
            f = ui.font(13).render(str(n), True, (255, 255, 255))
            surf.blit(f, f.get_rect(center=cell.center))
        for i, n in enumerate([12, 46, 33, 66]):
            c = (s.x + 60 + i * 70, s.bottom - 30)
            pygame.draw.circle(surf, (255, 255, 255), c, 24)
            pygame.draw.circle(surf, (40, 110, 220), c, 24, 5)
            ui.text(surf, str(n), 20, (20, 20, 60), center=c, shadow=False)

    def _screen_slots(self, surf, s, t, r):
        pygame.draw.rect(surf, (255, 250, 235), s, border_radius=10)
        rw = (s.w - 40) // 3
        syms = ["seven", "seven", "seven"]
        if int(t) % 4 == 3:
            syms = ["cherry", "bar3", "bell"]
        for i in range(3):
            reel = pygame.Rect(s.x + 10 + i * (rw + 10), s.y + 10, rw, s.h - 20)
            surf.blit(art.reel_bg(*reel.size), reel)
            img = art.symbol(syms[i], rw - 10)
            surf.blit(img, img.get_rect(center=reel.center))
        pygame.draw.line(surf, (230, 30, 40), (s.x + 4, s.centery), (s.right - 4, s.centery), 3)
        # handle
        kx = r.right + 6
        top = r.y + 150 + int(30 * max(0, math.sin(t * 1.3)) ** 8)
        pygame.draw.rect(surf, (170, 170, 180), (kx, r.y + 150, 14, 200), border_radius=6)
        pygame.draw.line(surf, (200, 200, 210), (kx + 7, r.y + 320), (kx + 7, top), 10)
        pygame.draw.circle(surf, (230, 30, 40), (kx + 7, top), 22)
        pygame.draw.circle(surf, (255, 140, 140), (kx + 1, top - 6), 7)

    def _cage(self, surf, r, t, hover):
        # booth
        body = ui.rounded_gradient(r.size, (250, 230, 190), (200, 160, 100), 20)
        surf.blit(body, r)
        pygame.draw.rect(surf, C.GOLD_DARK, r, 5, border_radius=20)
        sign = pygame.Rect(r.x + 20, r.y + 16, r.w - 40, 88)
        ui.panel(surf, sign, color=(20, 110, 60), border=C.GOLD, radius=14, alpha=255)
        ui.bulbs(surf, sign.inflate(-8, -8), t, spacing=26, r=4)
        ui.text(surf, "CASHIER", 46, C.GOLD, center=sign.center, outline=2,
                outline_color=(0, 60, 20))
        win = pygame.Rect(r.x + 30, r.y + 124, r.w - 60, 280)
        pygame.draw.rect(surf, (255, 248, 220), win, border_radius=10)
        # friendly cashier: stacks of chips and money behind the bars
        colors = [(220, 40, 50), (40, 100, 220), (30, 160, 80), (30, 30, 30), (240, 200, 60)]
        for i, col in enumerate(colors):
            cx = win.x + 40 + i * (win.w - 80) // 4
            for k in range(5 + (i * 3) % 4):
                y = win.bottom - 30 - k * 12
                pygame.draw.ellipse(surf, ui.darken(col, 40), (cx - 24, y + 4, 48, 16))
                pygame.draw.ellipse(surf, col, (cx - 24, y, 48, 16))
                pygame.draw.ellipse(surf, (255, 255, 255), (cx - 12, y + 4, 24, 8), 2)
        ui.text(surf, "$", 120, (40, 160, 70), center=(win.centerx, win.y + 90), outline=3,
                outline_color=(255, 255, 255))
        for x in range(win.x + 14, win.right, 28):
            pygame.draw.line(surf, (200, 160, 40), (x, win.y), (x, win.bottom), 5)
        pygame.draw.rect(surf, (200, 160, 40), win, 6, border_radius=10)
        counter = pygame.Rect(r.x + 10, win.bottom + 10, r.w - 20, 50)
        pygame.draw.rect(surf, (130, 70, 30), counter, border_radius=10)
        pygame.draw.rect(surf, (90, 45, 15), counter, 3, border_radius=10)
        lower = pygame.Rect(r.x + 10, counter.bottom + 10, r.w - 20, r.bottom - counter.bottom - 20)
        pygame.draw.rect(surf, (160, 95, 45), lower, border_radius=12)
        ui.text(surf, "GET CREDITS", 30, (255, 240, 200), center=lower.center, outline=2,
                outline_color=(90, 45, 15))
