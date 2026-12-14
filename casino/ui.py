"""Shared drawing helpers and big, easy-to-press buttons."""
import os

import pygame

from . import config as C

_FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu",
              "/usr/share/fonts/TTF"]
_FONT_FILES = {
    "bold": "DejaVuSans-Bold.ttf",
    "regular": "DejaVuSans.ttf",
    "serif": "DejaVuSerif-Bold.ttf",
    "condensed": "DejaVuSansCondensed-Bold.ttf",
}
_fonts = {}


def _font_path(kind):
    name = _FONT_FILES.get(kind, _FONT_FILES["bold"])
    for d in _FONT_DIRS:
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return None


def font(size, kind="bold"):
    key = (size, kind)
    if key not in _fonts:
        path = _font_path(kind)
        if path:
            _fonts[key] = pygame.font.Font(path, size)
        else:
            f = pygame.font.SysFont("dejavusans,arial,liberationsans", size,
                                    bold=kind != "regular")
            _fonts[key] = f
    return _fonts[key]


def lighten(color, amt=40):
    return tuple(min(255, c + amt) for c in color[:3])


def darken(color, amt=40):
    return tuple(max(0, c - amt) for c in color[:3])


def text(surf, msg, size, color, center=None, kind="bold", topleft=None, midleft=None,
         midright=None, shadow=True, outline=0, outline_color=(0, 0, 0)):
    f = font(size, kind)
    img = f.render(str(msg), True, color)
    rect = img.get_rect()
    if center:
        rect.center = center
    elif topleft:
        rect.topleft = topleft
    elif midleft:
        rect.midleft = midleft
    elif midright:
        rect.midright = midright
    if outline:
        o = f.render(str(msg), True, outline_color)
        for dx in range(-outline, outline + 1, max(1, outline)):
            for dy in range(-outline, outline + 1, max(1, outline)):
                if dx or dy:
                    surf.blit(o, rect.move(dx, dy))
    elif shadow:
        sh = f.render(str(msg), True, (0, 0, 0))
        sh.set_alpha(110)
        surf.blit(sh, rect.move(2, 3))
    surf.blit(img, rect)
    return rect


def fit_text(surf, msg, max_size, color, rect, kind="bold", **kw):
    """Draw text as large as fits inside rect (single line)."""
    size = max_size
    while size > 12 and font(size, kind).size(str(msg))[0] > rect.width - 10:
        size -= 2
    return text(surf, msg, size, color, center=rect.center, kind=kind, **kw)


def wrap_text(surf, msg, size, color, rect, kind="bold", line_gap=1.15):
    """Draw text wrapped to fit inside rect, centered."""
    rect = pygame.Rect(rect)
    f = font(size, kind)
    lines, cur = [], ""
    for w in str(msg).split():
        trial = (cur + " " + w).strip()
        if f.size(trial)[0] > rect.w - 10 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = trial
    if cur:
        lines.append(cur)
    lh = int(size * line_gap)
    y = rect.centery - lh * len(lines) / 2 + lh / 2
    for ln in lines:
        text(surf, ln, size, color, center=(rect.centerx, int(y)), kind=kind)
        y += lh


def vgradient(size, top, bottom):
    w, h = size
    surf = pygame.Surface((w, h)).convert()
    for y in range(h):
        t = y / max(1, h - 1)
        c = [int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)]
        pygame.draw.line(surf, c, (0, y), (w, y))
    return surf


def rounded_gradient(size, top, bottom, radius):
    surf = vgradient(size, top, bottom)
    mask = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), mask.get_rect(), border_radius=radius)
    out = pygame.Surface(size, pygame.SRCALPHA)
    out.blit(surf, (0, 0))
    out.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    return out


def panel(surf, rect, color=(25, 20, 60), border=C.GOLD, radius=18, alpha=225, width=4):
    rect = pygame.Rect(rect)
    s = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(s, (*color, alpha), s.get_rect(), border_radius=radius)
    surf.blit(s, rect)
    if border:
        pygame.draw.rect(surf, border, rect, width, border_radius=radius)


def glow(surf, rect, color, spread=18, radius=24, strength=120):
    rect = pygame.Rect(rect)
    g = pygame.Surface((rect.w + spread * 2, rect.h + spread * 2), pygame.SRCALPHA)
    for i in range(spread, 0, -3):
        a = int(strength * (1 - i / spread) ** 1.5)
        pygame.draw.rect(g, (*color, a), g.get_rect().inflate(-i * 2 + 6, -i * 2 + 6),
                         border_radius=radius + i)
    surf.blit(g, (rect.x - spread, rect.y - spread))


def bulbs(surf, rect, t, color_on=(255, 240, 150), color_off=(150, 110, 40), spacing=28,
          r=6, speed=6):
    """Chasing marquee lights around a rectangle."""
    rect = pygame.Rect(rect)
    pts = []
    for x in range(rect.left, rect.right, spacing):
        pts.append((x, rect.top))
    for y in range(rect.top, rect.bottom, spacing):
        pts.append((rect.right, y))
    for x in range(rect.right, rect.left, -spacing):
        pts.append((x, rect.bottom))
    for y in range(rect.bottom, rect.top, -spacing):
        pts.append((rect.left, y))
    phase = int(t * speed)
    for i, p in enumerate(pts):
        on = (i + phase) % 3 != 0
        if on:
            pygame.draw.circle(surf, (255, 255, 220), p, r + 3)
        pygame.draw.circle(surf, color_on if on else color_off, p, r)


def fmt(n):
    return f"{int(n):,}"


class Button:
    """A big rounded button. Calls on_click() when pressed."""

    def __init__(self, rect, label, on_click=None, color=(40, 110, 220), text_color=C.WHITE,
                 size=38, sub=None, enabled=True, sound="click", radius=20):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.color = color
        self.text_color = text_color
        self.size = size
        self.sub = sub
        self.enabled = enabled
        self.visible = True
        self.lit = False
        self.sound = sound
        self.radius = radius
        self._pressed = False
        self._cache = {}

    def _face(self, state):
        key = (state, self.color, self.rect.size)
        if key not in self._cache:
            base = self.color
            if state == "off":
                base = (110, 110, 120)
            elif state == "hover":
                base = lighten(base, 30)
            elif state == "down":
                base = darken(base, 30)
            elif state == "lit":
                base = lighten(base, 55)
            self._cache[key] = rounded_gradient(self.rect.size, lighten(base, 55), darken(base, 25),
                                                self.radius)
        return self._cache[key]

    def draw(self, surf, mouse=None):
        if not self.visible:
            return
        hover = self.enabled and mouse is not None and self.rect.collidepoint(mouse)
        state = "off" if not self.enabled else ("down" if self._pressed and hover else
                                                 "lit" if self.lit else
                                                 "hover" if hover else "up")
        r = self.rect.move(0, 3 if state == "down" else 0)
        shadow = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 90), shadow.get_rect(), border_radius=self.radius)
        surf.blit(shadow, self.rect.move(3, 6))
        if self.lit and self.enabled:
            glow(surf, r, (255, 240, 120), spread=14, radius=self.radius)
        surf.blit(self._face(state), r)
        pygame.draw.rect(surf, (255, 255, 255) if hover else darken(self.color, 60), r, 3,
                         border_radius=self.radius)
        tc = self.text_color if self.enabled else (200, 200, 205)
        if self.sub:
            top = pygame.Rect(r.x, r.y + 4, r.w, r.h * 0.6)
            fit_text(surf, self.label, self.size, tc, top)
            bot = pygame.Rect(r.x, r.y + r.h * 0.55, r.w, r.h * 0.4)
            fit_text(surf, self.sub, int(self.size * 0.55), tc, bot, kind="bold")
        else:
            fit_text(surf, self.label, self.size, tc, r)

    def handle(self, ev, sounds=None):
        """Returns True if the event was used by this button."""
        if not (self.visible and self.enabled):
            return False
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.rect.collidepoint(ev.pos):
            self._pressed = True
            return True
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            was = self._pressed
            self._pressed = False
            if was and self.rect.collidepoint(ev.pos):
                if sounds and self.sound:
                    sounds.play(self.sound)
                if self.on_click:
                    self.on_click()
                return True
        return False


class Scene:
    title = ""

    def __init__(self, app):
        self.app = app
        self.buttons = []

    def enter(self):
        pass

    def handle(self, ev):
        for b in list(self.buttons):
            if b.handle(ev, self.app.sounds):
                return True
        return False

    def update(self, dt):
        pass

    def draw(self, surf):
        pass

    def draw_buttons(self, surf):
        mouse = self.app.mouse
        for b in self.buttons:
            b.draw(surf, mouse)

    def busy(self):
        """True while a hand/spin/draw is in progress (blocks leaving)."""
        return False


class Toast:
    """A big message that floats in the middle for a moment."""

    def __init__(self):
        self.msg = ""
        self.time = 0
        self.color = C.GOLD

    def show(self, msg, secs=2.0, color=C.GOLD):
        self.msg, self.time, self.color = msg, secs, color

    def update(self, dt):
        self.time = max(0, self.time - dt)

    def draw(self, surf, center=(C.WIDTH // 2, C.HEIGHT // 2)):
        if self.time <= 0:
            return
        f = font(54)
        w = f.size(self.msg)[0] + 80
        r = pygame.Rect(0, 0, w, 110)
        r.center = center
        panel(surf, r, color=(20, 10, 50), alpha=235, border=self.color, width=5)
        text(surf, self.msg, 54, self.color, center=r.center)
