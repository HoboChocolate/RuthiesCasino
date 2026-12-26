"""Redraws only the parts of the screen that changed.

Every room describes itself as named parts: a "key" (everything that part's picture depends
on) and the rectangle it covers. When a key changes, just that rectangle is drawn again; when
nothing changes, nothing is drawn at all. The browser version needs this most: it has to do
all its drawing without help from the graphics chip.
"""
import pygame

from . import config as C

FULL = pygame.Rect(0, 0, C.WIDTH, C.HEIGHT)
IDLE_REPAINT = 1.0          # seconds: a quiet screen still gets one fresh picture this often


def merge(rects):
    """Join rectangles that overlap or nearly touch, so no spot is drawn twice."""
    todo = [r for r in (r.clip(FULL) for r in rects) if r.w and r.h]
    out = []
    while todo:
        r = todo.pop()
        for i, o in enumerate(out):
            u = r.union(o)
            if r.colliderect(o) or u.w * u.h <= 1.2 * (r.w * r.h + o.w * o.h):
                out.pop(i)
                todo.append(u)
                break
        else:
            out.append(r)
    return out


class Painter:
    def __init__(self):
        self.last = {}
        self.touched = True         # someone pressed something: redraw everything
        self.quiet = 0.0

    def dirty(self, parts, dt):
        """The rectangles to redraw, given this frame's parts: {name: (key, rect)}."""
        rects = []
        for name, (key, rect) in parts.items():
            old = self.last.get(name)
            if old is None:
                rects.append(rect)
            elif old[0] != key:
                rects += [old[1], rect]
        rects += [rect for name, (_, rect) in self.last.items() if name not in parts]
        self.last = {name: (key, pygame.Rect(rect)) for name, (key, rect) in parts.items()}
        self.quiet += dt
        if self.touched or (not rects and self.quiet >= IDLE_REPAINT):
            rects = [FULL]
        self.touched = False
        if rects:
            self.quiet = 0.0
        return merge(rects)


def button_key(b, mouse):
    hover = b.enabled and b.rect.collidepoint(mouse)
    return (b.visible, b.enabled, b.lit, hover, b._pressed and hover, b.label, b.sub, b.color)


_PLAIN = (int, float, str, bool, type(None), list, tuple, set, dict, pygame.Rect)


def state_key(thing, unseen=()):
    """Everything an object remembers, as one comparable value. New attributes count by
    default, so forgetting to mention one costs a redraw, never a stale picture."""
    return repr([(k, v if isinstance(v, _PLAIN) else id(v)) for k, v in vars(thing).items()
                 if k not in unseen and not k.startswith("b_") and not k.endswith("buttons")])
