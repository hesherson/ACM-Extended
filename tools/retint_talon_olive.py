"""Move the Talon's olive (addons/acme_talon/data/talon_hw_co.paa) to the wheeled carrier's (2026-12-08, v8; again v9:
from PAINT_V8 41/48/24 to the v9 checker's mean, 29/32/20.5;
v9b: from that to 25/28/16).

mavis, 2026-12-06: "make sure that if you change the color of this, you also change the color of the wheeled
litter carrier as well". The carrier's powder coat went from 41/52/33 to 41/48/24 (tools/wheeled_carrier_textures.py,
PAINT, matched to the product photographs); the Talon's poles and knuckles share that olive in talon_hw_co, so it
moves with it. talon_hw_co has no generator of its own: its olive block carries painted wear (scratches, soft
patches) over 41/52/33, which is kept. Each olive pixel is scaled channel by channel by PAINT / PAINT_V7, faded out
for pixels that are not olive (the black plastic, the steel, the grey), so only the paint changes.

    python tools/retint_talon_olive.py [--png-only OUT_DIR]

Reads the PAA through Arma 3 Tools' ImageToPAA (or hemtt), writes it back the same way.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wheeled_carrier_textures as P                                            # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PAA = ROOT / "addons/acme_talon/data/talon_hw_co.paa"
IMAGETOPAA = Path(r"F:\Program Files (x86)\Steam\steamapps\common\Arma 3 Tools\ImageToPAA\ImageToPAA.exe")


def convert(src, dst):
    dst = Path(dst)
    dst.unlink(missing_ok=True)
    # (ImageToPAA first: it decodes 5:6:5 as the game does, 13/63 -> 52; hemtt's reader gives 50 for it)
    if IMAGETOPAA.exists():
        subprocess.run([str(IMAGETOPAA), str(src), str(dst)], check=True, stdout=subprocess.DEVNULL)
    else:
        subprocess.run([shutil.which("hemtt"), "utils", "paa", "convert", str(src), str(dst)], check=True, stdout=subprocess.DEVNULL)
    if not dst.exists():
        raise SystemExit("could not convert %s" % src)


def olive_weight(a):
    """1 for the olive paint and its wear, 0 for black, grey and steel: how far the pixel leans green-yellow
    against blue, as the paint does (41/52/33: g - b = 19), faded in between."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lean = np.minimum(g - b, (g - r) + 8.0)
    light = np.clip((125.0 - a.max(-1)) / 25.0, 0.0, 1.0)        # (the steel patch is pale grey with a faint cast)
    return np.clip((lean - 4.0) / 8.0, 0.0, 1.0) * light


def retint(a):
    a = a.astype(np.float32)
    k = np.array(P.PAINT, np.float32) / np.array(P.PAINT_V9A, np.float32)
    w = olive_weight(a)[..., None]
    return np.clip(np.round(a * (1 + w * (k - 1))), 0, 255).astype(np.uint8), w[..., 0]


def main():
    png_only = "--png-only" in sys.argv
    out_dir = Path(sys.argv[sys.argv.index("--png-only") + 1]) if png_only else None
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / "talon_hw_co.png"
        convert(PAA, src)
        im = Image.open(src)
        alpha = im.getchannel("A") if "A" in im.getbands() else None
        base = np.asarray(im.convert("RGB")).reshape(-1, 3)
        colours, counts = np.unique(base, axis=0, return_counts=True)
        top = tuple(int(c) for c in colours[np.argmax(counts)])
        if max(abs(a - b) for a, b in zip(top, P.PAINT_V9A)) > 1:   # (5:6:5 decodes 3/31 as 24 or 25)                     # run once only: the olive it was made for must be there
            raise SystemExit("talon_hw_co's commonest colour is %s, not %s: already moved?" % (top, P.PAINT_V9A))
        rgb, w = retint(np.asarray(im.convert("RGB")))
        out = Image.fromarray(rgb)
        if alpha is not None:
            out.putalpha(alpha)
        print("olive pixels moved: %.1f %% of the picture" % (100.0 * float((w > 0.5).mean())))
        if png_only:
            out_dir.mkdir(parents=True, exist_ok=True)
            out.save(out_dir / "talon_hw_co.png")
            return
        new = Path(tmp) / "new"
        new.mkdir()
        dst_png = new / "talon_hw_co.png"           # (the _co suffix picks the PAA's format)
        out.save(dst_png)
        new_paa = new / "talon_hw_co.paa"
        convert(dst_png, new_paa)
        shutil.copyfile(new_paa, PAA)
        print("wrote", PAA)


if __name__ == "__main__":
    main()
