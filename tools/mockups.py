"""Draw design option sheets: python3 tools/mockups.py OUT_DIR"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from casino import config as C  # noqa: E402

out = sys.argv[1]
C.SAVE_FILE = os.path.join(out, "mock_bank.json")
from casino.app import App  # noqa: E402
from casino import cabinets, gfx, ui  # noqa: E402

app = App(start_scene="lobby")
app.bank.path = C.SAVE_FILE
lobby = app.scene


def sheet_bg():
    s = pygame.Surface((C.WIDTH, C.HEIGHT)).convert()
    s.blit(ui.vgradient((C.WIDTH, 640), (60, 22, 70), (110, 45, 70)), (0, 0))
    s.blit(ui.vgradient((C.WIDTH, 360), (70, 14, 28), (40, 6, 16)), (0, 640))
    return s


def machines_sheet(style, letter, path):
    surf = app.screen
    surf.blit(sheet_bg(), (0, 0))
    ui.text(surf, f"Option {letter}: {cabinets.STYLE_NAMES[style]}", 64, C.GOLD,
            center=(C.WIDTH // 2, 70), kind="serif", outline=2, outline_color=(80, 20, 0))
    kinds = [("poker", "VIDEO POKER", (30, 90, 200)), ("keno", "VIDEO KENO", (130, 50, 190)),
             ("slots", "SLOTS", (210, 40, 50))]
    w, h, gap = 340, 640, 120
    x0 = (C.WIDTH - (3 * w + 2 * gap)) // 2
    for i, (kind, label, color) in enumerate(kinds):
        x, y = x0 + i * (w + gap), 160
        cab = cabinets.cabinet(style, kind, label, color, w, h)
        gfx.draw_shadow(surf, pygame.Rect(x - 10, y + h - 30, w + 20, 40), 20, 24, 170,
                        (0, 0), ellipse=True)
        surf.blit(cab["surf"], (x, y))
        scr = cab["screen"].move(x, y)
        pygame.draw.rect(surf, (20, 40, 70), scr, border_radius=10)
        if kind == "poker":
            lobby._screen_poker(surf, scr, 0.6)
        elif kind == "keno":
            lobby._screen_keno(surf, scr, 0.6)
        else:
            pygame.draw.rect(surf, (255, 250, 235), scr, border_radius=10)
            rw = (scr.w - 40) // 3
            from casino import art
            for k in range(3):
                reel = pygame.Rect(scr.x + 10 + k * (rw + 10), scr.y + 10, rw, scr.h - 20)
                surf.blit(art.reel_bg(*reel.size), reel)
                img = art.symbol("seven", rw - 10)
                surf.blit(img, img.get_rect(center=reel.center))
        cabinets.draw_overlay(surf, cab, (x, y), 0.0, lit_index=i % 4)
        if cab["handle"]:
            cabinets.draw_handle(surf, cab, (x, y), 0.0)
    pygame.image.save(surf, path)


for i, st in enumerate(cabinets.STYLES):
    machines_sheet(st, "ABC"[i], os.path.join(out, f"machines_{'ABC'[i]}_{st}.png"))
print("ok")


def doris_sheet(path):
    from casino import doris
    surf = app.screen
    surf.blit(sheet_bg(), (0, 0))
    ui.text(surf, "Doris: three looks", 64, C.GOLD, center=(C.WIDTH // 2, 70), kind="serif",
            outline=2, outline_color=(80, 20, 0))
    for i, look in enumerate(doris.LOOKS):
        cx = 300 + i * 500
        panel = pygame.Rect(cx - 230, 140, 460, 740)
        ui.panel(surf, panel, color=(255, 240, 220), border=C.GOLD, alpha=40, radius=24)
        doris.draw(surf, look, cx + 20, 620, 420, 3)
        ui.text(surf, f"{'ABC'[i]}: {doris.LOOK_NAMES[look]}", 40, C.WHITE, center=(cx, 690))
        # small walking strip at in-game size
        for j in range(2):
            doris.draw(surf, look, cx - 90 + j * 190, 850, 140, j * 7, facing=1 if j == 0 else -1)
    ui.text(surf, "Big picture on top; actual in-game size and walk steps below", 30,
            (255, 230, 200), center=(C.WIDTH // 2, 940))
    pygame.image.save(surf, path)


doris_sheet(os.path.join(out, "doris_options.png"))
