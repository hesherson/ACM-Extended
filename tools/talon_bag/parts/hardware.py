"""The plastic hardware (SPEC.md section 3; ITW tables and photos in ref/parts): a library for the strap modules.

    python tools/talon_bag/parts/hardware.py        writes work/parts/hardware/*.png and prints counts and checks

Every function builds ONE piece in its own frame and returns (geo, anchors):

    local x   along the webbing that runs through the part
    local y   across the webbing
    local z   out of the flat face; z = 0 is the face that lies on the strap or fabric underneath
    The part is centred on x = 0, y = 0 (ladder-lock, tri-glide, loop).

    A side-release half is built in the frame of the CLOSED buckle: the closed buckle is centred on x = 0, the male
    half's strap end is at x = -L/2, the female half's strap end at x = +L/2. Put both halves at the same origin
    with the same x and z and they are mated (a 0.1 mm parting gap). anchors["mate"] is the middle of the plane
    where the male's shoulder meets the female's mouth; anchors["dir_strap"] points to where that half's strap
    leaves; anchors["dir_mate"] points at the other half.

anchors (metres, local frame; put() turns them into the carrier frame):
    "size"      (length along x, width along y, thickness along z) of the piece (for a buckle half: of the closed
                buckle)
    "slot_w"    the width of webbing the slots take
    "bars"      {name: {"a": point, "b": point, "size": (along x, along z)}}: the centre line of every bar the
                webbing goes round, from its -y end to its +y end (the ends are the inner faces of the side rails),
                and the box its section fits in. Webbing round a bar must stay outside that box.
    "slots"     {name: {"c": point, "len": along x, "w": across}}: the middle of every slot (at the level of the
                bars next to it)
    plus what each piece documents. Keys that start with "dir" are unit directions.

    put(geo, anchors, origin, x, z, name=None) -> (placed geo, anchors in the carrier frame)

How the shapes are made (no booleans): a frame or body is a pair of mirrored half skins lofted along x through
12-point half sections; a section is a side rail alone (where there is a slot) or reaches to the centre line (a
bar, a body, a thumb tab), so rails, bars and bodies are one skin with real walls between them. Toothed bars, the
tri-glide's raised bar, the male halves' arms, pads and guides are closed solids that run into that skin. uv is a
box projection in metres (top faces x-y, side faces x-z or y-z), turned so no island is mirrored.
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
_THIN = 0.03          # mm: a face thinner than this (area / longest edge) is a degenerate sliver and is left out

# ---- numbers that are not in layout.py ------------------------------------------------------------------------
# Slot widths: ITW tables in ref/parts/notes.md 1.2-1.4 (dimension A).
SLOT_1 = 25.3         # Ladderloc 1 in 104-0100 A; Classic SR 1 in A = 0.98 in = 24.9, taken as 25.2
SLOT_SR1 = 25.2
SLOT_SR2 = 51.4       # Classic SR Dual Adjust 2 in A = 2.00 in (50.8) plus running clearance
SLOT_TG2 = 50.5       # EU Classic TG 50 A = 50
SLOT_LOOP = 26.0      # Looploc 1 in A = 26.4, SQR 25 A = 25
# Where a side-release buckle parts (x of the mating plane, closed buckle centred on 0), read off the photos:
MATE_RET = -13.3      # H4 Classic SR pattern: black_60-0009_front_right_buckles (male frame = 0.305 of the length)
MATE_SHO = -21.0      # H2 GTSR pattern: crops_back/acu_buckle_right.jpg (male loop frame = 13 mm of 68)
MATE_SR2 = -26.5      # H6: black_60-0009_rear_straps_belt and itw_classic_sr_dual_adjust_1_5in (male = 0.22-0.25)
GAP = 0.1             # parting gap between the halves
# Underside of an adjuster's rear lip: the standing strap and its tail both pass under it (two layers of
# layout.ADJ_T / BELT_T webbing plus a little air).
LIP_1 = 3.3
LIP_2 = 3.3


# ---- a mesh being put together (millimetres) ------------------------------------------------------------------
def _width(P):
    """Area over longest edge of a polygon given as 3-D points: how thin it is."""
    P = np.asarray(P, float)
    n = np.zeros(3)
    for k in range(1, len(P) - 1):
        n += np.cross(P[k] - P[0], P[k + 1] - P[0])
    e = max(np.linalg.norm(P[k] - P[k - 1]) for k in range(len(P)))
    return 0.0 if e < 1e-9 else 0.5 * np.linalg.norm(n) / e


class _Mesh:
    """Faces of one closed solid. virtual: faces that close it but are never seen (inside another solid, or on the
    mirror plane between two halves): they count for the inside/outside test only."""

    def __init__(self, closed=True):
        self.faces, self.virtual, self.closed = [], [], closed

    def _add(self, pts, virtual=False):
        (self.virtual if virtual else self.faces).append([np.asarray(p, float) for p in pts])

    def tri(self, a, b, c, virtual=False):
        if virtual or _width((a, b, c)) > _THIN:
            self._add((a, b, c), virtual)

    def quad(self, a, b, c, d, virtual=False):
        P = []
        for p in (a, b, c, d):
            p = np.asarray(p, float)
            if not P or np.linalg.norm(p - P[-1]) > 1e-6:
                P.append(p)
        if len(P) > 1 and np.linalg.norm(P[0] - P[-1]) < 1e-6:
            P.pop()
        if len(P) < 3:
            return
        if len(P) == 3:
            return self.tri(*P, virtual=virtual)
        if virtual:
            return self._add(P, True)
        a, b, c, d = P
        n1, n2 = np.cross(b - a, c - a), np.cross(c - a, d - a)          # split a-c
        m1, m2 = np.cross(b - a, d - a), np.cross(c - b, d - b)          # split b-d
        w = [_width((a, b, c)), _width((a, c, d)), _width((a, b, d)), _width((b, c, d))]
        # a corner that lies on the line between its neighbours: the quad is really a triangle
        if w[2] <= _THIN < w[3] and (a - d) @ (b - a) >= 0:
            return self.tri(b, c, d)
        if w[3] <= _THIN < w[2] and (c - b) @ (d - c) >= 0:
            return self.tri(a, b, d)
        if w[0] <= _THIN < w[1] and (b - a) @ (c - b) >= 0:
            return self.tri(a, c, d)
        if w[1] <= _THIN < w[0] and (d - c) @ (a - d) >= 0:
            return self.tri(a, b, c)
        ok_ac = w[0] > _THIN and w[1] > _THIN and n1 @ n2 > 0
        ok_bd = w[2] > _THIN and w[3] > _THIN and m1 @ m2 > 0
        if ok_ac and ok_bd:
            if _width(P) > _THIN:
                self._add(P)
        elif ok_ac:
            self.tri(a, b, c)
            self.tri(a, c, d)
        elif ok_bd:
            self.tri(a, b, d)
            self.tri(b, c, d)
        elif max(w) > _THIN:
            k = int(np.argmax(w))
            self.tri(*[(a, b, c), (a, c, d), (a, b, d), (b, c, d)][k])

    def face_n(self, pts, n):
        """A triangle or quad that must face along n."""
        pts = [np.asarray(p, float) for p in pts]
        nn = np.zeros(3)
        for k in range(1, len(pts) - 1):
            nn += np.cross(pts[k] - pts[0], pts[k + 1] - pts[0])
        if nn @ np.asarray(n, float) < 0:
            pts = pts[::-1]
        (self.tri if len(pts) == 3 else self.quad)(*pts)

    def cap(self, ring, n=None, virtual=False):
        """A flat polygon (any simple outline). n: the way it must face; None: as the ring is wound."""
        P = []
        for p in ring:
            p = np.asarray(p, float)
            if not P or np.linalg.norm(p - P[-1]) > 1e-5:
                P.append(p)
        while len(P) > 1 and np.linalg.norm(P[0] - P[-1]) < 1e-5:
            P.pop()
        if len(P) < 3:
            return
        if n is None:
            n = np.zeros(3)
            for k in range(1, len(P) - 1):
                n += np.cross(P[k] - P[0], P[k + 1] - P[0])
        n = G.unit(np.asarray(n, float))
        u = G.unit(np.cross(n, [0.0, 0.0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0.0, 0.0]))
        v = np.cross(n, u)
        Q = np.array([(p @ u, p @ v) for p in P])
        area = 0.5 * sum(Q[k][0] * Q[(k + 1) % len(Q)][1] - Q[(k + 1) % len(Q)][0] * Q[k][1] for k in range(len(Q)))
        idx = list(range(len(P)))
        if area < 0:
            idx.reverse()
        if virtual:
            for k in range(1, len(idx) - 1):                 # the signed sum is right for the volume test
                self._add((P[idx[0]], P[idx[k]], P[idx[k + 1]]), True)
            return
        tris, guard = [], 0
        while len(idx) > 3 and guard < 400:
            guard += 1
            done = False
            for k in range(len(idx)):
                i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
                a, b, c = Q[i0], Q[i1], Q[i2]
                cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
                if abs(cr) < 1e-7:                           # on a straight run: not a corner
                    idx.pop(k)
                    done = True
                    break
                if cr < 0:
                    continue
                inside = False
                for j in idx:
                    if j in (i0, i1, i2):
                        continue
                    p = Q[j]
                    s0 = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
                    s1 = (c[0] - b[0]) * (p[1] - b[1]) - (c[1] - b[1]) * (p[0] - b[0])
                    s2 = (a[0] - c[0]) * (p[1] - c[1]) - (a[1] - c[1]) * (p[0] - c[0])
                    if s0 > 1e-9 and s1 > 1e-9 and s2 > 1e-9:
                        inside = True
                        break
                if not inside:
                    tris.append((i0, i1, i2))
                    idx.pop(k)
                    done = True
                    break
            if not done:
                break
        if len(idx) == 3:
            tris.append(tuple(idx))
        merged, used = [], [False] * len(tris)               # pairs of triangles into convex quads
        for i in range(len(tris)):
            if used[i]:
                continue
            for j in range(i + 1, len(tris)):
                if used[j]:
                    continue
                sh = set(tris[i]) & set(tris[j])
                if len(sh) != 2:
                    continue
                ti = tris[i]
                while not (ti[0] in sh and ti[1] in sh):
                    ti = (ti[1], ti[2], ti[0])
                d = [q for q in tris[j] if q not in sh][0]
                quad = (ti[0], d, ti[1], ti[2])
                ok = True
                for k in range(4):
                    a, b, c = Q[quad[k - 1]], Q[quad[k]], Q[quad[(k + 1) % 4]]
                    if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < 1e-6:
                        ok = False
                if ok:
                    merged.append(quad)
                    used[i] = used[j] = True
                    break
            if not used[i]:
                merged.append(tris[i])
                used[i] = True
        for f in merged:
            pts = [P[k] for k in f]
            if _width(pts) > _THIN:
                self._add(pts)

    def loft(self, rings, skip=None, flip=False, cap0=None, cap1=None):
        """Quads between each ring and the next (rings: lists of the same number of 3-D points). skip(i, j): strip j
        of interval i is not seen. cap0/cap1: True closes that end with a face, False with an unseen one; the ends
        are wound to agree with the strips, so orient() can turn the whole solid the right way out."""
        for i in range(len(rings) - 1):
            a, b = rings[i], rings[i + 1]
            n = len(a)
            for j in range(n):
                k = (j + 1) % n
                q = (a[j], a[k], b[k], b[j])
                if flip:
                    q = q[::-1]
                self.quad(*q, virtual=bool(skip and skip(i, j)))
        if cap0 is not None:
            self.cap(rings[0] if flip else rings[0][::-1], virtual=not cap0)
        if cap1 is not None:
            self.cap(rings[-1][::-1] if flip else rings[-1], virtual=not cap1)
        return self

    def orient(self):
        if not self.closed:
            return self
        vol = 0.0
        for f in self.faces + self.virtual:
            for k in range(1, len(f) - 1):
                vol += f[0] @ np.cross(f[k], f[k + 1])
        if vol < 0:
            self.faces = [f[::-1] for f in self.faces]
            self.virtual = [f[::-1] for f in self.virtual]
        return self


def _geo(name, meshes, mat):
    """The meshes as one Geo in metres: points welded, a box-projected uv per face (never mirrored)."""
    g = G.Geo(name)
    ids = {}

    def vid(p):
        k = tuple(np.round(p * 1e4).astype(np.int64))
        if k not in ids:
            ids[k] = g.v(p * MM)
        return ids[k]

    for m in meshes:
        for f in m.faces:
            fi = [vid(p) for p in f]
            if len(set(fi)) != len(fi):
                continue
            n = np.zeros(3)
            for k in range(1, len(f) - 1):
                n += np.cross(f[k] - f[0], f[k + 1] - f[0])
            k = int(np.argmax(np.abs(n)))
            pos = n[k] > 0
            if k == 2:
                uv = [((p[0] if pos else -p[0]) * MM, p[1] * MM) for p in f]
            elif k == 0:
                uv = [((p[1] if pos else -p[1]) * MM, p[2] * MM) for p in f]
            else:
                uv = [((-p[0] if pos else p[0]) * MM, p[2] * MM) for p in f]
            g.face(fi, uv, mat)
    return g


# ---- sections -------------------------------------------------------------------------------------------------
def _hring(x, yo, zt, yi=None, zb=0.0, zti=None, zbi=None, full=False, top=None, r=1.0, cb=0.4, c=0.45):
    """The +y half of a section at x, 12 points (x, y, z), counter-clockwise seen from +x.

    A side rail alone (full False): outer face at yo, inner face at yi, bottom zb, top zt; its inner wall is cut at
    zti and zbi (the top and bottom of the bar or body it runs into at the next station).
    A section that reaches the centre line (full True): with zti below the rail top, a bar zti..zbi between the
    rails; without, a body whose top is top(y) (or flat at zt) and whose underside inside yi is at zbi.
    r: radius of the outer top edge, cb: chamfer of the outer bottom edge, c: chamfer of the rail's inner top edge.
    """
    zbi = zb if zbi is None else zbi
    k = 0.2929 * r
    if not full:
        z10 = zt - c if zti is None else min(zti, zt - c)
        pts = [(yi, zbi), (yi, zbi), (yi, zb), (yo - cb, zb), (yo, zb + cb), (yo, zt - r), (yo - k, zt - k),
               (yo - r, zt), (yi + c, zt), (yi, zt - c), (yi, z10), (yi, zbi)]
    else:
        f = top if top is not None else (lambda y: zt)
        ze = f(yo - r)
        if zti is not None and zti < zt - c - 1e-6:
            yb = yi
            p8, p9, p10, p11 = (yi + c, zt), (yi, zt - c), (yi, zti), (0.0, zti)
        else:
            y8 = 0.62 * (yo - r) if yi is None else min(yi, yo - r - 0.25)
            yb = y8 if yi is None else min(yi, yo - cb - 0.25)
            if top is None:
                p8 = p9 = p10 = (y8, ze)
            else:
                p8 = (y8, f(y8))
                p9 = p10 = (0.45 * y8, f(0.45 * y8))
            p11 = (0.0, f(0.0))
        pts = [(0.0, zbi), (yb, zbi), (yb, zb), (yo - cb, zb), (yo, zb + cb), (yo, ze - r), (yo - k, ze - k),
               (yo - r, ze), p8, p9, p10, p11]
    return np.array([(x, y, z) for y, z in pts], float)


def _halves(stations, cap0=True, cap1=True, extra=None):
    """Two mirrored half skins through the stations (dicts for _hring, in rising x). cap0/cap1: the end faces are
    seen. extra(mesh, rings, side): more faces on each half (and extra.skip, a set of (interval, strip) to leave
    open for them). Returns the two meshes."""
    out = []
    full = [bool(s.get("full")) for s in stations]
    hole = getattr(extra, "skip", set()) if extra else set()
    for side in (1, -1):
        rings = [_hring(**s) * np.array([1.0, side, 1.0]) for s in stations]
        m = _Mesh()
        m.loft(rings, skip=lambda i, j: j == 11 and full[i] and full[i + 1], flip=side < 0, cap0=cap0, cap1=cap1)
        if hole:                                             # leave the patches open: drop those quads again
            keep = []
            for f in m.faces:
                c = np.mean(f, 0)
                drop = False
                for i, j in hole:
                    q = np.array([rings[i][j], rings[i][(j + 1) % 12], rings[i + 1][(j + 1) % 12], rings[i + 1][j]])
                    if np.linalg.norm(c - q.mean(0)) < 1e-6:
                        drop = True
                if not drop:
                    keep.append(f)
                else:
                    m.virtual.append(f)
            m.faces = keep
        nv = len(m.virtual) - (len(hole) if hole else 0)
        m.orient()
        if extra:
            m.virtual = m.virtual[:max(nv, 0)] if hole else m.virtual   # the patches take the dropped quads' place
            extra(m, rings, side)
        out.append(m)
    return out


def _corner(x_end, inward, R, yo, fr=(0.0, 0.12, 0.45, 1.0)):
    """A rounded plan corner at an end: [(x, outer y)] from the end inward (inward = +1 or -1 along x)."""
    out = []
    for f in fr:
        d = f * R
        out.append((x_end + inward * d, yo - (R - math.sqrt(max(0.0, R * R - (R - d) ** 2)))))
    return out


def _xring(x, ya, yb, z0, z1, c=0.5):
    """A bar's section at x between ya and yb (ya < yb), top edges chamfered: 6 points, counter-clockwise from +x."""
    return np.array([(x, ya, z0), (x, yb, z0), (x, yb, z1 - c), (x, yb - c, z1), (x, ya + c, z1), (x, ya, z1 - c)])


def _along_x(stations, cap0=False, cap1=True, c=0.5):
    """A closed bar lofted along x through (x, ya, yb, z0, z1) stations (an arm, a pad, a guide)."""
    m = _Mesh()
    rings = [_xring(*s, c=min(c, 0.3 * (s[2] - s[1]), 0.3 * (s[4] - s[3]))) for s in stations]
    return m.loft(rings, cap0=cap0, cap1=cap1).orient()


def _ladder_bar(x0, x1, z0, z1, yh, lean=0.8, ribs=10, rib_h=0.45, rib_y=None):
    """A toothed adjuster bar along y (its ends inside the side rails at +-yh): a leaning section, and ridges
    across its top (each ridge runs along x). Returns [bar, ridges]."""
    s = lean / 2
    sect = [(x0 - s, z0), (x1 - s, z0), (x1 + s, z1 - 0.5), (x1 + s - 0.5, z1), (x0 + s + 0.5, z1), (x0 + s, z1 - 0.5)]
    m = _Mesh()
    rings = [np.array([(x, y, z) for x, z in sect]) for y in (-yh, yh)]
    m.loft(rings, cap0=False, cap1=False).orient()
    t = _Mesh(closed=False)
    ry = rib_y if rib_y is not None else yh - 0.6
    xa, xb = x0 + s + 0.75, x1 + s - 0.75
    p = 2 * ry / ribs
    for k in range(ribs):
        y0, y1, y2 = -ry + k * p, -ry + (k + 0.5) * p, -ry + (k + 1) * p
        t.face_n([(xa, y0, z1), (xb, y0, z1), (xb, y1, z1 + rib_h), (xa, y1, z1 + rib_h)], (0, -0.5, 1))
        t.face_n([(xa, y1, z1 + rib_h), (xb, y1, z1 + rib_h), (xb, y2, z1), (xa, y2, z1)], (0, 0.5, 1))
        t.face_n([(xa, y0, z1), (xa, y1, z1 + rib_h), (xa, y2, z1)], (-1, 0, 0))
        t.face_n([(xb, y0, z1), (xb, y1, z1 + rib_h), (xb, y2, z1)], (1, 0, 0))
    return [m, t]


# ---- anchors --------------------------------------------------------------------------------------------------
def _pt(x, y, z):
    return np.array([x, y, z], float) * MM


def _bar(x, yh, z, sx, sz):
    return dict(a=_pt(x, -yh, z), b=_pt(x, yh, z), size=(sx * MM, sz * MM))


def _slot(x, z, length, w):
    return dict(c=_pt(x, 0.0, z), len=length * MM, w=w * MM)


def _turn(a, R, o, direction=False):
    if isinstance(a, dict):
        return {k: _turn(v, R, o, direction or str(k).startswith("dir")) for k, v in a.items()}
    if isinstance(a, np.ndarray):
        return a @ R.T if direction else a @ R.T + o
    return a


def put(geo, anchors, origin, x, z, name=None):
    """The piece set down in the carrier's frame (solid.place: local x along x, local z along z made square to x,
    local y = z cross x). Returns (placed geo, anchors in the carrier frame)."""
    ex = G.unit(np.asarray(x, float))
    ez = np.asarray(z, float)
    ez = G.unit(ez - ex * (ez @ ex))
    R = np.stack([ex, np.cross(ez, ex), ez], 1)
    return S.place(geo, origin, x, z, name), _turn(anchors, R, np.asarray(origin, float))


# ---- H3: 1 in rectangular loop ---------------------------------------------------------------------------------
def loop_1(mat="plastic"):
    """H3, 1 in rectangular loop, 22 along the webbing x 34 across x 5. bars "a" (at -x) and "b" (at +x), slot
    "slot". Symmetric end for end."""
    lx, w, t = (v / MM for v in L.HW_LOOP_1)
    hx, yo, yi, R = lx / 2, w / 2, SLOT_LOOP / 2, 4.0
    bar = 4.0
    kw = dict(yi=yi, r=1.4, cb=0.8, c=0.6)
    st = []
    for k, (x, y) in enumerate(_corner(-hx, 1, R, yo)):
        st.append(dict(x=x, yo=y, zt=t - (0.6 if k == 0 else 0.0), zb=0.35 if k == 0 else 0.0, full=True, **kw))
    st.append(dict(x=-hx + bar, yo=yo, zt=t, **kw))
    st += [dict(s, x=-s["x"]) for s in reversed(st)]
    g = _geo("hw_loop_1", _halves(st), mat)
    an = dict(size=(lx * MM, w * MM, t * MM), slot_w=SLOT_LOOP * MM,
              bars=dict(a=_bar(-hx + bar / 2, yi, t / 2, bar, t), b=_bar(hx - bar / 2, yi, t / 2, bar, t)),
              slots=dict(slot=_slot(0.0, t / 2, lx - 2 * bar, SLOT_LOOP)))
    return g, an


# ---- H5: 2 in tri-glide ---------------------------------------------------------------------------------------
def triglide_2(mat="plastic"):
    """H5, 2 in tri-glide, 30 along the webbing x 56.5 across x 7: rounded corners, a cambered frame, a raised and
    waisted centre bar. bars "rear" (-x), "centre", "front" (+x); slots "rear", "front". Symmetric end for end."""
    lx, w, t = (v / MM for v in L.HW_TRIGLIDE_2)
    hx, yo, yi, R = lx / 2, w / 2, SLOT_TG2 / 2, 6.0
    bar, zf, zm = 4.5, 4.4, 5.3                               # end bars; frame height at the ends and in the middle
    kw = dict(yi=yi, r=1.5, cb=0.9, c=0.6)
    st = []
    for k, (x, y) in enumerate(_corner(-hx, 1, R, yo, (0.0, 0.12, 0.45, bar / R))):
        st.append(dict(x=x, yo=y, zt=zf - (0.6 if k == 0 else 0.0), zb=0.35 if k == 0 else 0.0, full=True, **kw))
    y_bar = st[-1]["yo"]
    st.append(dict(x=-hx + bar, yo=y_bar, zt=zf, **kw))
    st.append(dict(x=-hx + R + 1.0, yo=yo, zt=zf + 0.35, **kw))
    st.append(dict(x=0.0, yo=yo, zt=zm, **kw))
    st += [dict(s, x=-s["x"]) for s in reversed(st[:-1])]
    meshes = _halves(st)
    # the raised centre bar: waisted, its ends sunk into the rails
    cb = _Mesh()
    rings = []
    for y in (-yi - 0.5, -yi + 4.5, -9.0, 9.0, yi - 4.5, yi + 0.5):
        hw = 3.5 + 1.0 * (abs(y) / yi) ** 2
        end = abs(y) > yi
        z0, z1 = (0.9, zf - 0.4) if end else (2.0, t)
        rings.append(np.array([(x, y, z) for x, z in ((-hw, z0 + 0.6), (-hw + 0.6, z0), (hw - 0.6, z0), (hw, z0 + 0.6),
                                                      (hw, z1 - 1.3), (hw - 1.3, z1), (-hw + 1.3, z1), (-hw, z1 - 1.3))]))
    meshes.append(cb.loft(rings, cap0=False, cap1=False).orient())
    g = _geo("hw_triglide_2", meshes, mat)
    xb = hx - bar / 2
    an = dict(size=(lx * MM, w * MM, t * MM), slot_w=SLOT_TG2 * MM,
              bars=dict(rear=_bar(-xb, yi, zf / 2, bar, zf), centre=_bar(0.0, yi, (2.0 + t) / 2, 9.0, t - 2.0),
                        front=_bar(xb, yi, zf / 2, bar, zf)),
              slots=dict(rear=_slot(-(hx - bar + 4.5) / 2, zf / 2, hx - bar - 4.5, SLOT_TG2),
                         front=_slot((hx - bar + 4.5) / 2, zf / 2, hx - bar - 4.5, SLOT_TG2)))
    return g, an


# ---- H1: 1 in ladder-lock -------------------------------------------------------------------------------------
def ladderloc_1(mat="plastic"):
    """H1, 1 in ladder-lock, 40.7 x 32.4 x 7.7: +x is the thumb tab's end, -x the plain rear bar.

    bars "rear" (the sewn tab loops round it) and "centre" (ribbed; the adjuster strap goes up through slot "rear",
    over it toward the tab and down through slot "front", the tail leaving under the tab). slots "rear" (between
    the rear and centre bars) and "front" (between the centre bar and the tab). "tab_under_root" and
    "tab_under_tip": the tab's underside on the centre line (webbing that leaves under the tab stays below the
    line between them); "tab_tip": the tip's top; "hole": the middle of the hole in the tab; "dir_tab": +x.
    The bars' undersides are 1.2 above z = 0 so webbing passes under them.
    """
    lx, w, t = (v / MM for v in L.HW_LADDER_1)
    hx, yo, yi = lx / 2, w / 2, SLOT_1 / 2
    x_rb = -hx + 4.7                                         # front of the rear bar
    cb0, cb1 = -5.65, 0.35                                   # the centre bar
    x_tab = hx - 13.0                                        # the tab's rear edge
    zrail = lambda x: float(np.interp(x, [-hx, x_rb, -9.0, -2.65, 3.0, x_tab], [4.2, 5.0, 6.8, t, 7.3, 6.6]))
    zbar = 1.2
    kw = dict(yi=yi, r=1.3, cb=0.6, c=0.45)
    st = []
    for k, (x, y) in enumerate(_corner(-hx, 1, 3.4, yo)):
        st.append(dict(x=x, yo=y, zt=zrail(x) - (0.5 if k == 0 else 0.0), zb=0.3 if k == 0 else 0.0,
                       zbi=zbar + (0.25 if k == 0 else 0.0), full=True, **kw))
    st.append(dict(x=x_rb, yo=yo, zt=zrail(x_rb), zbi=zbar, full=True, **kw))
    st.append(dict(x=x_rb, yo=yo, zt=zrail(x_rb), zbi=zbar, **kw))
    for x in (-9.0, -2.65, 3.0):
        st.append(dict(x=x, yo=yo, zt=zrail(x), zbi=float(np.interp(x, [x_rb, x_tab], [zbar, 3.2])), **kw))
    st.append(dict(x=x_tab, yo=yo, zt=zrail(x_tab), zbi=3.2, **kw))
    # the thumb tab: a shield-shaped dome, lower than the rails at its root and crowned at its tip
    ts = (0.0, 0.2, 0.36, 0.66, 0.8, 0.9, 0.965, 1.0)
    tab = {}
    for tt in ts:
        x = x_tab + 13.0 * tt
        y = yo * (1.0 - tt ** 2.5) ** (1 / 2.5) if tt < 1.0 else 3.6
        ze = 6.6 - 4.9 * tt ** 1.4                           # top at the edge
        dip = 0.45 - 0.95 * tt                               # the middle is this much lower (negative: higher)
        zu = 3.2 * (1.0 - tt) ** 1.1 + 0.25                  # underside
        last = tt == 1.0
        top = (lambda yy, ze=ze, dip=dip, y=y: ze - dip * (1.0 - (yy / y) ** 2))
        tab[tt] = (x, top, zu)
        st.append(dict(x=x, yo=y, zt=ze, zbi=zu + (0.2 if last else 0.0), zb=0.25 if last else 0.0, full=True, top=top,
                       yi=min(yi, y - 2.0), r=1.3 if not last else 0.8, cb=0.6, c=0.45))
    i_hole = len(st) - len(ts) + 2                           # the interval between tt 0.36 and 0.66
    xc = x_tab + 13.0 * 0.51
    hexa = [(xc - 1.7, 0.0), (xc - 1.7, 1.9), (xc, 3.5), (xc + 1.7, 1.9), (xc + 1.7, 0.0)]

    def hole(m, rings, side):
        a, b = rings[i_hole], rings[i_hole + 1]

        def lin(q0, q1, q2, q3, x, y):                       # the quad's own surface at (x, y)
            u = (x - q0[0]) / (q3[0] - q0[0])
            p, q = q0 + (q3 - q0) * u, q1 + (q2 - q1) * u
            v = 0.0 if abs(q[1] - p[1]) < 1e-9 else (y * side - p[1]) / (q[1] - p[1])
            return p + (q - p) * v

        tops = [lin(a[11], a[10], b[10], b[11], x, y) for x, y in hexa]
        bots = [lin(a[0], a[1], b[1], b[0], x, y) for x, y in hexa]
        up, dn = np.array([0, 0, 1.0]), np.array([0, 0, -1.0])
        for H, (c0, c1, d1, d0), n in ((tops, (a[11], a[10], b[10], b[11]), up), (bots, (a[0], a[1], b[1], b[0]), dn)):
            for tri in ((c0, H[0], H[1]), (c0, H[1], c1), (c1, H[1], H[2]), (c1, H[2], d1), (d1, H[2], H[3]),
                        (d1, H[3], d0), (d0, H[3], H[4])):
                m.face_n(list(tri), n)
        mid = np.array([xc, 0.0, 0.0])
        for k in range(4):
            c = (tops[k] + tops[k + 1]) / 2
            n = mid - c
            n[2] = 0.0
            m.face_n([tops[k], tops[k + 1], bots[k + 1], bots[k]], n)

    hole.skip = {(i_hole, 10), (i_hole, 0)}
    meshes = _halves(st, extra=hole)
    meshes += _ladder_bar(cb0, cb1, 2.0, 7.0, yi + 0.35, lean=0.8, ribs=11, rib_h=0.45, rib_y=yi - 0.5)
    g = _geo("hw_ladderloc_1", meshes, mat)
    zr = zrail((-hx + x_rb) / 2)
    an = dict(size=(lx * MM, w * MM, t * MM), slot_w=SLOT_1 * MM,
              bars=dict(rear=_bar((-hx + x_rb) / 2, yi, (zbar + zr) / 2, 4.7, zr - zbar),
                        centre=_bar((cb0 + cb1) / 2, yi, 4.75, cb1 - cb0 + 0.8, 5.5)),
              slots=dict(rear=_slot((x_rb + cb0) / 2, 3.5, cb0 - x_rb - 0.4, SLOT_1),
                         front=_slot((cb1 + x_tab) / 2, 4.5, x_tab - cb1 - 0.4, SLOT_1)),
              tab_under_root=_pt(x_tab, 0.0, 3.45), tab_under_tip=_pt(hx, 0.0, 0.45), tab_tip=_pt(hx, 0.0, 2.1),
              hole=_pt(xc, 0.0, 3.0), dir_tab=np.array([1.0, 0.0, 0.0]))
    return g, an


# ---- side-release buckles -------------------------------------------------------------------------------------
def _mouth(st0, wall, steps):
    """The stations of a female body's open mouth, ahead of its first outer station st0. steps: [(depth, half
    width)] from the rim inward, each a recess that deep (from the mouth) and that wide (None: the body's width less
    the wall): the last is the cavity's floor."""
    top = st0.get("top")
    out = []
    d0 = 0.0
    for depth, half in steps:
        inner = dict(st0, yo=st0["yo"] - wall if half is None else half, zt=st0["zt"] - wall,
                     zb=st0.get("zb", 0.0) + wall, zbi=None, yi=None, r=0.5, cb=0.3,
                     top=(lambda y, f=top: f(y) - wall) if top else None)
        out = [dict(inner, x=st0["x"] + depth), dict(inner, x=st0["x"] + d0)] + out
        d0 = depth
    return out


def _body_top(zt, yo, crown):
    return lambda y: zt - crown * (y / yo) ** 2


def _frame_end(x_end, inward, R, yo, zt_of, yi, zti, zbi, kw):
    """The stations of a rear bar with rounded plan corners at a strap end (a bar zbi..zti between rails), from the
    end inward."""
    st = []
    for k, (x, y) in enumerate(_corner(x_end, inward, R, yo)):
        e = 0.45 if k == 0 else 0.0
        st.append(dict(x=x, yo=y, zt=zt_of(x) - e, zb=0.3 if k == 0 else 0.0, zti=zti - e * 0.6, zbi=zbi + e * 0.5,
                       full=True, yi=yi, **kw))
    return st


def _lip_end(x_end, inward, R, yo, zt_of, yi, zbi, kw):
    """The stations of a raised rear lip at a strap end: a bar as high as the rails with its underside at zbi (the
    standing strap and the tail pass under it), rounded plan corners; from the end inward."""
    st = []
    for k, (x, y) in enumerate(_corner(x_end, inward, R, yo)):
        st.append(dict(x=x, yo=y, zt=zt_of(x) - (0.5 if k == 0 else 0.0), zb=0.3 if k == 0 else 0.0,
                       zbi=zbi + (0.25 if k == 0 else 0.0), full=True, yi=yi, **kw))
    return st


def sr1_male(kind="shoulder", mat="plastic"):
    """A 1 in side-release male half, in the closed buckle's frame (strap end at x = -34).

    kind "shoulder" (H2, GTSR look): a plain single bar "bar" and slot "slot"; slim arms with pointed pads; a
    two-rail centre guide. kind "retention" (H4, Classic SR look): a two-bar ladder adjuster: toothed bar
    "ladder", plain "rear" bar, slots "in" (between the shoulder and the toothed bar: the strap comes up through
    it) and "out" (between the two bars: the strap goes down through it and the tail leaves under the rear bar);
    arms with lozenge pads; a centre guide tongue.
    anchors also: "mate", "dir_strap" (-x), "dir_mate" (+x), "pads" {"l": point, "r": point} (middle of each
    release pad's outer face, l = +y).
    """
    lx, w, t = (v / MM for v in L.HW_SR_1)
    hx, yo, yi = lx / 2, w / 2, SLOT_SR1 / 2
    kw = dict(r=1.0, cb=0.4, c=0.45)
    meshes = []
    if kind == "retention":
        xm = MATE_RET - GAP
        x_rb, lb0, lb1, x_sh = -hx + 3.5, -26.0, -20.8, -15.3
        zr = lambda x: float(np.interp(x, [-hx, x_rb, x_sh], [6.6, 7.2, 10.6]))
        zbi = LIP_1
        st = _lip_end(-hx, 1, 3.0, yo, zr, yi, zbi, kw)
        st.append(dict(x=x_rb, yo=yo, zt=zr(x_rb), zbi=zbi, full=True, yi=yi, **kw))
        st.append(dict(x=x_rb, yo=yo, zt=zr(x_rb), zbi=zbi, yi=yi, **kw))
        st.append(dict(x=-23.0, yo=yo, zt=zr(-23.0), yi=yi, **kw))
        st.append(dict(x=x_sh, yo=yo, zt=zr(x_sh), yi=yi, **kw))
        top = _body_top(11.2, yo, 0.5)
        st.append(dict(x=x_sh, yo=yo, zt=11.2, top=top, full=True, yi=yi, **kw))
        st.append(dict(x=xm, yo=yo, zt=11.2, top=top, full=True, yi=yi, **kw))
        meshes += _halves(st)
        meshes += _ladder_bar(lb0, lb1, 2.2, 7.4, yi + 0.35, lean=-0.8, ribs=11, rib_y=yi - 0.5)
        arm = [(x_sh + 0.6, 9.6, 12.4, 3.0, 8.7), (-4.0, 10.0, 12.6, 3.0, 8.7), (1.6, 10.5, 13.2, 2.8, 8.9),
               (4.4, 8.9, 15.5, 2.5, 9.3), (9.0, 8.7, 15.8, 2.5, 9.3), (13.4, 8.8, 15.6, 2.5, 9.3),
               (15.6, 10.2, 14.2, 3.0, 8.8)]
        for sg in (1, -1):
            meshes.append(_along_x([(x, ya, yb, z0, z1) if sg > 0 else (x, -yb, -ya, z0, z1)
                                    for x, ya, yb, z0, z1 in arm], c=0.7))
        meshes.append(_along_x([(x_sh + 0.6, -3.0, 3.0, 2.8, 8.9), (3.0, -2.6, 2.6, 2.8, 8.9), (7.0, -1.2, 1.2, 3.6, 8.1)]))
        an = dict(bars=dict(ladder=_bar((lb0 + lb1) / 2, yi, 4.8, lb1 - lb0 + 0.8, 5.7),
                            rear=_bar((-hx + x_rb) / 2, yi, (zr(-hx + 1.75) + zbi) / 2, 3.5, zr(-hx + 1.75) - zbi)),
                  slots={"in": _slot((lb1 + x_sh) / 2, 4.5, x_sh - lb1 - 0.4, SLOT_SR1),
                         "out": _slot((x_rb + lb0) / 2, 3.5, lb0 - x_rb - 0.4, SLOT_SR1)},
                  pads=dict(l=_pt(9.0, 15.8, 5.9), r=_pt(9.0, -15.8, 5.9)))
        mate = MATE_RET
    elif kind == "shoulder":
        xm = MATE_SHO - GAP
        x_b, x_sh = -hx + 4.5, -22.3
        zr = lambda x: float(np.interp(x, [-hx, x_b, x_sh], [6.8, 7.4, 9.6]))
        zti, zbi = 5.8, 1.9
        st = _frame_end(-hx, 1, 1.8, yo, zr, yi, zti, zbi, kw)       # the rails stand above the bar, ends rounded
        st.append(dict(x=x_b, yo=yo, zt=zr(x_b), zti=zti, zbi=zbi, full=True, yi=yi, **kw))
        st.append(dict(x=x_b, yo=yo, zt=zr(x_b), zti=zti, zbi=zbi, yi=yi, **kw))
        st.append(dict(x=x_sh, yo=yo, zt=zr(x_sh), yi=yi, **kw))
        top = _body_top(11.0, yo, 0.5)
        st.append(dict(x=x_sh, yo=yo, zt=11.0, top=top, full=True, yi=yi, **kw))
        st.append(dict(x=xm, yo=yo, zt=11.0, top=top, full=True, yi=yi, **kw))
        meshes += _halves(st)
        # flat blades, pointed at the far end, their outer edges flush with the body's sides
        arm = [(x_sh + 0.5, 11.2, 15.0, 3.0, 9.0), (-18.4, 11.0, 15.7, 2.7, 9.5), (-8.0, 10.9, 15.75, 2.7, 9.5),
               (-4.5, 11.5, 15.7, 2.7, 9.5), (-0.9, 14.2, 15.6, 3.2, 9.0)]
        for sg in (1, -1):
            meshes.append(_along_x([(x, ya, yb, z0, z1) if sg > 0 else (x, -yb, -ya, z0, z1)
                                    for x, ya, yb, z0, z1 in arm], c=0.6))
            rail = [(x_sh + 0.5, 1.5, 3.1, 3.2, 8.4), (-7.0, 1.5, 3.1, 3.2, 8.4), (-4.5, 1.7, 2.9, 4.0, 7.6)]
            meshes.append(_along_x([(x, ya, yb, z0, z1) if sg > 0 else (x, -yb, -ya, z0, z1)
                                    for x, ya, yb, z0, z1 in rail], c=0.4))
        an = dict(bars=dict(bar=_bar((-hx + x_b) / 2, yi, (zbi + zti) / 2, 4.5, zti - zbi)),
                  slots=dict(slot=_slot((x_b + x_sh) / 2, 3.4, x_sh - x_b, SLOT_SR1)),
                  pads=dict(l=_pt(-10.0, 15.75, 6.1), r=_pt(-10.0, -15.75, 6.1)))
        mate = MATE_SHO
    else:
        raise ValueError(kind)
    an.update(size=(lx * MM, w * MM, t * MM), slot_w=SLOT_SR1 * MM, mate=_pt(mate, 0.0, t / 2),
              dir_strap=np.array([-1.0, 0.0, 0.0]), dir_mate=np.array([1.0, 0.0, 0.0]))
    return _geo("hw_sr1_male_" + kind, meshes, mat), an


def sr1_female(kind="shoulder", mat="plastic"):
    """A 1 in side-release female half, in the closed buckle's frame (strap end at x = +34).

    kind "shoulder" (H2, GTSR look): a waisted sleeve with angled notches behind the mouth, and at its far end the
    adjuster: toothed bar "ladder", "rear" bar (a raised lip), slots "in" (between the body and the toothed bar:
    the strap comes up through it) and "out" (the strap goes down through it; the tail leaves under the rear bar).
    kind "retention" (H4, Classic SR look): a flat body with squared shoulders and side cut-outs, a single end bar
    "bar" and slot "slot".
    anchors also: "mate", "dir_strap" (+x), "dir_mate" (-x).
    """
    lx, w, t = (v / MM for v in L.HW_SR_1)
    hx, yo, yi = lx / 2, w / 2, SLOT_SR1 / 2
    kw = dict(r=1.0, cb=0.4, c=0.45)
    meshes = []
    if kind == "retention":
        xm = MATE_RET
        x_w, x_sl, x_eb = 17.2, 19.6, 30.8                   # the cut-outs' far wall, the slot, the end bar
        zt = lambda x: float(np.interp(x, [xm, -10.0, -0.6, 15.0, x_w, x_sl], [11.2, 11.6, t, t, 11.4, 10.4]))

        def body(x, y, **more):
            return dict(x=x, yo=y, zt=zt(x), top=_body_top(zt(x), 16.0, 0.5), full=True, **dict(kw, **more))

        st = [body(xm, yo)]
        st = _mouth(st[0], 1.5, [(5.0, None)]) + st
        st += [body(-10.0, yo), body(-0.6, yo), body(2.4, 8.0), body(9.0, 7.6), body(15.0, 7.8), body(16.4, 9.2),
               body(x_w, 11.2), body(x_w, yo), body(x_sl, yo, yi=yi)]
        zr = lambda x: float(np.interp(x, [x_sl, x_eb, hx], [10.4, 9.2, 8.6]))
        zti, zbi = 7.8, 2.2
        st.append(dict(x=x_sl, yo=yo, zt=zr(x_sl), yi=yi, **kw))
        st.append(dict(x=x_eb, yo=yo, zt=zr(x_eb), zti=zti, zbi=zbi, yi=yi, **kw))
        st.append(dict(x=x_eb, yo=yo, zt=zr(x_eb), zti=zti, zbi=zbi, full=True, yi=yi, **kw))
        st += list(reversed(_frame_end(hx, -1, 1.8, yo, zr, yi, zti, zbi, kw)))
        meshes += _halves(st)
        an = dict(bars=dict(bar=_bar((x_eb + hx) / 2, yi, (zti + zbi) / 2, hx - x_eb, zti - zbi)),
                  slots=dict(slot=_slot((x_sl + x_eb) / 2, 5.0, x_eb - x_sl, SLOT_SR1)))
        mate = MATE_RET
    elif kind == "shoulder":
        xm = MATE_SHO
        zt = lambda x: float(np.interp(x, [xm, -17.0, 3.5, 12.0], [11.3, t, t, 11.2]))

        def body(x, y, **more):
            return dict(x=x, yo=y, zt=zt(x), top=_body_top(zt(x), 16.0, 0.5), full=True, **dict(kw, **more))

        st = [body(xm, yo)]
        st = _mouth(st[0], 1.5, [(2.0, None), (6.0, 7.3)]) + st
        x_be = 12.0                                              # the body's far end
        st += [body(-18.6, yo), body(-18.6, 8.9), body(-10.0, 8.7), body(-5.0, 8.7), body(2.4, 15.5),
               body(3.6, yo), body(x_be, yo, yi=yi)]
        x_rb, lb0, lb1 = 28.2, 16.0, 21.8
        zr = lambda x: float(np.interp(x, [x_be, x_rb, hx], [8.8, 7.8, 7.2]))
        zbi = LIP_1
        st.append(dict(x=x_be, yo=yo, zt=zr(x_be), yi=yi, **kw))
        st.append(dict(x=20.0, yo=yo, zt=zr(20.0), yi=yi, **kw))
        st.append(dict(x=x_rb, yo=yo, zt=zr(x_rb), zbi=zbi, yi=yi, **kw))
        st.append(dict(x=x_rb, yo=yo, zt=zr(x_rb), zbi=zbi, full=True, yi=yi, **kw))
        st += list(reversed(_lip_end(hx, -1, 3.0, yo, zr, yi, zbi, kw)))
        meshes += _halves(st)
        meshes += _ladder_bar(lb0, lb1, 2.2, 7.0, yi + 0.35, lean=0.8, ribs=11, rib_y=yi - 0.5)
        zb_ = zr((x_rb + hx) / 2)
        an = dict(bars=dict(ladder=_bar((lb0 + lb1) / 2, yi, 4.6, lb1 - lb0 + 0.8, 5.3),
                            rear=_bar((x_rb + hx) / 2, yi, (zbi + zb_) / 2, hx - x_rb, zb_ - zbi)),
                  slots={"in": _slot((x_be + lb0) / 2, 4.5, lb0 - x_be - 0.4, SLOT_SR1),
                         "out": _slot((lb1 + x_rb) / 2, 3.8, x_rb - lb1 - 0.4, SLOT_SR1)})
        mate = MATE_SHO
    else:
        raise ValueError(kind)
    an.update(size=(lx * MM, w * MM, t * MM), slot_w=SLOT_SR1 * MM, mate=_pt(mate, 0.0, t / 2),
              dir_strap=np.array([1.0, 0.0, 0.0]), dir_mate=np.array([-1.0, 0.0, 0.0]))
    return _geo("hw_sr1_female_" + kind, meshes, mat), an


# H6: where things are along the 2 in buckle
_SR2 = dict(rb=4.4, lb=(8.6, 14.6), sh=18.2)                 # from each strap end: rear bar, toothed bar, shoulder


def sr2_male(mat="plastic"):
    """H6, 2 in side-release dual adjust, the male half, in the closed buckle's frame (strap end at x = -47).
    Toothed bar "ladder", plain "rear" bar, slots "in" (the strap comes up through it) and "out" (it goes down
    through it; the tail leaves under the rear bar). anchors also "mate", "dir_strap" (-x), "dir_mate" (+x),
    "pads" {"l", "r"}."""
    lx, w, t = (v / MM for v in L.HW_SR_2)
    hx, yo, yi = lx / 2, w / 2, SLOT_SR2 / 2
    kw = dict(r=1.2, cb=0.5, c=0.5)
    xm = MATE_SR2 - GAP
    x_rb, lb0, lb1, x_sh = -hx + _SR2["rb"], -hx + _SR2["lb"][0], -hx + _SR2["lb"][1], -hx + _SR2["sh"]
    zr = lambda x: float(np.interp(x, [-hx, x_rb, x_sh], [8.6, 9.2, 14.2]))
    zbi = LIP_2
    st = _lip_end(-hx, 1, 3.5, yo, zr, yi, zbi, kw)
    st.append(dict(x=x_rb, yo=yo, zt=zr(x_rb), zbi=zbi, full=True, yi=yi, **kw))
    st.append(dict(x=x_rb, yo=yo, zt=zr(x_rb), zbi=zbi, yi=yi, **kw))
    st.append(dict(x=(lb0 + lb1) / 2, yo=yo, zt=zr((lb0 + lb1) / 2), yi=yi, **kw))
    st.append(dict(x=x_sh, yo=yo, zt=zr(x_sh), yi=yi, **kw))
    top = _body_top(16.1, yo, 0.6)
    st.append(dict(x=x_sh, yo=yo, zt=16.1, top=top, full=True, yi=yi, **kw))
    st.append(dict(x=xm, yo=yo, zt=16.1, top=top, full=True, yi=yi, **kw))
    meshes = _halves(st)
    meshes += _ladder_bar(lb0, lb1, 2.6, 9.6, yi + 0.4, lean=-1.0, ribs=18, rib_h=0.6, rib_y=yi - 0.7)
    arm = [(x_sh + 0.6, 21.8, 25.2, 4.0, 12.5), (-15.0, 23.4, 26.4, 4.0, 12.5), (-11.6, 24.6, 27.4, 3.8, 12.7),
           (-9.2, 24.3, 28.4, 3.6, 12.9), (-6.0, 21.3, 29.0, 3.6, 12.9), (-1.0, 19.7, 29.1, 3.6, 12.9),
           (4.5, 19.8, 29.0, 3.6, 12.9), (7.6, 21.0, 27.8, 4.2, 12.3)]
    for sg in (1, -1):
        meshes.append(_along_x([(x, ya, yb, z0, z1) if sg > 0 else (x, -yb, -ya, z0, z1) for x, ya, yb, z0, z1 in arm],
                               c=1.0))
    meshes.append(_along_x([(x_sh + 0.6, -7.0, 7.0, 4.0, 12.5), (-7.0, -6.0, 6.0, 4.0, 12.5), (-4.0, -7.6, 7.6, 4.0, 12.5),
                            (2.5, -2.0, 2.0, 5.0, 11.5)], c=0.8))
    an = dict(size=(lx * MM, w * MM, t * MM), slot_w=SLOT_SR2 * MM,
              bars=dict(ladder=_bar((lb0 + lb1) / 2, yi, 6.4, lb1 - lb0 + 1.0, 7.6),
                        rear=_bar((-hx + x_rb) / 2, yi, (zr(-hx + 2.2) + zbi) / 2, _SR2["rb"], zr(-hx + 2.2) - zbi)),
              slots={"in": _slot((lb1 + x_sh) / 2, 6.0, x_sh - lb1 - 0.5, SLOT_SR2),
                     "out": _slot((x_rb + lb0) / 2, 4.5, lb0 - x_rb - 0.5, SLOT_SR2)},
              pads=dict(l=_pt(-1.0, 29.1, 8.25), r=_pt(-1.0, -29.1, 8.25)),
              mate=_pt(MATE_SR2, 0.0, t / 2), dir_strap=np.array([-1.0, 0.0, 0.0]), dir_mate=np.array([1.0, 0.0, 0.0]))
    return _geo("hw_sr2_male", meshes, mat), an


def sr2_female(mat="plastic"):
    """H6, the female half (strap end at x = +47): the body with its two scalloped side windows near the far end,
    a raised label panel, and its own adjuster: toothed bar "ladder", plain "rear" bar, slots "in" and "out" (as
    on the male half). anchors also "mate", "dir_strap" (+x), "dir_mate" (-x)."""
    lx, w, t = (v / MM for v in L.HW_SR_2)
    hx, yo, yi = lx / 2, w / 2, SLOT_SR2 / 2
    kw = dict(r=1.2, cb=0.5, c=0.5)
    xm = MATE_SR2
    x_rb, lb0, lb1, x_fr = hx - _SR2["rb"], hx - _SR2["lb"][1], hx - _SR2["lb"][0], 24.5
    zt = lambda x: float(np.interp(x, [xm, -23.5, 19.5, x_fr], [16.1, t, t, 13.4]))

    def body(x, y, **more):
        return dict(x=x, yo=y, zt=zt(x), top=_body_top(zt(x), yo, 0.6), full=True, **dict(kw, **more))

    st = [body(xm, yo)]
    st = _mouth(st[0], 2.0, [(8.0, None)]) + st
    st += [body(-23.5, yo), body(-13.0, yo), body(-10.0, 24.0), body(-6.0, 20.2), body(-1.0, 18.6), body(4.5, 18.7),
           body(8.5, 20.2), body(9.0, 21.6), body(9.0, yo), body(19.5, yo), body(x_fr, yo, yi=yi)]
    zr = lambda x: float(np.interp(x, [x_fr, x_rb, hx], [13.0, 9.2, 8.6]))
    zbi = LIP_2
    st.append(dict(x=x_fr, yo=yo, zt=zr(x_fr), yi=yi, **kw))
    st.append(dict(x=(lb0 + lb1) / 2, yo=yo, zt=zr((lb0 + lb1) / 2), yi=yi, **kw))
    st.append(dict(x=x_rb, yo=yo, zt=zr(x_rb), zbi=zbi, yi=yi, **kw))
    st.append(dict(x=x_rb, yo=yo, zt=zr(x_rb), zbi=zbi, full=True, yi=yi, **kw))
    st += list(reversed(_lip_end(hx, -1, 3.5, yo, zr, yi, zbi, kw)))
    meshes = _halves(st)
    meshes += _ladder_bar(lb0, lb1, 2.6, 9.6, yi + 0.4, lean=1.0, ribs=18, rib_h=0.6, rib_y=yi - 0.7)
    # the label panel: a low raised rectangle on the top face (black_60-0009_rear_straps_belt: a faint step)
    p = _Mesh(closed=False)
    x0, x1, yp, e = -20.0, 5.0, 12.5, 0.45
    ztop = t - 0.6 * (yp / yo) ** 2 + 0.3
    c = [np.array(q) for q in ((x0, -yp, ztop), (x1, -yp, ztop), (x1, yp, ztop), (x0, yp, ztop))]
    o = [np.array(q) for q in ((x0 - e, -yp - e, ztop - 0.45), (x1 + e, -yp - e, ztop - 0.45),
                               (x1 + e, yp + e, ztop - 0.45), (x0 - e, yp + e, ztop - 0.45))]
    p.face_n(c, (0, 0, 1))
    for k, n in enumerate(((0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1))):
        p.face_n([o[k], o[(k + 1) % 4], c[(k + 1) % 4], c[k]], n)
    meshes.append(p)
    an = dict(size=(lx * MM, w * MM, t * MM), slot_w=SLOT_SR2 * MM,
              bars=dict(ladder=_bar((lb0 + lb1) / 2, yi, 6.4, lb1 - lb0 + 1.0, 7.6),
                        rear=_bar((x_rb + hx) / 2, yi, (zr(hx - 2.2) + zbi) / 2, _SR2["rb"], zr(hx - 2.2) - zbi)),
              slots={"in": _slot((x_fr + lb0) / 2, 6.0, lb0 - x_fr - 0.5, SLOT_SR2),
                     "out": _slot((lb1 + x_rb) / 2, 4.5, x_rb - lb1 - 0.5, SLOT_SR2)},
              mate=_pt(MATE_SR2, 0.0, t / 2), dir_strap=np.array([1.0, 0.0, 0.0]), dir_mate=np.array([-1.0, 0.0, 0.0]))
    return _geo("hw_sr2_female", meshes, mat), an


# ---- everything, for the previews and the checks --------------------------------------------------------------
BUDGET = dict(hw_ladderloc_1=420, hw_sr1_male_shoulder=480, hw_sr1_female_shoulder=480, hw_sr1_male_retention=480,
              hw_sr1_female_retention=480, hw_sr2_male=620, hw_sr2_female=620, hw_triglide_2=260, hw_loop_1=160)


def catalogue():
    """Every piece once: [(geo, anchors)]."""
    return [ladderloc_1(), sr1_male("shoulder"), sr1_female("shoulder"), sr1_male("retention"), sr1_female("retention"),
            sr2_male(), sr2_female(), triglide_2(), loop_1()]


def _open_edges(g):
    """Length (mm) of edge that is not shared by two faces, after cancelling edges that overlap on the same line:
    what is left is a real hole or a face left out (hidden ends of bars count)."""
    V = np.array(g.verts) / MM
    E = {}
    for f in g.faces:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            E[(a, b)] = E.get((a, b), 0) + 1
    lines = {}
    for (a, b), n in E.items():
        n -= E.get((b, a), 0)
        if n <= 0:
            continue
        d = V[b] - V[a]
        ln = np.linalg.norm(d)
        d = d / ln
        sg = 1.0
        for comp in d:
            if abs(comp) > 1e-6:
                sg = 1.0 if comp > 0 else -1.0
                break
        d = d * sg
        p0 = V[a] - d * (V[a] @ d)
        key = tuple(np.round(d, 3)) + tuple(np.round(p0, 2))
        lines.setdefault(key, []).append((V[a] @ d, V[b] @ d, sg * n))
    total = 0.0
    for segs in lines.values():
        ev = []
        for t0, t1, s in segs:
            lo, hi = min(t0, t1), max(t0, t1)
            ev += [(lo, s), (hi, -s)]
        ev.sort()
        cov, last = 0.0, None
        for tt, s in ev:
            if last is not None and abs(cov) > 1e-9:
                total += abs(cov) * (tt - last)
            cov += s
            last = tt
    return total


if __name__ == "__main__":
    import assemble
    import shape_preview as sp
    from PIL import Image

    out = Path("F:/ACM-Extended/_review/talon-b435/work/parts/hardware")
    out.mkdir(parents=True, exist_ok=True)
    cat = catalogue()
    for g, an in cat:
        lo, hi = g.bounds()
        print("%-26s %4d faces (budget %d)  open edge %.1f mm  size %s" % (
            g.name, len(g.faces), BUDGET[g.name], _open_edges(g), np.round((hi - lo) / MM, 1)))
        if len(g.faces) > BUDGET[g.name]:
            print("   OVER BUDGET")
    for b in assemble.check([g for g, _ in cat]):
        print("  CHECK:", b)
    tone = dict(plastic=(150, 150, 156), plastic_gloss=(175, 175, 182))
    by = {g.name: g for g, _ in cat}
    shows = [(n, [g]) for n, g in by.items()]
    shows += [("closed_sr1_shoulder", [by["hw_sr1_male_shoulder"], by["hw_sr1_female_shoulder"]]),
              ("closed_sr1_retention", [by["hw_sr1_male_retention"], by["hw_sr1_female_retention"]]),
              ("closed_sr2", [by["hw_sr2_male"], by["hw_sr2_female"]])]
    tiles = []
    from PIL import ImageDraw
    for name, geos in shows:
        V = np.vstack([np.array(g.verts) for g in geos])
        c = (V.min(0) + V.max(0)) / 2
        ext = V.max(0) - V.min(0)
        for tag, view in (("top", (0, 89.9)), ("q", (-38, 38)), ("low", (150, 22)), ("under", (20, -60))):
            half = 0.58 * (max(ext[0], ext[1]) if tag == "top" else float(np.linalg.norm(ext)))
            pic = sp.render(geos, view, str(out / ("%s_%s.png" % (name, tag))), size=700, aspect=1.0,
                            zoom=(c[0], c[1], c[2], half), tones=tone)
            if tag in ("top", "q"):
                tl = pic.resize((320, 320))
                ImageDraw.Draw(tl).text((6, 4), "%s  %s" % (name, tag), fill=(40, 40, 40))
                tiles.append(tl)
    cols = 6
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 320, rows * 320), (236, 236, 236))
    for k, tl in enumerate(tiles):
        sheet.paste(tl, ((k % cols) * 320, (k // cols) * 320))
    sheet.save(str(out / "contact_sheet.png"))
