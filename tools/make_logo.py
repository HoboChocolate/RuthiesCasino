"""Draws the 60's Vegas style logo into assets/logo.png.

python3 tools/make_logo.py
Needs the Lobster Two font (Ubuntu: fonts-lobstertwo) only when re-drawing the logo;
the game itself just loads the finished picture.
"""
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

pygame.init()
pygame.display.set_mode((10, 10))

from casino import gfx  # noqa: E402

K = 2                       # drawn at double size, then smoothed down
W, H = 1000 * K, 360 * K
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT_FONTS = ["/usr/share/fonts/opentype/lobstertwo/LobsterTwo-BoldItalic.otf",
                "/usr/share/fonts/opentype/lobstertwo/LobsterTwo-Bold.otf",
                "/usr/share/fonts/truetype/leckerli-one/LeckerliOne-Regular.ttf"]
BLOCK_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

TEAL = (20, 165, 170)
TEAL_D = (8, 90, 100)
GOLD = (255, 205, 60)
CREAM = (255, 246, 222)
NEON = (255, 70, 120)
RED = (215, 30, 45)


def font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return pygame.font.Font(p, size)
    return pygame.font.Font(None, size)


def star(surf, cx, cy, r_out, r_in, n, color, rot=0.0):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pygame.draw.polygon(surf, color, pts)


def sparkle(surf, cx, cy, r, color):
    star(surf, cx, cy, r, r * 0.18, 4, color, -math.pi / 2)


def neon_text(surf, msg, f, center, core, glow_col, outline=(60, 0, 30)):
    img = f.render(msg, True, core)
    rect = img.get_rect(center=center)
    glow = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    g = f.render(msg, True, glow_col)
    for dx in range(-10 * K, 11 * K, 4 * K):
        for dy in range(-10 * K, 11 * K, 4 * K):
            glow.blit(g, rect.move(dx, dy))
    glow = gfx.blur(gfx.blur(glow, 8), 4)
    surf.blit(glow, (0, 0))
    o = f.render(msg, True, outline)
    for dx in range(-4 * K, 5 * K, 2 * K):
        for dy in range(-4 * K, 5 * K, 2 * K):
            surf.blit(o, rect.move(dx, dy + 2 * K))
    tube = f.render(msg, True, glow_col)
    for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
        surf.blit(tube, rect.move(dx * K, dy * K))
    surf.blit(img, rect)
    return rect


def main():
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    # --- the boomerang-shaped sign board ---
    board = [(70, 60), (900, 20), (960, 150), (880, 300), (110, 330), (40, 200)]
    board = [(x * K, y * K) for x, y in board]
    sh = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.polygon(sh, (0, 0, 0, 140), [(x + 10 * K, y + 16 * K) for x, y in board])
    s.blit(gfx.blur(sh, 10), (0, 0))
    pygame.draw.polygon(s, GOLD, board)
    inner = [(x * K, y * K) for x, y in [(88, 74), (888, 36), (942, 150), (866, 286),
                                          (122, 314), (58, 200)]]
    fill = gfx.grad((W, H), [(0, (35, 200, 200)), (0.5, TEAL), (1, TEAL_D)])
    m = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.polygon(m, (255, 255, 255, 255), inner)
    s.blit(gfx.mask_shape(fill, m), (0, 0))
    # atomic-age boomerangs and dots in the background
    deco = pygame.Surface((W, H), pygame.SRCALPHA)
    for i, (x, y) in enumerate([(160, 110), (780, 90), (230, 270), (700, 270), (480, 70)]):
        star(deco, x * K, y * K, 16 * K, 5 * K, 4 + i % 2 * 4, (255, 255, 255, 60), 0.3 * i)
    for x in range(130, 880, 34):
        pygame.draw.circle(deco, (255, 255, 255, 28), (x * K, 300 * K - (x - 130) * K // 30), 4 * K)
    s.blit(gfx.mask_shape(deco, m), (0, 0))
    # bulbs around the edge
    for (x0, y0), (x1, y1) in zip(inner, inner[1:] + inner[:1]):
        d = math.hypot(x1 - x0, y1 - y0)
        n = int(d / (30 * K))
        for i in range(n):
            t = i / n
            x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            pygame.draw.circle(s, (255, 255, 230), (int(x), int(y)), 9 * K)
            pygame.draw.circle(s, (255, 230, 140), (int(x), int(y)), 6 * K)
    pygame.draw.polygon(s, (140, 90, 10), board, 4 * K)
    # --- "Ruthie's" in neon script ---
    f = font(SCRIPT_FONTS, 190 * K)
    neon_text(s, "Ruthie's", f, (470 * K, 150 * K), CREAM, NEON)
    # --- CASINO on red discs, like the old roadside signs ---
    bf = pygame.font.Font(BLOCK_FONT, 46 * K)
    letters = "CASINO"
    cx0, cy = 300 * K, 272 * K
    step = 78 * K
    for i, ch in enumerate(letters):
        cx = cx0 + i * step
        y = cy - i * 3 * K
        pygame.draw.circle(s, (90, 0, 10), (cx + 3 * K, y + 5 * K), 34 * K)
        pygame.draw.circle(s, CREAM, (cx, y), 35 * K)
        pygame.draw.circle(s, RED, (cx, y), 30 * K)
        hl = pygame.Surface((60 * K, 30 * K), pygame.SRCALPHA)
        pygame.draw.ellipse(hl, (255, 255, 255, 70), hl.get_rect())
        s.blit(hl, (cx - 30 * K, y - 28 * K))
        t = bf.render(ch, True, CREAM)
        s.blit(t, t.get_rect(center=(cx, y + 2 * K)))
    # --- the big starburst ---
    star(s, 905 * K, 70 * K, 95 * K, 30 * K, 8, (255, 255, 255), 0.2)
    star(s, 905 * K, 70 * K, 80 * K, 26 * K, 8, GOLD, 0.2)
    star(s, 905 * K, 70 * K, 48 * K, 18 * K, 8, (255, 120, 40), 0.6)
    for x, y, r in [(60, 40, 26), (975, 250, 20), (30, 300, 16), (560, 18, 18)]:
        sparkle(s, x * K, y * K, r * K, (255, 255, 235))
    out = pygame.transform.smoothscale(s, (W // K, H // K))
    path = os.path.join(ROOT, "assets", "logo.png")
    pygame.image.save(out, path)
    print(path)


if __name__ == "__main__":
    main()
