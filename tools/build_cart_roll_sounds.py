#!/usr/bin/env python3
r"""B426: the wheeled carrier's rolling sound bank (fn_cartSoundLocal.sqf).

mavis, 2026-12-09: "also fix the sound for the wheels. it should behave just like a vehicle with the sfx".
A vehicle's tyre sound is one continuous sound whose volume and pitch follow the wheel speed. A carrier is not a
vehicle, so the same is built from short grains played back to back: each grain is a slice of the game's own tyre
loop (soft vehicles, A3\Sounds_F\vehicles2\soft\shared\tires01, slow), mono, its mean removed, levelled, with
equal-power (sine) fades in and out, so two grains that overlap by FADE sum to an even level with no gap and no
click. fn_cartSoundLocal.sqf starts the next grain every (LENGTH - FADE) / pitch seconds with the volume and pitch
of the wheel speed at that moment.

    python tools/build_cart_roll_sounds.py <dir with Tires_Asphalt_Slow_Ext.wss and Tires_Gravel_Slow_Ext.wss>

The .wss files come from the game's sounds_f.pbo (hemtt utils pbo extract); ffmpeg writes the .ogg files.
"""
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

RATE = 44100
LENGTH = 0.40          # s, one grain
FADE = 0.10            # s, its fade in and out (= the overlap of two grains)
GRAINS = 10            # per surface
TARGET_RMS = 0.18      # of full scale, before the fades
OUT = Path(__file__).resolve().parents[1] / "addons" / "acme_sked_ace" / "sounds"
SOURCES = {"hard": "Tires_Asphalt_Slow_Ext.wss", "soft": "Tires_Gravel_Slow_Ext.wss"}


def decode_wss(path):
    """A WSS0 file (BI's sound format) to float samples, mono. Compression 8: each byte is a signed delta whose
    size is 32767 ** (|byte| / 127), per channel."""
    b = Path(path).read_bytes()
    assert b[:4] == b"WSS0", path
    comp, _fmt, ch, rate, _avg, _align, _bits, _cb = struct.unpack("<IHHIIHHH", b[4:26])
    assert rate == RATE, rate
    if comp == 8:
        d = np.frombuffer(b[26:], dtype=np.int8).astype(np.int64)
        mag = np.round(np.power(32767.0, np.abs(d) / 127.0)).astype(np.int64)
        mag[d == 0] = 0
        d = (np.sign(d) * mag)[: len(d) // ch * ch].reshape(-1, ch)
        s = np.clip(np.cumsum(d, axis=0), -32768, 32767)
    else:
        s = np.frombuffer(b[26:], dtype=np.int16).reshape(-1, ch)
    return s.astype(np.float64).mean(axis=1) / 32768.0


def envelope(n, fade):
    """Equal-power fades: sin in, cos out (sin^2 + cos^2 = 1 where two grains overlap)."""
    env = np.ones(n)
    k = np.arange(fade) / fade
    env[:fade] = np.sin(k * np.pi / 2)
    env[-fade:] = np.cos(k * np.pi / 2)
    return env


def grains(signal, count, seed):
    n, fade = int(LENGTH * RATE), int(FADE * RATE)
    rng = np.random.default_rng(seed)
    # (the steadiest stretch: leave out the loop's first and last half second)
    lo, hi = int(0.5 * RATE), len(signal) - n - int(0.5 * RATE)
    starts = np.linspace(lo, hi, count).astype(int) + rng.integers(0, int(0.05 * RATE), count)
    out = []
    for s0 in starts:
        g = signal[s0 : s0 + n].copy()
        g -= g.mean()
        g *= TARGET_RMS / max(np.sqrt((g ** 2).mean()), 1e-6)
        g = np.clip(g * envelope(n, fade), -0.98, 0.98)
        out.append(g)
    return out


def write_ogg(samples, path):
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "g.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes((samples * 32767).astype(np.int16).tobytes())
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "libvorbis", "-q:a", "5", str(path)],
                       check=True)


def main(src):
    OUT.mkdir(parents=True, exist_ok=True)
    for surface, name in SOURCES.items():
        sig = decode_wss(Path(src) / name)
        for i, g in enumerate(grains(sig, GRAINS, seed=len(surface))):
            write_ogg(g, OUT / f"cart_{surface}_{i + 1:02d}.ogg")
    print("wrote", len(list(OUT.glob("cart_*.ogg"))), "grains to", OUT)


if __name__ == "__main__":
    main(sys.argv[1])
