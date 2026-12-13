"""The two shoulder straps: each the whole chain S1..S7 with its hardware H1, H2, H3 (SPEC.md 2.2, 3, 4 and
section 6 "Shoulder straps (cinched)" / "(worn)"; region_back.md).

    python tools/talon_bag/parts/shoulder.py        writes work/parts/shoulder/*.png and prints counts and checks

From the panel's top edge down to the bottom corner, laid along the pose line BY LENGTH:

    S1  1 in adjuster strap: sewn on the panel's inner face, over the top edge, down to the ladder-lock, up through
        its front slot, over the toothed centre bar, down through the rear slot; the tail comes back out under the
        thumb tab and lies under the standing part
    H1  ladder-lock, thumb tab up and tilted off the panel
    S2  1 in tab: doubled, looped round the ladder-lock's rear bar, box-X on the strap body
    S3  2 in strap body, edge rows and a cross row under its straight top end
    S4  the sleeve ("doubler") round the lower 145 mm of the body: cross row at its top, the edge rows go on
    S5  1 in buckle tab: doubled on the sleeve, long box with four cross rows, looped round the upper buckle
        half's plain bar
    H2  1 in side-release buckle: FEMALE housing up on the tab, MALE latch down with the ladder adjuster
    S6  1 in lower strap: tail with a folded stitched end, through the male half's adjuster, down behind the corner
        loop's upper bar, folded back up the front and sewn
    H3  1 in rectangular loop at the bottom edge
    S7  short doubled tab out of the panel's bottom seam that holds the loop by its lower bar

The fixed part of the chain (ladder-lock to the buckle's lower end) is 394 mm; what the pose line has more or less
than that is shared between the adjuster strap and the lower strap in the proportion the pose gives them.

Every strip is a Sweep whose path is the surface that hugs whatever the webbing goes round (the thickness stands
away from the bar), so nothing passes through a bar; layers lie 0.3 to 0.4 mm clear of each other. Layers that lie
on each other have their cross lines at the same lengths along the strap (stations) and their twisted faces cut
along the same diagonal, so they stay that far apart over bends and twists too (the worn poses).

The pose line is used evened out: small kinks and edgewise bends are taken out of it, it is laid straight under
the two hard parts (ladder-lock, buckle), and lifted over the handle's sewn end where it runs on the panel.

build(pose) -> list of Geo;  build_with_anchors(pose) -> (list of Geo, {side: anchors})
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
# Which 1 in side-release halves make H2. layout.py's note (SPEC.md 3, H2, corrected in section 8): the FEMALE
# housing is up on the buckle tab with a plain bar, the MALE latch is down and carries the ladder adjuster.
# hardware.py's "retention" pair is exactly that (and parts at the lower third, as in crops_verify/
# v_blk_rear_shbuckle.jpg); its "shoulder" pair has the adjuster on the female half. "shoulder" here puts
# sr1_male("shoulder") up and sr1_female("shoulder") down instead (plain bar up, adjuster down, parting line high).
H2_KIND = "retention"
T1 = L.ADJ_T                  # 1 in webbing thickness (layout.ADJ_T); S2, S5, S6, S7 are the same webbing (SPEC 2.2)
SLEEVE_T = 0.0020             # S4: "2 mm more" (layout.DOUBLER_LEN comment, SPEC 2.2 S4)
SLEEVE_MAT = "web_strap"      # S4 is a second layer of the same 2 in webbing (blk rear photo, brightened: one weave above and below the cross row;
                              # SPEC 2.2 S4: "same webbing (or a sleeve)")
SLEEVE_WALL = 0.0011          # the sleeve's side walls round the body's edges (53 wide round a 50 wide body)
GAP = 0.0004                  # air between two layers that lie on each other (task rule: 0.3 to 0.5 mm)
CL = 0.0003                   # air between webbing and the bar it goes round
LOCK_TO_OUT = 0.012           # ladder-lock centre is this far below the end of pose.adjuster_out (layout.studio)
LOCK_TO_BODY = L.LADDER_H - L.BODY_H[1]              # 13 mm: lock centre to the body's top end
TAB2_LEN = L.LADDER_H - L.LADDER_TAB[0]              # 75 mm: lock centre to the S2 tab's lower end
TAB2_BOX = (0.0284, 0.0714)   # S2 box-X 19 x 43, from 8 mm below the rear bar's lower edge (SPEC 2.2 S2, section 4)
TAB5_TOP = L.BUCKLE_TAB[1] - L.BODY_H[0]             # 87 mm: the S5 tab's top end above the body's lower end
TAB5_ROWS = tuple(L.BODY_H[0] - h for h in L.BUCKLE_TAB_ROWS)   # cross rows, as lengths past the body's end (< 0)
BUCKLE_DROP = L.BODY_H[0] - L.SHOULDER_BUCKLE_H      # 38 mm: body's lower end to the buckle's centre
TUCK = 0.004                  # S1's run down the panel's inner face (SPEC 2.2 S1: sewn on the inside, 60-90; only
                              # this much is built: the litter's pole cap stands under 1 mm from that face)
CHAIN_OUT = 0.001             # the 1 in chain at the top sits this much outboard of layout.STRAP_A, and
CREST_PINCH = 0.08            # S1 is gathered this much where it turns over the top edge: beside the handle's root
SLOT_PINCH = 0.055            # webbing gathers a little where it goes through a slot (slots are 25.2 for 25 webbing)
ADJ_MIN = 0.018               # shortest adjuster strap: the thumb tab's tip stays below the top edge
LOW_MIN = 0.036               # shortest lower strap: buckle, a hand's width of webbing, loop
ADJ_TAIL = 0.150              # longest S1 tail shown under the standing part (SPEC 7.2: tail stowage unknown)
LOOP_YAW = 0.0                # H3 turns at most this far (degrees) toward a lower strap that pulls sideways (S7 is short: it cannot)
LOOP_LEAD = 0.110             # the lower strap leaves the pose line this far before its end, to run into the loop
LOOP_STRAIGHT = 0.016         # and runs straight, square to the loop's bar, this far above it
FOLD = 0.010                  # the lower tail's folded, stitched end (SPEC 2.2 S6)
                              # H3 is held by S7: in the studio pose it is at H 1.5..23.5 (SPEC: H 0..12 visible)
N_LOOP = 0.0023               # the level above the pose line at which the lower strap runs toward H3
OFF_PANEL = 0.0020            # everything at the bottom corner stays this far off the panel (belt stub under it)
# the two straps are not twins (SPEC section 6: one stands 5 to 15 mm off the panel, ladder-locks tilt, tails differ)
TILT = {1: 5.5, -1: 13.0}     # ladder-lock: thumb tab lifted, degrees
BOW = {1: 0.0012, -1: 0.009}  # how far the strap stands off the panel when it only hangs there, and
TWIST = {1: 1.5, -1: 9.0}     # how far its face is turned toward the middle of the panel there (degrees)
TAIL6 = {1: 0.150, -1: 0.130}                         # lower strap tail past the buckle, at most (SPEC 2.2 S6: long)
TAIL6_K = {1: 1.0, -1: 0.65}  # and how much of the room on the standing part it takes when that is shorter
BUCKLE_DIP = 0.0026           # the S5 loop's lower layer comes down this much from the sleeve to the buckle's bar
SEAM_H = 0.0009               # S7's upper layer comes out of the bottom seam at this height (its lower layer then
                              # reaches H -1.0: the pocket's base is at -1.1; the belt stub's lower edge is at H 3)
SEAM_GAP = 0.0011             # and its two cut ends stop this far off the panel's face (the pocket's base stands
                              # 0.6 proud of it there)
SPAN_LOCK = (0.026, 0.032)    # the line is straight under a hard part: this far up and down the strap from H1's centre
SPAN_BUCKLE = (0.040, 0.042)  # and from H2's centre
FB6 = {1: 0.018, -1: 0.019}   # the lower strap's fold-back above the loop's bar
SKEW_TAIL = {1: -0.0010, -1: 0.0014}                  # the tail lies a little off the standing part
SKEW_FB = {1: 0.0011, -1: -0.0007}                    # and so does the fold-back: a sliver shows
TWIST_STEP = 0.12             # most a strap's face turns between two of its cross lines (radians)
FLAT = 0.00005                # a four-point face this far out of flat is cut in two along a chosen diagonal
HIDDEN = False                # True: also build the faces nobody can see (the sleeve's inside; the body's outer
                              # face and edges inside the sleeve)
EDGEWISE = 1000               # rounds of evening out the pose line's edgewise bends (about 45 mm of reach)
TOL = 0.00008                 # path points left out lie within this of the path kept

# levels above the pose line (the strap body's underside)
N_S2_U = L.BODY_T + GAP + T1                          # S2 under layer's upper face
N_S2_T = N_S2_U + GAP                                 # S2 top layer's underside
N_SLEEVE = L.BODY_T + GAP + SLEEVE_T                  # sleeve's outer face
N_S5_U = N_SLEEVE + GAP + T1
N_S5_T = N_S5_U + GAP
N_ADJ = T1 + GAP                                      # S1 standing part's underside where its tail lies under it


def _smooth(x, lo, hi):
    t = np.clip((np.asarray(x, float) - lo) / max(1e-9, hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


class _Curve:
    """A line with a frame: points, along T, out N, across W = N x T (so T x W = N)."""

    def __init__(self, P, N, W=None):
        self.P = np.asarray(P, float)
        self.s = G.arclen(self.P)
        self.T = G.tangents(self.P)
        if W is not None:
            W = np.asarray(W, float)
            N = np.cross(self.T, W)
        N = np.asarray(N, float)
        if N.ndim == 1:
            N = np.repeat(N[None], len(self.P), 0)
        self.N = G.unit(N - self.T * np.sum(N * self.T, 1, keepdims=True))
        self.W = np.cross(self.N, self.T)
        self.length = float(self.s[-1])

    def frame(self, s):
        s = np.clip(np.asarray(s, float), 0.0, self.length)
        f = lambda A: np.stack([np.interp(s, self.s, A[:, k]) for k in range(3)], -1)   # noqa: E731
        return f(self.P), G.unit(f(self.T)), G.unit(f(self.W)), G.unit(f(self.N))

    def at(self, s, w=0.0, n=0.0):
        p, _, a, o = self.frame(s)
        return p + a * np.asarray(w, float)[..., None] + o * np.asarray(n, float)[..., None]

    def near(self, pts, s0=None, s1=None):
        pts = np.atleast_2d(np.asarray(pts, float))
        m = np.ones(len(self.P), bool) if s0 is None else (self.s >= s0 - 1e-9) & (self.s <= s1 + 1e-9)
        idx = np.where(m)[0]
        d = np.linalg.norm(pts[:, None, :] - self.P[None, idx, :], axis=2)
        k = idx[np.argmin(d, 1)]
        best, bd = self.s[k].copy(), np.full(len(pts), np.inf)
        for a in (np.maximum(k - 1, idx[0]), np.minimum(k, idx[-1] - 1)):  # the two segments at that point
            a = np.minimum(a, len(self.P) - 2)
            e = self.P[a + 1] - self.P[a]
            ll = np.maximum(1e-18, np.sum(e * e, 1))
            t = np.clip(np.sum((pts - self.P[a]) * e, 1) / ll, 0.0, 1.0)
            dd = np.linalg.norm(self.P[a] + e * t[:, None] - pts, axis=1)
            sel = dd < bd
            best[sel], bd[sel] = (self.s[a] + t * np.sqrt(ll))[sel], dd[sel]
        return best

    def w_near(self, pts, s0=None, s1=None):
        return self.frame(self.near(pts, s0, s1))[2]


def _pose_line(pts, out, bow, twist=0.0):
    """The pose line, evened out, with its out directions -> points, outs at 2 mm. The pose's out directions are
    used where they are square enough to the line; where they run along it (a fitted line's ends) the frame is
    carried over from the nearest good stretch."""
    P, O = G.resample(np.asarray(pts, float), 0.002, np.asarray(out, float))
    # the strap body lies loose OVER the outer third of the handle's sewn end (region_back 6.8): where the line
    # runs on the panel there, it is lifted clear of the handle (back.py: HANDLE_T thick, 0.4 off the panel)
    k = (P[:, 2] > L.HANDLE_END_H[0] - 0.03) & (P[:, 2] < L.PANEL_H + 0.004) & (P[:, 1] > -0.012)
    if k.any():
        a_in = np.sign(P[k, 0]) * (L.HANDLE_END_A + L.HANDLE_W / 2)
        face = BACK.panel_shape(a_in, np.minimum(P[k, 2], L.PANEL_H))[:, 1]
        need = face - 0.0004 - L.HANDLE_T - GAP                             # (the sewn end is one layer)
        f = _smooth(P[k, 2], L.HANDLE_END_H[0] - 0.03, L.HANDLE_END_H[0])
        P[k, 1] = np.minimum(P[k, 1], P[k, 1] + (need - P[k, 1]) * f)
    for _ in range(60):                                                   # a fitted line has small kinks
        P[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:])
    T = G.tangents(P)
    dot = np.sum(O * T, 1)
    good = np.abs(dot) < 0.5
    N = G.unit(O - T * dot[:, None])
    n = len(P)
    if not good.any():
        N = G.transport(P, O[0])
    i = 0
    while good.any() and i < n:
        if good[i]:
            i += 1
            continue
        j = i
        while j < n and not good[j]:
            j += 1
        F = G.transport(P[i - 1:j], N[i - 1])[1:] if i > 0 else None
        B = G.transport(P[i:j + 1][::-1], N[j])[::-1][:-1] if j < n else None
        if F is None:
            N[i:j] = B
        elif B is None:
            N[i:j] = F
        else:
            t = np.linspace(0.0, 1.0, j - i + 2)[1:-1, None]
            N[i:j] = G.unit((1 - t) * F + t * B)
        i = j
    for _ in range(30):
        N[1:-1] = 0.5 * N[1:-1] + 0.25 * (N[:-2] + N[2:])
        N = G.unit(N - T * np.sum(N * T, 1, keepdims=True))
    # webbing does not bend edgewise: the line's sideways wiggles (a fitted line has them, down to 30 mm radius)
    # are evened out by moving its points across the strap only, so it stays on whatever it lies on
    for it in range(EDGEWISE):
        if it % 8 == 0:
            T = G.tangents(P)
            W = np.cross(G.unit(N - T * np.sum(N * T, 1, keepdims=True)), T)
        lap = 0.5 * (P[:-2] + P[2:]) - P[1:-1]
        P[1:-1] += 0.5 * W[1:-1] * np.sum(lap * W[1:-1], 1, keepdims=True)
    T = G.tangents(P)
    N = G.unit(N - T * np.sum(N * T, 1, keepdims=True))
    hangs = P[:, 1].min() > -0.03                                        # it only lies on the panel
    if (bow > 0 or twist) and hangs:
        # a strap that only hangs there does not lie flat: it stands off the panel, most at its top third where
        # the ladder-lock and the stiff end of the body are (blk rear shot: a shadow gap under the far strap's
        # adjuster and lock), and its face turns a little toward the middle of the panel, the outer edge lifted
        s = G.arclen(P)
        u = np.clip((s - 0.004) / max(1e-9, s[-1] - 0.060), 0.0, 1.0)
        shape = np.sin(math.pi * u ** 0.45) ** 2 * _smooth(s, 0.003, 0.030)   # (it starts square on the top edge)
        extra = max(0.0, bow - max(0.0, -P[:, 1].min() - 0.0035))
        ang = math.radians(twist) * shape
        mid = np.array([-1.0 if P[:, 0].mean() > 0 else 1.0, 0.0, 0.0])
        mid = G.unit(mid[None] - T * (T @ mid)[:, None])
        P = P + N * (extra * shape + (L.BODY_W / 2 + 0.002) * np.sin(ang))[:, None]
        T = G.tangents(P)
        N = N * np.cos(ang)[:, None] + mid * np.sin(ang)[:, None]
        N = G.unit(N - T * np.sum(N * T, 1, keepdims=True))
    return P, N


def _straighten(P, N, spans, ease=0.035):
    """A hard part cannot bend: over each span (lengths along the line) the line is laid on the straight line that
    fits it there and its out direction is held; past the span's ends it eases back to the pose line."""
    P, N = P.copy(), N.copy()
    s = G.arclen(P)
    for s0, s1 in spans:
        k = np.where((s >= s0) & (s <= s1))[0]
        if len(k) < 3:
            continue
        d = G.unit(P[k[-1]] - P[k[0]])
        line = P[k].mean(0) + d * (s - s[k].mean())[:, None]
        b = (1.0 - _smooth(np.abs(s - 0.5 * (s0 + s1)) - 0.5 * (s1 - s0), 0.0, ease))[:, None]
        P = P * (1 - b) + line * b
        N = G.unit(N * (1 - b) + N[k[len(k) // 2]] * b)
    return P, N


def _stations(C, a_w, a_n, need=()):
    """Lengths along a curve at which every layer lying on it gets its points, so that two layers never cut a
    bend differently: the points the shape needs (edges a_w out and layers a_n up stay within TOL), the lengths in
    need, and more where the line twists (at most TWIST_STEP between two)."""
    st = G.thin(np.hstack([C.P, C.W * a_w, C.N * a_n]), TOL, C.s)[1]
    need = np.sort(np.asarray(need, float))
    need = need[np.r_[True, np.diff(need) > 0.00025]] if len(need) else need
    if len(need):
        st = st[np.abs(st[:, None] - need[None]).min(1) > 0.0005]
    st = np.sort(np.r_[st, need])
    W = C.frame(st)[2]
    out = [st[:1]]
    for i in range(len(st) - 1):
        ang = math.acos(float(np.clip(W[i] @ W[i + 1], -1.0, 1.0)))
        k = max(1, int(math.ceil(ang / TWIST_STEP)))
        out.append(np.linspace(st[i], st[i + 1], k + 1)[1:])
    return np.concatenate(out)


def _between(st, s0, s1):
    """Lengths from s0 to s1 (either way round): the two ends and the stations between them."""
    a, b = min(s0, s1), max(s0, s1)
    out = np.r_[a, st[(st > a + 0.0003) & (st < b - 0.0003)], b]
    return out if s1 >= s0 else out[::-1]


def _valley(geo, C):
    """A four-point face over a twist is not flat, and which way it is cut in two decides where its middle is: up to
    a millimetre on a 50 mm strap, more than the air between two layers. Every such face is cut here along the
    diagonal that lies lower along the line's out direction, so layers lying on each other are cut alike."""
    V = np.array(geo.verts, float)
    faces, uvs, mats = [], [], []
    for f, uv, m in zip(geo.faces, geo.uvs, geo.mats):
        if len(f) == 4:
            q = V[list(f)]
            nq = np.cross(q[2] - q[0], q[3] - q[1])                       # the face's own out direction
            d = 0.5 * (q[0] + q[2] - q[1] - q[3]) @ nq / max(1e-18, np.linalg.norm(nq))
            if abs(d) > FLAT:                                             # one diagonal lies this much above the other
                n = C.frame(C.near(q.mean(0)[None]))[3][0]
                order = ((0, 1, 2), (0, 2, 3)) if d * (nq @ n) < 0 else ((1, 2, 3), (1, 3, 0))
                for t in order:
                    faces.append(tuple(f[i] for i in t))
                    uvs.append(tuple(uv[i] for i in t))
                    mats.append(m)
                continue
        faces.append(f)
        uvs.append(uv)
        mats.append(m)
    geo.faces, geo.uvs, geo.mats = faces, uvs, mats


def _fil(corners, step=0.0004, thin=False):
    """corners: [(point, radius), ...] (the radii of the two ends are not used)."""
    P = G.fillet([c[0] for c in corners], [c[1] for c in corners[1:-1]], step)
    return G.thin(P, TOL) if thin else P


def _cap(geo, sw, i, start, width, thick, mat):
    h = width / 2
    loop = [(-h, 0.0), (h, 0.0), (h, thick), (-h, thick)]
    if start:
        loop = loop[::-1]
    sg = -1.0 if start else 1.0
    geo.face([geo.v(sw._pt(i, w, n)) for w, n in loop], [(sg * w * 0.35, n * 0.35) for w, n in loop], mat)


def _square(geo, sw, v0, W):
    """Sweep sets a piece's across direction square to its own path. A layer that lies on a twisted line at a level
    above it has a path that leans across, so its section would be sheared along the strap and its edges would ride
    up or dig in; the across direction is set back to the strap's own here (v0: the piece's first point)."""
    sw.W = np.asarray(W, float)
    k, m = v0, len(sw.P)
    for side in sw.sides:
        for wn in side["pts"]:
            ring = sw._ring(wn)
            for i in range(m):
                geo.verts[k + i] = tuple(float(x) for x in ring[i])
            k += m


def _strip(geo, pts, wf, sigma, width, thick, small=("under",), caps=(True, True), mat="web_strap", pinch=(),
           thin=True, sides=None, u0=0.0):
    """Webbing along pts. wf: the across direction, one vector, one per point or a function of the points; the thickness stands
    on the side T x (sigma * across). pinch: [(point, radius, amount)]: the strip is that much narrower within radius
    of the point, easing back to full width at 1.5 radius."""
    P = np.asarray(pts, float)
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]
    P = P[keep]
    if callable(wf):
        W = wf(P)
    else:
        W = np.asarray(wf, float)
        W = W[keep] if W.ndim == 2 else np.repeat(W[None], len(P), 0)
    if thin:
        Q = G.thin(np.hstack([P, W * (width / 2)]), TOL)                  # a twist keeps its points too
        P, W = Q[:, :3], G.unit(Q[:, 3:])
    N = G.unit(np.cross(G.tangents(P), sigma * W))
    taper = np.ones(len(P))
    for c, r, amount in pinch:
        taper = np.minimum(taper, 1.0 - amount * _smooth(1.5 - np.linalg.norm(P - c, axis=1) / r, 0.0, 0.5))
    v0 = len(geo.verts)
    sw = G.Sweep(geo, P, N, sides or G.strip_section(width, thick), mat, small=small, caps=False, taper=taper, u0=u0)
    _square(geo, sw, v0, sigma * W)
    for i, start, on in ((0, True, caps[0]), (len(P) - 1, False, caps[1])):
        if on:
            _cap(geo, sw, i, start, width, thick, mat)
    return sw


def _own(sw, pt):
    """Length along a sweep's path of the path point nearest to pt."""
    P = sw.P
    a, d = P[:-1], P[1:] - P[:-1]
    ll = np.maximum(1e-18, np.sum(d * d, 1))
    t = np.clip(np.sum((np.asarray(pt, float) - a) * d, 1) / ll, 0.0, 1.0)
    k = int(np.argmin(np.linalg.norm(a + d * t[:, None] - pt, axis=1)))
    return float(sw.s[k] - sw.s[0] + t[k] * math.sqrt(ll[k]))


def _box(bar, g=None):
    """A bar anchor (local frame) -> centre x, centre z, half length along x, half height along z. With the
    piece g (local frame): the box is grown to hold the piece's own points over the bar (a toothed or leaning bar
    stands a little past its anchor box)."""
    x, z, hx, hz = float(bar["a"][0]), float(bar["a"][2]), bar["size"][0] / 2, bar["size"][1] / 2
    if g is not None:
        V = np.array(g.verts)
        k = (V[:, 0] > x - hx - 0.0002) & (V[:, 0] < x + hx + 0.0002) & (np.abs(V[:, 1]) < 0.0118)
        if k.any():
            z0, z1 = min(z - hz, V[k, 2].min()), max(z + hz, V[k, 2].max())
            z, hz = 0.5 * (z0 + z1), 0.5 * (z1 - z0)
    return x, z, hx, hz


def _round(r, box):
    """The corners of a bar's box (counter-clockwise) that a strip from the point r goes round, in order: the ones
    on the hull of the box and r, starting after r."""
    pts = [tuple(r)] + [tuple(c) for c in box]
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])   # noqa: E731
    srt = sorted(set(pts))
    lower, upper = [], []
    for q in srt:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], q) <= 1e-12:
            lower.pop()
        lower.append(q)
    for q in reversed(srt):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], q) <= 1e-12:
            upper.pop()
        upper.append(q)
    hull = lower[:-1] + upper[:-1]                                        # counter-clockwise
    if tuple(r) not in hull:
        return list(box)
    k = hull.index(tuple(r))
    return hull[k + 1:] + hull[:k]


class _Chain:
    """Where everything sits along one strap's line."""

    def __init__(self, pose, side):
        self.side = side
        self.tag = "L" if side > 0 else "R"
        pts, out = pose.shoulder[side]
        P, N = _pose_line(pts, out, BOW[side], TWIST[side])
        self._place(pose, _Curve(P, N))
        P, N = _straighten(P, N, [(self.s_lock - SPAN_LOCK[0], self.s_lock + SPAN_LOCK[1]),
                                  (self.s_bk - SPAN_BUCKLE[0], self.s_bk + SPAN_BUCKLE[1])])
        self._place(pose, _Curve(P, N))

    def _place(self, pose, C):
        side = self.side
        self.C = C
        fixed = LOCK_TO_OUT + LOCK_TO_BODY + L.BODY_LEN + BUCKLE_DROP + L.HW_SR_1[0] / 2
        a, lo = float(pose.adjuster_out[side]), float(pose.lower_out[side])
        slack = C.length - fixed - a - lo
        adj = max(ADJ_MIN, a + slack * a / (a + lo))
        low = C.length - fixed - adj
        if low < LOW_MIN:
            low, adj = LOW_MIN, C.length - fixed - LOW_MIN
        self.short = adj < ADJ_MIN - 1e-6                                 # the line is too short for the chain
        self.adj, self.low = adj, low
        self.s_lock = adj + LOCK_TO_OUT
        self.s_b0 = self.s_lock + LOCK_TO_BODY
        self.s_b1 = self.s_b0 + L.BODY_LEN
        self.s_sl0 = self.s_b1 - L.DOUBLER_LEN
        self.s_bk = self.s_b1 + BUCKLE_DROP
        self.s_p1 = max(0.007, self.s_lock - 0.024)                       # S1 leaves the line for the lock here
        self.s_e = max(0.0085, self.s_p1 - ADJ_TAIL)                      # S1's cut end, under its standing part
        s2, f2 = self.s_lock + TAB2_LEN, self.s_lock + TAB2_BOX[0]
        s5 = self.s_b1 - TAB5_TOP
        need = [0.016, self.s_p1 - 0.004, self.s_e, s2, s2 - 0.004, f2 + 0.005, f2, self.s_b0, self.s_sl0,
                self.s_sl0 + 0.002, self.s_b1, s5, s5 + 0.0008, self.s_b1 - 0.0075, self.s_b1 - 0.003]
        self.st = _stations(C, 0.0265, 0.009, [x for x in need if 0.0 < x < C.length])
        w0 = C.frame(0.0)[2]
        self.w1 = (L.STRAP_A - L.BODY_A_TOP + CHAIN_OUT) * side * (1.0 if w0[0] >= 0 else -1.0)


    def stations(self, s0, s1):
        return _between(self.st, s0, s1)

    def on(self, s0, s1, w, n):
        """Points of a layer that lies on the line from s0 to s1, across w, at the level n."""
        return self.C.at(self.stations(s0, s1), w, n)


# ---- H1 and the two strips through it -------------------------------------------------------------------------
def _lock(ch):
    C, th = ch.C, math.radians(TILT[ch.side])
    g, an = HW.ladderloc_1()
    rb = _box(an["bars"]["rear"], g)
    _, t, _, n = C.frame(ch.s_lock)
    xl = -t * math.cos(th) + n * math.sin(th)                             # thumb tab up the strap, lifted
    zl = n * math.cos(th) + t * math.sin(th)
    # the S2 loop's lower layer passes under the rear bar and still lies on the body there
    n_o = L.BODY_T + GAP + (rb[2] - rb[0]) * math.sin(th) - (rb[1] - rb[3] - 0.00025 - T1) * math.cos(th)
    o = C.at(ch.s_lock, ch.w1, n_o)
    geo, wan = HW.put(g, an, o, xl, zl, "shoulder_%s_ladderloc" % ch.tag)
    return geo, dict(an=an, g=g, world=wan, o=o, x=xl, z=zl, loc=lambda x, z: o + xl * x + zl * z,
                     pinch=(o, 0.023, SLOT_PINCH))


def _adjuster(ch, lk):
    """S1: inner face, over the top edge, into the lock, the tail back under the standing part."""
    C, w1, loc = ch.C, ch.w1, lk["loc"]
    cx, cz, chx, chz = _box(lk["an"]["bars"]["centre"], lk["g"])
    p0 = C.at(0.0, w1, 0.0006)
    edge = BACK.panel_shape(p0[0] + np.linspace(-0.5, 0.5, 9) * L.ADJ_W, L.PANEL_H)   # the panel's top edge under it
    top = edge[4]
    d_in = edge[:, 1].max() + L.PANEL_T + GAP
    hc = max(edge[:, 2].max() + BACK.TOP_ROLL + 0.0005, p0[2])           # over the panel's rolled top edge
    s_p1, s_e, s_a = ch.s_p1, ch.s_e, 0.016
    xf, xr = cx + chx + CL, cx - chx - CL                                 # the centre bar's front and rear faces
    zu = cz - chz - 0.0005                                                # the tail's upper face under that bar
    crest = [((p0[0], d_in, top[2] - TUCK), 0), ((p0[0], d_in, hc), 0.0012), ((p0[0], p0[1], hc), 0.0025)]
    lock = [(C.at(s_p1, w1, N_ADJ), 0.004), (loc(xf, zu + GAP), 0.0028), (loc(xf, cz + chz + CL), 0.0009),
            (loc(xr, cz + chz + CL), 0.0009), (loc(xr, zu), 0.0009), (loc(xf, zu), 0.003),
            (C.at(s_p1, w1, T1), 0.003)]
    if s_p1 - 0.004 > s_a + 0.004:                                        # a run between the top edge and the lock
        pts = np.vstack([
            _fil(crest + [(C.at(0.010, w1, N_ADJ), 0.006), (C.at(s_a, w1, N_ADJ), 0)], thin=True),
            ch.on(s_a, s_p1 - 0.004, w1, N_ADJ),
            _fil([(C.at(s_p1 - 0.004, w1, N_ADJ), 0)] + lock + [(C.at(s_p1 - 0.004, w1, T1), 0)], thin=True),
            ch.on(s_p1 - 0.004, s_e, w1, T1)])
    else:                                                                 # cinched: the lock is at the top edge
        cs = crest + lock
        if s_e < s_p1 - 0.001:
            cs.append((C.at(s_e, w1, T1), 0))
        pts = _fil(cs, thin=True)
    g = G.Geo("shoulder_%s_adjuster" % ch.tag)
    w0 = np.array([1.0 if C.frame(0.0)[2][0] >= 0 else -1.0, 0.0, 0.0])   # along the panel's top edge

    def wf(q):
        sq = C.near(q, 0.0, ch.s_lock + 0.03)
        t = _smooth(sq, 0.0, min(0.04, 0.7 * s_p1))
        t = (t * _smooth(top[1] - q[:, 1], 0.0, 0.0025))[:, None]         # square to the top edge over it and behind it
        return G.unit((1 - t) * w0 + t * C.frame(sq)[2])

    sw = _strip(g, pts, wf, 1.0, L.ADJ_W, T1, thin=False,
                pinch=[lk["pinch"], (np.array([p0[0], 0.002, hc]), 0.010, CREST_PINCH)])
    _valley(g, C)
    return g, sw


def _tab2(ch, lk):
    """S2: up the body, over the lock's rear bar, down through the rear slot, back under the bar."""
    C, w1, loc = ch.C, ch.w1, lk["loc"]
    bx, bz, hx, hz = _box(lk["an"]["bars"]["rear"], lk["g"])
    s1, sf = ch.s_lock + TAB2_LEN, ch.s_lock + TAB2_BOX[0]
    zu = bz - hz - 0.00025
    su = sf - 0.004
    cs = [(C.at(sf + 0.005, w1, N_S2_T), 0), (C.at(sf, w1, N_S2_T), 0.004),
          (loc(bx - hx - CL, bz + hz + CL), 0.0010), (loc(bx + hx + CL, bz + hz + CL), 0.0008),
          (loc(bx + hx + CL, zu), 0.0008), (loc(bx - hx - CL, zu), 0.001),
          (C.at(su, w1, N_S2_U), 0.002), (C.at(su + 0.004, w1, N_S2_U), 0)]
    pts = np.vstack([ch.on(s1, sf + 0.005, w1, N_S2_T), _fil(cs, thin=True), ch.on(su + 0.004, s1 - 0.004, w1, N_S2_U)])
    g = G.Geo("shoulder_%s_tab" % ch.tag)
    sw = _strip(g, pts, lambda q: C.w_near(q, ch.s_lock, s1 + 0.01), -1.0, L.ADJ_W, T1, pinch=[lk["pinch"]],
                thin=False)
    sw.box_x(TAB2_LEN - TAB2_BOX[1], TAB2_LEN - TAB2_BOX[0], L.ADJ_W / 2, inset=0.003)
    _valley(g, C)
    return g, sw


# ---- S3 and S4 ------------------------------------------------------------------------------------------------
def _body(ch):
    """S3, in two lengths that meet 2 mm inside the sleeve: the upper one's outer face has cross points at the
    S2 tab's edges (so tab and body are cut alike over a twist)."""
    C = ch.C
    g = G.Geo("shoulder_%s_body" % ch.tag)
    half, t = L.BODY_W / 2, L.BODY_T
    wa, wb = ch.w1 - L.ADJ_W / 2, ch.w1 + L.ADJ_W / 2
    sides = [dict(pts=[(-half, 0.0), (half, 0.0)], name="under"), dict(pts=[(half, 0.0), (half, t)], name="edge_r"),
             dict(pts=[(half, t), (wb, t), (wa, t), (-half, t)], name="top"),
             dict(pts=[(-half, t), (-half, 0.0)], name="edge_l")]
    s_m = ch.s_sl0 + 0.002
    st = ch.stations(ch.s_b0, s_m)
    sw = _strip(g, C.at(st), C.frame(st)[2], 1.0, L.BODY_W, t, thin=False, sides=sides, caps=(True, False))
    st = ch.stations(s_m, ch.s_b1)
    _strip(g, C.at(st), C.frame(st)[2], 1.0, L.BODY_W, t, thin=False, caps=(False, True), u0=s_m - ch.s_b0,
           sides=None if HIDDEN else [x for x in sides if x["name"] == "under"])
    sw.edge_rows(0.0015, sw.length, half, inset=0.0035)                   # they go on under the sleeve's top
    sw.line(0.004, -half + 0.002, 0.004, half - 0.002)                    # the cross row under the straight top end
    _valley(g, C)
    return g, sw


def _sleeve(ch):
    """S4: a sleeve round the body's lower end: outer face, two side walls round the body's edges."""
    C = ch.C
    g = G.Geo("shoulder_%s_sleeve" % ch.tag)
    st = ch.stations(ch.s_sl0, ch.s_b1)
    P, W = C.at(st), C.frame(st)[2]
    ho, hi = L.DOUBLER_W / 2, L.DOUBLER_W / 2 - SLEEVE_WALL
    lo, mid, top = 0.0002, L.BODY_T + GAP, N_SLEEVE
    sides = [dict(pts=[(-ho, lo), (-hi, lo)], name="lip_l"), dict(pts=[(-hi, lo), (-hi, mid)], name="in_l"),
             dict(pts=[(-hi, mid), (hi, mid)], name="under"), dict(pts=[(hi, mid), (hi, lo)], name="in_r"),
             dict(pts=[(hi, lo), (ho, lo)], name="lip_r"), dict(pts=[(ho, lo), (ho, top)], name="edge_r"),
             dict(pts=[(ho, top), (L.ADJ_W / 2, top), (-L.ADJ_W / 2, top), (-ho, top)], name="top"),
             dict(pts=[(-ho, top), (-ho, lo)], name="edge_l")]                # (cross points at the S5 tab's edges)
    if not HIDDEN:
        sides = [x for x in sides if x["name"] not in ("under", "in_l", "in_r")]
    v0 = len(g.verts)
    sw = G.Sweep(g, P, G.unit(np.cross(G.tangents(P), W)), sides, SLEEVE_MAT,
                 small=("under", "in_l", "in_r", "lip_l", "lip_r"), caps=False)
    _square(g, sw, v0, W)
    for i, start in ((0, True), (len(P) - 1, False)):
        for q in ([(-ho, lo), (-hi, lo), (-hi, mid), (-ho, mid)], [(hi, lo), (ho, lo), (ho, mid), (hi, mid)],
                  [(-ho, mid), (ho, mid), (ho, top), (-ho, top)]):
            q = q[::-1] if start else q
            sg = -1.0 if start else 1.0
            g.face([g.v(sw._pt(i, w, n)) for w, n in q], [(sg * w * 0.35, n * 0.35) for w, n in q], SLEEVE_MAT)
    sw.edge_rows(0.0, sw.length, ho, inset=ho - (L.BODY_W / 2 - 0.0035))  # in line with the body's rows
    sw.line(0.003, -ho + 0.002, 0.003, ho - 0.002)                        # cross row 3 mm below its top
    sw.line(sw.length - 0.003, -ho + 0.002, sw.length - 0.003, ho - 0.002)   # and the hem row at its lower end
    _valley(g, C)
    return g, sw


# ---- H2 and the tab above it ----------------------------------------------------------------------------------
def _buckle(ch):
    C = ch.C
    if H2_KIND == "retention":
        up, dn, nu, nd = HW.sr1_female("retention"), HW.sr1_male("retention"), "female", "male"
    else:
        up, dn, nu, nd = HW.sr1_male("shoulder"), HW.sr1_female("shoulder"), "male", "female"
    sgn = 1.0 if up[1]["dir_strap"][0] > 0 else -1.0                      # which way the upper half's strap end is
    _, t, _, n = C.frame(ch.s_bk)
    ub = _box(up[1]["bars"]["bar"], up[0])
    n_b = N_S5_U - BUCKLE_DIP - (ub[1] - ub[3] - CL)                      # the tab's lower layer dips to the bar
    o = C.at(ch.s_bk, 0.0, n_b)
    gu, wu = HW.put(up[0], up[1], o, -t * sgn, n, "shoulder_%s_buckle_%s" % (ch.tag, nu))
    gd, wd = HW.put(dn[0], dn[1], o, -t * sgn, n, "shoulder_%s_buckle_%s" % (ch.tag, nd))
    def bar(b, g):                                                        # (u up the strap, z, half sizes)
        x, z, hx, hz = _box(b, g)
        return sgn * x, z, hx, hz

    return [gu, gd], dict(o=o, x=-t * sgn, z=n, t=t, n=n, n_b=n_b, up=bar(up[1]["bars"]["bar"], up[0]),
                          ladder=bar(dn[1]["bars"]["ladder"], dn[0]), rear=bar(dn[1]["bars"]["rear"], dn[0]),
                          world_up=wu, world_dn=wd, loc=lambda u, z: o - t * u + n * z,
                          pinch=(o, 0.036, SLOT_PINCH))


def _tab5(ch, bk):
    """S5: down the sleeve, over the upper half's bar, down through its slot, back up under the bar."""
    C, loc = ch.C, bk["loc"]
    ub, zb, hx, hz = bk["up"]
    s0, sf = ch.s_b1 - TAB5_TOP, ch.s_b1 - 0.0025
    cs = [(C.at(sf - 0.005, 0.0, N_S5_T), 0), (C.at(sf, 0.0, N_S5_T), 0.004),
          (loc(ub + hx + CL, zb + hz + CL), 0.0010), (loc(ub - hx - CL, zb + hz + CL), 0.0008),
          (loc(ub - hx - CL, zb - hz - CL), 0.0008), (loc(ub + hx + CL, zb - hz - CL), 0.0010),
          (C.at(ch.s_b1 + 0.0010, 0.0, N_S5_U), 0.0026), (C.at(ch.s_b1 - 0.003, 0.0, N_S5_U), 0)]
    pts = np.vstack([ch.on(s0, sf - 0.005, 0.0, N_S5_T), _fil(cs, thin=True),
                     ch.on(ch.s_b1 - 0.003, s0 + 0.0008, 0.0, N_S5_U)])
    g = G.Geo("shoulder_%s_buckle_tab" % ch.tag)
    sw = _strip(g, pts, lambda q: C.w_near(q, s0 - 0.01, ch.s_bk), 1.0, L.ADJ_W, T1, pinch=[bk["pinch"]], thin=False)
    half, a = L.ADJ_W / 2, L.ADJ_W / 2 - 0.003
    rows = [TAB5_TOP + r for r in TAB5_ROWS]                              # lengths from the tab's top end
    sw.box_x(rows[0], rows[-1], half, inset=0.003, cross=False)           # long box 19 wide, 3 mm inside the edges
    for r in rows[1:-1]:
        sw.line(r, -a, r, a)
    _valley(g, C)
    return g, sw


# ---- H3, S6, S7 -----------------------------------------------------------------------------------------------
def _loop(ch):
    C = ch.C
    g, an = HW.loop_1()
    e = C.P[-1]
    v = C.at(C.length - 0.030) - e
    side_max = math.tan(math.radians(LOOP_YAW)) * math.hypot(v[1], v[2])  # the loop swings about the bottom edge
    v[0] = float(np.clip(v[0], -side_max, side_max))                      # and turns a little toward a side pull
    u = G.unit(v) if np.linalg.norm(v) > 1e-6 else np.array([0.0, 0.0, 1.0])
    wl = G.unit(np.array([1.0, 0.0, 0.0]) - u * u[0])                     # its bars: the bottom edge, square to u
    z7 = G.unit(np.cross(wl, u))
    if z7[1] > 0:
        z7 = -z7                                                          # its face away from the panel
    wl = np.cross(u, z7)                                                  # (so that along x across = out)
    # S7 holds the loop by its lower bar: the tab turns up at R, just under the bar's rear face, wherever the
    # loop swings (in the studio pose the loop is then at H 1.5..23.5)
    ba = _box(an["bars"]["a"])
    xr, zr = ba[0] - ba[2] - CL - 0.0003, -CL                             # R in the loop's own frame
    R = np.array([e[0], -(OFF_PANEL + T1), SEAM_H])
    o = R - u * xr - z7 * zr
    V = np.array(g.verts)
    far = float((o[1] + V[:, 0] * u[1] - V[:, 1] * wl[1] + V[:, 2] * z7[1]).max()) + CL + T1
    if far > -OFF_PANEL:                                                  # keep the lot off the panel and belt stub
        push = np.array([0.0, -(far + OFF_PANEL), 0.0])
        o, R = o + push, R + push
    geo, wan = HW.put(g, an, o, u, z7, "shoulder_%s_loop" % ch.tag)
    return geo, dict(an=an, world=wan, o=o, u=u, z7=z7, wl=wl, R=R, r=(xr, zr),
                     loc=lambda x, z: o + u * x + z7 * z, pinch=(o, 0.013, SLOT_PINCH))


def _lower(ch, bk, lp):
    """S6, one strip: folded tail end, tail, round the male half's ladder bar, standing part down behind the loop's
    upper bar, round it, fold-back up the front."""
    C, side = ch.C, ch.side
    lv, lz, lhx, lhz = bk["ladder"]
    rv, rz, rhx, rhz = bk["rear"]
    lv, rv = -lv, -rv                                                     # v: down the strap from the buckle's centre
    locv = lambda v, z: bk["loc"](-v, z)                                  # noqa: E731
    z_s = rz - rhz - 0.00005 - T1 - CL - 0.0003                           # standing part's upper face under the lip
    v_in, v_out = lv - lhx - CL, lv + lhx + CL
    v_lip = rv + rhx + 0.002
    bxc, bzc, bhx, bhz = _box(lp["an"]["bars"]["b"])
    cb = lp["loc"](bxc, bzc)
    u = lp["u"]
    # the standing part's line: under the ladder bar and the lip, along the pose line, then its own way into the
    # loop: it leaves the pose line LOOP_LEAD before its end, bends (about its own across direction, as webbing
    # does) until it runs square to the loop's bar, and turns its face to the bar on the way
    s_c1 = ch.s_bk + v_lip
    s_a = max(s_c1 + 0.006, C.length - LOOP_LEAD)
    n_c1, n_end = bk["n_b"] + z_s, N_LOOP - CL
    lev = lambda q: n_c1 + (n_end - n_c1) * _smooth(q, s_c1, min(s_c1 + 0.03, s_a))   # noqa: E731
    cs = [(locv(v_in, z_s), 0), (locv(v_lip, z_s), 0.006)]
    for q in np.arange(s_c1 + 0.006, s_a - 0.002, 0.004):
        cs.append((C.at(q, 0.0, lev(q)), 0.008))
    p_a, t_a = C.at(s_a, 0.0, lev(s_a)), C.frame(s_a)[1]
    cs.append((p_a, 0))
    head = _fil(cs, 0.0005)
    i_a = len(head) - 1
    sg = 1.0
    for _ in range(2):                                                    # the second time with the side it arrives on
        z6, w6 = lp["z7"] * sg, lp["wl"] * sg
        m0 = cb + u * (bhx + LOOP_STRAIGHT) - z6 * (bhz + CL)
        m1 = cb - u * (bhx + CL) - z6 * (bhz + CL)
        m2 = cb - u * (bhx + CL) + z6 * (bhz + CL)
        m3 = cb + u * (bhx + CL) + z6 * (bhz + CL)
        k = 0.38 * np.linalg.norm(m0 - p_a)
        t = np.linspace(0.0, 1.0, 60)[1:, None]
        bez = ((1 - t) ** 3 * p_a + 3 * (1 - t) ** 2 * t * (p_a + t_a * k) + 3 * (1 - t) * t ** 2 * (m0 + u * k)
               + t ** 3 * m0)
        turn = G.resample(np.vstack([p_a[None], bez, m1[None]]), 0.0005)[1:]
        P6 = np.vstack([head, turn])
        s6 = G.arclen(P6)
        Wb = C.w_near(P6[:i_a + 1], ch.s_bk, C.length)
        T6 = G.tangents(P6)
        Nt = G.transport(P6[i_a:], np.cross(T6[i_a], Wb[i_a]))            # carried along the bend without twist
        Wt = np.cross(Nt, T6[i_a:])
        if Wt[-1] @ w6 > -0.2:
            break
        sg = -1.0                                                         # it arrives turned over
    Wl = G.unit(w6[None] - T6[i_a:] * (T6[i_a:] @ w6)[:, None])
    ang = np.arctan2(np.sum(np.cross(Wt, Wl) * T6[i_a:], 1), np.sum(Wt * Wl, 1))   # what is left to turn, about the strap
    s_t0 = s6[i_a] + 0.25 * (s6[-1] - s6[i_a])
    tw = _smooth(s6[i_a:], s_t0, max(s_t0 + 0.004, s6[-1] - LOOP_STRAIGHT - 0.004)) * ang
    Wx = Wt * np.cos(tw)[:, None] + np.cross(T6[i_a:], Wt) * np.sin(tw)[:, None]
    C6 = _Curve(P6, None, np.vstack([Wb[:i_a], Wx]))
    n6 = C6.length
    s_lip = v_lip - v_in
    s_out = v_out - v_in
    s_bar = n6 - (2 * bhx + 2 * CL)                                       # the bar's upper edge, on the standing part
    s_land = s_bar - 0.009
    s_fb = s_bar - FB6[side]                                              # the fold-back's cut end
    # the tail's end: short of the fold-back where there is room, and far enough past the buckle's lip for its
    # folded end to lie clear of it
    tl = s_lip + max(FOLD + 0.009, min(TAIL6[side], (s_fb - 0.004 - s_lip) * TAIL6_K[side]))
    base = lambda s: (T1 + GAP + 0.0001) * _smooth(s, s_fb - 0.006, s_fb + 0.0005)   # noqa: E731
    lift = lambda s: CL + base(s) + (T1 + CL) * _smooth(s, tl - FOLD - 0.008, tl - FOLD - 0.001)   # noqa: E731
    wt = lambda s: SKEW_TAIL[side] * _smooth(s, s_lip, s_lip + 0.015)     # noqa: E731
    wfb = lambda s: SKEW_FB[side] * _smooth(s_bar - s, 0.004, 0.016)      # noqa: E731
    ramp = lambda a, b: np.arange(a, b + 1e-9, 0.003)                     # noqa: E731
    need = np.r_[tl, tl - FOLD, s_out + 0.004, 0.004, n6 - 0.004, s_land - 0.005, s_fb,
                 ramp(tl - FOLD - 0.008, tl - FOLD - 0.001), ramp(s_fb - 0.006, s_fb + 0.0005),
                 ramp(s_lip, s_lip + 0.015), ramp(s_bar - 0.016, s_bar - 0.004)]
    st6 = _stations(C6, 0.013, 0.004, need[(need > 0.004) & (need < n6 - 0.004)])
    st = _between(st6, tl - FOLD, tl)                                     # the end, folded under and turned back
    pts = [C6.at(st, wt(st), lift(st) - CL), C6.at(tl + CL / 2, wt(tl), lift(tl) - CL / 2)[None]]
    st = _between(st6, tl, s_out + 0.004)                                 # the tail, on the standing part
    pts.append(C6.at(st, wt(st), lift(st)))
    pts.append(_fil([(C6.at(s_out + 0.004, 0.0, CL), 0), (locv(v_out, z_s + CL), 0.0022),
                     (locv(v_out, lz + lhz + CL), 0.0009), (locv(v_in, lz + lhz + CL), 0.0009),
                     (locv(v_in, z_s), 0.0009), (C6.at(0.004), 0)], thin=True))
    pts.append(C6.at(_between(st6, 0.004, n6 - 0.004)))                   # the standing part
    pts.append(_fil([(C6.at(n6 - 0.004), 0), (m1, 0.0009), (m2, 0.0009), (m3, 0.0015),
                     (C6.at(s_land, wfb(s_land), GAP), 0.003), (C6.at(s_land - 0.005, wfb(s_land - 0.005), GAP), 0)],
                    thin=True))
    st = _between(st6, s_land - 0.005, s_fb)                              # the fold-back
    pts.append(C6.at(st, wfb(st), GAP))
    g = G.Geo("shoulder_%s_lower" % ch.tag)
    sw = _strip(g, np.vstack(pts), C6.w_near, -1.0, L.LOWER_STRAP_W, T1, small=(), pinch=[bk["pinch"], lp["pinch"]],
                thin=False)
    half = L.LOWER_STRAP_W / 2
    own = lambda s, w, n: _own(sw, C6.at(s, w, n))                        # noqa: E731
    a, b = own(tl - 0.0015, wt(tl), lift(tl)), own(tl - FOLD + 0.0015, wt(tl), lift(tl))
    sw.box_x(min(a, b), max(a, b), half, inset=0.003, cross=False)        # the folded end, stitched
    sw.line((a + b) / 2, -half + 0.003, (a + b) / 2, half - 0.003)
    a, b = own(s_bar - 0.004, wfb(s_bar - 0.004), GAP), own(s_fb + 0.002, wfb(s_fb), GAP)
    if abs(a - b) > 0.006:
        sw.box_x(min(a, b), max(a, b), half, inset=0.003)                 # the fold-back's box-X
    _valley(g, C6)
    return g, sw, dict(tail_end=C6.at(tl, wt(tl), lift(tl)), curve=C6)


def _corner_tab(ch, lp):
    """S7: up behind the loop's lower bar, over it, down its front and back under the bar into the seam at the
    panel's bottom edge (under the belt stub's lower edge). The layer behind the bar starts just under the bar:
    its own way into the seam is hidden behind the other layer and is not built."""
    bxc, bzc, bhx, bhz = _box(lp["an"]["bars"]["a"])
    loc = lp["loc"]
    R, (xr, zr) = lp["R"], lp["r"]
    a = float(R[0])
    ds = float(BACK.panel_shape(a, 0.0)[1]) - SEAM_GAP                    # the two ends, at the seam
    box = [(bxc - bhx - CL, bzc - bhz - CL), (bxc + bhx + CL, bzc - bhz - CL),
           (bxc + bhx + CL, bzc + bhz + CL), (bxc - bhx - CL, bzc + bhz + CL)]
    cs = ([(R, 0)] + [(loc(x, z), 0.0009) for x, z in _round((xr, zr), box)]
          + [(loc(xr - GAP, zr + 0.0015), 0.002), ((a, ds - 0.0006, R[2] - GAP), 0)])   # (its cut end may lean)
    g = G.Geo("shoulder_%s_corner_tab" % ch.tag)
    cbar = loc(bxc, bzc)

    def wf(q):                                                            # along the rim, then along the bar
        t = (1.0 - _smooth(np.linalg.norm(q - cbar, axis=1), 0.004, 0.010))[:, None]
        return G.unit((1 - t) * np.array([1.0, 0.0, 0.0]) + t * lp["wl"])

    sw = _strip(g, _fil(cs), wf, 1.0, L.ADJ_W, T1, pinch=[lp["pinch"]])
    return g, sw


# ---- one strap, both straps -----------------------------------------------------------------------------------
def _strap(pose, side):
    ch = _Chain(pose, side)
    if ch.short:
        print("shoulder: the %s line is %.0f mm too short for the chain" % (ch.tag, (ADJ_MIN - ch.adj) / MM))
    g_lock, lk = _lock(ch)
    g_adj, _ = _adjuster(ch, lk)
    g_tab, _ = _tab2(ch, lk)
    g_body, _ = _body(ch)
    g_sl, _ = _sleeve(ch)
    g_bk, bk = _buckle(ch)
    g_t5, _ = _tab5(ch, bk)
    g_loop, lp = _loop(ch)
    g_low, _, low = _lower(ch, bk, lp)
    g_ct, _ = _corner_tab(ch, lp)
    C = ch.C
    an = dict(line=C.P, line_out=C.N, length=C.length, adjuster_out=ch.adj, lower_out=ch.low,
              s_ladderloc=ch.s_lock, s_body=(ch.s_b0, ch.s_b1), s_sleeve=(ch.s_sl0, ch.s_b1), s_buckle=ch.s_bk,
              ladderloc=dict(origin=lk["o"], x=lk["x"], z=lk["z"], anchors=lk["world"]),
              buckle=dict(origin=bk["o"], x=bk["x"], z=bk["z"], upper=bk["world_up"], lower=bk["world_dn"]),
              loop=dict(origin=lp["o"], x=lp["u"], z=lp["z7"], anchors=lp["world"]),
              body_top=C.at(ch.s_b0, 0.0, L.BODY_T), body_end=C.at(ch.s_b1, 0.0, L.BODY_T),
              lower_tail_end=low["tail_end"])
    return [g_adj, g_lock, g_tab, g_body, g_sl, g_t5] + g_bk + [g_low, g_loop, g_ct], an


def build_with_anchors(pose):
    """-> (list of Geo, {side: anchors}); side +1 is the wearer's left (+A). anchors, all in the carrier frame:
    line, line_out (the pose line as used: evened, bowed), length, adjuster_out, lower_out (as used),
    s_ladderloc, s_body, s_sleeve, s_buckle (lengths along the line), ladderloc / buckle / loop (origin, x, z and
    the hardware anchors turned into the carrier frame), body_top, body_end, lower_tail_end (points)."""
    geos, an = [], {}
    for side in (1, -1):
        got, an[side] = _strap(pose, side)
        geos += got
    return geos, an


def build(pose):
    return build_with_anchors(pose)[0]


# ---- checks and previews --------------------------------------------------------------------------------------
def bar_hits(geos, an):
    """Webbing points inside a bar's box (the hardware's "bars" anchors): [(piece, bar, count)]; must be empty."""
    bad = []
    for side, tag in ((1, "L"), (-1, "R")):
        web = [g for g in geos if g.name.startswith("shoulder_%s_" % tag) and set(g.mats) == {"web_strap"}]
        for key, sub in (("ladderloc", ("anchors",)), ("buckle", ("upper", "lower")), ("loop", ("anchors",))):
            h = an[side][key]
            x, z = h["x"], h["z"]
            y = np.cross(z, x)
            for s in sub:
                for name, bar in h[s]["bars"].items():
                    c = 0.5 * (bar["a"] + bar["b"])
                    hy = 0.5 * np.linalg.norm(bar["b"] - bar["a"])
                    for g in web:
                        V = np.array(g.verts) - c
                        inside = ((np.abs(V @ x) < bar["size"][0] / 2 - 5e-5) & (np.abs(V @ z) < bar["size"][1] / 2 - 5e-5)
                                  & (np.abs(V @ y) < hy))
                        if inside.any():
                            bad.append((g.name, "%s.%s.%s" % (key, s, name), int(inside.sum())))
    return bad


if __name__ == "__main__":
    import shape_preview as sp
    out = Path("F:/ACM-Extended/_review/talon-b435/work/parts/shoulder")
    out.mkdir(parents=True, exist_ok=True)
    tones = {"web_strap": (86, 86, 92), "plastic": (30, 30, 32), "cordura": (62, 62, 66)}
    for label, pose in (("studio", L.studio()), ("worn", L.worn()), ("pack", L.worn("talon_carry_bag_pack"))):
        if pose is None:
            continue
        geos, an = build_with_anchors(pose)
        print(label, "faces", sum(len(g.faces) for g in geos), {g.name[9:]: len(g.faces) for g in geos})
        print("  stitch lines", sum(len(g.stitches) for g in geos), " bar hits", bar_hits(geos, an))
        for side in (1, -1):
            print("  side %+d: adjuster %.0f mm, lower %.0f mm, line %.0f mm" % (
                side, an[side]["adjuster_out"] / MM, an[side]["lower_out"] / MM, an[side]["length"] / MM))
        ctx = geos + BACK.build(pose)
        if label == "studio":
            sp.sheet(ctx, ["rear", "rear34", "side", (28, 14)], str(out / "shoulder.png"), size=1100, tones=tones)
            for side, tag in ((1, "L"), (-1, "R")):
                a = side * 0.076
                for name, view, zoom in (("top", "rear", (a, 0.0, 0.445, 0.055)), ("top34", (-35 * side, 25), (a, 0.0, 0.450, 0.050)),
                                         ("body", "rear", (a, 0.0, 0.290, 0.17)), ("buckle", "rear", (a, 0.0, 0.110, 0.075)),
                                         ("buckle34", (-40 * side, 20), (a, 0.0, 0.110, 0.075)),
                                         ("corner", "rear", (a, 0.0, 0.030, 0.045)), ("corner34", (-40 * side, 25), (a, 0.0, 0.030, 0.045)),
                                         ("side", (90 * side, 4), (a, 0.0, 0.245, 0.26))):
                    sp.render(ctx, view, str(out / ("%s_%s.png" % (tag, name))), size=1000, zoom=zoom, tones=tones)
        else:
            sp.sheet(ctx, ["rear34", "side", "front34l", "top"], str(out / ("shoulder_%s.png" % label)), size=1000, tones=tones)
            lk, bk, lp = an[1]["ladderloc"]["origin"], an[1]["buckle"]["origin"], an[1]["loop"]["origin"]
            for name, view, o, half in (("lock", (-150, 35), lk, 0.07), ("buckle", (160, 10), bk, 0.11),
                                        ("buckle_side", (110, 5), bk, 0.11), ("corner", (-50, 25), lp, 0.06),
                                        ("corner_rear", "rear", lp, 0.06)):
                sp.render(ctx, view, str(out / ("%s_L_%s.png" % (label, name))), size=900,
                          zoom=(o[0], o[1], o[2], half), tones=tones)
