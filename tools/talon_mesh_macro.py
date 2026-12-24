#!/usr/bin/env python3
"""A macro map for the Talon II's vinyl coated mesh deck: addons/acme_talon/data/talon_mesh_mc.paa (round 6, mavis
2026-12-06, against ingame_litter_texture_repeat.png: "you can see the repeated nature of the texture on the talon
litter. try adding very subtle stains, small holes or tiny fraying spots on the nylon weave to break up the
monotony of the pattern").

The mesh picture (talon_mesh_co) repeats every 6.8 cm, so anything painted into it repeats with it. Instead the
material's macro stage (Stage3, MC: its colour laid over the diffuse by its alpha) gets its own picture, stretched
by the stage's uvTransform over MACRO_M of deck, so its marks do not repeat on one litter:

  - a very faint, slow change of shade over the whole deck (alpha up to 0.10)
  - a few soft stains: dried mud and old blood, brown-grey, alpha 0.10 to 0.22, ragged edges
  - small holes: a few millimetres across, near black (the dark under the deck), a lighter frayed rim
  - tiny fraying spots: short pale fibre ends sticking out of the weave

The picture tiles (every mark is drawn wrapped round its edges). Colours are half as bright as seen, as the mesh's own.

  python tools/talon_mesh_macro.py          writes the PNG to --png (default: next to the PAA) and the PAA with
                                            Arma 3 Tools' ImageToPAA, and the macro stage into talon_mesh.rvmat
"""
import math
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "addons/acme_talon/data"
IMAGE_TO_PAA = Path(os.environ.get(
    "IMAGETOPAA", r"F:/Program Files (x86)/Steam/steamapps/common/Arma 3 Tools/ImageToPAA/ImageToPAA.exe"))
SIZE = 1024
MACRO_M = 1.6                     # metres of deck one macro picture covers
# the deck's UVs (talon_open.p3d): u runs 20 a metre across the deck, v 14.7 a metre along it
U_PER_M, V_PER_M = 20.0, 14.71
SEED = 6406


def periodic_noise(rng, size, scale_px, octaves=3):
    """Tileable smooth noise in about -1..1: white noise low-passed in the frequency domain."""
    out = np.zeros((size, size))
    f = np.fft.fftfreq(size)
    fx, fy = np.meshgrid(f, f)
    r = np.hypot(fx, fy)
    for o in range(octaves):
        s = scale_px / (2 ** o)
        spec = np.fft.fft2(rng.normal(size=(size, size))) * np.exp(-(r * s) ** 2 * 2)
        n = np.real(np.fft.ifft2(spec))
        out += n / (n.std() + 1e-9) * (0.5 ** o)
    return out / np.abs(out).max()


def splat(img, alpha, cx, cy, mask, colour, a):
    """Lay a small mask (h, w, floats 0..1) at (cx, cy), wrapping round the edges."""
    h, w = mask.shape
    ys = (np.arange(h) + int(cy) - h // 2) % SIZE
    xs = (np.arange(w) + int(cx) - w // 2) % SIZE
    sub_a = alpha[np.ix_(ys, xs)]
    new_a = mask * a
    keep = new_a > sub_a * 0.999
    blend = np.where(keep, new_a, sub_a)
    sub_c = img[np.ix_(ys, xs)]
    k = (new_a / np.maximum(blend, 1e-6))[..., None]
    img[np.ix_(ys, xs)] = np.where(keep[..., None], sub_c * (1 - k) + np.asarray(colour) * k, sub_c)
    alpha[np.ix_(ys, xs)] = np.maximum(sub_a, new_a)


def macro(seed=SEED):
    rng = np.random.default_rng(seed)
    img = np.zeros((SIZE, SIZE, 3))
    img[:] = (24, 23, 22)
    # a slow change of shade: darker and lighter wide patches, very faint
    slow = periodic_noise(rng, SIZE, 90)
    alpha = np.clip(np.abs(slow) * 0.10, 0, 0.10)
    img[:] = np.where((slow > 0)[..., None], np.array((16, 15, 14)), np.array((40, 39, 37)))
    px_per_m = SIZE / MACRO_M
    # soft stains: ragged blobs of mud and old blood
    ragged = periodic_noise(rng, SIZE, 6)
    for k in range(9):
        cx, cy = rng.uniform(0, SIZE, 2)
        rad = rng.uniform(0.04, 0.11) * px_per_m
        n = int(rad * 2.6) | 1
        yy, xx = np.mgrid[0:n, 0:n] - n // 2
        ang = rng.uniform(0, math.pi)
        e = rng.uniform(0.5, 1.0)
        u = (xx * math.cos(ang) + yy * math.sin(ang)) / rad
        v = (-xx * math.sin(ang) + yy * math.cos(ang)) / (rad * e)
        d = np.hypot(u, v)
        edge = ragged[np.ix_((np.arange(n) + int(cy)) % SIZE, (np.arange(n) + int(cx)) % SIZE)] * 0.45
        m = np.clip((1.0 + edge - d) * 3.0, 0, 1) * (0.55 + 0.45 * np.clip(1 - d, 0, 1))
        colour = (30, 22, 16) if k % 3 else (34, 14, 12)          # mud, and now and then old blood
        splat(img, alpha, cx, cy, m, colour, rng.uniform(0.10, 0.22))
    # small holes and the frayed rims round them
    for k in range(9):
        cx, cy = rng.uniform(0, SIZE, 2)
        r = rng.uniform(1.6, 3.6)                                  # px: 2.5 to 6 mm
        n = 25
        yy, xx = np.mgrid[0:n, 0:n] - n // 2
        d = np.hypot(xx * rng.uniform(0.7, 1.0), yy)
        rim = np.clip(1.0 - np.abs(d - r - 1.6) / 1.6, 0, 1) * (0.5 + 0.5 * rng.random((n, n)))
        splat(img, alpha, cx, cy, rim, (62, 60, 57), 0.45)
        splat(img, alpha, cx, cy, np.clip((r - d) * 1.5 + 0.5, 0, 1), (4, 4, 5), 0.85)
        fibres(img, alpha, rng, cx, cy, 5, r + 1.5)
    # tiny fraying spots on their own: a few pale fibre ends
    for k in range(30):
        cx, cy = rng.uniform(0, SIZE, 2)
        fibres(img, alpha, rng, cx, cy, rng.integers(2, 6), 0.5)
    return img, alpha


def fibres(img, alpha, rng, cx, cy, count, r0):
    for _ in range(count):
        ang = rng.uniform(0, 2 * math.pi)
        length = rng.uniform(3, 8)
        n = 21
        m = np.zeros((n, n))
        for t in np.linspace(0, 1, 24):
            rr = r0 + length * t
            x = n // 2 + rr * math.cos(ang) + 2 * math.sin(t * 3 + ang)
            y = n // 2 + rr * math.sin(ang)
            if 0 <= int(y) < n and 0 <= int(x) < n:
                m[int(y), int(x)] = 1.0 - 0.5 * t
        splat(img, alpha, cx, cy, m, (70, 68, 64), 0.55)


STAGE3 = """class Stage3 {
    texture = "acme_talon\\data\\talon_mesh_mc.paa";
    uvSource = "tex";
    class uvTransform {
        aside[] = {%(a).5f, 0, 0};
        up[] = {0, %(b).5f, 0};
        dir[] = {0, 0, 0};
        pos[] = {0.37, 0.61, 0};
    };
};"""


def main():
    img, alpha = macro()
    rgba = np.dstack([np.clip(img, 0, 255), np.clip(alpha * 255, 0, 255)]).astype(np.uint8)
    png = Path(sys.argv[sys.argv.index("--png") + 1]) if "--png" in sys.argv else DATA / "talon_mesh_mc.png"
    Image.fromarray(rgba, "RGBA").save(png)
    paa = DATA / "talon_mesh_mc.paa"
    subprocess.run([str(IMAGE_TO_PAA), str(png), str(paa)], check=True, capture_output=True)
    if png.parent == DATA:
        png.unlink()
    rv = DATA / "talon_mesh.rvmat"
    text = rv.read_text(encoding="utf-8")
    stage = STAGE3 % dict(a=1.0 / (MACRO_M * U_PER_M), b=1.0 / (MACRO_M * V_PER_M))
    text = re.sub(r"class Stage3 \{.*?\n\};", stage.replace("\\", "\\\\"), text, count=1, flags=re.S)
    rv.write_text(text, encoding="utf-8", newline="\n")
    print("wrote", paa.relative_to(ROOT), "and Stage3 of", rv.relative_to(ROOT), "; alpha max %.2f, mean %.3f" % (alpha.max(), alpha.mean()))


if __name__ == "__main__":
    main()
