"""Make the lobby's background casino sound, drawn entirely in code (no recordings).

    python3 tools/make_ambience.py OUT_DIR [style ...]

Styles: floor, chimes, lounge, quiet. Each makes OUT_DIR/ambience_<style>.ogg, a
seamless loop about 30 seconds long, kept soft so it sits under the game sounds.
"""
import os
import subprocess
import sys
import wave

import numpy as np

RATE = 44100
LENGTH = 30.0
FADE = 2.0   # seconds blended from the end into the start, so the loop has no seam


def _lowpass(x, cutoff):
    """One-pole low-pass, run forward and back for a gentle slope."""
    a = np.exp(-2 * np.pi * cutoff / RATE)
    y = np.empty_like(x)
    for _ in range(2):
        acc = 0.0
        for i in range(len(x)):
            acc = (1 - a) * x[i] + a * acc
            y[i] = acc
        x = y[::-1].copy()
    return x


def _band(x, lo, hi):
    """Band-pass made from FFT masking (fine for long ambient beds)."""
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    mask = np.clip((f - lo * 0.7) / (lo * 0.3), 0, 1) * np.clip((hi * 1.4 - f) / (hi * 0.4), 0, 1)
    return np.fft.irfft(spec * mask, len(x))


def _slow(n, rate_hz, rng, depth=0.5):
    """A slowly wandering level between 1-depth and 1."""
    pts = int(LENGTH * rate_hz) + 2
    knots = rng.random(pts)
    t = np.linspace(0, pts - 1, n)
    v = np.interp(t, np.arange(pts), knots)
    return 1 - depth + depth * v


def murmur(n, rng, level=1.0):
    """Crowd chatter: speech-band noise with word-like and breath-like swells."""
    out = np.zeros(n)
    for k in range(6):                 # several talkers, each with their own rhythm
        x = rng.standard_normal(n)
        x = _band(x, 250 + 60 * k, 1700 + 150 * k)
        syll = _slow(n, 3.5 + k * 0.6, rng, depth=0.85) ** 2
        phrase = _slow(n, 0.35, rng, depth=0.9)
        out += x * syll * phrase
    out /= np.max(np.abs(out)) + 1e-9
    return out * level


def room(n, rng, level=1.0):
    """Air conditioning and the big room: soft low rumble."""
    x = _band(rng.standard_normal(n), 40, 400)
    x /= np.max(np.abs(x)) + 1e-9
    return x * _slow(n, 0.1, rng, depth=0.2) * level


def bell(freq, dur, decay=3.0, bright=1.0):
    t = np.arange(int(dur * RATE)) / RATE
    tone = (np.sin(2 * np.pi * freq * t) + 0.5 * bright * np.sin(2 * np.pi * freq * 2.01 * t)
            + 0.25 * bright * np.sin(2 * np.pi * freq * 3.98 * t))
    env = np.exp(-decay * t) * np.clip(t * 400, 0, 1)
    return tone * env / 1.75


def coin(rng):
    """A coin clink: a few bright, quickly fading metal partials."""
    dur = 0.35
    t = np.arange(int(dur * RATE)) / RATE
    x = np.zeros_like(t)
    base = rng.uniform(2800, 4200)
    for m in (1.0, 1.51, 2.27, 2.94):
        x += np.sin(2 * np.pi * base * m * t + rng.uniform(0, 6)) / m
    return x * np.exp(-18 * t) * 0.4


def coin_drop(rng):
    """A handful of coins landing in a tray."""
    n = int(1.6 * RATE)
    out = np.zeros(n)
    at = 0.0
    for _ in range(rng.integers(5, 12)):
        c = coin(rng) * rng.uniform(0.4, 1.0)
        i = int(at * RATE)
        out[i:i + len(c)] += c[:n - i]
        at += rng.uniform(0.04, 0.14)
    return out


PENTA = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5]


def machine_jingle(rng):
    """A short, cheerful slot machine arpeggio."""
    notes = rng.choice(PENTA, size=rng.integers(3, 7))
    if rng.random() < 0.5:
        notes = np.sort(notes)
    step = rng.uniform(0.07, 0.12)
    n = int((len(notes) * step + 0.8) * RATE)
    out = np.zeros(n)
    for k, f in enumerate(notes):
        b = bell(f, 0.7, decay=6, bright=0.6)
        i = int(k * step * RATE)
        out[i:i + len(b)] += b[:n - i]
    return out * 0.5


def jackpot_bell(rng):
    """A far-off jackpot bell ringing for a moment."""
    n = int(2.5 * RATE)
    t = np.arange(n) / RATE
    ring = (np.sin(2 * np.pi * 1600 * t) + 0.6 * np.sin(2 * np.pi * 2150 * t)) \
        * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 22 * t)))
    env = np.clip(t * 20, 0, 1) * np.clip((2.5 - t) * 2, 0, 1)
    return _lowpass(ring * env * 0.25, 2500)


def epiano_chord(freqs, dur):
    t = np.arange(int(dur * RATE)) / RATE
    x = np.zeros_like(t)
    for f in freqs:
        x += (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)
              * np.exp(-4 * t)) * np.exp(-1.2 * t)
    x *= 0.6 + 0.4 * np.sin(2 * np.pi * 4.5 * t)          # gentle tremolo
    return x * np.clip(t * 60, 0, 1) / len(freqs)


def scatter(out, make, every, rng, level, stereo_pan):
    """Drop sound events at random times all through the clip."""
    n = out.shape[0]
    t = rng.uniform(0, every)
    while t < LENGTH - 0.5:
        ev = make(rng) * level * rng.uniform(0.5, 1.0)
        i = int(t * RATE)
        m = min(len(ev), n - i)
        pan = rng.uniform(-stereo_pan, stereo_pan)
        out[i:i + m, 0] += ev[:m] * (1 - pan) / 1.4
        out[i:i + m, 1] += ev[:m] * (1 + pan) / 1.4
        t += rng.exponential(every)


def spread(mono, rng, width=0.3):
    """Turn a mono bed into a soft stereo one by delaying one side a little."""
    d = int(rng.uniform(0.008, 0.02) * RATE)
    left = mono
    right = np.concatenate([mono[-d:], mono[:-d]]) * (1 - width) + mono * width
    return np.stack([left, right], axis=1)


def make(style, seed=7):
    rng = np.random.default_rng(seed)
    total = int((LENGTH + FADE) * RATE)
    out = np.zeros((total, 2))
    if style == "floor":          # busy, happy casino floor
        out += spread(murmur(total, rng, 0.35), rng)
        out += spread(room(total, rng, 0.25), rng)
        scatter(out, machine_jingle, 1.3, rng, 0.22, 0.8)
        scatter(out, coin_drop, 4.0, rng, 0.25, 0.8)
        scatter(out, jackpot_bell, 22.0, rng, 0.12, 0.6)
    elif style == "chimes":       # mostly the machines singing to themselves
        out += spread(room(total, rng, 0.25), rng)
        out += spread(murmur(total, rng, 0.12), rng)
        scatter(out, machine_jingle, 0.7, rng, 0.25, 0.9)
        scatter(out, coin, 1.5, rng, 0.25, 0.9)
    elif style == "lounge":       # soft chatter with a mellow piano in the lounge
        out += spread(murmur(total, rng, 0.28), rng)
        out += spread(room(total, rng, 0.2), rng)
        chords = [[220.0, 277.18, 329.63, 415.3], [196.0, 246.94, 293.66, 369.99],
                  [174.61, 220.0, 261.63, 329.63], [164.81, 207.65, 246.94, 293.66]]
        bar = LENGTH / 8
        for k in range(9):
            c = epiano_chord(chords[k % 4], bar * 1.4) * 0.22
            i = int(k * bar * RATE)
            m = min(len(c), total - i)
            if m > 0:
                out[i:i + m, 0] += c[:m]
                out[i:i + m, 1] += c[:m] * 0.9
        scatter(out, machine_jingle, 3.5, rng, 0.12, 0.9)
        scatter(out, coin_drop, 9.0, rng, 0.15, 0.9)
    elif style == "quiet":        # calm room, the odd far-off win
        out += spread(room(total, rng, 0.3), rng)
        out += spread(murmur(total, rng, 0.15), rng)
        scatter(out, machine_jingle, 5.0, rng, 0.12, 0.9)
        scatter(out, coin_drop, 11.0, rng, 0.12, 0.9)
        scatter(out, jackpot_bell, 14.0, rng, 0.08, 0.6)
    else:
        raise ValueError(style)
    # seamless loop: blend the extra tail into the start
    n = int(LENGTH * RATE)
    f = int(FADE * RATE)
    ramp = np.linspace(0, 1, f)[:, None]
    loop = out[:n].copy()
    loop[:f] = out[:f] * ramp + out[n:n + f] * (1 - ramp)
    loop *= 0.5 / (np.max(np.abs(loop)) + 1e-9)          # soft master level
    return loop


def save(loop, path):
    pcm = (np.clip(loop, -1, 1) * 32767).astype("<i2")
    wav = path.rsplit(".", 1)[0] + ".wav"
    with wave.open(wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    if path.endswith(".ogg"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis",
                        "-q:a", "3", path], check=True)
        os.remove(wav)


if __name__ == "__main__":
    out_dir = sys.argv[1]
    os.makedirs(out_dir, exist_ok=True)
    for style in sys.argv[2:] or ["floor", "chimes", "lounge", "quiet"]:
        save(make(style), os.path.join(out_dir, f"ambience_{style}.ogg"))
        print("made", style)
