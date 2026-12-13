"""The folded Talon II litter as it shows in and above the carrier (SPEC.md 2.6, L1..L8; section 6 "Litter above
the pocket"): pole caps, push buttons, tubes, the two hinge knuckles, the wrapped pack, its tongue, pole sleeves,
the litter's own wrap strap with its gloss buckle, and the litter band.

    python tools/talon_bag/parts/litter.py        writes work/parts/litter/*.png and prints counts and checks

For other parts (path length s round the pocket as in layout.pocket_plan, signed, + toward the wearer's left; real
height H):
    skin(s, h, off=0.0)       (A, D, H) on the OUTSIDE of the wrapped pack and of everything soft that lies on it
                              (pole sleeves, wrap strap, its tail, the litter band), off metres farther out along
                              the plan's outward direction. Valid for |s| <= layout.S_SEAM, h 0.150 .. top_edge(s).
    base(s, h, off=0.0)       the same without the things that lie on the pack (the bare mesh)
    strap_h(which, s)         the height of the middle line of retention strap "upper" / "lower" at s, as the dents
                              in the pack were made for
    lay(s0, s1, hc, width)    (path, out directions) for tbl.geo.Sweep: a strap's underside from s0 to s1 with its
                              middle at height hc (number or function of s), 0.4 mm clear of skin() over its width
    top_edge(s)               the height of the pack's rolled top edge at s
    S_SIDE_END                |s| where the pack's flat side ends and its rear corner turns away from the pocket
                              plan (the dark gap beside the back panel)

Hard parts are built in millimetres in their own frame and set down with tbl.solid.place.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import layout as L                                   # noqa: E402
from tbl import geo as G                             # noqa: E402
from tbl import solid as S                           # noqa: E402

MM = 0.001

# ---- numbers that are not in layout.py (SPEC.md section in brackets) -------------------------------------------
# hard parts
TUBE_R = L.TUBE_D / 2
CAP_N = 18                # sides of a turned cap
KN_W = L.KNUCKLE[1]       # [2.6 L3] head 55 along A
KN_L = L.KNUCKLE[0]       # and 100 along D
KN_TEETH = 5              # [region_front 9] "4 raised cross ridges (5 teeth seen end-on)"
KN_SLOT = 0.0045          # the slots between them (od front_top: slot about 0.6 of a tooth)
KN_PIN = (0.0, -0.0090)   # hinge pin (x along D from the knuckle's middle, z below its top)
KN_RIVET_R = 0.0042       # [2.6 L3] bright rivet dia 8
KN_SOCKET = 0.058         # the casting reaches this far below the knuckle top (black front_right: 55-60)
SLEEVE_TOP = {0: 0.4250, 1: 0.4460, 2: 0.4370, 3: 0.4240}   # [2.6 L4] 10-25 of bare tube under each collar; the
#                           bound sleeve tops round the knuckle tubes stand higher (black front_right, top crop)
COLLAR_T = 0.0012         # [4] binding tape folded over the sleeve tops


# ---- small tools -------------------------------------------------------------------------------------------------
def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _face(geo, ids, uv, mat):
    """A face whose uv island must not be mirrored: the uv is flipped in u if it comes out that way."""
    a = 0.0
    for k in range(len(uv)):
        (x0, y0), (x1, y1) = uv[k], uv[(k + 1) % len(uv)]
        a += x0 * y1 - x1 * y0
    if a < 0:
        uv = [(-u, v) for u, v in uv]
    geo.face(ids, uv, mat)


def _earclip(P):
    """Triangles (index triples, counter-clockwise) of a simple polygon given counter-clockwise as (n, 2)."""
    P = np.asarray(P, float)
    idx = list(range(len(P)))
    out = []

    def cross(o, a, b):
        return (P[a][0] - P[o][0]) * (P[b][1] - P[o][1]) - (P[a][1] - P[o][1]) * (P[b][0] - P[o][0])

    guard = 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        best = None
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if cross(a, b, c) <= 1e-14:
                continue
            ok = True
            for j in idx:
                if j in (a, b, c):
                    continue
                if cross(a, b, j) >= -1e-14 and cross(b, c, j) >= -1e-14 and cross(c, a, j) >= -1e-14:
                    ok = False
                    break
            if ok:
                # the fattest ear first keeps slivers out
                e = [np.linalg.norm(P[a] - P[b]), np.linalg.norm(P[b] - P[c]), np.linalg.norm(P[c] - P[a])]
                q = cross(a, b, c) / max(e) ** 2
                if best is None or q > best[0]:
                    best = (q, k)
        if best is None:
            break
        k = best[1]
        out.append((idx[k - 1], idx[k], idx[(k + 1) % len(idx)]))
        idx.pop(k)
    if len(idx) == 3:
        out.append(tuple(idx))
    return out


def _prism_y(geo, outline, y0, y1, mat, skip=(), ends=(True, True)):
    """A simple polygon [(x, z)] (counter-clockwise with x to the right and z up) pulled along local y from y0 to
    y1. skip: outline edges (by their first point's index) left open. Each wall and each end is a uv island."""
    O = np.asarray(outline, float)
    n = len(O)
    per = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(np.vstack([O, O[:1]]), axis=0), axis=1))]
    a = [geo.v((p[0], y0, p[1])) for p in O]
    b = [geo.v((p[0], y1, p[1])) for p in O]
    for k in range(n):
        if k in skip:
            continue
        k1 = (k + 1) % n
        _face(geo, (a[k], b[k], b[k1], a[k1]), ((per[k], y0), (per[k], y1), (per[k + 1], y1), (per[k + 1], y0)), mat)
    tris = _earclip(O)
    if ends[0]:
        for i, j, k in tris:                       # the y0 end looks toward -y: counter-clockwise in (x, z)
            _face(geo, (a[i], a[j], a[k]), (tuple(O[i]), tuple(O[j]), tuple(O[k])), mat)
    if ends[1]:
        for i, j, k in tris:
            _face(geo, (b[k], b[j], b[i]), (tuple(O[k]), tuple(O[j]), tuple(O[i])), mat)
    return geo


def _loft(geo, rings, mat, mats=None):
    """Rings of the same point count (each counter-clockwise seen from above, bottom ring first) joined by quads."""
    R = [np.asarray(r, float) for r in rings]
    n = len(R[0])
    mean = np.mean(R, axis=0)
    u = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(np.vstack([mean, mean[:1]]), axis=0), axis=1))]
    v = np.r_[0.0, np.cumsum([np.linalg.norm(b - a, axis=1).mean() for a, b in zip(R[:-1], R[1:])])]
    ids = [geo.vs(r) for r in R]
    for j in range(len(R) - 1):
        m = mats[j] if mats else mat
        for i in range(n):
            i1 = (i + 1) % n
            if v[j + 1] - v[j] < 1e-9:
                continue
            geo.face((ids[j][i], ids[j][i1], ids[j + 1][i1], ids[j + 1][i]),
                     ((u[i], v[j]), (u[i + 1], v[j]), (u[i + 1], v[j + 1]), (u[i], v[j + 1])), m)
    return ids


def _volume(geo):
    """Signed volume of a closed piece (positive: faces look outward)."""
    V = np.array(geo.verts)
    out = 0.0
    for f in geo.faces:
        p = V[list(f)]
        for k in range(1, len(f) - 1):
            out += p[0] @ np.cross(p[k], p[k + 1])
    return out / 6.0


# ---- hard parts ------------------------------------------------------------------------------------------------
def _cap_profile():
    """[2.6 L1] flange 47 x 12, neck 38 x 7, collar 40 x 48; z from the cap's top, metres."""
    rf, hf = L.CAP_FLANGE[0] / 2, L.CAP_FLANGE[1]
    rn, hn = L.CAP_NECK[0] / 2, L.CAP_NECK[1]
    rc, hc = L.CAP_COLLAR[0] / 2, L.CAP_COLLAR[1]
    zb = -(hf + hn + hc)
    return [(rc - 0.0008, zb), (rc, zb + 0.0008), (rc, -(hf + hn) - 0.0016), (rc - 0.0005, -(hf + hn) - 0.0004),
            (rn, -(hf + hn)), (rn, -hf - 0.0005), (rn + 0.0006, -hf), (rf - 0.0009, -hf), (rf, -hf + 0.0009),
            (rf, -0.0018), (rf - 0.0006, -0.0006), (rf - 0.0018, 0.0)]


def poles():
    """The four caps with their buttons, the eight tubes and the eight bound sleeve tops round them."""
    caps = G.Geo("litter_caps")
    btn = G.Geo("litter_buttons")
    tubes = G.Geo("litter_tubes")
    coll = G.Geo("litter_collars")
    prof = _cap_profile()
    cap_bottom = L.TOP_H + prof[0][1]
    kn_bottom = L.KNUCKLE_TOP_H - KN_SOCKET
    for side in (1, -1):
        for k, d in enumerate(L.POLE_D):
            a = side * L.POLE_A
            turn = 0.37 * (k + 1) * side                               # each part turned a little differently
            x = (math.cos(turn), math.sin(turn), 0.0)
            if k in (0, 3):
                c = S.lathe(G.Geo("c"), prof, "cap", n=CAP_N, cap_bottom=False)
                caps.add(S.place(c, (a, d, L.TOP_H), x, (0, 0, 1)))
                # [2.6 L2] button dia 10, 3 proud, 53 below the cap top; the front pair faces +D, the back pair
                # (never seen: behind the panel) the other way, as a quad-folded pole brings them
                rc = L.CAP_COLLAR[0] / 2
                # the back pair stands against the back panel (its face is 1 mm off the cap collars): pressed in
                pz = 1.0 if k == 3 else 0.2
                b = S.lathe(G.Geo("b"), [(0.0050, -0.0012), (0.0050, 0.0011 * pz), (0.0043, 0.0022 * pz),
                                         (0.0026, 0.0029 * pz), (0.0008, 0.0031 * pz)], "olive_btn", n=8,
                            cap_bottom=False)
                sg = 1.0 if k == 3 else -1.0
                btn.add(S.place(b, (a, d + sg * rc, L.TOP_H - L.BUTTON_DOWN), (1, 0, 0), (0, sg, 0)))
            top = cap_bottom + 0.0015 if k in (0, 3) else kn_bottom + 0.0005
            t = S.lathe(G.Geo("t"), [(TUBE_R, LID_H + 0.0008), (TUBE_R, top)], "olive", n=14, cap_bottom=False,
                        cap_top=False)
            tubes.add(S.place(t, (a, d, 0.0), x, (0, 0, 1)))
            st = SLEEVE_TOP[k] + (0.002 if side < 0 and k == 1 else 0.0) - (0.003 if side < 0 and k == 2 else 0.0)
            r0, r1 = TUBE_R + 0.0003, TUBE_R + 0.0003 + COLLAR_T
            s = S.lathe(G.Geo("s"), [(r1, LID_H + 0.0004), (r1, st - 0.0008), (r1 - 0.0005, st), (r0, st - 0.0002)],
                        "litter_web", n=14, cap_bottom=False, cap_top=False)
            coll.add(S.place(s, (a, d, 0.0), x, (0, 0, 1)))
            ang = np.linspace(0.0, 2 * math.pi, 49) + turn
            coll.stitch(np.stack([a + (r1 + 0.0001) * np.cos(ang), d + (r1 + 0.0001) * np.sin(ang),
                                  np.full(49, st - 0.005)], -1), "run", thread="black")   # [2.6 L4] one row
    return [caps, btn, tubes, coll]


def _knuckle_outlines():
    """The two halves' end outlines in (x along D, z up), millimetres, counter-clockwise; x = 0 is the knuckle's
    middle, z = 0 its top. Read off the owner's close-ups and NAR's top views: half R carries the pin boss; each
    wing has a round-bottomed channel near its end and a lip beyond it; a slit parts the halves and ends in a hole."""
    def channel(cx, sg):
        return [(cx + sg * 5.0 * math.cos(math.radians(a)), -10.2 + 5.0 * math.sin(math.radians(a)))
                for a in (-30, -60, -90, -120, -150)]
    R = [(10.5, -8.5), (-20.0, -8.5), (-34.0, -10.2)] + channel(-39.0, 1) + \
        [(-44.0, -10.2), (-44.6, -8.8), (-49.0, -8.8), (-50.0, -9.8), (-50.0, -18.5), (-46.0, -24.5), (-40.0, -28.0),
         (-12.0, -28.0), (-3.5, -26.4), (-5.3, -24.8), (-5.6, -22.3), (-3.5, -20.2), (-0.5, -19.6), (2.0, -17.0),
         (9.5, -13.0)]
    F = [(11.7, -8.5), (10.7, -13.0), (3.2, -17.0), (0.7, -19.8), (0.5, -22.6), (-1.1, -25.0), (-2.9, -26.5), (4.0, -28.0), (40.0, -28.0), (46.0, -24.5),
         (50.0, -18.5), (50.0, -8.3), (49.0, -7.0), (44.6, -7.0), (44.0, -10.2)] + channel(39.0, 1) + \
        [(34.0, -10.2), (20.0, -8.5)]
    return np.array(R), np.array(F)


def _superring(cx, cy, a, b, n, z, count=16, turn=0.0):
    out = []
    for k in range(count):
        t = 2 * math.pi * k / count + turn
        c, s = math.cos(t), math.sin(t)
        out.append((cx + a * math.copysign(abs(c) ** (2.0 / n), c), cy + b * math.copysign(abs(s) ** (2.0 / n), s), z))
    return np.array(out)


def knuckle(name, side):
    """[2.6 L3] One folded hinge knuckle on its two tube ends: local x along D, y toward -A, z up; the origin is
    the middle of its top. A cast pair: two socket necks, the heads with their channels, five teeth across the
    top with four slots between, the pin's two bright rivet heads."""
    g = G.Geo(name)
    R, F = _knuckle_outlines()
    hw = KN_W / 2
    _prism_y(g, R * MM, -hw, hw, "olive")
    _prism_y(g, F * MM, -hw, hw, "olive")
    # teeth: low arched bars over the pin, their feet on the heads' flat middle
    tooth = np.array([(20.0, -8.5), (20.0, -5.0), (16.0, -2.3), (10.0, -0.7), (4.0, 0.0), (-4.0, 0.0), (-10.0, -0.7),
                      (-16.0, -2.3), (-20.0, -5.0), (-20.0, -8.5)]) * MM
    tw = (KN_W - (KN_TEETH - 1) * KN_SLOT) / KN_TEETH
    for k in range(KN_TEETH):
        y0 = -hw + k * (tw + KN_SLOT)
        _prism_y(g, tooth, y0, y0 + tw, "olive", skip=(len(tooth) - 1,))
    # socket necks: a collar ring on the tube, a waist, then out to the head's underside
    for sg, cx in ((-1, -26.0), (1, 26.0)):
        ax = sg * 25.0
        zb = -KN_SOCKET / MM
        rings = [_superring(ax, 0, 18.0, 18.0, 2, zb), _superring(ax, 0, 19.7, 19.7, 2, zb),
                 _superring(ax, 0, 19.7, 19.7, 2, zb + 5.5), _superring(ax, 0, 18.5, 18.5, 2, zb + 7.0),
                 _superring(ax + sg * 0.3, 0, 17.4, 19.0, 2.6, zb + 12.0, turn=0.26 * sg),
                 _superring(ax + sg * 0.5, 0, 16.6, 19.6, 2.8, zb + 17.5, turn=0.15 * sg),
                 _superring(cx - sg * 0.5, 0, 15.2, 20.8, 3.2, zb + 23.0, turn=0.05 * sg),
                 _superring(cx, 0, 14.0, 22.5, 4.5, -27.7)]
        _loft(g, [r * MM for r in rings], "olive")
    # the pin's two heads
    for sg in (1, -1):
        r = S.lathe(G.Geo("r"), [(KN_RIVET_R, -0.0003), (KN_RIVET_R, 0.0006), (0.0034, 0.0013), (0.0018, 0.0017),
                                 (0.0005, 0.0018)], "rivet", n=10, cap_bottom=False)
        g.add(S.place(r, (KN_PIN[0], sg * hw, KN_PIN[1]), (1, 0, 0), (0, sg, 0)))
    return S.place(g, (side * L.POLE_A, L.KNUCKLE_D, L.KNUCKLE_TOP_H), (0, 1, 0), (0, 0, 1), name)


# ---- the wrapped pack: numbers ---------------------------------------------------------------------------------
LID_H = 0.4080            # the folded deck between the poles lies about here (black front_right: the hollow
#                           behind the rolled edge is 25-35 below it); the tubes stand on it
R_C = 0.016               # rear corners of the pack's plan (reference line), [6] "dark 5-10 gap ... then the panel"
BACK_GAP = 0.006          # the pack's back stands this far off the panel's face [6]
D_C = L.PANEL_T + BACK_GAP - 0.0042 + R_C         # depth of the rear corners' centres on the reference line
S_SIDE_END = L.S_SEAM - D_C                       # the flat side ends here and the rear corner turns in
S_ARC_END = S_SIDE_END + R_C * math.pi / 2
S_MID = S_ARC_END + L.HALF_W - R_C                # the middle of the pack's back
RIM_B = 0.0060            # the rolled top edge turns over in this height (2-3 layers of mesh, [6] 393-440)
ROLL_OUT = 0.0055         # and stands this far out from the pack's line below it: with the upper strap's dent
#                           and the swell round the front poles 8-11 proud of the strap line ([6] "10-15 proud";
#                           black front_right and worn_back: a flat band of mesh with a clean edge, no flared lip)
FOLD_S = -0.004           # the outer layer's free edge down the front (black front_right: just right of middle)
BAND_H = (L.LITTER_BAND_H[0] + L.LITTER_BAND_H[1]) / 2
BAND_W = 0.050            # [2.6 L7] 38-50 wide; layout: "a 50 mm patient strap"
# [2.6 L7 "two passes ... a shallow X". DEPARTURE from layout.LITTER_BAND_H 290..345 at the two ends, fitted to
#  black_60-0009_front_right_buckles (heights taken from the retention straps' edges there): the pair is 64 high at
#  the +A seam (H 288..352), 56 at the +A front corner, 60 at the -A corner; its upper edge falls 8 mm across the
#  front toward -A; the second pass lies over the first with its upper edge 6 (+A) to 10 (-A) below the first one's
#  and falls faster. The second pass's lower edge stays 1.5 above the lower buckle (H 283) across it.]
# the middle line of each pass by path length s: (s, H)
BAND_LINE = (((-1.0, 0.312), (-L.S_CORNER1, 0.312), (L.S_CORNER1, 0.320), (L.S_SEAM, 0.327), (1.0, 0.327)),
             ((-1.0, 0.300), (-L.S_SEAM, 0.300), (-L.S_CORNER1, 0.302), (-0.045, 0.3095), (L.S_CORNER1, 0.314),
              (L.S_SEAM, 0.313), (1.0, 0.313)))
T_BAND = 0.0016
WRAP_W = 0.048            # [2.6 L6] 2 in strap; 48 so that it clears the buckle model's frame rails (24.2 each side)
T_WRAP = 0.0011           # ref/parts/notes.md: MIL-W-17337 2 in, 0.97-1.27 thick; two layers pass under the
#                           buckle's rear bar (hardware.LIP_2 = 3.3)
T_SLEEVE = 0.0013
LIFT = 0.0004             # what lies on something stands this far off it
SLEEVE_S = (L.S_SEAM - L.POLE_D[2], L.S_SEAM - L.POLE_D[1])     # the sleeves of the two knuckle poles on a side
SLEEVE_H0 = L.POCKET_H - 0.040
# the wrap strap's buckle [2.6 L6: top at H 229, lower half behind the lip, middle at A +10, long axis level]
BK_TILT = math.radians(9.0)                       # wedged behind the lip, its top leans out
BK_H = 0.229 - L.HW_SR_2[1] / 2 * math.cos(BK_TILT)
BK_OUT = 0.0008           # its face at the lip, outside the pocket's nominal line (the lip's inside is at +2.2)
BK_X = np.array([-1.0, 0.0, 0.0])                 # the male half toward the wearer's left
BK_Z = np.array([0.0, math.cos(BK_TILT), -math.sin(BK_TILT)])
BK_Y = np.cross(BK_Z, BK_X)
BK_O = np.array([L.WRAP_BUCKLE_A, L.DEPTH + BK_OUT - 0.0167 * math.cos(BK_TILT), BK_H])
EDGE_S = (0.1285, 0.1250)  # the outer wrap of deck ends in a free edge where a front corner meets the side face
#                           (black front_right: the sleeves show behind it); left, right
SIDE_OFF = -0.0060        # the side faces behind that edge: the sleeved poles themselves (tube face at A 90)
WRAP_TOP = 0.2320          # upper edge of the wrap strap and its tail: the pack is flat and tight up to here
TAIL_END = (0.148, -0.086)                        # where the two tails end (path length s)
V1, V2, V3, V4, V5 = 0.385, 0.440, 0.456, 0.470, 0.550       # the pack sheet's v stations (see _pack_f)


# ---- the wrapped pack: surface ---------------------------------------------------------------------------------
def _ref(s):
    """The reference line round the pack: layout's pocket path for |s| <= S_SIDE_END, then a rear corner and the
    back. Returns A, D and the outward direction nA, nD."""
    s = np.asarray(s, float)
    a = np.abs(s)
    sg = np.where(s < 0, -1.0, 1.0)
    t1 = np.clip((a - L.S_CORNER0) / L.CORNER_R, 0.0, math.pi / 2)
    t2 = np.clip((a - S_SIDE_END) / R_C, 0.0, math.pi / 2)
    c = [a <= L.S_CORNER0, a <= L.S_CORNER1, a <= S_SIDE_END, a <= S_ARC_END]
    A = np.select(c, [a, L.FRONT_HALF + L.CORNER_R * np.sin(t1), L.HALF_W + 0 * a, L.HALF_W - R_C + R_C * np.cos(t2)],
                  L.HALF_W - R_C - (a - S_ARC_END))
    D = np.select(c, [L.DEPTH + 0 * a, L.DEPTH - L.CORNER_R + L.CORNER_R * np.cos(t1),
                      L.DEPTH - L.CORNER_R - (a - L.S_CORNER1), D_C - R_C * np.sin(t2)], D_C - R_C + 0 * a)
    nA = np.select(c, [0 * a, np.sin(t1), 1.0 + 0 * a, np.cos(t2)], 0 * a)
    nD = np.select(c, [1.0 + 0 * a, np.cos(t1), 0 * a, -np.sin(t2)], -1.0 + 0 * a)
    return sg * A, D, sg * nA, nD


def _s_of_a(A):
    """Path length on the front and the front corners where the reference line is at across position A."""
    a = abs(A)
    s = a if a <= L.FRONT_HALF else L.S_CORNER0 + L.CORNER_R * math.asin(min(1.0, (a - L.FRONT_HALF) / L.CORNER_R))
    return math.copysign(s, A)


def _edge(s):
    """1 where the outer wrap of deck covers the pack (front and front corners), 0 on the side faces."""
    s = np.asarray(s, float)
    e = np.where(s >= 0, EDGE_S[0], EDGE_S[1])
    return 1.0 - _smooth((np.abs(s) - e + 0.011) / 0.011)


def _masks(a):
    fm = 1.0 - _smooth((a - L.S_CORNER1 - 0.004) / 0.030)        # 1 on the front and round the front corners
    bm = _smooth((a - S_SIDE_END + 0.006) / 0.014)               # 1 round the rear corners and on the back
    return fm, bm


_TOP_S = np.array([-0.2562, -0.215, -0.165, -0.135, -0.106, -0.086, -0.040, 0.0, 0.050, 0.095, 0.130, 0.165, 0.215,
                   0.2562])
_TOP_H = np.array([0.4165, 0.4215, 0.4235, 0.4340, 0.4480, 0.4410, 0.4365, 0.4385, 0.4350, 0.4290, 0.4250, 0.4225,
                   0.4205, 0.4160])


def top_edge(s):
    """Height of the pack's rolled top edge at s (layout.MESH_TOP; it drops to the deck behind the pack)."""
    s = np.asarray(s, float)
    a = np.abs(s)
    t = sum(np.interp(np.clip(s + d, -S_SIDE_END, S_SIDE_END), _TOP_S, _TOP_H) for d in (-0.008, 0.0, 0.008)) / 3
    k = _smooth((a - S_SIDE_END) / (S_ARC_END - S_SIDE_END - 0.004))
    return t + (LID_H - 0.0003 - t) * k


def strap_h(which, s):
    """Height of the middle line of retention strap "upper" or "lower" at s: level across the buckle, then
    straight (on the unrolled pack) to its seam height."""
    a = np.abs(np.asarray(s, float))
    t = np.clip((a - 0.045) / (L.S_SEAM - 0.045), 0.0, 1.0)
    if which == "upper":
        return L.RET_UPPER_FRONT_H + (L.RET_UPPER_H - L.RET_UPPER_FRONT_H) * t
    return L.RET_LOWER_FRONT_H + (L.RET_LOWER_H - L.RET_LOWER_FRONT_H) * t


def _lipoff(a):
    """Where the pack is at and below the pocket lip, from the nominal pocket path: pocket.inside() at the lip
    less layout.LITTER_GAP (probed: the lip's inside is at +2.2 front, +2.1 corner, +0.4 side, -0.35 by the seam)."""
    # On the side faces a sleeve (1.7) and the wrap strap (1.5, with its tail 3.0 by the +A corner) lie on the mesh
    # behind the lip: the mesh is that much farther in there, linear across each sleeve (S_CORNER1 .. 0.2265).
    return np.interp(a, [0.0, 0.100, L.S_CORNER1, 0.2265, L.S_SEAM, S_ARC_END],
                     [-0.0020, -0.0021, -0.0040, -0.0049, -0.0056, -0.0042])


def _rim(s):
    """hc (where the turn-over starts), b (its height), ar (half its thickness) at s."""
    a = np.abs(s)
    fm, bm = _masks(a)
    b = RIM_B * (1 - bm) + 0.0015 * bm
    near = np.exp(-((a - 0.086) / 0.034) ** 2)                   # thinner where it passes a front pole
    em = _edge(s)
    ar = (0.0040 * em + 0.0009 * (1 - em) - 0.0012 * near) * (1 - bm) + 0.0005 * bm
    return top_edge(s) - b, b, ar


def _base(s, h):
    """Outward offset (metres from the reference line) of the bare mesh at s, h."""
    s, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(h, float))
    a = np.abs(s)
    fm, bm = _masks(a)
    live = 1.0 - bm
    hc, b, ar = _rim(s)
    hh = np.minimum(h, hc)
    em = _edge(s)
    o = _lipoff(a)
    # above its own wrap strap (which holds it flat and tight) the wrapped front swells a little; the side faces
    # behind the wrap's free edge are the sleeved poles
    o = o + (0.0040 * em + (SIDE_OFF - o) * (1 - em)) * live * _smooth((hh - WRAP_TOP) / 0.040)
    # broad soft rolls of the wrapped deck [2.6 L5: radius 10-15, never sharp], slanting a little
    up = _smooth((hh - WRAP_TOP) / 0.05) * (1.0 - 0.65 * _smooth((hh - 0.385) / 0.03))   # the rolled edge is taut
    o = o + em * up * (0.0026 * np.cos(2 * np.pi * (s - 0.016 - 0.10 * (hh - 0.30)) / 0.105)
                       + 0.0012 * np.sin(2 * np.pi * (s + 0.03) / 0.058 + 9.0 * (hh - 0.30)))
    # the outer layer's free edge: a soft step down the front
    e = s - (FOLD_S + 0.05 * (hh - 0.36))
    o = o + em * _smooth((hh - WRAP_TOP) / 0.05) * 0.0030 * _smooth(e / 0.006 + 0.5) * np.exp(-np.maximum(e, 0.0) / 0.045)
    # the mesh passes round the two front poles
    o = o + 0.0035 * np.exp(-((a - 0.086) / 0.032) ** 2) * _smooth((hh - 0.345) / 0.07)
    # the straps press in: the two retention straps and the litter band
    o = o - 0.0022 * live * np.exp(-((hh - strap_h("upper", s)) / 0.0125) ** 2)
    o = o - 0.0018 * live * np.exp(-((hh - strap_h("lower", s)) / 0.0125) ** 2)
    o = o - 0.0010 * live * np.exp(-((hh - BAND_H) / 0.030) ** 4)
    # the rolled edge above the upper strap
    r0 = strap_h("upper", s) + L.RET_W / 2 + 0.001
    o = o + ROLL_OUT * em * live * _smooth((hh - r0) / np.maximum(hc - r0, 0.005))
    # the hollow the buckle lies in: the plane under the buckle, 0.4 mm clear of it
    A0, D0, nA, nD = _ref(s)
    w = _smooth((A0 + 0.067) / 0.022) * _smooth((0.087 - A0) / 0.022) * _smooth((h - 0.140) / 0.02) \
        * _smooth((0.262 - h) / 0.026) * (nD > 0.4)
    op = (BK_O[1] + ((h - BK_O[2]) * math.sin(BK_TILT) - LIFT) / math.cos(BK_TILT) - D0) / np.maximum(nD, 0.4)
    o = o * (1 - w) + w * np.minimum(op, o)
    # the turn-over
    th = np.arcsin(np.clip((h - hc) / b, 0.0, 1.0))
    return o - ar * (1 - np.cos(th))


# what lies on the mesh, lowest first: (kind, numbers). "v": a sleeve (s middle, width, h0, h1, thickness);
# "h": a strap (s0, s1, middle height as a function of s, width, thickness)
def _tail_h(side):
    s0 = _s_of_a(BK_O[0] + side * 0.064)
    return lambda s: BK_H + 0.006 * _smooth((np.asarray(s, float) - s0) * side / 0.070)


def _band_h(k):
    xs, hs = zip(*BAND_LINE[k])
    return lambda s: np.interp(np.asarray(s, float), xs, hs)


S_FAR = S_ARC_END + 0.018                          # straps end here, on the pack's back, out of sight
_COVERS = [("v", (sg * sc, L.SLEEVE_W, SLEEVE_H0, 0.5, T_SLEEVE)) for sg in (1, -1) for sc in SLEEVE_S] + [
    ("h", (_s_of_a(BK_O[0] + 0.050), S_FAR, lambda s: BK_H + 0 * np.asarray(s, float), WRAP_W, T_WRAP)),
    ("h", (-S_FAR, _s_of_a(BK_O[0] - 0.050), lambda s: BK_H + 0 * np.asarray(s, float), WRAP_W, T_WRAP)),
    ("h", (_s_of_a(BK_O[0] + 0.050), TAIL_END[0], _tail_h(1), WRAP_W, T_WRAP)),
    ("h", (TAIL_END[1], _s_of_a(BK_O[0] - 0.050), _tail_h(-1), WRAP_W, T_WRAP)),
    ("h", (-S_FAR, S_FAR, _band_h(0), BAND_W, T_BAND)),
    ("h", (-S_FAR, S_FAR, _band_h(1), BAND_W, T_BAND))]
K_WRAP, K_TAIL, K_BAND = 4, 6, 8                   # how many covers lie under the wrap strap, its tails, the band


def _cover(k, s, h):
    kind, q = _COVERS[k]
    if kind == "v":
        sc, w, h0, h1, t = q
        return (t + LIFT) * _smooth((w / 2 + 0.004 - np.abs(s - sc)) / 0.0035) * (h >= h0 - 0.002) * \
            _smooth((_rim(s)[0] + 0.002 - h) / 0.002)
    s0, s1, hc, w, t = q
    return (t + LIFT) * _smooth((w / 2 + 0.004 - np.abs(h - hc(s))) / 0.0035) * _smooth((s - s0 + 0.004) / 0.0035) * \
        _smooth((s1 + 0.004 - s) / 0.0035)


def _surf(s, h, upto=None):
    s, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(h, float))
    o = _base(s, h)
    for k in range(len(_COVERS) if upto is None else upto):
        o = o + _cover(k, s, h)
    return o


def _point(s, h, o):
    A, D, nA, nD = _ref(s)
    return np.stack([A + nA * o, D + nD * o, h + 0 * A], -1)


def base(s, h, off=0.0):
    """(A, D, H) on the bare mesh of the wrapped pack, off metres farther out."""
    s = np.clip(np.asarray(s, float), -S_MID, S_MID)
    return _point(s, h, _base(s, h) + off)


def skin(s, h, off=0.0):
    """(A, D, H) on the outside of the wrapped pack and of what lies on it (sleeves, wrap strap, band), off metres
    farther out along the plan's outward direction. Above top_edge(s) the top edge's place is returned at h."""
    s = np.clip(np.asarray(s, float), -S_MID, S_MID)
    return _point(s, h, _surf(s, h) + off)


def lay(s0, s1, hc, width, upto=None, lift=LIFT, step=0.005, top=0.0, flip=False):
    """A strap's line for tbl.geo.Sweep: (path, out directions) from s0 to s1 with its middle at height hc (a
    number or a function of s), resting on the highest thing under its width. upto: how many of this module's
    own layers count as under it (None: all). top: this much higher (a path along a strap's upper face), flip:
    out directions turned in."""
    n = max(2, int(abs(s1 - s0) / step) + 1)
    s = np.linspace(s0, s1, n)
    h = hc(s) if callable(hc) else np.full(n, float(hc))
    # the highest thing under its width, and a little way along (a strap bridges an edge, it does not cut it)
    o = np.max([_surf(s + ds, h + w, upto) for w in np.linspace(-width / 2, width / 2, 9)
                for ds in (-0.003, 0.0, 0.003)], axis=0)
    A, D, nA, nD = _ref(s)
    N = np.stack([nA, nD, 0 * nA], -1)
    return _point(s, h, o + lift + top), (-N if flip else N)


def _pack_f(U, V):
    """The pack sheet: u = s; v = height up to V1, then to V2 the rest of the way to where the edge turns over, to
    V3 over the edge, to V4 down its inside, to V5 inward across the deck."""
    s = np.asarray(U, float)
    V = np.asarray(V, float)
    hc, b, ar = _rim(s)
    h12 = np.where(V <= V1, V, V1 + (np.clip(V, V1, V2) - V1) * (hc - V1) / (V2 - V1))
    o = _base(s, h12)
    th = math.pi * np.clip((V - V2) / (V3 - V2), 0.0, 1.0)
    g = np.clip((V - V3) / (V4 - V3), 0.0, 1.0)
    q = np.clip((V - V4) / (V5 - V4), 0.0, 1.0)
    hw = np.minimum(hc, LID_H) - 0.0006
    P = _point(s, h12 + b * np.sin(th) - (hc - hw) * g, o - ar * (1 - np.cos(th)))
    k = 1.0 - 0.8 * q
    spine = np.clip(P[..., 1], 0.110, 0.180)
    return np.stack([P[..., 0] * k, spine + (P[..., 1] - spine) * k, P[..., 2] + (LID_H - hw) * _smooth(q / 0.25)], -1)


def pack():
    g = G.Geo("litter_pack")
    front = np.r_[np.linspace(-L.S_CORNER1, L.S_CORNER1, 57), EDGE_S[0] - np.linspace(0.0, 0.011, 5),
                  -EDGE_S[1] + np.linspace(0.0, 0.011, 5)]       # more columns where the wrap's free edge steps
    front = np.sort(front[np.abs(front) < L.S_CORNER1 - 0.0015])
    keep = [-L.S_CORNER1]
    for x in front:
        if x - keep[-1] >= 0.0018:
            keep.append(x)
    front = np.r_[keep, L.S_CORNER1]
    side = np.linspace(L.S_CORNER1, S_SIDE_END, 8)[1:]
    arc = np.linspace(S_SIDE_END, S_ARC_END, 5)[1:]
    back = np.linspace(S_ARC_END, S_MID, 4)[1:]
    pos = np.r_[side, arc, back]
    u = np.r_[-pos[::-1], front, pos]
    v = np.r_[0.150, 0.166, 0.182, 0.194, 0.206, 0.218, 0.230, 0.242, 0.254, 0.267, 0.280, 0.292, 0.305, 0.3175, 0.330,
              0.343, 0.356, 0.368, 0.380, V1, np.linspace(V1, V2, 8)[1:], np.linspace(V2, V3, 6)[1:], V4,
              V4 + 0.02, V4 + 0.05, V5]
    G.Sheet(g, _pack_f, u, v, "mesh", wrap=True, flip=True)       # s runs clockwise seen from above
    return g


# the tongue [2.6 L5: "tongue ... between the front poles up to H 500-505"; black front_right, worn_back and od
#  front_top: a thick wad of folded mesh standing BEHIND the rolled front edge between the two front caps, flat-topped
#  with a blunt folded edge, its top 10 lower at the -A end; behind that slab it runs back lower between the knuckles]
TONGUE_HA = 0.0405        # half width between the knuckles: 0.5 clear of their rivet heads (A 43) with its belly
TONGUE_WIDE = (0.0485, 0.1530, 0.0075)   # in front of the knuckles (they end at D 151) it fills the space between the
#                           front caps' collars (A 52; worn_back: no gap beside the caps): half width, from D, over
TONGUE_BACK = 0.082       # its back end (the back caps reach D 50)
TONGUE_R = 0.006          # the folded top edge (black front_right: a blunt fold, not a round loaf)
TONGUE_SLANT = 0.010      # the top falls this much from the +A to the -A end
TONGUE_SLAB = (0.164, 0.022, 0.024)   # the front slab ends at this D; the fall behind it: over this depth, by this much
TONGUE_BELLY = 0.002


def tongue():
    """[2.6 L5] The folded tongue of deck standing between the pole rows: a flat-topped slab behind the rolled front
    edge between the front caps (layout.TONGUE[1]), lower where it runs back between the knuckles."""
    g = G.Geo("litter_tongue")
    ha, R = TONGUE_HA, TONGUE_R
    sr = np.linspace(-0.047, 0.047, 21)
    front = float(np.min(_pack_f(sr, np.full(len(sr), V3))[:, 1])) - TONGUE_BELLY - 0.0010   # behind the rim's inside
    cx, cy, hb = 0.001, (front + TONGUE_BACK) / 2, (front - TONGUE_BACK) / 2
    h0 = LID_H + LIFT
    d1, dd, drop = TONGUE_SLAB
    VW, VS, VT, QE = 0.080, R * math.pi / 2, 0.036, 0.86

    def top(A, D):
        return L.TONGUE[1] - 0.0005 - TONGUE_SLANT * (ha - (A - cx)) / (2 * ha) - drop * _smooth((d1 - D) / dd) \
            - 0.012 * _smooth((0.122 - D) / 0.036) + 0.0010 * np.sin(31.0 * A + 43.0 * D)

    def wide(D):
        return 1.0 + (TONGUE_WIDE[0] / ha - 1.0) * _smooth((D - TONGUE_WIDE[1]) / TONGUE_WIDE[2])

    def plan(t, ins):
        c, sn = np.cos(t), np.sin(t)
        ex, ey = np.sign(c) * np.abs(c) ** 0.5, np.sign(sn) * np.abs(sn) ** 0.5
        return cx + (ha - ins) * ex, cy + (hb - ins) * ey, ex, ey

    def f(U, V):
        U, V = np.broadcast_arrays(np.asarray(U, float), np.asarray(V, float))
        t = U / 0.05
        wall = np.clip(V / VW, 0.0, 1.0)
        phi = np.clip((V - VW) / VS, 0.0, 1.0) * (math.pi / 2)
        q = np.clip((V - VW - VS) / VT, 0.0, 1.0) * QE
        A1, D1, ex, ey = plan(t, R)                               # where the folded edge ends on the top
        tp = top(cx + (A1 - cx) * wide(D1), D1)
        A, D, _, _ = plan(t, R * (1 - np.cos(phi)))
        belly = TONGUE_BELLY * np.sin(wall * math.pi) * (1.0 - np.clip((V - VW) / VS, 0.0, 1.0)) * np.abs(ey) ** 3
        D = D + belly * np.sign(ey)
        # across the top: straight in toward the spine (a line along D through the middle)
        As, Ds = cx + 0 * A, np.clip(D1, cy - (hb - ha), cy + (hb - ha))
        A, D = A + (As - A) * q, D + (Ds - D) * q
        A = cx + (A - cx) * wide(D)
        h = np.where(V <= VW, h0 + (tp - R - h0) * wall, np.where(q > 0, top(A, D), tp - R + R * np.sin(phi)))
        return np.stack([A, D, h], -1)

    n = 52
    u = np.linspace(0.0, 2 * math.pi, n + 1) * 0.05
    v = np.r_[0.0, VW * np.array([0.3, 0.62, 0.86, 1.0]), VW + VS * np.array([0.34, 0.67, 1.0]),
              VW + VS + VT * np.array([0.2, 0.42, 0.68, 1.0])]
    G.Sheet(g, f, u, v, "mesh", wrap=True)
    # the top closes on its spine (not across it: the top is not flat)
    ring = f(u[:-1], np.full(n, v[-1]))
    _, D1, _, _ = plan(u[:-1] / 0.05, R)
    Ds = np.clip(D1, cy - (hb - ha), cy + (hb - ha))
    spine = np.stack([np.full(n, cx), Ds, top(np.full(n, cx), Ds)], -1)
    ri, si = g.vs(ring), g.vs(spine)
    for i in range(n):
        j = (i + 1) % n
        if np.linalg.norm(spine[i] - spine[j]) < 1e-7:
            ids, pts = (ri[i], ri[j], si[i]), (ring[i], ring[j], spine[i])
        else:
            ids, pts = (ri[i], ri[j], si[j], si[i]), (ring[i], ring[j], spine[j], spine[i])
        _face(g, ids, tuple((float(q[0]), float(q[1])) for q in pts), "mesh")
    return g


def sleeves():
    """[2.6 L4] The pole sleeves on the side faces: up out of the pocket, over the rolled edge to their bound tops
    round the knuckle tubes; one red row 11 mm in from the rear edge."""
    out = []
    for sg, tag in ((1, "l"), (-1, "r")):
        for k, sc0 in enumerate(SLEEVE_S):
            sc = sg * sc0
            ws = sc + np.linspace(-L.SLEEVE_W / 2, L.SLEEVE_W / 2, 9)
            hc = float(np.max(_rim(ws)[0]))
            _, b, ar = (float(x) for x in _rim(np.array(sc)))
            h = np.linspace(SLEEVE_H0, hc, 30)
            # a flat strip lying on the mesh: tilted to the mesh's slope across it, on the highest point under it (so
            # its face is where skin() has it and what lies over it clears it)
            B = np.array([_base(w, h) for w in ws])
            kk = (B[-1] - B[0]) / L.SLEEVE_W
            o = np.max(B - kk[None, :] * (ws - sc)[:, None], axis=0)
            A, D, nA, nD = (float(x) for x in _ref(np.array(sc)))
            n0 = np.array([nA, nD, 0.0])
            a0, a1 = _ref(np.array(sc - 1e-4)), _ref(np.array(sc + 1e-4))
            t0 = G.unit(np.array([float(a1[0] - a0[0]), float(a1[1] - a0[1]), 0.0]))
            P = [np.array([A, D, 0.0]) + n0 * (oo + LIFT) + np.array([0, 0, hh]) for oo, hh in zip(o, h)]
            N = [G.unit(n0 - k1 * t0) for k1 in kk]
            n0t = N[-1]
            for th in np.linspace(0.4, 1.7, 4):
                nn = np.array([b * math.cos(th), ar * math.sin(th)])
                nn /= np.linalg.norm(nn)
                n3 = n0t * nn[0] + np.array([0, 0, nn[1]])
                P.append(np.array([A, D, 0.0]) + n0 * (o[-1] - ar * (1 - math.cos(th))) + np.array([0, 0, hc + b * math.sin(th)])
                         + n3 * LIFT)
                N.append(n3)
            P, N = G.thin(np.array(P), 0.00015, np.array(N))
            g = G.Geo("litter_sleeve_%s%d" % (tag, k + 1))
            sw = G.Sweep(g, P, N, G.strip_section(L.SLEEVE_W, T_SLEEVE), "litter_web")
            # across = out x along: toward the back on the left side, toward the front on the right
            sw.row(0.004, sw.length - 0.006, sg * (L.SLEEVE_W / 2 - 0.011), thread="red")
            out.append(g)
    return out


def bands():
    """[2.6 L7] The litter band: two passes round the pack, the second lying over the first in a shallow X."""
    out = []
    lines = []
    for k in range(2):
        P, N = lay(-S_FAR, S_FAR, _band_h(k), BAND_W, upto=K_BAND, step=0.004)
        if lines:
            # the second pass is a flat strip too: it stands on the first one's face wherever that is the higher
            # (measured square to the first one's face: more along N where that climbs a step in the pack)
            t1 = np.gradient(lines[0][0], axis=0)
            rad = np.sum(t1 * N, axis=1)
            slope = np.abs(rad) / np.maximum(np.linalg.norm(t1 - N * rad[:, None], axis=1), 1e-9)
            sep = (T_BAND + LIFT) * np.sqrt(1.0 + slope ** 2)
            # and the two climb opposite ways: over a step each strip's cross line leans, the edges by this much
            t2 = np.gradient(P, axis=0)
            lean = np.abs(t1[:, 2]) / np.linalg.norm(t1, axis=1) + np.abs(t2[:, 2]) / np.linalg.norm(t2, axis=1)
            sep = sep + 2.6 * (BAND_W / 2) * lean * np.abs(rad) / np.linalg.norm(t1, axis=1)
            sep = np.max([np.roll(sep, k) for k in (-2, -1, 0, 1, 2)], axis=0)
            need = np.sum((lines[0][0] + N * sep[:, None] - P) * N, axis=1)
            P = P + N * np.maximum(need, 0.0)[:, None]
        lines.append((P, N))
    # both passes keep the same cross lines (else one's straight runs cut the other's bends)
    idx = np.arange(len(lines[0][0]), dtype=float)
    keep = np.unique(np.r_[G.thin(lines[0][0], 0.0002, idx)[1], G.thin(lines[1][0], 0.0002, idx)[1]]).astype(int)
    for k, (P, N) in enumerate(lines):
        P, N = P[keep], N[keep]
        g = G.Geo("litter_band_%d" % (k + 1))
        G.Sweep(g, P, N, G.strip_section(BAND_W, T_BAND), "litter_web")
        out.append(g)
    return out


def _fillet2(pts, radii, n=5, seg=0.003):
    """A 2D polyline with its inner corners rounded (radii per inner corner); straight runs get a point every seg."""
    pts = [np.asarray(p, float) for p in pts]
    out = [pts[0]]

    def run(a, b):
        m = max(1, int(np.linalg.norm(b - a) / seg))
        for i in range(1, m + 1):
            out.append(a + (b - a) * i / m)

    for i in range(1, len(pts) - 1):
        a, c, b = pts[i - 1], pts[i], pts[i + 1]
        r = radii[i - 1]
        d0, d1 = (a - c) / np.linalg.norm(a - c), (b - c) / np.linalg.norm(b - c)
        half = math.acos(float(np.clip(d0 @ d1, -1, 1))) / 2
        t = r / math.tan(half)
        p0, p1 = c + d0 * t, c + d1 * t
        cen = c + (d0 + d1) / np.linalg.norm(d0 + d1) * (r / math.sin(half))
        run(out[-1], p0)
        a0 = math.atan2(*(p0 - cen)[::-1])
        a1 = math.atan2(*(p1 - cen)[::-1])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for j in range(1, n + 1):
            ang = a0 + da * j / n
            out.append(cen + r * np.array([math.cos(ang), math.sin(ang)]))
    run(out[-1], pts[-1])
    return np.array(out)


def wrap(side):
    """[2.6 L6] One end of the litter's own wrap strap: from the pack's back round a side to the buckle, up through
    the adjuster, round its ladder bar, down, and back out under the rear bar as a tail lying on the strap.
    side +1: the male half's end (wearer's left), -1: the female half's."""
    x1, x2 = 0.0304, 0.0407                       # hardware sr2: the strap rises at x1, comes down at x2
    z0, z1, z2 = 0.00025, 0.0116, 0.00285         # under the bars, over the ladder bar, the tail's upper face
    xe, xb = 0.047, 0.064                         # the buckle's end; where the strap is fully on the pack
    loc = _fillet2([(xb, z0), (x1, z0), (x1, z1), (x2, z1), (x2, z2), (xb, z2)], [0.0015, 0.0016, 0.0016, 0.0008])
    loc = loc[1:-1]
    tan = np.gradient(loc, axis=0)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    nrm = np.stack([tan[:, 1], -tan[:, 0]], -1)   # out of the strap's upper face (path runs toward smaller x first)
    third = int(np.argmax(loc[:, 1]))             # before the top of the bar: the standing part, after: the tail
    P, N = [], []
    for i, ((x, z), (nx, nz)) in enumerate(zip(loc, nrm)):
        p = BK_O + BK_X * (-side * x) + BK_Z * z
        nn = BK_X * (-side * nx) + BK_Z * nz
        w = float(_smooth((x - xe) / (xb - xe)))
        if w > 0:
            s = _s_of_a(BK_O[0] + side * x)
            if i < third:
                q, qn = lay(s, s, BK_H, WRAP_W, upto=K_WRAP)
            else:
                q, qn = lay(s, s, _tail_h(side), WRAP_W, upto=K_TAIL, top=T_WRAP, flip=True)
            p = p * (1 - w) + q[0] * w
            nn = nn * (1 - w) + qn[0] * w
        P.append(p)
        N.append(nn / np.linalg.norm(nn))
    sb = _s_of_a(BK_O[0] + side * xb)
    q, qn = lay(side * S_FAR, sb, BK_H, WRAP_W, upto=K_WRAP)
    r, rn = lay(sb, TAIL_END[0] if side > 0 else TAIL_END[1], _tail_h(side), WRAP_W, upto=K_TAIL, top=T_WRAP, flip=True)
    P = np.vstack([q[:-1], np.array(P), r[1:]])
    N = np.vstack([qn[:-1], np.array(N), rn[1:]])
    P, N = G.thin(P, 0.00012, N)
    g = G.Geo("litter_wrap_%s" % ("l" if side > 0 else "r"))
    G.Sweep(g, P, N, G.strip_section(WRAP_W, T_WRAP), "litter_web", small=())
    return g


def buckle():
    from parts import hardware as HW
    out = []
    for fn, name in ((HW.sr2_male, "litter_buckle_m"), (HW.sr2_female, "litter_buckle_f")):
        g, anc = fn(mat="plastic_gloss")
        g, _ = HW.put(g, anc, BK_O, BK_X, BK_Z, name)
        out.append(g)
    return out


def build(pose=None):
    return poles() + [knuckle("litter_knuckle_l", 1), knuckle("litter_knuckle_r", -1), pack(), tongue()] + sleeves() \
        + [wrap(1), wrap(-1)] + buckle() + bands()


if __name__ == "__main__":
    import shape_preview as sp
    out = Path("F:/ACM-Extended/_review/talon-b435/work/parts/litter")
    out.mkdir(parents=True, exist_ok=True)
    geos = build(L.studio())
    print({g.name: len(g.faces) for g in geos}, "total", sum(len(g.faces) for g in geos),
          "stitch lines", sum(len(g.stitches) for g in geos))
    for g in geos:
        bad = int((G.uv_area_signs(g) <= 0).sum())
        if bad:
            print("  mirrored or empty uv:", g.name, bad)
    # how far skin() stands out from layout's nominal pocket path, by height and zone
    print("skin() beyond the nominal pocket path, mm: min / mean / max")
    for h in (0.24, 0.267, 0.30, 0.3175, 0.345, 0.36, 0.38, 0.40, 0.41, 0.42, 0.43):
        row = []
        for lo, hi in ((0.0, L.S_CORNER0), (L.S_CORNER0, L.S_CORNER1), (L.S_CORNER1 + 0.004, 0.25)):
            s = np.r_[np.linspace(lo, hi, 40), -np.linspace(lo, hi, 40)]
            o = _surf(s, h) * 1000
            row.append("%5.1f %5.1f %5.1f" % (o.min(), o.mean(), o.max()))
        print("  H %.4f  front %s | corners %s | sides %s" % (h, *row))
    top = (0.0, 0.10, 0.455, 0.105)
    sp.sheet(geos, ["front34r", "front", "side", "rear34"], str(out / "litter.png"), size=1000,
             zoom=(0.0, 0.10, 0.35, 0.19))
    sp.render(geos, (153, 9), str(out / "fr.png"), size=1300, zoom=(0.0, 0.10, 0.37, 0.165))      # black front_right
    sp.render(geos, (205, 30), str(out / "od_top.png"), size=1100, zoom=top, aspect=0.8)          # od front_top
    sp.render(geos, (-28, 32), str(out / "rear_top.png"), size=1100, zoom=top, aspect=0.8)        # from behind and above
    sp.render(geos, (95, 6), str(out / "side.png"), size=1300, zoom=(0.10, 0.09, 0.37, 0.165))
    sp.render(geos, (20, 35), str(out / "knuckle.png"), size=1100, zoom=(0.072, 0.10, 0.49, 0.06))
    sp.render(geos, (153, 9), str(out / "knuckle_fr.png"), size=1100, zoom=(0.072, 0.10, 0.475, 0.06))
    sp.render(geos, (172, 14), str(out / "mouth.png"), size=1100, zoom=(0.01, 0.20, 0.215, 0.075), aspect=0.8)
