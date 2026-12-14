"""Doris: a life-long gambler who shuffles around the back of the casino floor.

She's an original cartoon drawn in code: grey mu-mu, walker, an oxygen tank on a little
cart behind her, and (of course) a cigarette. Frames are drawn once and cached.
"""
import math

import pygame

from . import gfx

LOOKS = ["classic", "beehive", "visor"]
LOOK_NAMES = {"classic": "Classic Doris", "beehive": "Beehive Doris", "visor": "Sun Visor Doris"}

SKIN = (243, 205, 175)
SKIN_D = (215, 165, 135)
MUMU = (150, 152, 160)
MUMU_D = (112, 114, 122)
MUMU_L = (185, 187, 195)
OUT = (45, 40, 50)
ALU = (205, 210, 220)
TANK = (40, 150, 95)

# Local drawing box (units); feet sit on y = 0, she faces right.
BOX_W, BOX_H = 420, 430
OX, OY = 230, 410          # where (0, 0) sits inside the box
SS = 3                     # supersampling


def _frame(look, phase, height):
    """Draw one frame facing right; returns a surface about `height` px tall."""
    k = SS * height / 330.0
    W, H = int(BOX_W * k), int(BOX_H * k)
    s = pygame.Surface((W, H), pygame.SRCALPHA)

    def P(x, y):
        return (int((OX + x) * k), int((OY + y) * k))

    def L(v):
        return max(1, int(v * k))

    def poly(col, pts, outline=True):
        pp = [P(*p) for p in pts]
        pygame.draw.polygon(s, col, pp)
        if outline:
            pygame.draw.polygon(s, OUT, pp, L(2.2))

    def circ(col, x, y, r, outline=True):
        pygame.draw.circle(s, col, P(x, y), L(r))
        if outline:
            pygame.draw.circle(s, OUT, P(x, y), L(r), L(2.2))

    def ell(col, x, y, w, h, outline=True):
        r = pygame.Rect(0, 0, L(w), L(h))
        r.center = P(x, y)
        pygame.draw.ellipse(s, col, r)
        if outline:
            pygame.draw.ellipse(s, OUT, r, L(2.2))

    def line(col, a, b, w):
        pygame.draw.line(s, col, P(*a), P(*b), L(w))

    sw = math.sin(phase * 2 * math.pi)            # leg swing
    bob = abs(math.sin(phase * 2 * math.pi)) * 3  # body bob
    lift = max(0.0, math.sin(phase * 2 * math.pi + 0.6)) * 5  # walker lift

    # ---------------- oxygen tank cart (behind her) ----------------
    tx = -150
    line(OUT, (tx + 20, -10), (-55, -128 - bob), 3)          # pull strap
    ell((30, 30, 34), tx, -10, 26, 26)                       # wheel
    ell((140, 140, 150), tx, -10, 9, 9, outline=False)
    tank_col = TANK if look != "beehive" else (60, 120, 190)
    poly((90, 90, 96), [(tx - 22, -12), (tx + 26, -12), (tx + 26, -6), (tx - 22, -6)])
    tank = [(tx - 17, -18), (tx + 17, -18), (tx + 17, -118), (tx - 17, -118)]
    poly(tank_col, tank)
    ell(tank_col, tx, -118, 34, 18)
    line(tuple(min(255, c + 70) for c in tank_col), (tx - 8, -24), (tx - 8, -112), 5)
    poly((190, 190, 200), [(tx - 6, -126), (tx + 6, -126), (tx + 6, -140), (tx - 6, -140)])
    circ((220, 220, 230), tx + 8, -138, 5)
    # cart handle
    line(ALU, (tx + 17, -40), (tx + 40, -150), 4)
    # tubing up to her nose
    pygame.draw.lines(s, (200, 230, 240), False,
                      [P(tx + 8, -140), P(tx + 30, -175), P(-20, -205 - bob),
                       P(8, -232 - bob), P(32, -246 - bob)], L(2.5))

    # ---------------- legs and slippers ----------------
    shoe = {"classic": (240, 150, 180), "beehive": (200, 40, 50), "visor": (250, 250, 250)}[look]
    for side, sgn in ((0, 1), (1, -1)):
        off = sgn * sw * 16
        shade = SKIN if side == 0 else SKIN_D
        line(OUT, (-2 + off * 0.3, -48), (2 + off, -10), 13)
        line(shade, (-2 + off * 0.3, -48), (2 + off, -10), 9)
        ell(shoe if side == 0 else tuple(int(c * 0.8) for c in shoe), 10 + off, -6, 34, 15)

    # ---------------- the mu-mu ----------------
    b = bob
    dress = [(-30, -212 - b), (22, -212 - b), (40, -150 - b), (58, -40), (52, -30),
             (-58, -30), (-60, -40), (-44, -150 - b)]
    poly(MUMU, dress)
    # folds
    for fx in (-30, -4, 24):
        line(MUMU_D, (fx * 0.5, -160 - b), (fx, -36), 3)
    # little flower print
    import random
    rnd = random.Random(3)
    for _ in range(16):
        fy = rnd.uniform(-195, -45)
        span = 40 + (fy + 195) * 0.38
        fx = rnd.uniform(-span * 0.95, span * 0.8)
        circ(MUMU_L, fx, fy - b * (1 if fy < -150 else 0), 3.2, outline=False)
    # collar
    poly(MUMU_L, [(-18, -214 - b), (14, -214 - b), (4, -200 - b), (-8, -200 - b)])
    if look == "classic":
        for i in range(7):
            circ((250, 248, 240), -16 + i * 5, -208 - b + abs(i - 3) * 1.6, 2.6, outline=False)
    if look == "visor":
        # fanny pack
        poly((230, 70, 120), [(-46, -132 - b), (36, -132 - b), (38, -112 - b), (-48, -112 - b)])
        circ((250, 210, 60), 22, -122 - b, 4)

    # ---------------- walker ----------------
    wx = 78
    wl = lift
    for dx, col in ((0, (170, 175, 185)), (22, ALU)):
        line(OUT, (wx + dx, -150 - wl), (wx + dx - 4, -8 - wl), 7)
        line(col, (wx + dx, -150 - wl), (wx + dx - 4, -8 - wl), 4)
        line(OUT, (wx + dx + 40, -150 - wl), (wx + dx + 44, -8 - wl), 7)
        line(col, (wx + dx + 40, -150 - wl), (wx + dx + 44, -8 - wl), 4)
        ell((215, 235, 60), wx + dx + 44, -6 - wl, 16, 16)        # tennis balls
        ell((215, 235, 60), wx + dx - 4, -6 - wl, 16, 16)
    line(OUT, (wx - 2, -150 - wl), (wx + 64, -150 - wl), 8)
    line(ALU, (wx - 2, -150 - wl), (wx + 64, -150 - wl), 5)
    line(ALU, (wx + 2, -80 - wl), (wx + 62, -80 - wl), 3)
    if look == "visor":  # coin cup in a basket
        poly((120, 80, 50), [(wx + 6, -108 - wl), (wx + 60, -108 - wl), (wx + 56, -84 - wl),
                             (wx + 10, -84 - wl)])
        poly((235, 235, 240), [(wx + 24, -122 - wl), (wx + 44, -122 - wl), (wx + 42, -104 - wl),
                               (wx + 26, -104 - wl)])
        circ((250, 210, 60), wx + 34, -124 - wl, 6)

    # ---------------- arm reaching the walker ----------------
    sh = (2, -196 - b)
    hand = (wx + 4, -152 - wl)
    elbow = (40, -170 - b)
    line(OUT, sh, elbow, 18)
    line(MUMU, sh, elbow, 14)
    line(OUT, elbow, hand, 12)
    line(SKIN, elbow, hand, 8)
    circ(SKIN, hand[0], hand[1], 7)

    # ---------------- head ----------------
    hx, hy = 20, -246 - b
    line(OUT, (2, -212 - b), (14, -228 - b), 16)
    line(SKIN, (2, -212 - b), (14, -228 - b), 12)
    # hair behind head
    if look == "classic":
        for ang in range(150, 330, 22):
            a = math.radians(ang)
            circ((240, 240, 248), hx + 30 * math.cos(a) - 4, hy + 30 * math.sin(a) - 4, 12)
    elif look == "beehive":
        ell((175, 170, 190), hx - 8, hy - 52, 70, 92)
        for i in range(4):
            line((150, 145, 168), (hx - 34 + i * 14, hy - 80 + i * 4), (hx - 26 + i * 14, hy - 20),
                 2)
    else:
        ell((200, 200, 206), hx - 8, hy - 2, 70, 62)
    circ(SKIN, hx, hy, 30)
    # nose and cheek
    circ(SKIN, hx + 30, hy + 4, 9)
    circ((245, 160, 160), hx + 10, hy + 12, 7, outline=False)
    # wrinkles
    line(SKIN_D, (hx + 4, hy - 18), (hx + 18, hy - 20), 2)
    line(SKIN_D, (hx + 4, hy - 13), (hx + 16, hy - 15), 2)
    # mouth + lipstick
    lip = (200, 30, 50) if look == "beehive" else (190, 100, 100)
    line(lip, (hx + 18, hy + 18), (hx + 28, hy + 17), 3 if look == "beehive" else 2)
    # glasses
    if look == "classic":
        circ((235, 245, 255), hx + 20, hy - 4, 11)
        line(OUT, (hx + 9, hy - 4), (hx - 10, hy - 6), 2)
        circ(OUT, hx + 22, hy - 4, 2.5, outline=False)
    elif look == "beehive":
        poly((40, 30, 50), [(hx + 6, hy - 10), (hx + 34, hy - 14), (hx + 30, hy + 2),
                            (hx + 10, hy + 2)])
        poly((210, 225, 245), [(hx + 10, hy - 8), (hx + 30, hy - 11), (hx + 27, hy - 1),
                               (hx + 12, hy - 1)], outline=False)
        circ(OUT, hx + 22, hy - 5, 2.5, outline=False)
        line(OUT, (hx + 6, hy - 8), (hx - 10, hy - 6), 2)
        circ((240, 200, 50), hx - 4, hy + 12, 7)   # gold hoop
        circ(SKIN, hx - 4, hy + 12, 4, outline=False)
    else:
        poly((20, 20, 26), [(hx + 6, hy - 10), (hx + 36, hy - 10), (hx + 34, hy + 4),
                            (hx + 8, hy + 4)])
        line((120, 140, 200), (hx + 12, hy - 6), (hx + 22, hy - 6), 2)
    # hair in front / hats
    if look == "classic":
        for ang in range(200, 300, 25):
            a = math.radians(ang)
            circ((245, 245, 252), hx + 28 * math.cos(a), hy + 28 * math.sin(a), 11)
    elif look == "beehive":
        ell((185, 180, 200), hx - 2, hy - 26, 64, 26)
    else:
        poly((30, 160, 90), [(hx - 28, hy - 22), (hx + 22, hy - 30), (hx + 58, hy - 22),
                             (hx + 20, hy - 16)])
        line((240, 240, 240), (hx - 26, hy - 22), (hx + 20, hy - 30), 2)
    # cannula across the face
    line((200, 230, 240), (hx + 32, hy + 8), (hx - 12, hy + 4), 2)

    # ---------------- cigarette & smoke ----------------
    cig_a, cig_b = (hx + 26, hy + 18), (hx + 52, hy + 14)
    line(OUT, cig_a, cig_b, 6)
    line((250, 250, 250), cig_a, cig_b, 4)
    line((215, 150, 80), cig_a, (hx + 32, hy + 17), 4)
    circ((255, 110, 40), cig_b[0] + 1, cig_b[1], 3, outline=False)
    for i in range(4):
        t = (phase + i / 4) % 1
        sx = cig_b[0] + 6 + math.sin(t * 6 + i) * 8 + t * 10
        sy = cig_b[1] - 10 - t * 70
        r = 5 + t * 9
        a = int(170 * (1 - t))
        puff = pygame.Surface((L(r * 2 + 2), L(r * 2 + 2)), pygame.SRCALPHA)
        pygame.draw.circle(puff, (230, 230, 235, a), (L(r + 1), L(r + 1)), L(r))
        s.blit(puff, (P(sx, sy)[0] - L(r + 1), P(sx, sy)[1] - L(r + 1)))

    out = pygame.transform.smoothscale(s, (W // SS, H // SS))
    return out


_frames = {}
FRAMES = 16


def frame(look, i, height, facing=1):
    """Cached walking frame i (0..FRAMES-1). facing 1 = right, -1 = left."""
    key = (look, i % FRAMES, height, facing)
    if key not in _frames:
        img = _frame(look, (i % FRAMES) / FRAMES, height)
        if facing < 0:
            img = pygame.transform.flip(img, True, False)
        _frames[key] = img
    return _frames[key]


def foot_offset(height, facing=1):
    """Where her feet are inside a frame image."""
    k = height / 330.0
    x = OX * k if facing > 0 else (BOX_W - OX) * k
    return int(x), int(OY * k)


def draw(surf, look, x, y_feet, height, i, facing=1, shadow=True):
    img = frame(look, i, height, facing)
    fx, fy = foot_offset(height, facing)
    if shadow:
        sh, (ox, oy) = gfx.soft_shadow((int(height * 0.9), int(height * 0.08)), 0, 6, 80, True)
        r = sh.get_rect(center=(x - facing * int(height * 0.08), y_feet))
        surf.blit(sh, r)
    surf.blit(img, (x - fx, y_feet - fy))
