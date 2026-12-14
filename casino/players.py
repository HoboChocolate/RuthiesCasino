"""Who's playing? A big, simple screen to pick a player, add a new one or fix a name.

Every player has their own credits, so if Mom steps away and someone else sits down,
they switch to their own name and Mom's credits stay safe.
"""
import pygame

from . import config as C
from . import ui
from .bank import MAX_PLAYERS, NAME_LEN

PLAYER_COLORS = [(200, 60, 120), (40, 110, 220), (25, 140, 90), (210, 120, 20),
                 (130, 60, 190), (20, 140, 150), (190, 50, 50), (90, 110, 40)]


def _shade(surf):
    shade = pygame.Surface((C.WIDTH, C.HEIGHT), pygame.SRCALPHA)
    shade.fill((0, 0, 0, 170))
    surf.blit(shade, (0, 0))


class PlayerPicker:
    """Pick who's playing. Touching a name switches to that player's own credits."""

    def __init__(self, app, first_time=False):
        self.app = app
        self.first_time = first_time
        self.done = False
        self.box = pygame.Rect(0, 0, 1320, 830)
        self.box.center = (C.WIDTH // 2, C.HEIGHT // 2 + 40)
        self._build()

    def _build(self):
        bank = self.app.bank
        b = self.box
        self.player_buttons = []
        for i, p in enumerate(bank.players):
            col, row = i % 2, i // 2
            r = (b.x + 60 + col * 610, b.y + 150 + row * 128, 590, 110)
            btn = ui.Button(r, p["name"], lambda i=i: self._pick(i),
                            color=PLAYER_COLORS[i % len(PLAYER_COLORS)], size=46,
                            sub=f"{ui.fmt(p['credits'])} credits")
            btn.lit = i == bank.current
            self.player_buttons.append(btn)
        y = b.bottom - 140
        self.b_new = ui.Button((b.x + 60, y, 420, 105), "+ NEW PLAYER", self._new,
                               color=(25, 140, 70), size=38)
        self.b_new.enabled = len(bank.players) < MAX_PLAYERS
        self.b_rename = ui.Button((b.x + 510, y, 360, 105), "FIX MY NAME", self._rename,
                                  color=(60, 90, 160), size=34)
        self.b_close = ui.Button((b.right - 420, y, 360, 105),
                                 "LET'S PLAY!" if self.first_time else "CLOSE", self._close,
                                 color=(190, 140, 20) if self.first_time else (150, 40, 160),
                                 size=38)
        self.buttons = self.player_buttons + [self.b_new, self.b_rename, self.b_close]

    def _pick(self, i):
        bank = self.app.bank
        changed = i != bank.current
        self.app.remember()
        bank.switch(i)
        self.done = True
        self.app.player_changed(announce=changed or self.first_time)

    def _new(self):
        self.app.modal = NameEntry(self.app, "Type the new player's name", "",
                                   self._add_done, back=lambda: PlayerPicker(self.app,
                                                                            self.first_time))

    def _add_done(self, name):
        bank = self.app.bank
        self.app.remember()
        if bank.find(name) is not None:
            self.app.toast.show(f"{name} is already a player", 2.0, (255, 200, 120))
            bank.switch(bank.find(name))
        else:
            bank.add_player(name)
        self.app.player_changed(announce=True)

    def _rename(self):
        bank = self.app.bank
        idx = bank.current

        def done(name):
            if not bank.rename(idx, name):
                self.app.toast.show("That name is taken", 2.0, (255, 200, 120))
            self.app.modal = PlayerPicker(self.app, self.first_time)

        self.app.modal = NameEntry(self.app, f"Fix the name for {bank.name}", bank.name, done,
                                   back=lambda: PlayerPicker(self.app, self.first_time))

    def _close(self):
        self.done = True
        if self.first_time:
            self.app.player_changed(announce=True)

    def handle(self, ev, sounds=None):
        for b in self.buttons:
            if b.handle(ev, sounds):
                return True
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
            self._close()
        return True  # nothing behind the box can be touched

    def draw(self, surf, mouse):
        _shade(surf)
        ui.panel(surf, self.box, color=(40, 15, 60), border=C.GOLD, radius=30, alpha=250, width=5)
        ui.text(surf, "Who's playing?", 64, C.GOLD, center=(self.box.centerx, self.box.y + 62),
                kind="serif", outline=2, outline_color=(90, 30, 0))
        ui.text(surf, "Touch your name. Everyone keeps their own credits.", 30,
                (255, 230, 170), center=(self.box.centerx, self.box.y + 116), shadow=False)
        for i, b in enumerate(self.player_buttons):
            if b.lit:
                pygame.draw.rect(surf, C.GOLD, b.rect.inflate(14, 14), 6, border_radius=28)
            b.draw(surf, mouse)
            if b.lit:
                tag = pygame.Rect(0, 0, 150, 36)
                tag.topright = (b.rect.right - 14, b.rect.y - 14)
                pygame.draw.rect(surf, C.GOLD, tag, border_radius=18)
                ui.text(surf, "PLAYING", 22, (60, 25, 0), center=tag.center, shadow=False)
        for b in (self.b_new, self.b_rename, self.b_close):
            b.draw(surf, mouse)


KEY_ROWS = ["1234567890", "QWERTYUIOP", "ASDFGHJKL'", "ZXCVBNM-."]


class NameEntry:
    """Type a name with big on-screen keys (or the real keyboard)."""

    def __init__(self, app, title, start, on_done, back=None):
        self.app = app
        self.title = title
        self.name = start
        self.on_done = on_done
        self.back = back
        self.done = False
        self.box = pygame.Rect(0, 0, 1320, 860)
        self.box.center = (C.WIDTH // 2, C.HEIGHT // 2 + 45)
        self.keys = []
        kw, kh, gap = 108, 92, 12
        for r, row in enumerate(KEY_ROWS):
            total = len(row) * kw + (len(row) - 1) * gap
            x0 = self.box.centerx - total // 2 + (r * 20 if r > 1 else 0)
            y = self.box.y + 270 + r * (kh + gap)
            for k, ch in enumerate(row):
                b = ui.Button((x0 + k * (kw + gap), y, kw, kh), ch,
                              lambda ch=ch: self._type(ch), color=(70, 70, 110), size=44,
                              radius=14)
                self.keys.append(b)
        y = self.box.y + 270 + 4 * (kh + gap) + 6
        bx = self.box.x + 60
        self.b_space = ui.Button((bx + 330, y, 420, 92), "SPACE", lambda: self._type(" "),
                                 color=(70, 70, 110), size=34, radius=14)
        self.b_del = ui.Button((bx + 770, y, 250, 92), "DELETE", self._back_space,
                               color=(190, 90, 30), size=34, radius=14)
        self.b_cancel = ui.Button((bx, y, 310, 92), "CANCEL", self._cancel,
                                  color=(150, 40, 160), size=34, radius=14)
        self.b_ok = ui.Button((bx + 1040, y, 160, 92), "OK", self._ok, color=(25, 140, 70),
                              size=42, radius=14)
        self.buttons = self.keys + [self.b_space, self.b_del, self.b_cancel, self.b_ok]

    def _type(self, ch):
        if len(self.name) >= NAME_LEN:
            return
        if ch == " " and (not self.name or self.name.endswith(" ")):
            return
        # Capitalise the first letter of each word; the rest lower case reads nicely.
        if ch.isalpha():
            ch = ch.upper() if not self.name or self.name[-1] in " -.'" else ch.lower()
        self.name += ch

    def _back_space(self):
        self.name = self.name[:-1]

    def _cancel(self):
        self.done = True
        if self.back:
            self.app.modal = self.back()

    def _ok(self):
        name = self.name.strip()
        if not name:
            self.app.toast.show("Please type a name first", 2.0, (255, 200, 120))
            return
        self.done = True
        self.on_done(name)

    def handle(self, ev, sounds=None):
        for b in self.buttons:
            if b.handle(ev, sounds):
                return True
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_BACKSPACE:
                self._back_space()
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self._ok()
            elif ev.key == pygame.K_ESCAPE:
                self._cancel()
        elif ev.type == pygame.TEXTINPUT:
            for ch in ev.text:
                if ch.isalnum() or ch in " .'-&":
                    self._type(ch.upper() if ch.isalpha() else ch)
        return True

    def draw(self, surf, mouse):
        _shade(surf)
        ui.panel(surf, self.box, color=(40, 15, 60), border=C.GOLD, radius=30, alpha=250, width=5)
        ui.fit_text(surf, self.title, 52, C.WHITE,
                    pygame.Rect(self.box.x + 40, self.box.y + 30, self.box.w - 80, 70))
        field = pygame.Rect(0, 0, 760, 110)
        field.center = (self.box.centerx, self.box.y + 170)
        ui.panel(surf, field, color=(10, 8, 25), border=C.GOLD, radius=18, alpha=255, width=4)
        shown = self.name
        img = ui.font(64, "bold").render(shown or " ", True, (255, 240, 170))
        r = img.get_rect(center=field.center)
        if shown:
            surf.blit(img, r)
        if (pygame.time.get_ticks() // 500) % 2 == 0:
            x = r.right + 6 if shown else field.centerx
            pygame.draw.rect(surf, (255, 240, 170), (x, field.centery - 34, 5, 68))
        for b in self.buttons:
            b.draw(surf, mouse)
