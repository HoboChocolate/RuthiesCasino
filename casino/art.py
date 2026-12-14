"""All the pictures, drawn in code: card suits, card faces, card backs and slot symbols."""
import math

import pygame

from . import gfx, ui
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
     "face": (255, 250, 248), "edge": (190, 120, 110), "court": ((210, 95, 130), (140, 45, 85)),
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
# Suits: smooth curves, drawn 4x size and shrunk, with a soft top-to-bottom shine
# ---------------------------------------------------------------------------
def _qbez(p0, p1, p2, n=24):
    """Points along a quadratic curve from p0 to p2, pulled toward p1."""
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c = (1 - t) ** 2, 2 * (1 - t) * t, t * t
        pts.append((a * p0[0] + b * p1[0] + c * p2[0], a * p0[1] + b * p1[1] + c * p2[1]))
    return pts


def _heart_pts(cx, cy, wd, ht, flip=False, n=160):
    """The classic heart curve, fitted to a wd x ht box centred on (cx, cy)."""
    raw = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        raw.append((x, y))
    xs = [p[0] for p in raw]
    ys = [p[1] for p in raw]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    out = []
    for x, y in raw:
        u = (x - x0) / (x1 - x0)
        v = (y - y0) / (y1 - y0)
        if flip:
            v = 1 - v
        out.append((cx + (u - 0.5) * wd, cy + (v - 0.5) * ht))
    return out


def _stem_pts(top_y, half_top, half_bot, bot_y, cx=0.5):
    """A stem that flares out at the foot, with gently curved sides."""
    left = _qbez((cx - half_top, top_y), (cx - half_top * 0.9, bot_y - 0.02),
                 (cx - half_bot, bot_y))
    right = _qbez((cx + half_bot, bot_y), (cx + half_top * 0.9, bot_y - 0.02),
                  (cx + half_top, top_y))
    return left + right


def _draw_suit_big(surf, suit, color, S):
    """Draw one suit in solid color filling an S x S square."""
    def P(pts):
        return [(x * S, y * S) for x, y in pts]

    def circ(x, y, r):
        pygame.draw.circle(surf, color, (x * S, y * S), r * S)

    if suit == "H":
        pygame.draw.polygon(surf, color, P(_heart_pts(0.5, 0.52, 0.94, 0.86)))
    elif suit == "D":
        top, right, bot, left = (0.5, 0.03), (0.86, 0.5), (0.5, 0.97), (0.14, 0.5)
        pts = []
        for a, b in [(top, right), (right, bot), (bot, left), (left, top)]:
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            ctl = (mid[0] + (0.5 - mid[0]) * 0.22, mid[1] + (0.5 - mid[1]) * 0.22)
            pts += _qbez(a, ctl, b)[:-1]
        pygame.draw.polygon(surf, color, P(pts))
    elif suit == "S":
        pygame.draw.polygon(surf, color, P(_heart_pts(0.5, 0.4, 0.92, 0.76, flip=True)))
        pygame.draw.polygon(surf, color, P(_stem_pts(0.56, 0.045, 0.2, 0.97)))
    elif suit == "C":
        r = 0.205
        circ(0.5, 0.25, r)
        circ(0.27, 0.56, r)
        circ(0.73, 0.56, r)
        circ(0.5, 0.5, 0.15)
        pygame.draw.polygon(surf, color, P(_stem_pts(0.52, 0.05, 0.2, 0.97)))


def _shine(size, color):
    """A gentle top-light gradient in the suit's own color."""
    return gfx.grad((size, size), [(0.0, ui.lighten(color, 45)), (0.45, color),
                                   (1.0, ui.darken(color, 35))])


def suit_img(suit, size, color, flat=False):
    def make():
        S = max(4, size) * SS
        big = pygame.Surface((S, S), pygame.SRCALPHA)
        _draw_suit_big(big, suit, (255, 255, 255, 255), S)
        if flat:
            big.fill((*color[:3], 255), special_flags=pygame.BLEND_RGBA_MULT)
        else:
            big.blit(_shine(S, color), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        return pygame.transform.smoothscale(big, (max(1, size), max(1, size)))
    return _cached(("suit", suit, size, tuple(color), flat), make)


# ---------------------------------------------------------------------------
# Card backs (drawn at twice the size and shrunk, so every edge is smooth)
# ---------------------------------------------------------------------------
CARD_SS = 2


def _star_points(cx, cy, r_out, r_in, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _card_blank(w, h, face, edge):
    """White card stock with rounded corners, a faint sheen and a crisp rim."""
    rad = int(w * 0.075)
    stock = gfx.grad((w, h), [(0.0, ui.lighten(face, 10)), (0.55, face),
                              (1.0, ui.darken(face, 14))])
    surf = gfx.mask_round(stock, rad)
    pygame.draw.rect(surf, (*ui.darken(edge, 10), 255), surf.get_rect(),
                     max(2, w // 90), border_radius=rad)
    return surf, rad


def _back_big(st, w, h):
    surf, rad = _card_blank(w, h, (255, 255, 255), (150, 150, 160))
    m = int(w * 0.065)
    inner = surf.get_rect().inflate(-2 * m, -2 * m)
    irad = max(2, rad - m // 2)
    pw, ph = inner.size
    back, c2 = st["back"], st["back2"]
    pat = gfx.grad((pw, ph), [(0.0, ui.lighten(back, 22)), (0.5, back),
                              (1.0, ui.darken(back, 30))])
    line_w = max(2, w // 110)
    kind = st["pattern"]
    lay = pygame.Surface((pw, ph), pygame.SRCALPHA)
    soft = (*c2, 150)
    if kind == "lattice":
        step = max(18, w // 11)
        for x in range(-ph, pw + ph, step):
            pygame.draw.line(lay, soft, (x, 0), (x + ph, ph), line_w)
            pygame.draw.line(lay, soft, (x, ph), (x + ph, 0), line_w)
    elif kind == "circles":
        step = max(24, w // 8)
        for y in range(step // 2, ph + step, step):
            for x in range(step // 2, pw + step, step):
                pygame.draw.circle(lay, soft, (x, y), step // 3, line_w)
                pygame.draw.circle(lay, (*c2, 90), (x, y), step // 9)
    elif kind == "stripes":
        step = max(18, w // 13)
        for x in range(-ph, pw + ph, step * 2):
            pygame.draw.polygon(lay, (0, 0, 0, 45),
                                [(x, 0), (x + step, 0), (x + step + ph, ph), (x + ph, ph)])
            pygame.draw.line(lay, soft, (x, 0), (x + ph, ph), line_w)
    elif kind == "stars":
        step = max(26, w // 6)
        for j, y in enumerate(range(step // 2, ph + step, step)):
            for x in range(step // 2 + (step // 2 if j % 2 else 0), pw + step, step):
                pygame.draw.polygon(lay, (*c2, 200), _star_points(x, y, step * 0.3, step * 0.13))
    elif kind == "sunburst":
        cx, cy = pw / 2, ph / 2
        R = pw + ph
        for i in range(24):
            a1 = i * 2 * math.pi / 24
            a2 = a1 + math.pi / 24
            pygame.draw.polygon(lay, (255, 255, 255, 50),
                                [(cx, cy), (cx + R * math.cos(a1), cy + R * math.sin(a1)),
                                 (cx + R * math.cos(a2), cy + R * math.sin(a2))])
    elif kind == "checks":
        step = max(16, w // 13)
        for y in range(0, ph, step):
            for x in range(0, pw, step):
                if (x // step + y // step) % 2:
                    pygame.draw.rect(lay, (255, 255, 255, 40), (x, y, step, step))
    pat.blit(lay, (0, 0))
    # thin inset frame
    pygame.draw.rect(pat, (*c2, 230), pat.get_rect().inflate(-m, -m), line_w,
                     border_radius=max(2, irad - m // 2))
    # monogram medallion with a soft shadow
    md = int(pw * 0.6)
    mr = pygame.Rect(0, 0, md, md)
    mr.center = (pw // 2, ph // 2)
    gfx.draw_shadow(pat, mr, md // 2, spread=md // 8, alpha=120, offset=(0, md // 20),
                    ellipse=True)
    disc = gfx.grad(mr.size, [(0.0, ui.lighten(back, 30)), (1.0, ui.darken(back, 25))])
    dmask = pygame.Surface(mr.size, pygame.SRCALPHA)
    pygame.draw.ellipse(dmask, (255, 255, 255, 255), dmask.get_rect())
    pat.blit(gfx.mask_shape(disc, dmask), mr)
    pygame.draw.ellipse(pat, c2, mr, max(3, w // 45))
    pygame.draw.ellipse(pat, (*c2, 140), mr.inflate(-md // 7, -md // 7), max(1, w // 140))
    mono = ui.font(max(12, int(pw * 0.27)), "serif").render("RC", True, c2)
    pat.blit(mono, mono.get_rect(center=mr.center))
    surf.blit(gfx.mask_round(pat, irad), inner)
    surf.blit(gfx.gloss((w, h), rad, strength=45), (0, 0))
    return surf


def card_back(style_i, w, h):
    def make():
        st = DECK_STYLES[style_i % len(DECK_STYLES)]
        big = _back_big(st, w * CARD_SS, h * CARD_SS)
        return pygame.transform.smoothscale(big, (w, h))
    return _cached(("back", style_i, w, h), make)


# ---------------------------------------------------------------------------
# Card faces (also drawn at twice the size and shrunk)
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

GOLD = (250, 205, 80)


def _crown(surf, cx, top, wd, color, points=3, jewels=False):
    """A smooth crown: a band with rounded points topped by little balls."""
    h = wd * 0.62
    base = top + h
    band = h * 0.26
    pts = [(cx - wd / 2, base)]
    n = points * 2
    for i in range(n + 1):
        x = cx - wd / 2 + wd * i / n
        y = top + h * 0.18 if i % 2 == 0 else top + h * 0.6
        pts.append((x, y))
    pts.append((cx + wd / 2, base))
    shade = gfx.grad((int(wd) + 2, int(h) + 2), [(0, ui.lighten(color, 40)), (1, ui.darken(color, 45))])
    shape = pygame.Surface(shade.get_size(), pygame.SRCALPHA)
    ox, oy = cx - wd / 2, top
    pygame.draw.polygon(shape, (255, 255, 255, 255), [(x - ox, y - oy) for x, y in pts])
    surf.blit(gfx.mask_shape(shade, shape), (ox, oy))
    br = pygame.Rect(0, 0, int(wd), int(band))
    br.midbottom = (int(cx), int(base))
    pygame.draw.rect(surf, ui.darken(color, 25), br, border_radius=int(band / 3))
    pygame.draw.line(surf, ui.lighten(color, 50), (br.x + band / 3, br.y + 2),
                     (br.right - band / 3, br.y + 2), max(1, int(band / 8)))
    for i in range(0, n + 1, 2):
        x = cx - wd / 2 + wd * i / n
        pygame.draw.circle(surf, ui.lighten(color, 30), (x, top + h * 0.15), max(2, wd * 0.06))
    if jewels:
        for k, col in enumerate([(220, 40, 70), (40, 110, 230), (220, 40, 70)]):
            x = cx - wd / 4 + wd / 4 * k
            pygame.draw.circle(surf, col, (x, br.centery), max(2, band * 0.32))
            pygame.draw.circle(surf, (255, 255, 255), (x - band * 0.1, br.centery - band * 0.1),
                               max(1, band * 0.1))


def _jack_badge(surf, cx, cy, r, color):
    """A gold medallion with a star for the Jack."""
    shade = gfx.grad((int(r * 2) + 2, int(r * 2) + 2),
                     [(0, ui.lighten(color, 45)), (1, ui.darken(color, 50))])
    m = pygame.Surface(shade.get_size(), pygame.SRCALPHA)
    pygame.draw.circle(m, (255, 255, 255, 255), (r + 1, r + 1), r)
    surf.blit(gfx.mask_shape(shade, m), (cx - r - 1, cy - r - 1))
    pygame.draw.circle(surf, ui.lighten(color, 50), (cx, cy), r * 0.82, max(1, int(r * 0.07)))
    pygame.draw.polygon(surf, (255, 250, 230), _star_points(cx, cy + r * 0.04, r * 0.62, r * 0.26))


def _index(st, label, suit, color, w, h):
    """The corner rank and suit, sized big and clear."""
    cw, chh = int(w * 0.22), int(h * 0.3)
    corner = pygame.Surface((cw, chh), pygame.SRCALPHA)
    ten = label == "10"
    fs = int(h * (0.14 if ten else 0.155))
    f = ui.font(fs, "condensed" if ten else "bold")
    r_img = f.render(label, True, color)
    if r_img.get_width() > cw:
        r_img = pygame.transform.smoothscale(r_img, (cw, r_img.get_height()))
    corner.blit(r_img, r_img.get_rect(midtop=(cw // 2, 0)))
    s_img = suit_img(suit, int(w * 0.15), color)
    corner.blit(s_img, s_img.get_rect(midtop=(cw // 2, int(fs * 0.98))))
    return corner


def _face_big(card, st, w, h):
    surf, rad = _card_blank(w, h, st["face"], st["edge"])
    if card == JOKER:
        _joker(surf, st, w, h)
        surf.blit(gfx.gloss((w, h), rad, strength=30), (0, 0))
        return surf
    rank, suit = card
    color = st["suits"][suit]
    corner = _index(st, rank_label(rank), suit, color, w, h)
    pad_x, pad_y = int(w * 0.03), int(h * 0.035)
    surf.blit(corner, (pad_x, pad_y))
    surf.blit(pygame.transform.rotate(corner, 180),
              (w - corner.get_width() - pad_x, h - corner.get_height() - pad_y))
    if rank in PIPS:
        ps = int(w * 0.16)
        x0, x1 = w * 0.355, w * 0.645
        y0, y1 = h * 0.18, h * 0.82
        pip = suit_img(suit, ps, color)
        pip_r = pygame.transform.rotate(pip, 180)
        for px, py in PIPS[rank]:
            x = x0 + (x1 - x0) * px
            y = y0 + (y1 - y0) * py
            img = pip_r if py > 0.5 else pip
            surf.blit(img, img.get_rect(center=(int(x), int(y))))
    elif rank == 14:
        size = int(w * 0.52)
        big = suit_img(suit, size, color)
        sh = suit_img(suit, size, (0, 0, 0), flat=True).copy()
        sh.fill((255, 255, 255, 55), special_flags=pygame.BLEND_RGBA_MULT)
        c = (w // 2, h // 2)
        surf.blit(gfx.blur(sh, max(2, w // 50)), sh.get_rect(center=(c[0] + w // 60, c[1] + w // 30)))
        surf.blit(big, big.get_rect(center=c))
    else:
        _court(surf, st, rank, suit, color, w, h)
    surf.blit(gfx.gloss((w, h), rad, strength=30), (0, 0))
    return surf


def card_face(card, style_i, w, h):
    def make():
        st = DECK_STYLES[style_i % len(DECK_STYLES)]
        big = _face_big(card, st, w * CARD_SS, h * CARD_SS)
        return pygame.transform.smoothscale(big, (w, h))
    return _cached(("face", card, style_i, w, h), make)


def _court(surf, st, rank, suit, color, w, h):
    """A clean, modern court card: framed portrait panel with crown, letter and suit."""
    box = pygame.Rect(int(w * 0.265), int(h * 0.085), int(w * 0.47), int(h * 0.83))
    rr = int(w * 0.045)
    c1, c2 = st["court"]
    panel = gfx.round_grad(box.size, [(0.0, ui.lighten(c1, 25)), (0.5, c1), (1.0, c2)], rr)
    # big faint suit watermark behind the letter
    wm = suit_img(suit, int(box.w * 0.9), (255, 255, 255), flat=True).copy()
    wm.fill((255, 255, 255, 34), special_flags=pygame.BLEND_RGBA_MULT)
    panel.blit(wm, wm.get_rect(center=(box.w // 2, int(box.h * 0.55))))
    surf.blit(panel, box)
    lw = max(2, w // 110)
    pygame.draw.rect(surf, GOLD, box, lw, border_radius=rr)
    pygame.draw.rect(surf, (*ui.lighten(GOLD, 30), 255), box.inflate(-lw * 5, -lw * 5),
                     max(1, lw // 2), border_radius=max(2, rr - lw * 2))
    cx = box.centerx
    if rank == 13:
        _crown(surf, cx, box.top + box.h * 0.07, box.w * 0.58, GOLD, points=3)
    elif rank == 12:
        _crown(surf, cx, box.top + box.h * 0.09, box.w * 0.48, GOLD, points=2, jewels=True)
    else:
        _jack_badge(surf, cx, box.top + box.h * 0.15, box.w * 0.2, GOLD)
    letter = ui.font(int(h * 0.28), "serif")
    label = rank_label(rank)
    sh = letter.render(label, True, (0, 0, 0))
    sh.set_alpha(110)
    t = letter.render(label, True, (255, 255, 255))
    c = (cx, int(box.top + box.h * 0.56))
    surf.blit(gfx.blur(sh, max(2, w // 80)), sh.get_rect(center=(c[0] + w // 90, c[1] + w // 60)))
    surf.blit(t, t.get_rect(center=c))
    badge = pygame.Rect(0, 0, int(w * 0.2), int(w * 0.2))
    badge.center = (cx, int(box.bottom - box.h * 0.13))
    pygame.draw.ellipse(surf, (0, 0, 0, 60), badge.move(0, w // 80))
    pygame.draw.ellipse(surf, (255, 255, 255), badge)
    pygame.draw.ellipse(surf, GOLD, badge, max(2, w // 130))
    si = suit_img(suit, int(badge.w * 0.62), color)
    surf.blit(si, si.get_rect(center=badge.center))


def _joker(surf, st, w, h):
    colors = [(230, 50, 70), (250, 175, 20), (40, 165, 90), (45, 110, 225), (150, 70, 205)]
    cx = w // 2
    base_y = int(h * 0.44)
    # jester hat: three curled flaps, each with a soft gradient and a gold bell
    for dx, col in [(-0.3, colors[0]), (0.0, colors[3]), (0.3, colors[1])]:
        tip = (cx + dx * w, h * 0.13)
        ctrl = (cx + dx * w * 0.35, h * 0.2)
        left = _qbez((cx - w * 0.22, base_y), ctrl, tip, 20)
        right = _qbez(tip, (ctrl[0] + w * 0.08, ctrl[1] + h * 0.08), (cx + w * 0.22, base_y), 20)
        pts = left + right
        bw = int(w) + 2
        shade = gfx.grad((bw, int(h * 0.4)), [(0, ui.lighten(col, 40)), (1, ui.darken(col, 40))])
        m = pygame.Surface(shade.get_size(), pygame.SRCALPHA)
        oy = int(h * 0.08)
        pygame.draw.polygon(m, (255, 255, 255, 255), [(x, y - oy) for x, y in pts])
        surf.blit(gfx.mask_shape(shade, m), (0, oy))
        pygame.draw.circle(surf, ui.darken(GOLD, 40), (tip[0], tip[1] + w * 0.008), w * 0.052)
        pygame.draw.circle(surf, GOLD, tip, w * 0.048)
        pygame.draw.circle(surf, (255, 245, 200), (tip[0] - w * 0.015, tip[1] - w * 0.015), w * 0.014)
    band = pygame.Rect(0, 0, int(w * 0.5), int(h * 0.05))
    band.midtop = (cx, base_y - int(h * 0.02))
    pygame.draw.rect(surf, ui.darken(GOLD, 20), band, border_radius=band.h // 2)
    for i in range(5):
        x = band.x + band.w * (i + 0.5) / 5
        pygame.draw.circle(surf, colors[i], (x, band.centery), band.h * 0.28)
    # face
    fr = int(w * 0.15)
    fc = (cx, int(h * 0.58))
    pygame.draw.circle(surf, (235, 200, 175), (fc[0], fc[1] + w // 80), fr)
    pygame.draw.circle(surf, (255, 228, 205), fc, fr)
    for ex in (-0.06, 0.06):
        pygame.draw.circle(surf, (40, 35, 45), (cx + ex * w, h * 0.555), max(2, w // 45))
    for ex in (-0.09, 0.09):
        pygame.draw.circle(surf, (255, 160, 160), (cx + ex * w, h * 0.595), w * 0.025)
    pygame.draw.circle(surf, (230, 50, 70), (cx, int(h * 0.58)), int(w * 0.028))
    pygame.draw.arc(surf, (60, 40, 40), (cx - w * 0.07, h * 0.575, w * 0.14, h * 0.07),
                    math.pi * 1.05, math.pi * 1.95, max(2, w // 70))
    # vertical JOKER index and WILD banner
    f = ui.font(int(h * 0.085), "bold")
    for i, ch in enumerate("JOKER"):
        img = f.render(ch, True, colors[i])
        surf.blit(img, img.get_rect(center=(int(w * 0.11), int(h * 0.1 + i * h * 0.085))))
    pill = pygame.Rect(0, 0, int(w * 0.5), int(h * 0.11))
    pill.center = (cx, int(h * 0.84))
    surf.blit(gfx.round_grad(pill.size, [(0, (175, 95, 230)), (1, (110, 40, 170))], pill.h // 2), pill)
    t = ui.font(int(h * 0.075), "bold").render("WILD", True, (255, 255, 255))
    surf.blit(t, t.get_rect(center=pill.center))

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
