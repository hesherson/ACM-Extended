"""The squeeze sound for a breath given over one second (2026-11-28: "fix the bagging animation to provide the squeeze
of the bag over 1 second ... 1 breath every 6 seconds, with that breath taking place over 1s").

addons/breathing/sound/bvm_squeeze.wav is 1.227 s: the air going in for about half a second, the valve's click at
0.70 s, the bag filling again to the end. This writes bvm_squeeze_1s.wav from it, 1.9 s long: the air going in over
1.0 s, the click as it is, the bag filling over the 0.9 s after (the hands and the bag: tools/build_bvm_poses.py
SQUEEZE and REFILL). The hiss is drawn out in small overlapping grains, so its pitch stays; the click is not touched.

    python tools/build_bvm_squeeze_sound.py
"""
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "addons/breathing/sound/bvm_squeeze.wav"
OUT = ROOT / "addons/breathing/sound/bvm_squeeze_1s.wav"

# (seconds in the old sound, seconds in the new one): straight between the marks
MARKS = ((0.0, 0.0), (0.62, 1.00), (0.82, 1.20), (1.2274, 1.90))
LENGTH = 1.90
GRAIN = 0.046            # one grain's length
HOP = 0.0115             # a grain each this far
JITTER = 0.006           # a drawn-out grain is taken from this far either side (no ringing from equal steps)
LOUDER = 1.6             # grains from different places do not add up as neighbours do: the drawn-out parts this much up


def source_time(t):
    for (s0, o0), (s1, o1) in zip(MARKS, MARKS[1:]):
        if t <= o1:
            return s0 + (s1 - s0) * (t - o0) / (o1 - o0), (s1 - s0) / (o1 - o0)
    return MARKS[-1][0], 1.0


def main():
    with wave.open(str(SRC), "rb") as w:
        rate, chans, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        assert width == 2
        a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64).reshape(-1, chans)
    g = int(GRAIN * rate)
    hop = int(HOP * rate)
    n = int(LENGTH * rate)
    win = np.hanning(g)[:, None]
    out = np.zeros((n + g, chans))
    norm = np.zeros((n + g, 1))
    rng = np.random.default_rng(20261128)
    for o in range(-g // 2, n, hop):
        t = (o + g / 2) / rate
        s, speed = source_time(max(t, 0.0))
        gain = 1.0
        if speed < 0.99:
            s += rng.uniform(-JITTER, JITTER)
            gain = LOUDER
        i = int(round(s * rate - g / 2))
        i = min(max(i, 0), len(a) - g)
        lo = max(o, 0)
        cut = lo - o
        out[lo:o + g] += (a[i:i + g] * win * gain)[cut:]
        norm[lo:o + g] += win[cut:]
    out = out[:n] / np.maximum(norm[:n], 1e-3)
    fade = int(0.06 * rate)
    out[-fade:] *= np.linspace(1.0, 0.0, fade)[:, None]
    out[:64] *= np.linspace(0.0, 1.0, 64)[:, None]
    with wave.open(str(OUT), "wb") as w:
        w.setnchannels(chans)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(np.clip(np.round(out), -32768, 32767).astype(np.int16).tobytes())
    print("%s: %.3f s" % (OUT.name, n / rate))


if __name__ == "__main__":
    main()
