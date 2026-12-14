"""The casino floor: lifelike machines, the cashier's cage set into the back wall, and Doris."""
import math
import random

import pygame

from .. import art
from .. import cabinets
from .. import config as C
from .. import doris
from .. import gfx
from .. import ui

WALL_BOTTOM = 650
CAGE = pygame.Rect(1170, 250, 390, 400)   # the alcove in the back wall
CAGE_WINDOW_X = CAGE.centerx              # where Doris stands to do business
BOSS_ORIGIN = (CAGE.centerx - 150, CAGE.y + 17)   # where the cashier's picture sits
MACH_W, MACH_H, MACH_Y = 300, 564, 400


def _carpet(w, h):
    carpet = pygame.Surface((w, h)).convert()
    carpet.fill((105, 16, 34))
    step = 80
    for j, y in enumerate(range(0, h + step, step // 2)):
        for x in range(-step, w + step, step):
            cx = x + (step // 2 if j % 2 else 0)
            pts = [(cx, y - 22), (cx + 22, y), (cx, y + 22), (cx - 22, y)]
            pygame.draw.polygon(carpet, (150, 105, 34), pts)
            pygame.draw.polygon(carpet, (18, 88, 92), [(cx, y - 11), (cx + 11, y), (cx, y + 11),
                                                       (cx - 11, y)])
            pygame.draw.circle(carpet, (175, 140, 70), (cx + step // 2, y), 4)
    # light falls off toward the back of the room
    shade = gfx.grad((w, h), [(0, (0, 0, 0, 130)), (0.4, (0, 0, 0, 40)), (1, (0, 0, 0, 0))])
    carpet.blit(shade, (0, 0))
    return carpet


def floor_background(with_cage=False):
    surf = pygame.Surface((C.WIDTH, C.HEIGHT)).convert()
    surf.blit(ui.vgradient((C.WIDTH, WALL_BOTTOM), (70, 24, 84), (150, 62, 88)), (0, 0))
    # wall panels with soft pillars and warm sconce light
    for x in range(0, C.WIDTH, 200):
        pygame.draw.rect(surf, (200, 170, 190), (x + 97, 0, 6, WALL_BOTTOM))
        spot = gfx.glow_spot(90, (255, 200, 140), 70)
        surf.blit(spot, (x + 10, 200))
        pygame.draw.rect(surf, (230, 190, 90), (x + 88, 270, 24, 30), border_radius=6)
    surf.blit(_carpet(C.WIDTH, C.HEIGHT - WALL_BOTTOM), (0, WALL_BOTTOM))
    sh = pygame.Surface((C.WIDTH, 40), pygame.SRCALPHA)
    for i in range(40):
        pygame.draw.line(sh, (0, 0, 0, 120 - i * 3), (0, i), (C.WIDTH, i))
    surf.blit(sh, (0, WALL_BOTTOM))
    pygame.draw.rect(surf, (190, 150, 70), (0, WALL_BOTTOM - 6, C.WIDTH, 8))
    if with_cage:
        _draw_cage(surf, CAGE)
    return surf


def _draw_cage(surf, r):
    """A cashier's window built into the wall: recess, brass bars and a marble counter."""
    # recess with side walls in perspective
    d = 34
    back = r.inflate(-2 * d, -d).move(0, d // 2)
    gfx.draw_shadow(surf, r, 16, 18, 150, (0, 6))
    pygame.draw.rect(surf, (60, 20, 40), r, border_radius=10)
    pygame.draw.polygon(surf, (45, 14, 30), [r.topleft, back.topleft, back.bottomleft,
                                             r.bottomleft])
    pygame.draw.polygon(surf, (45, 14, 30), [r.topright, back.topright, back.bottomright,
                                             r.bottomright])
    pygame.draw.polygon(surf, (35, 10, 24), [r.topleft, r.topright, back.topright, back.topleft])
    surf.blit(gfx.wood(back.size, 4, (110, 58, 30)), back)
    # the cashier himself, reading the racing form
    from .. import people
    man = people.cashier_man(300, 250)
    surf.blit(man, (back.centerx - 150, back.y + 250 - 250))
    # brass bars over the window (upper part only, like a real cage)
    win = pygame.Rect(back.x, back.y, back.w, 250)
    for x in range(win.x + 16, win.right, 30):
        surf.blit(gfx.chrome((8, win.h), 4, base=(215, 175, 70)), (x - 4, win.y))
    surf.blit(gfx.chrome((win.w, 10), 4, horizontal=False, base=(215, 175, 70)), (win.x, win.y))
    # the teller gap in the bars
    gap = pygame.Rect(0, 0, 130, 80)
    gap.midbottom = (win.centerx, win.bottom)
    pygame.draw.rect(surf, (110, 58, 30), gap)
    pygame.draw.rect(surf, (200, 160, 60), gap, 5, border_radius=6)
    # marble counter
    counter = pygame.Rect(r.x - 10, win.bottom, r.w + 20, 42)
    surf.blit(gfx.round_grad(counter.size, [(0, (250, 246, 238)), (0.4, (225, 220, 214)),
                                            (1, (160, 150, 145))], 8), counter)
    front = pygame.Rect(r.x, counter.bottom, r.w, r.bottom - counter.bottom)
    surf.blit(gfx.wood(front.size, 4, (95, 45, 22)), front)
    for i in range(3):
        p = pygame.Rect(front.x + 18 + i * (front.w - 36) // 3, front.y + 14,
                        (front.w - 36) // 3 - 14, front.h - 28)
        pygame.draw.rect(surf, (75, 34, 16), p, 3, border_radius=6)
    pygame.draw.rect(surf, (200, 160, 60), r, 4, border_radius=10)


class DorisWalker:
    """Doris shuffles along the back wall now and then, sometimes stopping at the cashier."""
    SPEED = 42          # pixels per second: a slow amble
    HEIGHT = 270
    STEP = 4.0          # pixels walked per animation frame

    def __init__(self, look):
        self.look = look
        self.state = "away"
        self.timer = random.uniform(6, 12)   # first visit comes fairly soon
        self.x = -200.0
        self.dir = 1
        self.dist = 0.0
        self.plan = []
        self.ready = doris.warm_up(look, self.HEIGHT)
        self.drink = False
        self.smoke = []          # (x, y, age) puffs she leaves behind
        self.puff_t = 0.0

    def _new_trip(self):
        self.drink = random.random() < 0.35
        self.dir = random.choice((1, -1))
        self.x = -220.0 if self.dir > 0 else C.WIDTH + 220.0
        exit_x = C.WIDTH + 240.0 if self.dir > 0 else -240.0
        back_x = -240.0 if self.dir > 0 else C.WIDTH + 240.0
        plan = []
        if random.random() < 0.45:
            plan.append(("walk", float(CAGE_WINDOW_X)))
            plan.append(("cashier", random.uniform(6, 11)))
            plan.append(("walk", exit_x if random.random() < 0.5 else back_x))
        else:
            if random.random() < 0.35:   # a rest stop to catch her breath
                plan.append(("walk", random.uniform(250, C.WIDTH - 250)))
                plan.append(("rest", random.uniform(3, 6)))
            plan.append(("walk", exit_x))
        self.plan = plan
        self.state = "walk"

    def _facing(self):
        return 0 if self.at_cashier else self.dir

    def update(self, dt):
        # smoke she leaves behind drifts up and fades
        self.smoke = [(x + 4 * dt, y - 14 * dt, a + dt) for x, y, a in self.smoke if a < 4.0]
        if self.state != "away":
            self.puff_t -= dt
            if self.puff_t <= 0:
                self.puff_t = random.uniform(0.35, 0.7)
                ox, oy = doris.cigarette_tip(self.HEIGHT, self._facing())
                self.smoke.append((self.x + ox, WALL_BOTTOM + 8 + oy, 0.0))
        if self.state == "away":
            self.timer -= dt
            if self.timer <= 0 and self.ready.is_set():
                self._new_trip()
            return
        if not self.plan:
            self.state = "away"
            self.timer = random.uniform(*C.DORIS_EVERY)
            return
        kind, val = self.plan[0]
        if kind == "walk":
            d = 1 if val > self.x else -1
            self.dir = d
            step = self.SPEED * dt
            if abs(val - self.x) <= step:
                self.x = val
                self.plan.pop(0)
            else:
                self.x += d * step
                self.dist += step
        else:
            if kind == "cashier":
                self.dir = 1 if CAGE_WINDOW_X >= self.x else -1
            self.plan[0] = (kind, val - dt)
            if val - dt <= 0:
                self.plan.pop(0)

    @property
    def at_cashier(self):
        return self.state != "away" and self.plan and self.plan[0][0] == "cashier"

    def draw(self, surf, t):
        for x, y, age in self.smoke:
            k = min(1.0, age / 4.0)
            r = int(4 + k * 16)
            a = int(150 * (1 - k) ** 0.8)
            p = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(p, (225, 225, 232, a), (r + 1, r + 1), r)
            surf.blit(p, (int(x) - r, int(y) - r))
        if self.state == "away":
            return
        moving = self.plan and self.plan[0][0] == "walk"
        facing = self._facing()
        if facing == 0:
            i = int(t * 3)
        else:
            i = int(self.dist / self.STEP) if moving else 0
        doris.draw(surf, self.look, int(self.x), WALL_BOTTOM + 8, self.HEIGHT, i, facing,
                   drink=self.drink)
        if self.at_cashier:
            b = pygame.Rect(0, 0, 86, 64)
            b.midbottom = (int(self.x) - 110, WALL_BOTTOM - self.HEIGHT + 40)
            ui.panel(surf, b, color=(255, 255, 255), border=(60, 60, 60), radius=24, alpha=240,
                     width=3)
            ui.text(surf, "$", 46, (30, 140, 60), center=b.center, shadow=False)


class Lobby(ui.Scene):
    title = "Casino Floor"

    def __init__(self, app):
        super().__init__(app)
        self.bg = floor_background(with_cage=True)
        self.sparkles = [(random.randrange(C.WIDTH), random.randrange(C.STATUS_H + 10, 380),
                          random.random() * 6) for _ in range(35)]
        gap = 50
        x0 = 50
        self.spots = []
        kinds = [("poker", "VIDEO POKER", (30, 90, 200)), ("keno", "VIDEO KENO", (130, 50, 190)),
                 ("slots", "SLOTS", (210, 40, 50))]
        for i, (kind, label, color) in enumerate(kinds):
            r = pygame.Rect(x0 + i * (MACH_W + gap), MACH_Y, MACH_W, MACH_H)
            self.spots.append((kind, label, color, r))
        self.cage_hit = CAGE.inflate(20, 0).union(pygame.Rect(CAGE.x, CAGE.y - 110, CAGE.w, 110))
        self.hover = None
        self.press = None
        self.cabs = {}
        self.doris = DorisWalker(C.DORIS_LOOK)
        self.buttons = [
            ui.Button((1210, 900, 330, 80), "FULL SCREEN", app.toggle_fullscreen,
                      color=(60, 90, 160), size=32),
        ]

    def _cab(self, kind, label, color):
        key = (C.CABINET_STYLE, kind)
        if key not in self.cabs:
            full = cabinets.cabinet(C.CABINET_STYLE, kind, label, color, 340, 640)
            sx, sy = MACH_W / 340, MACH_H / 640

            def sc(r):
                return pygame.Rect(int(r.x * sx), int(r.y * sy), int(r.w * sx), int(r.h * sy))

            cab = dict(full)
            cab["surf"] = pygame.transform.smoothscale(full["surf"], (MACH_W, MACH_H))
            cab["screen"] = sc(full["screen"])
            cab["deck"] = sc(full["deck"])
            self.cabs[key] = cab
        return self.cabs[key]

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
            if r.collidepoint(pos):
                return kind
        if self.cage_hit.collidepoint(pos):
            return "cashier"
        return None

    def update(self, dt):
        self.doris.update(dt)

    def draw(self, surf):
        t = self.app.time
        surf.blit(self.bg, (0, 0))
        for x, y, ph in self.sparkles:
            a = (math.sin(t + ph) + 1) / 2
            if a > 0.6:
                r = int(2 + 3 * (a - 0.6) / 0.4)
                pygame.draw.circle(surf, (255, 250, 210), (x, y), r)
        self.hover = self._spot_at(self.app.mouse)
        # the sign on the wall
        logo = ui.logo(230)
        if logo:
            surf.blit(logo, logo.get_rect(center=(570, 225)))
        else:
            ui.text(surf, "Ruthie's Casino", 74, C.GOLD, center=(570, 210), kind="serif",
                    outline=3, outline_color=(110, 30, 0))
        self._cashier_sign(surf, t)
        from .. import people
        tx, ty = people.cigar_tip(300, 250)
        people.smoke(surf, BOSS_ORIGIN[0] + tx, BOSS_ORIGIN[1] + ty, t)
        self.doris.draw(surf, t)
        for kind, label, color, r in self.spots:
            self._machine(surf, kind, label, color, r, t, self.hover == kind)
        ui.fit_text(surf, "Touch a game to play!", 38, C.WHITE,
                    pygame.Rect(CAGE.x - 40, 760, CAGE.w + 60, 60), outline=2,
                    outline_color=(70, 10, 30))
        ui.fit_text(surf, "Touch the window for credits", 28, (255, 225, 170),
                    pygame.Rect(CAGE.x - 40, 815, CAGE.w + 60, 50), outline=2,
                    outline_color=(70, 10, 30))
        self.draw_buttons(surf)

    def _cashier_sign(self, surf, t):
        sign = pygame.Rect(CAGE.x + 20, CAGE.y - 100, CAGE.w - 40, 84)
        hover = self.hover == "cashier"
        if hover:
            ui.glow(surf, CAGE.union(sign), (255, 240, 140), spread=22, radius=20, strength=150)
        surf.blit(gfx.round_grad(sign.size, [(0, (40, 150, 85)), (1, (10, 80, 40))], 16), sign)
        pygame.draw.rect(surf, C.GOLD, sign, 4, border_radius=16)
        ui.bulbs(surf, sign.inflate(-10, -10), t, spacing=26, r=4)
        ui.text(surf, "CASHIER", 50, C.GOLD, center=sign.center, outline=2,
                outline_color=(0, 60, 20))

    # ------------------------------------------------------------------
    def _machine(self, surf, kind, label, color, r, t, hover):
        cab = self._cab(kind, label, color)
        gfx.draw_shadow(surf, pygame.Rect(r.x - 6, r.bottom - 26, r.w + 12, 34), 16, 20, 170,
                        (0, 0), ellipse=True)
        if hover:
            ui.glow(surf, r, (255, 240, 140), spread=24, radius=30, strength=150)
        surf.blit(cab["surf"], r)
        scr = cab["screen"].move(r.topleft)
        pygame.draw.rect(surf, (20, 40, 70), scr, border_radius=8)
        if kind == "poker":
            self._screen_poker(surf, scr, t)
        elif kind == "keno":
            self._screen_keno(surf, scr, t)
        else:
            self._screen_slots(surf, scr, t)
        lit = int(t * 1.5 + r.x) % 4
        cabinets.draw_overlay(surf, cab, r.topleft, t, lit_index=lit)
        if cab.get("handle"):
            pull = max(0.0, math.sin(t * 0.65)) ** 12
            cabinets.draw_handle(surf, cab, r.topleft, t, pull)

    def _screen_poker(self, surf, s, t):
        style = self.app.bank.prefs.get("deck_style", 0)
        cards = [(10, "S"), (11, "S"), (12, "S"), (13, "S"), (14, "S")]
        cw = min(54, (s.w - 44) // 5)
        ch = int(cw * 1.45)
        x0 = s.centerx - (5 * cw + 4 * 6) // 2
        for i, c in enumerate(cards):
            img = art.card_face(c, style, cw, ch)
            surf.blit(img, (x0 + i * (cw + 6), s.y + 44))
        if int(t) % 2:
            ui.text(surf, "ROYAL FLUSH!", 26, C.GOLD, center=(s.centerx, s.y + 44 + ch + 34),
                    shadow=False)
        ui.text(surf, "WIN 4,000", 24, (120, 255, 140), center=(s.centerx, s.y + 44 + ch + 74),
                shadow=False)
        ui.text(surf, "JACKS OR BETTER", 17, (200, 220, 255), center=(s.centerx, s.y + 22),
                shadow=False)

    def _screen_keno(self, surf, s, t):
        cols, rows = 10, 8
        cw, ch = (s.w - 16) // cols, (s.h - 62) // rows
        lit = {3, 7, 12, 19, 24, 33, 38, 41, 46, 52, 57, 63, 66, 71, 75, 79}
        hit = {12, 33, 46, 66}
        blink = int(t * 1.25)
        for n in range(1, 81):
            i = n - 1
            cell = pygame.Rect(s.x + 8 + (i % cols) * cw, s.y + 8 + (i // cols) * ch, cw - 3, ch - 3)
            col = (60, 70, 110)
            if n in hit and blink % 2:
                col = (60, 220, 100)
            elif n in lit:
                col = (240, 200, 60)
            pygame.draw.rect(surf, col, cell, border_radius=4)
            f = ui.font(12).render(str(n), True, (255, 255, 255))
            surf.blit(f, f.get_rect(center=cell.center))
        for i, n in enumerate([12, 46, 33, 66]):
            c = (s.x + s.w // 2 + int((i - 1.5) * (s.w - 60) / 4), s.bottom - 27)
            pygame.draw.circle(surf, (255, 255, 255), c, 20)
            pygame.draw.circle(surf, (40, 110, 220), c, 20, 4)
            ui.text(surf, str(n), 18, (20, 20, 60), center=c, shadow=False)

    def _screen_slots(self, surf, s, t):
        pygame.draw.rect(surf, (255, 250, 235), s, border_radius=8)
        rw = (s.w - 40) // 3
        syms = ["seven", "seven", "seven"]
        if int(t / 2) % 4 == 3:
            syms = ["cherry", "bar3", "bell"]
        for i in range(3):
            reel = pygame.Rect(s.x + 10 + i * (rw + 10), s.y + 10, rw, s.h - 20)
            surf.blit(art.reel_bg(*reel.size), reel)
            img = art.symbol(syms[i], rw - 10)
            surf.blit(img, img.get_rect(center=reel.center))
        pygame.draw.line(surf, (230, 30, 40), (s.x + 4, s.centery), (s.right - 4, s.centery), 3)
