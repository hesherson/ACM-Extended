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
    # v8: was "bare" (paint rubbed through, no longer drawn on): now the bolts' zinc, shaded by v from the washer's
    # foot (0, in the recess) to the head's top (1); build_wheeled_carrier.bolt maps each profile point to its v
    "zinc": (1024, 1536, 2048, 2048),
}
TREAD_REPEAT = 8

# v6 (2026-12-06, mavis: the Talon's olive back to the lighter shade it had before, "make sure that if you change
# the color of this, you also change the color of the wheeled litter carrier as well"): the powder coat's mean comes
# out at RGB 42/53/34 in wlc_co, the same as the Talon's poles and knuckles (talon_hw_co). It was 0.375/0.430/0.255.
OLIVE = np.array((0.3326, 0.4170, 0.2673))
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


# v7 (2026-12-08, mavis: "they are still very splotchy and look very offputting. i want the texture to look like these
# reference photos. it seems to have a semi gloss look"; four product photographs). What made it splotchy: the powder
# coat was painted with slow shade changes, dust patches, chips to primer and scratches, and its normal map carried an
# orange peel and the chips; the frame's tubes take the paint region's whole width round a 3 cm tube but only 0.6 m of
# it along, so all of that came out stretched six to ten times along every tube as long blotches and specular smears.
# The gloss map was low (dull) under a metal-like fresnel. Now, as the photographs: one even olive powder coat with
# nothing painted into it, flat normals, a semi-gloss sheen from the gloss map; matte black knobbed rubber; satin black
# moulded plastic; bright zinc; olive nylon webbing with its weave. Colours are written as seen (no HALF), and the
# flat ones sit exactly on a step of the game's 5:6:5 picture format so they come out without blotches.
# v8 (2026-12-08, mavis: "color match it then", the same photographs and the NAR booklet's): the paint sampled off
# eleven product photographs is hue 77 deg, saturation 0.19-0.24 (mid 80/88/60, shade 59/66/41); 41/52/33 came out
# in game at hue 95, saturation 0.12 (80/91/72 mid, 70/82/61 shade): pale sage, too green and too blue. The game
# lifts blue more than red (in game / albedo about 1.95, 1.75, 2.2), so the new albedo keeps red, takes green one
# step down and blue one step down: 41/48/24, hue 77.5 deg, on 5:6:5 steps (5/31, 12/63, 3/31) so DXT holds it.
# The Talon's olive (talon_hw_co) is moved with it (tools/retint_talon_olive.py).
# v9 (2026-12-08, mavis on the v8 stills: "keep fixing it, the zinc is way too bright"; the coordinator: the olive came
# out bright yellow-green in the sun, the photographs are a darker, duller OD): in the v8 sun close-ups the lit paint
# read 117/128/89 (sat 0.31-0.37) where the photographs' lit tube reads 83/90/71 .. 84/94/61 (sat 0.22-0.29), so the
# game lifts this paint about 2.7 times on sRGB values in that light. The coat is now a pixel checker of two 5:6:5
# colours, 25/28/16 (3/31, 7/63, 2/31) and 33/36/25 (4/31, 9/63, 3/31), which DXT1 keeps exactly (they are a block's
# two end colours); it averages 29/32/20.5, a quarter darker and bluer than v8, hue 76 deg.
# v9b (same day, after the first v9 stills): the checker's lit paint read 99-117 / 104-125 / 86-96 (sat 0.18-0.24) in
# the sun, still about 15 % over the photographs: the coat is now the checker's darker colour alone, 25/28/16.
PAINT_A = PAINT_B = (25, 28, 16)    # 3/31, 7/63, 2/31
PAINT = (25, 28, 16)            # (what the Talon's olive is moved to)
PAINT_V9A = (29, 32, 20.5)      # (the first v9 checker's mean; retint_talon_olive.py maps it to PAINT)
PAINT_V8 = (41, 48, 24)         # (the olive of v8)
PAINT_V7 = (41, 52, 33)         # (the olive until v8)
RUBBER_C = (24, 24, 24)         # 3/31, 6/63, 3/31
RUBBER_DEEP = (12, 12, 12)      # in the tread's grooves
# v13 (2026-12-08, brake round 5; the coordinator: "black parts must render black (satin), not gray"): with the
# game's ~2.7x lift 16 came out a charcoal grey in the sun (the brake read 60-90 in the round 4 stills) where the
# photographs' black parts read 15-35 off their highlights. One 5:6:5 step darker and a little less sheen.
PLASTIC_C = (8, 8, 8)           # 1/31, 2/63, 1/31 (was 16/16/16)
# v8 ("make the bolts look more like the pictures"; the coordinator: "zinc-plated hex heads with washers, gray
# metallic, not white dots"): zinc plate reads mid grey in the photographs, a touch blue; with 142 and sheen 0.72
# the heads came out as white dots in the sun. Mid grey, moderate sheen; the bolts' own region darkens the washer's
# foot and the head's base (where light does not reach) and is lightest on the head's top.
# v9: still white in the sun at 118/120/124 (the lit heads read 220-247 in game, the photographs' heads 140-170 with
# small white glints): the same game lift as the paint's takes them over the top. Darker zinc in the picture and much
# less specular; the springs, axles and plunger (region "steel") share it.
ZINC_C = (62, 64, 68)
BOLT_SHADE = ((0.00, 0.42), (0.12, 0.55), (0.30, 0.86), (0.55, 0.95), (1.00, 1.05))   # (v, x ZINC_C)
WEB_C = (40, 44, 30)            # v9: darker with the paint (was 50/56/37)
FOAM_C = (96, 93, 90)
# smdi (green: how much specular, blue: how tight), against wlc.rvmat's specular 0.50, power 90
SHEEN = {"paint": (0.30, 0.62), "zinc": (0.24, 0.50), "tread": (0.05, 0.12), "wall": (0.07, 0.18), "black": (0.22, 0.55),
         "steel": (0.16, 0.42), "web": (0.04, 0.10), "foam": (0.02, 0.06), "grip": (0.06, 0.15), "label": (0.26, 0.50)}


def carrier_maps(seed=4170):
    rng = np.random.default_rng(seed)
    co = np.zeros((ATLAS, ATLAS, 3), np.float32)
    hgt = np.zeros((ATLAS, ATLAS), np.float32)
    spec = np.zeros((ATLAS, ATLAS), np.float32)
    gloss = np.zeros((ATLAS, ATLAS), np.float32)

    def put(name, colour, height=None, sp=None, gl=None):
        ys, xs, _ = region(name)
        co[ys, xs] = colour
        if height is not None:
            hgt[ys, xs] = height
        s0, g0 = SHEEN[name]
        spec[ys, xs] = s0 if sp is None else sp
        gloss[ys, xs] = g0 if gl is None else gl

    def dither(shp):                                   # one step either way, so soft borders in dark colours mix
        return rng.uniform(-0.9, 0.9, shp)[..., None]

    # ---- olive powder coat: one colour, nothing in it (the photographs show none), sheen from the gloss map
    ys, xs, (h, w) = region("paint")
    chk = ((np.add.outer(np.arange(h), np.arange(w)) % 2) == 0)[..., None]
    put("paint", np.where(chk, np.array(PAINT_A, np.float32), np.array(PAINT_B, np.float32)))

    # ---- the bolts' zinc: shaded along v (BOLT_SHADE), the specular falling off with it in the recess
    ys, xs, (h, w) = region("zinc")
    fv = np.mgrid[0:h, 0:w][0].astype(np.float32) / (h - 1)
    vs, ks = zip(*BOLT_SHADE)
    k = np.interp(fv, vs, ks).astype(np.float32)
    s0, g0 = SHEEN["zinc"]
    put("zinc", np.array(ZINC_C, np.float32) * k[..., None] + dither((h, w)), None, s0 * np.clip(k, 0.4, 1.0), g0)

    # ---- the tyre's tread: three rows of knobs (where the model's own knobs take their faces), deep matte grooves
    ys, xs, (h, w) = region("tread")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fu, fv = xx / w, yy / h
    blocks = np.zeros((h, w), np.float32)
    n = 6
    for v0, v1, shift, fill in ((0.05, 0.30, 0.0, 0.62), (0.37, 0.63, 0.5, 0.56), (0.70, 0.95, 0.0, 0.62)):
        cell = (fu * n + shift) % 1.0
        along = np.clip((fill / 2 - np.abs(cell - 0.5)) * w / n / 5.0, 0, 1)
        across = np.clip(np.minimum(fv - v0, v1 - fv) * h / 5.0, 0, 1)
        blocks = np.maximum(blocks, np.minimum(along, across))
    groove = blur(1 - blocks, 3.0)
    c = np.array(RUBBER_C, np.float32) * blocks[..., None] + np.array(RUBBER_DEEP, np.float32) * (1 - blocks[..., None])
    c = c * (1 - 0.12 * np.clip(groove - (1 - blocks), 0, 1)[..., None]) + dither((h, w))
    put("tread", c, 2.4 * blocks)

    # ---- the sidewall: plain moulded rubber, fine ribs towards the tread
    ys, xs, (h, w) = region("wall")
    fv = np.mgrid[0:h, 0:w][0].astype(np.float32) / h
    ribs = 0.5 + 0.5 * np.cos(fv * 2 * math.pi * 16)
    put("wall", np.array(RUBBER_C, np.float32) * (0.94 + 0.06 * ribs * (fv > 0.55))[..., None] + dither((h, w)),
        0.30 * ribs * (fv > 0.55))

    # ---- black moulded plastic (the wheels, clamp blocks, brake): satin, smooth
    put("black", np.array(PLASTIC_C, np.float32))

    # ---- zinc plated steel: bright, fine turning marks
    ys, xs, shp = region("steel")
    turn = streaks(rng, shp, 1.1, 300, vertical=False)
    # (v9b: the springs' coils face the sun all round and read paler than the bolts' heads: 0.82 of the zinc, no blue)
    put("steel", np.array((51, 52, 53), np.float32) * (1 + 0.025 * turn)[..., None], 0.04 * turn)

    # ---- olive nylon webbing. The strap takes u 0..0.25 of the region (25 mm) and 0.1 m of v: 5 pixels a millimetre
    # both ways. Lengthwise warp yarns 0.8 mm apart, crossed by the weft every millimetre, a 2/2 twill's diagonal, and
    # a firmer selvedge at both edges of the strap.
    ys, xs, (h, w) = region("web")
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    span = (w - 12) / 4.0
    xin = (xx - 6) % span
    warp = 0.5 + 0.5 * np.cos(2 * math.pi * xin / 4.0)
    weft = 0.5 + 0.5 * np.cos(2 * math.pi * yy / 5.0)
    over = (np.floor(xin / 4.0) + np.floor(yy / 5.0)) % 4 < 2
    weave = np.where(over, warp * (0.75 + 0.25 * weft), weft * (0.75 + 0.25 * warp))
    weave = blur(weave, 0.5)
    edge = np.clip(1 - np.minimum(xin, span - xin) / 6.0, 0, 1)
    c = np.array(WEB_C, np.float32) * (0.86 + 0.22 * weave - 0.10 * edge)[..., None] + dither((h, w))
    put("web", c, 0.9 * weave + 0.8 * edge)

    # ---- grey closed-cell foam (the case's bed): fine pores, even
    ys, xs, shp = region("foam")
    pores = band(rng, shp, 1.3, 5)
    put("foam", np.array(FOAM_C, np.float32) * (1 + 0.05 * pores)[..., None], 0.20 * pores)

    # ---- ribbed black rubber: the feet and the brake pedal's pad
    ys, xs, (h, w) = region("grip")
    rings = 0.5 + 0.5 * np.cos(np.mgrid[0:h, 0:w][0].astype(np.float32) * 2 * math.pi / 32.0)
    put("grip", np.array(RUBBER_C, np.float32) * (0.88 + 0.14 * rings)[..., None] + dither((h, w)), 1.0 * rings)

    # ---- the data plate and labels (drawn at the region's own size; placed by the model, each from its own part)
    ys, xs, (h, w) = region("label")
    im = Image.new("RGB", (w, h), (36, 40, 26))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((16, 16, w // 2 - 16, h // 2 - 16), 14, fill=(196, 198, 196), outline=(40, 40, 40), width=4)
    f1, f2, f3 = font(34), font(22, bold=False), font(26, mono=True)
    text_c(d, (w // 4, 62), "WHEELED LITTER CARRIER", f1, (20, 20, 22))
    for k, line in enumerate(("NSN 6530-01-663-2308", "ITEM 60-0041", "WT 42 LB / 19 KG", "MAX LOAD 550 LB / 250 KG", "LOT 0423   SER 001187")):
        text_c(d, (w // 4, 112 + 26 * k), line, f3 if k in (0, 4) else f2, (20, 20, 22))
    d.rounded_rectangle((w // 2 + 16, 16, w - 16, h // 2 - 16), 10, fill=(232, 198, 30), outline=(20, 20, 20), width=5)
    text_c(d, (w * 3 // 4, 58), "WARNING", font(44), (20, 20, 20))
    for k, line in enumerate(("LOCK ALL FOUR CLAMPS BEFORE MOVING", "SET BOTH BRAKES BEFORE LOADING", "KEEP HANDS CLEAR OF FOLDING JOINTS", "DO NOT EXCEED 550 LB / 250 KG")):
        text_c(d, (w * 3 // 4, 106 + 30 * k), line, font(21), (20, 20, 20))
    d.rounded_rectangle((16, h // 2 + 16, w // 2 - 16, h * 3 // 4 - 8), 8, fill=(220, 220, 214), outline=(20, 20, 20), width=4)
    text_c(d, (w // 4, h // 2 + 48), "BRAKE", font(36), (190, 30, 26))
    text_c(d, (w // 4, h // 2 + 90), "PUSH DOWN: LOCK    LIFT: RELEASE", font(20), (20, 20, 20))
    d.rounded_rectangle((w // 2 + 16, h // 2 + 16, w - 16, h * 3 // 4 - 8), 8, fill=(220, 220, 214), outline=(20, 20, 20), width=4)
    text_c(d, (w * 3 // 4, h // 2 + 48), "LITTER POLE HERE", font(30), (20, 20, 20))
    text_c(d, (w * 3 // 4, h // 2 + 90), "CLOSE BAIL OVER POLE AND LATCH", font(20), (20, 20, 20))
    d.rounded_rectangle((16, h * 3 // 4 + 8, w - 16, h - 16), 8, fill=(30, 30, 30), outline=(190, 190, 190), width=3)
    text_c(d, (w // 2, h * 7 // 8 - 22), "WHEELED LITTER CARRIER  -  TRANSPORT CASE", font(34), (214, 214, 206))
    text_c(d, (w // 2, h * 7 // 8 + 22), "NSN 6530-01-681-0719    GROSS WT 98 LB / 44 KG    TWO PERSON LIFT", font(22, bold=False), (214, 214, 206))
    put("label", np.array(im, np.float32) * HALF)
    from talon_carrier_finish import wear
    wear(co, hgt, spec, gloss, region, blocks, rings)

    smdi = np.stack([np.ones_like(spec), np.clip(spec, 0, 1), np.clip(gloss, 0, 1)], -1) * 255
    return {"co": np.clip(np.round(co), 0, 255), "nohq": normal_map(hgt), "smdi": smdi}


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
    "wlc": dict(spec="0.50", power="90", fresnel="1.45,0.9"),      # v7: semi-gloss powder coat
    "wlc_case": dict(spec="0.28", power="34", fresnel="1.38,0.4"),     # the chests' case.rvmat
}
SIZES = {"co": 1.0, "nohq": 1.0, "smdi": 0.5}


def build(data, prefix, png_dir=None, png_only=False, only=None):
    data = Path(data)
    data.mkdir(parents=True, exist_ok=True)
    png_dir = Path(png_dir) if png_dir else data / "_png"
    png_dir.mkdir(parents=True, exist_ok=True)
    hemtt = shutil.which("hemtt")
    for name, make in (("wlc", carrier_maps), ("wlc_case", case_maps)):
        if only and name not in only:
            continue
        maps = make()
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
