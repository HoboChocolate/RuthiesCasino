"""The casino floor: lifelike machines, the cashier's cage set into the back wall, and Doris."""
import math
import random

import pygame

from .. import art
from .. import cabinets
from .. import config as C
from .. import decor
from .. import doris
from .. import gfx
from .. import paint
from .. import people
from .. import ui

WALL_BOTTOM = 650
CAGE = pygame.Rect(1170, 250, 390, 400)   # the alcove in the back wall
CAGE_WINDOW_X = CAGE.centerx              # where Doris stands to do business
BOSS_SCALE = 0.72                         # Louie, a bit smaller than life
BOSS_W, BOSS_H = int(300 * BOSS_SCALE), int(250 * BOSS_SCALE)
BOSS_ORIGIN = (CAGE.centerx - BOSS_W // 2, CAGE.y + 17 + 250 - BOSS_H)
FAN_CENTER = (CAGE.centerx, CAGE.y + 56)
FAN_AREA = pygame.Rect(CAGE.centerx - 84, CAGE.y + 26, 215, 160)   # and Louie's cigar smoke
CASHIER_SIGN = pygame.Rect(CAGE.x + 20, CAGE.y - 100, CAGE.w - 40, 84)
DOOR = pygame.Rect(30, 330, 150, 320)     # the Bingo Hall door on the left wall
DOOR_SIGN = pygame.Rect(12, 236, 186, 80)
MACH_W, MACH_H, MACH_Y = 290, 545, 410
MACH_X0, MACH_GAP = 212, 20
ASHTRAY = (104, 926)                      # where its foot stands, beside the machines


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
    surf.blit(decor.baseboard(C.WIDTH), (0, WALL_BOTTOM - decor.BASEBOARD_H))
    if with_cage:
        _draw_cage(surf, CAGE)
        _draw_door_frame(surf)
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
    surf.blit(pygame.transform.smoothscale(man, (BOSS_W, BOSS_H)), BOSS_ORIGIN)
    # the fan's downrod hangs from the ceiling of the cage
    pygame.draw.rect(surf, (60, 40, 30), (FAN_CENTER[0] - 3, back.y, 6, FAN_CENTER[1] - back.y))


_cage_front = None


def cage_front():
    """(picture, position) of the bars, counter and trim, drawn over Louie, his smoke and the fan."""
    global _cage_front
    if _cage_front is None:
        surf = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
        _draw_cage_front(surf, CAGE)
        r = surf.get_bounding_rect()
        _cage_front = (surf.subsurface(r).copy(), r.topleft)
    return _cage_front


_eye_patches = {}


def louie_eyes(look):
    """(picture, position) of Louie's brows and eyes for one look, cut from his drawing."""
    if look not in _eye_patches:
        from .. import people
        man = pygame.transform.smoothscale(people.cashier_man(300, 250, eyes=look),
                                           (BOSS_W, BOSS_H))
        bx, by, bw, bh = people.EYE_BOX
        r = pygame.Rect(int(bx * BOSS_SCALE), int(by * BOSS_SCALE),
                        int(bw * BOSS_SCALE) + 2, int(bh * BOSS_SCALE) + 2)
        _eye_patches[look] = (man.subsurface(r).copy(),
                              (BOSS_ORIGIN[0] + r.x, BOSS_ORIGIN[1] + r.y))
    return _eye_patches[look]


def _draw_cage_front(surf, r):
    d = 34
    back = r.inflate(-2 * d, -d).move(0, d // 2)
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


def draw_fan(surf, t):
    """A little ceiling fan turning lazily at the top of the cage."""
    cx, cy = FAN_CENTER
    ang = t * 2 * math.pi * 0.55
    blades = []
    for i in range(4):
        a = ang + i * math.pi / 2
        blades.append((math.sin(a), a))
    blades.sort()
    R = 74

    def blade(a):
        tip = (cx + R * math.cos(a), cy + R * 0.26 * math.sin(a))
        w = 0.32
        p1 = (cx + R * 0.95 * math.cos(a - w), cy + R * 0.26 * 0.95 * math.sin(a - w))
        p2 = (cx + R * 0.95 * math.cos(a + w), cy + R * 0.26 * 0.95 * math.sin(a + w))
        base1 = (cx + 10 * math.cos(a - 0.6), cy + 3 * math.sin(a - 0.6))
        base2 = (cx + 10 * math.cos(a + 0.6), cy + 3 * math.sin(a + 0.6))
        shade = 0.75 + 0.25 * math.sin(a)
        col = tuple(int(v * shade) for v in (225, 190, 140))
        pygame.draw.polygon(surf, col, [base1, p1, tip, p2, base2])
        pygame.draw.polygon(surf, (70, 40, 20), [base1, p1, tip, p2, base2], 1)

    for sn, a in blades:
        if sn < 0:
            blade(a)
    pygame.draw.ellipse(surf, (90, 70, 50), (cx - 16, cy - 9, 32, 18))
    pygame.draw.ellipse(surf, (170, 140, 90), (cx - 12, cy - 8, 18, 8))
    for sn, a in blades:
        if sn >= 0:
            blade(a)
    pygame.draw.circle(surf, (255, 240, 200), (cx, cy + 12), 7)
    pygame.draw.circle(surf, (255, 255, 240), (cx - 2, cy + 10), 3)


def _draw_door_frame(surf):
    """The doorway, its brass frame and the BINGO HALL sign."""
    d = DOOR
    gfx.draw_shadow(surf, d, 8, 14, 140, (0, 4))
    frame = d.inflate(20, 14).move(0, -7)
    surf.blit(gfx.round_grad(frame.size, gfx.chrome_stops((215, 175, 70)), 8, horizontal=True),
              frame)
    sign = DOOR_SIGN
    surf.blit(gfx.round_grad(sign.size, [(0, (60, 30, 110)), (1, (25, 10, 60))], 14), sign)
    pygame.draw.rect(surf, C.GOLD, sign, 3, border_radius=14)
    ui.fit_text(surf, "BINGO", 40, (255, 120, 200), pygame.Rect(sign.x, sign.y + 4, sign.w, 44),
                outline=2, outline_color=(90, 0, 60))
    ui.fit_text(surf, "HALL", 26, (255, 235, 160), pygame.Rect(sign.x, sign.y + 44, sign.w, 30),
                shadow=False)


_door_cache = {}


def draw_door(surf, open_amt=0.0):
    """Padded double doors with round windows; open_amt 0..1 swings them open."""
    d = DOOR
    if "inside" not in _door_cache:
        inside = gfx.grad(d.size, [(0, (255, 230, 160)), (1, (200, 140, 80))])
        for i in range(6):
            pygame.draw.circle(inside, (255, 255, 230), (20 + i * 24, 30 + (i % 2) * 14), 5)
        _door_cache["inside"] = inside
        leaf = pygame.Surface((d.w // 2, d.h), pygame.SRCALPHA)
        leaf.blit(gfx.round_grad(leaf.get_size(), [(0, (150, 30, 50)), (0.5, (120, 20, 40)),
                                                   (1, (80, 10, 25))], 4, horizontal=True), (0, 0))
        for yy in range(30, d.h - 20, 34):
            for xx in range(12, d.w // 2 - 6, 26):
                pygame.draw.circle(leaf, (220, 180, 90), (xx + (yy // 34 % 2) * 13, yy), 3)
        port = pygame.Rect(0, 0, 44, 44)
        port.center = (d.w // 4, 92)
        pygame.draw.circle(leaf, (200, 160, 60), port.center, 25)
        pygame.draw.circle(leaf, (255, 225, 140), port.center, 20)
        pygame.draw.circle(leaf, (255, 250, 220), (port.centerx - 6, port.centery - 6), 6)
        pygame.draw.rect(leaf, (215, 180, 90), (d.w // 4 - 8, 170, 16, 46), border_radius=4)
        pygame.draw.rect(leaf, (60, 5, 15), leaf.get_rect(), 2)
        _door_cache["leaf"] = leaf
    surf.blit(_door_cache["inside"], d)
    leaf = _door_cache["leaf"]
    w = max(6, int(d.w // 2 * (1 - open_amt)))
    if w != leaf.get_width():
        lf = pygame.transform.smoothscale(leaf, (w, d.h))
    else:
        lf = leaf
    surf.blit(lf, (d.x, d.y))
    surf.blit(pygame.transform.flip(lf, True, False), (d.right - w, d.y))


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
        r = random.random()
        if r < 0.15:
            plan.append(("walk", float(DOOR.centerx)))
            plan.append(("door", 2.0))
            self.plan = plan
            self.state = "walk"
            return
        if r < 0.55:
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
        if self.state != "away" and not self.gone_in:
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
        return self.state != "away" and bool(self.plan) and self.plan[0][0] in ("cashier", "door")

    @property
    def visiting(self):
        """True while she heads for the cashier's window or stands at it."""
        if self.state == "away" or not self.plan:
            return False
        if self.plan[0][0] == "cashier":
            return True
        return (self.plan[0][0] == "walk" and len(self.plan) > 1 and
                self.plan[1][0] == "cashier" and abs(self.x - CAGE_WINDOW_X) < 450)

    @property
    def door_open(self):
        """0..1: how far the Bingo Hall doors are open while she goes in."""
        if self.state != "away" and self.plan and self.plan[0][0] == "door":
            left = self.plan[0][1]
            amt = (2.0 - left) * 2 if left > 0.5 else left * 2
            return max(0.0, min(1.0, amt))
        return 0.0

    @property
    def gone_in(self):
        return self.state != "away" and self.plan and self.plan[0][0] == "door" and \
            self.plan[0][1] < 0.9

    def _frame_index(self, t):
        if self._facing() == 0:
            return int(t * 3)
        moving = self.plan and self.plan[0][0] == "walk"
        return int(self.dist / self.STEP) if moving else 0

    def _puffs(self):
        """(radius, alpha, top left corner) of each puff of smoke behind her."""
        out = []
        for x, y, age in self.smoke:
            k = min(1.0, age / 4.0)
            r = int(4 + k * 16)
            out.append((r, int(150 * (1 - k) ** 0.8), (int(x) - r, int(y) - r)))
        return out

    def parts(self, t):
        """Doris and her smoke for the painter: {name: (key, rect)}."""
        parts = {}
        puffs = self._puffs()
        if puffs:
            parts["puffs"] = (puffs, pygame.Rect(puffs[0][2], (0, 0)).unionall(
                [pygame.Rect(at, (r * 2 + 2, r * 2 + 2)) for r, _, at in puffs]))
        if self.state != "away" and not self.gone_in:
            at_window = self.at_cashier and self.plan[0][0] == "cashier"
            key = (int(self.x), self._frame_index(t), self._facing(), self.drink, at_window)
            parts["doris"] = (key, doris.area(self.look, int(self.x), WALL_BOTTOM + 8, self.HEIGHT,
                                              self._frame_index(t), self._facing(), self.drink))
            if at_window:
                parts["bubble"] = (key, self._bubble().inflate(10, 10))
        return parts

    def _bubble(self):
        b = pygame.Rect(0, 0, 86, 64)
        b.midbottom = (int(self.x) - 110, WALL_BOTTOM - self.HEIGHT + 40)
        return b

    def hit(self, pos, t):
        """True if pos touches Doris herself (not the empty space around her)."""
        if self.state == "away" or self.gone_in:
            return False
        return doris.hit(self.look, int(self.x), WALL_BOTTOM + 8, self.HEIGHT,
                         self._frame_index(t), self._facing(), self.drink, pos)

    def draw(self, surf, t):
        for r, a, at in self._puffs():
            surf.blit(gfx.kept(gfx.puff, r, (225, 225, 232), a), at)
        if self.state == "away" or self.gone_in:
            return
        facing = self._facing()
        i = self._frame_index(t)
        doris.draw(surf, self.look, int(self.x), WALL_BOTTOM + 8, self.HEIGHT, i, facing,
                   drink=self.drink)
        if self.at_cashier and self.plan[0][0] == "cashier":
            b = self._bubble()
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
        gap = MACH_GAP
        x0 = MACH_X0
        self.spots = []
        kinds = [("poker", "VIDEO POKER", (30, 90, 200)), ("keno", "VIDEO KENO", (130, 50, 190)),
                 ("slots", "SLOTS", (210, 40, 50))]
        for i, (kind, label, color) in enumerate(kinds):
            r = pygame.Rect(x0 + i * (MACH_W + gap), MACH_Y, MACH_W, MACH_H)
            self.spots.append((kind, label, color, r))
        self.cage_hit = CAGE.inflate(20, 0).union(pygame.Rect(CAGE.x, CAGE.y - 110, CAGE.w, 110))
        self.door_hit = DOOR.union(DOOR_SIGN).inflate(10, 10)
        self.hover = None
        self.press = None
        self.cabs = {}
        self.screens = {}         # finished pictures of the little game screens
        self.doris = DorisWalker(C.DORIS_LOOK)
        self.louie_dx = 0.0       # where Louie's eyes point when he looks at Doris
        louie_eyes(people.READING)
        louie_eyes(people.AT_PLAYER)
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
            if k == "doris" and self.press == "doris":
                self.app.sounds.doris_says()
            elif k and k == self.press:
                self.app.sounds.play("bet")
                self.app.go(k)
            self.press = None
        return False

    def _spot_at(self, pos):
        for kind, _, _, r in self.spots:
            if r.collidepoint(pos):
                return kind
        if self.doris.hit(pos, self.app.time):
            return "doris"
        if self.door_hit.collidepoint(pos):
            return "bingo"
        if self.cage_hit.collidepoint(pos):
            return "cashier"
        return None

    def update(self, dt):
        self.doris.update(dt)
        # Louie's eyes follow Doris smoothly when she comes to the window
        target = max(-3.4, min(3.4, (self.doris.x - CAGE_WINDOW_X) / 110))
        step = 12 * dt
        self.louie_dx += max(-step, min(step, target - self.louie_dx))

    def _louie_look(self):
        """Reading, unless the player is at the cage or Doris is coming to it."""
        if self.hover == "cashier":
            return people.AT_PLAYER
        if self.doris.visiting:
            return people.at_doris(round(self.louie_dx))
        return people.READING

    def _sparkle(self, i):
        """How big sparkle i is right now (0 = not showing)."""
        a = (math.sin(self.app.time + self.sparkles[i][2]) + 1) / 2
        return int(2 + 3 * (a - 0.6) / 0.4) if a > 0.6 else 0

    def _tick(self):
        """The clock for the fan and the cigar smoke, which move FLOOR_FPS times a second."""
        return int(self.app.time * C.FLOOR_FPS + 1e-6)

    def parts(self):
        t = self.app.time
        self.hover = self._spot_at(self.app.mouse)
        parts = {
            "room": ((self.app.scene_name, self.hover, self.app.bank.prefs.get("deck_style", 0),
                      [paint.button_key(b, self.app.mouse) for b in self.buttons]), paint.FULL),
            "eyes": (self._louie_look(), pygame.Rect(louie_eyes(people.READING)[1],
                                                     louie_eyes(people.READING)[0].get_size())),
            "bulbs": (int(t * 3) % 3, CASHIER_SIGN.inflate(12, 12)),
            "fan": (self._tick(), FAN_AREA),
            "door": (self.doris.door_open, DOOR),
        }
        for i, (x, y, _) in enumerate(self.sparkles):
            parts[i] = (self._sparkle(i), pygame.Rect(x - 6, y - 6, 13, 13))
        for kind, label, color, r in self.spots:
            cab = self._cab(kind, label, color)
            parts[kind] = (self._blink(kind, t), cab["screen"].move(r.topleft))
            parts[kind, "deck"] = (self._lit(r, t), cab["deck"].move(r.topleft).inflate(20, 20))
            if cab.get("handle"):
                parts[kind, "handle"] = (int(170 * self._pull(t)),
                                         pygame.Rect(r.right - 10, r.y + 20, 60, 270))
        parts.update(self.doris.parts(t))
        return parts

    @staticmethod
    def _blink(kind, t):
        """Which of its pictures a machine's little screen is showing."""
        if kind == "poker":
            return int(t) % 2
        if kind == "keno":
            return int(t * 1.25) % 2
        return int(t / 2) % 4 == 3

    @staticmethod
    def _lit(r, t):
        return int(t * 1.5 + r.x) % 4

    @staticmethod
    def _pull(t):
        return max(0.0, math.sin(t * 0.65)) ** 12

    def draw(self, surf):
        t = self.app.time
        surf.blit(self.bg, (0, 0))
        for i, (x, y, _) in enumerate(self.sparkles):
            size = self._sparkle(i)
            if size:
                pygame.draw.circle(surf, (255, 250, 210), (x, y), size)
        self.hover = self._spot_at(self.app.mouse)
        # the sign on the wall
        logo = ui.logo(230)
        if logo:
            surf.blit(logo, logo.get_rect(center=(672, 225)))
        else:
            ui.text(surf, "Ruthie's Casino", 74, C.GOLD, center=(672, 210), kind="serif",
                    outline=3, outline_color=(110, 30, 0))
        look = self._louie_look()
        if look != people.READING:      # the floor picture already has him reading
            patch, at = louie_eyes(look)
            surf.blit(patch, at)
        self._cashier_sign(surf, t)
        slow = self._tick() / C.FLOOR_FPS
        draw_fan(surf, slow)
        tx, ty = people.cigar_tip(300, 250)
        people.smoke(surf, BOSS_ORIGIN[0] + tx * BOSS_SCALE, BOSS_ORIGIN[1] + ty * BOSS_SCALE,
                     slow)
        surf.blit(*cage_front())
        if self.hover == "bingo":
            ui.glow(surf, DOOR.union(DOOR_SIGN), (255, 240, 140), spread=20, radius=16,
                    strength=150)
            _draw_door_frame(surf)
        draw_door(surf, self.doris.door_open)
        self.doris.draw(surf, t)
        decor.draw_ashtray(surf, *ASHTRAY)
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
        sign = CASHIER_SIGN
        hover = self.hover == "cashier"
        if hover:
            ui.glow(surf, CAGE.union(sign), (255, 240, 140), spread=22, radius=20, strength=150)
        if not surf.get_clip().colliderect(sign):
            return
        surf.blit(gfx.kept(gfx.round_grad, sign.size, [(0, (40, 150, 85)), (1, (10, 80, 40))], 16),
                  sign)
        pygame.draw.rect(surf, C.GOLD, sign, 4, border_radius=16)
        ui.bulbs(surf, sign.inflate(-10, -10), t, spacing=26, r=4)
        ui.text(surf, "CASHIER", 50, C.GOLD, center=sign.center, outline=2,
                outline_color=(0, 60, 20))

    # ------------------------------------------------------------------
    def _machine(self, surf, kind, label, color, r, t, hover):
        cab = self._cab(kind, label, color)
        clip = surf.get_clip()
        if not clip.colliderect(r.inflate(100, 60)):
            return
        gfx.draw_shadow(surf, pygame.Rect(r.x - 6, r.bottom - 26, r.w + 12, 34), 16, 20, 170,
                        (0, 0), ellipse=True)
        if hover:
            ui.glow(surf, r, (255, 240, 140), spread=24, radius=30, strength=150)
        surf.blit(cab["surf"], r)
        scr = cab["screen"].move(r.topleft)
        if clip.colliderect(scr):
            self._screen(surf, kind, scr, cab, r, t)
        cabinets.draw_deck(surf, cab, r.topleft, self._lit(r, t))
        if cab.get("handle"):
            cabinets.draw_handle(surf, cab, r.topleft, t, self._pull(t))

    def _screen(self, surf, kind, scr, cab, r, t):
        """A machine's little screen, kept as a finished picture once it has been drawn."""
        key = (kind, self._blink(kind, t), self.hover == kind, C.CABINET_STYLE,
               self.app.bank.prefs.get("deck_style", 0) if kind == "poker" else 0)
        if key in self.screens:
            surf.blit(self.screens[key], scr)
            return
        pygame.draw.rect(surf, (20, 40, 70), scr, border_radius=8)
        draw = {"poker": self._screen_poker, "keno": self._screen_keno,
                "slots": self._screen_slots}[kind]
        draw(surf, scr, t)
        cabinets.draw_glass(surf, cab, r.topleft)
        if surf.get_clip().contains(scr):
            self.screens[key] = surf.subsurface(scr).copy()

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
