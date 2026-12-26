"""Shared drawing helpers and big, easy-to-press buttons."""
import os

import pygame

from . import config as C
from . import gfx
from . import paint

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


_words = {}


def words(msg, size, color, kind="bold", ghost=False):
    """Text drawn once and remembered. ghost = the see-through black copy for shadows."""
    key = (msg, size, color, kind, ghost)
    if key not in _words:
        if len(_words) > 1200:
            _words.clear()
        img = font(size, kind).render(msg, True, color)
        if ghost:
            img.set_alpha(110)
        _words[key] = img
    return _words[key]


_fits = {}


def fit_size(msg, size, width, kind="bold"):
    """The biggest size, up to `size`, at which msg is no wider than width."""
    key = (msg, size, width, kind)
    if key not in _fits:
        if len(_fits) > 1200:
            _fits.clear()
        while size > 12 and font(size, kind).size(msg)[0] > width:
            size -= 2
        _fits[key] = size
    return _fits[key]


def lighten(color, amt=40):
    return tuple(min(255, c + amt) for c in color[:3])


def darken(color, amt=40):
    return tuple(max(0, c - amt) for c in color[:3])


def text(surf, msg, size, color, center=None, kind="bold", topleft=None, midleft=None,
         midright=None, shadow=True, outline=0, outline_color=(0, 0, 0)):
    msg, color = str(msg), tuple(color)
    img = words(msg, size, color, kind)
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
        o = words(msg, size, tuple(outline_color), kind)
        for dx in range(-outline, outline + 1, max(1, outline)):
            for dy in range(-outline, outline + 1, max(1, outline)):
                if dx or dy:
                    surf.blit(o, rect.move(dx, dy))
    elif shadow:
        surf.blit(words(msg, size, (0, 0, 0), kind, ghost=True), rect.move(2, 3))
    surf.blit(img, rect)
    return rect


def fit_text(surf, msg, max_size, color, rect, kind="bold", **kw):
    """Draw text as large as fits inside rect (single line)."""
    size = fit_size(str(msg), max_size, rect.width - 10, kind)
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


def _panel_face(size, color, radius):
    s = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(s, color, s.get_rect(), border_radius=radius)
    return s


def panel(surf, rect, color=(25, 20, 60), border=C.GOLD, radius=18, alpha=225, width=4):
    rect = pygame.Rect(rect)
    surf.blit(gfx.kept(_panel_face, rect.size, (*color, alpha), radius), rect)
    if border:
        pygame.draw.rect(surf, border, rect, width, border_radius=radius)


def shade(surf, alpha):
    """Dim the whole screen behind a box or ticket."""
    surf.blit(gfx.kept(_shade, alpha), (0, 0))


def _shade(alpha):
    s = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
    s.fill((0, 0, 0, alpha))
    return s


def glow(surf, rect, color, spread=18, radius=24, strength=120):
    rect = pygame.Rect(rect)
    g = gfx.kept(_glow, rect.size, tuple(color), spread, radius, strength)
    surf.blit(g, (rect.x - spread, rect.y - spread))


def _glow(size, color, spread, radius, strength):
    g = pygame.Surface((size[0] + spread * 2, size[1] + spread * 2), pygame.SRCALPHA)
    for i in range(spread, 0, -3):
        a = int(strength * (1 - i / spread) ** 1.5)
        pygame.draw.rect(g, (*color, a), g.get_rect().inflate(-i * 2 + 6, -i * 2 + 6),
                         border_radius=radius + i)
    return g


def bulbs(surf, rect, t, color_on=(255, 240, 150), color_off=(150, 110, 40), spacing=28,
          r=6, speed=3):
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
        # Every other bulb stays steadily lit; only half of them chase.
        on = i % 2 == 0 or ((i // 2 + phase) % 3 != 0)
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
            if state == "hover":
                base = lighten(base, 25)
            elif state == "lit":
                base = lighten(base, 45)
            self._cache[key] = gfx.fancy_button(self.rect.size, base, radius=self._radius(),
                                                pressed=state == "down", dim=state == "off")
        return self._cache[key]

    def _radius(self):
        return min(self.radius + 8, self.rect.h // 2, self.rect.w // 2)

    def _shadow(self):
        key = ("shadow", self.rect.size)
        if key not in self._cache:
            self._cache[key] = gfx.soft_shadow(self.rect.size, self._radius(), 10, 120)
        return self._cache[key]

    def _glow(self):
        key = ("glow", self.rect.size)
        if key not in self._cache:
            sh, off = gfx.soft_shadow(self.rect.inflate(10, 10).size, self._radius() + 5, 18, 200)
            sh = sh.copy()
            sh.fill((255, 235, 120, 0), special_flags=pygame.BLEND_RGBA_ADD)
            self._cache[key] = (sh, (off[0] - 5, off[1] - 5))
        return self._cache[key]

    def draw(self, surf, mouse=None):
        if not self.visible or not surf.get_clip().colliderect(self.rect.inflate(60, 60)):
            return
        hover = self.enabled and mouse is not None and self.rect.collidepoint(mouse)
        state = "off" if not self.enabled else ("down" if self._pressed and hover else
                                                 "lit" if self.lit else
                                                 "hover" if hover else "up")
        r = self.rect.move(0, 3 if state == "down" else 0)
        sh, (ox, oy) = self._shadow()
        surf.blit(sh, (self.rect.x + ox, self.rect.y + oy + (3 if state == "down" else 6)))
        if self.lit and self.enabled:
            g, (gx, gy) = self._glow()
            surf.blit(g, (r.x + gx, r.y + gy))
        surf.blit(self._face(state), r)
        if hover:
            pygame.draw.rect(surf, (255, 255, 255), r, 3, border_radius=self._radius())
        tc = self.text_color if self.enabled else (215, 215, 220)
        if self.sub:
            top = pygame.Rect(r.x + 11, r.y + 4, r.w - 22, r.h * 0.6)
            words = fit_text(surf, self.label, self.size, tc, top)
            bot = pygame.Rect(r.x + 11, r.y + r.h * 0.55, r.w - 22, r.h * 0.4)
            words = words.union(fit_text(surf, self.sub, int(self.size * 0.55), tc, bot,
                                         kind="bold"))
        else:
            words = fit_text(surf, self.label, self.size, tc, r.inflate(-22, 0))
        self._studs(surf, r, words)

    def _studs(self, surf, r, words):
        """Gold diamonds at the ends of a wide button, where the words leave room."""
        size = max(7, r.h // 11)
        inset = 22 + size
        if r.w < 280 or words.left - r.left < inset + size + 12:
            return
        img = gfx.stud(size, not self.enabled)
        for x in (r.left + inset, r.right - inset):
            surf.blit(img, img.get_rect(center=(x, r.centery)))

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

    unseen = ()         # things the scene remembers that don't show in its picture

    def moment(self):
        """Anything the picture shows that depends on the clock or the mouse (not buttons)."""
        return None

    def picture_key(self):
        """Changes whenever the room's picture does."""
        bank = self.app.bank
        return (self.app.scene_name, self.moment(), paint.state_key(self, self.unseen),
                [paint.button_key(b, self.app.mouse) for b in self.buttons],
                bank.credits, bank.name, repr(bank.stats), self.app.lucky,
                bank.prefs.get("deck_style", 0))

    def parts(self):
        """The room's picture as {name: (key, rect)}; see paint.py."""
        return {"room": (self.picture_key(), paint.FULL)}

    glass_rects = ()

    def draw_buttons(self, surf):
        if self.glass_rects:
            from . import cabinets
            for r in self.glass_rects:
                cabinets.glass(surf, r, curved=C.CABINET_STYLE == "tower")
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

    def rect(self, center=(C.WIDTH // 2, C.HEIGHT // 2)):
        r = pygame.Rect(0, 0, font(54).size(self.msg)[0] + 80, 110)
        r.center = center
        return r

    def draw(self, surf, center=(C.WIDTH // 2, C.HEIGHT // 2)):
        if self.time <= 0:
            return
        r = self.rect(center)
        panel(surf, r, color=(20, 10, 50), alpha=235, border=self.color, width=5)
        text(surf, self.msg, 54, self.color, center=r.center)


_logo = {}


def logo(height):
    """The Ruthie's Casino sign (assets/logo.png) scaled to a height; None if missing."""
    if height not in _logo:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "assets", "logo.png")
        try:
            img = pygame.image.load(path).convert_alpha()
            w = int(img.get_width() * height / img.get_height())
            _logo[height] = pygame.transform.smoothscale(img, (w, height))
        except (pygame.error, OSError):
            _logo[height] = None
    return _logo[height]


class Confirm:
    """A big yes/no box in the middle of the screen."""

    def __init__(self, question, yes_label, on_yes, no_label="NO, STAY", detail=""):
        self.question = question
        self.detail = detail
        self.on_yes = on_yes
        self.box = pygame.Rect(0, 0, 900, 420)
        self.box.center = (C.WIDTH // 2, C.HEIGHT // 2 + 20)
        self.done = False
        b = self.box
        self.b_yes = Button((b.x + 60, b.bottom - 150, 370, 110), yes_label, self._yes,
                            color=(190, 40, 50), size=40)
        self.b_no = Button((b.right - 430, b.bottom - 150, 370, 110), no_label, self._no,
                           color=(25, 140, 70), size=40)

    def _yes(self):
        self.done = True
        self.on_yes()

    def _no(self):
        self.done = True

    def handle(self, ev, sounds=None):
        for b in (self.b_yes, self.b_no):
            if b.handle(ev, sounds):
                return True
        return True  # nothing behind the box can be touched

    def draw(self, surf, mouse):
        shade(surf, 150)
        panel(surf, self.box, color=(40, 15, 60), border=C.GOLD, radius=28, alpha=250, width=5)
        text(surf, self.question, 52, C.WHITE, center=(self.box.centerx, self.box.y + 80))
        if self.detail:
            wrap_text(surf, self.detail, 32, (255, 230, 170),
                      pygame.Rect(self.box.x + 40, self.box.y + 120, self.box.w - 80, 110))
        self.b_yes.draw(surf, mouse)
        self.b_no.draw(surf, mouse)
