"""Vinnie, the cashier: a heavyset, old-school fella in a pinstripe suit and fedora who
sits in the cage behind his newspaper. Drawn once with soft shading."""
import math

import pygame

from . import gfx

SS = 3
SKIN = (226, 180, 150)
SUIT = (44, 44, 56)
HAT = (58, 50, 46)


def _lt(c, a):
    return tuple(min(255, int(v + a)) for v in c[:3])


def _dk(c, a):
    return tuple(max(0, int(v - a)) for v in c[:3])


# Where Louie is looking: (pupil x, pupil y, how far his upper lids come down).
# Units are his drawing's (300 x 250); the eye whites are 14 x 9.
READING = (0, 2, 0.6)        # eyes down on the racing form
AT_PLAYER = (0, -0.5, 0)     # looking straight out at whoever is at the window


def at_doris(dx):
    """Looking toward Doris: dx from -3 (far to the left on screen) to 3 (far right)."""
    return (max(-3, min(3, dx)), 0.8, 0.15)


# The part of his drawing that holds the brows and eyes, so a new look can be
# pasted over the floor picture without redrawing the whole cage.
EYE_BOX = (124, 45, 52, 24)


def cashier_man(w=300, h=250, page=0, eyes=READING):
    """Returns a surface w x h; his paper sits at the bottom edge (the counter)."""
    W, H = w * SS, h * SS
    s = pygame.Surface((W, H), pygame.SRCALPHA)

    def P(x, y):
        return int(x * SS), int(y * SS)

    def L(v):
        return max(1, int(v * SS))

    def shaded_poly(col, pts, depth=50):
        pp = [P(*p) for p in pts]
        xs, ys = [p[0] for p in pp], [p[1] for p in pp]
        box = pygame.Rect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)
        m = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.polygon(m, (255, 255, 255, 255), [(x - box.x, y - box.y) for x, y in pp])
        g = gfx.grad(box.size, [(0, _dk(col, depth)), (0.5, _lt(col, depth * 0.4)),
                                (1, _dk(col, depth))], horizontal=True)
        g.blit(gfx.grad(box.size, [(0, (255, 255, 255, 25)), (1, (0, 0, 0, 90))]), (0, 0))
        s.blit(gfx.mask_shape(g, m), box)
        pygame.draw.polygon(s, _dk(col, 70), pp, L(1.2))

    def ball(col, x, y, r, outline=True):
        R = L(r)
        b = pygame.Surface((R * 2 + 2, R * 2 + 2), pygame.SRCALPHA)
        steps = max(6, R // 2)
        for i in range(steps, 0, -1):
            t = i / steps
            c = gfx.lerp(_lt(col, 40), _dk(col, 55), t ** 1.4)
            off = int((1 - t) * R * 0.3)
            pygame.draw.circle(b, c, (R + 1 - off, R + 1 - off), int(R * t) + 1)
        m = pygame.Surface(b.get_size(), pygame.SRCALPHA)
        pygame.draw.circle(m, (255, 255, 255, 255), (R + 1, R + 1), R)
        b = gfx.mask_shape(b, m)
        px, py = P(x, y)
        s.blit(b, (px - R - 1, py - R - 1))
        if outline:
            pygame.draw.circle(s, _dk(col, 80), (px, py), R, L(1.1))

    cx = w / 2
    # broad shoulders in a pinstripe suit
    body = [(cx - 112, h), (cx - 104, h - 120), (cx - 70, h - 150), (cx + 70, h - 150),
            (cx + 104, h - 120), (cx + 112, h)]
    shaded_poly(SUIT, body, 30)
    for i in range(-10, 11):
        x = cx + i * 10
        pygame.draw.line(s, (90, 90, 104), P(x, h - 146 + abs(i) * 2), P(x + i * 0.8, h), L(0.8))
    # shirt collar and a fat red tie
    shaded_poly((240, 238, 232), [(cx - 22, h - 150), (cx, h - 126), (cx + 22, h - 150)], 20)
    shaded_poly((170, 20, 30), [(cx - 9, h - 136), (cx + 9, h - 136), (cx + 13, h - 90),
                                (cx - 13, h - 90)], 40)
    # thick neck and big head
    ball(_dk(SKIN, 10), cx, h - 154, 24, outline=False)
    ball(SKIN, cx, h - 186, 38)
    ball(_dk(SKIN, 15), cx - 38, h - 184, 8)
    ball(_dk(SKIN, 15), cx + 38, h - 184, 8)
    # heavy brows, eyes (see LOOKS), five o'clock shadow
    px, py, lid = eyes
    for sgn in (-1, 1):
        ex = cx + sgn * 14
        white = pygame.Rect(P(ex - 7, h - 196), (L(14), L(9)))
        e = pygame.Surface(white.size, pygame.SRCALPHA)
        e.fill((250, 248, 240))
        pygame.draw.circle(e, (50, 35, 25), (L(7 + px), L(4.5 + py)), L(3))
        if lid > 0:   # upper lid comes down when he reads
            ly = L(9 * lid * 0.5)
            e.fill(_dk(SKIN, 12), pygame.Rect(0, 0, white.w, ly))
            pygame.draw.line(e, (90, 60, 50), (0, ly), (white.w, ly), L(1))
        m = pygame.Surface(white.size, pygame.SRCALPHA)
        pygame.draw.ellipse(m, (255, 255, 255, 255), m.get_rect())
        s.blit(gfx.mask_shape(e, m), white)
        drop = lid * 2
        pygame.draw.line(s, (40, 30, 26), P(ex - 10, h - 202 + drop), P(ex + 9, h - 200 - sgn + drop),
                         L(4))
    stubble = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.ellipse(stubble, (60, 50, 50, 70), pygame.Rect(P(cx - 30, h - 180), (L(60), L(40))))
    s.blit(gfx.blur(stubble, 6), (0, 0))
    # fedora
    shaded_poly(HAT, [(cx - 64, h - 214), (cx + 64, h - 214), (cx + 56, h - 206), (cx - 56, h - 206)],
                30)
    shaded_poly(HAT, [(cx - 38, h - 214), (cx - 34, h - 250), (cx - 8, h - 256), (cx, h - 248),
                      (cx + 8, h - 256), (cx + 34, h - 250), (cx + 38, h - 214)], 40)
    pygame.draw.rect(s, (25, 20, 20), pygame.Rect(P(cx - 38, h - 226), (L(76), L(10))))
    # the newspaper, held wide
    paper = pygame.Rect(P(cx - 100, h - 172), (L(200), L(172)))
    pygame.draw.rect(s, (90, 85, 75), paper.move(L(3), L(4)))
    s.blit(gfx.grad(paper.size, [(0, (236, 232, 218)), (0.5, (246, 243, 232)),
                                 (1, (214, 208, 192))], horizontal=True), paper)
    pygame.draw.line(s, (160, 155, 140), (paper.centerx, paper.y), (paper.centerx, paper.bottom),
                     L(1.5))
    f = pygame.font.Font(None, L(20))
    for half, title in ((0, "RACING"), (1, "THE ODDS")):
        x0 = paper.x + half * paper.w // 2
        t = f.render(title, True, (30, 30, 34))
        s.blit(t, t.get_rect(midtop=(x0 + paper.w // 4, paper.y + L(6))))
        pygame.draw.line(s, (30, 30, 34), (x0 + L(8), paper.y + L(24)),
                         (x0 + paper.w // 2 - L(8), paper.y + L(24)), L(1.2))
        for col in range(3):
            for row in range(16):
                y = paper.y + L(32 + row * 8)
                if y > paper.bottom - L(6):
                    break
                x = x0 + L(8 + col * 31)
                ln = L(26 - ((row * 7 + col * 3 + page) % 5) * 3)
                pygame.draw.line(s, (120, 118, 112), (x, y), (x + ln, y), L(1.6))
        # a little photo box
        pygame.draw.rect(s, (150, 146, 136), pygame.Rect(x0 + L(60), paper.y + L(92), L(36), L(26)))
    # chunky hands gripping the paper, with a pinky ring
    for sgn in (-1, 1):
        hx = cx + sgn * 100
        ball(SKIN, hx, h - 112, 13)
        for i in range(3):
            ball(SKIN, hx - sgn * 6, h - 122 + i * 8, 5, outline=False)
    ball((240, 200, 60), cx + 92, h - 100, 3.5)
    # cigar poking out past the paper
    pygame.draw.line(s, (100, 60, 30), P(cx + 30, h - 168), P(cx + 112, h - 176), L(8))
    pygame.draw.line(s, (140, 90, 50), P(cx + 30, h - 170), P(cx + 112, h - 178), L(2))
    pygame.draw.line(s, (170, 160, 150), P(cx + 108, h - 176), P(cx + 114, h - 176), L(8))
    glow = gfx.glow_spot(L(8), (255, 120, 40), 200)
    s.blit(glow, (P(cx + 116, h - 176)[0] - L(8), P(cx + 116, h - 176)[1] - L(8)))
    return pygame.transform.smoothscale(s, (w, h))


def cigar_tip(w=300, h=250):
    return (w / 2 + 116, h - 176)


def smoke(surf, x, y, t):
    """A thin, lazy curl of cigar smoke at (x, y)."""
    for i in range(5):
        k = (t * 0.25 + i / 5) % 1
        sx = x + math.sin(k * 7 + i) * 6 + k * 10
        sy = y - k * 80
        r = int(3 + k * 9)
        a = int(110 * (1 - k))
        p = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(p, (220, 220, 228, a), (r + 1, r + 1), r)
        surf.blit(p, (sx - r, sy - r))
