"""The pictures of the NAR Wheeled Litter Carrier and its transport case (B417, 2026-12-04: "heavily overhaul the
textures, look and function of the wheeled carrier. the crate also needs some serious work too"; the user's ten
reference photographs). Written by tools/build_wheeled_carrier.py into addons/acme_talon/carrier/data:

  wlc_co / _nohq / _smdi, wlc.rvmat             one picture for the carrier: its olive powder coat (worn at the edges
                                                and scuffed), the knobbed tyre's tread and sidewall, black moulded
                                                plastic, plated steel, olive webbing, grey foam, ribbed rubber, the
                                                data plate and warning labels. REGIONS says where each is.
  wlc_case_co / _nohq / _smdi, wlc_case.rvmat   the case's black rotomoulded shell: orange-peel skin, grey scuffs and
                                                scratches from being dragged and stacked.

Colours are written half as bright as they are to be seen (as tools/o2_tank_textures.py, whose helpers are used).
No maker's name or mark is drawn.
"""
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from o2_tank_textures import RVMAT, band, blur, font, lines_mask, normal_map, streaks, text_c

HALF = 0.5
ATLAS = 2048
REGIONS = {                                  # pixels (x0, y0, x1, y1)
    "paint": (0, 0, 1024, 1024),             # olive powder coat
    "tread": (1024, 0, 2048, 384),           # u along the tyre (an eighth of its way round), v across the tread
    "wall": (1024, 384, 2048, 640),          # the tyre's sidewall: u along, v from the rim (0) to the tread (1)
    "black": (1024, 640, 1536, 1024),        # moulded black plastic: the wheel, the clamp blocks, the brake
    "steel": (1536, 640, 2048, 1024),        # zinc plated bolts, the spring, the axle
    "web": (0, 1024, 512, 1536),             # olive webbing
    "foam": (512, 1024, 1536, 1536),         # grey closed-cell foam
    "grip": (1536, 1024, 2048, 1536),        # ribbed black rubber: handle grips and feet
    "label": (0, 1536, 1024, 2048),          # the data plate and the labels
    "bare": (1024, 1536, 2048, 2048),        # paint rubbed through to the metal: feet, clamp seats, the axle's ends
}
TREAD_REPEAT = 8

OLIVE = np.array((0.375, 0.430, 0.255))
OLIVE_DARK = np.array((0.205, 0.240, 0.150))
PRIMER = np.array((0.50, 0.50, 0.46))
METAL = np.array((0.62, 0.62, 0.60))
RUBBER = np.array((0.085, 0.085, 0.085))
PLASTIC = np.array((0.075, 0.077, 0.080))
ZINC = np.array((0.66, 0.67, 0.68))
WEB = np.array((0.265, 0.300, 0.170))
FOAM = np.array((0.42, 0.40, 0.385))
SHELL = np.array((0.190, 0.190, 0.193))
SCUFF = np.array((0.40, 0.40, 0.39))


def region(name):
    x0, y0, x1, y1 = REGIONS[name]
    return slice(y0, y1), slice(x0, x1), (y1 - y0, x1 - x0)


def carrier_maps(seed=4170):
    rng = np.random.default_rng(seed)
    co = np.zeros((ATLAS, ATLAS, 3), np.float32)
    hgt = np.zeros((ATLAS, ATLAS), np.float32)
    spec = np.full((ATLAS, ATLAS), 0.2, np.float32)
    gloss = np.full((ATLAS, ATLAS), 0.3, np.float32)

    def put(name, colour, height=None, sp=0.2, gl=0.3):
        ys, xs, _ = region(name)
        co[ys, xs] = colour
        if height is not None:
            hgt[ys, xs] = height
        spec[ys, xs] = sp
        gloss[ys, xs] = gl

    # ---- olive powder coat: a fine orange peel, slow changes of shade, dust in the low places, small chips to the
    # primer and the metal, a few long scratches, and rub marks where straps and hands go
    ys, xs, shp = region("paint")
    peel = band(rng, shp, 2.0, 9)
    slow = band(rng, shp, 60, 500)
    dust = np.clip(band(rng, shp, 14, 120) - 0.5, 0, 2) / 2
    shade = 1 + 0.035 * peel + 0.06 * slow
    c = OLIVE[None, None, :] * shade[..., None]
    c = c * (1 - 0.30 * dust[..., None]) + np.array((0.36, 0.33, 0.26)) * 0.30 * dust[..., None]
    chips = (band(rng, shp, 3.5, 16) > 2.40).astype(np.float32)
    chips = np.clip(blur(chips, 0.9) * 1.8, 0, 1)
    core = np.clip(blur((band(rng, shp, 3.5, 16) > 2.6).astype(np.float32), 0.7) * 2, 0, 1) * chips
    c = c * (1 - chips[..., None]) + PRIMER * chips[..., None]
    c = c * (1 - core[..., None]) + METAL * core[..., None]
    scratch = np.clip(lines_mask(rng, shp, 70, (60, 0.7), lambda g: g.uniform(0, math.pi)), 0, 1)
    scratch = blur(scratch, 0.6)
    c = c * (1 - 0.55 * scratch[..., None]) + PRIMER * 0.55 * scratch[..., None]
    rub = np.clip(streaks(rng, shp, 3, 160, vertical=False) - 1.2, 0, 2) / 2
    c = c * (1 + 0.10 * rub[..., None])
    put("paint", c, 0.10 * peel - 0.5 * chips - 0.25 * scratch, 0.10 + 0.30 * core + 0.04 * rub, 0.30 - 0.14 * dust + 0.08 * rub)

    # ---- paint worn through: more primer and bright metal, the olive left in patches
    ys, xs, shp = region("bare")
    worn = np.clip(band(rng, shp, 10, 70) * 0.9 + 0.35 + 0.5 * band(rng, shp, 2.5, 10), 0, 1)
    worn = np.clip((worn - 0.35) * 2.2, 0, 1)
    bright = np.clip((worn - 0.6) * 2.5, 0, 1)
    brushed = 1 + 0.06 * streaks(rng, shp, 1.2, 200, vertical=False)
    c = OLIVE[None, None, :] * (1 + 0.04 * band(rng, shp, 2, 9))[..., None]
    c = c * (1 - worn[..., None]) + PRIMER * worn[..., None]
    c = c * (1 - bright[..., None]) + (METAL * 1.0)[None, None, :] * brushed[..., None] * bright[..., None]
    put("bare", c, -0.4 * worn, 0.22 + 0.3 * bright, 0.36 + 0.2 * bright)

    # ---- the tyre's tread: three rows of blocks, staggered, the middle row square, the shoulder rows longer across;
    # dust in the grooves
    ys, xs, (h, w) = region("tread")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fu, fv = xx / w, yy / h
    blocks = np.zeros((h, w), np.float32)
    n = 6                                            # blocks along the tile in each row
    for row, (v0, v1, shift, fill) in enumerate(((0.05, 0.30, 0.0, 0.62), (0.37, 0.63, 0.5, 0.56), (0.70, 0.95, 0.0, 0.62))):
        cell = (fu * n + shift) % 1.0
        along = np.clip((fill / 2 - np.abs(cell - 0.5)) * w / n / 5.0, 0, 1)
        across = np.clip(np.minimum(fv - v0, v1 - fv) * h / 5.0, 0, 1)
        blocks = np.maximum(blocks, np.minimum(along, across))
    grime = np.clip(band(rng, (h, w), 5, 60) * 0.5 + 0.5, 0, 1) * (1 - blocks)
    c = RUBBER[None, None, :] * (1 + 0.10 * band(rng, (h, w), 1.5, 6))[..., None] * (0.72 + 0.28 * blocks[..., None])
    c = c * (1 - 0.5 * grime[..., None]) + np.array((0.30, 0.27, 0.21)) * 0.5 * grime[..., None]
    wearface = blocks * np.clip(band(rng, (h, w), 8, 60) * 0.5 + 0.6, 0, 1)
    c = c * (1 + 0.25 * wearface[..., None])
    put("tread", c, 2.2 * blocks, 0.10 + 0.06 * blocks, 0.22)

    # ---- the sidewall: fine ribs round it, a raised line of size lettering, scuffed grey near the tread
    ys, xs, (h, w) = region("wall")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fv = yy / h
    ribs = 0.5 + 0.5 * np.cos(fv * 2 * math.pi * 16)
    im = Image.new("F", (w, h), 0.0)
    d = ImageDraw.Draw(im)
    f = font(int(h * 0.20))
    for k, word in enumerate(()):                  # (no lettering: it reads mirrored on one of the two walls)
        text_c(d, (w * (0.17 + 0.33 * k), h * 0.40), word, f, 1.0)
    letters = blur(np.array(im, np.float32), 0.8)
    scuff = np.clip((fv - 0.62) * 3, 0, 1) * np.clip(band(rng, (h, w), 6, 80) * 0.5 + 0.4, 0, 1)
    c = RUBBER[None, None, :] * (1 + 0.07 * band(rng, (h, w), 1.5, 6) + 0.10 * letters)[..., None]
    c = c * (1 - 0.45 * scuff[..., None]) + np.array((0.30, 0.28, 0.24)) * 0.45 * scuff[..., None]
    put("wall", c, 0.35 * ribs * (fv > 0.55) + 1.2 * letters, 0.12, 0.26)

    # ---- black moulded plastic: a fine grain, soft sheen, pale rub marks
    ys, xs, shp = region("black")
    grain = band(rng, shp, 1.2, 4)
    rubm = np.clip(band(rng, shp, 10, 90) - 1.1, 0, 2) / 2
    c = PLASTIC[None, None, :] * (1 + 0.10 * grain + 0.05 * band(rng, shp, 40, 300))[..., None]
    c = c * (1 - 0.5 * rubm[..., None]) + np.array((0.30, 0.30, 0.29)) * 0.5 * rubm[..., None]
    put("black", c, 0.12 * grain, 0.13, 0.30)

    # ---- zinc plated steel: bright, a little yellowed, fine turning marks, spots of white corrosion
    ys, xs, shp = region("steel")
    turn = streaks(rng, shp, 1.1, 300, vertical=False)
    tint = np.clip(band(rng, shp, 30, 250) * 0.5 + 0.5, 0, 1)
    spots = np.clip(blur((band(rng, shp, 2.5, 10) > 2.2).astype(np.float32), 1.0) * 2, 0, 1)
    c = ZINC[None, None, :] * (1 + 0.05 * turn)[..., None] * (1 - 0.10 * tint[..., None] * np.array((0.0, 0.25, 1.0)))
    c = c * (1 - 0.5 * spots[..., None]) + np.array((0.80, 0.80, 0.78)) * 0.5 * spots[..., None]
    put("steel", c, 0.06 * turn, 0.55 - 0.3 * spots, 0.62 - 0.3 * spots)

    # ---- olive webbing: a plain weave with a ribbed edge, frayed lighter along the middle where it runs in its buckle
    ys, xs, (h, w) = region("web")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    weave = 0.5 + 0.25 * np.sin(xx * 2 * math.pi / 6.0) * np.sin(yy * 2 * math.pi / 6.0) + 0.25 * np.sin((xx + yy) * 2 * math.pi / 12.0)
    edge = np.clip(1 - np.minimum(yy % (h / 4), (h / 4) - yy % (h / 4)) / 7.0, 0, 1)
    c = WEB[None, None, :] * (0.78 + 0.34 * weave + 0.05 * band(rng, (h, w), 20, 150))[..., None] * (1 - 0.22 * edge[..., None])
    put("web", c, 0.5 * weave + 0.6 * edge, 0.06, 0.12)

    # ---- grey foam: open pores, compressed darker where the carrier lay in it
    ys, xs, shp = region("foam")
    pores = band(rng, shp, 1.3, 5)
    lay = np.clip(band(rng, shp, 40, 350) - 0.3, 0, 2) / 2
    c = FOAM[None, None, :] * (1 + 0.10 * pores)[..., None] * (1 - 0.16 * lay[..., None])
    put("foam", c, 0.30 * pores, 0.03, 0.08)

    # ---- ribbed rubber grip: rings round the handle (v along it)
    ys, xs, (h, w) = region("grip")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rings = 0.5 + 0.5 * np.cos(yy * 2 * math.pi / 32.0)
    dustg = np.clip(band(rng, (h, w), 8, 80) * 0.5 + 0.3, 0, 1) * (1 - rings)
    c = RUBBER[None, None, :] * (0.85 + 0.25 * rings + 0.08 * band(rng, (h, w), 1.5, 6))[..., None]
    c = c * (1 - 0.35 * dustg[..., None]) + np.array((0.30, 0.28, 0.23)) * 0.35 * dustg[..., None]
    put("grip", c, 1.0 * rings, 0.10, 0.20)

    # ---- the data plate and labels (drawn at the region's own size; placed by the model, each from its own part)
    ys, xs, (h, w) = region("label")
    im = Image.new("RGB", (w, h), (36, 40, 26))
    d = ImageDraw.Draw(im)
    # data plate: the left half, black on brushed aluminium
    d.rounded_rectangle((16, 16, w // 2 - 16, h // 2 - 16), 14, fill=(196, 198, 196), outline=(40, 40, 40), width=4)
    f1, f2, f3 = font(34), font(22, bold=False), font(26, mono=True)
    text_c(d, (w // 4, 62), "WHEELED LITTER CARRIER", f1, (20, 20, 22))
    for k, line in enumerate(("NSN 6530-01-663-2308", "ITEM 60-0041", "WT 42 LB / 19 KG", "MAX LOAD 550 LB / 250 KG", "LOT 0423   SER 001187")):
        text_c(d, (w // 4, 112 + 26 * k), line, f3 if k in (0, 4) else f2, (20, 20, 22))
    # warning label: the right half, black on yellow
    d.rounded_rectangle((w // 2 + 16, 16, w - 16, h // 2 - 16), 10, fill=(232, 198, 30), outline=(20, 20, 20), width=5)
    text_c(d, (w * 3 // 4, 58), "WARNING", font(44), (20, 20, 20))
    for k, line in enumerate(("LOCK ALL FOUR CLAMPS BEFORE MOVING", "SET BOTH BRAKES BEFORE LOADING", "KEEP HANDS CLEAR OF FOLDING JOINTS", "DO NOT EXCEED 550 LB / 250 KG")):
        text_c(d, (w * 3 // 4, 106 + 30 * k), line, font(21), (20, 20, 20))
    # brake label and clamp arrows: the lower half
    d.rounded_rectangle((16, h // 2 + 16, w // 2 - 16, h * 3 // 4 - 8), 8, fill=(220, 220, 214), outline=(20, 20, 20), width=4)
    text_c(d, (w // 4, h // 2 + 48), "BRAKE", font(36), (190, 30, 26))
    text_c(d, (w // 4, h // 2 + 90), "PUSH DOWN: LOCK    LIFT: RELEASE", font(20), (20, 20, 20))
    d.rounded_rectangle((w // 2 + 16, h // 2 + 16, w - 16, h * 3 // 4 - 8), 8, fill=(220, 220, 214), outline=(20, 20, 20), width=4)
    text_c(d, (w * 3 // 4, h // 2 + 48), "LITTER POLE HERE", font(30), (20, 20, 20))
    text_c(d, (w * 3 // 4, h // 2 + 90), "CLOSE BAIL OVER POLE AND LATCH", font(20), (20, 20, 20))
    d.rounded_rectangle((16, h * 3 // 4 + 8, w - 16, h - 16), 8, fill=(30, 30, 30), outline=(190, 190, 190), width=3)
    text_c(d, (w // 2, h * 7 // 8 - 22), "WHEELED LITTER CARRIER  -  TRANSPORT CASE", font(34), (214, 214, 206))
    text_c(d, (w // 2, h * 7 // 8 + 22), "NSN 6530-01-681-0719    GROSS WT 98 LB / 44 KG    TWO PERSON LIFT", font(22, bold=False), (214, 214, 206))
    art = np.array(im, np.float32) / 255.0
    art *= (1 + 0.05 * band(rng, (h, w), 2, 20))[..., None]
    nick = np.clip(blur((band(rng, (h, w), 3, 14) > 2.2).astype(np.float32), 0.8) * 2, 0, 1)
    art = art * (1 - 0.6 * nick[..., None]) + 0.45 * 0.6 * nick[..., None]
    put("label", art, -0.3 * nick, 0.16, 0.34)

    out = np.clip(co * HALF, 0, 1) * 255
    smdi = np.stack([np.ones_like(spec), np.clip(spec, 0, 1), np.clip(gloss, 0, 1)], -1) * 255
    return {"co": out, "nohq": normal_map(hgt * 1.4), "smdi": smdi}


INCH = 0.0254
# The case's measures and how its shell is laid in the picture (tools/build_wheeled_carrier.py reads them from here).
CASE = dict(L=48 * INCH, W=29.5 * INCH, H=12.5 * INCH, part=0.155, r=0.045, span=1.26, wall_v=0.64, end_shift=0.2)


def lid_troughs():
    """The eight moulded channels of the lid's top, (x0, x1, z0, z1) in metres from the case's middle."""
    r = CASE["r"] - 0.014
    rz = CASE["W"] / 2 - 0.014 - r
    ze = rz - 0.030
    out = [(s * xc - 0.024, s * xc + 0.024, -ze, ze) for xc in (0.200, 0.320, 0.440) for s in (-1, 1)]
    out += [(s * 0.065 - 0.024, s * 0.065 + 0.024, z0, z1) for s in (-1, 1) for z0, z1 in ((-ze, -0.105), (0.105, ze))]
    return out


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


BLACK_BASE, BLACK_PATCH = 0.060, 0.012                     # the Hardigg chests' black lid (build_hardigg_surface.py, finish 11)
BLACK_TINT = np.array((0.97, 1.0, 1.03))
CASE_SCUFF = np.array((0.205, 0.205, 0.200))                    # black polyethylene rubbed dull: a shade greyer, never pale
CASE_DIRT = np.array((46.0, 42.0, 34.0)) / 255
CASE_DUST = np.array((152.0, 143.0, 121.0)) / 255


# Charcoal polyethylene, as the case photographed. The value is one the game's 5:6:5 picture format holds exactly
# (red and blue 4/31, green 8/63): a dark colour between two such steps comes out in faint coloured blotches.
CASE_BASE = np.array((4 / 31, 8 / 63, 4 / 31))
CASE_RUB = np.array((0.265, 0.265, 0.258))                 # the same plastic rubbed chalky


def case_maps(seed=6063):
    """The case's shell: smooth rotomoulded charcoal polyethylene, as the case in the user's photographs.
    2026-12-04, on two earlier paints: "still looks way too splotchy, noisey and bad overall. you need to make more
    photorealistic and closer to the reference". So nothing here is grainy and nothing lies in blotches: one even
    colour; the shade that gathers in the lid's channels and under the rim; edges and what stands out rubbed a
    little paler and duller, soft at the border; a few long swipes and hairline scratches where the case is slid
    and stacked; a breath of dust in the channels' corners. Polyethylene does not chip, and nothing pale lies under
    it ("more subtle ... worn into the crate instead of like chipped paint").
    u, v are the model's own (build_wheeled_carrier.case_uv): lid and base seen from above in the upper part, the
    walls in a strip below it."""
    rng = np.random.default_rng(seed)
    shp = (ATLAS, ATLAS)
    L, W, H, part, span = CASE["L"], CASE["W"], CASE["H"], CASE["part"], CASE["span"]
    py, px = np.mgrid[0:ATLAS, 0:ATLAS].astype(np.float32)
    u, v = px / ATLAS, py / ATLAS
    # ---- where each texel lies on the case
    x, z = (u - 0.01) * span - L / 2, (v - 0.01) * span - W / 2            # the view from above
    top = (v < CASE["wall_v"] - 0.015) & (np.abs(x) < L / 2 + 0.02) & (np.abs(z) < W / 2 + 0.02)
    y, along = (v - CASE["wall_v"]) * span, (u - 0.01) * span              # the walls' strip
    wall = (v >= CASE["wall_v"] - 0.015) & (y < H + 0.02)
    valid = (top | wall).astype(np.float32)
    d_out = np.minimum(L / 2 - np.abs(x), W / 2 - np.abs(z))
    edge = np.where(top, np.exp(-np.abs(d_out - 0.010) / 0.006), 0.0)       # the lid's bevel
    corner = np.where(top & (d_out > -0.004), np.exp(-np.hypot(L / 2 - np.abs(x), W / 2 - np.abs(z)) / 0.03), 0.0)
    prominence = np.zeros(shp, np.float32)
    shade = np.zeros(shp, np.float32)                       # where light does not reach
    nook = np.zeros(shp, np.float32)                        # where dust stays
    for x0, x1, z0, z1 in lid_troughs():
        inside = np.minimum(np.minimum(x - x0, x1 - x), np.minimum(z - z0, z1 - z))      # > 0 in the channel
        edge = np.maximum(edge, np.where(top, 0.8 * np.exp(-np.abs(np.clip(inside, -1, 0.02)) / 0.003), 0.0))
        shade = np.maximum(shade, np.where(top & (inside > 0), 0.40 + 0.60 * np.exp(-np.clip(inside, 0, 0.05) / 0.007), 0.0))
        nook = np.maximum(nook, np.where(top & (inside > 0.006), np.exp(-np.clip(inside - 0.009, 0, 0.05) / 0.004), 0.0))
    for sx in (-1, 1):
        for sz in (-1, 1):                                  # the stacking lugs: what the case slides on when stacked
            lug = np.minimum(0.085 - np.abs(x - sx * 0.300), 0.022 - np.abs(z - sz * (W / 2 - 0.040)))
            prominence = np.maximum(prominence, np.where(top, smoothstep(-0.004, 0.004, lug), 0.0))
    # the walls: the rim band stands out; edges at floor and top; the four corners; the ground end
    rim = smoothstep(0.032, 0.022, np.abs(y - part))
    prominence = np.maximum(prominence, np.where(wall, 0.7 * rim, 0.0))
    edge = np.maximum(edge, np.where(wall, np.maximum(0.8 * np.exp(-np.abs(np.abs(y - part) - 0.026) / 0.003),
                                                      np.maximum(np.exp(-np.clip(y, 0, None) / 0.006), np.exp(-np.clip(H - y, 0, None) / 0.006))), 0.0))
    ends = np.minimum.reduce([np.abs(along - a) for a in (0.0, L, CASE["end_shift"], CASE["end_shift"] + W)])
    corner = np.maximum(corner, np.where(wall, np.exp(-ends / 0.02), 0.0))
    low = np.where(wall, smoothstep(0.06, 0.0, y), 0.0)
    crease = np.where(wall, np.exp(-np.abs(y - (part - 0.036)) / 0.006) + np.exp(-np.abs(y - (part + 0.036)) / 0.006), 0.0)
    shade = np.clip(np.maximum(shade, 0.8 * crease), 0, 1)
    nook = np.clip(np.maximum(nook, 0.5 * crease), 0, 1)
    up = top.astype(np.float32)
    # ---- wear: all of it soft
    exposure = np.clip(0.50 * edge + 0.30 * prominence + 0.45 * corner + 0.15 * low, 0, 1) * valid
    burnish = blur(exposure, 3.0) * (0.75 + 0.25 * smoothstep(-1.5, 1.5, band(rng, shp, 60, 500)))
    swipes = smoothstep(1.7, 3.3, streaks(rng, shp, 5, 150, vertical=False)) + smoothstep(1.9, 3.5, streaks(rng, shp, 5, 120))
    swipes = blur(np.clip(swipes, 0, 1), 1.6) * np.clip(0.30 + blur(np.clip(prominence + exposure, 0, 1), 8) + 0.25 * up, 0, 1) * valid
    lone = blur(lines_mask(rng, shp, 360, (70, 0.7), lambda g: g.uniform(0, math.pi)), 0.7) * valid
    dust = blur(nook, 2.5) * (0.6 + 0.4 * smoothstep(-1, 1, band(rng, shp, 60, 400))) * valid
    # ---- colour
    # (no slow change of tone over the shell: so dark and so smooth, it would come out of the picture format as
    # contour bands; and a grain of one step so that the soft borders of the wear are mixed, not stepped)
    c = np.broadcast_to(CASE_BASE.astype(np.float32), shp + (3,)).copy()
    c = c * (1 - 0.26 * blur(shade, 1.5))[..., None]
    c = c + (CASE_RUB - c) * np.clip(0.26 * burnish + 0.13 * swipes + 0.20 * lone, 0, 1)[..., None]
    c = c + (CASE_DUST - c) * np.clip(0.10 * dust + 0.035 * low, 0, 1)[..., None]
    # ---- height: the slow waviness of a rotomoulded wall and the hairlines, no grain; specular and gloss to match
    hgt = 0.020 * band(rng, shp, 200, 900) - 0.10 * lone
    gloss = 0.52 - 0.20 * burnish - 0.20 * swipes - 0.10 * lone - 0.25 * dust
    spec = 0.40 - 0.10 * burnish - 0.08 * swipes - 0.15 * dust
    smdi = np.stack([np.ones(shp, np.float32), np.clip(spec, 0.08, 0.7), np.clip(gloss, 0.10, 0.85)], -1) * 255
    c = c * 255 + rng.uniform(-1.2, 1.2, shp)[..., None]
    return {"co": np.clip(c, 0, 255), "nohq": normal_map(hgt), "smdi": smdi}


LOOKS = {
    "wlc": dict(spec="0.18", power="36", fresnel="1.4,6.0"),
    "wlc_case": dict(spec="0.28", power="34", fresnel="1.38,0.4"),     # the chests' case.rvmat
}
SIZES = {"co": 1.0, "nohq": 1.0, "smdi": 0.5}


def build(data, prefix, png_dir=None, png_only=False):
    data = Path(data)
    data.mkdir(parents=True, exist_ok=True)
    png_dir = Path(png_dir) if png_dir else data / "_png"
    png_dir.mkdir(parents=True, exist_ok=True)
    hemtt = shutil.which("hemtt")
    for name, maps in (("wlc", carrier_maps()), ("wlc_case", case_maps())):
        for kind, arr in maps.items():
            im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
            if SIZES[kind] != 1.0:
                im = im.resize((int(im.width * SIZES[kind]), int(im.height * SIZES[kind])), Image.LANCZOS)
            png = png_dir / ("%s_%s.png" % (name, kind))
            im.save(png)
            if png_only or hemtt is None:
                continue
            paa = data / ("%s_%s.paa" % (name, kind))
            paa.unlink(missing_ok=True)
            subprocess.run([hemtt, "utils", "paa", "convert", str(png), str(paa)], check=True, stdout=subprocess.DEVNULL)
        (data / (name + ".rvmat")).write_text(RVMAT.replace("o2_tank_textures.py", "wheeled_carrier_textures.py")
                                              % dict(LOOKS[name], prefix=prefix, name=name), encoding="utf-8", newline="\r\n")
        print("painted", name)
    if not png_only and png_dir == data / "_png":
        shutil.rmtree(png_dir, ignore_errors=True)
