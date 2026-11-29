"""The oxygen cylinders, drawn by script from the user's reference photographs (2026-11-28: "both must be dimensionally
accurate and have textures and look worn enough to look like they've been around, but not rusted", "making the regulator
true to life", "focus heavily on small details, real dimensions, colors"):

  addons/acm_extended/models/acme_o2_dcyl.p3d   the D (M15) aluminium cylinder: 4.38 in (111.3 mm) across, 16.5 in
                                                (419 mm) without its valve, 425 l
  addons/acm_extended/models/acme_o2_m9.p3d     the M9 ("C") cylinder: the same 4.38 in across, 10.9 in (277 mm), 255 l
  addons/acm_extended/data/o2/*                 their pictures and materials (tools/o2_tank_textures.py)

Each: a brushed aluminium body with a green painted shoulder and the stamped ring of markings in it, the chrome CGA 870
post valve (collar, wrench hex, the 22 mm post with its outlet port and the two index pin holes under it, the safety
plug, the gland nut and the toggle handle), and a green anodised click-style regulator on it: the yoke round the post
with its T-handle screw, the 1.5 in gauge in its black boot, the black fluted flow knob with its ring of numbers, and the
hose barb.

As acme_o2_dcyl.p3d was before: the cylinder lies along the model's z, the valve at +z, on the ground under its middle
(the origin). The gauge faces up (+y), the regulator's body runs to -x (knob) with the T-handle at +x, the hose barb
points back along the cylinder (-z). Memory point "o2_barb" is the barb's tip, where the BVM's oxygen tubing starts.

Seen from the gauge's side with the valve up (as in the photographs) +x is to the right: the knob is on the left and the
T-handle on the right, and the writing on the body reads from the knob towards the yoke.

  python tools/build_o2_tanks.py [--prefix acm_extended\\data\\o2\\] [--out <folder>] [--no-pictures]
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pocket_bvm import PModel, write, memory, unit, col, RES_PROPS      # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "addons/acm_extended/models"
DATA = ROOT / "addons/acm_extended/data/o2"
PREFIX = "acm_extended\\data\\o2\\"

X, Y, Z = np.array((1.0, 0, 0)), np.array((0, 1.0, 0)), np.array((0, 0, 1.0))

# ---- the cylinders (aluminium, DOT-3AL: the M15 "D" and the M9 "C" share one diameter) ------------------------------
CYL_R = 0.05563                 # 4.38 in across
TANKS = {
    "d": dict(file="acme_o2_dcyl.p3d", length=0.4191, litres=425, mark="M15", tare="5.3"),
    "m9": dict(file="acme_o2_m9.p3d", length=0.2769, litres=255, mark="M9", tare="3.7"),
}
BASE_CORNER = 0.012             # the rounded edge the cylinder stands on
DOME_H = 0.054                  # the shoulder: an ellipse this high over the end of the wall ...
NECK_R = 0.0150                 # ... into the neck, 30 mm across,
NECK_FILLET = 0.008
NECK_LEN = 0.012                # ... this long over the fillet
PAINT_BELOW = 0.004             # the green paint ends this far below where the shoulder begins
STAMP_UP = 0.027                # the ring of stamped markings, this far up the shoulder

# ---- the CGA 870 post valve (heights over the rim of the neck) ------------------------------------------------------
V_COLLAR = (0.0132, 0.0, 0.004)             # radius, from, to
V_HEX = (0.0150, 0.004, 0.013)              # across the corners 30 mm (26 mm across the flats)
V_POST0, V_POST1 = 0.016, 0.060
POST_HALF = 0.0111                          # the post is 22.2 mm (7/8 in) square
POST_CHAMFER = 0.0028
PORT_H = 0.040                              # the outlet port's middle; the regulator's axis
PIN_DROP, PIN_SIDE = 0.0143, 0.00635        # the two oxygen index pins: 9/16 in under the port, 1/4 in to each side
V_GLAND = (0.0098, 0.060, 0.067)            # the gland nut, across the corners
V_STEM = (0.0040, 0.067, 0.076)
# ---- the regulator (from the port: +y to the gauge, -x along the body) ----------------------------------------------
YOKE_X = (-0.016, 0.026)                    # the yoke's outside
YOKE_HOLE_X = (-0.0118, 0.0145)             # the opening the post stands in
YOKE_HALF_Y, YOKE_HOLE_Y = 0.019, 0.0122
YOKE_HALF_Z = 0.013
BODY_R = 0.019                              # the body: 38 mm (1.5 in) across
BODY_X = (0.016, 0.064)                     # from the yoke to the knob, along -x
RING_X = (0.064, 0.072)                     # the knob's smooth ring with the numbers
KNOB_X = (0.072, 0.0845)                    # its fluted grip
KNOB_R = 0.0205
GAUGE_X = 0.040                             # the gauge's middle along -x
GAUGE_R = 0.0185                            # the dial (37 mm of a 1.5 in gauge)
GAUGE_BOOT_R = 0.0232
GAUGE_Y = (0.0215, 0.0465)                  # the boot's back and front over the body's axis
DIAL_Y = 0.0432
BARB_X = 0.050
BARB_TIP = 0.046                            # the barb's tip this far from the body's axis, along -z
TEE_X = 0.047                               # the T-bar on the screw
TEE_HALF = 0.031

# ---- the pictures: one for each cylinder's skin, one for all the hardware ------------------------------------------
ATLAS = 2048
REGIONS = {                                 # in the hardware picture, pixels (x0, y0, x1, y1)
    "dial": (0, 0, 1024, 1024),
    "body": (1024, 0, 1536, 1024),          # u along the body from the knob to the yoke, v round it from the gauge
    "ring": (1536, 0, 1664, 1024),          # the knob's numbers: u along the knob, v round it
    "post0": (1664, 0, 1856, 512),          # the post's faces, v from the top down: -x (the port),
    "post1": (1856, 0, 2048, 512),          # +x (the screw's dimple),
    "post2": (1664, 512, 1856, 1024),       # +y (the safety plug's side),
    "post3": (1856, 512, 2048, 1024),       # -y
    "anod": (0, 1024, 512, 1536),           # green anodised aluminium
    "chrome": (512, 1024, 1024, 1536),
    "black": (1024, 1024, 1536, 1536),      # the knob and the gauge's boot
    "brass": (1536, 1024, 2048, 1536),
    "steel": (0, 1536, 512, 2048),          # the zinc plated screw: its threads run across v
    "bar": (512, 1536, 1024, 2048),         # plain plated steel
}
MARGIN = 6


def hw_uv(region, fu, fv, margin=MARGIN):
    x0, y0, x1, y1 = REGIONS[region]
    return ((x0 + margin + fu * (x1 - x0 - 2 * margin)) / ATLAS, (y0 + margin + fv * (y1 - y0 - 2 * margin)) / ATLAS)


GLASS = col(0.40, 0.42, 0.42, 0.20)
DARK = col(0.015, 0.015, 0.015)


class Look:
    """Which pictures and materials a model's faces name."""

    def __init__(self, tank, prefix):
        self.skin = prefix + "o2_%s_co.paa" % tank
        self.skin_mat = prefix + "o2_%s.rvmat" % tank
        self.hw = prefix + "o2_hw_co.paa"
        self.hw_mat = prefix + "o2_hw.rvmat"


# ==== shapes =========================================================================================================
def rev(m, prof, origin, axis, up, sides, tex, mat="", uv=None, uvp=None, rmod=None, th0=0.0, smooth=True):
    """A surface of revolution with pictures. prof [(r, h)] runs with its outside on the right (r to the right, h up).
    uv(i, f): the picture's point for profile point i at the fraction f round (0 at "up", 1 back at it);
    uvp(p): the same from the point itself."""
    a = unit(axis)
    U = np.asarray(up, float)
    U = unit(U - a * (U @ a))
    V = np.cross(a, U)
    prof = np.asarray(prof, float)
    k = len(prof)
    ids, outs, pts = [], [], []
    for i in range(k):
        d = prof[min(i + 1, k - 1)] - prof[max(i - 1, 0)]
        nr, nh = d[1], -d[0]
        ring, oring, pring = [], [], []
        apex = prof[i][0] < 1e-9
        for j in range(sides):
            t = th0 + 2 * math.pi * j / sides
            rad = math.cos(t) * U + math.sin(t) * V
            r = prof[i][0] if rmod is None else rmod(prof[i][0], prof[i][1], t)
            p = origin + a * prof[i][1] + rad * r
            ring.append(ring[0] if (apex and j) else m.addf(p))
            oring.append(rad * nr + a * nh)
            pring.append(p)
        ids.append(ring); outs.append(oring); pts.append(pring)
    for i in range(k - 1):
        for j in range(sides):
            jj = (j + 1) % sides
            cs = [(i, j, j), (i, jj, j + 1), (i + 1, jj, j + 1), (i + 1, j, j)]
            out = sum(outs[a_][b_] for a_, b_, _ in cs)
            quv = None
            if uv is not None:
                quv = [uv(a_, c_ / sides) for a_, b_, c_ in cs]
            elif uvp is not None:
                quv = [uvp(pts[a_][b_]) for a_, b_, _ in cs]
            m.quad([ids[a_][b_] for a_, b_, _ in cs], tex, out, smooth, quv, mat)


def prism(m, loop, origin, eu, ev, ew, h0, h1, tex, mat="", side_uv=None, cap_uv=None, caps=(True, True), smooth=False):
    """A prism: the loop [(a, b)] in the plane of eu and ev, pushed along ew from h0 to h1.
    side_uv(k, fa, fh): the picture's point on side k (from loop point k to k + 1), fa along it, fh from h0 to h1;
    cap_uv(a, b): on the two ends."""
    loop = [np.asarray(q, float) for q in loop]
    n = len(loop)
    c2 = np.mean(loop, axis=0)

    def at(q, h):
        return origin + eu * q[0] + ev * q[1] + ew * h
    shared = [[m.addf(at(q, h)) for q in loop] for h in (h0, h1)] if smooth else None
    for k in range(n):
        q0, q1 = loop[k], loop[(k + 1) % n]
        mid = (q0 + q1) / 2 - c2
        e = q1 - q0
        nrm2 = np.array((e[1], -e[0]))
        if nrm2 @ mid < 0:
            nrm2 = -nrm2
        out = eu * nrm2[0] + ev * nrm2[1]
        if smooth:
            ids = [shared[0][k], shared[0][(k + 1) % n], shared[1][(k + 1) % n], shared[1][k]]
        else:
            ids = [m.addf(at(q0, h0)), m.addf(at(q1, h0)), m.addf(at(q1, h1)), m.addf(at(q0, h1))]
        quv = [side_uv(k, 0, 0), side_uv(k, 1, 0), side_uv(k, 1, 1), side_uv(k, 0, 1)] if side_uv else None
        m.quad(ids, tex, out, smooth, quv, mat)
    for h, s, want in ((h0, -1, caps[0]), (h1, 1, caps[1])):
        if not want:
            continue
        cid = m.addf(at(c2, h))
        rim = [m.addf(at(q, h)) for q in loop]
        for k in range(n):
            q0, q1 = loop[k], loop[(k + 1) % n]
            quv = [cap_uv(*c2), cap_uv(*q0), cap_uv(*q1)] if cap_uv else None
            m.quad([cid, rim[k], rim[(k + 1) % n]], tex, ew * s, False, quv, mat)


def ngon(r, n, th0=0.0):
    return [(r * math.cos(th0 + 2 * math.pi * k / n), r * math.sin(th0 + 2 * math.pi * k / n)) for k in range(n)]


def rounded_rect(x0, x1, y0, y1, r, per_corner):
    """Anticlockwise, from the +x +y corner."""
    out = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        for a in np.linspace(a0, a0 + 90, per_corner + 1):
            out.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    return out


def rod(m, p0, p1, r, sides, tex, mat, uv, ends=(True, True), round_end=0.0):
    """A round bar from p0 to p1. uv(fu round, fv along)."""
    a = p1 - p0
    length = np.linalg.norm(a)
    a = a / length
    up = Y if abs(a @ Y) < 0.9 else X
    e = min(round_end, r * 0.9, length / 2)
    prof = []
    if ends[0]:
        prof += [(0.0, 0.0)] + ([(r - e, 0.0)] if e else [])
    prof += [(r, e), (r, length - e)]
    if ends[1]:
        prof += ([(r - e, length)] if e else []) + [(0.0, length)]
    if e:
        rev(m, prof, p0, a, up, sides, tex, mat, uv=lambda i, f: uv(f, prof[i][1] / length))
    else:
        if ends[0]:
            rev(m, [(0.0, 0.0), (r, 0.0)], p0, a, up, sides, tex, mat, uv=lambda i, f: uv(f, 0.0), smooth=False)
        rev(m, [(r, 0.0), (r, length)], p0, a, up, sides, tex, mat, uv=lambda i, f: uv(f, float(i)))
        if ends[1]:
            rev(m, [(r, length), (0.0, length)], p0, a, up, sides, tex, mat, uv=lambda i, f: uv(f, 1.0), smooth=False)


# ==== the cylinder ===================================================================================================
def cylinder_profile(length, q=1.0):
    """[(r, h)] from the middle of the base up to the rim of the neck (h over the ground it stands on), in two pieces:
    the skin, and the flat top of the neck."""
    R = CYL_R
    n = max(3, int(round(8 * q)))
    pts = [(0.0, 0.0046), (0.012, 0.0043), (0.024, 0.0033), (0.034, 0.0017), (0.040, 0.0005), (R - BASE_CORNER, 0.0)]
    for a in np.linspace(0, math.pi / 2, n + 1)[1:]:
        pts.append((R - BASE_CORNER + BASE_CORNER * math.sin(a), BASE_CORNER - BASE_CORNER * math.cos(a)))
    # the shoulder's height over the end of the wall, to place that end
    r1 = NECK_R + NECK_FILLET
    t1 = math.acos(r1 / R)
    h1 = DOME_H * math.sin(t1)
    s = (NECK_R - r1) / (-R * math.sin(t1))
    hc = h1 + s * DOME_H * math.cos(t1)
    top = hc + NECK_FILLET * 0.75 + NECK_LEN
    hs = length - top
    # the wall: a ring at the paint's edge and a few more, so the long faces stay near square enough to light well
    wall = max(2, int(round(6 * q)))
    for h in np.linspace(BASE_CORNER, hs, wall + 1)[1:]:
        pts.append((R, float(h)))
    nd = max(5, int(round(18 * q)))
    for t in np.linspace(0, t1, nd + 1)[1:]:
        pts.append((R * math.cos(t), hs + DOME_H * math.sin(t)))
    p1, c, p2 = np.array((r1, hs + h1)), np.array((NECK_R, hs + hc)), np.array((NECK_R, hs + hc + NECK_FILLET * 0.75))
    nf = max(2, int(round(5 * q)))
    for u in np.linspace(0, 1, nf + 1)[1:]:
        b = (1 - u) ** 2 * p1 + 2 * u * (1 - u) * c + u * u * p2
        pts.append((float(b[0]), float(b[1])))
    pts += [(NECK_R, length - 0.0036), (NECK_R + 0.0013, length - 0.0028), (NECK_R + 0.0013, length - 0.0006),
            (NECK_R + 0.0007, length)]
    return pts, [(NECK_R + 0.0007, length), (0.0085, length)], hs


def profile_table(length):
    """For the painter: the skin's profile, finely, with the distance along it from the neck's rim."""
    pts, _, hs = cylinder_profile(length, 6.0)
    p = np.array(pts)[::-1]                               # from the rim down to the middle of the base
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    return dict(r=p[:, 0], h=p[:, 1], s=d, total=float(d[-1]), wall_top=hs, length=length)


def build_cylinder(m, tank, look, q):
    length = TANKS[tank]["length"]
    skin, top, hs = cylinder_profile(length, q)
    table = profile_table(length)
    O = np.array((0.0, CYL_R, -length / 2))
    sides = max(12, int(72 * q) // 4 * 4)
    # the distance along the skin of each profile point, for v (0 at the neck's rim, 1 at the middle of the base)
    sk = np.array(skin)
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(sk, axis=0), axis=1))])
    vs = 1.0 - d / d[-1]
    # round: f = 0 underneath (the seam on the ground), the middle of the picture on top; u grows towards +x there
    rev(m, skin, O, Z, Y, sides, look.skin, look.skin_mat, uv=lambda i, f: (1.0 - f, float(vs[i])), th0=math.pi)
    rev(m, top, O, Z, Y, sides, look.skin, look.skin_mat, uv=lambda i, f: (1.0 - f, 0.001), th0=math.pi, smooth=False)
    return table


# ==== the valve and the regulator ====================================================================================
def build_valve(m, N, look, q):
    """N: the middle of the neck's rim."""
    hw, mat = look.hw, look.hw_mat
    rs = max(10, int(40 * q) // 2 * 2)

    # the collar that sits on the neck, the wrench hex, the waist under the post
    prof = [(0.0090, 0.0), (V_COLLAR[0], 0.0), (V_COLLAR[0], V_COLLAR[2] - 0.0006), (V_COLLAR[0] - 0.0006, V_COLLAR[2])]
    rev(m, prof, N, Z, Y, rs, hw, mat, uv=lambda i, f: hw_uv("chrome", f, 0.05 + 0.05 * i))
    hexl = ngon(V_HEX[0], 6, math.pi / 6)
    prism(m, hexl, N, X, Y, Z, V_HEX[1], V_HEX[2], hw, mat,
          side_uv=lambda k, fa, fh: hw_uv("chrome", 0.1 + 0.13 * k + 0.12 * fa, 0.30 + 0.2 * fh),
          cap_uv=lambda a, b: hw_uv("chrome", 0.5 + a / 0.04, 0.75 + b / 0.04))
    prof = [(0.0128, V_HEX[2]), (0.0124, V_HEX[2] + 0.0012), (0.0124, V_POST0)]
    rev(m, prof, N, Z, Y, rs, hw, mat, uv=lambda i, f: hw_uv("chrome", f, 0.55 + 0.04 * i))
    # the post: a 22.2 mm square with its corners taken off
    a, c = POST_HALF, POST_CHAMFER
    loop = [(a, a - c), (a - c, a), (-(a - c), a), (-a, a - c), (-a, -(a - c)), (-(a - c), -a), (a - c, -a), (a, -(a - c))]
    # sides: 0 corner, 1 = +y, 2 corner, 3 = -x (port), 4 corner, 5 = -y, 6 corner, 7 = +x (dimple)
    face = {1: "post2", 3: "post0", 5: "post3", 7: "post1"}

    def post_uv(k, fa, fh):
        if k in face:
            # Seen from outside with the valve up, each of these sides runs from the right to the left (on the +y
            # face +x is to the right, and the loop goes round against the clock seen from the valve's top).
            return hw_uv(face[k], 1.0 - fa, 1.0 - fh, margin=3)
        return hw_uv("chrome", 0.02 + 0.03 * fa + 0.1 * k, 0.1 + 0.8 * fh)
    prism(m, loop, N, X, Y, Z, V_POST0, V_POST1, hw, mat, side_uv=post_uv,
          cap_uv=lambda a_, b_: hw_uv("chrome", 0.5 + a_ / 0.05, 0.5 + b_ / 0.05))
    # the safety plug on the +y side, low: a small brass hex with its vent
    sp = N + Y * POST_HALF + Z * (V_POST0 + 0.0045)
    prism(m, ngon(0.0052, 6), sp, X, Z, Y, 0.0, 0.0034, hw, mat,
          side_uv=lambda k, fa, fh: hw_uv("brass", 0.1 + 0.12 * k + 0.1 * fa, 0.2 + 0.2 * fh),
          cap_uv=lambda a_, b_: hw_uv("brass", 0.5 + a_ / 0.03, 0.7 + b_ / 0.03), caps=(False, True))
    rev(m, [(0.0016, 0.0035), (0.0, 0.0035)], sp, Y, Z, 8, DARK, smooth=False)
    # the gland nut and the stem
    prism(m, ngon(V_GLAND[0], 6, 0.0), N, X, Y, Z, V_GLAND[1], V_GLAND[2], hw, mat,
          side_uv=lambda k, fa, fh: hw_uv("chrome", 0.1 + 0.13 * k + 0.12 * fa, 0.05 + 0.15 * fh),
          cap_uv=lambda a_, b_: hw_uv("chrome", 0.5 + a_ / 0.04, 0.25 + b_ / 0.04))
    prof = [(V_STEM[0], V_STEM[1]), (V_STEM[0], V_STEM[2])]
    rev(m, prof, N, Z, Y, max(8, rs // 2), hw, mat, uv=lambda i, f: hw_uv("chrome", f, 0.4 + 0.1 * i))
    # the toggle handle (B410: "improve the toggle handle in the top of the O2 tank to look more realistic", the
    # user's photo of 2026-11-28; before, a flat tapering bar on a hub): a hub on the stem with a fork, a cross pin
    # through it, and on the pin a turned, polished lever: a short barrel between the fork's cheeks, a waist, and a
    # long swelling grip with a rounded end, 6 cm long, out to the T-handle's side and raised 20 degrees
    hub0, hub1 = 0.0695, 0.0795
    prof = [(0.0, hub0), (0.0068, hub0), (0.0078, hub0 + 0.001), (0.0078, hub1 - 0.001), (0.0068, hub1), (0.0, hub1)]
    rev(m, prof, N, Z, Y, rs, hw, mat, uv=lambda i, f: hw_uv("chrome", f, 0.6 + 0.05 * i))
    pivot = N + Z * (hub1 + 0.0060)
    for y0, y1 in ((0.0066, 0.0088), (-0.0088, -0.0066)):
        prism(m, rounded_rect(-0.0058, 0.0058, hub1 - 0.0006, hub1 + 0.0122, 0.0034, max(2, int(4 * q))), N, X, Z, Y, y0, y1, hw, mat,
              side_uv=lambda k, fa, fh: hw_uv("chrome", 0.3 + 0.02 * (k % 20) + 0.02 * fa, 0.8 + 0.1 * fh),
              cap_uv=lambda a_, b_: hw_uv("chrome", 0.5 + 8 * a_, 0.5 + 8 * (b_ - 0.085)), smooth=False)
    rod(m, pivot - Y * 0.0100, pivot + Y * 0.0100, 0.0024, max(8, rs // 2), hw, mat, lambda fu, fv: hw_uv("bar", fu, 0.2 + 0.6 * fv),
        round_end=0.0008)
    d = unit(X * math.cos(math.radians(20)) + Z * math.sin(math.radians(20)))
    lever = [(0.0, -0.0068), (0.0050, -0.0068), (0.0060, -0.0056), (0.0060, 0.0058), (0.0050, 0.0082), (0.0039, 0.0125),
             (0.0037, 0.0170), (0.0041, 0.0230), (0.0052, 0.0320), (0.0064, 0.0410), (0.0071, 0.0470), (0.0072, 0.0505),
             (0.0067, 0.0545), (0.0054, 0.0578), (0.0032, 0.0600), (0.0, 0.0608)]
    rev(m, lever, pivot, d, Y, max(10, rs), hw, mat, uv=lambda i, f: hw_uv("chrome", 0.05 + 0.9 * f, 0.05 + 0.9 * (lever[i][1] + 0.0068) / 0.0676))


def build_regulator(m, P, look, q):
    """P: the outlet port's middle on the cylinder's axis."""
    hw, mat = look.hw, look.hw_mat
    rs = max(12, int(56 * q) // 4 * 4)
    # ---- the yoke: a frame round the post, the same piece of green aluminium as the body
    npc = max(2, int(6 * q))
    outer = rounded_rect(YOKE_X[0], YOKE_X[1], -YOKE_HALF_Y, YOKE_HALF_Y, 0.0045, npc)
    inner = rounded_rect(YOKE_HOLE_X[0], YOKE_HOLE_X[1], -YOKE_HOLE_Y, YOKE_HOLE_Y, 0.0015, npc)
    bevel = 0.0012
    small = rounded_rect(YOKE_X[0] + bevel, YOKE_X[1] - bevel, -YOKE_HALF_Y + bevel, YOKE_HALF_Y - bevel, 0.0035, npc)

    def ring(loop, z):
        return [P + X * a + Y * b + Z * z for a, b in loop]

    def anod(p, seam=False):
        d = p - P
        return hw_uv("anod", 0.5 + (d[0] - 0.005) / 0.062 + d[2] / 0.25, 0.5 + d[1] / 0.062 + d[2] / 0.09)
    T = YOKE_HALF_Z
    cen = P + X * ((YOKE_X[0] + YOKE_X[1]) / 2)
    radial = lambda p: (p - cen) - Z * ((p - cen) @ Z)                                         # noqa: E731
    m.grid(np.array([ring(outer, -T + bevel), ring(outer, T - bevel)]), hw, radial, uvf=anod, mat=mat)
    m.grid(np.array([ring(outer, T - bevel), ring(small, T)]), hw, lambda p: radial(p) * 0.3 + Z * 0.02, uvf=anod, mat=mat, smooth=False)
    m.grid(np.array([ring(outer, -T + bevel), ring(small, -T)]), hw, lambda p: radial(p) * 0.3 - Z * 0.02, uvf=anod, mat=mat, smooth=False)
    m.grid(np.array([ring(small, T), ring(inner, T)]), hw, lambda p: Z, uvf=anod, mat=mat, smooth=False)
    m.grid(np.array([ring(small, -T), ring(inner, -T)]), hw, lambda p: -Z, uvf=anod, mat=mat, smooth=False)
    m.grid(np.array([ring(inner, -T), ring(inner, T)]), hw, lambda p: -radial(p), uvf=anod, mat=mat)
    # ---- the body, round, along -x: chamfer, the long side with the writing, a groove, chamfer
    b0, b1 = BODY_X
    span = b1 - b0

    def body_uv(prof):
        return lambda i, f: hw_uv("body", min(max((b1 - prof[i][1]) / span, 0.0), 1.0), f, margin=0)
    prof = [(BODY_R - 0.0012, b0), (BODY_R, b0 + 0.0012), (BODY_R, b1 - 0.0052), (BODY_R - 0.0009, b1 - 0.0046),
            (BODY_R - 0.0009, b1 - 0.0036), (BODY_R, b1 - 0.0030), (BODY_R, b1 - 0.0010), (BODY_R - 0.0010, b1)]
    rev(m, prof, P, -X, Y, rs, hw, mat, uv=body_uv(prof))
    # (its end towards the yoke shows above and below the yoke, which is thinner than the body is round)
    rev(m, [(0.0, b0), (BODY_R - 0.0012, b0)], P, -X, Y, rs, hw, mat, uv=lambda i, f: hw_uv("anod", f, 0.05 + 0.4 * i), smooth=False)
    # ---- the knob: the ring with the numbers, then the fluted grip, its face
    r0, r1 = RING_X
    rev(m, [(BODY_R - 0.0010, b1), (BODY_R - 0.0010, r0 + 0.0004), (KNOB_R - 0.0012, r0 + 0.0004)], P, -X, Y, rs, hw, mat,
        uv=lambda i, f: hw_uv("black", f, 0.02 * i), smooth=False)
    rprof = [(KNOB_R - 0.0012, r0 + 0.0004), (KNOB_R - 0.0012, r1)]
    rev(m, rprof, P, -X, Y, rs, hw, mat, uv=lambda i, f: hw_uv("ring", 1.0 - i, f, margin=0))
    flutes = 30
    ks = flutes * (4 if q >= 0.9 else 2) if q > 0.3 else rs
    k0, k1 = KNOB_X

    def flute(r, h, t):
        if q <= 0.3 or not (k0 + 0.0008 < h < k1 - 0.0012):
            return r
        return r - 0.0011 * (0.5 - 0.5 * math.cos(flutes * t)) ** 1.5
    kprof = [(KNOB_R - 0.0012, r1), (KNOB_R, k0 + 0.0006), (KNOB_R, k0 + 0.0010), (KNOB_R, k0 + 0.0045), (KNOB_R, k1 - 0.0045),
             (KNOB_R, k1 - 0.0014), (KNOB_R - 0.0012, k1)]
    rev(m, kprof, P, -X, Y, ks, hw, mat, rmod=flute, uv=lambda i, f: hw_uv("black", f, 0.1 + 0.1 * i))
    rev(m, [(KNOB_R - 0.0012, k1), (KNOB_R - 0.0040, k1 + 0.0006), (0.0075, k1 + 0.0006)], P, -X, Y, rs, hw, mat,
        uv=lambda i, f: hw_uv("black", f, 0.8 + 0.05 * i), smooth=False)
    rev(m, [(0.0075, k1 + 0.0006), (0.0075, k1 - 0.0008), (0.0, k1 - 0.0008)], P, -X, Y, max(8, rs // 2), hw, mat,
        uv=lambda i, f: hw_uv("black", f, 0.9 + 0.03 * i), smooth=False)
    # ---- the gauge: a brass stem out of the body, the black boot, the dial under its lens
    gc = P - X * GAUGE_X
    gs = max(12, int(48 * q) // 4 * 4)
    prism(m, ngon(0.0060, 6), gc, X, Z, Y, BODY_R - 0.002, GAUGE_Y[0] + 0.001, hw, mat,
          side_uv=lambda k, fa, fh: hw_uv("brass", 0.1 + 0.12 * k + 0.1 * fa, 0.5 + 0.2 * fh), caps=(False, False))
    g0, g1 = GAUGE_Y
    BR = GAUGE_BOOT_R
    boot = [(0.0, g0), (BR - 0.0030, g0), (BR - 0.0008, g0 + 0.0012), (BR, g0 + 0.0034), (BR, g1 - 0.0050), (BR - 0.0006, g1 - 0.0016),
            (BR - 0.0022, g1), (GAUGE_R + 0.0012, g1), (GAUGE_R + 0.0004, g1 - 0.0010), (GAUGE_R + 0.0004, DIAL_Y + 0.0002)]
    rev(m, boot, gc, Y, Z, gs, hw, mat, uv=lambda i, f: hw_uv("black", f, 0.3 + 0.04 * i))

    def dial_uv(p):
        d = p - gc
        return hw_uv("dial", 0.5 + d[0] / (2 * GAUGE_R), 0.5 - d[2] / (2 * GAUGE_R), margin=10)
    rev(m, [(GAUGE_R + 0.0004, DIAL_Y), (0.0, DIAL_Y)], gc, Y, Z, gs, hw, mat, uvp=dial_uv, smooth=False)
    rev(m, [(GAUGE_R + 0.0004, g1 - 0.0012), (GAUGE_R * 0.6, g1 - 0.0005), (0.0, g1 - 0.0003)], gc, Y, Z, gs, GLASS)
    # ---- the hose barb, back along the cylinder: a brass hex out of the body, the plated barbed stem
    bb = P - X * BARB_X
    prism(m, ngon(0.0058, 6), bb, X, Y, -Z, BODY_R - 0.0025, BODY_R + 0.0062, hw, mat,
          side_uv=lambda k, fa, fh: hw_uv("brass", 0.1 + 0.12 * k + 0.1 * fa, 0.05 + 0.2 * fh),
          cap_uv=lambda a_, b_: hw_uv("brass", 0.5 + a_ / 0.03, 0.4 + b_ / 0.03), caps=(False, True))
    z0 = BODY_R + 0.0062
    bprof = [(0.0036, z0), (0.0036, z0 + 0.0020), (0.0024, z0 + 0.0030)]
    step = (BARB_TIP - 0.0016 - (z0 + 0.0030)) / 3
    for k in range(3):
        zz = z0 + 0.0030 + step * k
        bprof += [(0.0024, zz + step * 0.25), (0.0033, zz + step * 0.35), (0.0024, zz + step * 0.98)]
    bprof += [(0.0026, BARB_TIP - 0.0008), (0.0022, BARB_TIP), (0.0013, BARB_TIP)]
    nb = len(bprof)
    rev(m, bprof, bb, -Z, Y, max(8, int(20 * q)), hw, mat, uv=lambda i, f: hw_uv("chrome", f, 0.05 + 0.9 * i / (nb - 1)))
    rev(m, [(0.0013, BARB_TIP), (0.0013, BARB_TIP - 0.004), (0.0, BARB_TIP - 0.004)], bb, -Z, Y, 8, DARK, smooth=False)
    # ---- the T-handle: the threaded screw through the yoke's end onto the post, its hub and the cross bar
    ts = max(8, int(20 * q))
    rod(m, P + X * (POST_HALF - 0.0006), P + X * (TEE_X - 0.004), 0.0040, ts, hw, mat,
        lambda fu, fv: hw_uv("steel", fu, fv), ends=(False, False))
    hubp = [(0.0, TEE_X - 0.0062), (0.0052, TEE_X - 0.0062), (0.0060, TEE_X - 0.0052), (0.0060, TEE_X + 0.0052),
            (0.0052, TEE_X + 0.0062), (0.0, TEE_X + 0.0062)]
    rev(m, hubp, P, X, Y, ts, hw, mat, uv=lambda i, f: hw_uv("bar", f, 0.1 + 0.1 * i))
    td = unit(Z * math.cos(math.radians(32)) + Y * math.sin(math.radians(32)))
    tc = P + X * TEE_X
    rod(m, tc - td * TEE_HALF, tc + td * TEE_HALF, 0.0031, ts, hw, mat, lambda fu, fv: hw_uv("bar", fu, 0.3 + 0.6 * fv),
        round_end=0.0018)
    return bb - Z * BARB_TIP


def build(tank, q, prefix):
    m = PModel()
    look = Look(tank, prefix)
    length = TANKS[tank]["length"]
    build_cylinder(m, tank, look, q)
    N = np.array((0.0, CYL_R, length / 2))
    build_valve(m, N, look, q)
    barb = build_regulator(m, N + Z * PORT_H, look, q)
    return m, barb


def model(tank, out, prefix):
    m1, barb = build(tank, 1.0, prefix)
    levels = [m1.level(1.0, RES_PROPS), build(tank, 0.5, prefix)[0].level(2.0, RES_PROPS),
              build(tank, 0.25, prefix)[0].level(3.0, RES_PROPS), memory({"o2_barb": barb})]
    path = Path(out) / TANKS[tank]["file"]
    write(path, levels)
    print("wrote %s: %d / %d / %d faces, o2_barb %s" % (path.name, len(levels[0]["faces"]), len(levels[1]["faces"]),
                                                        len(levels[2]["faces"]), np.round(barb, 4).tolist()))
    return barb


# ==== the inventory pictures =========================================================================================
ITEM_FILES = {"d": "acme_o2_dcyl_item.p3d", "m9": "acme_o2_m9_item.p3d"}


def model_item(tank, out, prefix):
    """The same tank for an item class of CfgWeapons (the empty tanks). Put down, such an item lies with its model's
    z up (measured in game, 2026-11-28: the tank's own model, which lies along z, stood on its end there), so here
    the cylinder lies along x on the plane z = 0, the gauge to +z. Two levels: it is only ever seen on the ground."""
    levels = []
    for q, res in ((0.5, 1.0), (0.25, 3.0)):
        m = build(tank, q, prefix)[0]
        # the tank's own (x, y, z) becomes (z, x, y) here; points are kept as (x, z, y) inside
        m.pts = [np.array((p[1], p[2], p[0])) for p in m.pts]
        levels.append(m.level(res, RES_PROPS))
    path = Path(out) / ITEM_FILES[tank]
    write(path, levels)
    print("wrote %s: %d / %d faces" % (path.name, len(levels[0]["faces"]), len(levels[1]["faces"])))


def render_icon(tank, png_dir, size=256, over=4, yaw=-24.0, pitch=9.0, metres=0.535):
    """The standing cylinder, the gauge towards the viewer and a little turned, drawn from the model and its pictures
    with a small z-buffer: an RGBA image. Both cylinders at one scale, so the M9 is the shorter one in the list."""
    from PIL import Image
    m, _ = build(tank, 1.0, "x" + chr(92))
    P = np.array(m.pts)[:, [0, 2, 1]]
    L = TANKS[tank]["length"]
    P = P - np.array((0.0, CYL_R, -L / 2))                  # the middle of the base at the origin, z up the cylinder
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    # the viewer in front of the gauge (+y), z up, x to the right; turned about z, then looking down a little
    right = np.array((cy, sy, 0.0))
    fwd0 = np.array((sy, -cy, 0.0))
    up = np.array((0.0, 0.0, 1.0)) * cp + (-fwd0) * sp * -1.0
    fwd = fwd0 * cp - np.array((0.0, 0.0, 1.0)) * sp
    up = np.cross(right, fwd) * -1.0 if (np.cross(right, fwd) @ np.array((0, 0, 1.0))) < 0 else np.cross(right, fwd)
    S = size * over
    k = S / metres
    sx = P @ right * k + S / 2
    sy_ = S * 0.965 - (P @ up) * k
    sz = P @ fwd
    faces = [f if len(f) == 5 else (f[0], f[1], f[2], None, "") for f in m.faces]
    pin = np.array(m.pts)
    smooth = np.zeros((len(P), 3))
    flat = []
    for ids, tex, is_smooth, uv, mat in faces:
        q = pin[ids]
        c = np.cross(q[1] - q[0], q[2] - q[0])
        if len(ids) == 4:
            c = c + np.cross(q[2] - q[0], q[3] - q[0])
        c = c[[0, 2, 1]]
        flat.append(c / (np.linalg.norm(c) or 1.0))
        if is_smooth:
            for i in ids:
                smooth[i] += c
    smooth /= np.maximum(np.linalg.norm(smooth, axis=1), 1e-12)[:, None]
    pics = {}

    def picture(tex):
        if tex.startswith("#("):
            v = [float(x) for x in tex[tex.index("color(") + 6:].split(",")[:4]]
            return None, np.array(v[:3]) * 2.0, v[3], None
        name = tex.split(chr(92))[-1][:-4]
        if name not in pics:
            a = np.asarray(Image.open(Path(png_dir) / (name + ".png")).convert("RGB"), np.float32) / 255.0
            b = np.asarray(Image.open(Path(png_dir) / (name[:-3] + "_smdi.png")).convert("RGB").resize(a.shape[1::-1]), np.float32) / 255.0
            pics[name] = (a, b)
        return pics[name][0], None, 1.0, pics[name][1]
    img = np.zeros((S, S, 3), np.float32)
    cov = np.zeros((S, S), np.float32)
    zb = np.full((S, S), 1e9, np.float32)
    light = unit(right * -0.45 + up * 0.55 - fwd * 0.70)
    half = unit(light - fwd)
    for fi, (ids, tex, is_smooth, uv, mat) in enumerate(faces):
        tx, base, alpha, sm = picture(tex if isinstance(tex, str) else tex.decode())
        if alpha < 0.9 or flat[fi] @ fwd > 0.02:
            continue
        for a, b, c in ([(0, 1, 2)] if len(ids) == 3 else [(0, 1, 2), (0, 2, 3)]):
            tri = [ids[a], ids[b], ids[c]]
            xs, ys, zs = sx[tri], sy_[tri], sz[tri]
            x0, x1 = int(max(math.floor(xs.min()), 0)), int(min(math.ceil(xs.max()), S - 1))
            y0, y1 = int(max(math.floor(ys.min()), 0)), int(min(math.ceil(ys.max()), S - 1))
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-12:
                continue
            w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            w2 = 1 - w0 - w1
            z = w0 * zs[0] + w1 * zs[1] + w2 * zs[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            hit = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4) & (z < sub)
            if not hit.any():
                continue
            if is_smooth:
                n = (w0[..., None] * smooth[tri[0]] + w1[..., None] * smooth[tri[1]] + w2[..., None] * smooth[tri[2]])
                n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
            else:
                n = np.broadcast_to(flat[fi], gx.shape + (3,))
            spec_k, gloss_k = 0.25, 0.4
            if tx is not None and uv is not None:
                uu = w0 * uv[a][0] + w1 * uv[b][0] + w2 * uv[c][0]
                vv = w0 * uv[a][1] + w1 * uv[b][1] + w2 * uv[c][1]
                hh, ww = tx.shape[:2]
                iy, ix = np.clip((vv * hh).astype(int), 0, hh - 1), np.clip((uu * ww).astype(int), 0, ww - 1)
                colour = tx[iy, ix] * 2.3
                spec_k, gloss_k = sm[iy, ix, 1], sm[iy, ix, 2]
            else:
                colour = np.broadcast_to(base, gx.shape + (3,))
            diff = np.clip(n @ light, 0, 1)
            rim = np.clip(n @ unit(right * 0.8 + up * 0.2 - fwd * 0.3), 0, 1)
            sp_ = np.clip(n @ half, 0, 1) ** (10 + 90 * gloss_k) * spec_k * 1.1
            out = colour * (0.42 + 0.62 * diff + 0.14 * rim)[..., None] + sp_[..., None]
            sub[hit] = z[hit]
            img[y0:y1 + 1, x0:x1 + 1][hit] = out[hit]
            cov[y0:y1 + 1, x0:x1 + 1][hit] = 1.0
    rgba = np.dstack([np.clip(img, 0, 1), cov])
    return Image.fromarray((rgba * 255).astype(np.uint8), "RGBA").resize((size, size), Image.LANCZOS)


def icons(png_dir, ui_dir, png_only=False):
    import shutil
    import subprocess
    hemtt = shutil.which("hemtt")
    for tank, name in (("d", "oxygentank_ca"), ("m9", "oxygentank_m9_ca")):
        im = render_icon(tank, png_dir)
        png = Path(png_dir) / (name + ".png")
        im.save(png)
        if png_only or hemtt is None:
            continue
        paa = Path(ui_dir) / (name + ".paa")
        paa.unlink(missing_ok=True)
        subprocess.run([hemtt, "utils", "paa", "convert", str(png), str(paa)], check=True, stdout=subprocess.DEVNULL)
        print("wrote", paa.name)


def main():
    args = sys.argv[1:]
    prefix = args[args.index("--prefix") + 1] if "--prefix" in args else PREFIX
    out = Path(args[args.index("--out") + 1]) if "--out" in args else OUT
    data = Path(args[args.index("--data") + 1]) if "--data" in args else DATA
    out.mkdir(parents=True, exist_ok=True)
    if "--no-pictures" not in args:
        import tempfile
        import o2_tank_textures
        with tempfile.TemporaryDirectory() as tmp:
            o2_tank_textures.build(data, prefix, png_only="--png-only" in args, png_dir=tmp)
            # the inventory pictures, drawn from the models and the pictures just painted
            icons(tmp, ROOT / "addons/breathing/ui", png_only="--png-only" in args or "--out" in args)
    for tank in TANKS:
        model(tank, out, prefix)
        model_item(tank, out, prefix)


if __name__ == "__main__":
    main()
