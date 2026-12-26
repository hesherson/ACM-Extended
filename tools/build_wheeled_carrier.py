"""The NAR Wheeled Litter Carrier (item 60-0041) and its transport case (with the case: 60-0063), B417.

2026-12-04: "either remodel, or heavily overhaul the textures, look and function of the wheeled carrier. the crate
also needs some serious work too ... do your absolute best to make it as realistic as possible, looking at all of the
real dimensions and spec sheets". Modelled on the user's ten reference photographs and the published figures:

  deployed   56.29 x 27.5 x 36.2 in   (1.430 x 0.6985 x 0.9195 m), 42 lb (19.05 kg), 550 lb (250 kg) payload
  folded     42.1 x 27.5 x 9.84 in    (1.069 x 0.6985 x 0.250 m)
  case       48 x 29.5 x 12.5 in      (1.2192 x 0.7493 x 0.3175 m), 98 lb with the carrier in it
  wheels     20 in over the tyre (not published: measured off the photographs against the 36.2 in height)

Writes addons/acme_talon/carrier/wheel_carrier.p3d and wheel_case.p3d (and, unless --no-pictures, their pictures:
tools/wheeled_carrier_textures.py). Units are metres; file axes x right, y up, z forward. The carrier stands on the
ground (y 0) with its wheels at the +z end and its handles at -z; the litter's poles lie at x +/-0.2565, their
middle at y 0.894 ("rail_seat"), as before.

What the game drives (addons/acme_talon/carrier/model.cfg, acme_sked_fnc_carrierCommand) is kept by name:
  carrier  selections working_frame, folded_frame, wheel_l/r, brake_l/r, jaw_lf/lb/rf/rb; memory points chest_actions,
           frame_point, rail_seat, handle_actions (between the handles: push and park), axle_*, brake_axis_*, pivot_*
  case     selections lid, latch_1..3, packed_frame, packed_l/r; memory points chest_actions, frame_point,
           wheel_l_point, wheel_r_point, hinge0/1, latch1a/b .. latch3a/b

    python tools/build_wheeled_carrier.py [--no-pictures]

The case needs the Hardigg chest's source package: ACME_HARDIGG_SOURCE names its unpacked folder (HARDIGG_SOURCE).
"""
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_o2_tanks as T                                                     # noqa: E402  (rev: turned parts)
import wheeled_carrier_textures as P                                           # noqa: E402
from build_pocket_bvm import PModel, R, RES_PROPS, memory, unit, write         # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "addons/acme_talon/carrier"
PREFIX = "acme_talon\\carrier\\data\\"
TEX, MAT = PREFIX + "wlc_co.paa", PREFIX + "wlc.rvmat"
CTEX, CMAT = PREFIX + "wlc_case_co.paa", PREFIX + "wlc_case.rvmat"
X, Y, Z = np.eye(3)
INCH = 0.0254

# ---- the carrier's measures --------------------------------------------------------------------------------------
LENGTH, WIDTH, HEIGHT = 56.29 * INCH, 27.5 * INCH, 36.2 * INCH
WHEEL_R = 10 * INCH                    # 20 in over the tyre
TYRE_HALF = 0.027                      # a 2.125 in tyre
RAIL = 0.24725                         # the litter's poles (the open Talon II)
SEAT_Y = 0.894                         # the middle of a pole lying in the clamps
AXLE_Z = 0.400                         # the wheels' axle; the front clamps stand over it
REAR_Z = -0.500                        # the rear legs and clamps
HANDLE_Z = AXLE_Z + WHEEL_R - LENGTH   # the handles' ends: the carrier's whole length behind the tyres' front
AXLE_END = 0.042                       # the axle's nut and end stand this far out of a wheel's middle
WHEEL_X = WIDTH / 2 - AXLE_END         # the wheels' middle: the axles' ends are the carrier's width
POST = 0.025                           # the square posts: 50 mm
POST_FOOT = 0.165                      # the front posts end a hand under the axle
# The 38 mm black bindings beside the Talon's exposed folding hinges
# run from 417 to 455 mm either side of centre. Catch only their crown.
CLAMP_X = 0.2565
SEAT_Z = (AXLE_Z + REAR_Z) / 2
FRONT_SHOE, REAR_SHOE = SEAT_Z + .436, SEAT_Z - .436
PIN_OUT, PIN_DOWN = .029, .043
HOOK_HALF, HOOK_R = .014, .0036
POST_TOP = 0.842
LEG_R = 0.016                          # the round tube of the legs and rails: 32 mm
# v13 (round 5) brake: a four-bar toggle in the plane just out of the front post's outer face. (u, v): u forward of
# the axle, v height. Worked out by _review/carrier-model/shots5/tools/design5.py (kinematics, tread gap and clash
# checks through the whole stroke) from the NAR photographs, measured against the cross tube's bolt with fitted
# cameras (shots5/tools/camfit5.py). Drawn LOCKED, as the photographs show it: the hex brake bar on the knobs, the grip
# back and 40 degrees up, Q 4 degrees past the line P-B.
CROSSBAR_Y = 0.577                     # the front cross tube
BRACE_BOLT = (-0.008, 0.553)           # the cross tube's end bolt through the post (frame hardware, fixed)
BRK_P = (0.02600, 0.58600)            # crank pivot: the upper small bolt, on the fixed bracket (model.cfg brake_axis_*)
BRK_Q = (0.02838, 0.56816)            # crank / link plates pin: the lower small bolt, 18 mm below P (brake_link_axis_*, rides on the crank)
BRK_B = (0.04000, 0.51778)            # link plates / support bar pin = the hex brake bar's axis
BRK_F = (-0.01438, 0.49243)           # the support bar's foot, on the post's face (brake_arm_axis_*)
BRK_S0 = (-0.00582, 0.58266)           # the standoff's axis on the crank
BRK_K = (0.03361, 0.54549)            # the link plates' middle spacer (the plates are straight straps Q to B)
BRK_STOP = (0.01200, 0.59617)         # the lock stop: a pin on the bracket the crank's top edge bears on when locked
BRK_GRIP = math.radians(144.0)          # locked, the grip points back and 36 degrees up
BRK_GRIP_LEN = (0.020, 0.072)          # the grip runs this far ahead of / behind the standoff's axis
BRK_WG = 0.060                         # the grip's axis this far out of the post's face (on a 38 mm standoff)
BRK_HEXROT = -2.76849                 # the hex's first corner direction (rad) less 30 deg, locked: a flat faces the axle
BRK_CRANK = [(-0.01262, 0.58266), (-0.01239, 0.58090), (-0.01171, 0.57926), (-0.01063, 0.57785), (-0.00922, 0.57677), (0.02413, 0.56080), (0.02618, 0.55995), (0.02838, 0.55966), (0.03058, 0.55995), (0.03263, 0.56080), (0.03439, 0.56215), (0.03574, 0.56391), (0.03659, 0.56596), (0.03688, 0.56816), (0.03550, 0.58600), (0.03518, 0.58846), (0.03423, 0.59075), (0.03272, 0.59272), (0.03075, 0.59423), (0.02846, 0.59518), (0.02600, 0.59550), (0.02354, 0.59518), (-0.00758, 0.58922), (-0.00922, 0.58854), (-0.01063, 0.58746), (-0.01171, 0.58606), (-0.01239, 0.58442)]
BRK_PLATE = [(0.02088, 0.56816), (0.02114, 0.56622), (0.03179, 0.51558), (0.03264, 0.51353), (0.03399, 0.51177), (0.03575, 0.51042), (0.03780, 0.50957), (0.04000, 0.50928), (0.04220, 0.50957), (0.04425, 0.51042), (0.04601, 0.51177), (0.04736, 0.51353), (0.04821, 0.51558), (0.04850, 0.51778), (0.04821, 0.51998), (0.03562, 0.57010), (0.03488, 0.57191), (0.03368, 0.57346), (0.03213, 0.57465), (0.03032, 0.57540), (0.02838, 0.57566), (0.02644, 0.57540), (0.02463, 0.57465), (0.02308, 0.57346), (0.02188, 0.57191), (0.02114, 0.57010)]
# Index the whole four-bar around the axle. Its lock radius, the tyre
# clearance throughout release and the eight animation increments are invariant.
BRAKE_INDEX = .039
def index_brake(point):
    u, v = point
    c, s = math.cos(BRAKE_INDEX), math.sin(BRAKE_INDEX)
    return (u*c - (v-WHEEL_R)*s, WHEEL_R + u*s + (v-WHEEL_R)*c)


BRK_P, BRK_Q, BRK_B, BRK_F, BRK_S0, BRK_K, BRK_STOP = map(
    index_brake, (BRK_P, BRK_Q, BRK_B, BRK_F, BRK_S0, BRK_K, BRK_STOP))
BRK_CRANK = list(map(index_brake, BRK_CRANK))
BRK_PLATE = list(map(index_brake, BRK_PLATE))
BRK_GRIP += BRAKE_INDEX
BRK_HEXROT += BRAKE_INDEX
POST_DEPTH = .033  # half-depth at the wheel end, leaves land either side of both pivot holes
BRK_BRACKET = [(-.020,.578), (.003,.561), (.026,.561), (.031,.565),
               (.031,.603), (.027,.607), (-.016,.607), (-.020,.603)]

# model.cfg: piecewise (8 equal steps of the crank over the "released" source, 0 locked .. 1 released, 69 degrees in
# all) so the pins stay joined (within 0.07 mm, B); each step adds its (crank, link plates on the crank, support bar)
# Arma angles over its share of the source
BRK_SEGMENTS = [
    (-0.150535, 0.202997, -0.000343),
    (-0.150535, 0.205075, -0.009895),
    (-0.150535, 0.206514, -0.019570),
    (-0.150535, 0.207649, -0.029228),
    (-0.150535, 0.208861, -0.038849),
    (-0.150535, 0.210635, -0.048590),
    (-0.150535, 0.213727, -0.058924),
    (-0.150535, 0.219670, -0.071065)]


def TYRE_TOP_AT(dz):
    """The tread's height dz forward of the axle (its top, on the wheel's middle plane)."""
    return WHEEL_R + math.sqrt(WHEEL_R ** 2 - dz ** 2)
HANDLE_Y = 0.610                       # (handle_actions is set from it: kept)
# The deployed Ls slide outboard of the rear legs. The combined ACE action stays between them.
GRIP_X, GRIP_Y = .344, .634
GRIP_TOE = .062                        # outward sweep along the round hand tubes
STOW_X = .286
BRACE_OFFSET = .023                    # half spacing, left and right of the central thrust washer
REAR_TIE_Y = .150
FRONT_TIE_Y = CROSSBAR_Y
PIVOT_Z = .022
PIVOT_Y = .790 + (POST_FOOT + .040 - .790) * (PIVOT_Z - REAR_Z) / (AXLE_Z - REAR_Z)
GRIP_R = 0.0135
REAR_POST_FOOT = 0.665                 # v8: the square clamp post starts above the handle's sleeve (it was 0.600)
CROSS_Y = 0.700                        # the sprung cross tube between the rear posts
FOLD_Z = AXLE_Z + 0.075                # folded: the rear posts stand here, against the front ones
FOLD_TOP = 42.1 * INCH                 # folded: as long as its rails
FOLD_POST = POST_TOP                   # folded: the front posts stay as they stand, for the wheels are fitted to them folded

# ---- the case's measures -----------------------------------------------------------------------------------------
CASE_L, CASE_W, CASE_H = 48 * INCH, 29.5 * INCH, 12.5 * INCH
PART_Y = 0.155                         # where lid and base meet: the wheels lie half in the lid
CASE_R = 0.045                         # the shell's corners
WALL = 0.012
assert all(abs(P.CASE[k] - v) < 1e-9 for k, v in (("L", CASE_L), ("W", CASE_W), ("H", CASE_H), ("part", PART_Y), ("r", CASE_R))), "the case's picture is laid out for other measures"
PACK_X = 0.262                         # the packed wheels' middles, each side of the case's middle
PACK_FLOOR = 0.030                     # the foam the folded frame lies on
PACK_WHEEL_Y = 0.195                   # the packed wheels' middle height
LATCH_X = (-0.490, 0.0, 0.490)


def uv(region, fu, fv, margin=6):
    x0, y0, x1, y1 = P.REGIONS[region]
    return ((x0 + margin + min(max(fu, 0.0), 1.0) * (x1 - x0 - 2 * margin)) / P.ATLAS,
            (y0 + margin + min(max(fv, 0.0), 1.0) * (y1 - y0 - 2 * margin)) / P.ATLAS)


def axes(axis, hint=None):
    a = unit(axis)
    h = np.asarray(hint, float) if hint is not None else (Y if abs(a @ Y) < 0.9 else Z)
    u = unit(h - a * (h @ a))
    return a, u, np.cross(a, u)


def select(m, name, start):
    m.weights.setdefault(name, {}).update(dict.fromkeys(range(start, len(m.pts)), 1.0))


def move(m, start, fn):
    """Points from `start` on are put where fn (file axes -> file axes) says; fn must not mirror."""
    for i in range(start, len(m.pts)):
        m.pts[i] = R(np.asarray(fn(R(m.pts[i])), float))


# ==== shapes =====================================================================================================
def tube(m, pts, r, sides, region="paint", caps=(True, True), along=0.6, tex=TEX, mat=MAT, v0=0.0):
    """A round tube along a line of points (bends are mitred). u goes round it, v along it: `along` metres a picture."""
    pts = [np.asarray(p, float) for p in pts]
    n = len(pts)
    tang = [unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]) for i in range(n)]
    a, u, w = axes(tang[0])
    rings, cen = [], []
    for i in range(n):
        if i:
            # carry the frame on without twisting it
            a2 = tang[i]
            ax = np.cross(a, a2)
            s, c = np.linalg.norm(ax), a @ a2
            if s > 1e-9:
                ax = ax / s
                rot = lambda v: v * c + np.cross(ax, v) * s + ax * (ax @ v) * (1 - c)     # noqa: E731
                u, w = rot(u), rot(w)
            a = a2
        # a mitred ring is wider along the bend: scale across the bisector
        k = 1.0
        if 0 < i < n - 1:
            k = 1.0 / max(0.5, float(unit(pts[i] - pts[i - 1]) @ tang[i]))
        ring = []
        for j in range(sides):
            t = 2 * math.pi * j / sides
            d = math.cos(t) * u + math.sin(t) * w
            if k != 1.0:
                b = unit(unit(pts[i + 1] - pts[i]) - unit(pts[i] - pts[i - 1]))
                d = d + b * (b @ d) * (k - 1)
            ring.append(m.addf(pts[i] + d * r))
        rings.append(ring)
        cen.append(pts[i])
    run = v0
    for i in range(n - 1):
        seg = np.linalg.norm(pts[i + 1] - pts[i]) / along
        va = run % 1.0
        if va + seg > 1.0:
            va = 0.0
        vb = min(va + seg, 1.0)
        run = vb
        for j in range(sides):
            jj = (j + 1) % sides
            t = 2 * math.pi * (j + 0.5) / sides
            out = m.filept(rings[i][j]) + m.filept(rings[i][jj]) - 2 * cen[i]
            m.quad([rings[i][j], rings[i][jj], rings[i + 1][jj], rings[i + 1][j]], tex, out, True,
                   [uv(region, j / sides, va), uv(region, (j + 1) / sides, va), uv(region, (j + 1) / sides, vb), uv(region, j / sides, vb)], mat)
    for end, s in ((0, -1), (n - 1, 1)):
        if caps[0 if end == 0 else 1]:
            c = m.addf(pts[end])
            for j in range(sides):
                m.quad([c, rings[end][j], rings[end][(j + 1) % sides]], tex, tang[end] * s, False,
                       [uv(region, 0.5, 0.5), uv(region, 0.45, 0.45), uv(region, 0.55, 0.45)], mat)


def bar(m, a, b, hw, hd, region="paint", side=None, cham=0.0035, caps=(True, True), along=0.6, tex=TEX, mat=MAT):
    """A bar of rectangular section from a to b: hw half across (`side`), hd half the other way; its long edges cut."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax, u, w = axes(b - a, side)
    c = min(cham, hw * 0.45, hd * 0.45)
    sec = [(hw - c, hd), (hw, hd - c), (hw, -hd + c), (hw - c, -hd), (-hw + c, -hd), (-hw, -hd + c), (-hw, hd - c), (-hw + c, hd)]
    if c <= 0:
        sec = [(hw, hd), (hw, -hd), (-hw, -hd), (-hw, hd)]
    k = len(sec)
    ra = [m.addf(a + u * su + w * sw) for su, sw in sec]
    rb = [m.addf(b + u * su + w * sw) for su, sw in sec]
    ln = min(np.linalg.norm(b - a) / along, 1.0)
    for j in range(k):
        jj = (j + 1) % k
        out = u * (sec[j][0] + sec[jj][0]) + w * (sec[j][1] + sec[jj][1])
        m.quad([ra[j], ra[jj], rb[jj], rb[j]], tex, out, False,
               [uv(region, j / k, 0), uv(region, (j + 1) / k, 0), uv(region, (j + 1) / k, ln), uv(region, j / k, ln)], mat)
    for ids, s, on in ((ra, -1, caps[0]), (rb, 1, caps[1])):
        if on:
            for j in range(1, k - 1):
                m.quad([ids[0], ids[j], ids[j + 1]], tex, ax * s, False,
                       [uv(region, 0.3, 0.3), uv(region, 0.5, 0.3), uv(region, 0.5, 0.5)], mat)


def block(m, c, hx, hy, hz, region="black", cham=0.003, ax=(X, Y, Z)):
    """A block about c with half sizes along the axes given."""
    c = np.asarray(c, float)
    bar(m, c - ax[1] * hy, c + ax[1] * hy, hx, hz, region, side=ax[0], cham=cham)


def turned(m, prof, origin, axis, sides, region, up=None, smooth=True):
    """A turned part: prof [(radius, height)] with its outside on the right; u round it, v along the profile."""
    n = max(len(prof) - 1, 1)
    a, u, _ = axes(axis, up)
    T.rev(m, prof, np.asarray(origin, float), a, u, sides, TEX, MAT, uv=lambda i, f: uv(region, f, i / n), smooth=smooth)


def shaded(m, prof, vs, origin, axis, sides, region, up=None, smooth=False):
    """turned(), each profile point at its own v of the region (the bolts' zinc is shaded along v)."""
    a, u, _ = axes(axis, up)
    T.rev(m, prof, np.asarray(origin, float), a, u, sides, TEX, MAT, uv=lambda i, f: uv(region, f, vs[i]), smooth=smooth)


def bolt(m, p, axis, r=0.0065, h=0.0045, washer=True, nut=False, region="zinc"):
    """A zinc-plated hex head (r across its corners) on its flat washer, standing on p along axis. nut: a nut with
    the bolt's threaded end standing out of it, as on the far side of most of the frame's bolts (photographs: the
    front posts' faces, the axle bosses). v8: the washer's foot and the head's base are shaded, the head's top is
    lightest and its corners are cut by the usual 30 degree chamfer, so a head reads as a hex in the sun, not a dot."""
    p = np.asarray(p, float)
    t = 0.0016 if washer else 0.0
    if washer:
        rw = r * 1.72
        shaded(m, [(r * 0.95, 0.0), (rw, 0.0), (rw, t * 0.7), (rw - 0.0005, t), (r * 0.95, t)], (0.02, 0.06, 0.20, 0.42, 0.26),
               p, axis, 16, region)
    top = t + h
    shaded(m, [(r, t), (r, top - 0.0008), (r * 0.86, top), (0.0, top)], (0.30, 0.72, 0.90, 1.0), p, axis, 6, region)
    if nut:                                     # the threaded end: a chamfered stud with its thread's shade
        rs = r * 0.48
        shaded(m, [(rs, top), (rs, top + 0.0034), (rs * 0.75, top + 0.0042), (0.0, top + 0.0042)], (0.18, 0.50, 0.70, 0.80), p, axis, 10, region)


def cap_screw(m, p, axis, r=0.0045, h=0.0022):
    """A black-oxide low socket head (the brake's and the clamps' black brackets), with its hex socket's shade."""
    shaded(m, [(r, 0.0), (r, h * 0.7), (r * 0.82, h), (r * 0.45, h), (r * 0.42, h * 0.5), (0.0, h * 0.5)],
           (0.3, 0.6, 0.8, 0.8, 0.1, 0.0), p, axis, 12, "black")


def plate(m, c, upv, hw, hh, part, out, lift=0.0012):
    """A flat label: `part` is (u0, v0, u1, v1) of the label region; upv is where its writing's top points."""
    out, upv = np.asarray(out, float), np.asarray(upv, float)
    across = np.cross(out, upv)             # (x right, y up, z forward: read from outside, never mirrored)
    c = np.asarray(c, float) + out * lift
    u0, v0, u1, v1 = part
    ids = [m.addf(c + across * sx * hw + upv * sy * hh) for sx, sy in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
    m.quad(ids, TEX, out, False, [uv("label", u0, v0, 0), uv("label", u1, v0, 0), uv("label", u1, v1, 0), uv("label", u0, v1, 0)], MAT)


def slab(m, poly, at, w0, w1, out, region="black"):
    """A flat plate: the convex outline poly [(u, v)] (counter-clockwise seen with u right, v up) between w0 and w1
    out of a face; at(u, v, w) gives the file point, out is the face's outward normal (file axes)."""
    out = np.asarray(out, float)
    ra = [at(u, v, w0) for u, v in poly]
    rb = [at(u, v, w1) for u, v in poly]
    ia, ib = [m.addf(p) for p in ra], [m.addf(p) for p in rb]
    mid = np.mean(ra, axis=0)
    k = len(poly)
    for j in range(k):
        jj = (j + 1) % k
        o = (ra[j] + ra[jj]) / 2 - mid
        o = o - out * (o @ out)
        m.quad([ia[j], ia[jj], ib[jj], ib[j]], TEX, o, False,
               [uv(region, j / k, 0.4), uv(region, (j + 1) / k, 0.4), uv(region, (j + 1) / k, 0.6), uv(region, j / k, 0.6)], MAT)
    for ids, s in ((ia, -1), (ib, 1)):
        for j in range(1, k - 1):
            m.quad([ids[0], ids[j], ids[j + 1]], TEX, out * s, False,
                   [uv(region, 0.3, 0.3), uv(region, 0.6, 0.3), uv(region, 0.6, 0.6)], MAT)


# ==== the wheel ==================================================================================================
def wheel(m, c, detail, axis=X):
    """A 20 in moulded wheel about c, its axle along `axis`: knobbed solid tyre, five twin spokes, plated axle nut."""
    c = np.asarray(c, float)
    a, u, w = axes(axis, Y)
    sides = 48 if detail else 24
    rep = P.TREAD_REPEAT
    rw = WHEEL_R
    # the tyre's section, from one bead over the crown to the other: (radius, along the axle, picture, v)
    sec = [(0.203, -0.0190, "wall", 0.0), (0.215, -0.0250, "wall", 0.3), (0.232, -0.0270, "wall", 0.7), (0.245, -0.0245, "wall", 1.0),
           (0.2495, -0.0200, "tread", 0.0), (0.2520, -0.0100, "tread", 0.27), (0.2525, 0.0, "tread", 0.5), (0.2520, 0.0100, "tread", 0.73),
           (0.2495, 0.0200, "tread", 1.0), (0.245, 0.0245, "wall", 1.0), (0.232, 0.0270, "wall", 0.7), (0.215, 0.0250, "wall", 0.3),
           (0.203, 0.0190, "wall", 0.0)]
    rings = []
    for r, x, _, _ in sec:
        rings.append([m.addf(c + a * x + (math.cos(2 * math.pi * j / sides) * u + math.sin(2 * math.pi * j / sides) * w) * r) for j in range(sides)])
    per = sides // rep
    for i in range(len(sec) - 1):
        reg = "tread" if (sec[i][2] == "tread" and sec[i + 1][2] == "tread") else "wall"
        va = sec[i][3] if sec[i][2] == reg else (1.0 if reg == "wall" else 0.0)
        vb = sec[i + 1][3] if sec[i + 1][2] == reg else (1.0 if reg == "wall" else 0.0)
        for j in range(sides):
            jj = (j + 1) % sides
            ua, ub = (j % per) / per, (j % per + 1) / per
            out = m.filept(rings[i][j]) + m.filept(rings[i + 1][jj]) - 2 * (c + a * (sec[i][1] + sec[i + 1][1]) / 2) \
                - (math.cos(2 * math.pi * (j + 0.5) / sides) * u + math.sin(2 * math.pi * (j + 0.5) / sides) * w) * 2 * 0.225
            m.quad([rings[i][j], rings[i][jj], rings[i + 1][jj], rings[i + 1][j]], TEX, out, True,
                   [uv(reg, ua, va), uv(reg, ub, va), uv(reg, ub, vb), uv(reg, ua, vb)], MAT)
    if detail:
        # the tread's blocks, where the picture has them: three rows, the middle one half a block on
        n = 6 * rep
        for row, (x0, x1, shift) in enumerate(((-0.0185, -0.0075, 0.0), (-0.0052, 0.0052, 0.5), (0.0075, 0.0185, 0.0))):
            for k in range(n):
                th = 2 * math.pi * (k + 0.5 - shift) / n
                rad = math.cos(th) * u + math.sin(th) * w
                tan = np.cross(a, rad)
                xm = (x0 + x1) / 2
                drop = 0.0030 * (abs(xm) / 0.0185) ** 2
                base = c + a * xm + rad * (rw - 0.0035 - drop)
                top = base + rad * 0.0048
                hw = 0.0060
                sq = [(-hw, x0 - xm), (hw, x0 - xm), (hw, x1 - xm), (-hw, x1 - xm)]
                lo = [m.addf(base + tan * s * 1.15 + a * t) for s, t in sq]
                hi = [m.addf(top + tan * s + a * t * 0.9) for s, t in sq]
                tu = (k % 6 + 0.5 - shift * 0) / 6
                tv = (0.175, 0.5, 0.825)[row]
                face = [uv("tread", tu - 0.03, tv - 0.06), uv("tread", tu + 0.03, tv - 0.06), uv("tread", tu + 0.03, tv + 0.06), uv("tread", tu - 0.03, tv + 0.06)]
                m.quad(hi, TEX, rad, False, face, MAT)
                for q in range(4):
                    qq = (q + 1) % 4
                    out = (m.filept(hi[q]) + m.filept(hi[qq])) / 2 - top
                    m.quad([lo[q], lo[qq], hi[qq], hi[q]], TEX, out, False, face, MAT)
    # the rim: a moulded hoop under the tyre, flanged each side
    rim = [(0.186, -0.0150), (0.190, -0.0200), (0.2045, -0.0205), (0.2060, -0.0160), (0.2030, -0.0120), (0.2030, 0.0120),
           (0.2060, 0.0160), (0.2045, 0.0205), (0.190, 0.0200), (0.186, 0.0150), (0.186, -0.0150)]
    # (turned() takes (radius, height) with the outside on the right: reversed so that it faces out)
    turned(m, rim, c, a, sides, "black", up=u)
    # the hub: a drum with a cap each side
    turned(m, [(0.0, -0.026), (0.030, -0.026), (0.036, -0.020), (0.052, -0.017), (0.060, -0.013), (0.060, 0.013), (0.052, 0.017),
               (0.036, 0.020), (0.030, 0.026), (0.0, 0.026)], c, a, max(sides // 2, 12), "black", up=u)
    # five arms, each of two spokes that spread to the rim
    for k in range(5):
        base = 2 * math.pi * k / 5 + math.pi / 2
        for s in (-1, 1):
            t0, t1 = base + s * 0.26, base + s * 0.185
            p0 = c + (math.cos(t0) * u + math.sin(t0) * w) * 0.054
            p1 = c + (math.cos(t1) * u + math.sin(t1) * w) * 0.190
            bar(m, p0, p1, 0.0100, 0.0125, "black", side=a, cham=0.003, caps=(False, False))
            if detail:
                # the raised rib along each spoke's face
                for xs in (-1, 1):
                    bar(m, p0 + a * xs * 0.0102, p1 + a * xs * 0.0102, 0.0022, 0.0040, "black", side=a, cham=0.0012, caps=(False, False))
        if detail:
            # the web between the two spokes at the hub
            t = base
            bar(m, c + (math.cos(t) * u + math.sin(t) * w) * 0.050, c + (math.cos(t) * u + math.sin(t) * w) * 0.074, 0.0050, 0.0105, "black", side=a, cham=0.002)
            # and the rim's lip between one arm and the next
            t = base + math.pi / 5
            bar(m, c + (math.cos(t) * u + math.sin(t) * w) * 0.176, c + (math.cos(t) * u + math.sin(t) * w) * 0.190, 0.0060, 0.020, "black", side=a, cham=0.002)
    # the axle's nut and washer on the outer face, and the axle's end
    turned(m, [(0.0, 0.026), (0.0150, 0.026), (0.0150, 0.0285), (0.0, 0.0285)], c, a, 12, "steel", up=u, smooth=False)
    turned(m, [(0.0105, 0.0285), (0.0105, 0.0375), (0.0, 0.0375)], c, a, 6, "steel", up=u, smooth=False)
    turned(m, [(0.0060, 0.0375), (0.0060, 0.0420), (0.0, 0.0420)], c, a, 8, "steel", up=u)


# ==== the clamps =================================================================================================
def clamp(m, x, z, sign, detail, jaw=None, top=POST_TOP, post=None):
    """Fixed padded shoe, manual release lever and one rubber-sleeved J hook.
    Drawn closed. Only the bent wire turns about the outboard cross pin.
    The hook stops on the binding, with the entire inboard side left open.
    """
    seat = top + SEAT_Y - POST_TOP
    if post is None:
        post = z
    def pt(out, up, along=0):
        return [x + sign*out, seat + up, z + along]
    # Green cap, shallow rubber bed and turned-up outer stop. Keep the
    # underside of the 22.38 mm radius binding tangent to the pad.
    block(m, [x, top+.007, (post+z)/2], .024, .007, abs(post-z)/2+.020, "paint", cham=.002)
    block(m, pt(0,-.034), .024, .005, .022, "paint", cham=.0015)
    block(m, pt(0,-.0257), .022, .0033, .021, "grip", cham=.0014)
    bar(m, pt(.021,-.034), pt(.026,-.015), .021, .003, "paint", side=Z, cham=.001)
    # The thumb lever hangs down below the hinge, separate from the hook.
    bar(m, pt(.026,-.036), pt(.029,-.074), .010, .003, "black", side=Z, cham=.001)
    bar(m, pt(.029,-.073), pt(.040,-.102), .010, .003, "black", side=Z, cham=.001)
    block(m, pt(.040,-.101), .004, .003, .011, "grip", cham=.001)
    tube(m, [pt(PIN_OUT,-PIN_DOWN,i) for i in (-.020,.020)], .0033, 8, "steel")
    tube(m, [pt(PIN_OUT,-PIN_DOWN,i) for i in (-.011,.011)], .007, 10, "black")
    if detail:
        for side in (-1, 1):
            bolt(m, pt(PIN_OUT,-PIN_DOWN,side*.018), Z*side, .004, .0028)
    start = len(m.pts)
    # Short bare links extend from the pivot to the dipped section.
    h = HOOK_HALF
    for dz in (-h,h):
        tube(m, [pt(PIN_OUT,-PIN_DOWN,dz),pt(.028,-.020,dz)], .002, 8, "steel")
    # A continuous rounded nose. No catch, return leg or wire under the cloth.
    arm = [(.028,-.021,h),(.0265,-.005,h),(.026,.003,h),(.0245,.010,h),
           (.021,.016,h),(.016,.021,h),(.010,.0245,h),(.003,.0265,h),
           (-.002,.0266,h-.001),(-.005,.0264,h-.004),(-.006,.0261,h-.008)]
    path = arm + [(u,v,-d) for u,v,d in reversed(arm)]
    tube(m, [pt(*p) for p in path], HOOK_R, 10 if detail else 6, "grip")
    if jaw:
        select(m, jaw, start)


# ==== the frame ==================================================================================================
SPRING_ANCHOR = .034
SPRING_R, SPRING_WIRE = 0.0205, 0.0028          # coil radius (to the wire's middle) and wire radius: 46 mm over it


def spring(m, x0, x1, y, z, detail):
    """Closed coil captured by the outside cup and a top eye around the inner stud."""
    s = math.copysign(1., x0)
    pitch = 2*SPRING_WIRE + .0003
    turns = round(abs(x1-x0)/pitch)
    count = turns * (12 if detail else 6)
    # Quarter-turn lead out of the coil onto a horizontal keeper.
    pts = []
    for i in range(count+1):
        t = i/count
        a = (t-1)*2*math.pi*turns
        pts.append([x0+(x1-x0)*t, y+SPRING_R*math.cos(a), z+s*SPRING_R*math.sin(a)])
    anchor=s*SPRING_ANCHOR
    for angle in np.linspace(.30, 1.78*math.pi, 17 if detail else 10):
        pts.append([anchor+s*.007*math.cos(angle), y+SPRING_R, z+s*.007*math.sin(angle)])
    tube(m, pts, SPRING_WIRE, 6 if detail else 4, "steel", along=.08)


def strap(m, x, y, z, detail):
    """The olive webbing looped round the upper cross tube and hanging from it."""
    hw = 0.0135
    n = 16
    pts = []
    for i in range(n + 1):                                   # round the tube
        t = -0.4 + (math.pi + 0.8) * i / n
        pts.append((y + 0.0175 * math.sin(t), z - 0.0175 * math.cos(t)))
    pts += [(y-.054,z+.023),(y-.109,z+.026)]
    pts += [(y-.113-.023*math.sin(t),z+.003+.023*math.cos(t)) for t in np.linspace(0,math.pi,11)]
    pts += [(y-.066,z-.018), (y-.030,z-.016),pts[0]]
    run = 0.0
    for (ya, za), (yb, zb) in zip(pts, pts[1:]):
        d = math.hypot(yb - ya, zb - za)
        nrm = np.array((0.0, zb - za, -(yb - ya)))
        nrm = nrm / (np.linalg.norm(nrm) or 1.0)
        ids = [m.addf([x - hw, ya, za]), m.addf([x + hw, ya, za]), m.addf([x + hw, yb, zb]), m.addf([x - hw, yb, zb])]
        va, vb = (run / 0.10) % 1.0, min((run / 0.10) % 1.0 + d / 0.10, 1.0)
        run += d
        for s in (1, -1):
            m.quad(ids, TEX, nrm * s, False, [uv("web", 0.0, va), uv("web", 0.25, va), uv("web", 0.25, vb), uv("web", 0.0, vb)], MAT)


def collar(m, center, axis, bore, radius, width, detail):
    """Sleeve over a shaft with two short chamfers and a recessed opening."""
    a = width / 2
    bevel = min(.001, (radius-bore)*.55)
    turned(m, [(bore-.0002,-a),(radius-bevel,-a),(radius,-a+bevel),
               (radius,a-bevel),(radius-bevel,a),(bore-.0002,a)], center, axis,
           16 if detail else 8, "paint", smooth=False)


def detent(m, p, axis, detail):
    if not detail:
        return
    # Recessed dark lip around a domed, spring-loaded button.
    turned(m, [(.003,-.0006),(.0049,-.0006),(.0049,.0003),(.003,.0005)],
           p,axis,12,"black",smooth=False)
    turned(m, [(.0035,-.0005),(.0035,.001),(.0032,.0018),(.0024,.0025),
               (.0013,.0029),(0,.003)],p,axis,12,"zinc")


def weld(m, center, axis, radius, detail):
    if detail:
        turned(m,[(radius-.0003,-.001),(radius+.0028,-.001),(radius+.0025,.001),
                  (radius+.0015,.0023),(radius-.0003,.0035)],center,axis,16,"paint")


def spine(m, detail, rear_z, folded):
    """Offset square stays meet on adjacent knuckles of the transverse pivot.
    Each stay stays in its own plane from end sleeve to hinge, also when folded.
    """
    sides = 14 if detail else 8
    mid = np.array([0.,PIVOT_Y,PIVOT_Z])
    if folded:
        mid = np.array([0.,.448,(AXLE_Z+rear_z)*.5])
    tube(m,[mid-X*(RAIL-.002),mid+X*(RAIL-.002)],.0115,sides)
    collar(m,mid,X,.0115,.0175,.003,detail)
    for sign in (-1,1):
        center = mid + sign*X*BRACE_OFFSET
        end = np.array([center[0],FRONT_TIE_Y if sign>0 else REAR_TIE_Y,
                        AXLE_Z if sign>0 else rear_z])
        if folded and sign>0:
            # The wheel tie is raised when the stays nest vertically.
            end[1] = .796
        for point, r in ((center,.0115),(end,.013)):
            collar(m,point,X,r,.019,.040,detail)
            for edge in (-1,1):
                collar(m,point+X*edge*.018,X,.017,.020,.003,detail)
        axis=unit(end-center)
        up=unit(np.cross(X,axis))
        if up[1]<0:
            up=-up
        length=np.linalg.norm(end-center)
        # The sockets overlap the spindle barrels. A narrower section slides
        # inside the square jacket, stopping just beyond its push button.
        start = center+axis*.012
        finish = end-axis*.012
        seam = center+axis*(length*.41)
        bar(m,start,seam+axis*.025,.012,.012,side=X,cham=.0016)
        bar(m,seam,finish,.015,.015,side=X,cham=.0018)
        bar(m,seam,seam+axis*.004,.0157,.0157,side=X,cham=.001)
        detent(m,seam+axis*.019+X*sign*.015,X*sign,detail)
        if sign>0:
            # A single rounded bail welded to the upper surface of the front sleeve.
            feet = (seam+axis*.041,finish-axis*.046)
            r=.014
            pts=[feet[0]+up*.013]
            for foot, direction in zip(feet,(1,-1)):
                for t in np.linspace(0,math.pi/2,6 if detail else 3)[::direction]:
                    pts.append(foot+axis*direction*r*(1-math.cos(t))+up*(.045+r*math.sin(t)))
                weld(m,foot+up*.015,up,.0045,detail)
            tube(m,pts+[feet[1]+up*.013],.0045,10 if detail else 6)
        # Flared bush where the centre spindle meets each long round side rail.
        collar(m,mid+sign*X*(RAIL-.023),X,.0115,.014,.022,detail)
        if detail and not folded:
            tube(m,[mid+sign*X*(RAIL-.030),mid+sign*X*(RAIL+.017)],.004,8,"steel")


def side_frame(m, sign, detail, rear_z, folded):
    """One side: the front post by its wheel, the rear post on its leg, the rail and the brace between, the handle."""
    x = sign * RAIL
    sides = 14 if detail else 8
    thin = 8 if detail else 6
    if folded:
        # ---- folded: the rail stands, the posts and the telescoped brace lie along it, the handle is turned in
        zm = (AXLE_Z + rear_z) / 2
        bar(m, [x, POST_FOOT, AXLE_Z], [x, FOLD_POST, AXLE_Z], POST, POST, "paint", side=X, cham=0.005)
        block(m, [x, POST_FOOT - 0.003, AXLE_Z], POST - 0.002, 0.003, POST - 0.002, "black", cham=0.002)
        block(m, [x + sign * (POST + 0.003), WHEEL_R, AXLE_Z], 0.003, 0.028, 0.022, "paint", cham=0.0015)
        tube(m, [[x + sign * POST, WHEEL_R, AXLE_Z], [sign * (WHEEL_X - 0.026), WHEEL_R, AXLE_Z]], 0.0085, 10 if detail else 6, "steel", caps=(False, True))
        tube(m, [[x, 0.012, rear_z], [x, REAR_POST_FOOT + 0.025, rear_z]], LEG_R, sides, "paint")
        turned(m, [(0.0, 0.0), (0.0185, 0.0), (0.0190, 0.003), (0.0190, 0.016), (0.0, 0.016)], [x, 0.0, rear_z], Y, 10, "grip", up=Z)
        bar(m, [x, REAR_POST_FOOT, rear_z], [x, POST_TOP, rear_z], POST, POST, "paint", side=X, cham=0.005)
        tube(m, [[x - sign * 0.034, 0.004, zm], [x - sign * 0.034, FOLD_TOP, zm]], 0.0150, sides, "paint")
        handle(m, sign, rear_z, detail, stowed=True)
        if detail:
            for yy in (0.330, 0.505, 0.577):
                bolt(m, [x + sign * POST, yy, AXLE_Z], X * sign, nut=True)
            bolt(m, [x + sign * POST, 0.790, rear_z], X * sign)
        return
    # ---- the front post: deep rectangular tube from a hand under the axle to the clamp, a plug in its foot
    bar(m, [x, POST_FOOT, AXLE_Z], [x, POST_TOP, AXLE_Z], POST, POST_DEPTH, "paint", side=X, cham=0.005)
    block(m, [x, POST_FOOT - 0.003, AXLE_Z], POST - 0.002, 0.003, POST_DEPTH - 0.002, "black", cham=0.002)
    # the stub axle: its boss on the post, the axle out to the wheel, the spacer
    block(m, [x + sign * (POST + 0.003), WHEEL_R, AXLE_Z], 0.003, 0.028, 0.022, "paint", cham=0.0015)
    tube(m, [[x + sign * POST, WHEEL_R, AXLE_Z], [sign * (WHEEL_X - 0.026), WHEEL_R, AXLE_Z]], 0.0085, 10 if detail else 6, "steel", caps=(False, False))
    turned(m, [(0.0085, 0.0), (0.0150, 0.0), (0.0150, 0.010), (0.0085, 0.010)], [x + sign * (POST + 0.006), WHEEL_R, AXLE_Z], X * sign, 10, "steel", smooth=False)
    bolt(m, [x - sign * POST, WHEEL_R, AXLE_Z], -X * sign, 0.0095, 0.007)
    # ---- the rear post: a round leg on its plug, the square clamp post over its top
    tube(m, [[x, 0.012, rear_z], [x, REAR_POST_FOOT + 0.025, rear_z]], LEG_R, sides, "paint")
    turned(m, [(0.0, 0.0), (0.0185, 0.0), (0.0190, 0.003), (0.0190, 0.016), (0.0, 0.016)], [x, 0.0, rear_z], Y, 10, "grip", up=Z)
    bar(m, [x, REAR_POST_FOOT, rear_z], [x, POST_TOP, rear_z], POST, POST, "paint", side=X, cham=0.005)
    # ---- the rail: round tube from the rear post's head down to the front post's foot, pinned there
    a0, a1 = np.array([x, 0.790, rear_z]), np.array([x, POST_FOOT + 0.040, AXLE_Z])
    tube(m, [a0, a1], 0.0150, sides, "paint")
    if detail:
        for y, z, thickness in ((PIVOT_Y, PIVOT_Z, .0145), (REAR_TIE_Y, rear_z, LEG_R),
                                 (.790, rear_z, POST), (.205, AXLE_Z, POST)):
            bolt(m, [x + sign * thickness, y, z], X*sign, .0066, .0048, nut=True)
        # Axle boss and through-fasteners visible on the inside of the wheel upright.
        for y in (.529, .617):
            bolt(m, [x - sign * POST, y, AXLE_Z], -X*sign, .0062, .004, nut=True)
        bolt(m, [x + sign * POST, BRACE_BOLT[1], AXLE_Z + BRACE_BOLT[0]], X*sign, .0072, .0045, nut=True)
        tube(m, [[x-sign*POST, BRACE_BOLT[1], AXLE_Z+BRACE_BOLT[0]],
                 [x+sign*POST, BRACE_BOLT[1], AXLE_Z+BRACE_BOLT[0]]], .004, thin, "steel")
        bolt(m, [x-sign*POST, BRACE_BOLT[1], AXLE_Z+BRACE_BOLT[0]], -X*sign, .006, .004)
        # Welded saddle plate closes the heel of the long diagonal.
        block(m, [x, POST_FOOT+.018, AXLE_Z-POST_DEPTH], POST-.001,.018,.002, "paint", cham=.001)
    # Socket at the top of the round rear leg, under the square post.
    collar(m, [x,REAR_POST_FOOT-.007,rear_z], Y, .016, .019, .015, detail)
    # ---- the handle (v8): the L pulled out of its sleeve and swung up level, the grip back from the arm's end
    handle(m, sign, rear_z, detail, stowed=False)


def handle(m, sign, rear_z, detail, stowed):
    """One handle and its sleeve on the rear leg (NAR booklet, step 4). The square sleeve crosses the leg at grip
    height; the handle's square arm slides in it and stands out of its outer end; the round grip is welded to the
    arm's end at a right angle. Spread, the grip runs level back from the leg, away from the wheels; stowed (the
    arm pushed in), it hangs down beside the leg. The spring plunger that locks the arm sits on the sleeve's inner
    end, its knurled knob towards the middle."""
    sides = 14 if detail else 8
    x = sign * RAIL
    y, z = GRIP_Y, rear_z
    # Receiver passes through the leg and projects on both sides. At its
    # inner end the return spring seats against a folded keeper ear.
    outer = .031 if stowed else .048
    bar(m, [x-sign*.040,y,z], [x+sign*outer,y,z], .013,.013, side=Y, cham=.002)
    block(m, [x-sign*.038,y+.005,z], .003,.019,.014,"paint",cham=.001)
    if not stowed:
        bar(m, [x+sign*(outer-.006),y,z], [x+sign*outer,y,z], .0145,.0145, side=Y, cham=.001)
        detent(m, [x+sign*.032,y+.013,z],Y,detail)
    # the plunger: its body screwed into the sleeve's inner end, the spring under the knob, the knurled knob
    a = -X * sign
    p0 = np.array([x-sign*.041, y, z])
    bolt(m, p0,a,.006,.0035)
    tube(m,[p0+a*.004,p0+a*.047],.003,8,"steel")
    if detail:
        turns = 9
        helix = [p0 + a*(.006+.033*i/(turns*10)) +
                 (Y*math.cos(i*math.pi/5)+Z*math.sin(i*math.pi/5))*.0061 for i in range(turns*10+1)]
        tube(m,helix,.00125,5,"steel",along=.05)
    else:
        tube(m,[p0+a*.005,p0+a*.040],.006,8,"steel")
    turned(m,[(0,.038),(.008,.038),(.008,.041),(.006,.042),(.006,.046),(.004,.048),(0,.048)],
           p0,a,12 if detail else 8,"zinc",up=Y)
    gx = STOW_X if stowed else GRIP_X
    bar(m,[x+sign*.022,y,z],[sign*(gx+.010),y,z],.0105,.0105,side=Y,cham=.0015)
    g0 = np.array([sign*gx,y,z])
    g1 = np.array([sign*gx,y-.262,z]) if stowed else np.array([sign*(gx+GRIP_TOE),y,HANDLE_Z])
    gd = unit(g1-g0)
    tube(m,[g0,g1],GRIP_R,sides,"paint",caps=(True,False))
    collar(m,g0+gd*.012,gd,GRIP_R,.015,.006,detail)
    if detail and not stowed:
        bolt(m,[sign*(gx-.024),y+.0105,z],Y,.004,.0028)
    # the black plastic plug in the grip's end
    turned(m, [(0.0, 0.0), (GRIP_R + 0.0004, 0.0), (GRIP_R + 0.0004, 0.004), (GRIP_R - 0.002, 0.0065), (0.0, 0.0068)], g1, gd, 12 if detail else 8,
           "black", up=X)


def brake(m, sign, detail):
    """Toggle brake. The fixed plate, P pivot and lower rocker pin bear on
    the post. Q travels with the lever. A pair of links carries the tread shoe.
    Use the same indexed coordinates for every pin and its memory axis.
    """
    x = sign * RAIL
    face = x + sign * POST                                   # the post's outer face
    out = X * sign
    k = "l" if sign < 0 else "r"

    def P(u, v, w=0.0):                                      # u: forward of the axle, v: height, w: out of the face
        return np.array([face + sign * w, v, AXLE_Z + u])

    def V(du, dv):                                           # a direction in the face's plane
        return Z * du + Y * dv
    at = lambda u, v, w: P(u, v, w)                          # noqa: E731
    Pp, Qp, Bp, Fp, S0, Kp, ST = (np.array(p) for p in (BRK_P, BRK_Q, BRK_B, BRK_F, BRK_S0, BRK_K, BRK_STOP))
    fine = 16 if detail else 8
    # Pressed mounting plate flush on the post. The folded lip stays in
    # the 3 mm fixed layer so it clears the travelling inner link.
    slab(m, BRK_BRACKET, at, -.0005, .003, out)
    bar(m, P(.029,.586,.002), P(.029,.603,.002), .0012,.0018, "black", side=X, cham=.0006)
    bar(m, P(.029,.603,.002), P(.029,.607,.011), .002,.0018, "black", side=Z, cham=.0006)
    for pin, depth in ((Pp, .014), (Fp, .003)):
        tube(m, [P(*pin, -.052), P(*pin, depth)], .0035, 10, "steel")
        if detail:
            bolt(m, P(*pin,-2*POST), -out, .0054,.004, nut=True)
    turned(m, [(0.0, 0.0), (0.0030, 0.0), (0.0030, 0.011), (0.0024, 0.0116), (0.0, 0.0116)], P(*ST, 0.003), out, 10, "black", up=Y, smooth=False)
    turned(m, [(0.0, 0.0), (0.0058, 0.0), (0.0058, 0.0075), (0.0, 0.0075)], P(*Pp, 0.003), out, fine, "black", up=Y, smooth=False)
    if detail:
        bolt(m, P(*Pp, 0.014), out, 0.0045, 0.0032, nut=True)                           # upper small bolt: the crank's pivot
        cap_screw(m, P(*Fp, 0.003), out, 0.0042, 0.0022)                       # the support bar's foot pivot
    # ---- the crank: strap, standoff, grip, and the lower small bolt's head (Q rides with it)
    start = len(m.pts)
    slab(m, list(map(tuple, BRK_CRANK)), at, 0.0105, 0.014, out)
    tube(m, [P(*S0, 0.0135), P(*S0, BRK_WG)], 0.0065, 12 if detail else 6, "black", caps=(False, False))
    gd = V(math.cos(BRK_GRIP), math.sin(BRK_GRIP))
    g0, g1 = P(*S0, BRK_WG) - gd * BRK_GRIP_LEN[0], P(*S0, BRK_WG) + gd * BRK_GRIP_LEN[1]     # plain grip, 16 mm across
    tube(m, [g0, g1], 0.0080, 14 if detail else 8, "black", caps=(False, False))
    for e, d in ((g1, gd), (g0, -gd)):                                       # flat ends, the edge rounded
        turned(m, [(0.0080, 0.0), (0.0079, 0.0010), (0.0072, 0.0022), (0.0058, 0.0030), (0.0, 0.0032)], e, d, 14 if detail else 8, "black", up=X)
    if detail:
        bolt(m, P(*Qp, 0.014), out, 0.0042, 0.0030)                           # lower small bolt: crank / link plates pin
    select(m, "brake_" + k, start)
    # ---- the link plates (a pair), their spacers, the hex brake bar, B's bolt head on the inboard side
    start = len(m.pts)
    for w0, w1 in ((0.0035, 0.0060), (0.0075, 0.0100)):
        slab(m, list(map(tuple, BRK_PLATE)), at, w0, w1, out)
    tube(m, [P(*Qp,.0035), P(*Qp,.014)], .0030, 8, "steel")
    tube(m, [P(*Bp,.000), P(*Bp,.012)], .0036, 8, "steel")
    for c in (Qp, Bp, Kp):
        turned(m, [(0.0, 0.0), (0.0048, 0.0), (0.0048, 0.0015), (0.0, 0.0015)], P(*c, 0.0060), out, 10, "black", up=Y, smooth=False)
    turned(m, [(0.0, 0.0), (0.0040, 0.0), (0.0040, 0.0035), (0.0, 0.0035)], P(*Bp, 0.0), out, 10, "black", up=Y, smooth=False)
    hexup = V(math.cos(BRK_HEXROT + math.pi / 6), math.sin(BRK_HEXROT + math.pi / 6))
    rh = 0.012 * 2 / math.sqrt(3)
    turned(m, [(0.0, 0.0), (rh, 0.0), (rh, 0.0560), (rh - 0.0016, 0.0575), (0.0, 0.0575)], P(*Bp, 0.0105), out, 6, "black", up=hexup, smooth=False)
    if detail:
        bolt(m, P(*Bp, 0.0), -out, 0.0050, 0.0032, washer=False)             # B's bolt, its head on the inboard side
    select(m, "brake_link_" + k, start)
    # ---- the support bar: a flat bar F -> B, round at both ends
    start = len(m.pts)
    d = (Bp - Fp) / np.linalg.norm(Bp - Fp)
    q = np.array([-d[1], d[0]])
    rim = [Bp + 0.0065 * (math.cos(t) * d + math.sin(t) * q) for t in np.linspace(-math.pi / 2, math.pi / 2, 9)]
    rim += [Fp + 0.0065 * (math.cos(t) * d + math.sin(t) * q) for t in np.linspace(math.pi / 2, 3 * math.pi / 2, 9)]
    slab(m, [tuple(h) for h in rim], at, 0.0, 0.003, out)
    bar(m, P(*Fp, 0.0015), P(*Bp, 0.0015), 0.0058, 0.0012, "black", side=X, cham=0.0)     # inside it: its shadow (a slab casts none)
    select(m, "brake_arm_" + k, start)


def cross_members(m, detail, rear_z, folded):
    sides = 14 if detail else 8
    thin = 10 if detail else 6
    fy = .796 if folded else FRONT_TIE_Y
    # the tube between the front posts, sleeved at each end; the webbing hangs from it
    tube(m, [[-RAIL + POST, fy, AXLE_Z], [RAIL - POST, fy, AXLE_Z]], 0.0130, sides, "paint", caps=(False, False))
    for s in (-1,1):
        face=np.array([s*(RAIL-POST),fy,AXLE_Z])
        weld(m,face,-X*s,.013,detail)
        if detail:
            tube(m,[face,face+X*s*.052],.004,8,"steel")
    # Telescoping joint with a raised rim and two plunger buttons. Keep
    # the webbing clear of the rotating sleeve and the handle.
    collar(m,[-.102,fy,AXLE_Z],X,.013,.016,.085,detail)
    for x in (-.14,-.065):
        detent(m,[x,fy+.016,AXLE_Z],Y,detail)
    strap(m,-.164,fy,AXLE_Z,detail)
    # v8 (mavis: "pay attention to the springs and the protruding handles interface on the opposite end of the
    # carrier from the wheels. the springs sit in a pocket and provide spring tension"; NAR booklet steps 3 and 5):
    # the cross member between the rear (clamp) posts telescopes, a 28 mm tube from the left post sliding over a
    # 22 mm one from the right, so the posts can be pulled apart to take a litter. A round pocket is welded on each
    # post's inner face; a close-wound spring sits in each, round the tube, and is anchored at its inner end by a bolt
    # through the tube, so the two springs pull the posts together and the clamps onto the litter's poles.
    y = CROSS_Y
    xi = RAIL - POST                                       # the posts' inner faces
    pocket = 0.050                                         # how deep a pocket is
    gap = SPRING_ANCHOR                                            # half the bare tube between the anchor bolts
    join = 0.012                                           # where the outer tube ends, just right of the middle
    tube(m, [[-xi, y, rear_z], [join, y, rear_z]], 0.0140, sides, "paint", caps=(False, True))
    tube(m, [[xi, y, rear_z], [-gap + 0.004, y, rear_z]], 0.0110, sides, "paint", caps=(False, True))
    for s in (-1, 1):
        # the pocket: a cup open towards the middle, its rim turned in a little
        turned(m, [(0.0, 0.0), (0.0270, 0.0), (0.0270, pocket - 0.003), (0.0258, pocket), (0.0242, pocket), (0.0240, pocket - 0.004), (0.0240, 0.004),
                   (0.0, 0.004)], [s * xi, y, rear_z], -X * s, 18 if detail else 10, "paint", up=Y)
        # The socket rim catches the first turns. The other end is wrapped around
        # a through stud and trapped between the raised tab and a flanged nut.
        collar(m,[s*(xi-pocket+.004),y,rear_z],X,.024,.028,.006,detail)
        spring(m,s*(xi-.006),s*(gap+.007),y,rear_z,detail)
        rt = .014 if s<0 else .011
        seat = np.array([s*gap,y,rear_z])
        tab = seat + Y*(SPRING_R-SPRING_WIRE)
        block(m, seat + Y*((rt-.003+SPRING_R-SPRING_WIRE)/2),.010,
              (SPRING_R-SPRING_WIRE-rt+.003)/2,.009,"paint",cham=.001)
        tube(m,[seat-Y*rt,tab+Y*.007],.0037,8,"zinc")
        bolt(m,tab+Y*(2*SPRING_WIRE-.00025),Y,.0063,.004,nut=True)
        if detail:
            bolt(m,seat-Y*rt,-Y,.0055,.0034,washer=False)
            # Small folded ear at the underside of the spring pocket.
            block(m,[s*(xi-.027),y-.032,rear_z],.003,.018,.012,"paint",cham=.001)
            block(m,[s*(xi-.030),y-.048,rear_z],.006,.003,.012,"paint",cham=.001)
            bolt(m,[s*(xi-.024),y-.039,rear_z],s*X,.004,.0025)
    if detail:                                             # the end ring of the outer tube where the inner one slides
        turned(m, [(0.0112, 0.0), (0.0150, 0.0), (0.0150, 0.004), (0.0112, 0.004)], [join, y, rear_z], -X, 14, "paint", up=Y)
    # Lower crosspiece nested into both round legs, with short axle tails.
    tube(m,[[-RAIL,REAR_TIE_Y,rear_z],[RAIL,REAR_TIE_Y,rear_z]],.013,sides)
    for s in (-1,1):
        collar(m,[s*(RAIL-.022),REAR_TIE_Y,rear_z],X,.013,.016,.023,detail)
        if not folded:
            knee=np.array([s*.176,REAR_TIE_Y,rear_z])
            tube(m,[knee,knee-Z*.105],.0115,sides)
            collar(m,knee-Z*.098,Z,.0115,.0125,.009,detail)
    spine(m,detail,rear_z,folded)
    if not folded:
        # Axle tie, welds and the two low black stop plates with exposed studs.
        tube(m,[[-xi,WHEEL_R,AXLE_Z],[xi,WHEEL_R,AXLE_Z]],.012,sides)
        for s in (-1,1):
            weld(m,[s*xi,WHEEL_R,AXLE_Z],-s*X,.012,detail)
            p=np.array([s*.161,WHEEL_R+.0115,AXLE_Z])
            block(m,p,.031,.002,.008,"black",cham=.001)
            if detail:
                bolt(m,p+Y*.002,Y,.005,.0035,nut=True)
                cap_screw(m,p+Y*.002+s*X*.019,Y,.0032,.003)


def frame(m, detail):
    # ---- what stands when the carrier is spread
    for sign in (-1, 1):
        side_frame(m, sign, detail, REAR_Z, False)
        k = "l" if sign < 0 else "r"
        clamp(m, sign * CLAMP_X, FRONT_SHOE, sign, detail, "jaw_" + k + "f", post=AXLE_Z)
        clamp(m, sign * CLAMP_X, REAR_SHOE, sign, detail, "jaw_" + k + "b", post=REAR_Z)
        brake(m, sign, detail)
        start = len(m.pts)
        wheel(m, [sign * WHEEL_X, WHEEL_R, AXLE_Z], detail, X * sign)
        select(m, "wheel_" + k, start)
    cross_members(m, detail, REAR_Z, False)
    # the maker's plate on the left rear post, read along it
    plate(m, [-RAIL - POST, 0.735, REAR_Z], np.cross(Y, -X), 0.036, 0.0165, (0.014, 0.034, 0.486, 0.463), -X)
    moving = set().union(*(set(w) for w in m.weights.values()))
    m.weights["working_frame"] = dict.fromkeys(set(range(len(m.pts))) - moving, 1.0)
    # ---- the same carrier folded, wheels off: a flat bundle as long as its rails
    start = len(m.pts)
    for sign in (-1, 1):
        side_frame(m, sign, detail, FOLD_Z, True)
        clamp(m, sign * CLAMP_X, AXLE_Z, sign, detail, top=FOLD_POST)
        clamp(m, sign * CLAMP_X, FOLD_Z, sign, detail)
    cross_members(m, detail, FOLD_Z, True)
    select(m, "folded_frame", start)


# ==== the case ===================================================================================================
def case_uv(p, n):
    """The shell's picture: lid and base seen from above in its upper part, the walls in a strip below."""
    p = np.asarray(p, float)
    if abs(n[1]) >= max(abs(n[0]), abs(n[2])):
        return (0.01 + (p[0] + CASE_L / 2) / 1.26, 0.01 + (p[2] + CASE_W / 2) / 1.26)
    along = p[0] + CASE_L / 2 if abs(n[2]) >= abs(n[0]) else p[2] + CASE_W / 2 + P.CASE["end_shift"]
    return (0.01 + along / P.CASE["span"], P.CASE["wall_v"] + p[1] / P.CASE["span"])


def shell_quad(m, pts, out, smooth=False):
    out = np.asarray(out, float)
    ids = [m.addf(p) for p in pts]
    m.quad(ids, CTEX, out, smooth, [case_uv(p, out) for p in pts], CMAT)


def round_rect(hx, hz, r, per):
    """A rectangle (x, z) with rounded corners, clockwise from above, starting on the +z side at the +x corner."""
    out = []
    for cx, cz, a0 in ((hx - r, hz - r, 0), (hx - r, -hz + r, 90), (-hx + r, -hz + r, 180), (-hx + r, hz - r, 270)):
        for a in np.linspace(a0, a0 + 90, per + 1):
            out.append((cx + r * math.sin(math.radians(a)), cz + r * math.cos(math.radians(a))))
    return out


def shell_ring(m, y0, y1, grow0=0.0, grow1=0.0, per=4, closed_bottom=False, inside=False, holes=None):
    """A band of the shell's wall between two heights (each may stand out by `grow`), with a floor if asked."""
    hx, hz = CASE_L / 2, CASE_W / 2
    lo = round_rect(hx + grow0, hz + grow0, CASE_R + grow0, per)
    hi = round_rect(hx + grow1, hz + grow1, CASE_R + grow1, per)
    n = len(lo)
    for k in range(n):
        kk = (k + 1) % n
        if abs(lo[k][0] - lo[kk][0]) + abs(lo[k][1] - lo[kk][1]) < 1e-9:
            continue
        side = None
        if holes and grow0 == grow1 == 0.0:                  # a straight run of an upright wall may have pockets
            if abs(lo[k][1] - lo[kk][1]) < 1e-9 and lo[k][1] < 0:
                side = "front"
            elif abs(lo[k][0] - lo[kk][0]) < 1e-9:
                side = "right" if lo[k][0] > 0 else "left"
        if side in (holes or {}):
            holed_wall(m, lo[k], lo[kk], y0, y1, {"front": -Z, "right": X, "left": -X}[side], holes[side], POCKET_DEPTH)
            continue
        pts = [(lo[k][0], y0, lo[k][1]), (lo[kk][0], y0, lo[kk][1]), (hi[kk][0], y1, hi[kk][1]), (hi[k][0], y1, hi[k][1])]
        mid = np.array(((lo[k][0] + lo[kk][0]) / 2, 0.0, (lo[k][1] + lo[kk][1]) / 2))
        cx = np.sign(mid[0]) * (hx - CASE_R) if abs(mid[0]) > hx - CASE_R else mid[0]
        cz = np.sign(mid[2]) * (hz - CASE_R) if abs(mid[2]) > hz - CASE_R else mid[2]
        nrm = unit(np.array((mid[0] - cx, 0.0, mid[2] - cz)) + 1e-9 * mid)
        nrm = unit(nrm + Y * (grow0 - grow1) / max(y1 - y0, 1e-6) * 0.5)
        shell_quad(m, pts, -nrm if inside else nrm, smooth=True)
    if closed_bottom:
        for k in range(n):
            kk = (k + 1) % n
            pts = [(0.0, y0, 0.0), (lo[k][0], y0, lo[k][1]), (lo[kk][0], y0, lo[kk][1])]
            ids = [m.addf(p) for p in pts]
            m.quad(ids, CTEX, -Y, False, [case_uv(p, -Y) for p in pts], CMAT)


def shell_box(m, c, hx, hy, hz, cham=0.004, ax=(X, Y, Z)):
    """A moulded lump standing out of the shell along ax[1] (a rib, a lug): its top and four drafted sides."""
    c = np.asarray(c, float)
    ux, uy, uz = ax
    k = min(cham, hx * 0.45, hz * 0.45)
    top = [(hx - k, hz - k), (hx - k, -hz + k), (-hx + k, -hz + k), (-hx + k, hz - k)]
    bot = [(hx, hz), (hx, -hz), (-hx, -hz), (-hx, hz)]
    at = lambda a, h, b: c + ux * a + uy * h + uz * b                                    # noqa: E731
    shell_quad(m, [at(a, hy, b) for a, b in top], uy)
    for q in range(4):
        qq = (q + 1) % 4
        out = ux * (bot[q][0] + bot[qq][0]) + uz * (bot[q][1] + bot[qq][1]) + uy * 0.4 * hy
        shell_quad(m, [at(bot[q][0], -hy, bot[q][1]), at(bot[qq][0], -hy, bot[qq][1]), at(top[qq][0], hy, top[qq][1]), at(top[q][0], hy, top[q][1])], unit(out))


def lid_top(m, y, per):
    """The lid's top: flat, with eight moulded channels (three long ones each side, two short ones each way of the
    placard in the middle), as on the case photographed."""
    r = CASE_R - 0.014
    hx, hz = CASE_L / 2 - 0.014, CASE_W / 2 - 0.014
    rx, rz = hx - r, hz - r
    outline = round_rect(hx, hz, r, per)
    clampf = lambda p: (min(max(p[0], -rx), rx), min(max(p[1], -rz), rz))                 # noqa: E731
    n = len(outline)
    for k in range(n):
        a, b = outline[k], outline[(k + 1) % n]
        if abs(a[0] - b[0]) + abs(a[1] - b[1]) < 1e-9:
            continue
        pa, pb = clampf(a), clampf(b)
        pts = [(a[0], y, a[1]), (b[0], y, b[1]), (pb[0], y, pb[1])] + ([(pa[0], y, pa[1])] if pa != pb else [])
        shell_quad(m, pts, Y)
    ze = rz - 0.030
    troughs = P.lid_troughs()                   # (the picture's wear follows the same channels)
    xs = sorted({-rx, rx} | {t[0] for t in troughs} | {t[1] for t in troughs})
    zs = sorted({-rz, rz, -ze, ze, -0.105, 0.105})
    for x0, x1 in zip(xs, xs[1:]):
        for z0, z1 in zip(zs, zs[1:]):
            cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
            if any(t[0] < cx < t[1] and t[2] < cz < t[3] for t in troughs):
                continue
            shell_quad(m, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], Y)
    depth, b = 0.011, 0.009
    for x0, x1, z0, z1 in troughs:
        top = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        bot = [(x0 + b, z0 + b), (x1 - b, z0 + b), (x1 - b, z1 - b), (x0 + b, z1 - b)]
        shell_quad(m, [(p[0], y - depth, p[1]) for p in bot], Y)
        for q in range(4):
            qq = (q + 1) % 4
            mid = np.array(((top[q][0] + top[qq][0]) / 2 - (x0 + x1) / 2, 0.0, (top[q][1] + top[qq][1]) / 2 - (z0 + z1) / 2))
            mid = np.array((mid[0] if q in (1, 3) else 0.0, 0.0, mid[2] if q in (0, 2) else 0.0))
            shell_quad(m, [(top[q][0], y, top[q][1]), (top[qq][0], y, top[qq][1]), (bot[qq][0], y - depth, bot[qq][1]), (bot[q][0], y - depth, bot[q][1])],
                       unit(-unit(mid) + Y))
    # the placard's recess between the short channels
    shell_box(m, [0.0, y + 0.0008, 0.0], 0.085, 0.0008, 0.070, cham=0.002)


def foam_quad(m, pts, out):
    out = np.asarray(out, float)
    ids = [m.addf(p) for p in pts]

    def f(p):
        p = np.asarray(p, float)
        a, b = (p[0], p[2]) if abs(out[1]) > 0.5 else ((p[0], p[1] * 2) if abs(out[2]) > 0.5 else (p[2], p[1] * 2))
        return uv("foam", min(max(a / 1.3 + 0.5, 0.0), 1.0), min(max(b / 0.8 + 0.5, 0.0), 1.0))
    m.quad(ids, TEX, out, False, [f(p) for p in pts], MAT)


def foam_slab(m, x0, x1, y0, y1, z0, z1, faces="tsnewb"):
    """A block of foam; `faces` says which sides are drawn: top, south (-z), north, east (+x), west, bottom."""
    if "t" in faces:
        foam_quad(m, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], Y)
    if "b" in faces:
        foam_quad(m, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], -Y)
    if "s" in faces:
        foam_quad(m, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], -Z)
    if "n" in faces:
        foam_quad(m, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], Z)
    if "e" in faces:
        foam_quad(m, [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], X)
    if "w" in faces:
        foam_quad(m, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], -X)


def lid_foam(m, y, ix, iz, detail):
    """The lid's foam, seen from below: a sheet with the two wheels' round impressions pressed into it."""
    half, r, deep = PACK_X, 0.258, 0.012
    n = 32 if detail else 16
    for s in (-1, 1):
        cx = s * PACK_X
        for k in range(n):
            t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n

            def sq(t):
                c, q = math.cos(t), math.sin(t)
                f = half / max(abs(c), abs(q))
                return (cx + c * f, y, q * f)
            ring = lambda t, rr, yy: (cx + rr * math.cos(t), yy, rr * math.sin(t))        # noqa: E731
            foam_quad(m, [ring(t0, r, y), ring(t1, r, y), sq(t1), sq(t0)], -Y)
            foam_quad(m, [ring(t0, r - 0.014, y + deep), ring(t1, r - 0.014, y + deep), ring(t1, r, y), ring(t0, r, y)],
                      -np.array((math.cos((t0 + t1) / 2), 0.0, math.sin((t0 + t1) / 2))) * 0.65 - Y)
            foam_quad(m, [(cx, y + deep, 0.0), ring(t1, r - 0.014, y + deep), ring(t0, r - 0.014, y + deep)], -Y)
    for x0, x1, z0, z1 in ((-ix, -2 * half, -iz, iz), (2 * half, ix, -iz, iz), (-2 * half, 2 * half, -iz, -half), (-2 * half, 2 * half, half, iz)):
        foam_quad(m, [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], -Y)


# ---- the Hardigg chests' own fittings (2026-12-04: "this hardigg case should share the same characteristics of the
# existing hardiggs we have, mostlly the handles"). The sprung handle in its moulded pocket and the butterfly latch
# are built by the code that builds the chests' (tools/build_hardigg_fittings.py, with the modelling kit of the
# chest's source package) and wear the chests' fittings picture and material.
HARDIGG_SOURCE = os.environ.get("ACME_HARDIGG_SOURCE")      # the unpacked acme_medchest_b2.zip, its acme_medchest_b2 folder
HARDIGG_PREFIX = "acm_extended\\data\\medical_chest\\hardigg\\"
FTEX, FMAT = HARDIGG_PREFIX + "fittings_co.paa", HARDIGG_PREFIX + "fittings.rvmat"
POCKET_DEPTH = 0.022                   # the chests' side handles lie in pockets this deep (POCKET)
POCKET_HALF = 0.066
HANDLE_X = (-0.245, 0.245)             # the two handles of the front wall; one more in the middle of each end
HANDLE_AT_Y = 0.078                    # a handle's frame: its hinge block above, its grip hanging below
_KIT = []


def hardigg():
    """(build_hardigg_fittings, the chest's modelling kit)."""
    if not _KIT:
        if not HARDIGG_SOURCE or not (Path(HARDIGG_SOURCE) / "acme_medchest_src/build/mc_kit.py").is_file():
            raise SystemExit("The case's handles and latches need the Hardigg chest's source package: unpack "
                             "acme_medchest_b2.zip and set ACME_HARDIGG_SOURCE to its acme_medchest_b2 folder, the one "
                             "that holds acme_medchest_src/build/mc_kit.py (it is %s)" % (HARDIGG_SOURCE or "not set"))
        import build_hardigg_fittings as fittings
        from build_medical_chest_inserts import load_source
        _io, kit, _geo = load_source(Path(HARDIGG_SOURCE))
        _KIT.extend((fittings, kit))
    return _KIT


def fitting_frame(origin, normal):
    """(origin, across, along, out) of a fitting on an upright wall: along is up, and across x along = out as numbers,
    so that a part comes out wound as the kit made it."""
    n = np.asarray(normal, float)
    return (tuple(np.asarray(origin, float)), tuple(np.cross(Y, n)), tuple(Y), tuple(n))


def fitting(m, inst, parts, wanted=lambda role: True):
    """The parts of one fitting [(part, material, role, smoothing angle)] set in its frame, each face with the UV the
    chests give it on their fittings atlas (build_hardigg_fittings.fit)."""
    F, K = hardigg()
    frame = inst["frame"]
    for part, stem, role, smooth in parts:
        if not wanted(role):
            continue
        part.place(*frame)
        mesh = K.Mesh()
        mesh.add(part, stem, "", smooth=smooth)
        verts, normals, faces, _sharp = K.bake(mesh)
        verts = np.asarray(verts, float)
        for f in faces:
            pts = verts[f["v"]]
            out = np.mean([normals[i] for i in f["n"]], axis=0)
            local = F._local(frame, pts)
            nl = F._local((np.zeros(3),) + tuple(frame[1:]), out[None])[0]
            # (the game's axes are left-handed: seen from outside, a part made in these frames is the mirror of the
            # kit's. Its picture is turned with it, as the chests do for their mirrored fittings, so the moulded
            # lettering reads: seen in game 2026-12-04, it was back to front)
            local, nl = local * (-1, 1, 1), nl * (-1, 1, 1)
            if inst["cls"] == "latch" and stem == "blackmetal" and nl[2] < 0.3:
                x, y, w, h = F.PLAIN
                uvs = [((x + F.PAD + min(max(a / F.PLAIN_SPAN + 0.5, 0), 1) * (w - 2 * F.PAD)) / F.ATLAS,
                        (y + F.PAD + min(max(b / F.PLAIN_SPAN + 0.5, 0), 1) * (h - 2 * F.PAD)) / F.ATLAS)
                       for a, b in (local[:, :2] + local[:, 2:3] * (0.5, 0.5))]
            else:
                if inst["cls"] == "handle" and abs(nl[0]) > 0.8 and abs(local[:, 0].mean()) > 0.036:
                    theirs = F.tile_uv("handle_side", "handle_side", np.stack([local[:, 1], local[:, 2] - inst["floor"]], 1))
                else:
                    theirs = F.plan_uv(inst, local, nl)
                uvs = [(a, 1 - b) for a, b in theirs]        # (theirs count v from the picture's foot)
            ids = [m.addf(p) for p in pts]
            m.quad(ids, FTEX, out, smooth > 40, uvs, FMAT)


def handle_spots():
    hx, hz = CASE_L / 2, CASE_W / 2
    return [((x, HANDLE_AT_Y, -hz), -Z) for x in HANDLE_X] + [((s * hx, HANDLE_AT_Y, 0.0), X * s) for s in (-1, 1)]


def handle_pockets():
    """The pockets moulded into the base's walls for the handles: for shell_ring, by side, (from, to, y0, y1) along
    each wall's straight run as round_rect walks it."""
    hx, hz = CASE_L / 2, CASE_W / 2
    box = lambda a: (a - POCKET_HALF, a + POCKET_HALF, 0.012, PART_Y - 0.0305)           # noqa: E731
    return {"front": [box(hx - CASE_R - x) for x in HANDLE_X], "right": [box(hz - CASE_R)], "left": [box(hz - CASE_R)]}


def hardigg_handles(m, detail):
    F, K = hardigg()
    level = 1 if detail else 3
    floor = F.HANDLE_SINK[0] - F.POCKET[0]
    for i, (at, n) in enumerate(handle_spots()):
        origin = np.asarray(at, float) - F.HANDLE_SINK[0] * np.asarray(n, float)
        inst = dict(cls="handle", tile="handle_%d" % (i % 2), frame=fitting_frame(origin, n), floor=floor)
        parts = [(p, "blackplastic", "", s) for p, s in F.handle_parts(K, level, floor)]
        if detail:                                           # the backing plate on the pocket's floor
            u0, v0, u1, v1 = F.PLATE
            parts.append((K.box((u0, v0, floor - 0.0004), (u1, v1, floor + 0.0016), omit=("-z",)), "blackmetal", "", 35.0))
        fitting(m, inst, parts)


def hardigg_latches(m, detail, which):
    """The three butterfly latches over the seam of the front wall. which: "lid" (the strike, which rides on the
    lid), "base" (what is fixed to the base) or "moving" (the rest: selections latch_1..3, turned down to open)."""
    F, K = hardigg()
    level = 1 if detail else 3
    for i, x in enumerate(LATCH_X):
        inst = dict(cls="latch", tile="latch_%d" % (i % 2), frame=fitting_frame((x, PART_Y, -CASE_W / 2 - 0.010), -Z))
        start = len(m.pts)
        fitting(m, inst, F.latch_parts(K, level), lambda role: role == which if which in ("lid", "base") else role not in ("lid", "base"))
        if which == "moving":
            select(m, "latch_%d" % (i + 1), start)


def holed_wall(m, p0, p1, y0, y1, nrm, holes, depth):
    """A straight run of wall from p0 to p1 (x, z) between two heights, with rectangular pockets sunk into it."""
    a, b = np.array((p0[0], 0.0, p0[1])), np.array((p1[0], 0.0, p1[1]))
    length = float(np.linalg.norm(b - a))
    along = (b - a) / length
    at = lambda s, h, d=0.0: a + along * s + Y * h - nrm * d                             # noqa: E731
    cuts = sorted({0.0, length} | {s for hole in holes for s in hole[:2]})
    rows = sorted({y0, y1} | {min(max(h, y0), y1) for hole in holes for h in hole[2:]})
    for s0, s1 in zip(cuts, cuts[1:]):
        for h0, h1 in zip(rows, rows[1:]):
            if s1 - s0 < 1e-9 or h1 - h0 < 1e-9:
                continue
            cs, ch = (s0 + s1) / 2, (h0 + h1) / 2
            if any(hole[0] < cs < hole[1] and hole[2] < ch < hole[3] for hole in holes):
                continue
            shell_quad(m, [at(s0, h0), at(s1, h0), at(s1, h1), at(s0, h1)], nrm)
    for s0, s1, h0, h1 in holes:
        h0, h1 = max(h0, y0), min(h1, y1)
        shell_quad(m, [at(s0, h0, depth), at(s1, h0, depth), at(s1, h1, depth), at(s0, h1, depth)], nrm)
        shell_quad(m, [at(s0, h0), at(s1, h0), at(s1, h0, depth), at(s0, h0, depth)], Y)
        shell_quad(m, [at(s0, h1), at(s1, h1), at(s1, h1, depth), at(s0, h1, depth)], -Y)
        shell_quad(m, [at(s0, h0), at(s0, h1), at(s0, h1, depth), at(s0, h0, depth)], along)
        shell_quad(m, [at(s1, h0), at(s1, h1), at(s1, h1, depth), at(s1, h0, depth)], -along)


def packed(m, detail):
    """What lies in the case: the folded frame flat on the foam, the two wheels side by side on it (three selections)."""
    start = len(m.pts)
    for sign in (-1, 1):
        side_frame(m, sign, detail, FOLD_Z, True)
        clamp(m, sign * RAIL, AXLE_Z, sign, False, top=FOLD_POST)
        clamp(m, sign * RAIL, FOLD_Z, sign, False)
    cross_members(m, detail, FOLD_Z, True)
    # standing folded it is x across, y up, z thick: laid down, its length runs along the case
    move(m, start, lambda p: (p[1] - FOLD_TOP / 2, PACK_FLOOR + 0.027 + (p[2] - AXLE_Z), p[0]))
    select(m, "packed_frame", start)
    for sign, name in ((-1, "packed_l"), (1, "packed_r")):
        start = len(m.pts)
        wheel(m, [0.0, 0.0, 0.0], detail, X)
        move(m, start, lambda p, s=sign: (s * PACK_X + p[2], PACK_WHEEL_Y + p[0], p[1]))
        select(m, name, start)


def carrying_case(m, detail):
    per = 5 if detail else 3
    hx, hz = CASE_L / 2, CASE_W / 2
    ix, iz = hx - WALL, hz - WALL
    front = (X, -Z, Y)                                  # a lump on the front wall: across, out, up
    # ---- the base: floor, wall, the thick rim it closes on
    shell_ring(m, 0.0, 0.012, -0.014, 0.0, per, closed_bottom=True)
    shell_ring(m, 0.012, PART_Y - 0.030, 0.0, 0.0, per, holes=handle_pockets())
    shell_ring(m, PART_Y - 0.030, PART_Y - 0.024, 0.0, 0.010, per)
    shell_ring(m, PART_Y - 0.024, PART_Y - 0.002, 0.010, 0.010, per)
    shell_ring(m, PART_Y - 0.002, PART_Y, 0.010, 0.006, per)
    rim_o, rim_i = round_rect(hx + 0.006, hz + 0.006, CASE_R + 0.006, per), round_rect(ix, iz, CASE_R - WALL, per)
    for k in range(len(rim_o)):
        kk = (k + 1) % len(rim_o)
        shell_quad(m, [(rim_o[k][0], PART_Y, rim_o[k][1]), (rim_o[kk][0], PART_Y, rim_o[kk][1]), (rim_i[kk][0], PART_Y, rim_i[kk][1]), (rim_i[k][0], PART_Y, rim_i[k][1])], Y)
    # the foam: a floor, and a border cut to the folded frame
    top = PART_Y - 0.010
    wx, wz = FOLD_TOP / 2 + 0.018, RAIL + 0.078
    for k in range(len(rim_i)):
        kk = (k + 1) % len(rim_i)
        mid = np.array(((rim_i[k][0] + rim_i[kk][0]) / 2, 0.0, (rim_i[k][1] + rim_i[kk][1]) / 2))
        shell_quad(m, [(rim_i[k][0], top, rim_i[k][1]), (rim_i[kk][0], top, rim_i[kk][1]), (rim_i[kk][0], PART_Y, rim_i[kk][1]), (rim_i[k][0], PART_Y, rim_i[k][1])], -unit(mid))
    foam_slab(m, -ix, ix, 0.012, PACK_FLOOR, -iz, iz, "t")
    foam_slab(m, -ix, -wx, PACK_FLOOR, top, -iz, iz, "te")
    foam_slab(m, wx, ix, PACK_FLOOR, top, -iz, iz, "tw")
    foam_slab(m, -wx, wx, PACK_FLOOR, top, -iz, -wz, "tn")
    foam_slab(m, -wx, wx, PACK_FLOOR, top, wz, iz, "ts")
    # the moulded ribs each side of a latch, the two handles and the valve on the front wall, a handle at each end
    for x in LATCH_X:
        for e in (-1, 1):
            shell_box(m, [x + e * 0.046, (0.020 + PART_Y - 0.036) / 2, -hz - 0.004], 0.011, 0.005, (PART_Y - 0.056) / 2, cham=0.004, ax=front)
        shell_box(m, [x, PART_Y - 0.040, -hz - 0.005], 0.030, 0.005, 0.016, cham=0.003, ax=front)     # the latch's pad
    hardigg_handles(m, detail)
    hardigg_latches(m, detail, "base")
    turned(m, [(0.0, 0.0), (0.017, 0.0), (0.017, 0.004), (0.012, 0.007), (0.0, 0.007)], [0.0, 0.046, -hz], -Z, 12, "black", up=Y)
    turned(m, [(0.0, 0.007), (0.004, 0.007), (0.004, 0.0085), (0.0, 0.0085)], [0.0, 0.046, -hz], -Z, 8, "steel", up=Y)
    packed(m, detail)
    # ---- the lid (one selection: it swings on the hinges at the back)
    start = len(m.pts)
    lt = CASE_H
    shell_ring(m, PART_Y, PART_Y + 0.002, 0.006, 0.010, per)
    shell_ring(m, PART_Y + 0.002, PART_Y + 0.024, 0.010, 0.010, per)
    shell_ring(m, PART_Y + 0.024, PART_Y + 0.030, 0.010, 0.0, per)
    shell_ring(m, PART_Y + 0.030, lt - 0.014, 0.0, 0.0, per)
    shell_ring(m, lt - 0.014, lt, 0.0, -0.014, per)
    lid_top(m, lt, per)
    # the stacking lugs on the lid's front and back edges, the ribs each side of a latch, the label
    for x in (-0.300, 0.300):
        for sz in (-1, 1):
            shell_box(m, [x, lt + 0.005, sz * (hz - 0.040)], 0.085, 0.005, 0.022, cham=0.012)
    for x in LATCH_X:
        for e in (-1, 1):
            shell_box(m, [x + e * 0.046, (PART_Y + 0.036 + lt - 0.024) / 2, -hz - 0.004], 0.011, 0.005, (lt - PART_Y - 0.060) / 2, cham=0.004, ax=front)
    plate(m, [-0.245, (PART_Y + lt) / 2 + 0.012, -hz], Y, 0.150, 0.017, (0.014, 0.766, 0.986, 0.986), -Z, lift=0.0015)
    # the lid's foam with the wheels' impressions, its inner wall and the rim's underside
    fy = PACK_WHEEL_Y + 0.018                       # (the tyres press a few millimetres into it)
    lid_foam(m, fy, ix, iz, detail)
    lid_i = round_rect(ix, iz, CASE_R - WALL, per)
    for k in range(len(lid_i)):
        kk = (k + 1) % len(lid_i)
        mid = np.array(((lid_i[k][0] + lid_i[kk][0]) / 2, 0.0, (lid_i[k][1] + lid_i[kk][1]) / 2))
        shell_quad(m, [(lid_i[k][0], PART_Y, lid_i[k][1]), (lid_i[kk][0], PART_Y, lid_i[kk][1]), (lid_i[kk][0], fy, lid_i[kk][1]), (lid_i[k][0], fy, lid_i[k][1])], -unit(mid))
        shell_quad(m, [(rim_o[k][0], PART_Y, rim_o[k][1]), (rim_o[kk][0], PART_Y, rim_o[kk][1]), (lid_i[kk][0], PART_Y, lid_i[kk][1]), (lid_i[k][0], PART_Y, lid_i[k][1])], -Y)
    # the latches' keepers and the hinges ride on the lid
    for x in LATCH_X:
        shell_box(m, [x, PART_Y + 0.041, -hz - 0.005], 0.030, 0.005, 0.017, cham=0.003, ax=front)
    hardigg_latches(m, detail, "lid")
    for x in (-0.400, 0.0, 0.400):
        tube(m, [[x - 0.045, PART_Y + 0.004, hz + 0.013], [x + 0.045, PART_Y + 0.004, hz + 0.013]], 0.0065, 8, "black")
    select(m, "lid", start)
    hardigg_latches(m, detail, "moving")


# ==== the shadow volumes =========================================================================================
# B419 fix: the carrier and case were written with only the two visual levels (both "lodnoshadow" = 1, RES_PROPS),
# a geometry level of a few blocks and the memory level: no shadow volume at all. The engine had nothing proper to
# cast a shadow with, and what showed on the ground was the blocky outline of the geometry boxes (the wheels as
# 0.36 m x 0.5 m slabs). A shadow volume (resolution 10000) is written here from the same drawing: every tube, bar
# and block that is big enough to matter becomes a closed, flat-shaded, untextured prism with its points shared, so
# each edge has exactly two faces; wires, bolts, labels, springs and webbing are left out. The wheels are a closed
# tyre ring, a hub drum and their ten spokes, so the spokes' shadows show between them. The selections model.cfg
# drives (working_frame, folded_frame, wheel_l/r, brake_l/r, jaw_*) are kept, so the shadow folds, hides and turns
# with the model.
SV_RES = 1e4
SV_MIN_R = 0.0075          # thinner round parts cast no shadow volume
SV_MIN_BAR = 0.005         # nor bars thinner than this both ways


def sv_prism(m, ra, rb, axis_a, axis_b):
    """A closed prism between two rings of points (same count, same turn): sides and two fanned caps."""
    k = len(ra)
    ia = [m.addf(p) for p in ra]
    ib = [m.addf(p) for p in rb]
    ca, cb = np.mean(ra, axis=0), np.mean(rb, axis=0)
    for j in range(k):
        jj = (j + 1) % k
        out = (ra[j] + ra[jj] + rb[j] + rb[jj]) / 4 - (ca + cb) / 2
        m.quad([ia[j], ia[jj], ib[jj]], "", out, False)
        m.quad([ia[j], ib[jj], ib[j]], "", out, False)
    for j in range(1, k - 1):
        m.quad([ia[0], ia[j], ia[j + 1]], "", -axis_a, False)
        m.quad([ib[0], ib[j], ib[j + 1]], "", axis_b, False)


def sv_tube(m, pts, r, sides=8, *args, **kw):
    if r < SV_MIN_R:
        return
    pts = [np.asarray(p, float) for p in pts]
    n = 6 if r < 0.02 else 8
    for a, b in zip(pts, pts[1:]):
        if np.linalg.norm(b - a) < 1e-4:
            continue
        ax, u, w = axes(b - a)
        ring = [math.cos(2 * math.pi * j / n) * u + math.sin(2 * math.pi * j / n) * w for j in range(n)]
        sv_prism(m, [a + d * r for d in ring], [b + d * r for d in ring], ax, ax)


def sv_bar(m, a, b, hw, hd, region="paint", side=None, *args, **kw):
    if hw < SV_MIN_BAR and hd < SV_MIN_BAR:
        return
    a, b = np.asarray(a, float), np.asarray(b, float)
    if np.linalg.norm(b - a) < 1e-4:
        return
    ax, u, w = axes(b - a, side)
    sec = [(hw, hd), (hw, -hd), (-hw, -hd), (-hw, hd)]
    sv_prism(m, [a + u * su + w * sw for su, sw in sec], [b + u * su + w * sw for su, sw in sec], ax, ax)


def sv_ring(m, c, a, u, w, r0, r1, x0, x1, n):
    """A closed hoop about axis a: radii r0..r1, from x0 to x1 along the axis."""
    prof = [(r0, x0), (r1, x0), (r1, x1), (r0, x1)]
    ids = [[m.addf(c + a * x + (math.cos(2 * math.pi * j / n) * u + math.sin(2 * math.pi * j / n) * w) * r) for j in range(n)] for r, x in prof]
    outs = [-a, None, a, None]                      # (None: out along the radius, + on the outer face, - on the inner)
    for i in range(4):
        ii = (i + 1) % 4
        for j in range(n):
            jj = (j + 1) % n
            rad = math.cos(2 * math.pi * (j + 0.5) / n) * u + math.sin(2 * math.pi * (j + 0.5) / n) * w
            out = outs[i] if outs[i] is not None else (rad if i == 1 else -rad)
            m.quad([ids[i][j], ids[i][jj], ids[ii][jj]], "", out, False)
            m.quad([ids[i][j], ids[ii][jj], ids[ii][j]], "", out, False)


def sv_wheel(m, c, detail, axis=X):
    c = np.asarray(c, float)
    a, u, w = axes(axis, Y)
    sv_ring(m, c, a, u, w, 0.186, WHEEL_R, -0.027, 0.027, 20)
    ring = [math.cos(2 * math.pi * j / 10) * u + math.sin(2 * math.pi * j / 10) * w for j in range(10)]
    sv_prism(m, [c - a * 0.026 + d * 0.060 for d in ring], [c + a * 0.026 + d * 0.060 for d in ring], a, a)
    for k in range(5):
        base = 2 * math.pi * k / 5 + math.pi / 2
        for s in (-1, 1):
            t0, t1 = base + s * 0.26, base + s * 0.185
            sv_bar(m, c + (math.cos(t0) * u + math.sin(t0) * w) * 0.054, c + (math.cos(t1) * u + math.sin(t1) * w) * 0.190, 0.0100, 0.0125, side=a)


def shadow_of(draw):
    """`draw`, with the parts swapped for their shadow prisms (the drawing functions are looked up at call time)."""
    def run(m, detail):
        g = globals()
        saved = {k: g[k] for k in ("tube", "bar", "turned", "bolt", "plate", "strap", "spring", "wheel", "shaded", "cap_screw", "slab")}
        g.update(tube=sv_tube, bar=sv_bar, wheel=sv_wheel, turned=lambda *a, **k: None, bolt=lambda *a, **k: None,
                 plate=lambda *a, **k: None, strap=lambda *a, **k: None, spring=lambda *a, **k: None,
                 shaded=lambda *a, **k: None, cap_screw=lambda *a, **k: None, slab=lambda *a, **k: None)
        try:
            draw(m, False)
        finally:
            g.update(saved)
    return run


def case_shadow(m, detail):
    """The case shut: its base and its lid (selection "lid", so the shadow opens with it)."""
    hx, hz = CASE_L / 2, CASE_W / 2
    sv_bar(m, [0, 0.0, 0], [0, PART_Y, 0], hx, hz, side=X)
    start = len(m.pts)
    sv_bar(m, [0, PART_Y, 0], [0, CASE_H, 0], hx, hz, side=X)
    select(m, "lid", start)


# ==== writing ====================================================================================================
def build(name, draw):
    levels = []
    for res, detail in ((1, True), (3, False)):
        m = PModel()
        draw(m, detail)
        levels.append(m.level(res, RES_PROPS))
    sv = PModel()
    (shadow_of(frame) if name == "wheel_carrier" else case_shadow)(sv, False)
    levels.append(sv.level(SV_RES, {"autocenter": "0"}))
    geom = PModel()
    if name == "wheel_carrier":
        blocks = [([s * RAIL, 0.44, z], [0.025, 0.43, 0.029]) for s in (-1, 1) for z in (REAR_Z, AXLE_Z)]
        blocks += [([s * WHEEL_X, WHEEL_R, AXLE_Z], [0.024, WHEEL_R - 0.001, 0.18]) for s in (-1, 1)]
        blocks += [([0, 0.55, AXLE_Z], [0.24, 0.02, 0.02])]
        mem = {"chest_actions": [0, 0.56, 0], "frame_point": [0, 0.56, 0], "rail_seat": [0, SEAT_Y, SEAT_Z], "handle_actions": [0, HANDLE_Y + 0.02, HANDLE_Z + 0.08]}
        bones = {}
        for s, k in ((-1, "l"), (1, "r")):
            mem["axle_" + k + "0"] = [s * 0.30, WHEEL_R, AXLE_Z]
            mem["axle_" + k + "1"] = [s * 0.35, WHEEL_R, AXLE_Z]
            # v13: the brake's three moving pivots, each as two points along x at the pin (the crank's P, the link
            # plates' Q, which rides on the crank: its points are in the crank's selection too, and the support bar's F)
            for nm, (u, v) in (("brake_axis_", BRK_P), ("brake_link_axis_", BRK_Q), ("brake_arm_axis_", BRK_F)):
                mem[nm + k + "0"] = [s * RAIL - 0.01, v, AXLE_Z + u]
                mem[nm + k + "1"] = [s * RAIL + 0.01, v, AXLE_Z + u]
                if nm == "brake_link_axis_":
                    bones[nm + k + "0"] = bones[nm + k + "1"] = "brake_" + k
            for z, j in ((FRONT_SHOE, "f"), (REAR_SHOE, "b")):
                for dz, h in ((-0.03, "0"), (0.03, "1")):
                    mem["pivot_" + k + j + h] = [s * (CLAMP_X + PIN_OUT), SEAT_Y - PIN_DOWN, z + dz]
        mass = 19.05
    else:
        bones = {}
        blocks = [([0, CASE_H / 2, 0], [CASE_L / 2, CASE_H / 2, CASE_W / 2])]
        mem = {"chest_actions": [0, PART_Y + 0.03, -CASE_W / 2 + 0.015], "frame_point": [0, 0.13, -0.10], "wheel_l_point": [-PACK_X, PACK_WHEEL_Y, 0],
               "wheel_r_point": [PACK_X, PACK_WHEEL_Y, 0], "hinge0": [-0.52, PART_Y + 0.004, CASE_W / 2 + 0.013], "hinge1": [0.52, PART_Y + 0.004, CASE_W / 2 + 0.013]}
        for i, x in enumerate(LATCH_X):
            mem["latch%da" % (i + 1)] = [x - 0.02, PART_Y - 0.034, -CASE_W / 2 - 0.016]
            mem["latch%db" % (i + 1)] = [x + 0.02, PART_Y - 0.034, -CASE_W / 2 - 0.016]
        mass = 25.4
    for i, (c, h) in enumerate(blocks):
        start = len(geom.pts)
        geom.roundbox(np.array(c, float), Z, Y, h[2], h[0], h[1], "", 12)
        select(geom, "Component%02d" % (i + 1), start)
    levels.append(geom.level(1e13, {"autocenter": "0"}, [mass / len(geom.pts)] * len(geom.pts)))
    points = memory(mem, bones)
    for key in mem:
        if key.endswith(("0", "a")):
            end = key[:-1] + ("1" if key.endswith("0") else "b")
            if end in mem:
                points["weights"][key[:-1]] = points["weights"][key] | points["weights"][end]
    levels.append(points)
    write(OUT / (name + ".p3d"), levels)
    from talon_carrier_finish import finish
    finish(OUT / (name + ".p3d"))
    print("wrote %s.p3d: %d / %d faces, shadow volume %d faces" % (name, len(levels[0]["faces"]), len(levels[1]["faces"]), len(levels[2]["faces"])))


def main():
    hardigg()                       # (stops here without the chest's package, before either model is written)
    OUT.mkdir(exist_ok=True)
    if "--no-pictures" not in sys.argv:
        P.build(OUT / "data", PREFIX)
    build("wheel_carrier", frame)
    build("wheel_case", carrying_case)


if __name__ == "__main__":
    main()
