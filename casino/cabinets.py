"""Lifelike game cabinets for the casino floor, drawn once and cached.

Each style returns the cabinet picture plus where its screen and button deck sit, so the
floor can paint the live screen on top.
"""
import pygame

from . import gfx
from . import ui

STYLES = ["modern", "retro", "tower"]
STYLE_NAMES = {"modern": "Modern Lounge", "retro": "Retro Chrome", "tower": "Curved Tower"}

_cache = {}


def _font_title(surf, label, rect, color=(255, 255, 255), glow=None, size=46):
    if glow:
        g = pygame.Surface(rect.size, pygame.SRCALPHA)
        ui.fit_text(g, label, size, glow, g.get_rect(), shadow=False)
        g = gfx.blur(gfx.blur(g, 3), 2)
        for _ in range(2):
            surf.blit(g, rect)
    ui.fit_text(surf, label, size, color, rect, shadow=True)


def cabinet(style, kind, label, color, w, h):
    key = (style, kind, label, color, w, h)
    if key not in _cache:
        make = {"modern": _modern, "retro": _retro, "tower": _tower}[style]
        _cache[key] = make(kind, label, color, w, h)
    return _cache[key]


# ---------------------------------------------------------------------------
# Option A: Modern Lounge - gloss black body, chrome rails, backlit topper
# ---------------------------------------------------------------------------
def _modern(kind, label, color, w, h):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    dark = (24, 24, 30)
    # body
    body = gfx.round_grad((w, h - 30), [(0, (58, 58, 68)), (0.12, dark), (0.7, (16, 16, 20)),
                                        (1, (8, 8, 10))], 26)
    s.blit(body, (0, 30))
    # side shading for roundness
    side = gfx.grad((w, h - 30), [(0, (0, 0, 0, 150)), (0.08, (0, 0, 0, 0)), (0.92, (0, 0, 0, 0)),
                                  (1, (0, 0, 0, 160))], horizontal=True)
    s.blit(gfx.mask_round(side, 26), (0, 30))
    # chrome rails
    for x in (0, w - 14):
        s.blit(gfx.chrome((14, h - 60), 7), (x, 44))
    # topper: arched, backlit in the game color
    top = pygame.Rect(16, 0, w - 32, 118)
    hi = tuple(min(255, c + 90) for c in color)
    topper = gfx.round_grad(top.size, [(0, hi), (0.45, color), (1, tuple(c // 3 for c in color))],
                            40)
    s.blit(topper, top)
    # light bloom inside the topper
    s.blit(pygame.transform.smoothscale(gfx.glow_spot(80, (255, 255, 255), 120),
                                        (top.w - 20, top.h - 10)), (top.x + 10, top.y + 4))
    _font_title(s, label, top.inflate(-40, -36).move(0, -4), (255, 255, 255),
                glow=(255, 255, 255), size=44)
    s.blit(gfx.gloss(top.size, 40, 70), top)
    pygame.draw.rect(s, (230, 230, 240), top, 3, border_radius=40)
    # LED strip under the topper
    led = pygame.Rect(26, top.bottom + 6, w - 52, 8)
    s.blit(gfx.round_grad(led.size, [(0, hi), (1, color)], 4), led)
    # screen bezel and glass
    scr = pygame.Rect(30, top.bottom + 26, w - 60, 270)
    bez = scr.inflate(20, 20)
    s.blit(gfx.round_grad(bez.size, [(0, (70, 70, 80)), (0.06, (12, 12, 14)), (1, (4, 4, 6))], 16),
           bez)
    pygame.draw.rect(s, (90, 90, 100), bez, 2, border_radius=16)
    # button deck: a shelf that sticks out, with chrome lip
    deck = pygame.Rect(8, scr.bottom + 28, w - 16, 86)
    shelf = gfx.round_grad(deck.size, [(0, (90, 90, 100)), (0.12, (40, 40, 48)), (1, (18, 18, 22))],
                           14)
    gfx.draw_shadow(s, deck, 14, 10, 140, (0, 8))
    s.blit(shelf, deck)
    s.blit(gfx.chrome((deck.w, 8), 4, horizontal=False), (deck.x, deck.bottom - 8))
    # belly glass panel
    belly = pygame.Rect(26, deck.bottom + 14, w - 52, h - deck.bottom - 74)
    if belly.h > 20:
        bp = gfx.round_grad(belly.size, [(0, tuple(c // 2 for c in color)), (1, (10, 10, 14))], 14)
        s.blit(bp, belly)
        ui.fit_text(s, "PLAY", 40, (255, 240, 200), belly.inflate(-40, -10))
        s.blit(gfx.diagonal_sheen(belly.size, 14, 40), belly)
        pygame.draw.rect(s, (110, 110, 120), belly, 2, border_radius=14)
    # base with glow strip
    base = pygame.Rect(4, h - 52, w - 8, 52)
    s.blit(gfx.round_grad(base.size, [(0, (30, 30, 36)), (1, (6, 6, 8))], 12), base)
    strip = pygame.Rect(18, h - 30, w - 36, 6)
    s.blit(gfx.round_grad(strip.size, [(0, hi), (1, color)], 3), strip)
    return {"surf": s, "screen": scr, "deck": deck, "buttons": "pill", "handle": kind == "slots"}


# ---------------------------------------------------------------------------
# Option B: Retro Chrome - candy enamel, heavy chrome, glass belly, coin tray
# ---------------------------------------------------------------------------
def _retro(kind, label, color, w, h):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    hi = tuple(min(255, int(c * 1.3 + 60)) for c in color)
    lo = tuple(max(0, int(c * 0.45)) for c in color)
    # enamel body - horizontal shading makes it look rounded
    body = gfx.round_grad((w, h - 40), [(0, lo), (0.12, color), (0.28, hi), (0.4, color),
                                        (0.85, tuple(int(c * 0.75) for c in color)), (1, lo)], 30,
                          horizontal=True)
    s.blit(body, (0, 40))
    # chrome crown on top
    crown = pygame.Rect(0, 0, w, 130)
    s.blit(gfx.round_grad(crown.size, gfx.chrome_stops((205, 205, 210)), 50, horizontal=True),
           crown)
    glass = crown.inflate(-30, -30)
    s.blit(gfx.round_grad(glass.size, [(0, (255, 250, 230)), (1, (240, 220, 170))], 36), glass)
    _font_title(s, label, glass.inflate(-24, -20), color, glow=None, size=44)
    s.blit(gfx.gloss(glass.size, 36, 110), glass)
    # chrome bands
    for y in (crown.bottom + 4,):
        s.blit(gfx.chrome((w - 10, 12), 6, horizontal=False), (5, y))
    # screen in a chrome frame
    scr = pygame.Rect(32, crown.bottom + 34, w - 64, 260)
    frame = scr.inflate(24, 24)
    s.blit(gfx.round_grad(frame.size, gfx.chrome_stops(), 18, horizontal=False), frame)
    pygame.draw.rect(s, (20, 20, 24), scr.inflate(6, 6), border_radius=10)
    # deck with chrome edge
    deck = pygame.Rect(10, scr.bottom + 30, w - 20, 80)
    gfx.draw_shadow(s, deck, 12, 10, 120, (0, 8))
    s.blit(gfx.round_grad(deck.size, [(0, (250, 245, 235)), (0.2, (225, 215, 200)),
                                      (1, (170, 160, 145))], 12), deck)
    s.blit(gfx.chrome((deck.w, 10), 5, horizontal=False), (deck.x, deck.bottom - 10))
    # glass belly with sunburst art
    belly = pygame.Rect(30, deck.bottom + 14, w - 60, h - deck.bottom - 110)
    if belly.h > 20:
        art = pygame.Surface(belly.size, pygame.SRCALPHA)
        art.fill((255, 240, 205, 255))
        import math
        cx, cy = belly.w // 2, belly.h + 10
        for i in range(18):
            a0 = math.pi + i * math.pi / 18
            a1 = a0 + math.pi / 36
            r = belly.w
            col = color if i % 2 == 0 else (255, 210, 80)
            pygame.draw.polygon(art, col, [(cx, cy), (cx + r * math.cos(a0), cy + r * math.sin(a0)),
                                           (cx + r * math.cos(a1), cy + r * math.sin(a1))])
        art = gfx.mask_round(art, 14)
        s.blit(art, belly)
        ui.fit_text(s, "PLAY", 42, (255, 255, 255), belly.inflate(-40, -10), outline=3,
                    outline_color=lo)
        s.blit(gfx.diagonal_sheen(belly.size, 14, 70), belly)
        s.blit(gfx.round_grad((belly.w + 12, 8), gfx.chrome_stops(), 4, horizontal=False),
               (belly.x - 6, belly.y - 8))
    # coin tray
    tray = pygame.Rect(40, h - 92, w - 80, 46)
    s.blit(gfx.round_grad(tray.size, gfx.chrome_stops((190, 190, 196)), 14, horizontal=False),
           tray)
    inner = tray.inflate(-20, -16)
    s.blit(gfx.round_grad(inner.size, [(0, (40, 40, 44)), (1, (110, 110, 118))], 10), inner)
    # wooden plinth
    base = pygame.Rect(0, h - 40, w, 40)
    s.blit(gfx.wood(base.size, 10), base)
    s.blit(gfx.chrome((w, 6), 3, horizontal=False), (0, h - 42))
    return {"surf": s, "screen": scr, "deck": deck, "buttons": "candy", "handle": kind == "slots"}


# ---------------------------------------------------------------------------
# Option C: Curved Tower - slim graphite tower, tall curved screen, LED frame
# ---------------------------------------------------------------------------
def _tower(kind, label, color, w, h):
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    hi = tuple(min(255, c + 100) for c in color)
    body = gfx.round_grad((w, h), [(0, (20, 22, 28)), (0.15, (70, 74, 84)), (0.3, (44, 46, 54)),
                                   (0.7, (34, 36, 42)), (0.88, (64, 66, 76)), (1, (18, 18, 22))],
                          34, horizontal=True)
    s.blit(body, (0, 0))
    # LED light frame that follows the curved screen
    frame = pygame.Rect(10, 10, w - 20, 470)
    glow = pygame.Surface((w, frame.bottom + 20), pygame.SRCALPHA)
    pygame.draw.rect(glow, (*hi, 200), frame, 10, border_radius=30)
    glow = gfx.blur(glow, 4)
    s.blit(glow, (0, 0))
    pygame.draw.rect(s, hi, frame, 4, border_radius=30)
    # topper strip with the name
    top = pygame.Rect(26, 24, w - 52, 76)
    s.blit(gfx.round_grad(top.size, [(0, (10, 10, 14)), (1, (30, 30, 36))], 18), top)
    _font_title(s, label, top.inflate(-24, -16), hi, glow=color, size=40)
    # big curved screen: darker toward the edges, sheen on the bend
    scr = pygame.Rect(30, top.bottom + 18, w - 60, 350)
    bez = scr.inflate(14, 14)
    s.blit(gfx.round_grad(bez.size, [(0, (6, 6, 8)), (1, (14, 14, 18))], 18), bez)
    # deck
    deck = pygame.Rect(14, frame.bottom + 22, w - 28, 74)
    gfx.draw_shadow(s, deck, 16, 10, 150, (0, 8))
    s.blit(gfx.round_grad(deck.size, [(0, (110, 112, 122)), (0.1, (52, 54, 62)), (1, (24, 24, 30))],
                          16), deck)
    # base with the game color logo light
    base = pygame.Rect(20, deck.bottom + 14, w - 40, h - deck.bottom - 28)
    if base.h > 16:
        s.blit(gfx.round_grad(base.size, [(0, (14, 14, 18)), (1, (34, 34, 40))], 14), base)
        _font_title(s, "PLAY", base.inflate(-60, -8), hi, glow=color, size=38)
    return {"surf": s, "screen": scr, "deck": deck, "buttons": "flat", "handle": kind == "slots",
            "curved": True}


# ---------------------------------------------------------------------------
# Live parts drawn every frame on top of the cached cabinet
# ---------------------------------------------------------------------------
_BTN_COLORS = [(250, 200, 40), (230, 60, 60), (40, 190, 90), (50, 130, 240)]


def draw_overlay(surf, cab, origin, t, lit_index=None):
    """Glass on the screen and the deck buttons. Call after the screen content is drawn."""
    draw_glass(surf, cab, origin)
    draw_deck(surf, cab, origin, lit_index)


def draw_glass(surf, cab, origin):
    ox, oy = origin
    scr = cab["screen"].move(ox, oy)
    key = ("glass", scr.size, cab.get("curved", False))
    if key not in _cache:
        g = pygame.Surface(scr.size, pygame.SRCALPHA)
        if cab.get("curved"):
            edge = gfx.grad(scr.size, [(0, (0, 0, 0, 150)), (0.14, (0, 0, 0, 0)),
                                       (0.86, (0, 0, 0, 0)), (1, (0, 0, 0, 150))], horizontal=True)
            g.blit(edge, (0, 0))
            band = gfx.grad((scr.w // 9, scr.h), [(0, (255, 255, 255, 0)),
                                                   (0.5, (255, 255, 255, 50)),
                                                   (1, (255, 255, 255, 0))], horizontal=True)
            g.blit(band, (int(scr.w * 0.08), 0))
        g.blit(gfx.diagonal_sheen(scr.size, 10, 34), (0, 0))
        _cache[key] = gfx.mask_round(g, 10)
    surf.blit(_cache[key], scr)


def _light(color, size):
    return pygame.transform.smoothscale(gfx.glow_spot(40, color, 150), size)


def draw_deck(surf, cab, origin, lit_index=None):
    ox, oy = origin
    deck = cab["deck"].move(ox, oy)
    style = cab["buttons"]
    n = 4
    bw = (deck.w - 40) // n - 10
    for i in range(n):
        lit = lit_index == i
        col = _BTN_COLORS[i]
        if style == "candy":
            b = pygame.Rect(deck.x + 24 + i * (bw + 10), deck.y + 16, bw, 40)
        elif style == "flat":
            b = pygame.Rect(deck.x + 22 + i * (bw + 10), deck.y + 18, bw, 34)
        else:
            b = pygame.Rect(deck.x + 22 + i * (bw + 10), deck.y + 20, bw, 36)
        k = ("btn", style, b.size, col, lit)
        if k not in _cache:
            if style == "flat":
                img = pygame.Surface(b.size, pygame.SRCALPHA)
                img.blit(gfx.round_grad(b.size, [(0, (18, 18, 22)), (1, (40, 40, 46))], 10), (0, 0))
                bright = tuple(min(255, c + (70 if lit else 0)) for c in col)
                pygame.draw.rect(img, bright, img.get_rect(), 3, border_radius=10)
                inner = img.get_rect().inflate(-14, -14)
                pygame.draw.rect(img, (*bright, 120 if lit else 70), inner, border_radius=6)
                _cache[k] = img
            else:
                c = tuple(min(255, v + 60) for v in col) if lit else col
                _cache[k] = gfx.glossy_button(b.size, c, radius=10 if style == "candy" else None)
        if lit:
            surf.blit(gfx.kept(_light, col, (b.w + 30, b.h + 30)), b.move(-15, -15))
        surf.blit(_cache[k], b)


def draw_handle(surf, cab, origin, t, pull=0.0):
    """Chrome slot handle on the right side of the cabinet."""
    ox, oy = origin
    w = cab["surf"].get_width()
    kx = ox + w - 2
    y0 = oy + cab["screen"].y + 20
    pygame.draw.rect(surf, (60, 60, 66), (kx, y0 + 30, 22, 70), border_radius=8)
    surf.blit(gfx.kept(gfx.chrome, (22, 70), 8, horizontal=True), (kx, y0 + 30))
    top = y0 - 40 + int(170 * pull)
    rod_x = kx + 18
    rod = gfx.kept(gfx.chrome, (10, abs(y0 + 66 - top) + 1), 5, horizontal=True)
    surf.blit(rod, (rod_x - 5, min(top, y0 + 66)))
    ball = gfx.kept(gfx.glossy_button, (44, 44), (210, 25, 35), radius=22)
    surf.blit(ball, (rod_x - 22, top - 22))


# ---------------------------------------------------------------------------
# Full-screen machine fronts for the games themselves: you're sitting at the machine
# ---------------------------------------------------------------------------
def _face_material(style, color, size):
    w, h = size
    if style == "retro":
        hi = tuple(min(255, int(c * 1.3 + 60)) for c in color)
        lo = tuple(max(0, int(c * 0.45)) for c in color)
        s = gfx.grad(size, [(0, lo), (0.05, color), (0.12, hi), (0.2, color),
                            (0.9, tuple(int(c * 0.75) for c in color)), (1, lo)], horizontal=True)
        s.blit(gfx.grad(size, [(0, (255, 255, 255, 40)), (0.3, (0, 0, 0, 0)),
                               (1, (0, 0, 0, 90))]), (0, 0))
        return s
    if style == "tower":
        s = gfx.grad(size, [(0, (24, 26, 32)), (0.1, (66, 70, 80)), (0.25, (42, 44, 52)),
                            (0.75, (34, 36, 42)), (0.9, (62, 64, 74)), (1, (20, 20, 24))],
                     horizontal=True)
        return s
    s = gfx.grad(size, [(0, (52, 52, 62)), (0.15, (24, 24, 30)), (1, (8, 8, 10))])
    return s


def _bezel(s, style, color, r):
    """Frame around one screen."""
    if style == "retro":
        f = r.inflate(28, 28)
        gfx.draw_shadow(s, f, 20, 14, 140, (0, 8))
        s.blit(gfx.round_grad(f.size, gfx.chrome_stops(), 22), f)
        inner = r.inflate(10, 10)
        pygame.draw.rect(s, (16, 16, 20), inner, border_radius=16)
    elif style == "tower":
        f = r.inflate(24, 24)
        hi = tuple(min(255, c + 100) for c in color)
        glow = pygame.Surface((f.w + 60, f.h + 60), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*hi, 190), pygame.Rect(30, 30, f.w, f.h), 10, border_radius=26)
        s.blit(gfx.blur(glow, 5), (f.x - 30, f.y - 30))
        pygame.draw.rect(s, (8, 8, 10), f, border_radius=24)
        pygame.draw.rect(s, hi, f, 3, border_radius=24)
    else:
        f = r.inflate(26, 26)
        gfx.draw_shadow(s, f, 18, 12, 150, (0, 6))
        s.blit(gfx.round_grad(f.size, [(0, (80, 80, 90)), (0.05, (14, 14, 16)), (1, (4, 4, 6))],
                              18), f)
        pygame.draw.rect(s, (120, 120, 130), f, 2, border_radius=18)
        hi = tuple(min(255, c + 90) for c in color)
        led = pygame.Rect(f.x + 30, f.bottom + 6, f.w - 60, 5)
        s.blit(gfx.round_grad(led.size, [(0, hi), (1, color)], 3), led)


def _deck(s, style, r):
    gfx.draw_shadow(s, r, 10, 16, 170, (0, -6))
    if style == "retro":
        s.blit(gfx.round_grad(r.size, [(0, (250, 245, 235)), (0.15, (225, 215, 200)),
                                       (1, (160, 150, 135))], 0), r)
        s.blit(gfx.chrome((r.w, 12), 0, horizontal=False), (r.x, r.y))
    elif style == "tower":
        s.blit(gfx.round_grad(r.size, [(0, (120, 122, 132)), (0.06, (52, 54, 62)),
                                       (1, (20, 20, 26))], 0), r)
    else:
        s.blit(gfx.round_grad(r.size, [(0, (100, 100, 110)), (0.06, (40, 40, 48)),
                                       (1, (12, 12, 16))], 0), r)
        s.blit(gfx.chrome((r.w, 8), 0, horizontal=False), (r.x, r.y))


def machine_front(style, color, screens, deck, fills=None):
    """The whole-screen machine face for a game.

    screens: list of rects that will hold the game's pictures (drawn by the game).
    fills: optional list of (top, bottom) colors to paint each screen's glass.
    """
    key = ("front", style, color, tuple(tuple(r) for r in screens), tuple(deck or ()),
           tuple(fills or ()))
    if key in _cache:
        return _cache[key]
    import pygame as pg
    from . import config as C
    s = pg.Surface((C.WIDTH, C.HEIGHT)).convert()
    s.blit(_face_material(style, color, (C.WIDTH, C.HEIGHT)), (0, 0))
    for i, r in enumerate(screens):
        r = pg.Rect(r)
        _bezel(s, style, color, r)
        if fills and i < len(fills) and fills[i]:
            top, bot = fills[i]
            s.blit(gfx.round_grad(r.size, [(0, top), (1, bot)], 12), r)
    if deck:
        _deck(s, style, pg.Rect(deck))
    _cache[key] = s
    return s


def glass(surf, rect, curved=False, strength=26):
    """Reflections on a screen, drawn over the game's pictures."""
    rect = pygame.Rect(rect)
    key = ("glass2", rect.size, curved, strength)
    if key not in _cache:
        g = pygame.Surface(rect.size, pygame.SRCALPHA)
        g.blit(gfx.diagonal_sheen(rect.size, 12, strength), (0, 0))
        top = gfx.grad((rect.w, max(1, rect.h // 5)), [(0, (255, 255, 255, strength)),
                                                       (1, (255, 255, 255, 0))])
        g.blit(top, (0, 0))
        if curved:
            edge = gfx.grad(rect.size, [(0, (0, 0, 0, 120)), (0.06, (0, 0, 0, 0)),
                                        (0.94, (0, 0, 0, 0)), (1, (0, 0, 0, 120))],
                            horizontal=True)
            g.blit(edge, (0, 0))
        _cache[key] = gfx.mask_round(g, 12)
    surf.blit(_cache[key], rect)
