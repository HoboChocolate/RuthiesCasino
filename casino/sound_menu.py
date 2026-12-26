"""The Sound menu: three big sliders and one button that silences everything."""
import pygame

from . import config as C
from . import ui
from .players import _shade

STEP = 10                       # how far one touch of - or + moves a slider


class Slider:
    """A wide track with a big knob. Drag it, touch anywhere along it, or use - and +."""

    def __init__(self, rect, label, hint, color, value, on_change, on_release):
        self.rect = pygame.Rect(rect)
        self.label, self.hint, self.color = label, hint, color
        self.value = value
        self.on_change, self.on_release = on_change, on_release
        self.dragging = False
        r = self.rect
        y = r.bottom - 92
        self.b_less = ui.Button((r.x, y, 104, 88), "", lambda: self._nudge(-STEP),
                                color=color, sound=None)
        self.b_more = ui.Button((r.right - 104, y, 104, 88), "", lambda: self._nudge(STEP),
                                color=color, sound=None)
        self.track = pygame.Rect(r.x + 160, y + 30, r.w - 320, 28)

    def _set(self, value):
        value = max(0, min(100, int(value)))
        if value != self.value:
            self.value = value
            self.on_change(value)

    def _nudge(self, by):
        self._set(self.value + by)
        self.on_release()

    def _drag_to(self, x):
        self._set(round((x - self.track.x) / self.track.w * 20) * 5)

    def handle(self, ev, sounds=None):
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and \
                self.track.inflate(76, 60).collidepoint(ev.pos):
            self.dragging = True
            self._drag_to(ev.pos[0])
            return True
        if self.dragging and ev.type == pygame.MOUSEMOTION:
            self._drag_to(ev.pos[0])
            return True
        if self.dragging and ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            self.dragging = False
            self._drag_to(ev.pos[0])
            self.on_release()
            return True
        return self.b_less.handle(ev, sounds) or self.b_more.handle(ev, sounds)

    def draw(self, surf, mouse, on):
        r, t = self.rect, self.track
        name = ui.text(surf, self.label, 42, C.WHITE if on else (170, 165, 185),
                       midleft=(r.x + 6, r.y + 26))
        ui.text(surf, self.hint, 26, (200, 190, 225), midleft=(name.right + 22, r.y + 29),
                shadow=False)
        ui.text(surf, str(self.value) if self.value else "OFF", 44,
                C.GOLD if on else (170, 165, 185), midright=(r.right - 6, r.y + 26))
        for b, plus in ((self.b_less, False), (self.b_more, True)):
            b.draw(surf, mouse)
            x, y = b.rect.center
            pygame.draw.rect(surf, C.WHITE, (x - 20, y - 5, 40, 10), border_radius=4)
            if plus:
                pygame.draw.rect(surf, C.WHITE, (x - 5, y - 20, 10, 40), border_radius=4)
        knob = (t.x + t.w * self.value // 100, t.centery)
        pygame.draw.rect(surf, (12, 8, 26), t, border_radius=14)
        if self.value:
            fill = pygame.Rect(t.x, t.y, max(28, knob[0] - t.x), t.h)
            pygame.draw.rect(surf, ui.lighten(self.color, 50) if on else (105, 100, 120), fill,
                             border_radius=14)
        pygame.draw.rect(surf, C.GOLD_DARK, t.inflate(6, 6), 3, border_radius=17)
        hot = self.dragging or (mouse is not None and
                                pygame.Vector2(mouse).distance_to(knob) < 38)
        pygame.draw.circle(surf, (12, 8, 26), (knob[0], knob[1] + 4), 38)
        pygame.draw.circle(surf, C.GOLD if on else (150, 145, 160), knob, 37)
        pygame.draw.circle(surf, C.WHITE if hot else C.CREAM if on else (205, 200, 210), knob, 28)


class SoundMenu:
    plays_ambience = True       # so the ambience slider can be heard from any room

    ROWS = [("game", "Game sounds", "wins, buttons and Doris", (40, 110, 220)),
            ("ambience", "Casino ambience", "chimes in the lobby", (150, 40, 160)),
            ("music", "Music", "plays in every room", (25, 140, 70))]

    def __init__(self, app):
        self.app = app
        self.done = False
        self.box = pygame.Rect(0, 0, 1240, 860)
        self.box.center = (C.WIDTH // 2, C.HEIGHT // 2 + 45)
        b = self.box
        self.sliders = []
        for i, (kind, label, hint, color) in enumerate(self.ROWS):
            self.sliders.append(Slider(
                (b.x + 60, b.y + 130 + i * 185, b.w - 120, 150), label, hint, color,
                app.sounds.volumes[kind], lambda v, kind=kind: self._change(kind, v),
                lambda kind=kind: self._released(kind)))
        self.b_all = ui.Button((b.x + 60, b.bottom - 145, 640, 110), "", self._toggle_all,
                               size=40, sound=None)
        self.b_close = ui.Button((b.right - 420, b.bottom - 145, 360, 110), "DONE", self._close,
                                 color=(190, 140, 20), size=44)
        self._label()

    def _label(self):
        on = self.app.sounds.enabled
        self.b_all.label = "TURN ALL SOUND OFF" if on else "TURN SOUND BACK ON"
        self.b_all.color = (190, 40, 50) if on else (25, 140, 70)

    def _set_enabled(self, on):
        s = self.app.sounds
        s.enabled = on
        if not on:
            s.stop_voices()
        self.app.bank.set_pref("sound", on)
        self._label()

    def _toggle_all(self):
        self._set_enabled(not self.app.sounds.enabled)
        self.app.sounds.play("click")

    def _change(self, kind, value):
        self.app.sounds.set_volume(kind, value)
        if value and not self.app.sounds.enabled:
            self._set_enabled(True)     # moving a slider means they want to hear it

    def _released(self, kind):
        if kind == "game":
            self.app.sounds.play("win")     # a sample at the new level
        self._save()

    def _save(self):
        self.app.bank.set_pref("volumes", dict(self.app.sounds.volumes))

    def _close(self):
        self._save()
        self.done = True

    def handle(self, ev, sounds=None):
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self._close()
            return True
        # A slider being dragged keeps the pointer, even when it wanders off the track.
        for part in sorted(self.sliders, key=lambda s: not s.dragging):
            if part.handle(ev, sounds):
                return True
        self.b_all.handle(ev, sounds) or self.b_close.handle(ev, sounds)
        return True  # nothing behind the box can be touched

    def draw(self, surf, mouse):
        _shade(surf)
        ui.panel(surf, self.box, color=(40, 15, 60), border=C.GOLD, radius=30, alpha=250, width=5)
        ui.text(surf, "Sound", 64, C.GOLD, center=(self.box.centerx, self.box.y + 62),
                kind="serif", outline=2, outline_color=(90, 30, 0))
        for s in self.sliders:
            s.draw(surf, mouse, self.app.sounds.enabled)
        self.b_all.draw(surf, mouse)
        self.b_close.draw(surf, mouse)
