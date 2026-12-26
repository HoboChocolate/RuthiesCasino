"""Make the casino's background music, composed and played entirely in code (no recordings).

    python3 tools/make_music.py OUT_DIR [style ...]

Styles: lounge, bossa, oldtime. Each makes OUT_DIR/music_<style>.ogg, a tune of about a
minute that loops without a seam. The tunes are original, so they are free to share.
"""
import os
import sys

import numpy as np

from make_ambience import RATE, _band, save

NOTES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """'Bb3' -> 233.08"""
    semis = NOTES[name[0]] + name.count("#") - name[1:].count("b")
    return 440.0 * 2 ** ((semis + 12 * (int(name[-1]) + 1) - 69) / 12)


# ----- instruments: each returns one mono note -----
def _time(dur):
    return np.arange(int(dur * RATE)) / RATE


def _release(x, secs=0.06):
    n = min(len(x), int(secs * RATE))
    x[len(x) - n:] *= np.linspace(1, 0, n)
    return x


def epiano(f, dur):
    t = _time(dur + 0.25)
    tine = np.sin(2 * np.pi * f * 14 * t) * np.exp(-14 * t) * 0.35
    body = np.sin(2 * np.pi * f * t + 1.1 * np.exp(-3 * t) * np.sin(2 * np.pi * f * t) + tine)
    return _release(body * np.exp(-1.6 * t) * np.clip(t * 250, 0, 1), 0.2)


def vibes(f, dur):
    t = _time(dur + 0.9)
    x = np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-7 * t)
    x *= 1 - 0.18 * (1 + np.sin(2 * np.pi * 5 * t))
    return _release(x * np.exp(-1.7 * t) * np.clip(t * 300, 0, 1), 0.5)


def flute(f, dur):
    t = _time(dur + 0.08)
    wobble = 0.006 * np.sin(2 * np.pi * 5 * t) * np.clip((t - 0.2) * 4, 0, 1)
    ph = 2 * np.pi * f * np.cumsum(1 + wobble) / RATE
    x = np.sin(ph) + 0.25 * np.sin(2 * ph) + 0.08 * np.sin(3 * ph)
    return _release(x * np.clip(t * 18, 0, 1) * 0.8, 0.1)


def piano(f, dur):
    t = _time(dur + 0.15)
    x = np.zeros_like(t)
    for detune in (0.9988, 1.0012):              # two strings a touch apart: a parlor piano
        for k in range(1, 9):
            fk = f * detune * k * np.sqrt(1 + 0.0004 * k * k)
            if fk < 9000:
                x += np.sin(2 * np.pi * fk * t + k) * np.exp(-(1.6 + 0.9 * k) * t) / k ** 1.25
    return _release(x * np.clip(t * 500, 0, 1) * 0.45, 0.12)


def guitar(f, dur):
    t = _time(dur + 0.3)
    x = np.zeros_like(t)
    for k in range(1, 10):
        if f * k < 8000:
            pluck = np.sin(np.pi * k * 0.28) / k ** 1.3
            x += pluck * np.sin(2 * np.pi * f * k * t) * np.exp(-(1.8 + 1.1 * k) * t)
    return _release(x * np.clip(t * 350, 0, 1), 0.15)


def bass(f, dur):
    t = _time(dur + 0.05)
    x = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) * np.exp(-4 * t) \
        + 0.22 * np.sin(6 * np.pi * f * t) * np.exp(-8 * t)
    return _release(x * np.exp(-1.8 * t) * np.clip(t * 150, 0, 1), 0.07)


def brush(rng, dur, lo, hi, decay):
    t = _time(dur)
    x = _band(rng.standard_normal(len(t)), lo, hi)
    x /= np.max(np.abs(x)) + 1e-9
    return _release(x * np.exp(-decay * t) * np.clip(t * 120, 0, 1), 0.02)


# ----- the band -----
class Song:
    """A loop of so many beats. Notes that ring past the end carry on at the start."""

    def __init__(self, bpm, bars, swing=0.0, seed=5):
        self.beat = 60.0 / bpm
        self.swing = swing
        self.n = int(round(bars * 4 * self.beat * RATE))
        self.out = np.zeros((self.n, 2))
        self.rng = np.random.default_rng(seed)

    def at(self, beat):
        """Beats to seconds; swing leans the off-beats back."""
        whole = np.floor(beat)
        part = beat - whole
        if abs(part - 0.5) < 1e-6:
            part += self.swing
        return (whole + part) * self.beat

    def add(self, note, beat, level, pan=0.0):
        level *= self.rng.uniform(0.88, 1.0)     # a human touch
        i = int((self.at(beat) + self.rng.uniform(0, 0.006)) * RATE)
        idx = (i + np.arange(len(note))) % self.n
        self.out[idx, 0] += note * level * (1 - pan) / 1.4
        self.out[idx, 1] += note * level * (1 + pan) / 1.4

    def melody(self, player, line, start, level, pan=0.0):
        """line: 'A4 1.5  C5 .5  r 1 ...' (r is a rest). Returns the beat it ends on."""
        words = line.replace("|", " ").split()
        beat = start
        for name, length in zip(words[::2], words[1::2]):
            length = float(length)
            if name != "r":
                self.add(player(hz(name), length * self.beat * 0.95), beat, level, pan)
            beat += length
        return beat

    def finish(self):
        wet = np.zeros_like(self.out)            # a little room around the band
        for secs, g in ((0.031, 0.20), (0.047, 0.16), (0.071, 0.12), (0.113, 0.08)):
            wet += np.roll(self.out[:, ::-1], int(secs * RATE), axis=0) * g
        x = self.out + wet
        x = np.tanh(x / (np.max(np.abs(x)) + 1e-9) * 1.3)
        return x * 0.5 / np.max(np.abs(x))


def _check(name, beat, want):
    if abs(beat - want) > 1e-6:
        raise ValueError(f"{name} is {beat} beats long, not {want}")


def lounge():
    """An easy swing for vibraphone, electric piano, walking bass and brushes."""
    s = Song(112, 32, swing=0.16)
    ch = {"F": "A3 C4 E4 G4", "Dm": "A3 C4 F4", "Gm": "Bb3 D4 F4", "C7": "Bb3 D4 E4 A4",
          "Am": "G3 C4 E4", "D7": "F#3 C4 E4", "F6": "A3 C4 D4 G4", "Cm": "Bb3 Eb4 G4",
          "F7": "A3 Eb4 G4", "Bb": "A3 D4 F4", "G7": "F3 B3 E4"}
    walk = {"F": "F2 A2 C3 E3", "Dm": "D3 C3 A2 F2", "Gm": "G2 Bb2 D3 F3", "C7": "C3 E3 D3 C3",
            "Am": "A2 C3 E3 Eb3", "D7": "D3 C3 A2 F#2", "F6": "F2 C3 D3 C3",
            "Cm": "C3 Eb3 G3 G2", "F7": "F2 A2 C3 Eb3", "Bb": "Bb2 D3 F3 D3",
            "G7": "G2 B2 D3 F3"}
    a = "F Dm Gm C7 Am D7 Gm F6".split()
    b = "Cm F7 Bb Bb Dm G7 Gm C7".split()
    for bar, name in enumerate(a + a + b + a):
        for k, n in enumerate(walk[name].split()):
            s.add(bass(hz(n), s.beat * 0.92), bar * 4 + k, 0.62)
        for hit, long in (((0, 1.4), (2.5, 0.5)) if bar % 2 == 0 else ((1.5, 0.5), (3, 0.8))):
            for n in ch[name].split():
                s.add(epiano(hz(n), long * s.beat), bar * 4 + hit, 0.13, -0.35)
        for k in range(4):
            s.add(brush(s.rng, 0.2, 3000, 9000, 16), bar * 4 + k, 0.05 if k % 2 == 0 else 0.10,
                  0.3)
            if k % 2:
                s.add(brush(s.rng, 0.08, 5000, 12000, 45), bar * 4 + k + 0.5, 0.05, 0.3)
    a1 = ("A4 1.5 C5 .5 A4 1 G4 1 | F4 1.5 A4 .5 D5 2 | r .5 D5 .5 C5 .5 Bb4 .5 A4 1 Bb4 1 |"
          "G4 3 r 1 | r .5 C5 .5 E5 1 D5 .5 C5 .5 A4 1 | C5 1.5 A4 .5 F#4 2 |"
          "G4 .5 A4 .5 Bb4 1 D5 1 E4 1 | F4 3 r 1")
    b1 = ("r 1 Eb5 1 D5 .5 C5 .5 G4 1 | A4 1.5 C5 .5 Eb5 2 | D5 3 C5 .5 Bb4 .5 | A4 2 r 2 |"
          "r 1 F5 1 E5 .5 D5 .5 A4 1 | B4 1.5 D5 .5 F5 2 | D5 1 Bb4 1 A4 .5 G4 .5 F4 1 |"
          "E4 1 G4 1 Bb4 2")
    beat = 0
    for line in (a1, a1, b1, a1):
        beat = s.melody(vibes, line, beat, 0.34, 0.2)
    _check("lounge", beat, 128)
    return s.finish()


def bossa():
    """A breezy bossa nova for flute, nylon guitar, bass and shaker."""
    s = Song(126, 32)
    ch = {"Cm9": "E3 G3 B3 D4", "Am": "G3 C4 E4", "Dm": "F3 A3 C4 E4", "G7": "F3 B3 E4",
          "Em": "G3 B3 D4", "A7": "G3 C#4 E4", "Fm9": "E3 A3 C4 G4", "Fmin": "F3 Ab3 C4 D4"}
    root = {"Cm9": "C3 G2", "Am": "A2 E2", "Dm": "D3 A2", "G7": "G2 D3", "Em": "E2 B2",
            "A7": "A2 E2", "Fm9": "F2 C3", "Fmin": "F2 C3"}
    a = "Cm9 Cm9 Dm G7 Em A7 Dm G7".split()
    b = "Fm9 Fm9 Em A7 Dm Fmin Em G7".split()
    hits = ((0, 1), (1.5, 1), (3, 0.5)), ((0.5, 1), (2, 1), (3.5, 0.5))
    for bar, name in enumerate(a + a + b + a):
        one, five = root[name].split()
        for n, k, long in ((one, 0, 1.4), (five, 1.5, .5), (five, 2, 1.4), (one, 3.5, .5)):
            s.add(bass(hz(n), long * s.beat), bar * 4 + k, 0.5)
        for hit, long in hits[bar % 2]:
            for j, n in enumerate(ch[name].split()):
                s.add(guitar(hz(n), long * s.beat), bar * 4 + hit + j * 0.012, 0.2, -0.3)
        for k in range(8):
            s.add(brush(s.rng, 0.07, 5000, 13000, 50), bar * 4 + k / 2,
                  0.07 if k % 2 == 0 else 0.035, 0.4)
    a1 = ("r .5 G4 .5 B4 .5 D5 1 B4 1.5 | A4 .5 G4 1 E4 2.5 | r .5 F4 .5 A4 .5 C5 1 E5 1.5 |"
          "D5 3 r 1 | r .5 B4 .5 D5 .5 G5 1 E5 1.5 | C#5 .5 E5 1 A4 2.5 |"
          "r .5 A4 .5 C5 .5 F5 1 E5 1.5 | D5 1 B4 1 G4 2")
    b1 = ("E5 1.5 C5 1.5 A4 1 | G4 1 A4 1 C5 2 | D5 1.5 B4 1.5 G4 1 | E4 1 G4 1 C#5 2 |"
          "C5 1.5 A4 1.5 F4 1 | Ab4 1 C5 1 D5 2 | B4 1.5 D5 1.5 G5 1 | F5 1 D5 1 B4 2")
    beat = 0
    for line in (a1, a1, b1, a1):
        beat = s.melody(flute, line, beat, 0.24, 0.15)
    _check("bossa", beat, 128)
    return s.finish()


def oldtime():
    """A cheerful ragtime strut for an old parlor piano."""
    s = Song(132, 32)
    ch = {"C": ("C2 G2", "E3 G3 C4"), "G7": ("G2 D2", "F3 G3 B3"), "F": ("F2 C2", "F3 A3 C4"),
          "D7": ("D2 A2", "F#3 A3 C4"), "A7": ("A2 E2", "G3 A3 C#4"), "Dm": ("D2 A2", "F3 A3 D4"),
          "Fm": ("F2 C2", "F3 Ab3 C4")}
    a = "C C G7 G7 G7 G7 C C C A7 Dm Dm F C D7 G7".split()
    a2 = "C C G7 G7 G7 G7 C C F Fm C A7 D7 G7 C C".split()
    for bar, name in enumerate(a + a2):
        low, mid = ch[name]
        for k, n in enumerate(low.split()):
            f = hz(n)
            s.add(piano(f, s.beat * 0.8), bar * 4 + k * 2, 0.34, -0.25)
            s.add(piano(f * 2, s.beat * 0.8), bar * 4 + k * 2, 0.2, -0.25)
            for m in mid.split():
                s.add(piano(hz(m), s.beat * 0.45), bar * 4 + k * 2 + 1, 0.16, -0.1)
    top = ("E5 .5 G5 1 E5 .5 C5 1 G4 1 | A4 .5 C5 1 A4 .5 G4 2 | D5 .5 F5 1 D5 .5 B4 1 G4 1 |"
           "A4 .5 B4 1 D5 .5 G4 2 | F5 .5 G5 1 F5 .5 D5 1 B4 1 | A4 .5 B4 1 C5 .5 D5 2 |"
           "E5 .5 G5 1 E5 .5 C5 1 D5 1 | C5 3 r 1 |")
    end1 = ("G5 .5 E5 1 C5 .5 E5 1 G5 1 | A5 .5 G5 1 E5 .5 C#5 2 | D5 .5 F5 1 A5 .5 F5 1 D5 1 |"
            "A4 .5 D5 1 F5 .5 A5 2 | A5 .5 F5 1 C5 .5 A4 1 C5 1 | G5 .5 E5 1 C5 .5 G4 2 |"
            "F#5 .5 A5 1 F#5 .5 D5 1 C5 1 | B4 1 D5 1 G5 2 |")
    end2 = ("A5 .5 F5 1 C5 .5 F5 1 A5 1 | Ab5 .5 F5 1 C5 .5 Ab4 2 | G4 .5 C5 1 E5 .5 G5 1 E5 1 |"
            "C#5 .5 E5 1 G5 .5 A5 2 | F#5 .5 D5 1 A4 .5 C5 1 D5 1 | F5 .5 D5 1 B4 .5 G4 1 B4 1 |"
            "C5 .5 E5 1 G5 .5 C6 1 G5 1 | C5 2 r 2")
    beat = s.melody(piano, top + end1 + top + end2, 0, 0.42, 0.2)
    _check("oldtime", beat, 128)
    return s.finish()


STYLES = {"lounge": lounge, "bossa": bossa, "oldtime": oldtime}

if __name__ == "__main__":
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    for style in sys.argv[2:] or list(STYLES):
        save(STYLES[style](), os.path.join(out_dir, f"music_{style}.ogg"))
        print("made", style)
