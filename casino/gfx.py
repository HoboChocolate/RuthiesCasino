"""Shading helpers for a more lifelike look: soft shadows, chrome, glass and gloss.

Everything here is drawn once and cached by the caller, so it costs nothing per frame.
"""
import pygame


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(len(a)))


def grad(size, stops, horizontal=False):
    """A gradient with any number of (position 0..1, color) stops."""
    w, h = int(size[0]), int(size[1])
    surf = pygame.Surface((max(1, w), max(1, h)), pygame.SRCALPHA)
    n = w if horizontal else h
    stops = sorted(stops, key=lambda s: s[0])
    for i in range(max(1, n)):
        t = i / max(1, n - 1)
        for k in range(len(stops) - 1):
            p0, c0 = stops[k]
            p1, c1 = stops[k + 1]
            if p0 <= t <= p1:
                c = lerp(c0, c1, (t - p0) / max(1e-6, p1 - p0))
                break
        else:
            c = stops[0][1] if t < stops[0][0] else stops[-1][1]
        if len(c) == 3:
            c = (*c, 255)
        if horizontal:
            pygame.draw.line(surf, c, (i, 0), (i, h - 1))
        else:
            pygame.draw.line(surf, c, (0, i), (w - 1, i))
    return surf


def mask_round(surf, radius):
    """Clip a surface to a rounded rectangle."""
    w, h = surf.get_size()
    m = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.rect(m, (255, 255, 255, 255), m.get_rect(), border_radius=int(radius))
    out = surf.copy()
    out.blit(m, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return out


def mask_shape(surf, shape):
    """Clip surf to the alpha of shape (same size)."""
    out = surf.copy()
    out.blit(shape, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return out


def round_grad(size, stops, radius, horizontal=False):
    return mask_round(grad(size, stops, horizontal), radius)


def blur(surf, amount=4):
    """Cheap soft blur: shrink then grow."""
    w, h = surf.get_size()
    amount = max(1, int(amount))
    small = pygame.transform.smoothscale(surf, (max(1, w // amount), max(1, h // amount)))
    return pygame.transform.smoothscale(small, (w, h))


_shadows = {}


def soft_shadow(size, radius, spread=20, alpha=150, ellipse=False):
    """A blurred dark shape for drop shadows. Returns (surface, offset). Cached."""
    key = (int(size[0]), int(size[1]), int(radius), spread, alpha, ellipse)
    if key not in _shadows:
        _shadows[key] = _soft_shadow(size, radius, spread, alpha, ellipse)
    s, off = _shadows[key]
    return s, off


def _soft_shadow(size, radius, spread, alpha, ellipse):
    w, h = int(size[0]) + spread * 2, int(size[1]) + spread * 2
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    r = pygame.Rect(spread, spread, size[0], size[1])
    if ellipse:
        pygame.draw.ellipse(s, (0, 0, 0, alpha), r)
    else:
        pygame.draw.rect(s, (0, 0, 0, alpha), r, border_radius=int(radius))
    return blur(blur(s, max(2, spread // 3)), 2), (-spread, -spread)


def draw_shadow(surf, rect, radius=20, spread=20, alpha=150, offset=(0, 10), ellipse=False):
    rect = pygame.Rect(rect)
    sh, (ox, oy) = soft_shadow(rect.size, radius, spread, alpha, ellipse)
    surf.blit(sh, (rect.x + ox + offset[0], rect.y + oy + offset[1]))


def glow_spot(radius, color, alpha=160):
    """A round soft light."""
    d = radius * 2
    s = pygame.Surface((d, d), pygame.SRCALPHA)
    steps = max(4, radius // 2)
    for i in range(steps, 0, -1):
        t = i / steps
        a = int(alpha * (1 - t) ** 1.6)
        pygame.draw.circle(s, (*color[:3], a), (radius, radius), int(radius * t))
    return s


def chrome_stops(base=(200, 205, 215)):
    """Brushed-chrome look across a rail."""
    hi = tuple(min(255, c + 50) for c in base)
    lo = tuple(max(0, c - 110) for c in base)
    mid = tuple(max(0, c - 40) for c in base)
    return [(0.0, lo), (0.18, hi), (0.32, base), (0.55, mid), (0.72, (255, 255, 255)),
            (0.86, base), (1.0, lo)]


def chrome(size, radius=8, horizontal=True, base=(200, 205, 215)):
    return round_grad(size, chrome_stops(base), radius, horizontal=horizontal)


def gloss(size, radius=12, strength=90, top_only=True):
    """A glassy highlight that sits on top of screens and buttons."""
    w, h = int(size[0]), int(size[1])
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    hh = int(h * (0.48 if top_only else 1.0))
    band = grad((w, hh), [(0, (255, 255, 255, strength)), (1, (255, 255, 255, 8))])
    s.blit(band, (0, 0))
    return mask_round(s, radius)


def diagonal_sheen(size, radius=12, strength=55):
    """A slanted reflection band, like light across glass."""
    w, h = int(size[0]), int(size[1])
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    pts = [(int(w * 0.10), 0), (int(w * 0.38), 0), (int(w * 0.02), h), (int(-w * 0.26), h)]
    pygame.draw.polygon(s, (255, 255, 255, strength), pts)
    pts2 = [(int(w * 0.46), 0), (int(w * 0.52), 0), (int(w * 0.16), h), (int(w * 0.10), h)]
    pygame.draw.polygon(s, (255, 255, 255, strength // 2), pts2)
    return mask_round(blur(s, 3), radius)


def bevel(surf, rect, radius, light=(255, 255, 255, 90), dark=(0, 0, 0, 110), width=3):
    """A thin highlight on the top edge and shade on the bottom edge."""
    rect = pygame.Rect(rect)
    hi = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(hi, light, hi.get_rect(), width, border_radius=int(radius))
    top = pygame.Surface(rect.size, pygame.SRCALPHA)
    top.blit(hi, (0, 0))
    cut = pygame.Surface((rect.w, rect.h // 2), pygame.SRCALPHA)
    cut.fill((0, 0, 0, 0))
    top.fill((0, 0, 0, 0), pygame.Rect(0, rect.h // 2, rect.w, rect.h - rect.h // 2))
    surf.blit(top, rect)
    lo = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(lo, dark, lo.get_rect(), width, border_radius=int(radius))
    lo.fill((0, 0, 0, 0), pygame.Rect(0, 0, rect.w, rect.h // 2))
    surf.blit(lo, rect)


def glossy_button(size, color, radius=None, pressed=False, dim=False):
    """A modern pill button: smooth gradient, inner gloss, soft edge. Returns a surface."""
    w, h = int(size[0]), int(size[1])
    radius = h // 2 if radius is None else radius
    c = color
    if dim:
        g = int(sum(c) / 3)
        c = (g * 0.6 + 50, g * 0.6 + 50, g * 0.6 + 58)
        c = tuple(int(v) for v in c)
    hi = tuple(min(255, int(v * 1.25 + 40)) for v in c)
    lo = tuple(max(0, int(v * 0.55)) for v in c)
    stops = [(0, hi), (0.5, c), (1, lo)] if not pressed else [(0, lo), (0.5, c), (1, hi)]
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    rim = round_grad((w, h), [(0, tuple(max(0, int(v * 0.4)) for v in c)),
                              (1, tuple(max(0, int(v * 0.25)) for v in c))], radius)
    s.blit(rim, (0, 0))
    inner = round_grad((w - 6, h - 6), stops, max(2, radius - 3))
    s.blit(inner, (3, 3))
    if not pressed:
        gl = gloss((w - 14, int((h - 6) * 0.9)), max(2, radius - 6), strength=95 if not dim else 40)
        s.blit(gl, (7, 5))
    return s


def wood(size, radius=10, base=(120, 62, 28)):
    import random
    rnd = random.Random(7)
    w, h = int(size[0]), int(size[1])
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    s.fill((*base, 255))
    for y in range(0, h, 2):
        k = rnd.randint(-18, 18)
        c = tuple(max(0, min(255, v + k)) for v in base)
        pygame.draw.line(s, c, (0, y), (w, y + rnd.randint(-2, 2)), 2)
    return mask_round(blur(s, 2), radius)


_balls = {}


def ball(radius, color, band=None):
    """A shiny 3-D ball (keno balls, lottery style). band = white middle stripe color."""
    key = (radius, color, band)
    if key in _balls:
        return _balls[key]
    S = 3
    d = radius * 2 * S
    s = pygame.Surface((d, d), pygame.SRCALPHA)
    c = d // 2
    steps = radius * S
    for i in range(steps, 0, -1):
        t = i / steps
        col = lerp((255, 255, 255), color, min(1, 0.35 + t * 0.9)) if t < 0.5 else \
            lerp(color, tuple(int(v * 0.45) for v in color), (t - 0.5) * 2)
        off = int((1 - t) * steps * 0.35)
        pygame.draw.circle(s, col, (c - off, c - off), i)
    if band:
        bw = int(d * 0.62)
        b = pygame.Surface((d, d), pygame.SRCALPHA)
        pygame.draw.circle(b, (*band, 255), (c, c), bw // 2)
        shade = grad((d, d), [(0, (0, 0, 0, 0)), (0.6, (0, 0, 0, 30)), (1, (0, 0, 0, 120))])
        b.blit(shade, (0, 0), special_flags=pygame.BLEND_RGBA_SUB)
        s.blit(b, (0, 0))
    hl = pygame.Surface((d, d), pygame.SRCALPHA)
    pygame.draw.ellipse(hl, (255, 255, 255, 150), (int(d * 0.22), int(d * 0.1), int(d * 0.36),
                                                   int(d * 0.22)))
    s.blit(blur(hl, 3), (0, 0))
    out = pygame.transform.smoothscale(s, (radius * 2, radius * 2))
    _balls[key] = out
    return out
