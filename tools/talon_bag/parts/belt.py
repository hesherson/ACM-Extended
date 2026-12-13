"""The waist belt, both sides: anchor stub W1, slider H5, belt strap W2 with its tail W2a, padded wing W3, keeper W4,
surplus W5 and the 2 in buckle H6 (SPEC.md 2.5, 3, 4 and section 6 "Belt"; region_belt.md).

    python tools/talon_bag/parts/belt.py [studio] [worn] [pack]
        writes work/parts/belt/*.png and prints counts, assemble.check and every edge that passes through a face

Per side, from the panel's bottom corner outward along pose.belt[side] BY LENGTH:

    W1   2 in stub: flat on the panel's outer face (A 55..100, H 3..53), three vertical rows, out past the side edge,
         doubled to the slider, a loop round its CENTRE bar; the returning end lies hidden under the stub on the panel
    H5   2 in tri-glide, its face on the pose line's out side, its bars square to the belt as it leaves
    W2a  the tail: out from under the slider's rear bar, steered along pose.belt_tail[side]; where that line turns
         edgewise more than webbing can (a half hanging free), the tail takes one flat fold instead and hangs on
    W2   the belt strap (same strip as the tail): under the rear bar, up, over the centre bar (on top of the stub),
         down, under the forward bar, bare webbing, into the wing; out of the wing's front end, bare webbing, under
         the keeper, up through the buckle half's slot, back over its toothed bar, down, out under its rear bar ON
         the standing part
    W5   the surplus (still the same strip): back under the keeper, a springy loop toward the wing, back under the
         keeper, its end folded under 25 and bar-tacked, pointing at the buckle
    W3   the wing: a closed sleeve of body fabric (no webbing shows on it), pad on the body side of the strap
    W4   the keeper: a closed 1 in band round the belt and the surplus
    H6   the buckle: male half on the +A strap, female on the -A strap (black, SPEC 3 H6)

pose.belt_closed: the two lines meet and the buckle is closed on their common end; otherwise each line carries its
own half at its end. A line that is too short for stub + bare + wing + bare + buckle half (the worn poses' 0.31 m
hanging lines are) is carried on straight along its end direction (anchors[side]["extended"] says by how much).

The belt and the tail are laid as ribbons: straight under the slider, then steered along their pose lines, bending
freely over the face, hardly edgewise, twisting slowly (_steer). A line a ribbon can follow is followed exactly.
Every strip is a Sweep along its physical under face, so it hugs what it goes round and its thickness stands away
from it; layers lie 0.3 to 0.45 mm clear of each other and of the bars.

build(pose) -> list of Geo;  build_with_anchors(pose) -> (list of Geo, {side: anchors});
crossings(mine, others) -> every edge of one piece that passes through a face of another (must be empty)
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
from parts import back as BACK                       # noqa: E402

MM = 0.001

# ---- numbers that are not in layout.py ------------------------------------------------------------------------
T = L.BELT_T                  # 2 in webbing thickness (SPEC 2.5 W2: 1.2-1.5)
HALF = L.BELT_W / 2
GAP = 0.0004                  # air between two layers that lie on each other (task rule: 0.3 to 0.5 mm)
CL = 0.00035                  # air between webbing and the bar it goes round
E = CL + T / 2                # so a strap's middle is this far from a bar's face
SLOT_PINCH = 0.012            # the webbing gathers this much in the slider's slots (50.5 wide for 50 webbing)
# W1 (SPEC 2.5 W1, region_belt 3.1): 40-45 on the panel, rows 3, 11 and 21 mm in from the side edge
STUB_ROW_TILT = (0.0004, -0.0005, 0.0003)     # the rows are not quite parallel (blk_rear_wing_right.jpg)
STUB_RETURN_A = 0.0892        # the returning end stops here: outboard of the shoulder strap's corner loop (A 55..89)
STUB_RAMP = (0.0860, 0.0885)  # where the stub steps up onto its own returning end
STUB_CLOSE = 0.0095           # the loop round the centre bar closes this far from the bar's middle
STUB_STEM = 0.003             # and runs doubled from there
STUB_TWIST_FROM = 0.1060      # the free stub starts to twist toward the slider's bar from this A on
STUB_GAP = 0.0003             # air under the stub on the panel (the shoulder strap's lower end lies over it)
TG_BAR_SINK = 0.0012          # the slider's centre bar: its ends sink this far into the rails (hardware.py triglide_2)
# W2 (SPEC 2.5 W2, region_belt 3.3 and 3.6)
LEAD_STRAIGHT = 0.018         # the line is straight under the slider this far from its middle
# webbing is a ribbon: it bends freely over its face, hardly at all edgewise, and twists slowly. Past the slider
# the belt and the tail are steered along their pose lines within these limits (a pose line that asks for more is
# followed as closely as a ribbon can)
BEND_FLAT = 0.012             # least radius, bending over the face
BEND_EDGE = 0.055             # least radius, bending edgewise
BEND_EDGE_TAIL = 0.075        # the same for the short loose tail: it carries no load and stays stiffer
TWIST = 30.0                  # rad per m at most
STEER = 0.120                 # a ribbon this far off its line heads back to it at 45 degrees (it does not snake)
# a loose tail whose line turns edgewise more than TAIL_FOLD_FROM does what webbing does: one flat fold, laid over
# toward its outer face (region_belt 3.3: the tail is loose)
TAIL_WAVE = 0.0006            # a tail that is not folded bows this much, in and out, along its length
TAIL_FOLD_FROM = math.radians(75.0)
TAIL_FOLD_R = 0.0065          # the fold's radius at the webbing's middle: soft, and the tail clears the slider
TAIL_FOLD_CLEAR = 0.006       # the fold starts this far behind the slider at the least
BUCKLE_STRAIGHT = 0.014       # the line is straight this far before the buckle half's strap end
BUCKLE_EASE = 0.055
BARE_OPEN = 0.112             # wing to buckle half when the belt hangs open (SPEC 2.5 W2: 80-125)
BARE_MIN = 0.060
WING_GAP_MIN = 0.040          # slider middle to wing at the least (15 slider + 25 bare, SPEC 2.5 W2: 25-90)
# H6: where the strap goes through a half, measured from the closed buckle's middle toward that half's strap end
# (parts/hardware.py: _SR2, the "in" slot between the toothed bar and the body, the "out" slot behind the bar)
BK_END = 0.047                # strap end of a half
BK_IN = 0.03035               # up through here
BK_OUT = 0.0405               # down through here
BK_OVER = 0.01125             # the strap's middle over the toothed bar (bar top 10.2 + E)
BK_UNDER = 0.00225            # and under the rear bar's lip (3.3 - E)
BK_Z0 = 0.0003                # the half's flat face is this far above the standing strap's under face
REACH = {1: 0.0076, -1: 0.0265}               # how far a half reaches past the closed buckle's middle (male, female)
# W4, W5 (SPEC 2.5 W4/W5, region_belt 3.5/3.6; blk_rear_buckle.jpg: the male side's keeper sits further from the
# buckle and its folded end lies clear of the keeper, the female side's keeper is close and the end comes out of it)
KEEPER_T = 0.0012
KEEPER_GAP = {1: 0.040, -1: 0.019}            # buckle half's strap end to the keeper's near edge (10-40)
END_PAST = {1: 0.034, -1: 0.015}              # the surplus ends this far past the keeper toward the buckle (0-30)
LOOP_LEN = {1: 0.062, -1: 0.068}              # the springy loop past the keeper toward the wing (50-85)
LOOP_MIN = 0.030
LOOP_R = 0.0038               # the open fold at the loop's end: its two layers stand 7.6 apart there (5-8)
LOOP_BELLY = 0.0014           # its returning layer bows out this much between the fold and the keeper
END_FOLD = 0.025              # end folded under
END_TACK = 0.013              # bar tack this far from the end (12-15), 40 across, 3 wide
SKEW = {1: (0.0008, -0.0006), -1: (-0.0007, 0.0009)}   # the surplus layers lie a little off the standing part
# W3 (SPEC 2.5 W3, region_belt 3.4)
WING_LEN, WING_H, WING_T = L.WING
WING_ROW = L.WING_ROWS / 2    # the two lengthwise rows, each side of the middle
WING_R = WING_T / 2           # the long edges roll with this radius
WING_FLAT = WING_H - 2 * WING_R               # the flat of each face (nominal)
WING_ROLL = math.pi * WING_R
WING_PERIM = 2 * WING_FLAT + 2 * WING_ROLL    # about 167 (region_belt 3.4: one strip about 165 wide)
WING_TACK = 0.005             # rear end: 50 mm bar tack, 4 wide, this far in from the end (4-6)
WING_END_ROWS = (0.004, 0.0105)               # front end: two vertical rows, this far in from the end (6-7 apart)
WING_CORNER = 0.009           # rear end: the two corners round off (8-10)
WING_TUCK = (0.012, 0.007)    # front end, top corner tucked in: over this length, by this much
# the wing along its length (m from the rear end): outer face level over the webbing, thickness of the margins
# above and below the webbing, thickness over the webbing (the tack and the end rows squeeze it)
_WV = np.array([0.0, 1.5, 5.0, 9.0, 16.0, 28.0, 172.0, 184.0, 189.5, 193.0, 196.0, 198.5, 200.0]) * MM
_W_OUT = np.array([1.8, 2.0, 2.05, 2.15, 2.2, 2.2, 2.2, 2.2, 2.1, 2.1, 2.05, 2.0, 1.8]) * MM
_W_MAR = np.array([0.3, 3.2, 4.6, 5.6, 7.8, 10.0, 10.0, 7.6, 5.2, 4.7, 4.3, 3.2, 0.3]) * MM
_W_MID = np.array([2.2, 2.6, 2.7, 4.6, 7.8, 10.0, 10.0, 7.6, 3.6, 4.3, 3.4, 3.0, 2.2]) * MM
WING_STATIONS = np.array([0.0, 1.5, 5.0, 9.0, 16.0, 28.0, 46.0, 64.0, 82.0, 100.0, 118.0, 136.0, 154.0, 172.0, 184.0,
                          189.5, 193.0, 196.0, 198.5, 200.0]) * MM
MOUTH = 0.002                 # the belt strap ends this far inside each end of the wing
TOL = 0.00008                 # path points left out lie within this of the path kept
TAG = {1: "L", -1: "R"}


def _smooth(x, lo, hi):
    t = np.clip((np.asarray(x, float) - lo) / max(1e-9, hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# ---- a line with a frame --------------------------------------------------------------------------------------
class _Curve:
    """Points, along T, out N, across W = N x T (so T x W = N)."""

    def __init__(self, P, N):
        self.P = np.asarray(P, float)
        self.s = G.arclen(self.P)
        self.T = G.tangents(self.P)
        N = np.asarray(N, float)
        self.N = G.unit(N - self.T * np.sum(N * self.T, 1, keepdims=True))
        self.W = np.cross(self.N, self.T)
        self.length = float(self.s[-1])

    def frame(self, s):
        s = np.clip(np.asarray(s, float), 0.0, self.length)
        f = lambda A: np.stack([np.interp(s, self.s, A[:, k]) for k in range(3)], -1)   # noqa: E731
        return f(self.P), G.unit(f(self.T)), G.unit(f(self.W)), G.unit(f(self.N))

    def at(self, s, w=0.0, n=0.0):
        s = np.asarray(s, float)
        p, _, a, o = self.frame(s)
        w = np.broadcast_to(np.asarray(w, float), s.shape)
        n = np.broadcast_to(np.asarray(n, float), s.shape)
        return p + a * w[..., None] + o * n[..., None]

    def near(self, pt):
        a, d = self.P[:-1], self.P[1:] - self.P[:-1]
        ll = np.maximum(1e-18, np.sum(d * d, 1))
        t = np.clip(np.sum((np.asarray(pt, float) - a) * d, 1) / ll, 0.0, 1.0)
        k = int(np.argmin(np.linalg.norm(a + d * t[:, None] - pt, axis=1)))
        return float(self.s[k] + t[k] * math.sqrt(ll[k]))


def _hermite(p0, t0, p1, t1, n, k=1.0):
    """A smooth line from p0 (leaving along t0) to p1 (arriving along t1), n + 1 points."""
    d = float(np.linalg.norm(p1 - p0)) * k
    u = np.linspace(0.0, 1.0, n + 1)[:, None]
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * p0 + (u ** 3 - 2 * u ** 2 + u) * (t0 * d)
            + (-2 * u ** 3 + 3 * u ** 2) * p1 + (u ** 3 - u ** 2) * (t1 * d))


def _lerp_dirs(a, b, n):
    u = _smooth(np.linspace(0.0, 1.0, n + 1), 0.0, 1.0)[:, None]
    return G.unit(a * (1 - u) + b * u)


def _join(*parts):
    """Runs of (points, per-point arrays ...) one after the other, a point that repeats the one before dropped."""
    cols = [np.vstack([np.atleast_2d(p[k]) if np.ndim(p[k]) > 1 else np.asarray(p[k], float)[:, None] for p in parts])
            for k in range(len(parts[0]))]
    keep = np.r_[True, np.linalg.norm(np.diff(cols[0], axis=0), axis=1) > 2e-6]
    return [c[keep] for c in cols]


def _steer(p, t, n, C, length, s0=0.0, ds=0.002, edge=BEND_EDGE, s_min=0.0):
    """A ribbon laid from p (heading t, face n) along the line C from s0 on, for length: it bends over its face,
    hardly edgewise, twists slowly (BEND_FLAT, BEND_EDGE, TWIST). A line a ribbon can follow is followed exactly.
    -> (points, face directions), both (k, 3)."""
    p, t = np.asarray(p, float).copy(), G.unit(np.asarray(t, float))
    n = np.asarray(n, float)
    n = G.unit(n - t * (n @ t))
    steps = max(1, int(math.ceil(length / ds)))
    ds = length / steps
    P, N, s = [p.copy()], [n.copy()], s0

    def ref(x):
        q, tq, _, nq = (v[0] for v in C.frame(np.array([x])))
        if x > C.length:
            q = q + tq * (x - C.length)
        return q, tq, nq

    for _ in range(steps):
        cand = s + np.linspace(-0.006, 0.020, 27)
        cand = cand[cand >= s_min]
        s = float(cand[int(np.argmin([np.linalg.norm(ref(x)[0] - p) for x in cand]))])
        q, tq, nq = ref(s)
        e = (q - p) - tq * ((q - p) @ tq)
        e = e / STEER
        ln = float(np.linalg.norm(e))
        d = G.unit(tq + (e if ln < 2.0 else e * 2.0 / ln))
        w = np.cross(n, t)
        t = G.unit(t + n * float(np.clip(d @ n, -ds / BEND_FLAT, ds / BEND_FLAT))
                   + w * float(np.clip(d @ w, -ds / edge, ds / edge)))
        n = G.unit(n - t * (n @ t))
        nt = nq - t * (nq @ t)
        if np.linalg.norm(nt) > 1e-6:
            nt = G.unit(nt)
            ang = math.atan2(float(np.cross(n, nt) @ t), float(n @ nt))
            ang = float(np.clip(ang, -TWIST * ds, TWIST * ds))
            n = G.unit(n * math.cos(ang) + np.cross(t, n) * math.sin(ang))
        p = p + t * ds
        P.append(p.copy())
        N.append(n.copy())
    return np.array(P), np.array(N)


# ---- profiles: a strap seen edge-on -----------------------------------------------------------------------------
def _fil2(corners, radius, step=0.0005):
    """G.fillet for points in a plane (two numbers each)."""
    C = [(float(a), float(b), 0.0) for a, b in corners]
    return G.fillet(C, radius, step)[:, :2]


def _left(P2):
    """Unit left-hand normals along a line in a plane."""
    t = G.tangents(np.c_[P2, np.zeros(len(P2))])[:, :2]
    return np.stack([-t[:, 1], t[:, 0]], 1)


def _string(items, step=0.0004):
    """A taut string in a plane: from a point, round circles, to a point. items: [(centre (2,), radius, sense)],
    sense +1 round it counter-clockwise (the centre on the left), -1 clockwise; radius 0 for the two end points."""
    pts = []
    tan = []
    for (c1, r1, s1), (c2, r2, s2) in zip(items[:-1], items[1:]):
        c1, c2 = np.asarray(c1, float), np.asarray(c2, float)
        d = c2 - c1
        ln = float(np.linalg.norm(d))
        dh = d / ln
        q = (s2 * r2 - s1 * r1) / ln
        n = q * dh + math.sqrt(max(0.0, 1.0 - q * q)) * np.array([-dh[1], dh[0]])
        tan.append((c1 - s1 * r1 * n, c2 - s2 * r2 * n))
    pts.append(tan[0][0])
    for k in range(1, len(items) - 1):
        c, r, sg = np.asarray(items[k][0], float), items[k][1], items[k][2]
        a, b = tan[k - 1][1], tan[k][0]
        a0, a1 = math.atan2(a[1] - c[1], a[0] - c[0]), math.atan2(b[1] - c[1], b[0] - c[0])
        turn = (a1 - a0) % (2 * math.pi) if sg > 0 else -((a0 - a1) % (2 * math.pi))
        if abs(turn) > 2 * math.pi - 1e-6:
            turn = 0.0
        m = max(1, int(math.ceil(abs(turn) * r / step)))
        for i in range(m + 1):
            th = a0 + turn * i / m
            pts.append(c + r * np.array([math.cos(th), math.sin(th)]))
    pts.append(tan[-1][1])
    P = np.array(pts)
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-7]
    return P[keep]


def _hull(points):
    """Indices of the points on the convex outline, counter-clockwise."""
    P = np.asarray(points, float)
    order = sorted(range(len(P)), key=lambda i: (P[i][0], P[i][1]))

    def cross(o, a, b):
        return (P[a][0] - P[o][0]) * (P[b][1] - P[o][1]) - (P[a][1] - P[o][1]) * (P[b][0] - P[o][0])

    lo, up = [], []
    for i in order:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], i) <= 1e-15:
            lo.pop()
        lo.append(i)
    for i in reversed(order):
        while len(up) >= 2 and cross(up[-2], up[-1], i) <= 1e-15:
            up.pop()
        up.append(i)
    return lo[:-1] + up[:-1]


class _Frame:
    """A hard part's frame in the carrier: origin, x along the webbing, z out of its face, y = z cross x."""

    def __init__(self, o, x, z):
        self.o = np.asarray(o, float)
        self.x = G.unit(np.asarray(x, float))
        z = np.asarray(z, float)
        self.z = G.unit(z - self.x * (z @ self.x))
        self.y = np.cross(self.z, self.x)

    def to(self, P2, y=0.0):
        P2 = np.atleast_2d(np.asarray(P2, float))
        return self.o + P2[:, :1] * self.x + P2[:, 1:2] * self.z + y * self.y

    def dirs(self, D2):
        D2 = np.atleast_2d(np.asarray(D2, float))
        return D2[:, :1] * self.x + D2[:, 1:2] * self.z

    def local(self, p):
        v = np.asarray(p, float) - self.o
        return np.array([v @ self.x, v @ self.y, v @ self.z])


def _strip(geo, mid, out, width=L.BELT_W, thick=T, mat="web_strap", small=(), taper=None, tol=TOL, caps=True,
           keep=None):
    """A strap from its middle line and the direction of its physical out face: the Sweep runs along its under face.
    keep: a mask of points that stay whatever the thinning says (where the strap lies close inside something and
    twists: a twisted face between far-apart points bulges off the true surface)."""
    mid, out = np.asarray(mid, float), G.unit(np.asarray(out, float))
    tp = np.ones(len(mid)) if taper is None else np.asarray(taper, float)
    under = mid - out * (thick / 2)
    # (thinned on the middle line and the two edges together, so a twist keeps its points as a bend does)
    across = np.cross(out, G.tangents(under)) * (tp[:, None] * (width / 2))
    idx = G.thin(np.hstack([under, across]), tol, np.arange(len(under))[:, None])[1][:, 0].astype(int)
    if keep is not None:
        idx = np.union1d(idx, np.flatnonzero(keep))
    P, N, tp = under[idx], out[idx], tp[idx][:, None]
    # a point close to each end, so that the ends stand square to the line there (a sweep takes its end directions
    # from its last two points, which thinning leaves far apart on a curve)
    ell = G.arclen(under)
    if ell[-1] > 0.004:
        pick = lambda A, x: np.array([np.interp(x, ell, A[:, k]) for k in range(A.shape[1])])   # noqa: E731
        a, b = 0.0004, ell[-1] - 0.0004
        P = np.vstack([P[:1], pick(under, a), P[1:-1], pick(under, b), P[-1:]])
        N = np.vstack([N[:1], G.unit(pick(out, a)), N[1:-1], G.unit(pick(out, b)), N[-1:]])
        tp = np.vstack([tp[:1], tp[:1], tp[1:-1], tp[-1:], tp[-1:]])
    return G.Sweep(geo, P, N, G.strip_section(width, thick), mat, small=small, taper=tp[:, 0], caps=caps)


def _own(sw, pt):
    """Length along a sweep's path of the path point nearest to pt."""
    P = sw.P
    a, d = P[:-1], P[1:] - P[:-1]
    ll = np.maximum(1e-18, np.sum(d * d, 1))
    t = np.clip(np.sum((np.asarray(pt, float) - a) * d, 1) / ll, 0.0, 1.0)
    k = int(np.argmin(np.linalg.norm(a + d * t[:, None] - pt, axis=1)))
    return float(sw.s[k] - sw.s[0] + t[k] * math.sqrt(ll[k]))


def _on_curve(C, prof, skew=None):
    """A profile [(length along the line, height off it)] of a strap's middle, travelling with its out face on the
    left, set on the line: (middle points, out directions)."""
    prof = np.asarray(prof, float)
    nu = _left(prof)
    p, t, w, n = C.frame(prof[:, 0])
    mid = p + n * prof[:, 1:2]
    if skew is not None:
        mid = mid + w * np.asarray(skew, float)[:, None]
    return mid, t * nu[:, :1] + n * nu[:, 1:2]


# ---- the line as the belt uses it ----------------------------------------------------------------------------
def _slider_frame(pose, side):
    """The tri-glide's frame: its face on the line's out side, its bars square to the belt as it leaves."""
    P, O = pose.belt[side]
    P, O = np.asarray(P, float), np.asarray(O, float)
    t0 = G.tangents(G.resample(P, 0.002))[0]
    z = G.unit(O[0] - t0 * (O[0] @ t0))
    return _Frame(P[0] + z * (CL + T), t0, z), P[0]


def _lead(pose, side, fr, p0):
    """The pose line as a ribbon can lie: straight under the slider, then steered along the pose line."""
    P, O = pose.belt[side]
    P, O = G.resample(np.asarray(P, float), 0.002, np.asarray(O, float))
    C0 = _Curve(P, O)
    a = np.linspace(0.0, LEAD_STRAIGHT, 10)[:, None]
    P0 = p0 + fr.x * a
    N0 = np.repeat(fr.z[None], len(P0), 0)
    P1, N1 = _steer(P0[-1], fr.x, fr.z, C0, C0.length - LEAD_STRAIGHT, LEAD_STRAIGHT)
    return _join((P0, N0), (P1, N1))


def _finish(Pa, Na, s_o, pe, te, ze, reach):
    """Lay the line straight under the buckle half: through pe along te, face ze, from BUCKLE_STRAIGHT before the
    half's strap end to reach past the buckle's middle (s_o along the line as it stands)."""
    Ca = _Curve(Pa, Na)
    sh = s_o - BK_END - BUCKLE_STRAIGHT
    sq = max(0.02, sh - BUCKLE_EASE)
    keep = Ca.s <= sq
    p0, t0, _, n0 = Ca.frame(np.array([sq]))
    ph = pe - te * (s_o - sh)
    n = max(8, int((sh - sq) / 0.003))
    P1 = _hermite(p0[0], t0[0], ph, te, n)
    N1 = _lerp_dirs(n0[0], ze, n)
    a = np.linspace(0.0, (s_o - sh) + reach, max(4, int(((s_o - sh) + reach) / 0.004)))[:, None]
    P2 = ph + te * a
    N2 = np.repeat(ze[None], len(P2), 0)
    P, N = _join((Ca.P[keep], Ca.N[keep]), (P1, N1), (P2, N2))
    for _ in range(6):                                                      # the face turns evenly
        N[1:-1] = G.unit(0.5 * N[1:-1] + 0.25 * (N[:-2] + N[2:]))
    C = _Curve(*G.resample(P, 0.002, N))
    return C, C.near(pe)


# ---- W1: the stub --------------------------------------------------------------------------------------------
def _panel_d(a):
    return float(BACK.panel_shape(abs(a), L.BELT_H)[1])


def _stub(side, fr, tg):
    g = G.Geo("belt_%s_stub" % TAG[side])
    bar = tg["bars"]["centre"]
    bc = fr.local(0.5 * (bar["a"] + bar["b"]))                             # the bar's middle in the slider's frame
    B = np.array([bc[0], bc[2]])
    hx, hz = bar["size"][0] / 2, bar["size"][1] / 2
    zlo, zhi = bc[2] - hz - TG_BAR_SINK, bc[2] + hz                         # what the loop has to clear
    B = np.array([bc[0], 0.5 * (zlo + zhi)])
    edge = np.array([side * (L.HALF_W + 0.0005), -(STUB_GAP + T + GAP / 2), L.BELT_H])  # the doubled stub's middle
    e = fr.local(edge)
    d = G.unit(np.array([e[0], e[2]]) - B)                                 # from the bar toward the panel's edge
    reach = float(np.linalg.norm(np.array([e[0], e[2]]) - B))
    close = min(STUB_CLOSE, max(hx + 0.004, reach - 0.008))
    stem = min(STUB_STEM, max(0.0005, reach - close - 0.004))
    Cc = B + d * close
    back = fr.local(fr.o + np.array([0.0, -1.0, 0.0]))                     # the panel's outward side, seen in the frame
    m = np.array([back[0], back[2]])
    m = G.unit(m - d * (m @ d))                                            # the stub's upper layer is on this side
    go = -d
    sg = 1.0 if (-go[1] * m[0] + go[0] * m[1]) > 0 else -1.0                # +1: its out face is on the left of travel
    off = GAP / 2 + T / 2
    corners = [np.array([B[0] + sx * hx, z]) for sx, z in ((-1, zlo), (1, zlo), (1, zhi), (-1, zhi))]
    h = _hull([Cc] + corners)
    h = h[h.index(0) + 1:] + h[:h.index(0)]                                 # counter-clockwise from the closing point
    if sg > 0:
        h = h[::-1]                                                        # out on the left: the bar on the right
    rs = 0.0018
    items = [(Cc + m * off + d * stem, 0.0, 0), (Cc + m * (off + 0.0025), 0.0025, sg)]
    for i in h:
        k = corners[i - 1]
        items.append((k - np.sign(k - B) * (rs - E), rs, -sg))
    items += [(Cc - m * (off + 0.0025), 0.0025, sg), (Cc - m * off + d * stem, 0.0, 0)]
    loop = _string(items)
    nu = _left(loop) * sg
    # the doubled run from the panel's edge to the loop: one line, the two layers each side of it
    q1 = fr.to(Cc + d * stem)[0]
    t1 = -fr.dirs(d)[0]
    m3 = fr.dirs(m)[0]
    n = 10
    Q = _hermite(edge, np.array([side * 1.0, 0.0, 0.0]), q1, t1, n)
    # it turns to the bar only once it is clear of the carrier's corner (the pocket's side wall stands at A 105)
    run = np.abs(Q[:, 0])
    k = _smooth(run, min(STUB_TWIST_FROM, 0.5 * (run[0] + run[-1])), run[-1])[:, None]
    M = G.unit(np.array([0.0, -1.0, 0.0]) * (1 - k) + m3 * k)
    Tq = G.tangents(Q)
    M = G.unit(M - Tq * np.sum(M * Tq, 1, keepdims=True))
    # on the panel: the upper layer from its inner end out to the edge, stepping up onto the returning end
    a = np.unique(np.r_[np.linspace(L.STUB_A[0], STUB_RAMP[0], 8), np.linspace(STUB_RAMP[0], STUB_RAMP[1], 9),
                        np.linspace(STUB_RAMP[1], L.HALF_W + 0.0005, 5)])
    up = _smooth(a, STUB_RAMP[0], STUB_RAMP[1]) * (T + GAP)
    P_up = np.stack([side * a, np.array([_panel_d(x) for x in a]) - (STUB_GAP + T / 2) - up, np.full(a.shape, L.BELT_H)], 1)
    P_up[-1] = edge + np.array([0.0, -off, 0.0])
    b = np.linspace(L.HALF_W + 0.0005, STUB_RETURN_A, 6)
    P_dn = np.stack([side * b, np.array([_panel_d(x) for x in b]) - (STUB_GAP + T / 2), np.full(b.shape, L.BELT_H)], 1)
    P_dn[0] = edge + np.array([0.0, off, 0.0])
    outp = np.array([0.0, -1.0, 0.0])
    mid, out, tp = _join((P_up, np.repeat(outp[None], len(P_up), 0), np.ones(len(P_up))),
                         (Q + M * off, M, np.ones(len(Q))),
                         (fr.to(loop), fr.dirs(nu), np.full(len(loop), 1.0 - SLOT_PINCH)),
                         (Q[::-1] - M[::-1] * off, -M[::-1], np.ones(len(Q))),
                         (P_dn, np.repeat(-outp[None], len(P_dn), 0), np.ones(len(P_dn))))
    sw = _strip(g, mid, out, taper=tp[:, 0], small=("under",))
    for row, tilt in zip(L.STUB_ROWS, STUB_ROW_TILT):                       # three vertical rows, the webbing's height
        a_row = L.HALF_W - row
        up_r = float(_smooth(a_row, STUB_RAMP[0], STUB_RAMP[1])) * (T + GAP)
        s0 = _own(sw, [side * a_row, _panel_d(a_row) - STUB_GAP - up_r, L.BELT_H])
        sw.line(s0 - tilt, -HALF + 0.001, s0 + tilt, HALF - 0.001)
    return g, dict(edge=edge, close=fr.to(Cc)[0])


# ---- W2: tail, slider, bare run into the wing ---------------------------------------------------------------
def _through_slider(tg, fr):
    """The belt strap's middle through the slider, in its frame, from the tail side to the wing side: under the
    rear bar, over the centre bar and the stub wrapped round it, under the forward bar."""
    box = {}
    for name, bar in tg["bars"].items():
        c = fr.local(0.5 * (bar["a"] + bar["b"]))
        box[name] = (c[0] - bar["size"][0] / 2, c[0] + bar["size"][0] / 2, c[2] - bar["size"][1] / 2, c[2] + bar["size"][1] / 2)
    r1, r2 = 0.0020, 0.0022
    xr, xf = box["rear"][1], box["front"][0]                               # the two end bars' inner faces
    zb = min(box["rear"][2], box["front"][2])                              # and their undersides
    env = CL + T                                                           # the stub's outer face round the centre bar
    x0, x1, zt = box["centre"][0] - env, box["centre"][1] + env, box["centre"][3] + env
    lift = GAP + T / 2                                                     # the belt's middle above the stub
    items = [((box["rear"][0] - 0.002, zb - E), 0.0, 0),
             ((xr, zb - E + r1), r1, 1),
             ((x0 - lift + r2, zt + lift - r2), r2, -1),
             ((x1 + lift - r2, zt + lift - r2), r2, -1),
             ((xf, zb - E + r1), r1, 1),
             ((box["front"][1] + 0.002, zb - E), 0.0, 0)]
    return _string(items), box


def _rear_strap(side, pose, fr, tg, C, s_in):
    """Tail, through the slider, bare webbing to s_in (just inside the wing's rear end)."""
    g = G.Geo("belt_%s_strap" % TAG[side])
    prof, box = _through_slider(tg, fr)
    nu = _left(prof)
    pinch = 1.0 - SLOT_PINCH * (1.0 - _smooth(np.abs(prof[:, 0]), box["front"][0], box["front"][1] + 0.002))
    a3, n3 = fr.to(prof), fr.dirs(nu)
    # the tail: out from under the rear bar, steered along pose.belt_tail
    tp, to = pose.belt_tail[side]
    tp, to = G.resample(np.asarray(tp, float), 0.003, np.asarray(to, float))
    to = G.unit(to)
    if float(to[min(3, len(to) - 1)] @ fr.z) < -0.2:
        to = -to
    Ct = _Curve(tp + to * (T / 2), to)
    s0 = Ct.near(a3[0])
    length = max(0.030, Ct.length - s0)
    u, n = -fr.x, n3[0]
    u2 = Ct.frame(np.array([min(Ct.length, s0 + 0.05)]))[1][0]             # where the tail's line heads once settled
    u2 = u2 - n * (u2 @ n)
    turn = math.acos(float(np.clip(G.unit(u2) @ u, -1.0, 1.0))) if np.linalg.norm(u2) > 0.3 else 0.0
    fold = turn > TAIL_FOLD_FROM
    if fold:
        u2 = G.unit(u2)
        f = G.unit(u + u2) if turn < math.pi - 0.05 else np.cross(n, u)    # the fold line
        al = math.acos(float(np.clip(u @ f, -1.0, 1.0)))
        run = HALF / math.tan(al) + TAIL_FOLD_CLEAR                        # straight, so the fold clears the slider
        fold = length > run + (math.pi * TAIL_FOLD_R + HALF * abs(math.cos(al))) / math.sin(al) + 0.010
    if fold:
        tail_end = _folded_tail(g, a3[0], u, n, f, run, length)
        Pt, Nt = a3[:1], n3[:1]
    else:
        Pt, Nt = _steer(a3[0], u, n, Ct, length, s0, edge=BEND_EDGE_TAIL)
        run = G.arclen(Pt)                                                 # loose webbing never lies dead flat
        Pt = Pt + Nt * (TAIL_WAVE * side * np.sin(2 * math.pi * run / 0.085) * _smooth(run, 0.012, 0.045))[:, None]
    s1 = np.r_[np.arange(prof[-1, 0] + 0.002, s_in - MOUTH - 0.0012, 0.002), np.arange(s_in - MOUTH - 0.001, s_in, 0.0005), s_in]
    pc, _, _, nc = C.frame(s1)
    mid, out, taper = _join((Pt[::-1], Nt[::-1], np.ones(len(Pt))), (a3, n3, pinch),
                            (pc + nc * (T / 2), nc, np.ones(len(s1))))
    sw = _strip(g, mid, out, taper=taper[:, 0], keep=np.r_[np.zeros(len(mid) - len(s1), bool), s1 > s_in - MOUTH - 0.0011])
    return g, sw, (tail_end if fold else sw.P[0]), sw.length + (length if fold else 0.0)


def _folded_tail(g, p, u, n, f, run, length):
    """A loose tail with one flat fold in it, as a ribbon folds: from p (the strap's middle, heading u, outer face
    n) straight for run, then laid over toward its outer face about the line f, then straight on to its end. Every
    face lies between two lines parallel to the fold, so the piece is flat webbing bent, not stretched.
    -> the middle of its end."""
    wd = np.cross(n, u)                                                    # across: along x across = out
    gd = G.unit(u - f * (u @ f))                                           # square to the fold line, the way it goes
    sa, cg, r = float(u @ gd), float(wd @ gd), TAIL_FOLD_R
    c0 = p + u * run
    q = np.r_[np.linspace(0.0, math.pi * r, 11)]                            # across the fold, from its start line
    ws = np.array([-HALF, HALF])
    ell = np.array([[0.0, 0.0]] + [[run + (x - w * cg) / sa for w in ws] for x in q] + [[length, length]])

    def at(l, w, side):
        flat = p + u * l + wd * w - c0
        a, x = float(flat @ f), float(flat @ gd)
        if x <= 0.0:
            return c0 + flat + n * (side * T / 2)
        if x >= math.pi * r:
            return c0 + f * a + n * (2 * r) - gd * (x - math.pi * r) - n * (side * T / 2)
        th = x / r
        nn = n * math.cos(th) - gd * math.sin(th)
        return c0 + f * a + n * r - nn * r + nn * (side * T / 2)

    k = len(ell)
    top = [[g.v(at(ell[i, j], ws[j], 1)) for j in (0, 1)] for i in range(k)]
    bot = [[g.v(at(ell[i, j], ws[j], -1)) for j in (0, 1)] for i in range(k)]
    for i in range(k - 1):
        l0, l1 = ell[i], ell[i + 1]
        g.face((top[i][0], top[i + 1][0], top[i + 1][1], top[i][1]),
               ((l0[0], -HALF), (l1[0], -HALF), (l1[1], HALF), (l0[1], HALF)), "web_strap")
        g.face((bot[i][1], bot[i + 1][1], bot[i + 1][0], bot[i][0]),
               ((l0[1], -HALF), (l1[1], -HALF), (l1[0], HALF), (l0[0], HALF)), "web_strap")
        g.face((bot[i][1], top[i][1], top[i + 1][1], bot[i + 1][1]),
               ((l0[1], 0.0), (l0[1], -T), (l1[1], -T), (l1[1], 0.0)), "web_strap")
        g.face((bot[i][0], bot[i + 1][0], top[i + 1][0], top[i][0]),
               ((l0[0], 0.0), (l1[0], 0.0), (l1[0], T), (l0[0], T)), "web_strap")
    e = k - 1                                                              # the heat-cut end
    g.face((bot[e][0], bot[e][1], top[e][1], top[e][0]), ((-HALF, 0.0), (HALF, 0.0), (HALF, T), (-HALF, T)), "web_strap")
    return at(length, 0.0, 0)


# ---- W3: the wing --------------------------------------------------------------------------------------------
_U_OUT = WING_ROLL / 2                    # where the outer face's flat starts, round the wing from the top edge
_U_BOT = _U_OUT + WING_FLAT
_U_IN = _U_BOT + WING_ROLL
_U_TOP = _U_IN + WING_FLAT
_FLAT_FIX = 0.028                         # the flat keeps its true place this far each side of the middle


def _wing_section(u, v):
    """The wing's skin at u round it (from the top edge down the outer face, round the bottom edge, up the inner
    face) and v along it from its rear end: (across from the belt's middle, out from the strap's under face)."""
    u = np.mod(np.asarray(u, float), WING_PERIM)
    v = np.clip(np.asarray(v, float), 0.0, WING_LEN)
    n_out = np.interp(v, _WV, _W_OUT)
    tm = np.interp(v, _WV, _W_MAR)
    tc = np.interp(v, _WV, _W_MID)
    r = tm / 2
    pf = np.clip((tm - 0.0046) / 0.0054, 0.0, 1.0)                          # 0 where there is no pad, 1 at full thickness
    rc = WING_CORNER
    cut = rc - np.sqrt(np.clip(rc * rc - (rc - np.minimum(v, rc)) ** 2, 0.0, None))
    hb = WING_H / 2 - cut
    ht = hb - WING_TUCK[1] * np.clip((v - (WING_LEN - WING_TUCK[0])) / WING_TUCK[0], 0.0, 1.0) ** 1.4
    w = np.zeros(u.shape)
    n = np.zeros(u.shape)
    roll_mid = n_out - tc / 2                                              # the rolled edge's middle

    def flat_w(w0):
        h = np.where(w0 >= 0, ht, hb)
        aw = np.abs(w0)
        far = _FLAT_FIX + (aw - _FLAT_FIX) * ((h - r) - _FLAT_FIX) / (WING_FLAT / 2 - _FLAT_FIX)
        return np.sign(w0) * np.where(aw <= _FLAT_FIX, aw, far), h

    def thick(wa):
        band = 1.0 - _smooth(np.abs(wa), 0.026, 0.0295)
        return tm + (tc - tm) * band

    m = u < _U_OUT
    al = (math.pi / 2) * (1 - u / _U_OUT)
    w = np.where(m, (ht - r) + r * np.sin(al), w)
    n = np.where(m, roll_mid + r * np.cos(al), n)
    m = (u >= _U_OUT) & (u < _U_BOT)
    wa, h = flat_w(WING_FLAT / 2 - (u - _U_OUT))
    aw = np.abs(wa)
    t = thick(wa)
    relief = (-0.0008 * np.exp(-((aw - WING_ROW) / 0.0022) ** 2)                                  # the row's dimple
              + 0.0004 * np.where(aw < WING_ROW, np.cos(np.clip(aw / WING_ROW, 0, 1) * math.pi / 2) ** 2, 0.0)
              + 0.0005 * np.where(aw > WING_ROW, np.sin(np.clip((aw - WING_ROW) / np.maximum(1e-6, h - r - WING_ROW), 0, 1)
                                                        * math.pi), 0.0))
    w = np.where(m, wa, w)
    n = np.where(m, n_out + (t - tc) / 2 + pf * relief, n)
    m = (u >= _U_BOT) & (u < _U_IN)
    al = math.pi * (u - _U_BOT) / WING_ROLL
    w = np.where(m, -((hb - r) + r * np.sin(al)), w)
    n = np.where(m, roll_mid + r * np.cos(al), n)
    m = (u >= _U_IN) & (u < _U_TOP)
    wa, h = flat_w(-WING_FLAT / 2 + (u - _U_IN))
    t = thick(wa)
    dome = 0.0008 * pf * np.clip(1 - (wa / np.maximum(1e-6, h - r)) ** 2, 0.0, 1.0)
    w = np.where(m, wa, w)
    n = np.where(m, n_out + (t - tc) / 2 - t - dome, n)
    m = u >= _U_TOP
    al = math.pi - (math.pi / 2) * (u - _U_TOP) / (WING_ROLL / 2)
    w = np.where(m, (ht - r) + r * np.sin(al), w)
    n = np.where(m, roll_mid + r * np.cos(al), n)
    return w, n


def _wing_u(w0, inner=False):
    """Where round the wing the flat's point w0 (across from the middle, nominal) is."""
    return _U_IN + (w0 + WING_FLAT / 2) if inner else _U_OUT + (WING_FLAT / 2 - w0)


def _wing(side, C, s0):
    g = G.Geo("belt_%s_wing" % TAG[side])

    def f(u, v):
        w, n = _wing_section(u, v)
        return C.at(s0 + np.clip(v, 0.0, WING_LEN), w, n)

    fl = np.array([34.0, 31.0, 27.5, 25.5, 23.5, 21.5, 18.0, 9.0, 0.0, -9.0, -18.0, -21.5, -23.5, -25.5, -27.5, -31.0,
                   -34.0]) * MM
    fi = np.array([-34.0, -31.0, -27.5, -25.5, -13.0, 0.0, 13.0, 25.5, 27.5, 31.0, 34.0]) * MM
    u = np.r_[0.0, _U_OUT / 3, 2 * _U_OUT / 3, [_wing_u(x) for x in fl],
              _U_BOT + WING_ROLL * np.array([1, 2, 3, 4, 5]) / 6, [_wing_u(x, True) for x in fi],
              _U_TOP + (WING_ROLL / 2) * np.array([1, 2]) / 3, WING_PERIM]
    v = [0.0]                                                              # more stations where the belt curves
    kap = np.linalg.norm(np.gradient(C.T, C.s, axis=0), axis=1)
    tau = np.abs(np.sum(np.gradient(C.N, C.s, axis=0) * C.W, 1))           # and where it twists
    for a, b in zip(WING_STATIONS[:-1], WING_STATIONS[1:]):
        m = (C.s >= s0 + a - 0.002) & (C.s <= s0 + b + 0.002)
        k, tw = (float(kap[m].max()), float(tau[m].max())) if m.any() else (0.0, 0.0)
        step = min(math.sqrt(8 * 0.00025 / max(k, 1e-6)), 0.226 / max(tw, 1e-6))
        parts = max(1, int(math.ceil((b - a) / step - 1e-6)))
        v += list(np.linspace(a, b, min(parts, 4) + 1)[1:])
    sh = G.Sheet(g, f, u, np.array(v), "cordura")
    ur = (_wing_u(WING_ROW), _wing_u(-WING_ROW))
    v_front = WING_LEN - WING_END_ROWS[0]
    for x in ur:                                                           # the two lengthwise rows, outer face only
        sh.line(x, WING_TACK, x, v_front)
    for e in WING_END_ROWS:                                                # front end: two rows join them
        sh.line(ur[0], WING_LEN - e, ur[1], WING_LEN - e)
    sh.tack(_wing_u(HALF), WING_TACK, _wing_u(-HALF), WING_TACK, width=0.003)   # rear end: the 50 mm bar tack
    ui = (_wing_u(WING_ROW, True), _wing_u(-WING_ROW, True))               # the rows go through: the body side too
    for x in ui:
        sh.line(x, WING_TACK, x, v_front)
    for e in WING_END_ROWS:
        sh.line(ui[0], WING_LEN - e, ui[1], WING_LEN - e)
    sh.tack(_wing_u(HALF, True), WING_TACK, _wing_u(-HALF, True), WING_TACK, width=0.003)
    return g, sh


# ---- W2 front, W5: out of the wing, through the buckle half, the surplus back under the keeper -------------------
def _front_strap(side, C, s_in, s_o, lay):
    """lay: the keeper's span (k0, k1), the loop's end (tip), the strap's end (end), all as lengths along the line."""
    g = G.Geo("belt_%s_front" % TAG[side])
    k0, k1, tip, end = lay["k0"], lay["k1"], lay["tip"], lay["end"]
    n0 = T / 2                                                             # standing part
    n1 = BK_Z0 + BK_UNDER                                                  # surplus, going back toward the wing
    n2 = n1 + T + GAP                                                      # coming back, lying on that
    n2h = n2 + T + GAP                                                     # coming back, on its own folded end
    lo, hi = n1 + 0.0003, n1 + 0.0003 + 2 * LOOP_R
    high = end - END_FOLD - 0.001                                          # from here on the folded end lies under
    pts = [(s_in, n0, 0.0), (s_in + MOUTH + 0.001, n0, 0.0), (s_o - BK_IN, n0, 0.003), (s_o - BK_IN, BK_Z0 + BK_OVER, 0.0016),
           (s_o - BK_OUT, BK_Z0 + BK_OVER, 0.0016), (s_o - BK_OUT, n1, 0.0020),
           (k0 - 0.004, n1, 0.02), (tip, lo, LOOP_R), (tip, hi, LOOP_R)]
    clear = high >= k1 + 0.006                                             # the folded end lies clear of the keeper
    nk = n2 if clear else n2h                                              # the returning layer under the keeper
    belly = (0.5 * (tip + k0 - 0.006), 0.5 * (hi + nk) + LOOP_BELLY, 0.04)  # the loop springs open: it bellies
    if clear:
        pts += [belly, (k0 - 0.006, n2, 0.02), (k1 + 0.001, n2, 0.004), (high - 0.0005, n2h, 0.004)]
    else:                                                                  # it reaches under the keeper
        pts += [belly, (k0 - 0.006, n2h, 0.02)]
    lay["top"] = nk + T / 2
    pts += [(end, n2h, 0.0009), (end, n2h - T - GAP, 0.0009), (end - END_FOLD, n2h - T - GAP, 0.0)]
    prof = _fil2([p[:2] for p in pts], [p[2] for p in pts[1:-1]])
    # the surplus lies a little off the standing part: none inside the buckle, growing toward the keeper
    ell = G.arclen(np.c_[prof, np.zeros(len(prof))])
    i_bar = int(np.argmax(prof[:, 1]))
    i_out = i_bar + int(np.argmax(prof[i_bar:, 0] < s_o - BK_END - 0.004))
    i_tip = i_out + int(np.argmin(prof[i_out:, 0]))
    k_a, k_b = SKEW[side]
    skew = (k_a * _smooth(ell, ell[i_out], ell[i_out] + 0.03)
            + (k_b - k_a) * _smooth(ell, ell[i_tip] - 0.01, ell[i_tip] + 0.03))
    lead = s_in + np.arange(0.0, MOUTH + 0.00075, 0.0005)                 # close rings in the wing's mouth
    lead = np.c_[lead, np.full(len(lead), n0)]
    k = int(np.argmax(prof[:, 0] > lead[-1, 0] + 0.0002))
    prof, skew = np.vstack([lead, prof[k:]]), np.r_[np.zeros(len(lead)), skew[k:]]
    mid, out = _on_curve(C, prof, skew)
    sw = _strip(g, mid, out, keep=np.arange(len(prof)) <= len(lead))
    half = HALF
    s_t = _own(sw, C.at(np.array([end - END_TACK]), k_b, n2h - T / 2)[0])
    sw.tack(s_t, half, inset=0.005, width=0.003)                           # through the end and what is folded under it
    return g, sw


def _keeper(side, C, lay):
    """A closed 1 in band round the belt and the surplus; it follows the belt's curve."""
    g = G.Geo("belt_%s_keeper" % TAG[side])
    wk = HALF + 0.0018 + KEEPER_T                                          # the band's outer face
    nb, nt = -0.0007 - KEEPER_T, lay["top"] + GAP + KEEPER_T
    r = 0.0010 + KEEPER_T
    ring = [(0.0, nb)]
    for cw, cn, a0 in ((wk - r, nb + r, -90.0), (wk - r, nt - r, 0.0), (-wk + r, nt - r, 90.0), (-wk + r, nb + r, 180.0)):
        ring += [(cw + r * math.cos(math.radians(a0 + a)), cn + r * math.sin(math.radians(a0 + a))) for a in (0, 30, 60, 90)]
    ring = np.array(ring + [(0.0, nb)])
    ell = G.arclen(np.c_[ring, np.zeros(len(ring))])

    def f(u, v):
        uu = np.mod(u, ell[-1])
        return C.at(lay["k0"] + v, np.interp(uu, ell, ring[:, 0]), np.interp(uu, ell, ring[:, 1]))

    sh = G.Sheet(g, f, ell, np.linspace(0.0, L.KEEPER_W, 5), "web_strap", thick=KEEPER_T, wrap=True)
    sh.tack(0.006, 0.002, 0.006, L.KEEPER_W - 0.002, width=0.003, thread="black")   # its lapped join, on the body side
    return g


# ---- one side ------------------------------------------------------------------------------------------------
def _side(pose, side, closed):
    tag = TAG[side]
    tg_geo, tg_an = HW.triglide_2()
    fr, p0 = _slider_frame(pose, side)
    slider, tg = HW.put(tg_geo, tg_an, fr.o, fr.x, fr.z, "belt_%s_slider" % tag)
    Pa, Na = _lead(pose, side, fr, p0)
    Ca = _Curve(Pa, Na)
    s_w0 = max(WING_GAP_MIN, L.WING_FROM_EDGE - (abs(p0[0]) - L.HALF_W))
    s_w1 = s_w0 + WING_LEN
    ext = 0.0
    if closed is not None:
        pe, te, ze = closed["p"], closed["x"] * side, closed["z"]
        s_o = Ca.length
        reach = 0.0
    else:
        reach = REACH[side]
        s_o = max(s_w1 + BARE_OPEN + BK_END, Ca.length - reach)
        ext = max(0.0, s_o + reach - Ca.length)
        if ext > 0:
            a = np.linspace(0.002, ext + 0.004, max(2, int(ext / 0.002) + 2))[:, None]
            Pa = np.vstack([Pa, Pa[-1] + Ca.T[-1] * a])
            Na = np.vstack([Na, np.repeat(Ca.N[-1:], len(a), 0)])
            Ca = _Curve(Pa, Na)
        pe, te, _, ze = (v[0] for v in Ca.frame(np.array([s_o])))
    C, s_o = _finish(Pa, Na, s_o, pe, te, ze, reach)
    s_b = s_o - BK_END
    bare = s_b - s_w1
    if bare < BARE_MIN:                                                    # a short closed line: the wing gives way
        s_w0 = max(WING_GAP_MIN, s_w0 - (BARE_MIN - bare))
        s_w1 = s_w0 + WING_LEN
        bare = s_b - s_w1
    gk = min(KEEPER_GAP[side], max(0.010, bare - L.KEEPER_W - LOOP_MIN - 0.008))
    k1 = s_b - gk
    k0 = k1 - L.KEEPER_W
    loop = float(np.clip(k0 - (s_w1 + 0.008), LOOP_MIN, LOOP_LEN[side]))
    lay = dict(k0=k0, k1=k1, tip=k0 - loop, end=k1 + min(END_PAST[side], gk - 0.004))
    half_geo, half_an = (HW.sr2_male() if side > 0 else HW.sr2_female())
    bo = pe + ze * BK_Z0
    bx = te * side if closed is None else closed["x"]
    buckle, bk = HW.put(half_geo, half_an, bo, bx, ze, "belt_%s_buckle" % tag)
    stub, st_an = _stub(side, fr, tg)
    strap, sw_a, tail_end, len_a = _rear_strap(side, pose, fr, tg, C, s_w0 + MOUTH)
    wing, _ = _wing(side, C, s_w0)
    front, sw_b = _front_strap(side, C, s_w1 - MOUTH, s_o, lay)
    keeper = _keeper(side, C, lay)
    an = dict(line=C.P, line_out=C.N, length=C.length, extended=ext, s_wing=(s_w0, s_w1), s_keeper=(k0, k1),
              s_loop_tip=lay["tip"], s_surplus_end=lay["end"], s_buckle=s_o, bare=(s_w0 - 0.015, bare),
              slider=dict(origin=fr.o, x=fr.x, z=fr.z, anchors=tg),
              buckle=dict(origin=bo, x=bx, z=ze, anchors=bk, half="male" if side > 0 else "female"),
              stub_edge=st_an["edge"], tail_end=tail_end, wing_rear=C.at(np.array([s_w0]))[0],
              wing_front=C.at(np.array([s_w1]))[0], webbing=len_a + WING_LEN - 2 * MOUTH + sw_b.length)
    return [stub, slider, strap, wing, front, keeper, buckle], an


def _closed_frame(pose):
    """The closed buckle's frame, on the two lines' common end: x along the +A line's travel."""
    e = {}
    for side in (1, -1):
        P, O = pose.belt[side]
        P, O = np.asarray(P, float), np.asarray(O, float)
        e[side] = (P[-1], G.tangents(G.resample(P, 0.002))[-1], G.unit(O[-1]))
    x = G.unit(e[1][1] - e[-1][1])
    z = e[1][2] + e[-1][2]
    z = G.unit(z - x * (z @ x))
    return dict(p=0.5 * (e[1][0] + e[-1][0]), x=x, z=z)


def build_with_anchors(pose):
    """-> (list of Geo, {side: anchors}); side +1 is the wearer's left (+A). anchors, all in the carrier frame:
    line, line_out (the pose line as used: straight under the slider and the buckle half, carried on if too short),
    length, extended (m added past the pose line's end), s_wing, s_keeper, s_loop_tip, s_surplus_end, s_buckle
    (lengths along the line; s_buckle is the closed buckle's middle), bare (webbing slider to wing, wing to buckle
    half), slider / buckle (origin, x, z, half, and the hardware's anchors turned into the carrier frame),
    stub_edge, tail_end, wing_rear, wing_front (points), webbing (the belt strap's whole length as built)."""
    closed = _closed_frame(pose) if pose.belt_closed else None
    geos, an = [], {}
    for side in (1, -1):
        got, an[side] = _side(pose, side, closed)
        geos += got
    return geos, an


def build(pose):
    return build_with_anchors(pose)[0]


# ---- checks and previews --------------------------------------------------------------------------------------
def crossings(mine, others, grow=0.0):
    """Edges of one piece that pass through a face of another: [(piece, piece, count, where)]. Every pair made of
    one of mine and any other piece (mine included) is tried both ways. Must be empty."""
    def tris(g):
        V = np.array(g.verts, float)
        F = []
        for f in g.faces:
            F.append((f[0], f[1], f[2]))
            if len(f) == 4:
                F.append((f[0], f[2], f[3]))
        return V[np.array(F)]

    def edges(g):
        V = np.array(g.verts, float)
        E = set()
        for f in g.faces:
            for k in range(len(f)):
                a, b = f[k], f[(k + 1) % len(f)]
                E.add((min(a, b), max(a, b)))
        E = np.array(sorted(E))
        return V[E[:, 0]], V[E[:, 1]]

    cache = {}

    def get(g):
        if g.name not in cache:
            V = np.array(g.verts, float)
            cache[g.name] = (tris(g), edges(g), V.min(0), V.max(0))
        return cache[g.name]

    def hit(e, t):
        p, q = e
        if not len(p) or not len(t):
            return None
        d = q - p
        v0, e1, e2 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        out = None
        for i in range(0, len(p), 400):
            dd, pp = d[i:i + 400, None, :], p[i:i + 400, None, :]
            h = np.cross(dd, e2[None])
            a = np.sum(e1[None] * h, -1)
            ok = np.abs(a) > 1e-14
            f = 1.0 / np.where(ok, a, 1.0)
            s = pp - v0[None]
            u = f * np.sum(s * h, -1)
            qv = np.cross(s, e1[None])
            v = f * np.sum(dd * qv, -1)
            tt = f * np.sum(e2[None] * qv, -1)
            m = ok & (u > 1e-4) & (v > 1e-4) & (u + v < 1 - 1e-4) & (tt > 1e-4) & (tt < 1 - 1e-4)
            if m.any():
                k = np.argwhere(m)
                w = (pp[:, 0] + dd[:, 0] * tt[k[0][0], k[0][1]])[k[0][0]]
                out = (int(m.sum()) + (out[0] if out else 0), w)
        return out

    bad, done = [], set()
    for a in mine:
        ta, ea, lo_a, hi_a = get(a)
        for b in list(mine) + list(others):
            if b is a or (b.name, a.name) in done:
                continue
            done.add((a.name, b.name))
            tb, eb, lo_b, hi_b = get(b)
            lo, hi = np.maximum(lo_a, lo_b) - 0.001 - grow, np.minimum(hi_a, hi_b) + 0.001 + grow
            if (lo > hi).any():
                continue
            for (e, t, n1, n2) in ((ea, tb, a.name, b.name), (eb, ta, b.name, a.name)):
                me = ((np.maximum(e[0], e[1]) >= lo) & (np.minimum(e[0], e[1]) <= hi)).all(1)
                mt = ((t.max(1) >= lo) & (t.min(1) <= hi)).all(1)
                r = hit((e[0][me], e[1][me]), t[mt])
                if r:
                    bad.append((n1, n2, r[0], np.round(r[1], 4)))
    return bad


if __name__ == "__main__":
    import assemble
    import shape_preview as sp
    out = Path("F:/ACM-Extended/_review/talon-b435/work/parts/belt")
    out.mkdir(parents=True, exist_ok=True)
    tones = {"web_strap": (86, 86, 92), "plastic": (30, 30, 32), "cordura": (62, 62, 66)}
    poses = {"studio": L.studio, "worn": L.worn, "pack": lambda: L.worn("talon_carry_bag_pack")}
    for label in (sys.argv[1:] or list(poses)):
        pose = poses[label]()
        if pose is None:
            continue
        geos, an = build_with_anchors(pose)
        print(label, "faces", sum(len(g.faces) for g in geos), {g.name[5:]: len(g.faces) for g in geos})
        print("  stitch lines", sum(len(g.stitches) for g in geos))
        for b in assemble.check(geos):
            print("  CHECK:", b)
        for side in (1, -1):
            a = an[side]
            print("  side %+d: line %.0f mm (carried on %.0f), wing %.0f..%.0f, bare %.0f / %.0f, keeper %.0f..%.0f, "
                  "loop tip %.0f, buckle %.0f, webbing %.0f mm" % (
                      side, a["length"] / MM, a["extended"] / MM, a["s_wing"][0] / MM, a["s_wing"][1] / MM,
                      a["bare"][0] / MM, a["bare"][1] / MM, a["s_keeper"][0] / MM, a["s_keeper"][1] / MM,
                      a["s_loop_tip"] / MM, a["s_buckle"] / MM, a["webbing"] / MM))
        rest = assemble.build(pose, modules=("back", "pocket", "litter", "shoulder", "retention"), quiet=True)
        for c in crossings(geos, rest):
            if {c[0], c[1]} == {"belt_L_buckle", "belt_R_buckle"}:
                continue                    # the closed halves of parts/hardware.py pass through each other as made
            print("  CROSSING:", c)
        ctx = geos + rest
        if label == "studio":
            # the black rear photo's angle, then close-ups from the crops' angles
            sp.render(ctx, (27, 21), str(out / "studio_rear.png"), size=1100, zoom=(0.0, -0.17, 0.03, 0.23), tones=tones)
            bk = an[1]["buckle"]["origin"]
            sp.render(geos, (14, 38), str(out / "studio_buckle.png"), size=1000, zoom=(bk[0], bk[1], bk[2], 0.085), tones=tones)
            sp.render(geos, (0, 89.9), str(out / "studio_buckle_top.png"), size=1000, zoom=(bk[0], bk[1] + 0.03, bk[2], 0.11), tones=tones)
            w = 0.5 * (an[1]["wing_rear"] + an[1]["wing_front"])
            sp.render(ctx, (35, 25), str(out / "studio_L_wing.png"), size=1000, zoom=(w[0], w[1], w[2], 0.13), tones=tones)
            o = an[1]["slider"]["origin"]
            sp.render(ctx, (40, 20), str(out / "studio_L_corner.png"), size=1000, zoom=(o[0] - 0.02, o[1], o[2], 0.05), tones=tones)
            sp.render(ctx, (152, 12), str(out / "studio_L_tail.png"), size=1000, zoom=(o[0] - 0.01, o[1] + 0.05, o[2], 0.07), tones=tones)
            sp.render(geos, (0, 89.9), str(out / "studio_L_corner_top.png"), size=1000, zoom=(o[0] - 0.01, o[1], o[2], 0.035), tones=tones)
            w = 0.5 * (an[-1]["wing_rear"] + an[-1]["wing_front"])
            sp.render(ctx, (-40, 25), str(out / "studio_R_wing.png"), size=1000, zoom=(w[0], w[1], w[2], 0.13), tones=tones)
        else:
            sp.sheet(ctx, [(28, 14), "side", (150, 10)], str(out / ("%s_all.png" % label)), size=900, tones=tones)
            if label == "worn":
                o = an[1]["slider"]["origin"]
                sp.render(ctx, (60, 15), str(out / "worn_L_corner.png"), size=1000, zoom=(o[0], o[1], o[2] - 0.02, 0.08), tones=tones)
                b = an[-1]["buckle"]["origin"]
                sp.render(geos, (-60, 5), str(out / "worn_R_end.png"), size=1000, zoom=(b[0], b[1], b[2] + 0.06, 0.13), tones=tones)
