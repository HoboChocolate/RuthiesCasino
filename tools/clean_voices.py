"""Take the pop off the start of Doris's voice clips.

    python3 tools/clean_voices.py

Reads the untouched recordings in recordings/originals/ and writes the cleaned
clips the game plays into assets/sounds/.

The pop isn't a click in the recording: the microphone's level starts far off
centre and takes about a third of a second to drift back, so the speaker jumps
the instant a clip starts. This removes the drift and the low rumble under the
voice, then adds a very short fade at each end so clips start and stop at silence.
"""
import glob
import os
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "recordings", "originals")
DST = os.path.join(ROOT, "assets", "sounds")

CUTOFF_HZ = 75      # below Doris's voice
FADE_IN = 0.015     # seconds; the first word starts later than this in every clip
FADE_OUT = 0.06
# Clips with a small bump before the first word stay silent until this time (seconds).
QUIET_UNTIL = {"doris_whatwant.wav": 0.05}


def remove_drift(x, rate):
    """Subtract the best-fitting decaying offset from one channel."""
    t = np.arange(len(x)) / rate
    best = None
    for tau in np.linspace(0.03, 0.4, 75):
        shape = np.column_stack([np.exp(-t / tau), np.ones(len(x))])
        fit = shape @ np.linalg.lstsq(shape, x, rcond=None)[0]
        err = np.sum((x - fit) ** 2)
        if best is None or err < best[0]:
            best = (err, fit)
    return x - best[1]


def high_pass(x, rate):
    """Zero-phase high-pass, padded so the ends of the clip don't ring."""
    pad = min(rate // 2, len(x) - 1)
    padded = np.concatenate([2 * x[0] - x[pad:0:-1], x, 2 * x[-1] - x[-2:-pad - 2:-1]])
    freq = np.fft.rfftfreq(len(padded), 1 / rate)
    ratio = (freq / CUTOFF_HZ) ** 8
    out = np.fft.irfft(np.fft.rfft(padded) * ratio / (1 + ratio), len(padded))
    return out[pad:pad + len(x)]


def clean(x, rate, quiet_until=0.0):
    x = np.column_stack([high_pass(remove_drift(c, rate), rate) for c in x.T])
    start = int(quiet_until * rate)
    x[:start] = 0
    for seconds, part in ((FADE_IN, x[start:]), (FADE_OUT, x[::-1])):
        n = int(seconds * rate)
        part[:n] *= (0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n))[:, None]
    return x


def main():
    clips = []
    for path in sorted(glob.glob(os.path.join(SRC, "doris_*.wav"))):
        with wave.open(path) as w:
            params = w.getparams()
            data = np.frombuffer(w.readframes(params.nframes), "<i2")
        if params.sampwidth != 2:
            raise SystemExit(f"{path}: expected a 16-bit WAV")
        x = data.reshape(-1, params.nchannels) / 32768
        name = os.path.basename(path)
        clips.append((name, params, clean(x, params.framerate, QUIET_UNTIL.get(name, 0.0))))
    # One gain for every clip, so they stay as loud as each other.
    gain = min([1.0] + [0.98 / np.abs(x).max() for _, _, x in clips])
    for name, params, x in clips:
        with wave.open(os.path.join(DST, name), "wb") as w:
            w.setparams(params)
            w.writeframes(np.round(x * gain * 32767).astype("<i2").tobytes())
        print("cleaned", name)


if __name__ == "__main__":
    main()
