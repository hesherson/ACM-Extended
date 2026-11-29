"""The pictures and materials of the oxygen cylinders (tools/build_o2_tanks.py), painted by script after the user's
reference photographs: addons/acm_extended/data/o2/

  o2_d_co / _nohq / _smdi, o2_d.rvmat      the D cylinder's skin: u round it (the middle of the picture is on top as it
  o2_m9_co / _nohq / _smdi, o2_m9.rvmat    lies), v along it from the neck's rim (0) to the middle of the base (1).
                                           Brushed aluminium, the green painted shoulder with its chips and the ring of
                                           stamped markings, the medical gas label with the yellow oxygen diamond, the
                                           contents sticker, a half scraped caution label, a lot sticker, scratches,
                                           rubbed bands and a scuffed base. Used, not damaged: no rust, no dents.
  o2_hw_co / _nohq / _smdi, o2_hw.rvmat    everything screwed onto it (build_o2_tanks.REGIONS): the gauge's dial, the
                                           regulator body's anodising with its etched writing, the knob's numbers, the
                                           valve post's faces, and plain anodised, chrome, black, brass and plated steel.

Colours are painted as the things are and written GAIN times as bright (the game shows a picture about twice as bright
in daylight; tools/build_pocket_bvm.py).

No maker's names: the markings are the regulatory ones a cylinder and its label carry (DOT-3AL, TC-3ALM, UN1072, USP).
"""
import math
import subprocess
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import build_o2_tanks as G

GAIN = 0.42
PAPER = 1.28                # labels and the dial are written this much brighter again: white paper against bare metal
SKIN = 2048
ART = 12.0                  # label art, pixels a millimetre
FONTS = Path("C:/Windows/Fonts")

ALU = 0.74
PAINT = np.array((0.045, 0.47, 0.26))
WHITE = np.array((0.93, 0.93, 0.91))
INK = (26, 26, 28)
L_GREEN = (22, 122, 62)
L_YELLOW = (250, 214, 22)
L_RED = (200, 34, 28)
ANOD = np.array((0.05, 0.52, 0.21))
CHROME = 0.80
BLACK = 0.055
BRASS = np.array((0.74, 0.58, 0.27))


def font(size, bold=True, mono=False):
    name = ("consolab.ttf" if bold else "consola.ttf") if mono else ("arialbd.ttf" if bold else "arial.ttf")
    try:
        return ImageFont.truetype(str(FONTS / name), int(size))
    except OSError:
        return ImageFont.load_default()


def text_c(d, xy, text, f, fill, anchor="mm"):
    d.text(xy, text, font=f, fill=fill, anchor=anchor)


def blur(a, sigma):
    """Gaussian, wrapping over the edges."""
    a = np.asarray(a, np.float32)
    n = max(1, int(math.ceil(sigma * 3)))
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / sigma) ** 2)
    k = (k / k.sum()).astype(np.float32)
    for axis in (0, 1):
        out = np.zeros_like(a)
        for i, wgt in enumerate(k):
            out += wgt * np.roll(a, i - n, axis)
        a = out
    return a


def band(rng, shape, small, large):
    """Noise that repeats over the picture's edges, its features between small and large pixels; about unit spread."""
    h, w = shape
    f = np.fft.rfft2(rng.standard_normal(shape).astype(np.float32))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    k = np.sqrt(fx * fx + fy * fy)
    keep = np.exp(-(k * small) ** 2) * (1 - np.exp(-(k * large) ** 2))
    out = np.fft.irfft2(f * keep, s=shape)
    return (out / (out.std() + 1e-9)).astype(np.float32)


def streaks(rng, shape, across, along, vertical=True):
    """Brush marks: narrow one way (across pixels), long the other (along pixels)."""
    h, w = shape
    f = np.fft.rfft2(rng.standard_normal(shape).astype(np.float32))
    fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None, :]
    sy, sx = (along, across) if vertical else (across, along)
    out = np.fft.irfft2(f * np.exp(-(fy * sy) ** 2 - (fx * sx) ** 2), s=shape)
    return (out / (out.std() + 1e-9)).astype(np.float32)


def normal_map(height):
    """As tools/build_hardigg_surface.py writes its own."""
    dx = np.roll(height, -1, 1) - np.roll(height, 1, 1)
    dy = np.roll(height, -1, 0) - np.roll(height, 1, 0)
    length = np.sqrt(dx * dx + dy * dy + 1)
    return np.stack([-dx / length, dy / length, 1 / length], -1) * 127.5 + 127.5


def lines_mask(rng, shape, count, length, angle_of, width=1, box=None):
    """Scratches: straight lines, each with its own strength (0..1), on a float picture."""
    h, w = shape
    im = Image.new("F", (w, h), 0.0)
    d = ImageDraw.Draw(im)
    x0, y0, x1, y1 = box or (0, 0, w, h)
    for _ in range(count):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        ln = float(np.exp(rng.normal(math.log(length[0]), length[1])))
        a = angle_of(rng)
        dx, dy = math.cos(a) * ln / 2, math.sin(a) * ln / 2
        d.line((x - dx, y - dy, x + dx, y + dy), fill=float(rng.uniform(0.25, 1.0)), width=width)
    return np.array(im, np.float32)


# ==== label art ======================================================================================================
def mm(v):
    return int(round(v * ART))


def diamond(d, cx, cy, r, fill, outline, text_top, text_num, ink):
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=fill, outline=outline)
    k = r * 0.90
    d.line([(cx, cy - k), (cx + k, cy), (cx, cy + k), (cx - k, cy), (cx, cy - k)], fill=ink, width=max(2, int(r * 0.025)))
    # the flame over a circle
    fr = r * 0.16
    fy = cy - r * 0.40
    d.ellipse((cx - fr, fy, cx + fr, fy + 2 * fr), outline=ink, width=max(2, int(r * 0.035)))
    d.polygon([(cx, fy - fr * 1.9), (cx + fr * 0.9, fy + fr * 0.2), (cx + fr * 0.25, fy - fr * 0.25), (cx, fy + fr * 0.5),
               (cx - fr * 0.3, fy - fr * 0.2), (cx - fr * 0.9, fy + fr * 0.2)], fill=ink)
    d.line((cx - fr * 1.5, fy + 2 * fr + 3, cx + fr * 1.5, fy + 2 * fr + 3), fill=ink, width=max(2, int(r * 0.03)))
    text_c(d, (cx, cy + r * 0.12), text_top, font(r * 0.24), ink)
    text_c(d, (cx, cy + r * 0.60), text_num, font(r * 0.22), ink)


def label_main(litres):
    w, h = mm(94), mm(66)
    im = Image.new("RGBA", (w, h), (236, 236, 232, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, mm(9)), fill=L_GREEN)
    text_c(d, (w / 2, mm(4.6)), "MEDICAL GAS", font(mm(5.6)), (240, 240, 236))
    text_c(d, (mm(4), mm(15.5)), "OXYGEN,", font(mm(8.4)), INK, "lm")
    text_c(d, (mm(4), mm(24.5)), "COMPRESSED USP", font(mm(5.6)), INK, "lm")
    text_c(d, (mm(4), mm(31.2)), "UN1072", font(mm(5.6)), INK, "lm")
    small = [
        "PRODUCED BY AIR LIQUEFACTION",
        "WARNING: HIGH PRESSURE OXIDIZING GAS.",
        "VIGOROUSLY ACCELERATES COMBUSTION.",
        "Keep oil and grease away. Open valve slowly.",
        "Use only with equipment cleaned for oxygen",
        "service and rated for cylinder pressure.",
        "Close valve after each use and when empty.",
        "Rx only. For use by or on the order of a",
        "licensed practitioner. CAS 7782-44-7",
    ]
    f = font(mm(2.05), bold=False)
    fb = font(mm(2.05), bold=True)
    for k, line in enumerate(small):
        text_c(d, (mm(4), mm(36.6) + k * mm(2.75)), line, fb if k < 3 else f, INK, "lm")
    diamond(d, mm(74), mm(31), mm(17.5), L_YELLOW, INK, "OXYGEN", "2", INK)
    d.rectangle((0, h - mm(4.6), w, h), fill=L_GREEN)
    text_c(d, (w / 2, h - mm(2.3)), "CONTENTS %d LITERS AT 2015 PSIG 70 F   NON-FLAMMABLE GAS" % litres, font(mm(2.2)), (240, 240, 236))
    d.rectangle((0, 0, w - 1, h - 1), outline=(150, 150, 146), width=2)
    return im


def label_capacity(litres):
    w, h = mm(36), mm(15)
    im = Image.new("RGBA", (w, h), (238, 238, 234, 255))
    d = ImageDraw.Draw(im)
    text_c(d, (w / 2, mm(6.0)), "%d Liters" % litres, font(mm(6.6)), INK)
    text_c(d, (w / 2, mm(11.8)), "OXYGEN  USP  FULL 2015 PSI", font(mm(1.9), bold=False), INK)
    d.rectangle((0, 0, w - 1, h - 1), outline=(120, 120, 118), width=2)
    return im


def label_caution():
    w, h = mm(58), mm(44)
    im = Image.new("RGBA", (w, h), (234, 228, 222, 255))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, mm(11)), fill=L_RED)
    text_c(d, (w / 2, mm(5.6)), "CAUTION", font(mm(7.6)), (240, 236, 230))
    lines = ["NO SMOKING  NO OPEN FLAME", "OXYGEN IN USE", "Secure cylinder upright or", "lying flat. Do not drop.",
             "Do not use oil or grease", "on valve or regulator.", "Return when empty."]
    for k, line in enumerate(lines):
        text_c(d, (w / 2, mm(15.2) + k * mm(4.0)), line, font(mm(3.2 if k < 2 else 2.6), bold=k < 2), L_RED if k < 2 else INK)
    d.rectangle((mm(1), mm(1), w - mm(1), h - mm(1)), outline=L_RED, width=3)
    return im


def label_lot(rng):
    w, h = mm(44), mm(17)
    im = Image.new("RGBA", (w, h), (236, 236, 232, 255))
    d = ImageDraw.Draw(im)
    x = mm(2.5)
    while x < w - mm(2.5):
        bw = int(rng.choice([2, 2, 3, 5, 7]))
        d.rectangle((x, mm(2), x + bw, mm(9.2)), fill=INK)
        x += bw + int(rng.choice([2, 3, 3, 5]))
    text_c(d, (w / 2, mm(11.4)), "LOT 2311-0457-B   EXP 11/2028", font(mm(2.3), mono=True), INK)
    text_c(d, (w / 2, mm(14.4)), "FILLED 2023-11-14   RETEST 06/2029", font(mm(1.9), bold=False, mono=True), INK)
    return im


def worn(alpha, rng, edge=7.0, at_edge=0.8, inside=3.3, blobs=None):
    """What is left of a label: bitten at its edges and corners, nicked inside; blobs (a threshold): whole patches gone."""
    h, w = alpha.shape
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.minimum.reduce([xx, w - 1 - xx, yy, h - 1 - yy]).astype(np.float32)
    corner = np.minimum.reduce([np.hypot(xx, yy), np.hypot(w - 1 - xx, yy), np.hypot(xx, h - 1 - yy), np.hypot(w - 1 - xx, h - 1 - yy)])
    n = band(rng, (h, w), 1.6, 14) * 0.75 + band(rng, (h, w), 5, 40) * 0.65
    t = at_edge + (inside - at_edge) * np.clip(d / edge, 0, 1) - 1.2 * np.clip(1 - corner / (edge * 3.5), 0, 1)
    keep = (n < t).astype(np.float32)
    if blobs is not None:
        big = band(rng, (h, w), 7, 90) + 0.35 * band(rng, (h, w), 2, 10)
        keep *= (big < blobs).astype(np.float32)
    return alpha * np.clip(blur(keep, 0.6), 0, 1)


# ==== a cylinder's skin ==============================================================================================
def skin_maps(tank, seed):
    rng = np.random.default_rng(seed)
    info = G.TANKS[tank]
    tab = G.profile_table(info["length"])
    W = H = SKIN
    R = G.CYL_R
    s = (np.arange(H) + 0.5) / H * tab["total"]
    h_row = np.interp(s, tab["s"], tab["h"])
    r_row = np.interp(s, tab["s"], tab["r"])
    px_x = W / (2 * math.pi * R * 1000)             # pixels a millimetre round the wall
    px_y = H / (tab["total"] * 1000)                # and along the skin
    hs = tab["wall_top"]
    low = int(np.argmin(np.abs(tab["h"] - 0.0)))    # the profile point the cylinder stands on
    s_low = tab["s"][low]

    def row_of(hh):
        """The picture's row at a height on the wall or shoulder."""
        up = slice(0, low + 1)
        return float(np.interp(-hh, -tab["h"][up], tab["s"][up]) / tab["total"] * H)
    base = s > s_low                                # rows of the base
    corner = (~base) & (h_row < G.BASE_CORNER)
    yy = np.arange(H)[:, None]

    # ---- smooth satin aluminium (B410: "the entire silver part on the oxygen tank should look smoother without all
    # the vertical streaks going down the tank. keep the wear marks but get rid of the streaks", 2026-11-28; before,
    # brushing along the tank was painted 7.5 % strong and raised). Only a soft unevenness and the metal's fine grain
    # are left; the stains, scratches, rub bands and scuffs below are as they were.
    st = streaks(rng, (H, W), 1.3, 500) * 0.65 + streaks(rng, (H, W), 3.5, 140) * 0.35    # (kept: the same wear as before)
    lowf = band(rng, (H, W), 70, 700)
    fine = band(rng, (H, W), 1.0, 5)
    grey = ALU * (1 + 0.022 * lowf + 0.012 * fine)
    height = 0.0 * st
    spec = np.full((H, W), 0.42, np.float32)
    gloss = np.full((H, W), 0.46, np.float32)

    # ---- the wall's life: stains, scratches, the bands where it rubs in its rack and bag
    stain = np.clip(band(rng, (H, W), 60, 520) - 0.4, 0, 2.5) / 2.5
    grey *= 1 - 0.07 * stain
    gloss -= 0.10 * stain
    r_top, r_bot = row_of(hs), row_of(G.BASE_CORNER)
    around = lambda g: g.normal(0, 0.16)                                                       # noqa: E731
    lengthwise = lambda g: g.normal(math.pi / 2, 0.22)                                         # noqa: E731
    anyway = lambda g: g.uniform(0, math.pi)                                                   # noqa: E731
    area = (r_bot - r_top) / H
    sc = (lines_mask(rng, (H, W), int(640 * area), (70, 0.8), around, box=(0, r_top, W, r_bot))
          + lines_mask(rng, (H, W), int(380 * area), (110, 0.7), lengthwise, box=(0, r_top, W, r_bot))
          + lines_mask(rng, (H, W), int(260 * area), (40, 0.9), anyway, box=(0, r_top, W, r_bot)))
    sc = np.clip(blur(sc, 0.55), 0, 1)
    light = (band(rng, (H, W), 40, 300) > -0.4).astype(np.float32)                              # most are bright, some dirty
    grey += sc * (0.12 * light - 0.12 * (1 - light))
    height -= 0.5 * sc
    for hb, tall in ((0.058, 0.014), (hs - 0.048, 0.016)) if tank == "d" else ((0.045, 0.013), (hs - 0.036, 0.013)):
        rb = row_of(hb)
        w_ = np.exp(-((yy - rb) / (tall * 1000 * px_y / 2)) ** 2)
        rub = np.clip(streaks(rng, (H, W), 1.1, 90, vertical=False) * 0.5 + 0.5 + 0.4 * band(rng, (H, W), 20, 200), 0, 1.6)
        grey += 0.05 * w_ * rub
        gloss -= 0.10 * w_ * rub
    # the foot of the wall and the edge it stands on: dragged over floors
    foot = np.clip(1 - (h_row - G.BASE_CORNER) / 0.028, 0, 1)[:, None] * (~base)[:, None]
    scuff = lines_mask(rng, (H, W), 700, (26, 0.7), anyway, box=(0, r_bot - 0.030 * 1000 * px_y, W, row_of(0.0) + 6))
    scuff = np.clip(blur(scuff, 0.5), 0, 1)
    grey += foot * (0.05 * band(rng, (H, W), 3, 30) + 0.14 * scuff - 0.05)
    gloss -= 0.16 * foot
    colour = grey[..., None] * np.array((1.0, 1.0, 1.015), np.float32)

    # ---- the base: turned, dull, grimy in its hollow, bright where it stands
    rings = streaks(rng, (H, W), 3.5, 5000, vertical=False)
    b = base[:, None].astype(np.float32)
    stand = np.exp(-((r_row - (R - G.BASE_CORNER)) / 0.0045) ** 2)[:, None] * b
    hollow = np.clip(1 - r_row / 0.036, 0, 1)[:, None] * b
    bgrey = 0.50 * (1 + 0.035 * rings + 0.06 * lowf + 0.05 * band(rng, (H, W), 3, 40)) + 0.16 * stand * (0.6 + 0.4 * band(rng, (H, W), 2, 14)) - 0.14 * hollow
    grime = np.clip(band(rng, (H, W), 8, 90) * 0.5 + 0.35 + 0.5 * hollow, 0, 1)
    # (scuffs from the floors it has stood on; no rust: aluminium does not)
    bsc = np.clip(blur(lines_mask(rng, (H, W), 520, (60, 0.8), anyway, box=(0, row_of(0.0), W, H)), 0.5), 0, 1)
    bgrey += 0.11 * bsc
    bcol = bgrey[..., None] * (1 - 0.30 * grime[..., None] * np.array((0.80, 0.90, 1.10), np.float32))
    colour = colour * (1 - b[..., None]) + bcol * b[..., None]
    spec = spec * (1 - b) + (0.20 + 0.18 * stand) * b
    gloss = gloss * (1 - b) + (0.24 + 0.2 * stand) * b
    height = height * (1 - b) + 0.03 * rings * b

    # ---- the green paint over the shoulder and neck
    edge = hs - G.PAINT_BELOW
    wob = (band(rng, (1, W), 6, 80)[0] * 0.25 + band(rng, (1, W), 1.5, 6)[0] * 0.10) * px_y      # rows
    paint = np.clip((row_of(edge) + wob[None, :] - yy) / 1.2 + 0.5, 0, 1)
    pcol = PAINT[None, None, :] * (1 + 0.05 * band(rng, (H, W), 14, 160) + 0.02 * fine)[..., None]
    # worn where it is knocked: the widest of the shoulder, the neck's rim, and here and there
    ex = (np.exp(-((h_row - (hs + 0.004)) / 0.016) ** 2) * 1.0 + np.exp(-((h_row - info["length"]) / 0.006) ** 2) * 1.2
          + np.exp(-((h_row - (hs + 0.030)) / 0.03) ** 2) * 0.35)[:, None]
    n = band(rng, (H, W), 2.2, 30) * 0.8 + band(rng, (H, W), 1.0, 7) * 0.45 + band(rng, (H, W), 14, 120) * 0.55
    chips = (n > (2.95 - 1.40 * np.clip(ex, 0, 1.2))).astype(np.float32)
    psc = lines_mask(rng, (H, W), 70, (30, 0.8), anyway, box=(0, 0, W, row_of(edge)))
    psc += lines_mask(rng, (H, W), 26, (110, 0.6), around, width=2, box=(0, row_of(hs + 0.024), W, row_of(edge)))
    chips = np.clip(np.maximum(chips, (blur(psc, 0.5) > 0.30).astype(np.float32)), 0, 1)
    chips = np.clip(blur(chips, 0.6) * 1.3, 0, 1)
    rim = np.clip(blur(chips, 2.2) * 1.6 - chips, 0, 1)
    painted = paint * (1 - chips)
    bare = grey[..., None] * 0.90 * np.array((1.0, 1.0, 1.01), np.float32)
    under = colour * (1 - paint[..., None]) + bare * paint[..., None]
    pcol = pcol * (1 - 0.45 * rim[..., None])
    # dust settled in the fillet under the neck
    fillet = np.exp(-((h_row - (info["length"] - G.NECK_LEN - 0.004)) / 0.005) ** 2)[:, None]
    pcol = pcol * (1 - 0.22 * fillet[..., None]) + 0.05 * fillet[..., None]
    colour = under * (1 - painted[..., None]) + pcol * painted[..., None]
    spec = spec * (1 - painted) + 0.26 * painted
    gloss = gloss * (1 - painted) + (0.74 - 0.25 * fillet - 0.2 * rim) * painted
    height = height * (1 - painted) + 0.45 * painted

    # ---- the ring of stamped markings, under the paint
    stamp_h = hs + G.STAMP_UP
    r_st = float(np.interp(row_of(stamp_h) / H * tab["total"], tab["s"], tab["r"]))
    text = "DOT-3AL2015    TC-3ALM139    %s    AD0774182    USA    06 A 19 +    T %s LB    O2" % (info["mark"], info["tare"])
    cap = 4.6                                                                                   # mm
    art = Image.new("L", (mm(cap * 0.74 * len(text) + 8), mm(cap * 1.6)), 0)
    ImageDraw.Draw(art).text((art.width / 2, art.height / 2), text, font=font(mm(cap * 1.36)), fill=255, anchor="mm")
    sx, sy = px_x * R / r_st, px_y
    tw, th = int(art.width / ART * sx), int(art.height / ART * sy)
    if tw > W * 0.92:
        th = int(th * W * 0.92 / tw); tw = int(W * 0.92)
    small = np.asarray(art.resize((tw, th), Image.LANCZOS), np.float32) / 255
    stamp = np.zeros((H, W), np.float32)
    y0, x0 = int(row_of(stamp_h) - th / 2), int(W / 2 - tw / 2)
    stamp[y0:y0 + th, x0:x0 + tw] = small
    stamp = blur(stamp, 0.7)
    shade = np.roll(stamp, 1, 0) - np.roll(stamp, -1, 0)                                         # lit from above
    colour *= (1 - 0.42 * stamp[..., None])
    colour += 0.07 * np.clip(shade, -1, 1)[..., None]
    height -= 1.5 * stamp
    gloss -= 0.15 * stamp

    # ---- labels on the wall
    def put(art_im, u, hh, keep_fn, sp=0.16, gl=0.42, raise_=0.4, residue=False):
        nonlocal colour, spec, gloss, height
        w_, h_ = max(2, int(round(art_im.width / ART * px_x))), max(2, int(round(art_im.height / ART * px_y)))
        a = np.asarray(art_im.resize((w_, h_), Image.LANCZOS), np.float32) / 255
        x0_, y0_ = int(round(u * W - w_ / 2)), int(round(row_of(hh) - h_ / 2))
        full = a[..., 3]
        alpha = keep_fn(full)
        rgb = a[..., :3] * (0.94 + 0.05 * band(rng, (h_, w_), 4, 60))[..., None]               # handled, a little grey
        rgb = rgb * (1 - 0.10 * np.clip(band(rng, (h_, w_), 10, 90), 0, 2)[..., None]) * PAPER
        sl = (slice(y0_, y0_ + h_), slice(x0_, x0_ + w_))
        if residue:
            gone = full - alpha
            colour[sl] = colour[sl] * (1 - 0.16 * gone[..., None] * np.array((0.9, 1.0, 1.25), np.float32))
            gloss[sl] -= 0.22 * gone
        colour[sl] = colour[sl] * (1 - alpha[..., None]) + rgb * alpha[..., None]
        spec[sl] = spec[sl] * (1 - alpha) + sp * alpha
        gloss[sl] = gloss[sl] * (1 - alpha) + gl * alpha
        height[sl] = height[sl] * (1 - alpha) + raise_ * alpha

    d_tank = tank == "d"
    put(label_main(info["litres"]), 0.5, hs - (0.118 if d_tank else 0.082), lambda a: worn(a, rng, edge=6, at_edge=1.3, inside=3.6))
    put(label_capacity(info["litres"]), 0.305, hs - (0.036 if d_tank else 0.030), lambda a: worn(a, rng, edge=5, at_edge=1.0, inside=3.4))
    put(label_caution(), 0.815, hs - (0.105 if d_tank else 0.085), lambda a: worn(a, rng, edge=9, at_edge=0.2, inside=2.6, blobs=0.15), residue=True)
    put(label_lot(rng), 0.56 if d_tank else 0.20, (0.070 if d_tank else 0.052), lambda a: worn(a, rng, edge=5, at_edge=0.9, inside=3.2))

    smdi = np.stack([np.ones((H, W), np.float32), np.clip(spec, 0.04, 0.9), np.clip(gloss, 0.05, 0.9)], -1)
    return dict(co=np.clip(colour * GAIN, 0, 1) * 255, nohq=normal_map(height * 1.7), smdi=smdi * 255)


# ==== the hardware picture ===========================================================================================
def dial_art(size):
    """The gauge's face: 0 to 3000 psi over three quarters of a turn, REFILL in red, FULL in green."""
    S = size * 2
    im = Image.new("RGB", (S, S), (236, 235, 228))
    d = ImageDraw.Draw(im)
    c, Rd = S / 2, S / 2 * 0.985

    def ang(psi):
        return math.radians(225 - 270 * psi / 3000)

    def pt(psi, r):
        a = ang(psi)
        return (c + Rd * r * math.cos(a), c - Rd * r * math.sin(a))

    def arc_band(p0, p1, r0, r1, fill):
        pts = [pt(p, r1) for p in np.linspace(p0, p1, 40)] + [pt(p, r0) for p in np.linspace(p1, p0, 40)]
        d.polygon(pts, fill=fill)
    arc_band(0, 500, 0.66, 0.86, L_RED)
    arc_band(1800, 2300, 0.66, 0.86, (30, 150, 70))
    d.ellipse((c - Rd, c - Rd, c + Rd, c + Rd), outline=(40, 40, 40), width=int(S * 0.006))
    for psi in range(0, 3001, 100):
        major = psi % 500 == 0
        d.line([pt(psi, 0.86), pt(psi, 0.94 if major else 0.905)], fill=INK, width=int(S * (0.008 if major else 0.004)))
    d.arc((c - Rd * 0.86, c - Rd * 0.86, c + Rd * 0.86, c + Rd * 0.86), -225 - 0.5, 45.5, fill=INK, width=int(S * 0.004))
    for psi, label in ((0, "0"), (1000, "1000"), (2000, "2000"), (3000, "3000")):
        text_c(d, pt(psi, 0.52 if psi in (1000, 2000) else 0.60), label, font(S * 0.062), INK)

    def along(text, psi, r, size_, fill):
        f = font(size_)
        box = f.getbbox(text)
        t = Image.new("RGBA", (box[2] + 8, box[3] + 8), (0, 0, 0, 0))
        ImageDraw.Draw(t).text((4, 4), text, font=f, fill=fill)
        t = t.rotate(math.degrees(ang(psi)) - 90, expand=True, resample=Image.BICUBIC)
        x, y = pt(psi, r)
        im.paste(t, (int(x - t.width / 2), int(y - t.height / 2)), t)
    along("REFILL", 250, 0.76, S * 0.042, (244, 240, 232))
    along("FULL", 2050, 0.76, S * 0.050, (244, 240, 232))
    text_c(d, (c + Rd * 0.40, c + Rd * 0.66), "psi", font(S * 0.05, bold=False), INK)
    text_c(d, (c, c + Rd * 0.50), "OXYGEN", font(S * 0.064), (24, 128, 64))
    text_c(d, (c, c + Rd * 0.635), "USE NO OIL", font(S * 0.05), L_RED)
    text_c(d, (c, c + Rd * 0.80), "CGA 870   EN 837-1   CL 2.5", font(S * 0.022, bold=False), INK)
    # the pointer at a full cylinder, 2015 psi, from under the hub
    a = ang(2015)
    tip = (c + Rd * 0.80 * math.cos(a), c - Rd * 0.80 * math.sin(a))
    na = a + math.pi / 2
    wdt = Rd * 0.022
    d.polygon([tip, (c + wdt * math.cos(na), c - wdt * math.sin(na)), (c - Rd * 0.30 * math.cos(a), c + Rd * 0.30 * math.sin(a)),
               (c - wdt * math.cos(na), c + wdt * math.sin(na))], fill=(18, 18, 18))
    # the hub: a turned, plated cap with its screw
    hr = Rd * 0.25
    for k in range(60):
        f_ = k / 59
        g = int(150 + 70 * math.sin(f_ * math.pi) * (0.6 + 0.4 * math.cos(f_ * 23)))
        d.ellipse((c - hr * (1 - f_), c - hr * (1 - f_), c + hr * (1 - f_), c + hr * (1 - f_)), fill=(g, g, int(g * 0.98)))
    d.ellipse((c - hr, c - hr, c + hr, c + hr), outline=(70, 70, 70), width=int(S * 0.004))
    d.ellipse((c - hr * 0.30, c - hr * 0.30, c + hr * 0.30, c + hr * 0.30), fill=(110, 110, 108), outline=(60, 60, 60), width=3)
    d.line((c - hr * 0.22, c, c + hr * 0.22, c), fill=(40, 40, 40), width=int(S * 0.006))
    return im.resize((size, size), Image.LANCZOS)


def hw_maps(seed):
    rng = np.random.default_rng(seed)
    A = G.ATLAS
    colour = np.full((A, A, 3), 0.5, np.float32)
    spec = np.full((A, A), 0.3, np.float32)
    gloss = np.full((A, A), 0.4, np.float32)
    height = np.zeros((A, A), np.float32)

    def sl(name):
        x0, y0, x1, y1 = G.REGIONS[name]
        return (slice(y0, y1), slice(x0, x1)), (y1 - y0, x1 - x0)

    # ---- the dial
    s_, (h, w) = sl("dial")
    face = np.asarray(dial_art(w), np.float32) / 255
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.hypot(xx - w / 2, yy - h / 2) / (w / 2)
    face = face * (1 - 0.10 * np.clip(rr - 0.55, 0, 1)[..., None] * np.array((0.6, 0.8, 1.6), np.float32))      # aged at its rim
    face *= (1 - 0.04 * np.clip(band(rng, (h, w), 6, 80), 0, 2))[..., None]
    colour[s_] = face * PAPER
    hub = rr < 0.25
    spec[s_] = np.where(hub, 0.7, 0.06)
    gloss[s_] = np.where(hub, 0.7, 0.2)

    # ---- the regulator's body: green anodising, turned; white etched writing; a lot sticker behind
    s_, (h, w) = sl("body")
    turn = streaks(rng, (h, w), 1.2, 4000, vertical=True)            # tool marks run round the body: along v, narrow in u
    g = (1 + 0.06 * turn + 0.035 * band(rng, (h, w), 40, 400))
    body = ANOD[None, None, :] * g[..., None]
    px_u = w / ((G.BODY_X[1] - G.BODY_X[0]) * 1000)                  # along the body
    px_v = h / (2 * math.pi * G.BODY_R * 1000)                       # round it
    art = Image.new("L", (w * 2, h * 2), 0)
    d = ImageDraw.Draw(art)
    lines = ["O2 REGULATOR  CGA 870", "FLOW 0-25 L/min", "INLET 3000 PSI MAX", "OUTLET 50 PSI", "BRASS SLEEVED",
             "USE NO OIL", "SN 2209-04417"]
    v0 = 52 / 360 * h * 2 - (len(lines) - 1) / 2 * 2.9 * px_v * 2
    for k, line in enumerate(lines):
        d.text((w * 2 * 0.085, v0 + k * 2.9 * px_v * 2), line, font=font(2.25 * px_v * 2, bold=k in (0, 5)), fill=255, anchor="lm")
    # the mark the knob's numbers are read against, at the knob's end
    ym = 40 / 360 * h * 2
    d.polygon([(4, ym), (w * 2 * 0.06, ym - 1.4 * px_v * 2), (w * 2 * 0.06, ym + 1.4 * px_v * 2)], fill=255)
    etched = np.asarray(art.resize((w, h), Image.LANCZOS), np.float32) / 255
    body = body * (1 - etched[..., None]) + 0.86 * etched[..., None]
    # a silver sticker on the far side from the gauge
    lab = Image.new("RGB", (int(30 * px_u), int(13 * px_v)), (176, 178, 180))
    dl = ImageDraw.Draw(lab)
    x = 6
    while x < lab.width - 8:
        bw = int(rng.choice([1, 2, 2, 3]))
        dl.rectangle((x, 5, x + bw, lab.height * 0.55), fill=(20, 20, 22))
        x += bw + int(rng.choice([1, 2, 3]))
    dl.text((lab.width / 2, lab.height * 0.78), "REF 870-25  2022-09", font=font(lab.height * 0.2, mono=True), fill=(20, 20, 22), anchor="mm")
    la = np.asarray(lab, np.float32) / 255
    ly, lx = int(h * 0.5 - la.shape[0] / 2), int(w * 0.52 - la.shape[1] / 2)
    keep = worn(np.ones(la.shape[:2], np.float32), rng, edge=4, at_edge=1.0, inside=3.2)
    body[ly:ly + la.shape[0], lx:lx + la.shape[1]] = body[ly:ly + la.shape[0], lx:lx + la.shape[1]] * (1 - keep[..., None]) + la * keep[..., None]
    # wear: its edges rubbed through to bright metal, nicks, fine scratches
    uu = (np.arange(w) + 0.5) / w
    edge = np.clip(1 - np.minimum(uu, 1 - uu) / 0.035, 0, 1)[None, :]
    n = band(rng, (h, w), 1.5, 12) * 0.7 + band(rng, (h, w), 6, 60) * 0.6
    through = np.clip(blur(((n > 2.5 - 2.3 * edge).astype(np.float32)), 0.6) * 1.2, 0, 1)
    sc = np.clip(blur(lines_mask(rng, (h, w), 70, (30, 0.8), lambda g_: g_.uniform(0, math.pi)), 0.5), 0, 1) * 0.6
    through = np.clip(through + sc, 0, 1)
    body = body * (1 - through[..., None]) + 0.72 * through[..., None]
    colour[s_] = body
    spec[s_] = 0.22 - 0.15 * etched + 0.2 * through
    gloss[s_] = 0.58 - 0.3 * etched - 0.1 * through
    height[s_] = -0.4 * etched + 0.15 * turn

    # ---- the knob's ring of numbers
    s_, (h, w) = sl("ring")
    art = Image.new("L", (w * 4, h * 4), 0)
    d = ImageDraw.Draw(art)
    nums = ["0", "0.5", "1", "2", "3", "4", "6", "8", "10", "15", "25"]
    for k, t in enumerate(nums):
        phi = 40 + (k - nums.index("15")) * 360 / len(nums)
        d.text((w * 2, (phi % 360) / 360 * h * 4), t, font=font(w * 4 * (0.50 if len(t) < 3 else 0.40)), fill=255, anchor="mm")
        # a tick between the numbers
        yt = ((phi + 180 / len(nums)) % 360) / 360 * h * 4
        d.line((w * 4 * 0.80, yt, w * 4 * 0.97, yt), fill=140, width=5)
    nm = np.asarray(art.resize((w, h), Image.LANCZOS), np.float32) / 255
    ring = BLACK * (1 + 0.25 * band(rng, (h, w), 2, 30))[..., None] * np.ones(3, np.float32)
    ring = ring * (1 - nm[..., None]) + 0.84 * nm[..., None] * (0.9 + 0.1 * np.clip(band(rng, (h, w), 3, 30), -1, 1))[..., None]
    colour[s_] = ring
    spec[s_] = 0.07
    gloss[s_] = 0.25

    # ---- the valve post's four faces: plated, brushed along the post
    half_w = (G.POST_HALF - G.POST_CHAMFER) * 1000
    post_len = (G.V_POST1 - G.V_POST0) * 1000
    for name in ("post0", "post1", "post2", "post3"):
        s_, (h, w) = sl(name)
        px_w, px_h = w / (2 * half_w), h / post_len
        g = CHROME * (1 + 0.04 * streaks(rng, (h, w), 1.2, 300) + 0.03 * band(rng, (h, w), 20, 200))
        hgt = np.zeros((h, w), np.float32)
        im = Image.new("F", (w * 2, h * 2), 0.0)
        d = ImageDraw.Draw(im)
        ring_im = Image.new("F", (w * 2, h * 2), 0.0)
        dr = ImageDraw.Draw(ring_im)

        def hole(xmm, hgt_m, dia):
            cx = (w / 2 + xmm * px_w) * 2
            cy = (G.V_POST1 - hgt_m) * 1000 * px_h * 2
            rx, ry = dia / 2 * px_w * 2, dia / 2 * px_h * 2
            dr.ellipse((cx - rx * 1.22, cy - ry * 1.22, cx + rx * 1.22, cy + ry * 1.22), fill=1.0)
            d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=1.0)
        if name == "post0":
            hole(0, G.PORT_H, 7.0)
            hole(-G.PIN_SIDE * 1000, G.PORT_H - G.PIN_DROP, 4.4)
            hole(G.PIN_SIDE * 1000, G.PORT_H - G.PIN_DROP, 4.4)
        if name == "post1":
            hole(0, G.PORT_H, 5.5)
        stamp = Image.new("L", (w * 2, h * 2), 0)
        ds = ImageDraw.Draw(stamp)
        if name in ("post2", "post3"):
            ds.text((w, h * 2 * 0.05), "CGA 870" if name == "post2" else "O2  3360", font=font(w * 2 * 0.15), fill=255, anchor="mm")
            ds.text((w, h * 2 * 0.935), "07 22" if name == "post3" else "", font=font(w * 2 * 0.15), fill=255, anchor="mm")
        hl = np.asarray(im.resize((w, h), Image.LANCZOS), np.float32)
        rg = np.clip(np.asarray(ring_im.resize((w, h), Image.LANCZOS), np.float32) - hl, 0, 1)
        stp = np.asarray(stamp.resize((w, h), Image.LANCZOS), np.float32) / 255
        g = g * (1 - 0.35 * stp) * (1 + 0.12 * rg)
        g = g * (1 - hl) + 0.05 * hl
        hgt -= 2.5 * hl + 1.0 * stp
        colour[s_] = g[..., None] * np.array((1.0, 1.0, 1.02), np.float32)
        spec[s_] = 0.55 - 0.5 * hl
        gloss[s_] = 0.78 - 0.5 * hl - 0.2 * stp
        height[s_] = hgt

    # ---- plain surfaces (they repeat from side to side, so a turned part has no seam)
    def plain(name, base, sp, gl, grain=0.04, lines=0, along_v=True, nicks=0.0, nick_to=0.7, dust=0.0):
        s2, (h2, w2) = sl(name)
        g2 = 1 + grain * streaks(rng, (h2, w2), 1.3, 500, vertical=along_v) + 0.03 * band(rng, (h2, w2), 30, 300)
        c = np.asarray(base, np.float32) * np.ones(3, np.float32)
        out = c[None, None, :] * g2[..., None]
        if lines:
            scr = np.clip(blur(lines_mask(rng, (h2, w2), lines, (40, 0.8), lambda g_: g_.uniform(0, math.pi)), 0.5), 0, 1)
            out = out * (1 + 0.22 * scr[..., None]) if np.mean(c) < 0.6 else out * (1 - 0.14 * scr[..., None])
        mark = np.zeros((h2, w2), np.float32)
        if nicks:
            nn = band(rng, (h2, w2), 1.4, 9) * 0.8 + band(rng, (h2, w2), 5, 50) * 0.5
            mark = np.clip(blur((nn > nicks).astype(np.float32), 0.6) * 1.3, 0, 1)
            out = out * (1 - mark[..., None]) + nick_to * mark[..., None]
        if dust:
            dn = np.clip(band(rng, (h2, w2), 1.0, 4) - 1.7, 0, 1) + 0.3 * np.clip(band(rng, (h2, w2), 20, 200), 0, 1)
            out = out + dust * dn[..., None]
        colour[s2] = out
        spec[s2] = sp
        gloss[s2] = gl - 0.2 * mark
        return s2, (h2, w2)
    plain("anod", ANOD, 0.10, 0.50, grain=0.05, lines=40, along_v=False, nicks=2.9)
    plain("chrome", (CHROME, CHROME, CHROME * 1.02), 0.58, 0.80, grain=0.03, lines=110)
    plain("black", (BLACK, BLACK, BLACK), 0.06, 0.22, grain=0.10, lines=50, nicks=3.1, nick_to=0.16, dust=0.05)
    plain("brass", BRASS, 0.66, 0.62, grain=0.05, lines=60, nicks=2.4, nick_to=np.mean(BRASS) * 0.62)
    plain("bar", (0.70, 0.70, 0.71), 0.74, 0.66, grain=0.05, lines=90, nicks=2.9, nick_to=0.45)
    # the screw's thread: about one turn each 1.25 mm of its 32 mm
    s_, (h, w) = plain("steel", (0.64, 0.64, 0.65), 0.66, 0.6, grain=0.03)
    turns = 26
    ph = (np.arange(h)[:, None] + 0.5) / h * turns * 2 * math.pi + (np.arange(w)[None, :] + 0.5) / w * 2 * math.pi
    thread = np.sin(ph)
    colour[s_] *= (0.80 + 0.24 * thread)[..., None]
    height[s_] = 1.6 * thread

    smdi = np.stack([np.ones((A, A), np.float32), np.clip(spec, 0.03, 0.97), np.clip(gloss, 0.05, 0.95)], -1)
    return dict(co=np.clip(colour * GAIN, 0, 1) * 255, nohq=normal_map(height * 1.5), smdi=smdi * 255)


# ==== files ==========================================================================================================
RVMAT = """// Written by tools/o2_tank_textures.py.
ambient[] = {1, 1, 1, 1};
diffuse[] = {1, 1, 1, 1};
forcedDiffuse[] = {0, 0, 0, 0};
emmisive[] = {0, 0, 0, 1};
specular[] = {%(spec)s, %(spec)s, %(spec)s, 1};
specularPower = %(power)s;
PixelShaderID = "Super";
VertexShaderID = "Super";
class Stage1 {
    texture = "%(prefix)s%(name)s_nohq.paa";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage2 {
    texture = "#(argb,8,8,3)color(0.5,0.5,0.5,0.5,DT)";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage3 {
    texture = "#(argb,8,8,3)color(0,0,0,0,MC)";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage4 {
    texture = "#(argb,8,8,3)color(1,1,1,1,AS)";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage5 {
    texture = "%(prefix)s%(name)s_smdi.paa";
    uvSource = "tex";
    class uvTransform { aside[] = {1, 0, 0}; up[] = {0, 1, 0}; dir[] = {0, 0, 0}; pos[] = {0, 0, 0}; };
};
class Stage6 {
    texture = "#(ai,32,128,1)fresnel(%(fresnel)s)";
    uvSource = "none";
};
class Stage7 {
    texture = "a3\\data_f\\env_land_co.paa";
    useWorldEnvMap = "true";
    uvSource = "none";
};
"""
LOOKS = {
    "o2_d": dict(spec="0.38", power="55", fresnel="1.3,7.0"),
    "o2_m9": dict(spec="0.38", power="55", fresnel="1.3,7.0"),
    "o2_hw": dict(spec="0.45", power="90", fresnel="1.3,7.0"),
}
SEEDS = {"o2_d": 4250, "o2_m9": 2550, "o2_hw": 870}
SIZES = {"co": 1.0, "nohq": 1.0, "smdi": 0.5}


def build(data, prefix, png_only=False, png_dir=None, only=None):
    data = Path(data)
    data.mkdir(parents=True, exist_ok=True)
    png_dir = Path(png_dir) if png_dir else data / "_png"
    png_dir.mkdir(parents=True, exist_ok=True)
    hemtt = shutil.which("hemtt")
    for name in LOOKS:
        if only and name not in only:
            continue
        maps = hw_maps(SEEDS[name]) if name == "o2_hw" else skin_maps(name[3:], SEEDS[name])
        for kind, arr in maps.items():
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            if SIZES[kind] != 1.0:
                im = im.resize((int(im.width * SIZES[kind]), int(im.height * SIZES[kind])), Image.LANCZOS)
            png = png_dir / ("%s_%s.png" % (name, kind))
            im.save(png)
            if png_only:
                continue
            if hemtt is None:
                print("hemtt not found: %s_%s.paa not made" % (name, kind))
                continue
            paa = data / ("%s_%s.paa" % (name, kind))
            paa.unlink(missing_ok=True)
            subprocess.run([hemtt, "utils", "paa", "convert", str(png), str(paa)], check=True, stdout=subprocess.DEVNULL)
        (data / (name + ".rvmat")).write_text(RVMAT % dict(LOOKS[name], prefix=prefix, name=name), encoding="utf-8", newline="\r\n")
        print("painted", name)
    if not png_only and png_dir == data / "_png":
        shutil.rmtree(png_dir, ignore_errors=True)
