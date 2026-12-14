"""Headless screenshots for checking the look: python3 tools/snap.py lobby out.png [frames]"""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from casino import config  # noqa: E402

config.SAVE_FILE = os.path.join(os.environ.get("SNAP_DIR", "/tmp"), "snap_bank.json")
from casino import bank as bank_mod  # noqa: E402
from casino.app import App  # noqa: E402

bank_mod.config.SAVE_FILE = config.SAVE_FILE


def snap(scene, out, frames=5, script=None):
    app = App(start_scene=scene)
    app.bank.path = config.SAVE_FILE
    app.run(max_frames=frames, script=script)
    pygame.image.save(app.screen, out)
    return app


if __name__ == "__main__":
    snap(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 5)
