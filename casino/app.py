"""The main window, the status bar on top, and switching between rooms."""
import sys

if __name__ == "__main__" and not __package__:
    # Started as "python3 app.py" from inside the casino folder: run it properly.
    import os
    import runpy
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    runpy.run_module("casino.app", run_name="__main__")
    raise SystemExit

import ctypes
import os

import pygame

from . import config as C
from . import paint
from . import ui
from .bank import Bank
from .sound import Sounds


CLIP_MARGIN = 16


class StatusBar:
    AREA = pygame.Rect(0, 0, C.WIDTH, C.STATUS_H + 12)      # with the glow under the meter

    def __init__(self, app):
        self.app = app
        self.shown = float(app.bank.credits)
        y, h = 10, C.STATUS_H - 20
        self.b_lucky = ui.Button((790, y, 180, h), "LUCKY", app.toggle_lucky,
                                 color=(40, 120, 70), size=30, sub="MODE OFF")
        self.b_lobby = ui.Button((982, y, 150, h), "LOBBY", lambda: app.go("lobby"),
                                 color=(150, 40, 160), size=30)
        self.b_cash = ui.Button((1144, y, 176, h), "CASHIER", lambda: app.go("cashier"),
                                color=(25, 140, 70), size=30)
        self.b_sound = ui.Button((1332, y, 120, h), "SOUND", app.open_sound_menu,
                                 color=(60, 90, 160), size=26, sub="ON")
        self.b_exit = ui.Button((1464, y, 124, h), "EXIT", app.ask_quit,
                                color=(190, 40, 50), size=32)
        self.buttons = [self.b_lucky, self.b_lobby, self.b_cash, self.b_sound, self.b_exit]
        self.bg = None
        # The player's name and credits share one box; touching it switches player.
        self.meter = pygame.Rect(290, 8, 485, C.STATUS_H - 16)
        self._meter_down = False

    def handle(self, ev):
        for b in self.buttons:
            if b.handle(ev, self.app.sounds):
                return True
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and \
                self.meter.collidepoint(ev.pos):
            self._meter_down = True
            return True
        if ev.type == pygame.MOUSEBUTTONUP and ev.button == 1 and self._meter_down:
            self._meter_down = False
            if self.meter.collidepoint(ev.pos):
                self.app.sounds.play("click")
                self.app.switch_player()
            return True
        return False

    def update(self, dt):
        target = self.app.bank.credits
        if self.shown < target:
            step = max(30 * dt, (target - self.shown) * 4 * dt)
            self.shown = min(target, self.shown + step)
            self._tick = getattr(self, "_tick", 0) + dt
            if self._tick > 0.09:
                self._tick = 0
                self.app.sounds.play("coin")
        else:
            self.shown = target
        busy = self.app.scene.busy()
        self.b_lobby.enabled = not busy and self.app.scene_name != "lobby"
        self.b_cash.enabled = not busy and self.app.scene_name != "cashier"
        self.b_exit.enabled = not busy
        self.b_lucky.enabled = not busy
        lucky = self.app.lucky
        self.b_lucky.sub = "MODE ON" if lucky else "MODE OFF"
        self.b_lucky.lit = lucky
        self.b_lucky.color = (40, 160, 80) if lucky else (70, 90, 80)
        self.b_sound.sub = "ON" if self.app.sounds.enabled else "OFF"

    def picture_key(self):
        """Changes whenever the bar's picture does."""
        app = self.app
        hot = self.meter.collidepoint(app.mouse) and not app.scene.busy() and not app.modal
        return (int(self.shown), app.bank.name, hot,
                [paint.button_key(b, app.mouse) for b in self.buttons])

    def draw(self, surf):
        if not surf.get_clip().colliderect(self.AREA):
            return
        if self.bg is None:
            self.bg = ui.vgradient((C.WIDTH, C.STATUS_H), (55, 18, 72), (25, 6, 38))
        surf.blit(self.bg, (0, 0))
        pygame.draw.line(surf, C.GOLD, (0, C.STATUS_H - 2), (C.WIDTH, C.STATUS_H - 2), 4)
        logo = ui.logo(C.STATUS_H - 8)
        if logo:
            surf.blit(logo, (6, 3))
        else:
            ui.text(surf, "Ruthie's Casino", 40, C.GOLD, midleft=(20, C.STATUS_H // 2 - 2),
                    kind="serif", outline=2, outline_color=(90, 30, 0))
        # player name + credit meter (touch it to switch player)
        box = self.meter
        mouse = self.app.mouse
        hot = box.collidepoint(mouse) and not self.app.scene.busy() and not self.app.modal
        if hot:
            ui.glow(surf, box, (255, 240, 120), spread=10, radius=16, strength=110)
        ui.panel(surf, box, color=(20, 10, 40) if hot else (5, 5, 20), border=C.GOLD,
                 radius=14, alpha=255, width=3)
        left = pygame.Rect(box.x + 10, box.y + 4, 210, box.h - 8)
        _person_icon(surf, (left.x + 20, left.centery - 2), C.GOLD)
        name_r = pygame.Rect(left.x + 38, left.y + 2, left.w - 34, 40)
        ui.fit_text(surf, self.app.bank.name, 30, (255, 225, 120), name_r, shadow=False)
        ui.text(surf, "SWITCH PLAYER", 16, (200, 190, 255) if hot else (160, 150, 200),
                center=(name_r.centerx, left.bottom - 13), shadow=False)
        pygame.draw.line(surf, (110, 90, 40), (left.right + 4, box.y + 12),
                         (left.right + 4, box.bottom - 12), 2)
        num = pygame.Rect(left.right + 12, box.y, box.right - left.right - 24, box.h)
        size = 54
        while size > 30 and ui.font(size).size(ui.fmt(self.shown))[0] > num.w:
            size -= 2
        ui.text(surf, ui.fmt(self.shown), size, (90, 255, 120),
                midright=(box.right - 16, box.centery + 1), shadow=False)
        ui.text(surf, "CREDITS", 13, (255, 230, 150), midright=(box.right - 18, box.y + 11),
                shadow=False)
        mouse = self.app.mouse
        for b in self.buttons:
            b.draw(surf, mouse)


_watermark = None


def watermark():
    """A small, faint HoboChocolate mark tucked into the bottom right corner."""
    global _watermark
    if _watermark is None:
        f = ui.font(15, "bold")
        text = f.render("HoboChocolate", True, (244, 234, 224))
        shadow = f.render("HoboChocolate", True, (0, 0, 0))
        img = pygame.Surface((text.get_width() + 2, text.get_height() + 2), pygame.SRCALPHA)
        img.blit(shadow, (1, 1))
        img.blit(text, (0, 0))
        img.set_alpha(120)
        _watermark = (img, img.get_rect(bottomright=(C.WIDTH - 8, C.HEIGHT - 1)))
    return _watermark


def _person_icon(surf, center, color):
    """A little head-and-shoulders symbol for the player box."""
    x, y = center
    pygame.draw.circle(surf, color, (x, y - 9), 9)
    pygame.draw.ellipse(surf, color, (x - 15, y + 3, 30, 22))


def desktop_size():
    """Size of the main monitor; RUTHIE_SCREEN=1366x768 pretends for testing."""
    import os
    fake = os.environ.get("RUTHIE_SCREEN", "")
    if "x" in fake:
        a, b = fake.lower().split("x", 1)
        return int(a), int(b)
    try:
        sizes = pygame.display.get_desktop_sizes()
    except (pygame.error, AttributeError):
        return None
    return sizes[0] if sizes else None


def _sdl_window():
    """The SDL library pygame is using and its window, or (None, None)."""
    import ctypes
    import ctypes.util
    import glob
    import os
    here = os.path.dirname(pygame.__file__)
    names = (glob.glob(os.path.join(here, "SDL2.dll"))
             + glob.glob(os.path.join(here, "*", "libSDL2*.dylib"))
             + glob.glob(os.path.join(os.path.dirname(here), "pygame.libs", "libSDL2-*.so*"))
             + glob.glob(os.path.join(here, ".dylibs", "libSDL2*.dylib"))
             + ["libSDL2-2.0.so.0", ctypes.util.find_library("SDL2") or ""])
    for name in names:
        if not name:
            continue
        try:
            sdl = ctypes.CDLL(name)
            sdl.SDL_GetWindowFromID.restype = ctypes.c_void_p
            sdl.SDL_SetWindowMinimumSize.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
        except (OSError, AttributeError):
            continue
        size = pygame.display.get_window_size()
        w, h = ctypes.c_int(), ctypes.c_int()
        sdl.SDL_GetWindowSize.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_int),
                                          ctypes.POINTER(ctypes.c_int)]
        for wid in range(1, 16):
            handle = sdl.SDL_GetWindowFromID(wid)
            if handle:
                sdl.SDL_GetWindowSize(handle, ctypes.byref(w), ctypes.byref(h))
                if (w.value, h.value) == tuple(size):
                    return sdl, handle
    return None, None


def fit_size(desk, room=0.88):
    """Biggest window with the casino's shape that leaves room for the
    taskbar and title bar. Never bigger than the native 1600x1000."""
    dw, dh = desk
    k = min(1.0, dw * 0.96 / C.WIDTH, dh * room / C.HEIGHT)
    return int(C.WIDTH * k), int(C.HEIGHT * k)


class App:
    def __init__(self, start_scene="lobby"):
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        pygame.display.set_caption("Ruthie's Casino")
        try:
            import os
            icon = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "assets", "icon.png")
            pygame.display.set_icon(pygame.image.load(icon))
        except (pygame.error, OSError):
            pass
        self.bank = Bank()
        # Smooth, any-size scaling (pygame's default only scales by whole
        # numbers, which can't shrink the 1600x1000 casino on a small screen).
        os.environ.setdefault("PYGAME_FORCE_SCALE", "photo")
        flags = pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT), flags)
        # The original pygame can get rounded frames slightly wrong where a redrawn patch
        # cuts through them, so there each patch is drawn a little too big on a spare
        # canvas and only its middle is used. pygame-ce (the web version) gets them right.
        self.canvas = self.screen if getattr(pygame, "IS_CE", False) else self.screen.copy()
        self._fit_window()
        self.clock = pygame.time.Clock()
        self.sounds = Sounds(self.bank.prefs.get("sound", True), self.bank.volumes())
        self.mouse = (0, 0)
        self.time = 0.0
        self.toast = ui.Toast()
        self.scenes = {}
        self.scene = None
        self.scene_name = ""
        self.running = True
        self.modal = None
        self.painter = paint.Painter()
        self.go(start_scene)
        self.status = StatusBar(self)
        if self.bank.prefs.get("fullscreen"):
            self.toggle_fullscreen(save=False)
        if len(self.bank.players) > 1:
            from .players import PlayerPicker
            self.modal = PlayerPicker(self, first_time=True)

    def _fit_window(self):
        """Shrink the window so the whole casino fits on smaller screens.

        The game always draws at 1600x1000 and SCALED stretches it to the
        window, so a smaller window just makes everything proportionally
        smaller (mouse clicks are mapped back automatically)."""
        desk = desktop_size()
        if not desk:
            return
        w, h = fit_size(desk)
        if (w, h) == (C.WIDTH, C.HEIGHT):
            return
        # pygame's SCALED mode won't let the window shrink below 1600x1000,
        # so lower that limit first (straight through SDL), then resize.
        sdl, handle = _sdl_window()
        if sdl is not None:
            try:
                sdl.SDL_SetWindowMinimumSize(handle, 480, 300)
                sdl.SDL_GetRenderer.restype = ctypes.c_void_p
                sdl.SDL_GetRenderer.argtypes = [ctypes.c_void_p]
                sdl.SDL_RenderSetIntegerScale.argtypes = [ctypes.c_void_p, ctypes.c_int]
                renderer = sdl.SDL_GetRenderer(handle)
                if renderer:
                    sdl.SDL_RenderSetIntegerScale(renderer, 0)
            except Exception:
                pass
        try:
            # Keep this Window object alive for good: pygame remembers it and
            # hands it out with window events, so letting it be freed crashes.
            if getattr(self, "_window", None) is None:
                from pygame._sdl2.video import Window
                self._window = Window.from_display_module()
            win = self._window
            win.size = (w, h)
            win.position = ((desk[0] - w) // 2, max(0, (desk[1] - h) // 2 - 20))
        except Exception:
            pass

    def _make(self, name):
        if name == "lobby":
            from .scenes.lobby import Lobby
            return Lobby(self)
        if name == "cashier":
            from .scenes.cashier import Cashier
            return Cashier(self)
        if name == "poker":
            from .scenes.poker import PokerScene
            return PokerScene(self)
        if name == "keno":
            from .scenes.keno import KenoScene
            return KenoScene(self)
        if name == "slots":
            from .scenes.slots import SlotsScene
            return SlotsScene(self)
        if name == "bingo":
            from .scenes.bingo import BingoScene
            return BingoScene(self)
        raise ValueError(name)

    def go(self, name):
        if self.scene is not None and self.scene.busy():
            return
        self.remember()
        if name not in self.scenes:
            self.scenes[name] = self._make(name)
            if hasattr(self.scenes[name], "set_memory"):
                self.scenes[name].set_memory(self.bank.game_memory(name))
        self.scene = self.scenes[name]
        self.scene_name = name
        self.scene.enter()

    def toggle_fullscreen(self, save=True):
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            return
        if not pygame.display.is_fullscreen():
            self._fit_window()
        if save:
            self.bank.set_pref("fullscreen", not self.bank.prefs.get("fullscreen", False))

    def need_credits(self):
        self.toast.show("Visit the CASHIER for more credits", 2.5, (255, 140, 140))
        self.sounds.play("lose")

    @property
    def lucky(self):
        return bool(self.bank.prefs.get("lucky_mode", False))

    def switch_player(self):
        if self.scene.busy():
            self.toast.show("Finish this game first", 2.0, (255, 200, 120))
            return
        from .players import PlayerPicker
        self.modal = PlayerPicker(self)

    def open_sound_menu(self):
        from .sound_menu import SoundMenu
        self.modal = SoundMenu(self)

    def background_sound(self):
        """Music everywhere; the casino floor's ambience in the lobby, and while the Sound
        menu is open so its slider can be heard from any room."""
        self.sounds.background(self.scene_name == "lobby"
                               or getattr(self.modal, "plays_ambience", False))

    def remember(self):
        """Note how every game was left (bets, picks, machine...) for this player."""
        for name, scene in self.scenes.items():
            if hasattr(scene, "get_memory") and not scene.busy():
                self.bank.remember_game(name, scene.get_memory())
        self.bank.save()

    def player_changed(self, announce=True):
        """Bring in the new player's own credits, sound settings and games, as they left them."""
        self.status.shown = float(self.bank.credits)
        self.sounds.enabled = bool(self.bank.prefs.get("sound", True))
        self.sounds.set_volumes(self.bank.volumes())
        if not self.sounds.enabled:
            self.sounds.stop_voices()
        for name, scene in self.scenes.items():
            if hasattr(scene, "set_memory"):
                scene.set_memory(self.bank.game_memory(name))
        if self.scene is not None:
            self.scene.enter()
        if announce:
            self.toast.show(f"Hello, {self.bank.name}!", 2.0, (255, 225, 120))

    def toggle_lucky(self):
        on = not self.lucky
        self.bank.set_pref("lucky_mode", on)
        if on:
            self.toast.show("LUCKY MODE IS ON", 2.0, (120, 255, 150))
        else:
            self.toast.show("Standard rules", 2.0, C.GOLD)

    def ask_quit(self):
        self.modal = ui.Confirm("Leave Ruthie's Casino?", "YES, EXIT", self.quit,
                                detail="Your credits are saved. See you next time!")

    def quit(self):
        self.sounds.stop_background()
        self.remember()
        self.running = False

    def feed(self, ev):
        """Pass one mouse, touch or key event to whatever should have it."""
        if ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.mouse = ev.pos
        # Moving the mouse only matters where something lights up under it, and the
        # rooms notice that themselves. Anything else may change the picture.
        if ev.type != pygame.MOUSEMOTION or self.modal:
            self.painter.touched = True
        if self.modal:
            self.modal.handle(ev, self.sounds)
            if self.modal and self.modal.done:
                self.modal = None
        elif not self.status.handle(ev):
            self.scene.handle(ev)

    def paint(self, dt):
        """Draw what changed since the last frame (see paint.py). True if anything did."""
        parts = self.scene.parts()
        parts["bar"] = (self.status.picture_key(), self.status.AREA)
        if self.toast.time > 0:
            parts["toast"] = ((self.toast.msg, self.toast.color), self.toast.rect().inflate(10, 10))
        if self.modal:
            # A box can blink (BLINK milliseconds) or move all the time (animated).
            blink = getattr(self.modal, "BLINK", 0)
            parts["modal"] = ((id(self.modal), blink and pygame.time.get_ticks() // blink,
                               getattr(self.modal, "animated", False) and self.time), paint.FULL)
        rects = self.painter.dirty(parts, dt)
        for r in rects:
            if self.canvas is self.screen:
                self.screen.set_clip(r)
                self.draw()
            else:
                self.canvas.set_clip(r.inflate(2 * CLIP_MARGIN, 2 * CLIP_MARGIN))
                self.draw()
                self.screen.blit(self.canvas, r, r)
        self.canvas.set_clip(None)
        return bool(rects)

    def draw(self):
        self.scene.draw(self.canvas)
        self.status.draw(self.canvas)
        self.canvas.blit(*watermark())
        if self.modal:
            self.modal.draw(self.canvas, self.mouse)
        self.toast.draw(self.canvas)

    def run(self, max_frames=None, script=None):
        frames = 0
        while self.running:
            dt = min(0.05, self.clock.tick(C.FPS) / 1000.0)
            self.time += dt
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.quit()
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11:
                    self.toggle_fullscreen()
                elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE and \
                        self.bank.prefs.get("fullscreen"):
                    self.toggle_fullscreen()
                else:
                    self.feed(ev)
            if script:
                script(self, frames)
            self.scene.update(dt)
            self.status.update(dt)
            self.background_sound()
            self.toast.update(dt)
            if self.paint(dt):
                pygame.display.flip()
            frames += 1
            if max_frames and frames >= max_frames:
                break
        self.remember()


def main():
    App().run()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
