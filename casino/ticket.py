"""The cash-out ticket, made to look like the ones real slot machines print."""
import math
import random
import time

import pygame

from . import gfx, ui

W, H = 1160, 484
SS = 2                       # drawn at twice the size and shrunk, so it stays crisp
INK = (38, 36, 44)           # thermal print is never quite black

# Interleaved 2 of 5, the barcode real cash-out tickets use (1 = wide bar or gap).
_I25 = {"0": "00110", "1": "10001", "2": "01001", "3": "11000", "4": "00101",
        "5": "10100", "6": "01100", "7": "00011", "8": "10010", "9": "01010"}

_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
         "fifteen sixteen seventeen eighteen nineteen").split()
_TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split()


def in_words(n):
    """1250 -> 'one thousand two hundred fifty'."""
    n = int(n)
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + (f"-{_ONES[n % 10]}" if n % 10 else "")
    for size, name in ((10 ** 12, "trillion"), (10 ** 9, "billion"), (10 ** 6, "million"),
                       (1000, "thousand"), (100, "hundred")):
        if n >= size:
            rest = n % size
            return f"{in_words(n // size)} {name}" + (f" {in_words(rest)}" if rest else "")


def barcode_runs(digits):
    """Widths of the bars and gaps in turn, starting with a bar. Needs an even digit count."""
    runs = [1, 1, 1, 1]
    for a, b in zip(digits[::2], digits[1::2]):
        for bar, gap in zip(_I25[a], _I25[b]):
            runs += [3 if bar == "1" else 1, 3 if gap == "1" else 1]
    return runs + [3, 1, 1]


def _barcode(digits, w, h):
    runs = barcode_runs(digits)
    unit = max(1, w // sum(runs))
    s = pygame.Surface((unit * sum(runs), h), pygame.SRCALPHA)
    x = 0
    for i, r in enumerate(runs):
        if i % 2 == 0:
            s.fill((*INK, 255), (x, 0, r * unit, h))
        x += r * unit
    return s


class Ticket:
    """One printed ticket: who cashed out, how much, when, and its own validation number."""

    def __init__(self, credits, player):
        self.credits = int(credits)
        self.player = player
        self.when = time.localtime()
        self.digits = "00" + "".join(str(random.randrange(10)) for _ in range(16))
        self._img = self._shadow = None

    @property
    def validation(self):
        d = self.digits
        return "-".join([d[:2], d[2:6], d[6:10], d[10:14], d[14:]])

    def image(self):
        """The ticket lying at a slight tilt, ready to blit."""
        if self._img is None:
            flat = self._print()
            self._img = pygame.transform.rotozoom(flat, 2.0, 1 / SS)
        return self._img

    def draw(self, surf, center):
        img = self.image()
        r = img.get_rect(center=center)
        if self._shadow is None:
            sh = pygame.Surface(r.inflate(60, 60).size, pygame.SRCALPHA)
            sh.blit(img, (30, 30))
            sh.fill((0, 0, 0, 150), special_flags=pygame.BLEND_RGBA_MULT)
            self._shadow = gfx.blur(sh, 10)
        surf.blit(self._shadow, r.move(-30 + 10, -30 + 16))
        surf.blit(img, r)

    # ------------------------------------------------------------------
    def _print(self):
        w, h = W * SS, H * SS
        s = self._paper(w, h)

        def put(msg, size, x, y, color=INK, kind="condensed", width=None):
            size *= SS
            if width:
                while ui.font(size, kind).size(msg)[0] > width * SS and size > 24:
                    size -= 2
            img = ui.font(size, kind).render(msg, True, color)
            s.blit(img, img.get_rect(center=(x * SS, y * SS)))

        cx = W // 2
        put("Ruthie's Casino", 44, cx, 72, (150, 24, 52), "serif")
        put("CASHOUT TICKET", 38, cx, 118)
        code = _barcode(self.digits, 640 * SS, 92 * SS)
        s.blit(code, code.get_rect(center=(cx * SS, 192 * SS)))
        put(f"VALIDATION  {self.validation}", 25, cx, 256)
        t = self.when
        put(time.strftime("%m/%d/%Y", t), 24, 200, 256)
        put(time.strftime("%I:%M %p", t).lstrip("0"), 24, W - 200, 256)
        noun = "credit" if self.credits == 1 else "credits"
        put(f"{in_words(self.credits)} {noun}".upper(), 24, cx, 296, width=W - 240)
        put(f"{ui.fmt(self.credits)} {noun.upper()}", 78, cx, 356, kind="bold", width=W - 240)
        put(f"PLAYER: {self.player.upper()}", 24, 280, 416, width=330)
        put("NEVER EXPIRES", 24, cx + 20, 416)
        put(f"TICKET # {self.digits[-4:]}", 24, W - 240, 416)
        # the validation number again up both ends, as on the real thing
        side = ui.font(22 * SS, "condensed").render(self.validation, True, INK)
        for angle, x in ((90, 58), (270, W - 58)):
            up = pygame.transform.rotate(side, angle)
            s.blit(up, up.get_rect(center=(x * SS, h // 2)))
        # the paper bends a little, so the light rolls across it
        bend = gfx.grad((w, h), [(0, (0, 0, 0, 46)), (0.12, (0, 0, 0, 8)), (0.35, (0, 0, 0, 0)),
                                 (0.62, (0, 0, 0, 16)), (0.8, (0, 0, 0, 0)), (1, (0, 0, 0, 38))],
                        horizontal=True)
        s.blit(bend, (0, 0))
        return self._tear(s)

    def _paper(self, w, h):
        s = gfx.grad((w, h), [(0, (253, 251, 244)), (1, (243, 240, 230))])
        # fine wavy security lines, like the pattern on a banknote
        for k in range(34):
            tint = (196, 226, 218) if k % 2 else (242, 212, 218)
            base = h * (k + 0.5) / 34
            pts = [(x, base + math.sin(x / 130 + k * 0.42) * 26 + math.sin(x / 47 - k * 0.3) * 7)
                   for x in range(0, w + 12, 12)]
            pygame.draw.lines(s, tint, False, pts, 2)
        # a pre-printed band along the top and bottom
        band = 34 * SS
        f = ui.font(17 * SS, "condensed")
        cream = (255, 236, 190)
        words = pygame.Surface((800 * SS, band), pygame.SRCALPHA)
        end = 0
        for msg in ("RUTHIE'S CASINO", "GOOD LUCK"):
            img = f.render(msg, True, cream)
            words.blit(img, img.get_rect(midleft=(end, band // 2)))
            # the diamonds are drawn, because not every font has them (the web one doesn't)
            x, y, r = end + img.get_width() + 24 * SS, band // 2, 6 * SS
            pygame.draw.polygon(words, cream, [(x, y - r), (x + r, y), (x, y + r), (x - r, y)])
            end = x + 24 * SS
        words = words.subsurface((0, 0, end, band))
        for y in (0, h - band):
            s.blit(gfx.grad((w, band), [(0, (172, 34, 62)), (1, (132, 18, 44))]), (0, y))
            for x in range(-40 * SS, w, end):
                s.blit(words, (x, y))
        return s

    def _tear(self, s):
        """Little perforation teeth on both ends, where it tore off the roll."""
        w, h = s.get_size()
        for y in range(0, h + 1, 16):
            for x in (-1, w):
                pygame.draw.circle(s, (0, 0, 0, 0), (x, y), 6)
        return s
