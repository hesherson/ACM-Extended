"""Placeholder ultrasound tiles for the mirrored phone screen and the inventory picture (dev only).

A tile is found by its key  view_state_frame  ->  data/img/<key>_co.paa.
  view   rib   a rib under the probe: bright bone line, black shadow
         ics   an intercostal space: ribs left and right, the pleural line between them
         bone  sternum (or clavicle): one flat bone line, shadow under all of it
         sub   below the costal margin: organ and diaphragm
  state  norm, and two examples of a changed state: ics_ptx (no sliding), sub_fluid (dark stripe of fluid)
  frame  0 (one frame each for now)
Real pictures come later from a generator: write them under the same keys.
"""
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

N = 256


def font(sz, bold=True):
    for f in (("arialbd.ttf", "arial.ttf") if bold else ("arial.ttf",)):
        try:
            return ImageFont.truetype("C:/Windows/Fonts/" + f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def speckle(seed, lo, hi):
    rng = np.random.default_rng(seed)
    a = rng.random((N, N)) * 255
    a = np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))).astype(float)
    a = (a - a.min()) / (a.max() - a.min())
    return lo + (hi - lo) * a


def tile(view, state):
    g = speckle(hash((view, state)) % 1000, 18, 60)                     # soft tissue
    yy, xx = np.mgrid[0:N, 0:N]
    if view == "rib":
        y_b = 96 - 18 * np.cos((xx - 128) / 128 * np.pi / 2)             # the rib's curved surface
        g[np.abs(yy - y_b) < 3] = 235
        g[yy > y_b + 3] = 6                                              # its shadow
    elif view == "bone":
        g[np.abs(yy - 70) < 3] = 235
        g[yy > 73] = 6
    elif view == "ics":
        for cx in (30, 226):                                             # the two ribs (bat sign)
            y_b = 84 - 14 * np.cos(np.clip((xx - cx) / 52, -1, 1) * np.pi / 2)
            on = np.abs(xx - cx) < 52
            g[on & (np.abs(yy - y_b) < 3)] = 225
            g[on & (yy > y_b + 3)] = 6
        mid = (xx > 82) & (xx < 174)
        g[mid & (np.abs(yy - 112) < 2)] = 245                            # the pleural line
        for k in (1, 2):                                                 # A-lines
            g[mid & (np.abs(yy - (112 + 44 * k)) < 1)] = 120 - 30 * k
        if state == "norm":
            rng = np.random.default_rng(5)                               # a grainy band under the pleura ("sliding")
            band = mid & (yy > 114) & (yy < 250)
            g[band] = np.clip(g[band] + rng.random(band.sum()) * 40, 0, 255)
    elif view == "sub":
        g = speckle(11, 45, 95)                                          # organ
        y_d = 70 + 0.0022 * (xx - 40) ** 2                               # diaphragm
        g[np.abs(yy - y_d) < 3] = 235
        if state == "fluid":
            g[(yy < y_d - 3) & (yy > y_d - 46)] = 4                      # dark fluid above it
        else:
            g[yy < y_d - 3] = speckle(12, 20, 55)[yy < y_d - 3]
    im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, N - 1, 23], fill=(0, 0, 0))
    d.text((6, 4), "PLACEHOLDER", font=font(14), fill=(255, 170, 0))
    names = dict(rib="RIB", ics="INTERCOSTAL SPACE", bone="STERNUM / CLAVICLE", sub="BELOW COSTAL MARGIN")
    notes = {("rib", "norm"): "bone line, shadow", ("ics", "norm"): "pleural line", ("ics", "ptx"): "pleural line, NO sliding",
             ("bone", "norm"): "bone line, shadow", ("sub", "norm"): "organ, diaphragm", ("sub", "fluid"): "FLUID above diaphragm"}
    d.rectangle([0, N - 40, N - 1, N - 1], fill=(0, 0, 0))
    d.text((6, N - 38), names[view], font=font(15), fill=(255, 255, 255))
    d.text((6, N - 19), notes[(view, state)], font=font(13, False), fill=(190, 190, 190))
    return im


TILES = [("rib", "norm"), ("ics", "norm"), ("ics", "ptx"), ("bone", "norm"), ("sub", "norm"), ("sub", "fluid")]


def icon():
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([34, 56, 110, 210], 8, fill=(40, 42, 46, 255), outline=(190, 190, 190, 255), width=3)   # phone
    d.rectangle([44, 72, 100, 180], fill=(12, 14, 16, 255))
    d.pieslice([40, 60, 104, 170], 60, 120, fill=(150, 150, 150, 255))
    d.polygon([(150, 200), (206, 200), (198, 92), (158, 92)], fill=(84, 87, 92, 255), outline=(200, 200, 200, 255))  # probe
    d.rectangle([150, 200, 206, 216], fill=(20, 50, 130, 255), outline=(200, 200, 200, 255))
    d.rectangle([198, 100, 204, 196], fill=(230, 120, 20, 255))
    d.line([(110, 190), (130, 226), (160, 226), (178, 216)], fill=(190, 190, 190, 255), width=4)                # cable
    return im


def build(data, work, img2paa):
    work = Path(work)
    for sub in ("img", "ui"):
        (Path(data) / sub).mkdir(parents=True, exist_ok=True)
        (work / sub).mkdir(parents=True, exist_ok=True)
    jobs = []
    for view, state in TILES:
        key = "%s_%s_0" % (view, state)
        png = work / "img" / (key + "_co.png")
        tile(view, state).save(png)
        jobs.append((png, Path(data) / "img" / (key + "_co.paa")))
    png = work / "ui" / "ultrasound_ca.png"
    icon().save(png)
    jobs.append((png, Path(data) / "ui" / "ultrasound_ca.paa"))
    for png, paa in jobs:
        subprocess.run([str(img2paa), str(png), str(paa)], check=True, capture_output=True)
        assert paa.exists() and paa.stat().st_size > 1000, paa
    print("tiles:", ", ".join(p.stem for _, p in jobs))
