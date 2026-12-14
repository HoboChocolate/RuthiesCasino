"""All the pictures, drawn in code: card suits, card faces, card backs and slot symbols."""
import math

import pygame

from . import ui
from .games.poker_logic import JOKER, rank_label

SS = 4  # supersampling factor for smooth shapes

BLACK_SUIT = (25, 25, 30)
RED_SUIT = (215, 20, 35)

# ---------------------------------------------------------------------------
# Deck designs
# ---------------------------------------------------------------------------
DECK_STYLES = [
    {"name": "Classic Red", "back": (195, 25, 40), "back2": (255, 225, 225), "pattern": "lattice",
     "face": (255, 255, 255), "edge": (60, 60, 70), "court": ((200, 40, 50), (120, 10, 25)),
     "suits": {"S": BLACK_SUIT, "H": RED_SUIT, "D": RED_SUIT, "C": BLACK_SUIT}},
    {"name": "Royal Blue", "back": (25, 70, 190), "back2": (255, 215, 90), "pattern": "circles",
     "face": (255, 255, 255), "edge": (30, 50, 120), "court": ((60, 110, 230), (20, 40, 130)),
     "suits": {"S": BLACK_SUIT, "H": RED_SUIT, "D": RED_SUIT, "C": BLACK_SUIT}},
    {"name": "Emerald Garden", "back": (20, 130, 80), "back2": (240, 250, 200), "pattern": "stripes",
     "face": (255, 252, 238), "edge": (20, 90, 55), "court": ((40, 160, 100), (10, 80, 45)),
     "suits": {"S": BLACK_SUIT, "H": RED_SUIT, "D": RED_SUIT, "C": BLACK_SUIT}},
    {"name": "Easy-See Four Color", "back": (120, 50, 175), "back2": (255, 230, 120),
     "pattern": "stars", "face": (255, 255, 255), "edge": (90, 40, 130),
     "court": ((150, 80, 210), (70, 25, 120)),
     "suits": {"S": BLACK_SUIT, "H": RED_SUIT, "D": (20, 90, 220), "C": (10, 140, 50)}},
    {"name": "Rose Gold", "back": (225, 110, 140), "back2": (255, 225, 170), "pattern": "sunburst",
     "face": (255, 250, 248), "edge": (190, 120, 110), "court": ((235, 140, 160), (170, 70, 100)),
     "suits": {"S": BLACK_SUIT, "H": RED_SUIT, "D": RED_SUIT, "C": BLACK_SUIT}},
    {"name": "Midnight Gold", "back": (20, 25, 55), "back2": (230, 185, 60), "pattern": "checks",
     "face": (255, 255, 255), "edge": (190, 150, 40), "court": ((40, 50, 110), (15, 20, 50)),
     "suits": {"S": BLACK_SUIT, "H": RED_SUIT, "D": RED_SUIT, "C": BLACK_SUIT}},
]

_cache = {}


def _cached(key, make):
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


# ---------------------------------------------------------------------------
# Suits
# ---------------------------------------------------------------------------
def _draw_suit_big(surf, suit, color, S):
    def P(x, y):
        return (int(x * S), int(y * S))

    def circ(x, y, r):
        pygame.draw.circle(surf, color, P(x, y), int(r * S))

    if suit == "H":
        circ(0.29, 0.33, 0.25)
        circ(0.71, 0.33, 0.25)
        pygame.draw.polygon(surf, color, [P(0.05, 0.42), P(0.5, 0.95), P(0.95, 0.42), P(0.5, 0.3)])
    elif suit == "D":
        pygame.draw.polygon(surf, color, [P(0.5, 0.02), P(0.88, 0.5), P(0.5, 0.98), P(0.12, 0.5)])
    elif suit == "S":
        circ(0.29, 0.6, 0.24)
        circ(0.71, 0.6, 0.24)
        pygame.draw.polygon(surf, color, [P(0.06, 0.55), P(0.5, 0.03), P(0.94, 0.55), P(0.5, 0.72)])
        pygame.draw.polygon(surf, color, [P(0.5, 0.6), P(0.3, 0.98), P(0.7, 0.98)])
    elif suit == "C":
        circ(0.5, 0.27, 0.22)
        circ(0.26, 0.58, 0.22)
        circ(0.74, 0.58, 0.22)
        circ(0.5, 0.52, 0.14)
        pygame.draw.polygon(surf, color, [P(0.5, 0.5), P(0.31, 0.98), P(0.69, 0.98)])


def suit_img(suit, size, color):
    def make():
        S = size * SS
        big = pygame.Surface((S, S), pygame.SRCALPHA)
        _draw_suit_big(big, suit, color, S)
        return pygame.transform.smoothscale(big, (size, size))
    return _cached(("suit", suit, size, color), make)


# ---------------------------------------------------------------------------
# Card backs
# ---------------------------------------------------------------------------
def _star_points(cx, cy, r_out, r_in, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def card_back(style_i, w, h):
    def make():
        st = DECK_STYLES[style_i % len(DECK_STYLES)]
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        rad = int(w * 0.08)
        pygame.draw.rect(surf, (255, 255, 255), surf.get_rect(), border_radius=rad)
        inner = surf.get_rect().inflate(-int(w * 0.09), -int(w * 0.09))
        pat = pygame.Surface(inner.size, pygame.SRCALPHA)
        pygame.draw.rect(pat, st["back"], pat.get_rect(), border_radius=rad // 2)
        c2 = st["back2"]
        pw, ph = inner.size
        kind = st["pattern"]
        if kind == "lattice":
            step = max(12, w // 12)
            for x in range(-ph, pw + ph, step):
                pygame.draw.line(pat, c2, (x, 0), (x + ph, ph), 2)
                pygame.draw.line(pat, c2, (x, ph), (x + ph, 0), 2)
        elif kind == "circles":
            step = max(16, w // 9)
            for y in range(step // 2, ph, step):
                for x in range(step // 2, pw, step):
                    pygame.draw.circle(pat, c2, (x, y), step // 3, 2)
        elif kind == "stripes":
            step = max(12, w // 14)
            for x in range(-ph, pw + ph, step * 2):
                pygame.draw.polygon(pat, ui.darken(st["back"], 25),
                                    [(x, 0), (x + step, 0), (x + step + ph, ph), (x + ph, ph)])
            for x in range(-ph, pw + ph, step * 2):
                pygame.draw.line(pat, c2, (x, 0), (x + ph, ph), 1)
        elif kind == "stars":
            step = max(18, w // 7)
            for j, y in enumerate(range(step // 2, ph, step)):
                for x in range(step // 2 + (step // 2 if j % 2 else 0), pw, step):
                    pygame.draw.polygon(pat, c2, _star_points(x, y, step * 0.3, step * 0.13))
        elif kind == "sunburst":
            cx, cy = pw / 2, ph / 2
            for i in range(24):
                a1 = i * 2 * math.pi / 24
                a2 = a1 + math.pi / 24
                R = pw + ph
                pygame.draw.polygon(pat, ui.lighten(st["back"], 35),
                                    [(cx, cy), (cx + R * math.cos(a1), cy + R * math.sin(a1)),
                                     (cx + R * math.cos(a2), cy + R * math.sin(a2))])
        elif kind == "checks":
            step = max(10, w // 14)
            for y in range(0, ph, step):
                for x in range(0, pw, step):
                    if (x // step + y // step) % 2:
                        pygame.draw.rect(pat, ui.lighten(st["back"], 25), (x, y, step, step))
            pygame.draw.rect(pat, c2, pat.get_rect().inflate(-step, -step), 2, border_radius=6)
        # monogram medallion
        mr = pygame.Rect(0, 0, int(pw * 0.62), int(pw * 0.62))
        mr.center = (pw // 2, ph // 2)
        pygame.draw.ellipse(pat, st["back"], mr.inflate(8, 8))
        pygame.draw.ellipse(pat, c2, mr, max(2, w // 60))
        mono = ui.font(max(12, int(pw * 0.3)), "serif").render("RC", True, c2)
        pat.blit(mono, mono.get_rect(center=mr.center))
        mask = pygame.Surface(inner.size, pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=rad // 2)
        pat.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        surf.blit(pat, inner)
        pygame.draw.rect(surf, (90, 90, 100), surf.get_rect(), 2, border_radius=rad)
        return surf
    return _cached(("back", style_i, w, h), make)


# ---------------------------------------------------------------------------
# Card faces
# ---------------------------------------------------------------------------
PIPS = {
    2: [(0.5, 0), (0.5, 1)],
    3: [(0.5, 0), (0.5, 0.5), (0.5, 1)],
    4: [(0, 0), (1, 0), (0, 1), (1, 1)],
    5: [(0, 0), (1, 0), (0.5, 0.5), (0, 1), (1, 1)],
    6: [(0, 0), (1, 0), (0, 0.5), (1, 0.5), (0, 1), (1, 1)],
    7: [(0, 0), (1, 0), (0.5, 0.25), (0, 0.5), (1, 0.5), (0, 1), (1, 1)],
    8: [(0, 0), (1, 0), (0.5, 0.25), (0, 0.5), (1, 0.5), (0.5, 0.75), (0, 1), (1, 1)],
    9: [(0, 0), (1, 0), (0, 1 / 3), (1, 1 / 3), (0.5, 0.5), (0, 2 / 3), (1, 2 / 3), (0, 1), (1, 1)],
    10: [(0, 0), (1, 0), (0.5, 1 / 6), (0, 1 / 3), (1, 1 / 3), (0, 2 / 3), (1, 2 / 3),
         (0.5, 5 / 6), (0, 1), (1, 1)],
}


def _crown(surf, cx, top, wd, color, jewels=False):
    h = wd * 0.55
    pts = [(cx - wd / 2, top + h), (cx - wd / 2, top + h * 0.25), (cx - wd / 4, top + h * 0.6),
           (cx, top), (cx + wd / 4, top + h * 0.6), (cx + wd / 2, top + h * 0.25),
           (cx + wd / 2, top + h)]
    pygame.draw.polygon(surf, color, pts)
    pygame.draw.polygon(surf, ui.darken(color, 70), pts, 2)
    for x, y in [(cx - wd / 2, top + h * 0.25), (cx, top), (cx + wd / 2, top + h * 0.25)]:
        pygame.draw.circle(surf, (255, 255, 255) if jewels else color, (int(x), int(y)),
                           max(3, int(wd * 0.07)))
    if jewels:
        for x in (cx - wd / 4, cx, cx + wd / 4):
            pygame.draw.circle(surf, (220, 30, 60), (int(x), int(top + h * 0.8)),
                               max(2, int(wd * 0.06)))


def card_face(card, style_i, w, h):
    def make():
        st = DECK_STYLES[style_i % len(DECK_STYLES)]
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        rad = int(w * 0.08)
        pygame.draw.rect(surf, st["face"], surf.get_rect(), border_radius=rad)
        pygame.draw.rect(surf, st["edge"], surf.get_rect(), max(2, w // 70), border_radius=rad)
        if card == JOKER:
            _joker(surf, st, w, h)
            return surf
        rank, suit = card
        color = st["suits"][suit]
        label = rank_label(rank)
        # corner index (big and clear)
        corner = pygame.Surface((int(w * 0.27), int(h * 0.34)), pygame.SRCALPHA)
        fs = int(h * 0.17) if label != "10" else int(h * 0.145)
        r_img = ui.font(fs, "condensed" if label == "10" else "bold").render(label, True, color)
        corner.blit(r_img, r_img.get_rect(midtop=(corner.get_width() // 2, 0)))
        s_img = suit_img(suit, int(w * 0.18), color)
        corner.blit(s_img, s_img.get_rect(midtop=(corner.get_width() // 2, int(fs * 0.95))))
        surf.blit(corner, (int(w * 0.02), int(h * 0.03)))
        surf.blit(pygame.transform.rotate(corner, 180),
                  (w - corner.get_width() - int(w * 0.02), h - corner.get_height() - int(h * 0.03)))
        if rank in PIPS:
            ps = int(w * 0.15)
            x0, x1 = w * 0.37, w * 0.63
            y0, y1 = h * 0.17, h * 0.83
            pip = suit_img(suit, ps, color)
            pip_r = pygame.transform.rotate(pip, 180)
            for px, py in PIPS[rank]:
                x = x0 + (x1 - x0) * px
                y = y0 + (y1 - y0) * py
                img = pip_r if py > 0.5 else pip
                surf.blit(img, img.get_rect(center=(int(x), int(y))))
        elif rank == 14:
            big = suit_img(suit, int(w * 0.5), color)
            surf.blit(big, big.get_rect(center=(w // 2, h // 2)))
        else:
            _court(surf, st, rank, suit, color, w, h)
        return surf
    return _cached(("face", card, style_i, w, h), make)


def _court(surf, st, rank, suit, color, w, h):
    box = pygame.Rect(int(w * 0.29), int(h * 0.1), int(w * 0.42), int(h * 0.8))
    g = ui.rounded_gradient(box.size, st["court"][0], st["court"][1], int(w * 0.05))
    surf.blit(g, box)
    pygame.draw.rect(surf, (235, 190, 60), box, max(2, w // 60), border_radius=int(w * 0.05))
    cx = box.centerx
    gold = (255, 210, 60)
    if rank == 13:
        _crown(surf, cx, box.top + box.h * 0.08, box.w * 0.62, gold)
    elif rank == 12:
        _crown(surf, cx, box.top + box.h * 0.1, box.w * 0.5, gold, jewels=True)
    else:
        pts = _star_points(cx, box.top + box.h * 0.22, box.w * 0.24, box.w * 0.1)
        pygame.draw.polygon(surf, gold, pts)
    letter = ui.font(int(h * 0.3), "serif")
    t = letter.render(rank_label(rank), True, (255, 255, 255))
    sh = letter.render(rank_label(rank), True, (0, 0, 0))
    c = (cx, int(box.top + box.h * 0.58))
    surf.blit(sh, sh.get_rect(center=(c[0] + 3, c[1] + 3)))
    surf.blit(t, t.get_rect(center=c))
    badge = pygame.Rect(0, 0, int(w * 0.24), int(w * 0.24))
    badge.center = (cx, int(box.bottom - box.h * 0.13))
    pygame.draw.ellipse(surf, (255, 255, 255), badge)
    si = suit_img(suit, int(w * 0.17), color)
    surf.blit(si, si.get_rect(center=badge.center))


def _joker(surf, st, w, h):
    colors = [(230, 40, 60), (255, 180, 0), (40, 160, 80), (40, 100, 220), (150, 60, 200)]
    cx = w // 2
    # jester hat
    base_y = int(h * 0.42)
    for i, (dx, col) in enumerate([(-0.22, colors[0]), (0, colors[3]), (0.26, colors[1])]):
        tip = (cx + int(dx * w * 1.1), int(h * 0.1))
        pygame.draw.polygon(surf, col, [(cx - int(w * 0.25), base_y), tip, (cx + int(w * 0.25), base_y)])
        pygame.draw.circle(surf, (255, 215, 60), tip, int(w * 0.05))
    pygame.draw.rect(surf, (255, 215, 60), (cx - int(w * 0.3), base_y - 4, int(w * 0.6), int(h * 0.05)),
                     border_radius=6)
    pygame.draw.circle(surf, (255, 225, 200), (cx, int(h * 0.56)), int(w * 0.15))
    pygame.draw.circle(surf, (230, 40, 60), (cx, int(h * 0.58)), int(w * 0.03))
    for ex in (-0.06, 0.06):
        pygame.draw.circle(surf, (30, 30, 30), (cx + int(ex * w), int(h * 0.53)), max(2, w // 50))
    pygame.draw.arc(surf, (30, 30, 30), (cx - int(w * 0.07), int(h * 0.55), int(w * 0.14),
                                         int(h * 0.07)), math.pi, 2 * math.pi, 3)
    f = ui.font(int(h * 0.11), "bold")
    for i, ch in enumerate("JOKER"):
        img = f.render(ch, True, colors[i])
        surf.blit(img, img.get_rect(center=(int(w * 0.13), int(h * 0.12 + i * h * 0.11))))
    t = ui.font(int(h * 0.09), "bold").render("WILD", True, (150, 60, 200))
    surf.blit(t, t.get_rect(center=(cx, int(h * 0.82))))


# ---------------------------------------------------------------------------
# Slot symbols
# ---------------------------------------------------------------------------
def _seven(s, S, color=(230, 25, 35)):
    f = ui.font(int(S * 0.95), "serif")
    for off, col in [(10, (60, 0, 0)), (0, (255, 215, 60))]:
        img = f.render("7", True, col)
        r = img.get_rect(center=(S // 2 + off // 2, S // 2 + off // 2))
        for dx in (-S // 40, 0, S // 40):
            for dy in (-S // 40, 0, S // 40):
                s.blit(img, r.move(dx, dy))
    img = f.render("7", True, color)
    s.blit(img, img.get_rect(center=(S // 2, S // 2)))


def _bar(s, S, n):
    hgt = S * (0.26 if n == 1 else 0.22 if n == 2 else 0.2)
    gap = S * 0.05
    total = n * hgt + (n - 1) * gap
    y = (S - total) / 2
    colors = {1: (30, 30, 35), 2: (25, 70, 190), 3: (200, 20, 35)}
    for i in range(n):
        r = pygame.Rect(int(S * 0.06), int(y), int(S * 0.88), int(hgt))
        pygame.draw.rect(s, (255, 215, 60), r.inflate(S // 25, S // 25), border_radius=S // 14)
        pygame.draw.rect(s, colors[n], r, border_radius=S // 16)
        f = ui.font(int(hgt * 0.78), "bold")
        t = f.render("BAR", True, (255, 255, 255))
        s.blit(t, t.get_rect(center=r.center))
        y += hgt + gap


def _cherry(s, S):
    stem = (40, 130, 40)
    pygame.draw.line(s, stem, (S * 0.32, S * 0.62), (S * 0.58, S * 0.14), S // 22)
    pygame.draw.line(s, stem, (S * 0.7, S * 0.66), (S * 0.58, S * 0.14), S // 22)
    pygame.draw.ellipse(s, (60, 170, 60), (S * 0.56, S * 0.06, S * 0.32, S * 0.16))
    for cx, cy in [(0.3, 0.7), (0.7, 0.72)]:
        pygame.draw.circle(s, (130, 0, 20), (int(S * cx), int(S * cy)), int(S * 0.2))
        pygame.draw.circle(s, (220, 20, 40), (int(S * cx - S * 0.02), int(S * cy - S * 0.02)),
                           int(S * 0.17))
        pygame.draw.circle(s, (255, 170, 170), (int(S * cx - S * 0.07), int(S * cy - S * 0.08)),
                           int(S * 0.045))


def _lemon(s, S):
    r = pygame.Rect(S * 0.12, S * 0.22, S * 0.76, S * 0.56)
    pygame.draw.polygon(s, (220, 180, 0), [(S * 0.05, S * 0.5), (S * 0.2, S * 0.4),
                                           (S * 0.2, S * 0.6)])
    pygame.draw.polygon(s, (220, 180, 0), [(S * 0.95, S * 0.5), (S * 0.8, S * 0.4),
                                           (S * 0.8, S * 0.6)])
    pygame.draw.ellipse(s, (220, 180, 0), r)
    pygame.draw.ellipse(s, (255, 230, 40), r.inflate(-S * 0.06, -S * 0.06))
    pygame.draw.ellipse(s, (255, 250, 180), (S * 0.3, S * 0.3, S * 0.2, S * 0.1))


def _orange(s, S):
    pygame.draw.circle(s, (210, 100, 0), (S // 2, int(S * 0.54)), int(S * 0.38))
    pygame.draw.circle(s, (255, 150, 20), (S // 2, int(S * 0.54)), int(S * 0.35))
    pygame.draw.circle(s, (255, 200, 120), (int(S * 0.38), int(S * 0.42)), int(S * 0.07))
    pygame.draw.ellipse(s, (40, 150, 50), (S * 0.48, S * 0.08, S * 0.3, S * 0.15))
    pygame.draw.circle(s, (90, 60, 20), (S // 2, int(S * 0.18)), int(S * 0.03))


def _plum(s, S):
    pygame.draw.ellipse(s, (70, 10, 90), (S * 0.15, S * 0.18, S * 0.7, S * 0.72))
    pygame.draw.ellipse(s, (130, 40, 170), (S * 0.18, S * 0.2, S * 0.64, S * 0.66))
    pygame.draw.ellipse(s, (200, 140, 230), (S * 0.3, S * 0.3, S * 0.13, S * 0.2))
    pygame.draw.line(s, (90, 60, 20), (S * 0.5, S * 0.22), (S * 0.56, S * 0.06), S // 25)


def _bell(s, S):
    gold, dark = (255, 205, 40), (170, 120, 0)
    pts = [(S * 0.5, S * 0.1), (S * 0.66, S * 0.18), (S * 0.72, S * 0.45), (S * 0.86, S * 0.75),
           (S * 0.14, S * 0.75), (S * 0.28, S * 0.45), (S * 0.34, S * 0.18)]
    pygame.draw.circle(s, dark, (S // 2, int(S * 0.84)), int(S * 0.09))
    pygame.draw.polygon(s, dark, pts)
    inner = [(x * 0.9 + S * 0.05, y * 0.92 + S * 0.03) for x, y in pts]
    pygame.draw.polygon(s, gold, inner)
    pygame.draw.rect(s, dark, (S * 0.1, S * 0.72, S * 0.8, S * 0.07), border_radius=S // 20)
    pygame.draw.ellipse(s, (255, 245, 190), (S * 0.36, S * 0.22, S * 0.1, S * 0.3))


def _melon(s, S):
    r = pygame.Rect(S * 0.06, S * -0.2, S * 0.88, S * 0.98)
    pygame.draw.ellipse(s, (20, 120, 40), r)
    pygame.draw.ellipse(s, (180, 240, 170), r.inflate(-S * 0.08, -S * 0.08))
    pygame.draw.ellipse(s, (235, 40, 60), r.inflate(-S * 0.14, -S * 0.14))
    pygame.draw.rect(s, (0, 0, 0, 0), (0, 0, S, S * 0.3))
    for x, y in [(0.32, 0.45), (0.5, 0.55), (0.68, 0.45), (0.42, 0.65), (0.58, 0.65), (0.5, 0.4)]:
        pygame.draw.ellipse(s, (20, 20, 20), (S * x - S * 0.02, S * y, S * 0.04, S * 0.06))
    pygame.draw.line(s, (20, 120, 40), (S * 0.06, S * 0.3), (S * 0.94, S * 0.3), S // 30)


def _wild(s, S):
    pts = [(S * 0.5, S * 0.04), (S * 0.96, S * 0.5), (S * 0.5, S * 0.96), (S * 0.04, S * 0.5)]
    pygame.draw.polygon(s, (120, 30, 170), pts)
    inner = [(S * 0.5, S * 0.12), (S * 0.88, S * 0.5), (S * 0.5, S * 0.88), (S * 0.12, S * 0.5)]
    pygame.draw.polygon(s, (255, 215, 60), inner)
    t = ui.font(int(S * 0.32), "bold").render("2X", True, (150, 20, 60))
    s.blit(t, t.get_rect(center=(S // 2, int(S * 0.46))))
    t = ui.font(int(S * 0.13), "bold").render("WILD", True, (90, 20, 130))
    s.blit(t, t.get_rect(center=(S // 2, int(S * 0.68))))


SYMBOL_DRAW = {
    "seven": _seven, "bar1": lambda s, S: _bar(s, S, 1), "bar2": lambda s, S: _bar(s, S, 2),
    "bar3": lambda s, S: _bar(s, S, 3), "cherry": _cherry, "lemon": _lemon, "orange": _orange,
    "plum": _plum, "bell": _bell, "melon": _melon, "wild": _wild,
}


def symbol(name, size):
    def make():
        if name == "blank" or name not in SYMBOL_DRAW:
            return pygame.Surface((size, size), pygame.SRCALPHA)
        if name in ("seven", "bar1", "bar2", "bar3", "wild"):
            # these use text: draw at final size (fonts are already smooth)
            s = pygame.Surface((size, size), pygame.SRCALPHA)
            SYMBOL_DRAW[name](s, size)
            return s
        S = size * 3
        big = pygame.Surface((S, S), pygame.SRCALPHA)
        SYMBOL_DRAW[name](big, S)
        return pygame.transform.smoothscale(big, (size, size))
    return _cached(("sym", name, size), make)


def reel_bg(w, h):
    """A white reel with soft shading at top and bottom, like a curved drum."""
    def make():
        surf = pygame.Surface((w, h)).convert()
        for y in range(h):
            d = abs(y - h / 2) / (h / 2)
            v = int(255 - 120 * d ** 2.2)
            pygame.draw.line(surf, (v, v, min(255, v + 4)), (0, y), (w, y))
        return surf
    return _cached(("reel", w, h), make)
