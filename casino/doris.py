"""Doris: a life-long gambler who shuffles around the back of the casino floor.

She's an original character drawn in code with soft lighting: grey mu-mu, walker,
an oxygen tank on a little cart behind her, a cigarette, and now and then a very
over-decorated cocktail. Frames are drawn once and cached.
"""
import math
import random

import pygame

from . import gfx

LOOKS = ["classic", "beehive", "visor"]
LOOK_NAMES = {"classic": "Classic Doris", "beehive": "Beehive Doris", "visor": "Sun Visor Doris"}

SKIN = (238, 196, 168)
MUMU = (150, 152, 162)
MUMU_L = (192, 194, 204)
INK = (52, 44, 56)
ALU = (205, 210, 222)
TANK = (40, 150, 95)

# Local drawing box (units); feet sit on y = 0, she faces right.
BOX_W, BOX_H = 440, 440
OX, OY = 240, 420          # where (0, 0) sits inside the box
SS = 3                     # supersampling
UNITS = 330.0              # units that map to the requested height


def _lt(c, a):
    return tuple(min(255, int(v + a)) for v in c[:3])


def _dk(c, a):
    return tuple(max(0, int(v - a)) for v in c[:3])


class _Pen:
    """Drawing helpers in Doris units, with soft shading for a lifelike look."""

    def __init__(self, height, light=1):
        self.k = SS * height / UNITS
        self.W, self.H = int(BOX_W * self.k), int(BOX_H * self.k)
        self.s = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        self.light = light          # 1 = light comes from the right (the way she faces)

    def P(self, x, y):
        return (int((OX + x) * self.k), int((OY + y) * self.k))

    def L(self, v):
        return max(1, int(v * self.k))

    # ---- shaded shapes ----
    def poly(self, col, pts, outline=True, depth=55, vert=40, line_w=1.6):
        pp = [self.P(*p) for p in pts]
        xs, ys = [p[0] for p in pp], [p[1] for p in pp]
        box = pygame.Rect(min(xs), min(ys), max(1, max(xs) - min(xs) + 1),
                          max(1, max(ys) - min(ys) + 1))
        m = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.polygon(m, (255, 255, 255, 255), [(x - box.x, y - box.y) for x, y in pp])
        if self.light > 0:
            stops = [(0, _dk(col, depth)), (0.55, col), (1, _lt(col, depth * 0.6))]
        else:
            stops = [(0, _lt(col, depth * 0.6)), (0.45, col), (1, _dk(col, depth))]
        g = gfx.grad(box.size, stops, horizontal=True)
        if vert:
            g.blit(gfx.grad(box.size, [(0, (255, 255, 255, int(vert * 0.6))), (0.3, (0, 0, 0, 0)),
                                       (1, (0, 0, 0, vert * 2))]), (0, 0))
        self.s.blit(gfx.mask_shape(g, m), box)
        if outline:
            pygame.draw.polygon(self.s, _dk(col, 95), pp, self.L(line_w))

    def ball(self, col, x, y, r, outline=True, line_w=1.4):
        R = self.L(r)
        d = R * 2 + 2
        b = pygame.Surface((d, d), pygame.SRCALPHA)
        steps = max(6, R // 2)
        for i in range(steps, 0, -1):
            t = i / steps
            c = gfx.lerp(_lt(col, 45), _dk(col, 55), t ** 1.4)
            off = int((1 - t) * R * 0.35)
            pygame.draw.circle(b, c, (R + 1 + off * self.light, R + 1 - off), int(R * t) + 1)
        m = pygame.Surface((d, d), pygame.SRCALPHA)
        pygame.draw.circle(m, (255, 255, 255, 255), (R + 1, R + 1), R)
        b = gfx.mask_shape(b, m)
        px, py = self.P(x, y)
        self.s.blit(b, (px - R - 1, py - R - 1))
        if outline:
            pygame.draw.circle(self.s, _dk(col, 95), (px, py), R, self.L(line_w))

    def ell(self, col, x, y, w, h, outline=True, alpha=255):
        r = pygame.Rect(0, 0, self.L(w), self.L(h))
        r.center = self.P(x, y)
        if alpha < 255:
            t = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.ellipse(t, (*col[:3], alpha), t.get_rect())
            self.s.blit(t, r)
        else:
            pygame.draw.ellipse(self.s, col, r)
        if outline:
            pygame.draw.ellipse(self.s, _dk(col, 95), r, self.L(1.4))

    def line(self, col, a, b, w, alpha=255):
        if alpha < 255:
            t = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            pygame.draw.line(t, (*col[:3], alpha), self.P(*a), self.P(*b), self.L(w))
            self.s.blit(t, (0, 0))
        else:
            pygame.draw.line(self.s, col, self.P(*a), self.P(*b), self.L(w))

    def tube(self, col, a, b, w):
        """A round bar: dark edge, body, highlight."""
        self.line(_dk(col, 90), a, b, w + 2)
        self.line(col, a, b, w)
        hx = -w * 0.25
        self.line(_lt(col, 50), (a[0] + hx, a[1]), (b[0] + hx, b[1]), max(1, w * 0.3))

    def limb(self, col, a, b, w0, w1, outline=True):
        """A tapered, shaded limb from a (width w0) to b (width w1)."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        pts = [(a[0] + nx * w0 / 2, a[1] + ny * w0 / 2), (b[0] + nx * w1 / 2, b[1] + ny * w1 / 2),
               (b[0] - nx * w1 / 2, b[1] - ny * w1 / 2), (a[0] - nx * w0 / 2, a[1] - ny * w0 / 2)]
        self.poly(col, pts, outline=outline, depth=45, vert=0)
        self.ball(col, b[0], b[1], w1 / 2, outline=False)

    def soft(self, col, pts, alpha, blur=6):
        """A blurred shadow or highlight patch."""
        t = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        pygame.draw.polygon(t, (*col[:3], alpha), [self.P(*p) for p in pts])
        self.s.blit(gfx.blur(t, blur), (0, 0))

    def soft_ell(self, col, x, y, w, h, alpha, blur=6):
        t = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        r = pygame.Rect(0, 0, self.L(w), self.L(h))
        r.center = self.P(x, y)
        pygame.draw.ellipse(t, (*col[:3], alpha), r)
        self.s.blit(gfx.blur(t, blur), (0, 0))

    def print_on(self, pts, seed, n=26):
        """Little flowers printed on the fabric, kept inside the dress."""
        layer = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        rnd = random.Random(seed)
        ys = [p[1] for p in pts]
        xs = [p[0] for p in pts]
        for _ in range(n):
            x, y = rnd.uniform(min(xs), max(xs)), rnd.uniform(min(ys), max(ys))
            for a in range(5):
                ang = a * 2 * math.pi / 5
                pygame.draw.circle(layer, (205, 207, 218, 200),
                                   self.P(x + 3 * math.cos(ang), y + 3 * math.sin(ang)),
                                   self.L(2.2))
            pygame.draw.circle(layer, (225, 200, 120, 220), self.P(x, y), self.L(1.4))
        m = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        pygame.draw.polygon(m, (255, 255, 255, 255), [self.P(*p) for p in pts])
        self.s.blit(gfx.mask_shape(layer, m), (0, 0))

    def curls(self, cx, cy, rx, ry, seed, n=34, col=(190, 190, 200)):
        rnd = random.Random(seed)
        for _ in range(n):
            a = rnd.uniform(0, 2 * math.pi)
            d = rnd.uniform(0, 1) ** 0.6
            c = _dk(col, rnd.randint(0, 35)) if rnd.random() < 0.5 else _lt(col, rnd.randint(0, 25))
            self.ball(c, cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d, rnd.uniform(5, 8),
                      outline=False)

    def puff(self, x, y, r, a):
        R = self.L(r)
        p = pygame.Surface((R * 2 + 2, R * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(p, (225, 225, 232, a), (R + 1, R + 1), R)
        p = gfx.blur(p, 3)
        px, py = self.P(x, y)
        self.s.blit(p, (px - R - 1, py - R - 1))

    def done(self):
        return pygame.transform.smoothscale(self.s, (self.W // SS, self.H // SS))


# ---------------------------------------------------------------------------
# Props
# ---------------------------------------------------------------------------
def _tank(pen, tx, look, bob):
    tank_col = TANK if look != "beehive" else (60, 120, 190)
    # cart frame and wheel
    pen.tube(ALU, (tx + 18, -40), (tx + 42, -150), 4)
    pen.tube((120, 120, 130), (tx - 24, -10), (tx + 28, -10), 5)
    pen.ball((34, 34, 38), tx, -11, 13)
    pen.ball((190, 190, 200), tx, -11, 5, outline=False)
    # cylinder
    pen.poly(tank_col, [(tx - 17, -20), (tx + 17, -20), (tx + 17, -118), (tx - 17, -118)],
             depth=80, vert=20)
    pen.ell(_dk(tank_col, 20), tx, -118, 34, 16)
    pen.soft_ell((255, 255, 255), tx - 9 * pen.light, -116, 10, 8, 120, 3)
    pen.line(_lt(tank_col, 80), (tx + 8 * pen.light, -28), (tx + 8 * pen.light, -110), 3,
             alpha=160)
    pen.poly((190, 192, 200), [(tx - 6, -124), (tx + 6, -124), (tx + 6, -140), (tx - 6, -140)],
             depth=60)
    pen.ball((225, 228, 236), tx + 8, -138, 5)
    pen.ball((80, 200, 120), tx - 4, -132, 4, outline=False)     # the gauge


def _walker(pen, wx, wl, back_only=False):
    for dx, col in ((0, (165, 170, 182)), (22, ALU)):
        if back_only and dx == 0:
            continue
        pen.tube(col, (wx + dx, -150 - wl), (wx + dx - 4, -10 - wl), 4)
        pen.tube(col, (wx + dx + 40, -150 - wl), (wx + dx + 44, -10 - wl), 4)
        for fx in (wx + dx - 4, wx + dx + 44):
            pen.ball((205, 228, 70), fx, -8 - wl, 8)
            pen.line((240, 250, 220), (fx - 5, -12 - wl), (fx + 4, -4 - wl), 1.2)
    pen.tube(ALU, (wx - 2, -150 - wl), (wx + 64, -150 - wl), 5)
    pen.tube(ALU, (wx + 2, -80 - wl), (wx + 62, -80 - wl), 3)
    pen.ball((40, 40, 46), wx + 60, -152 - wl, 6)    # rubber grip


def _basket(pen, wx, wl, drink):
    pen.poly((140, 95, 55), [(wx + 4, -112 - wl), (wx + 62, -112 - wl), (wx + 58, -84 - wl),
                             (wx + 8, -84 - wl)], depth=50)
    for i in range(6):
        x = wx + 10 + i * 9
        pen.line((100, 65, 35), (x, -110 - wl), (x - 2, -86 - wl), 1.4)
    pen.line((100, 65, 35), (wx + 6, -98 - wl), (wx + 60, -98 - wl), 1.4)
    # coin cup
    cx = wx + 48 if drink else wx + 34
    pen.poly((240, 240, 246), [(cx - 10, -126 - wl), (cx + 10, -126 - wl), (cx + 8, -106 - wl),
                               (cx - 8, -106 - wl)], depth=40)
    for i in range(3):
        pen.ball((250, 205, 60), cx - 5 + i * 5, -128 - wl - (i % 2) * 3, 4)
    if drink:
        _cocktail(pen, wx + 22, -110 - wl)


def _cocktail(pen, x, y):
    """A hurricane glass with far too much going on."""
    glass = [(x - 10, y), (x + 10, y), (x + 6, y - 10), (x + 14, y - 34), (x + 10, y - 58),
             (x - 10, y - 58), (x - 14, y - 34), (x - 6, y - 10)]
    # drink: sunset layers
    t = pygame.Surface((pen.W, pen.H), pygame.SRCALPHA)
    pygame.draw.polygon(t, (255, 255, 255, 255), [pen.P(*p) for p in glass])
    xs = [pen.P(*p)[0] for p in glass]
    ys = [pen.P(*p)[1] for p in glass]
    box = pygame.Rect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
    liquid = gfx.grad(box.size, [(0, (255, 200, 60)), (0.5, (255, 120, 40)), (1, (210, 30, 70))])
    m = t.subsurface(box).copy()
    pen.s.blit(gfx.mask_shape(liquid, m), box)
    pen.line((255, 255, 255), (x - 8, y - 50), (x - 11, y - 30), 2, alpha=150)
    for (ix, iy) in ((x - 3, y - 48), (x + 5, y - 42)):
        pen.ell((255, 255, 255), ix, iy, 8, 7, outline=False, alpha=90)
    pygame.draw.polygon(pen.s, (230, 240, 250), [pen.P(*p) for p in glass], pen.L(1.6))
    pen.line((240, 240, 250), (x - 12, y - 58), (x + 12, y - 58), 2.5)
    pen.line((230, 235, 245), (x, y), (x, y + 6), 3)
    pen.line((230, 235, 245), (x - 8, y + 6), (x + 8, y + 6), 2.5)
    # pineapple wedge, orange wheel, cherries
    pen.poly((255, 225, 80), [(x + 6, y - 58), (x + 26, y - 60), (x + 18, y - 48)], depth=30)
    pen.line((90, 160, 40), (x + 22, y - 60), (x + 30, y - 70), 2.5)
    pen.line((90, 160, 40), (x + 22, y - 60), (x + 26, y - 72), 2.5)
    pen.ball((255, 150, 30), x - 14, y - 60, 8)
    pen.ball((255, 210, 120), x - 14, y - 60, 5, outline=False)
    for cx in (x - 4, x + 2):
        pen.ball((215, 20, 40), cx, y - 64, 4)
    pen.line((80, 40, 20), (x - 2, y - 66), (x + 4, y - 76), 1.2)
    # crazy straw
    pts = [(x + 4, y - 50), (x + 6, y - 72), (x + 12, y - 78), (x + 4, y - 84), (x + 12, y - 92)]
    pygame.draw.lines(pen.s, (255, 255, 255), False, [pen.P(*p) for p in pts], pen.L(3))
    pygame.draw.lines(pen.s, (255, 60, 140), False, [pen.P(*p) for p in pts], pen.L(1.5))
    # the umbrellas: too many
    for ux, uy, ang, col in ((x - 6, y - 94, -0.5, (255, 90, 160)), (x + 6, y - 102, 0.3,
                                                                      (70, 170, 255)),
                             (x - 18, y - 84, -0.9, (255, 220, 60)),
                             (x + 18, y - 88, 0.8, (90, 220, 120)),
                             (x + 0, y - 112, 0.05, (190, 110, 255))):
        sx, sy = ux - math.sin(ang) * 26, uy + math.cos(ang) * 26
        pen.line((230, 210, 160), (sx, sy), (ux, uy), 1.4)
        ca, sa = math.cos(ang), math.sin(ang)
        cone = [(ux - ca * 13, uy - sa * 13 + 3), (ux + sa * 7, uy - ca * 7),
                (ux + ca * 13, uy + sa * 13 + 3)]
        pen.poly(col, cone, depth=40, vert=0, line_w=1)
        pen.line(_dk(col, 60), (ux, uy), (ux + sa * 7, uy - ca * 7), 1)
    # a little paper parrot pick
    pen.ball((40, 200, 90), x + 22, y - 74, 4)
    pen.line((255, 200, 40), (x + 24, y - 74), (x + 28, y - 73), 1.6)


def _cigarette_smoke(pen, tip, phase, n=3, rise=60):
    for i in range(n):
        t = (phase + i / n) % 1
        sx = tip[0] + 4 + math.sin(t * 6 + i) * 6 + t * 8
        sy = tip[1] - 8 - t * rise
        pen.puff(sx, sy, 3 + t * 7, int(150 * (1 - t)))


# ---------------------------------------------------------------------------
# Side view (walking)
# ---------------------------------------------------------------------------
def _frame(look, phase, height, drink=False):
    pen = _Pen(height)
    sw = math.sin(phase * 2 * math.pi)
    b = abs(math.sin(phase * 2 * math.pi)) * 3
    wl = max(0.0, math.sin(phase * 2 * math.pi + 0.6)) * 5

    tx = -118                                                     # cart close behind her
    pen.line(INK, (tx + 22, -14), (-50, -126 - b), 2.4)          # pull strap
    _tank(pen, tx, look, b)
    # clear tubing up to her nose
    tube = [pen.P(tx + 8, -140), pen.P(tx + 30, -178), pen.P(-20, -206 - b),
            pen.P(6, -232 - b), pen.P(30, -246 - b)]
    pygame.draw.lines(pen.s, (150, 190, 205), False, tube, pen.L(3))
    pygame.draw.lines(pen.s, (235, 250, 255), False, tube, pen.L(1.2))

    # far arm (behind the body) to the far walker handle
    wx = 78
    pen.limb(_dk(SKIN, 30), (-6, -192 - b), (wx - 2, -154 - wl), 9, 7)

    # legs: knee-high compression stockings and sneakers / slippers
    shoe = {"classic": (240, 150, 180), "beehive": (200, 40, 50), "visor": (248, 248, 250)}[look]
    for side, sgn in ((1, -1), (0, 1)):
        off = sgn * sw * 15
        leg = SKIN if side == 0 else _dk(SKIN, 25)
        stock = (225, 190, 160) if side == 0 else (200, 165, 138)
        pen.limb(leg, (-2 + off * 0.3, -56), (0 + off * 0.7, -36), 13, 11, outline=False)
        pen.limb(stock, (0 + off * 0.7, -38), (3 + off, -12), 11, 9)
        sc = shoe if side == 0 else _dk(shoe, 35)
        pen.poly(sc, [(-8 + off, -16), (14 + off, -16), (24 + off, -8), (24 + off, -2),
                      (-10 + off, -2), (-12 + off, -8)], depth=40)
        pen.line((150, 150, 160), (-11 + off, -2), (24 + off, -2), 2.5)
        if look == "visor":
            for i in range(3):
                pen.line((170, 170, 185), (2 + off + i * 4, -15), (4 + off + i * 4, -11), 1)

    # the mu-mu
    dress = [(-30, -212 - b), (22, -212 - b), (40, -150 - b), (58, -40), (52, -30),
             (-58, -30), (-62, -40), (-46, -150 - b)]
    pen.poly(MUMU, dress, depth=60, vert=35)
    # fabric folds
    for fx in (-34, -10, 18, 38):
        pen.soft(INK, [(fx * 0.45 - 2, -150 - b), (fx * 0.45 + 2, -150 - b), (fx + 3, -34),
                       (fx - 3, -34)], 70, 5)
        pen.soft((255, 255, 255), [(fx * 0.45 + 4, -140 - b), (fx * 0.45 + 6, -140 - b),
                                   (fx + 9, -40), (fx + 6, -40)], 45, 5)
    pen.print_on(dress, 3)
    pen.soft(INK, [(-60, -42), (58, -42), (58, -32), (-60, -32)], 60, 4)   # hem shadow
    pen.poly(MUMU_L, [(-18, -214 - b), (14, -214 - b), (4, -200 - b), (-8, -200 - b)], depth=30)
    if look == "classic":
        for i in range(7):
            pen.ball((250, 248, 240), -16 + i * 5, -208 - b + abs(i - 3) * 1.6, 2.6,
                     outline=False)
    if look == "visor":
        pen.soft(INK, [(-48, -114 - b), (40, -114 - b), (40, -106 - b), (-48, -106 - b)], 70, 4)
        pen.poly((230, 70, 125), [(-46, -134 - b), (36, -134 - b), (40, -112 - b),
                                  (-48, -112 - b)], depth=60)
        pen.line((150, 30, 70), (-40, -124 - b), (34, -124 - b), 1.6)
        pen.ball((250, 210, 60), 24, -124 - b, 3.6)

    # walker and basket
    _walker(pen, wx, wl)
    if look == "visor":
        _basket(pen, wx, wl, drink)
    elif drink:
        _cocktail(pen, wx + 30, -84 - wl)

    # near arm in a short sleeve
    sh = (2, -196 - b)
    elbow = (38, -168 - b)
    hand = (wx + 6, -154 - wl)
    pen.limb(MUMU, sh, (18, -182 - b), 22, 18)
    pen.limb(SKIN, (16, -180 - b), elbow, 12, 10, outline=True)
    pen.limb(SKIN, elbow, hand, 10, 8)
    pen.ball(SKIN, hand[0], hand[1], 7)
    pen.ball((240, 200, 60), hand[0] - 3, hand[1] + 3, 2.4, outline=False)   # ring

    # neck and head
    hx, hy = 20, -246 - b
    pen.limb(_dk(SKIN, 10), (2, -210 - b), (14, -228 - b), 16, 15, outline=False)
    if look == "classic":
        for ang in range(150, 330, 22):
            a = math.radians(ang)
            pen.ball((236, 236, 244), hx + 30 * math.cos(a) - 4, hy + 30 * math.sin(a) - 4, 12)
    elif look == "beehive":
        pen.ball((175, 170, 190), hx - 8, hy - 52, 42)
        for i in range(4):
            pen.line((150, 145, 168), (hx - 34 + i * 14, hy - 80 + i * 4),
                     (hx - 26 + i * 14, hy - 20), 2)
    else:
        pen.ball((172, 172, 182), hx - 12, hy - 2, 30, outline=False)
        pen.curls(hx - 14, hy - 2, 26, 30, 11)
    pen.ball(SKIN, hx, hy, 30)
    pen.ball(_dk(SKIN, 10), hx - 10, hy + 4, 7)                       # ear
    pen.ball(SKIN, hx + 30, hy + 4, 8.5)                              # nose
    pen.soft_ell((235, 120, 120), hx + 12, hy + 12, 14, 9, 110, 4)    # rouge
    pen.ball(SKIN, hx + 18, hy + 26, 9, outline=False)                # chin
    pen.line(_dk(SKIN, 45), (hx + 4, hy - 16), (hx + 18, hy - 19), 1.4)
    pen.line(_dk(SKIN, 45), (hx + 4, hy - 11), (hx + 16, hy - 13), 1.4)
    pen.line(_dk(SKIN, 45), (hx + 22, hy + 8), (hx + 18, hy + 16), 1.4)
    lip = (200, 30, 50) if look == "beehive" else (185, 85, 95)
    pen.line(lip, (hx + 18, hy + 18), (hx + 28, hy + 17), 3)
    if look == "classic":
        pen.ell((235, 245, 255), hx + 20, hy - 4, 22, 22, alpha=140)
        pen.line(INK, (hx + 9, hy - 4), (hx - 10, hy - 6), 1.6)
        pen.ball(INK, hx + 22, hy - 4, 2.5, outline=False)
    elif look == "beehive":
        pen.poly((40, 30, 50), [(hx + 6, hy - 10), (hx + 34, hy - 14), (hx + 30, hy + 2),
                                (hx + 10, hy + 2)])
        pen.ball(INK, hx + 22, hy - 5, 2.5, outline=False)
        pen.ball((240, 200, 50), hx - 4, hy + 12, 6)
    else:
        # visor shade on the face, then sunglasses and the visor itself
        pen.soft_ell((60, 40, 40), hx + 18, hy - 14, 44, 12, 60, 5)
        pen.poly((22, 22, 28), [(hx + 4, hy - 11), (hx + 37, hy - 11), (hx + 35, hy + 4),
                                (hx + 8, hy + 5)], depth=30)
        pen.soft((140, 170, 230), [(hx + 12, hy - 9), (hx + 24, hy - 9), (hx + 18, hy + 2),
                                   (hx + 10, hy + 2)], 120, 3)
        pen.line(INK, (hx + 4, hy - 8), (hx - 10, hy - 6), 2)
        pen.line((40, 120, 70), (hx - 28, hy - 18), (hx + 16, hy - 24), 4)     # headband
        brim = [(hx - 10, hy - 22), (hx + 22, hy - 28), (hx + 62, hy - 20), (hx + 22, hy - 14)]
        t = pygame.Surface((pen.W, pen.H), pygame.SRCALPHA)
        pygame.draw.polygon(t, (40, 190, 100, 200), [pen.P(*p) for p in brim])
        pen.s.blit(t, (0, 0))
        pygame.draw.polygon(pen.s, (20, 110, 55), [pen.P(*p) for p in brim], pen.L(1.6))
        pen.line((200, 255, 210), (hx + 20, hy - 26), (hx + 56, hy - 20), 1.2)
    if look == "classic":
        for ang in range(200, 300, 25):
            a = math.radians(ang)
            pen.ball((244, 244, 252), hx + 28 * math.cos(a), hy + 28 * math.sin(a), 11)
    elif look == "beehive":
        pen.ell((185, 180, 200), hx - 2, hy - 26, 64, 26)
    # cannula across the face
    pen.line((210, 235, 245), (hx + 31, hy + 8), (hx - 12, hy + 4), 1.6)

    # cigarette
    a, tip = (hx + 26, hy + 18), (hx + 52, hy + 14)
    pen.line((230, 230, 232), a, tip, 4.5)
    pen.line((255, 255, 255), (a[0], a[1] - 1), (tip[0], tip[1] - 1), 1.5)
    pen.line((220, 140, 70), a, (hx + 32, hy + 17), 4.5)
    pen.line((150, 150, 150), (tip[0] - 3, tip[1]), tip, 4.5)
    pen.soft_ell((255, 130, 40), tip[0] + 1, tip[1], 10, 10, 160, 3)
    pen.ball((255, 110, 40), tip[0] + 1, tip[1], 2.4, outline=False)
    _cigarette_smoke(pen, tip, phase)
    return pen.done()


# ---------------------------------------------------------------------------
# Back view (at the cashier's window)
# ---------------------------------------------------------------------------
def _rear(look, phase, height, drink=False):
    pen = _Pen(height)
    sway = math.sin(phase * 2 * math.pi) * 2
    # oxygen tank cart beside her
    tx = -72
    pen.line(INK, (tx + 10, -40), (-30, -120), 2.4)
    _tank(pen, tx, look, 0)
    # walker legs peeking out on both sides (it's in front of her)
    for x in (-52, 52):
        pen.tube(ALU, (x, -150), (x * 1.06, -10), 4)
        pen.ball((205, 228, 70), x * 1.06, -8, 8)
    pen.tube(ALU, (-54, -150), (54, -150), 4)
    # legs and sneaker heels
    shoe = {"classic": (240, 150, 180), "beehive": (200, 40, 50), "visor": (248, 248, 250)}[look]
    for x in (-14, 14):
        pen.limb(SKIN, (x, -56), (x, -36), 13, 11, outline=False)
        pen.limb((222, 186, 156), (x, -38), (x, -12), 11, 10)
        pen.poly(shoe, [(x - 9, -16), (x + 9, -16), (x + 10, -2), (x - 10, -2)], depth=40)
        pen.line((150, 150, 160), (x - 10, -2), (x + 10, -2), 2.5)
    # back of the mu-mu
    dress = [(-34 + sway, -214), (34 + sway, -214), (46 + sway * 0.5, -150), (62, -40),
             (56, -30), (-56, -30), (-62, -40), (-46 + sway * 0.5, -150)]
    pen.poly(MUMU, dress, depth=50, vert=35)
    for fx in (-36, -12, 12, 36):
        pen.soft(INK, [(fx * 0.5 - 2, -150), (fx * 0.5 + 2, -150), (fx + 3, -34),
                       (fx - 3, -34)], 65, 5)
    pen.print_on(dress, 5)
    pen.soft(INK, [(-60, -42), (60, -42), (60, -32), (-60, -32)], 60, 4)
    if look == "visor":
        pen.line((180, 40, 90), (-46, -124), (46, -124), 4)               # fanny pack strap
        pen.poly((40, 40, 46), [(-6, -130), (6, -130), (6, -118), (-6, -118)], depth=20)
    # arms reaching forward to the walker: shoulders and elbows from behind
    for sgn in (-1, 1):
        pen.limb(MUMU, (sgn * 30 + sway, -200), (sgn * 42, -178), 22, 18)
        pen.limb(SKIN, (sgn * 42, -178), (sgn * 48, -156), 11, 9)
    # head from behind
    hx, hy = sway, -246
    pen.limb(_dk(SKIN, 15), (hx, -210), (hx, -228), 18, 17, outline=False)
    pen.ball(_dk(SKIN, 10), hx - 30, hy + 4, 7)
    pen.ball(_dk(SKIN, 10), hx + 30, hy + 4, 7)
    # cannula tubing loops over her ears
    for sgn in (-1, 1):
        pts = [pen.P(hx + sgn * 31, hy - 2), pen.P(hx + sgn * 30, hy + 12),
               pen.P(hx + sgn * 12, hy + 30)]
        pygame.draw.lines(pen.s, (225, 245, 250), False, pts, pen.L(1.6))
    tube = [pen.P(tx + 8, -140), pen.P(-40, -180), pen.P(hx - 10, hy + 32)]
    pygame.draw.lines(pen.s, (150, 190, 205), False, tube, pen.L(3))
    pygame.draw.lines(pen.s, (235, 250, 255), False, tube, pen.L(1.2))
    if look == "beehive":
        pen.ball((175, 170, 190), hx, hy - 46, 42)
        pen.ball((182, 177, 197), hx, hy - 6, 32)
    elif look == "classic":
        for i in range(10):
            a = math.radians(180 + i * 20)
            pen.ball((236, 236, 244), hx + 24 * math.cos(a), hy + 6 + 22 * math.sin(a), 12)
        pen.ball((236, 236, 244), hx, hy, 18)
    else:
        pen.ball((172, 172, 182), hx, hy + 2, 32, outline=False)
        pen.curls(hx, hy + 2, 30, 30, 12, n=50)
        pen.line((40, 120, 70), (hx - 31, hy - 14), (hx + 31, hy - 14), 5)       # visor band
        pen.poly((235, 235, 240), [(hx - 6, hy - 18), (hx + 6, hy - 18), (hx + 6, hy - 10),
                                   (hx - 6, hy - 10)], depth=10)                 # strap clip
        pen.ell((40, 190, 100), hx - 36, hy - 15, 14, 6, alpha=220)              # brim edges
        pen.ell((40, 190, 100), hx + 36, hy - 15, 14, 6, alpha=220)
    if drink:  # umbrellas peek out over her shoulder from the walker basket
        for ux, uy, col in ((44, -228, (255, 90, 160)), (56, -238, (70, 170, 255)),
                            (36, -244, (255, 220, 60))):
            pen.line((230, 210, 160), (ux - 4, uy + 24), (ux, uy), 1.4)
            pen.poly(col, [(ux - 12, uy + 4), (ux, uy - 6), (ux + 12, uy + 4)], depth=30, vert=0,
                     line_w=1)
    # cigarette smoke rising in front of her
    _cigarette_smoke(pen, (hx + 14, hy + 10), phase, n=4, rise=70)
    return pen.done()


_frames = {}
FRAMES = 16
REAR_FRAMES = 8


def frame(look, i, height, facing=1, drink=False):
    """Cached walking frame i (0..FRAMES-1). facing 1 = right, -1 = left, 0 = from behind."""
    if facing == 0:
        key = (look, "rear", i % REAR_FRAMES, height, drink)
        if key not in _frames:
            _frames[key] = _rear(look, (i % REAR_FRAMES) / REAR_FRAMES, height, drink)
        return _frames[key]
    key = (look, i % FRAMES, height, facing, drink)
    if key not in _frames:
        if facing < 0:
            img = pygame.transform.flip(frame(look, i, height, 1, drink), True, False)
        else:
            img = _frame(look, (i % FRAMES) / FRAMES, height, drink)
        _frames[key] = img
    return _frames[key]


def foot_offset(height, facing=1):
    """Where her feet are inside a frame image."""
    k = height / UNITS
    x = OX * k if facing >= 0 else (BOX_W - OX) * k
    return int(x), int(OY * k)


def cigarette_tip(height, facing):
    """Offset of the cigarette tip from her feet, in pixels (for trailing smoke)."""
    k = height / UNITS
    if facing == 0:
        return 14 * k, -236 * k
    return facing * 72 * k, -232 * k


def area(look, x, y_feet, height, i, facing=1, drink=False):
    """The part of the screen that draw() covers, her shadow included."""
    fx, fy = foot_offset(height, facing)
    r = frame(look, i, height, facing, drink).get_rect(topleft=(x - fx, y_feet - fy))
    w = int(height * 1.2)
    return r.union(pygame.Rect(x - facing * int(height * 0.08) - w // 2, y_feet - 30, w, 60))


def draw(surf, look, x, y_feet, height, i, facing=1, shadow=True, drink=False):
    img = frame(look, i, height, facing, drink)
    fx, fy = foot_offset(height, facing)
    if shadow:
        sh, _ = gfx.soft_shadow((int(height * 0.9), int(height * 0.08)), 0, 6, 80, True)
        r = sh.get_rect(center=(x - facing * int(height * 0.08), y_feet))
        surf.blit(sh, r)
    surf.blit(img, (x - fx, y_feet - fy))


# ---------------------------------------------------------------------------
# Drawing all her frames takes a few seconds, so it happens in the background
# the first time and is then kept on disk.
# ---------------------------------------------------------------------------
ART_VERSION = 3          # bump whenever her drawing changes, so old cached frames are redrawn


def _all_keys():
    for drink in (False, True):
        for i in range(FRAMES):
            yield 1, i, drink
        for i in range(REAR_FRAMES):
            yield 0, i, drink


def warm_up(look, height):
    """Start drawing every frame in a background thread. Returns a threading.Event."""
    import os
    import threading
    from . import config
    done = threading.Event()
    folder = os.path.join(config.SAVE_DIR, "cache")

    def work():
        for facing, i, drink in _all_keys():
            name = f"doris{ART_VERSION}_{look}_{height}_{facing}_{i}_{int(drink)}.png"
            path = os.path.join(folder, name)
            key = ((look, i, height, 1, drink) if facing == 1 else
                   (look, "rear", i, height, drink))
            try:
                _frames[key] = pygame.image.load(path)
                continue
            except (pygame.error, OSError, FileNotFoundError):
                pass
            img = frame(look, i, height, facing, drink)
            try:
                os.makedirs(folder, exist_ok=True)
                pygame.image.save(img, path)
            except (pygame.error, OSError):
                pass
        done.set()

    threading.Thread(target=work, daemon=True).start()
    return done


def hit(look, x, y_feet, height, i, facing, drink, pos):
    """True if pos lands on a drawn part of her picture."""
    img = frame(look, i, height, facing, drink)
    fx, fy = foot_offset(height, facing)
    px, py = pos[0] - (x - fx), pos[1] - (y_feet - fy)
    if 0 <= px < img.get_width() and 0 <= py < img.get_height():
        return img.get_at((int(px), int(py)))[3] > 60
    return False
