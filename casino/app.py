"""The main window, the status bar on top, and switching between rooms."""
import sys

if __name__ == "__main__" and not __package__:
    # Started as "python3 app.py" from inside the casino folder: run it properly.
    import os
    import runpy
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    runpy.run_module("casino.app", run_name="__main__")
    raise SystemExit

import pygame

from . import config as C
from . import ui
from .bank import Bank
from .sound import Sounds


class StatusBar:
    def __init__(self, app):
        self.app = app
        self.shown = float(app.bank.credits)
        y, h = 10, C.STATUS_H - 20
        self.b_lobby = ui.Button((1080, y, 170, h), "LOBBY", lambda: app.go("lobby"),
                                 color=(150, 40, 160), size=32)
        self.b_cash = ui.Button((1262, y, 190, h), "CASHIER", lambda: app.go("cashier"),
                                color=(25, 140, 70), size=32)
        self.b_sound = ui.Button((1464, y, 120, h), "SOUND", self.toggle_sound,
                                 color=(60, 90, 160), size=26, sub="ON")
        self.buttons = [self.b_lobby, self.b_cash, self.b_sound]
        self.bg = None

    def toggle_sound(self):
        s = self.app.sounds
        s.enabled = not s.enabled
        self.app.bank.set_pref("sound", s.enabled)

    def handle(self, ev):
        for b in self.buttons:
            if b.handle(ev, self.app.sounds):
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
        self.b_sound.sub = "ON" if self.app.sounds.enabled else "OFF"

    def draw(self, surf):
        if self.bg is None:
            self.bg = ui.vgradient((C.WIDTH, C.STATUS_H), (70, 20, 90), (35, 8, 50))
        surf.blit(self.bg, (0, 0))
        pygame.draw.line(surf, C.GOLD, (0, C.STATUS_H - 2), (C.WIDTH, C.STATUS_H - 2), 4)
        ui.text(surf, "Ruthie's Casino", 46, C.GOLD, midleft=(28, C.STATUS_H // 2 - 2),
                kind="serif", outline=2, outline_color=(90, 30, 0))
        # credit meter
        box = pygame.Rect(500, 8, 560, C.STATUS_H - 16)
        ui.panel(surf, box, color=(5, 5, 20), border=C.GOLD, radius=14, alpha=255, width=3)
        ui.text(surf, "CREDITS", 26, (255, 230, 150), midleft=(box.x + 18, box.centery),
                shadow=False)
        ui.text(surf, ui.fmt(self.shown), 56, (90, 255, 120),
                midright=(box.right - 20, box.centery + 1), shadow=False)
        mouse = self.app.mouse
        for b in self.buttons:
            b.draw(surf, mouse)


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
        flags = pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT), flags)
        self.clock = pygame.time.Clock()
        self.sounds = Sounds(self.bank.prefs.get("sound", True))
        self.mouse = (0, 0)
        self.time = 0.0
        self.toast = ui.Toast()
        self.scenes = {}
        self.scene = None
        self.scene_name = ""
        self.running = True
        self.go(start_scene)
        self.status = StatusBar(self)
        if self.bank.prefs.get("fullscreen"):
            self.toggle_fullscreen(save=False)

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
        raise ValueError(name)

    def go(self, name):
        if self.scene is not None and self.scene.busy():
            return
        if name not in self.scenes:
            self.scenes[name] = self._make(name)
        self.scene = self.scenes[name]
        self.scene_name = name
        self.scene.enter()

    def toggle_fullscreen(self, save=True):
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            return
        if save:
            self.bank.set_pref("fullscreen", not self.bank.prefs.get("fullscreen", False))

    def need_credits(self):
        self.toast.show("Visit the CASHIER for more credits", 2.5, (255, 140, 140))
        self.sounds.play("lose")

    def quit(self):
        self.bank.save()
        self.running = False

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
                    if ev.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                        self.mouse = ev.pos
                    if not self.status.handle(ev):
                        self.scene.handle(ev)
            if script:
                script(self, frames)
            self.scene.update(dt)
            self.status.update(dt)
            self.toast.update(dt)
            self.scene.draw(self.screen)
            self.status.draw(self.screen)
            self.toast.draw(self.screen)
            pygame.display.flip()
            frames += 1
            if max_frames and frames >= max_frames:
                break
        self.bank.save()


def main():
    App().run()
    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()
