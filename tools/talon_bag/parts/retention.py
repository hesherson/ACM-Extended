"""The two retention straps (R1..R4) with their 1 in side-release buckles H4 (SPEC.md 2.4, 3, 4 (T3, T3b) and
section 6 "Retention strap tails"; region_front.md 6).

    python tools/talon_bag/parts/retention.py        writes work/parts/retention/*.png and prints counts and checks

Each strap is two pieces of thin 25 mm webbing ("web_ret"):

    female piece (from +A)  sewn end on the back panel's side edge (grey bar tack), taut along the side and round
                            the front corner to the buckle, under the female half's end bar, up through its slot,
                            back over the bar and 25 mm back along itself: black bar tack through both layers
    male piece (from -A)    the same way to the buckle, under the male half's rear bar and toothed bar, up through
                            the slot "in", back over the toothed bar, down through the slot "out" and out under the
                            rear bar on top of the standing part; then the loose tail. Its end is folded back
                            (HEM) onto the face that lay against the strap and tacked in black.

The standing parts are TAUT: in plan each is the tight line (convex hull) over parts/litter.py's skin() under the
strap's whole width, from the panel's edge to the buckle bar, so a strap lies on the pack where the pack bulges
and bridges straight across where it is hollow; its height is litter.strap_h() (the line the pack's dents were
made for). The buckle lies on the pack's highest point under its footprint, 0.4 mm clear, turned so that the
pulls of its two straps balance.

The two tails are as in black_60-0009_front_right_buckles_fullres.jpg (see TAIL):
    upper   leaves the buckle slanting down across its own strap, runs out past the -A corner without following
            it, droops and rolls its outer face downward until it hangs like a fin with the hem on its far side
    lower   runs on past the corner in the plane of its strap, folds over backward along a slanting line (an
            unstretched strip: flat, round a roll, flat again) and hangs straight down beside the pack with its
            other face out, the hem just above the pocket lip

A piece of webbing has two faces: F0 (toward the pack on the standing part) and F1. A piece is built from one
Sweep per stretch, each standing on the face that is hidden there (the pack side, or the side against a bar), so
the thickness always stands away from what the webbing goes round and the face that shows is the Sweep's top
(full-size uv, stitch lines). The lower tail's free part is not a Sweep (its cross lines run along the fold, not
square to the strip): _ribbon() makes the same four islands from explicit cross lines.

build(pose=None) -> list of Geo;  build_with_anchors(pose=None) -> (list of Geo, anchors)
Checks (all must return []): bar_hits, pack_hits, self_hits. clearance(P): how far points stand off the pack.
The pose is not used: nothing here hangs from the wearer.
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import layout as L                                   # noqa: E402
from tbl import geo as G                             # noqa: E402
from parts import hardware as HW                     # noqa: E402
from parts import litter as LT                       # noqa: E402

MM = 0.001
W = L.RET_W
T = L.RET_T

# ---- numbers that are not in layout.py (SPEC.md section in brackets) --------------------------------------------
GAP = 0.00035             # air between two layers that lie on each other (task rule: 0.3 to 0.5 mm)
CL = 0.0003               # air between webbing and the bar it goes round
LIFT = 0.0004             # the buckle's underside and the strap's underside above the pack
EDGE_GAP = 0.00035        # the sewn end lies this far off the back panel's side edge face
ANCHOR_D0 = 0.0006        # [2.4 R1: "anchor ... at A +100, D 0..3"] the cut end, on the panel's edge face
ANCHOR_BEND = 0.0040      # the strap turns off the edge face toward the pack with this radius
ANCHOR_TACK = 0.0024      # [4 T3: "retention-strap anchors in the side seams, about 20 tall", grey] from the cut end
ANCHOR_TACK_LEN = 0.020
TACK_W = 0.0025           # [4 T3 / T3b: bar tacks 2-3 wide]
FOLD_TACK = 0.0195        # [layout note, 8.1 no 9: 18-21 from the buckle bar], black
FOLD_END_CURL = 0.0004    # the fold-back's heat-cut end stands this much off the strap
# [2.4 R2: "end folded 12-15 and stitched (black thread)". DEPARTURE: black_60-0009_front_right_buckles shows the
#  upper tail's doubled end edge-on, 28-30 mm long (75 px at 2.5-2.7 px/mm), a dent 7-9 mm from the fold and the
#  hem's cut end standing a little proud of the tail; the lower tail seen flat has its stitches 3-8 mm from the
#  fold. Set HEM = 0.0135 to get the spec's hem back: everything else follows.]
HEM = 0.026               # the hem, fold to cut end
HEM_TACK = 0.0065         # its black bar tack, from the fold (the lower tail seen flat: stitches 3..8 from the fold)
HEM_TACK_W = 0.0035
HEM_FLARE = 0.0011        # the hem's cut end stands this far off the tail
HEM_R = 0.0002            # the hem's fold: radius of the inside face
PINCH = 0.03              # the webbing gathers a little where it goes through the slots (25.2 wide for 25 webbing)
BEND_R = 0.0005           # inside radius of the webbing round a bar's edge
Z_MALE = 0.0003           # the standing part's underside above the buckle's underside, under the male half
SKEW_FOLD = {"upper": 0.0005, "lower": -0.0007}   # the fold-back is not sewn dead square: across, at its cut end
# [6 "Retention strap tails": along its own strap for 30-60, then down toward the -A front corner, the folded end
#  40-90 below the strap; layout.RET_TAIL 165. DEPARTURE: fitted to black_60-0009_front_right_buckles instead
#  (camera about 35 deg round toward +A, 2.5-2.7 px/mm), where both tails are shorter and neither lies along its
#  strap for 30-60 mm:
#  upper  leaves the buckle skewed 28 deg downward across its own strap (along, sag), is 94 mm long, runs out past
#         the corner without following it (a little outward: turn < 0), pitches down and rolls its outer face
#         downward and inward (twist < 0) until it is seen edge-on with the hem on the far side; in the picture its
#         end is 57 mm right of the buckle's rear bar and 55 mm below it.
#  lower  runs straight on past the corner, slanting down with its strap; fold_at from where it leaves the strap it
#         folds over BACKWARD along a slanting line (inside radius fold_r; its far part comes out from behind its own
#         lower edge, the lit triangle of the near part stays in view) and hangs straight down beside the pack, its
#         other face out, curling off the pack a little (radius curl), the hem's fold 1.4 mm above the pocket lip.]
TAIL = {"upper": dict(length=0.094, along=0.014, sag=0.0037, turn=-18.0, pitch=80.0, twist=-112.0,
                      e_turn=0.5, e_pitch=1.6, e_twist=1.3),
        "lower": dict(length=0.125, along=0.016, sag=0.0004, fold_at=0.040, fold_r=0.0045, curl=0.30)}
TOL = 0.00008             # path points left out lie within this of the path kept


# ---- small tools ---------------------------------------------------------------------------------------------------
def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _plan(P):
    """Points (n, 3) -> path length s round the pocket plan (signed) and the outward offset from it (the inverse of
    layout.pocket_plan)."""
    P = np.atleast_2d(np.asarray(P, float))
    a, d = np.abs(P[:, 0]), P[:, 1]
    sg = np.where(P[:, 0] < 0, -1.0, 1.0)
    d0 = L.DEPTH - L.CORNER_R
    front = (a <= L.FRONT_HALF) & (d >= d0)
    side = d < d0
    th = np.arctan2(np.maximum(a - L.FRONT_HALF, 0.0), np.maximum(d - d0, 1e-12))
    s = np.where(front, a, np.where(side, L.S_SEAM - d, L.FRONT_HALF + L.CORNER_R * th))
    off = np.where(front, d - L.DEPTH, np.where(side, a - L.HALF_W, np.hypot(a - L.FRONT_HALF, d - d0) - L.CORNER_R))
    return s * sg, off


def clearance(P):
    """How far points (n, 3) stand outside the wrapped pack and what lies on it (litter.skin), along the pocket
    plan's outward direction; negative = inside it. Only meaningful in front of the pack's rear corners (D > 25 mm)
    and between H 150 and the pack's top edge."""
    P = np.atleast_2d(np.asarray(P, float))
    s, off = _plan(P)
    q = LT.skin(s, P[:, 2])
    _, off_q = _plan(q)
    return off - off_q


def _cap(geo, sw, i, start):
    """A cut end: one face across the Sweep's section at ring i."""
    h = W / 2
    loop = [(-h, 0.0), (h, 0.0), (h, T), (-h, T)]
    if start:
        loop = loop[::-1]
    sg = -1.0 if start else 1.0
    geo.face([geo.v(sw._pt(i, w, n)) for w, n in loop], [(sg * w * 0.35, n * 0.35) for w, n in loop], "web_ret")


def _sweep(geo, P, N, taper=None, small=("under",), u0=0.0, thin=True):
    P, N = np.asarray(P, float), np.asarray(N, float)
    k = np.ones(len(P)) if taper is None else np.asarray(taper, float)
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]
    P, N, k = P[keep], N[keep], k[keep]
    if thin:
        P, N, k = G.thin(P, TOL, N, k[:, None])
        k = k[:, 0]
    return G.Sweep(geo, P, N, G.strip_section(W, T), "web_ret", small=small, caps=False, taper=k, u0=u0)


def _on(sw, s, w=0.0, lift=0.0):
    """Points lift above a Sweep's top face at lengths s along it, w across; and the Sweep's out direction there."""
    s = np.atleast_1d(np.asarray(s, float))
    p, t, a, n = sw.frame(s)
    w = np.broadcast_to(np.asarray(w, float), s.shape)
    lift = np.broadcast_to(np.asarray(lift, float), s.shape)
    return p + a * w[:, None] + n * (T + lift)[:, None], n


def _stations(sw, s0, s1, step=0.004):
    """Lengths along a Sweep from s0 to s1 (either order): its own cross lines in between, and none farther apart
    than step, so that a layer laid on it bends where it bends."""
    lo, hi = min(s0, s1), max(s0, s1)
    own = sw.s - sw.s[0]
    st = np.unique(np.r_[lo, hi, own[(own > lo + 1e-5) & (own < hi - 1e-5)]])
    out = [st[0]]
    for x in st[1:]:
        n = int(math.ceil((x - out[-1]) / step - 1e-9))
        out += list(np.linspace(out[-1], x, n + 1)[1:])
    st = np.array(out)
    return st if s1 >= s0 else st[::-1]


# ---- the buckle on the pack ----------------------------------------------------------------------------------------
class _Buckle:
    """Where one strap's buckle lies: on the pack's highest point under its footprint, turned so that the pulls of
    its two straps balance.
    o: the middle of the closed buckle's underside; x: toward +A along the pack's front; z: out; y = z cross x."""

    def __init__(self, which):
        self.which = which
        k = 0 if which == "upper" else 1
        self.a0 = L.RET_BUCKLE_A[k]
        self.h0 = float(LT.strap_h(which, self.a0))
        self.female, self.an_f = HW.sr1_female("retention")
        self.male, self.an_m = HW.sr1_male("retention")
        hx = L.HW_SR_1[0] / 2
        zf = self.box("female", "bar")[2] - CL - T            # the straps' undersides where they leave the buckle
        Pb, _ = LT.lay(self.a0 - hx, self.a0 + hx, self.h0, L.HW_SR_1[1], lift=LIFT, step=0.002)
        xb, db = Pb[:, 0] - self.a0, Pb[:, 1]                 # the pack under the buckle's footprint
        Ps, _ = LT.lay(-0.19, 0.19, lambda s: LT.strap_h(which, s), W, lift=LIFT, step=0.003)
        xs, ds = Ps[:, 0] - self.a0, Ps[:, 1]                 # and under the two straps

        def seat(m):
            """The buckle laid on the pack with slope m: where it touches, and the turning pull of the two taut
            straps about that point (they leave its ends for the pack's nearest high points)."""
            i = int(np.argmax(db - m * xb))
            c = np.array([xb[i], db[i]])
            ex, ez = G.unit(np.array([1.0, m])), G.unit(np.array([-m, 1.0]))
            o = np.array([0.0, db[i] - m * xb[i]])
            pm, pf = o - ex * hx + ez * Z_MALE, o + ex * hx + ez * zf
            kl, kr = xs < pm[0] - 0.002, xs > pf[0] + 0.002
            il = int(np.argmax((ds[kl] - pm[1]) / (pm[0] - xs[kl])))
            ir = int(np.argmax((ds[kr] - pf[1]) / (xs[kr] - pf[0])))
            ul = G.unit(np.array([xs[kl][il], ds[kl][il]]) - pm)
            ur = G.unit(np.array([xs[kr][ir], ds[kr][ir]]) - pf)
            return float(_cross((0.0, 0.0), pm - c, ul) + _cross((0.0, 0.0), pf - c, ur)), c

        lo, hi = -0.25, 0.25
        for _ in range(40):                                   # it settles where the two pulls balance (or on two
            m = 0.5 * (lo + hi)                               # points, where the balance jumps)
            if seat(m)[0] > 0:
                lo = m
            else:
                hi = m
        m = 0.5 * (lo + hi)
        c = seat(m)[1]
        self.x = G.unit(np.array([1.0, m, 0.0]))
        self.z = G.unit(np.array([-m, 1.0, 0.0]))
        self.y = np.cross(self.z, self.x)
        self.o = np.array([self.a0, c[1] - m * c[0], self.h0])
        self.rest = (float(c[0]), m)

    def loc(self, x, z, y=0.0):
        return self.o + self.x * x + self.z * z + self.y * y

    def locs(self, XZ):
        XZ = np.asarray(XZ, float)
        return self.o + XZ[:, :1] * self.x + XZ[:, 1:2] * self.z

    def box(self, half, name):
        """A bar's box in the buckle's x-z plane (x0, x1, z0, z1), grown to hold the piece's own points over the bar
        (the toothed bar's ridges stand above its anchor box)."""
        g, an = (self.female, self.an_f) if half == "female" else (self.male, self.an_m)
        bar = an["bars"][name]
        cx, cz, hx, hz = float(bar["a"][0]), float(bar["a"][2]), bar["size"][0] / 2, bar["size"][1] / 2
        V = np.array(g.verts)
        k = (V[:, 0] > cx - hx + 0.0002) & (V[:, 0] < cx + hx - 0.0002) & (np.abs(V[:, 1]) < 0.0118)
        z1 = max(cz + hz, V[k, 2].max()) if k.any() else cz + hz
        return cx - hx, cx + hx, cz - hz, z1

    def geos(self):
        f, wf = HW.put(self.female, self.an_f, self.o, self.x, self.z, "retention_%s_buckle_female" % self.which)
        m, wm = HW.put(self.male, self.an_m, self.o, self.x, self.z, "retention_%s_buckle_male" % self.which)
        return [f, m], wf, wm


def _cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def _fillet_xz(bk, corners, radii, step=0.00025):
    """A line in the buckle's x-z plane through corner points (x, z) with rounded inner corners -> carrier points."""
    C = [(x, 0.0, z) for x, z in corners]
    P = G.fillet(C, radii if np.isscalar(radii) else list(radii), step)
    return bk.locs(P[:, [0, 2]])


# ---- the standing part: seam to buckle -----------------------------------------------------------------------------
def _standing_line(bk, side, z_end):
    """The underside (face F0) of a standing part from its cut end on the panel's edge to the buckle's strap end
    (x = side * 34 mm, z_end above the buckle's underside), with the out direction at each point. In plan it is the
    tight line over everything under the strap's width."""
    which = bk.which
    hx = L.HW_SR_1[0] / 2
    pb = bk.loc(side * hx, z_end)
    s0 = bk.a0 + side * (hx + 0.002)
    P, _ = LT.lay(s0, side * L.S_SEAM, lambda s: LT.strap_h(which, s), W, lift=LIFT, step=0.004)
    P = P[P[:, 1] > L.PANEL_T + 0.004]                         # the pack's rear corner turns in behind the panel
    d1 = L.PANEL_T + 0.0006
    v1 = np.array([side * (L.HALF_W + EDGE_GAP), d1, float(LT.strap_h(which, side * (L.S_SEAM - d1)))])
    hs = lambda d: float(LT.strap_h(which, side * (L.S_SEAM - d)))
    d0 = ANCHOR_D0 + 0.5 * W * abs(hs(0.012) - hs(0.002)) / 0.010    # a climbing strap's square end: its low corner
    d0 = min(d0, d1 - 0.0015)                                        # stays on the edge face too
    v0 = np.array([side * (L.HALF_W + EDGE_GAP), d0, hs(d0)])
    hull = []
    for p in [pb] + list(P) + [v1]:
        q = (side * p[0], p[1])
        while len(hull) >= 2 and _cross(hull[-2][0], hull[-1][0], q) >= -1e-12:
            hull.pop()
        hull.append((q, p))
    H = np.array([p for _, p in hull])
    # a taut strap is straight between the points it touches: heights by length along the tight line
    touch = np.array([k for k, (_, p) in enumerate(hull)])
    ell = G.arclen(H[:, :2])
    for a, b in zip(touch[:-1], touch[1:]):
        if b - a > 1:
            H[a:b + 1, 2] = np.interp(ell[a:b + 1], [ell[a], ell[b]], [H[a, 2], H[b, 2]])
    bend = G.fillet([H[-2], v1, v0], ANCHOR_BEND, 0.0005)       # round the panel's edge
    line = np.vstack([H[:-2], bend])
    line = G.resample(line, 0.001)
    t = G.tangents(line[:, :2])
    N = np.stack([-t[:, 1] * side, t[:, 0] * side, np.zeros(len(t))], 1)
    return line[::-1], N[::-1], H                               # seam first


def _standing(geo, bk, side):
    """Sweep A of a piece: from the cut end on the panel's edge to the hidden place under the buckle's bar where
    the next Sweep takes over. Returns the Sweep, the length along it at the buckle's strap end and at the bar."""
    hx = L.HW_SR_1[0] / 2
    if side > 0:
        x0, x1, z0, z1 = bk.box("female", "bar")
        z_in = z0 - CL - T                                      # pressed up under the end bar
        x_in = 0.5 * (x0 + x1)
    else:
        x0, x1, z0, z1 = bk.box("male", "ladder")
        z_in = Z_MALE                                           # flat under the rear bar and the toothed bar
        x_in = 0.5 * (x0 + x1)
    P, N, hull = _standing_line(bk, side, z_in)
    P = np.vstack([P, bk.loc(x_in, z_in)])
    N = np.vstack([N, bk.z])
    s = G.arclen(P)
    s_end = s[-2]
    taper = 1.0 - PINCH * _smooth((s - (s_end - 0.012)) / 0.010)
    sw = _sweep(geo, P, N, taper)
    _cap(geo, sw, 0, True)
    half = W / 2
    n = max(2, int(ANCHOR_TACK_LEN / 0.001) + 1)
    sw._sew(np.full(n, ANCHOR_TACK), np.linspace(-ANCHOR_TACK_LEN / 2, ANCHOR_TACK_LEN / 2, n), "tack", width=TACK_W)
    return sw, s_end, sw.length, hull, half


# ---- R1 / R3: the female piece -------------------------------------------------------------------------------------
def _female_piece(bk):
    which = bk.which
    g = G.Geo("retention_%s_female_strap" % which)
    A, s_end, s_bar, hull, half = _standing(g, bk, 1)
    x0, x1, z0, z1 = bk.box("female", "bar")
    xm = 0.5 * (x0 + x1)
    # face F1 round the bar: under it, up through the slot, back over it
    wrap = _fillet_xz(bk, [(xm, z0 - CL), (x0 - CL, z0 - CL), (x0 - CL, z1 + CL), (x1 - 0.0004, z1 + CL)], BEND_R)
    t = G.tangents(wrap)
    Nw = np.cross(t, bk.y)
    # the fold-back: down from the bar's top onto the standing part, held flat by the tack, cut end 25 from the bar
    high = float((bk.loc(x1, z1 + CL) - _on(A, s_end)[0][0]) @ bk.z)      # the bar's top above the standing part
    u = np.r_[np.linspace(0.0008, FOLD_TACK - 0.002, 12), FOLD_TACK, FOLD_TACK + 0.002, L.RET_FOLD]
    f = np.clip(1.0 - u / (FOLD_TACK - 0.0015), 0.0, 1.0)
    lift = GAP + (high - GAP) * (0.45 * f + 0.55 * (0.5 - 0.5 * np.cos(math.pi * f)))
    lift = lift + FOLD_END_CURL * _smooth((u - FOLD_TACK - 0.001) / (L.RET_FOLD - FOLD_TACK - 0.001))
    skew = SKEW_FOLD[which] * u / L.RET_FOLD
    fold, Nf = _on(A, s_end - u, skew, lift)
    P, N = np.vstack([wrap, fold]), np.vstack([Nw, Nf])
    s = G.arclen(P)
    s_top = s[len(wrap) - 1]
    taper = 1.0 - PINCH * (1.0 - _smooth((s - s_top - 0.004) / 0.010))
    B = _sweep(g, P, N, taper, u0=A.length)
    _cap(g, B, len(B.P) - 1, False)
    B.tack(s_top + FOLD_TACK - 0.0008, half, inset=0.001, width=TACK_W, thread="black")
    an = dict(anchor=A.P[0].copy(), line=A.P.copy(), line_out=A.N.copy(), bar=bk.loc(xm, 0.5 * (z0 + z1)),
              fold_end=B.at(B.length, 0.0)[0], length=A.length + B.length, hull=hull)
    return g, an


# ---- R2 / R4: the male piece and its tail ---------------------------------------------------------------------------
def _upper_tail(p0, d0, n0, q, side=-1):
    """The free part of a tail that droops diagonally: leaves the strap along d0 (out direction n0), turns round the
    corner more slowly than the pack does (so it stands off it), pitches down and rolls about its own length as it
    goes (twist < 0: the face that showed on the strap turns downward and in).
    Returns points on face F1 (the underside as it left the strap) and the direction from F1 to F0."""
    free = q["length"] - q["along"]
    n = 30
    t = np.linspace(0.0, 1.0, n + 1)
    a0 = math.atan2(-d0[1], -d0[0] * -side)                    # heading in plan: 0 along the front toward -A
    p_0 = math.asin(float(np.clip(-d0[2], -1, 1)))
    a = a0 + math.radians(q["turn"]) * t ** q["e_turn"]
    p = p_0 + (math.radians(q["pitch"]) - p_0) * t ** q["e_pitch"]
    b = math.radians(q["twist"]) * t ** q["e_twist"]
    Tn = np.stack([side * np.cos(a) * np.cos(p), -np.sin(a) * np.cos(p), -np.sin(p)], 1)
    P = np.vstack([p0, p0 + np.cumsum(0.5 * (Tn[:-1] + Tn[1:]) * (free / n), axis=0)])
    nh = np.stack([side * np.sin(a), np.cos(a), np.zeros(n + 1)], 1)
    up = G.unit(np.cross(nh, Tn) * -side)
    up = up * np.sign(up[:, 2:3])
    N = G.unit(np.cos(b)[:, None] * nh + np.sin(b)[:, None] * up)
    return P, N


def _ribbon(geo, XL, XR, NL, NR, uL, uR):
    """A strip of webbing from its cross lines, which need not be square to it: the points of its under face at the
    left (w = -W/2) and right edge of each line, the out direction there and the length along the strip (for the
    uv). The same four islands as a Sweep's strip section, all full size (both faces of a loose tail show)."""
    XL, XR, NL, NR = (np.asarray(x, float) for x in (XL, XR, NL, NR))
    rows = [geo.vs(XL), geo.vs(XR), geo.vs(XR + NR * T), geo.vs(XL + NL * T)]
    us = [uL, uR, uR, uL]
    for ja, jb, ea, eb in ((0, 1, 0.0, W), (1, 2, 0.0, T), (2, 3, 0.0, W), (3, 0, 0.0, T)):
        for i in range(len(XL) - 1):
            geo.face((rows[ja][i], rows[jb][i], rows[jb][i + 1], rows[ja][i + 1]),
                     ((us[ja][i], -ea), (us[jb][i], -eb), (us[jb][i + 1], -eb), (us[ja][i + 1], -ea)), "web_ret")
    return rows


def _lower_tail(p0, d1, a1, n1, q, free):
    """The free part of a tail that folds over and hangs, as a strip that is nowhere stretched: flat in the plane it
    left its strap in, then round a roll that lies BEHIND that plane along the slanting line that turns "along the
    strap" into "straight down" (so its other face comes out), then hanging in the plane 2 r behind, curling a
    little off the pack; a U turn at the end and the hem back up the face that now shows.
    p0, d1, a1, n1: where it leaves (under-face middle, along, across, out); free: its length from there.
    -> f(l, w): under-face point and out direction at length l, w across; the cross lines (l at the left and right
    edge of each: those through the roll run along the roll, not square to the strip); the length at the fold."""
    h = W / 2
    R = q["fold_r"]
    down = np.array([0.0, 0.0, -1.0])
    d2 = G.unit(down - n1 * (down @ n1))
    ax = G.unit(d1 + d2)
    r2 = np.array([ax @ d1, ax @ a1])                           # the roll's direction on the flat strip
    m = np.array([abs(r2[1]), -math.copysign(1.0, r2[1]) * r2[0]])   # square to it, downstream
    m3 = m[0] * d1 + m[1] * a1
    l0 = q["fold_at"]
    arc = math.pi * R

    def flat(l, w):
        dq = np.array([l - l0, w])
        xc, t = float(dq @ m), float(dq @ r2)
        B = p0 + l0 * d1 + t * ax
        if xc <= 0.0:
            return B + xc * m3, n1
        if xc < arc:
            ph = xc / R
            rad = math.cos(ph) * n1 + math.sin(ph) * m3
            return B - R * n1 + R * rad, rad
        return B - 2 * R * n1 - (xc - arc) * m3, -n1

    def edge_l(xc, w):                                          # length along the strip where the line at xc meets w
        t = (w - xc * m[1]) / r2[1]
        return l0 + xc * m[0] + t * r2[0]

    rows = [(0.0, 0.0)] + [(edge_l(x, -h), edge_l(x, h)) for x in np.linspace(0.0, arc, 9)]
    if min(rows[1]) < 0.0015:
        raise ValueError("the fold starts before the tail has left its strap")
    lh = max(rows[-1]) + 0.003                                  # square again, the hang begins
    Rc = q["curl"]

    def f(l, w):
        if l <= lh:
            return flat(l, w)
        Pb, _ = flat(lh, w)
        th = (l - lh) / Rc
        return (Pb + Rc * math.sin(th) * d2 + Rc * (1.0 - math.cos(th)) * n1,
                -math.cos(th) * n1 + math.sin(th) * d2)

    if free - HEM < lh + 0.002:
        raise ValueError("the tail is too short for its fold and hem")
    st = [lh] + list(np.linspace(lh, free - HEM, max(2, int(math.ceil((free - HEM - lh) / 0.012)) + 1))[1:])
    st += list(free - HEM * np.array([0.8, 0.58, HEM_TACK / HEM, 0.15, 0.0]))
    rows += [(x, x) for x in st]
    return f, rows, free


def _hemmed(f, rows, l_end, t_end):
    """Cross lines -> the strip's points with the U turn at l_end (out direction of the strip's run there: t_end)
    and the hem lying back on the under face: XL, XR, NL, NR, uL, uR (length along the strip at each point)."""
    h = W / 2
    out = [[], [], [], [], [], []]

    def put(pl, pr, nl, nr, ul, ur):
        for k, x in enumerate((pl, pr, nl, nr, ul, ur)):
            out[k].append(x)

    for la, lb in rows:
        (pl, nl), (pr, nr) = f(la, -h), f(lb, h)
        put(pl, pr, nl, nr, la, lb)
    for ph in np.linspace(0.0, math.pi, 7)[1:-1]:
        for_w = []
        for w in (-h, h):
            e, ne = f(l_end, w)
            rad = math.cos(ph) * ne + math.sin(ph) * t_end
            for_w.append((e - ne * HEM_R + HEM_R * rad, rad))
        put(for_w[0][0], for_w[1][0], for_w[0][1], for_w[1][1], l_end + HEM_R * ph, l_end + HEM_R * ph)
    for lm in l_end - HEM * np.array([0.0, 0.15, HEM_TACK / HEM, 0.58, 0.8, 1.0]):
        flare = HEM_FLARE * _smooth((l_end - lm - HEM_TACK - 0.002) / (HEM - HEM_TACK - 0.002)) ** 1.5
        (pl, nl), (pr, nr) = f(lm, -h), f(lm, h)
        u = l_end + HEM_R * math.pi + (l_end - lm)
        put(pl - nl * (2 * HEM_R + flare), pr - nr * (2 * HEM_R + flare), -nl, -nr, u, u)
    return [np.array(x) for x in out]


def _male_piece(bk):
    which = bk.which
    q = TAIL[which]
    g = G.Geo("retention_%s_male_strap" % which)
    A, s_end, s_bar, hull, half = _standing(g, bk, -1)
    lx0, lx1, lz0, lz1 = bk.box("male", "ladder")
    rx0, rx1, rz0, rz1 = bk.box("male", "rear")
    xm = 0.5 * (lx0 + lx1)
    z1 = Z_MALE + T                                             # the standing part's top under the bars
    zt = z1 + GAP                                               # the tail's underside on it
    if zt + T > rz0 - 0.0002:
        raise ValueError("the tail does not fit under the buckle's rear bar")
    # face F1: under the toothed bar, up through the slot "in", back over the bar, down through the slot "out",
    # out under the rear bar on top of the standing part
    wrap = _fillet_xz(bk, [(xm, z1), (lx1 + CL, z1), (lx1 + CL, lz1 + CL), (lx0 - CL, lz1 + CL), (lx0 - CL, zt),
                           (rx0 - 0.0006, zt)], [BEND_R, BEND_R, BEND_R, BEND_R + T])
    t = G.tangents(wrap)
    Nw = -np.cross(t, bk.y)
    # the tail lies along its own strap, sagging a little across it
    sA = _stations(A, s_end - 0.0015, s_end - q["along"], 0.004 if q["along"] > 0.03 else 0.002)
    u = s_end - sA
    wdn = -1.0 if A.W[len(A.W) // 2][2] > 0 else 1.0            # across, downward
    lie, Nl = _on(A, sA, wdn * q["sag"] * (u / q["along"]) ** 2, GAP + 0.0006 * _smooth((u - q["along"] + 0.012) / 0.012))
    P, N = np.vstack([wrap, lie]), np.vstack([Nw, Nl])
    s = G.arclen(P)
    s_out = s[len(wrap) - 1]
    taper = 1.0 - PINCH * (1.0 - _smooth((s - s_out - 0.002) / 0.010))
    B = _sweep(g, P, N, taper, u0=A.length)
    free_from = len(g.verts)
    if which == "lower":
        # the free part as a folded strip: it leaves where Sweep B ends, with B's own frame there
        p0, d1, a1, n1 = B.P[-1], B.T[-1], B.W[-1], B.N[-1]
        f, rows, l_end = _lower_tail(p0, d1, a1, n1, q, q["length"] - q["along"])
        _, ne = f(l_end, 0.0)
        t_end = G.unit(f(l_end, 0.0)[0] - f(l_end - 0.002, 0.0)[0])
        u0 = A.length + B.length
        XL, XR, NL, NR, uL, uR = _hemmed(f, rows, l_end, t_end)
        ids = _ribbon(g, XL, XR, NL, NR, uL + u0, uR + u0)
        loop = [(-half, 0.0), (half, 0.0), (half, T), (-half, T)]             # the hem's heat-cut end
        g.face([g.v(g.verts[ids[k][-1]]) for k in range(4)], [(w * 0.35, n * 0.35) for w, n in loop], "web_ret")
        ws = np.linspace(-half + 0.001, half - 0.001, max(2, int(2 * (half - 0.001) / 0.001) + 1))
        for hem in (False, True):                                             # the black tack: on the tail, on the hem
            pts = []
            for w in ws:
                pp, nn = f(l_end - HEM_TACK, w)
                pts.append(pp + nn * T if not hem else pp - nn * (2 * HEM_R + T))
            u = u0 + (l_end - HEM_TACK if not hem else l_end + HEM_R * math.pi + HEM_TACK)
            g.stitch(np.array(pts), "tack", uv=np.stack([np.full(len(ws), u), -(half - ws)], 1), width=HEM_TACK_W,
                     thread="black")
        e = f(l_end, 0.0)[0]
        an = dict(anchor=A.P[0].copy(), line=A.P.copy(), line_out=A.N.copy(), bar=bk.loc(xm, 0.5 * (lz0 + lz1)),
                  tail_leaves=p0.copy(), tail_end=e.copy(), tail=q["length"],
                  length=A.length + B.length + float(uL[-1]), hull=hull, free_from=free_from,
                  tail_line=np.array([f(x, 0.0)[0] for x in np.linspace(0.0, l_end, 40)]),
                  tail_out=np.array([f(x, 0.0)[1] for x in np.linspace(0.0, l_end, 40)]))
        return g, an
    # the free part, the fold at its end and the hem lying back on face F1
    p0, d0, n0 = lie[-1], G.unit(lie[-1] - lie[-2]), Nl[-1]
    Pf, Nf = _upper_tail(p0, d0, n0, q)
    sf = G.arclen(Pf)
    keep = sf < sf[-1] - HEM - 0.002                            # cross lines at the hem's cut end and under it
    st = np.r_[sf[keep], sf[-1] - HEM * np.array([1.0, 0.8, 0.58, HEM_TACK / HEM, 0.15, 0.0])]
    Pf = np.stack([np.interp(st, sf, Pf[:, i]) for i in range(3)], 1)[1:]
    Nf = G.unit(np.stack([np.interp(st, sf, Nf[:, i]) for i in range(3)], 1))[1:]
    sf = st[1:]
    Tf = G.tangents(np.vstack([p0, Pf]))[1:]
    Nf = G.unit(Nf - Tf * np.sum(Nf * Tf, 1, keepdims=True))
    k = np.where(sf > sf[-1] - HEM - 1e-6)[0]
    if len(k) < 3:
        raise ValueError("too few cross lines under the tail's hem")
    th = np.linspace(0.0, math.pi, 7)[1:-1]
    e, ne, te = Pf[-1], Nf[-1], Tf[-1]
    turn = e - ne * HEM_R + HEM_R * (np.outer(np.cos(th), ne) + np.outer(np.sin(th), te))
    Nt = np.outer(np.cos(th), ne) + np.outer(np.sin(th), te)
    back = k[::-1]
    flare = HEM_FLARE * _smooth((sf[-1] - sf[back] - HEM_TACK - 0.002) / (HEM - HEM_TACK - 0.002)) ** 1.5
    hem, Nh = Pf[back] - Nf[back] * (2 * HEM_R + flare)[:, None], -Nf[back]
    P2 = np.vstack([p0, Pf, turn, hem])
    N2 = np.vstack([n0, Nf, Nt, Nh])
    C = _sweep(g, P2, N2, small=(), u0=A.length + B.length, thin=False)
    _cap(g, C, len(C.P) - 1, False)
    s_fold = sf[-1] + HEM_R * math.pi / 2                        # C's length at the fold's outermost line
    C.tack(s_fold - HEM_TACK, half, inset=0.001, width=HEM_TACK_W, thread="black")           # seen on the tail
    C.tack(s_fold + HEM_TACK, half, inset=0.001, width=HEM_TACK_W, thread="black")           # and on the hem
    an = dict(anchor=A.P[0].copy(), line=A.P.copy(), line_out=A.N.copy(), bar=bk.loc(xm, 0.5 * (lz0 + lz1)),
              tail_leaves=p0.copy(), tail_end=e.copy(), tail=q["length"], length=A.length + B.length + C.length,
              hull=hull, free_from=free_from, tail_line=np.vstack([p0, Pf]), tail_out=np.vstack([n0, Nf]))
    return g, an


# ---- all of it ------------------------------------------------------------------------------------------------------
def build_with_anchors(pose=None):
    """-> (list of Geo, anchors). anchors[which] for which in "upper", "lower", all in the carrier frame:
        buckle   origin (middle of the closed buckle's underside), x (toward +A), z (out), female / male: the
                 hardware anchors of the two halves (bars, slots, mate, pads ...)
        female   the +A piece: anchor (middle of its cut end's underside on the panel's edge), line / line_out (its
                 standing part's underside from the seam to under the bar, and the out direction), bar (middle of
                 the end bar it goes round), fold_end, length
        male     the -A piece: anchor, line, line_out, bar (the toothed bar), tail_leaves (where the tail leaves its
                 own strap), tail_end (the fold at the end of the tail), tail (its length from the buckle), length
    """
    geos, an = [], {}
    for which in ("upper", "lower"):
        bk = _Buckle(which)
        gf, af = _female_piece(bk)
        gm, am = _male_piece(bk)
        hw, wf, wm = bk.geos()
        geos += [gf, gm] + hw
        an[which] = dict(buckle=dict(origin=bk.o.copy(), x=bk.x.copy(), z=bk.z.copy(), female=wf, male=wm, rest=bk.rest),
                         female=af, male=am)
    return geos, an


def build(pose=None):
    return build_with_anchors(pose)[0]


# ---- checks and previews ---------------------------------------------------------------------------------------------
def bar_hits(geos, an):
    """Webbing points inside a buckle bar's box: [(piece, bar, count)]; must be empty."""
    bad = []
    for which in ("upper", "lower"):
        b = an[which]["buckle"]
        x, z = b["x"], b["z"]
        y = np.cross(z, x)
        web = [g for g in geos if g.name.startswith("retention_%s_" % which) and set(g.mats) == {"web_ret"}]
        for half in ("female", "male"):
            for name, bar in b[half]["bars"].items():
                c = 0.5 * (bar["a"] + bar["b"])
                hy = 0.5 * np.linalg.norm(bar["b"] - bar["a"])
                for g in web:
                    V = np.array(g.verts) - c
                    inside = ((np.abs(V @ x) < bar["size"][0] / 2 - 5e-5) & (np.abs(V @ z) < bar["size"][1] / 2 - 5e-5)
                              & (np.abs(V @ y) < hy))
                    if inside.any():
                        bad.append((g.name, "%s.%s" % (half, name), int(inside.sum())))
    return bad


def self_hits(geos, an, least=0.0002):
    """Points of a male piece's free tail inside (or nearer than least above) its own standing part:
    [(piece, count, worst in mm)]; must be empty."""
    bad = []
    for which in ("upper", "lower"):
        g = [x for x in geos if x.name == "retention_%s_male_strap" % which][0]
        a = an[which]["male"]
        V = np.array(g.verts)[a["free_from"]:]
        P, N = a["line"], a["line_out"]
        Tn = G.tangents(P)
        Wd = np.cross(N, Tn)
        worst, cnt = 1.0, 0
        for v in V:
            i = int(np.argmin(np.linalg.norm(P - v, axis=1)))
            d = v - P[i]
            if abs(d @ Tn[i]) > 0.003 or abs(d @ Wd[i]) > W / 2 + 0.0002:
                continue
            dn = float(d @ N[i]) - T
            if -0.004 < dn < least:
                cnt += 1
                worst = min(worst, dn)
        if cnt:
            bad.append((g.name, cnt, round(worst / MM, 2)))
    return bad


def pack_hits(geos, least=0.0002):
    """Webbing and buckle points nearer the pack than least (or inside it): [(piece, count, worst in mm)]."""
    bad = []
    for g in geos:
        V = np.array(g.verts)
        V = V[(V[:, 1] > 0.030) & (V[:, 2] > 0.200) & (V[:, 2] < 0.430)]
        if len(V):
            c = clearance(V)
            if (c < least).any():
                bad.append((g.name, int((c < least).sum()), round(float(c.min()) / MM, 2)))
    return bad


if __name__ == "__main__":
    import shape_preview as sp
    import assemble as AS
    out = Path("F:/ACM-Extended/_review/talon-b435/work/parts/retention")
    out.mkdir(parents=True, exist_ok=True)
    geos, an = build_with_anchors()
    print("faces", sum(len(g.faces) for g in geos), {g.name[10:]: len(g.faces) for g in geos})
    print("stitch lines", sum(len(g.stitches) for g in geos), " check", AS.check(geos))
    print("bar hits", bar_hits(geos, an), " pack hits", pack_hits(geos), " self hits", self_hits(geos, an))
    for which in ("upper", "lower"):
        a = an[which]
        print(which, "buckle at", np.round(a["buckle"]["origin"] / MM, 1), "x", np.round(a["buckle"]["x"], 3),
              "rests at x %.1f mm, slope %.3f" % (a["buckle"]["rest"][0] / MM, a["buckle"]["rest"][1]))
        for half in ("female", "male"):
            h = a[half]
            print("   %-6s anchor %s  length %.0f  touches the pack at %d points" % (
                half, np.round(h["anchor"] / MM, 1), h["length"] / MM, len(h["hull"]) - 2))
        print("   tail end", np.round(a["male"]["tail_end"] / MM, 1))
    tones = {"web_ret": (92, 92, 98), "plastic": (30, 30, 32), "cordura": (62, 62, 66), "web_pals": (52, 52, 56)}
    ctx = geos + AS.build(L.studio(), modules=("back", "pocket", "litter"), quiet=True)
    photo = (145, 3)                                             # as black_60-0009_front_right_buckles_fullres.jpg
    sp.sheet(ctx, [photo, "front", "side", (-58, 12)], str(out / "retention.png"), size=1100, tones=tones,
             zoom=(0.0, 0.10, 0.30, 0.26))
    for name, view, zoom in (("photo", photo, (-0.02, 0.15, 0.300, 0.15)),
                             ("front", "front", (0.0, 0.2, 0.325, 0.11)),
                             ("upper_buckle", (172, 8), (-0.004, 0.205, 0.380, 0.045)),
                             ("lower_buckle", (172, 8), (-0.008, 0.205, 0.267, 0.045)),
                             ("upper_under", (180, -55), (-0.004, 0.205, 0.380, 0.045)),
                             ("top", (180, 80), (-0.004, 0.19, 0.380, 0.06)),
                             ("upper_tail", photo, (-0.085, 0.2, 0.350, 0.05)),
                             ("lower_tail", photo, (-0.095, 0.2, 0.235, 0.05)),
                             ("tails_front", (188, 5), (-0.075, 0.2, 0.290, 0.12)),
                             ("tails_side", (-95, 6), (-0.10, 0.15, 0.290, 0.12)),
                             ("side_l", (118, 8), (0.10, 0.08, 0.315, 0.13)),
                             ("seam_l", (60, 10), (0.10, 0.01, 0.315, 0.12)),
                             ("rear_side", (-52, 10), (0.10, 0.06, 0.315, 0.14))):
        sp.render(ctx, view, str(out / ("%s.png" % name)), size=1000, zoom=zoom, tones=tones)
