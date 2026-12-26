"""Little casino sounds, made with math so no sound files are needed."""
import glob
import math
import os
import random

import pygame

RATE = 44100

try:
    import numpy as np
except ImportError:  # sounds are optional
    np = None


def _tone(freqs, dur, vol=0.35, shape="sine", decay=6.0):
    n = int(RATE * dur)
    t = np.arange(n) / RATE
    wave = np.zeros(n)
    for f in freqs:
        if shape == "square":
            wave += np.sign(np.sin(2 * math.pi * f * t)) * 0.5
        else:
            wave += np.sin(2 * math.pi * f * t)
    wave /= max(1, len(freqs))
    env = np.exp(-decay * t)
    attack = min(n, int(RATE * 0.005))
    env[:attack] *= np.linspace(0, 1, attack)
    return wave * env * vol


def _seq(notes, gap=0.0):
    parts = []
    for freqs, dur, kw in notes:
        parts.append(_tone(freqs, dur, **kw))
        if gap:
            parts.append(np.zeros(int(RATE * gap)))
    return np.concatenate(parts)


def _noise(dur, vol=0.2, decay=40):
    n = int(RATE * dur)
    t = np.arange(n) / RATE
    return np.random.uniform(-1, 1, n) * np.exp(-decay * t) * vol


VOICE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "assets", "sounds")


class Sounds:
    def __init__(self, enabled=True, volumes=None):
        from . import config
        self.enabled = enabled
        self.volumes = {**config.VOLUMES, **(volumes or {})}    # the sliders, 0 to 100
        self.sounds = {}
        self.voices = []
        self.voice_channel = None
        self._last_voice = None
        self.ambience = None          # the lobby's soft background loop
        self.ambience_channel = None
        self.music = None             # the tune that plays in every room
        self.music_channel = None
        self._looping = set()         # the background loops playing now
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 2, 512)
        except pygame.error:
            return
        self._load_voices()
        self._load_background()
        if np is None:
            return
        C5, E5, G5, C6, E6, G6 = 523, 659, 784, 1047, 1319, 1568
        raw = {
            "click": _tone([900], 0.05, vol=0.25, decay=60),
            "deal": _noise(0.06, vol=0.25, decay=60),
            "hold": _tone([660, 990], 0.08, vol=0.25, decay=30),
            "bet": _tone([520, 780], 0.09, vol=0.3, decay=25),
            "coin": _seq([([1800, 2400], 0.07, {"vol": 0.25, "decay": 30}),
                          ([2400, 3000], 0.12, {"vol": 0.25, "decay": 20})]),
            "win": _seq([([C5], 0.1, {}), ([E5], 0.1, {}), ([G5], 0.1, {}),
                         ([C6, G5], 0.35, {"decay": 4})]),
            "bigwin": _seq([([C5, E5], 0.12, {}), ([E5, G5], 0.12, {}), ([G5, C6], 0.12, {}),
                            ([C6, E6], 0.12, {}), ([E6, G6], 0.12, {}),
                            ([C6, E6, G6], 0.8, {"decay": 2})]),
            "lose": _seq([([392], 0.12, {"vol": 0.2}), ([330], 0.2, {"vol": 0.2})]),
            "reel": _tone([180, 260], 0.12, vol=0.35, shape="square", decay=35),
            "spin": _seq([([300 + i * 40], 0.04, {"vol": 0.15, "decay": 40}) for i in range(10)]),
            "ball": _tone([1200, 1500], 0.07, vol=0.2, decay=40),
            "hit": _seq([([1568, 2093], 0.12, {"vol": 0.3, "decay": 18})]),
            "lever": _noise(0.25, vol=0.3, decay=12),
        }
        for k, wave in raw.items():
            data = np.clip(wave, -1, 1)
            pcm = (data * 32767).astype(np.int16)
            stereo = np.ascontiguousarray(np.column_stack([pcm, pcm]))
            try:
                self.sounds[k] = pygame.sndarray.make_sound(stereo)
            except (pygame.error, ValueError):
                pass

    def _load_voices(self):
        for path in sorted(glob.glob(os.path.join(VOICE_DIR, "doris_*.wav"))):
            try:
                snd = pygame.mixer.Sound(path)
            except pygame.error:
                continue
            self.voices.append(snd)
        self._set_voice_levels()

    def _load_background(self):
        """The two loops that play under the games, each on a channel of its own."""
        pygame.mixer.set_reserved(2)
        self.ambience, self.ambience_channel = self._load_loop("ambience_lobby.ogg", 0)
        self.music, self.music_channel = self._load_loop("music.ogg", 1)
        self._set_loop_levels()

    @staticmethod
    def _load_loop(name, channel):
        try:
            return (pygame.mixer.Sound(os.path.join(VOICE_DIR, name)),
                    pygame.mixer.Channel(channel))
        except (pygame.error, OSError):
            return None, None

    def level(self, kind):
        """How loud a slider makes its sounds, 0.0 to 1.0. Squared, because ears hear
        loudness that way: halfway along the slider sounds about half as loud."""
        from . import config
        v = self.volumes[kind]
        if kind == "ambience":
            return min(1.0, config.AMBIENCE_VOLUME * (v / 50) ** 2)
        if kind == "music":
            return min(1.0, config.MUSIC_VOLUME * (v / 50) ** 2)
        return (v / 100) ** 2

    def set_volume(self, kind, value):
        """Move a slider (0 to 100). Whatever is playing changes straight away."""
        self.volumes[kind] = max(0, min(100, int(value)))
        if kind == "game":
            self._set_voice_levels()
        else:
            self._set_loop_levels()

    def set_volumes(self, volumes):
        for kind, value in volumes.items():
            self.set_volume(kind, value)

    def _set_voice_levels(self):
        from . import config
        for v in self.voices:
            v.set_volume(config.DORIS_VOLUME * self.level("game"))

    def _set_loop_levels(self):
        for kind, snd in (("ambience", self.ambience), ("music", self.music)):
            if snd is not None:
                snd.set_volume(self.level(kind))

    def background(self, ambience):
        """Keep the music going, and the casino floor's ambience where it's wanted.
        Safe to call every frame. A slider at zero stops its loop altogether."""
        self._loop("ambience", self.ambience, self.ambience_channel, ambience)
        self._loop("music", self.music, self.music_channel, True)

    def _loop(self, kind, snd, channel, want):
        want = bool(want and self.enabled and snd is not None and self.volumes[kind] > 0)
        if want == (kind in self._looping):
            return
        if want:
            self._looping.add(kind)
            channel.play(snd, loops=-1, fade_ms=1500)
        else:
            self._looping.discard(kind)
            channel.fadeout(600)

    def stop_background(self):
        for kind, channel in (("ambience", self.ambience_channel), ("music", self.music_channel)):
            if kind in self._looping:
                self._looping.discard(kind)
                channel.fadeout(600)

    def doris_says(self):
        """A random line from Doris; never while the sound is off or she's still talking."""
        if not self.enabled or not self.voices or self.volumes["game"] == 0:
            return False
        if self.voice_channel is not None and self.voice_channel.get_busy():
            return False
        choices = [v for v in self.voices if v is not self._last_voice] or self.voices
        snd = random.choice(choices)
        self._last_voice = snd
        self.voice_channel = snd.play()
        return True

    def stop_voices(self):
        for v in self.voices:
            v.stop()

    def play(self, name):
        if self.enabled and self.volumes["game"] > 0 and name in self.sounds:
            snd = self.sounds[name]
            snd.set_volume(self.level("game"))
            snd.play()
