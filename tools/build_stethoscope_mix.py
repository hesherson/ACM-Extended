"""Export diagnostic sounds as overlapping, softly windowed clips for Arma.
The decoder always starts at sample zero. During playback adjacent clips
overlap at their original positions, with gain chosen once per clip.
"""
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "addons/acm_extended/sound/scope"
HOP = 0.120
FADE = 0.060


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    durations = []
    for rate in ("Fast", "Normal", "Slow"):
        for variant in ("Normal", "Shallow", "Dull", "Crackles", "1", "2", "3"):
            heart = variant.isdigit()
            if variant == "Crackles":
                path = ROOT / f"addons/acm_extended/sound/breathing_{rate.lower()}_crackles.ogg"
            else:
                basename = "heartbeat" if heart else "breath"
                suffix = "" if variant == "Normal" else "_" + variant.lower()
                path = ROOT / f"addons/breathing/sound/{basename}_{rate.lower()}{suffix}.wav"
            pcm, hz = sf.read(path, always_2d=True)
            t = np.arange(len(pcm)) / hz
            envelope = np.minimum(1, np.minimum(t, t[-1]-t) / 0.005)
            # Vorbis crackle transients can decode above full scale. Leave common
            # headroom before PCM16 conversion to preserve their shape and level ratios.
            pcm *= 0.95 * envelope[:, None]
            stem = f"ACM_Stethoscope_{'HeartBeat' if heart else 'Breath'}_{rate}_{variant}"
            hop = round(HOP * hz)
            fade = round(FADE * hz)
            ramp = np.sin(np.linspace(0, np.pi/2, fade)) ** 2
            for i, start in enumerate(range(0, len(pcm), hop)):
                chunk = pcm[start:start+hop+fade].copy()
                if i:
                    count = min(fade, len(chunk))
                    chunk[:count] *= ramp[:count, None]
                tail = len(chunk)-hop
                if tail > 0:
                    chunk[hop:] *= (1-ramp[:tail, None])
                sf.write(OUT / f"{stem}_{i}.wav", chunk, hz, subtype="PCM_16")
            durations.append(f'    ["{stem}",{len(pcm)/hz:.7f}]')
    table = ",\n".join(durations)
    (OUT / "durations.inc").write_text("[\n"+table+"\n]\n", encoding="ascii")


if __name__ == "__main__":
    build()
