"""Bits of furniture for the casino floor: the baseboard and the old silver ashtray."""
import math
import random

import pygame

from . import gfx

BASEBOARD_H = 46


def baseboard(width):
    """A tall cherry-wood baseboard: a rounded cap, a flat face and a shoe strip at the carpet."""
    h = BASEBOARD_H
    s = pygame.Surface((width, h + 6), pygame.SRCALPHA)
    face = gfx.wood((width, h), 0, (104, 48, 28))
    s.blit(face, (0, 0))
    # light and shade that turn the flat strip into carved moulding
    s.blit(gfx.grad((width, 12), [(0, (255, 214, 160, 150)), (0.4, (255, 200, 140, 50)),
                                  (1, (0, 0, 0, 120))]), (0, 0))
    s.blit(gfx.grad((width, h - 26), [(0, (255, 210, 160, 46)), (1, (0, 0, 0, 50))]), (0, 12))
    s.blit(gfx.grad((width, 14), [(0, (0, 0, 0, 130)), (0.2, (255, 214, 160, 120)),
                                  (0.55, (0, 0, 0, 20)), (1, (0, 0, 0, 170))]), (0, h - 14))
    # where the wood meets the carpet
    s.blit(gfx.grad((width, 6), [(0, (0, 0, 0, 210)), (1, (0, 0, 0, 90))]), (0, h))
    return s


# ---------------------------------------------------------------------------
# The ashtray
# ---------------------------------------------------------------------------
ASH_W, ASH_H = 92, 214       # the cylinder itself, in casino pixels
_PAD = 40
_SS = 3
_ash = None


def _butt(length, burnt, lipstick):
    """One stubbed-out cigarette lying on its side, filter on the left."""
    th = 9 * _SS
    ln = int(length * _SS)
    s = pygame.Surface((ln + 4 * _SS, th), pygame.SRCALPHA)
    filt = int(ln * 0.55)
    round_shade = [(0, (255, 255, 255, 70)), (0.35, (255, 255, 255, 30)), (1, (60, 20, 0, 120))]
    pygame.draw.rect(s, (248, 246, 240), (filt - 4, 0, ln - filt + 4, th),
                     border_radius=th // 3)
    pygame.draw.rect(s, (222, 152, 78), (0, 0, filt, th), border_radius=th // 4)
    rnd = random.Random(length)
    for _ in range(9):
        pygame.draw.circle(s, (188, 116, 52), (rnd.randrange(3, filt - 3), rnd.randrange(3, th - 3)),
                           _SS // 2 + 1)
    pygame.draw.line(s, (206, 170, 90), (filt, 0), (filt, th), _SS)
    if lipstick:
        pygame.draw.rect(s, (205, 40, 80), (0, 0, filt // 2, th), border_radius=th // 4)
    if burnt:
        pygame.draw.rect(s, (74, 68, 66), (ln - 3 * _SS, 0, 5 * _SS, th), border_radius=th // 3)
        pygame.draw.rect(s, (150, 146, 142), (ln, _SS, 3 * _SS, th - 2 * _SS),
                         border_radius=th // 3)
    shade = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    shade.blit(gfx.grad(s.get_size(), round_shade), (0, 0))
    clip = pygame.mask.from_surface(s).to_surface(setcolor=(255, 255, 255, 255),
                                                  unsetcolor=(0, 0, 0, 0))
    s.blit(gfx.mask_shape(shade, clip), (0, 0))
    return s


def _make_ashtray():
    k = _SS
    w, h, pad = ASH_W * k, ASH_H * k, _PAD * k
    ry = 17 * k                                  # how far the round top opens toward us
    s = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    x, top, bot = pad, pad + ry, pad + h - ry
    cx = x + w // 2

    # polished steel: hard bright and dark streaks, the way a chrome tube looks
    body = pygame.Rect(x, top, w, bot - top)
    steel = [(0, (58, 60, 68)), (0.07, (150, 154, 164)), (0.16, (246, 248, 252)),
             (0.25, (206, 210, 220)), (0.38, (112, 116, 128)), (0.5, (74, 77, 88)),
             (0.6, (150, 154, 166)), (0.72, (236, 239, 245)), (0.79, (255, 255, 255)),
             (0.88, (150, 154, 164)), (1, (52, 54, 62))]
    tube = gfx.grad((w, h), steel, horizontal=True)
    shape = pygame.Surface((w, h), pygame.SRCALPHA)
    white = (255, 255, 255, 255)
    pygame.draw.rect(shape, white, (0, ry, w, body.h))
    pygame.draw.ellipse(shape, white, (0, h - 2 * ry, w, 2 * ry))
    # the red carpet glows in the lower half
    tube.blit(gfx.grad((w, h), [(0, (120, 20, 40, 0)), (0.55, (120, 20, 40, 0)),
                                (1, (120, 20, 40, 120))]), (0, 0))

    def ring(y, thick, color):
        """A band round the tube, curved like the tube."""
        pts = [(w * i / 40, y + ry * math.sqrt(1 - (i / 20 - 1) ** 2)) for i in range(41)]
        band = pygame.Surface(tube.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(band, color, pts + [(px, py + thick) for px, py in reversed(pts)])
        tube.blit(band, (0, 0))

    for y in (ry + 16 * k, h - ry - 30 * k):
        ring(y, 2 * k, (40, 42, 50, 190))
        ring(y + 2 * k, 5 * k, (255, 255, 255, 90))
        ring(y + 7 * k, 2 * k, (40, 42, 50, 170))
    ring(h - ry - 10 * k, 14 * k, (24, 24, 28, 255))     # rubber foot
    s.blit(gfx.mask_shape(tube, shape), (x, pad))

    # the rolled rim and the bowl inside it
    rim = pygame.Rect(x - 4 * k, pad - 2 * k, w + 8 * k, 2 * ry + 4 * k)
    for drop, tone in ((6 * k, 0.45), (3 * k, 0.8), (0, 1.0)):
        lip = gfx.grad(rim.size, [(p, tuple(int(v * tone) for v in c)) for p, c in steel],
                       horizontal=True)
        m = pygame.Surface(rim.size, pygame.SRCALPHA)
        pygame.draw.ellipse(m, white, m.get_rect())
        s.blit(gfx.mask_shape(lip, m), rim.move(0, drop))
    pygame.draw.ellipse(s, (255, 255, 255), rim, k)
    bowl = rim.inflate(-14 * k, -9 * k)
    pygame.draw.ellipse(s, (48, 48, 54), bowl)
    sand = bowl.inflate(-4 * k, -4 * k).move(0, k)
    pygame.draw.ellipse(s, (176, 164, 144), sand)
    rnd = random.Random(11)
    for _ in range(420):                                    # sand and spilled ash
        a, d = rnd.random() * 2 * math.pi, math.sqrt(rnd.random()) * 0.95
        g = rnd.choice((110, 140, 190, 215))
        pygame.draw.circle(s, (g, g - 6, g - 16),
                           (sand.centerx + math.cos(a) * d * sand.w / 2,
                            sand.centery + math.sin(a) * d * sand.h / 2), rnd.choice((1, 2, 3)))

    # butts: (across, back-to-front, angle, length, burnt end showing, lipstick)
    # the ones standing up are stubbed out head first, filter in the air
    pile = [(-27, -9, 158, 24, True, False), (-9, -11, 252, 26, False, False),
            (12, -11, 292, 25, False, True), (29, -8, 20, 24, True, False),
            (-34, -2, 298, 25, False, False), (-19, -4, 34, 27, True, True),
            (2, -5, 278, 29, False, False), (18, -4, 150, 26, True, False),
            (34, -1, 244, 25, False, False), (-26, 4, 260, 27, False, False),
            (-7, 3, 168, 27, True, False), (11, 4, 238, 28, False, False),
            (26, 5, 308, 26, False, True), (-15, 8, 12, 26, True, False),
            (5, 10, 284, 25, False, False), (18, 9, 176, 25, True, True)]
    for dx, dy, angle, length, burnt, lipstick in pile:
        img = pygame.transform.rotate(_butt(length, burnt, lipstick), angle)
        lift = img.get_height() // 2 - 5 * k                # upright ones stand in the sand
        r = img.get_rect(center=(cx + dx * k, sand.centery + dy * k - max(0, lift)))
        pygame.draw.ellipse(s, (70, 62, 54, 255), (r.x + k, r.bottom - 4 * k, r.w - 2 * k, 5 * k))
        s.blit(img, r)

    return pygame.transform.smoothscale(s, (ASH_W + 2 * _PAD, ASH_H + 2 * _PAD))


def ashtray():
    """The silver cylinder, drawn once. Its foot sits _PAD above the picture's bottom."""
    global _ash
    if _ash is None:
        _ash = _make_ashtray()
    return _ash


def draw_ashtray(surf, cx, floor_y):
    """Stand the ashtray on the floor with its foot at (cx, floor_y)."""
    gfx.draw_shadow(surf, (cx - ASH_W // 2 - 4, floor_y - 30, ASH_W + 26, 38), 16, 14, 190,
                    (0, 0), ellipse=True)
    surf.blit(ashtray(), (cx - ASH_W // 2 - _PAD, floor_y - ASH_H - _PAD))
