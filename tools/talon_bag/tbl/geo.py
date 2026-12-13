"""Geometry for sewn gear, in plain numpy (no bpy): webbing and padded strips swept along a path, fabric sheets,
and the stitch lines that lie on them.

Units are metres. Faces are wound counter-clockwise seen from outside (Blender's rule). Every face corner has a uv
in METRES on its own island (u along the piece, v across it, never mirrored), so texture detail has its true size
and direction; the packer later moves whole islands into the atlas.

A piece knows where its surface is (Sweep.at, Sheet.at), so stitch lines are given in the piece's own terms
("a box-X from 20 to 55 mm along, 3 mm in from each edge") and follow it wherever it bends.
"""
import math

import numpy as np


def unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.where(n < 1e-12, 1.0, n)


def arclen(P):
    P = np.asarray(P, float)
    return np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]


def resample(P, step, *more):
    """A polyline at even spacing (about step), its ends kept; more: arrays given per point, carried along."""
    P = np.asarray(P, float)
    s = arclen(P)
    n = max(1, int(math.ceil(s[-1] / step)))
    t = np.linspace(0.0, s[-1], n + 1)
    out = [np.stack([np.interp(t, s, P[:, k]) for k in range(P.shape[1])], 1)]
    for a in more:
        a = np.asarray(a, float)
        out.append(np.stack([np.interp(t, s, a[:, k]) for k in range(a.shape[1])], 1))
    return out[0] if not more else out


def fillet(corners, radius, step=0.002):
    """A polyline through corner points with each inner corner rounded to radius (one value, or one per inner
    corner; a radius is cut down where the legs are too short)."""
    C = [np.asarray(c, float) for c in corners]
    if len(C) < 3:
        return resample(np.array(C), step)
    radii = [radius] * (len(C) - 2) if np.isscalar(radius) else list(radius)
    out = [C[0]]
    for k in range(1, len(C) - 1):
        a, b, c = C[k - 1], C[k], C[k + 1]
        u, v = unit(a - b), unit(c - b)
        ang = math.acos(float(np.clip(u @ v, -1.0, 1.0)))
        if ang > math.pi - 1e-4 or radii[k - 1] <= 0:
            out.append(b)
            continue
        r = radii[k - 1]
        d = r / math.tan(ang / 2)
        dmax = 0.49 * min(np.linalg.norm(a - b), np.linalg.norm(c - b))
        if d > dmax:
            d, r = dmax, dmax * math.tan(ang / 2)
        p0, p1 = b + u * d, b + v * d
        centre = b + unit(u + v) * (r / math.sin(ang / 2))
        e0, e1 = p0 - centre, p1 - centre
        turn = math.pi - ang
        n = max(2, int(math.ceil(r * turn / step)))
        axis = unit(np.cross(e0, e1))
        for i in range(n + 1):
            th = turn * i / n
            out.append(centre + e0 * math.cos(th) + np.cross(axis, e0) * math.sin(th))
    out.append(C[-1])
    P = np.array(out)
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-7]
    return resample(P[keep], step)


def catmull(points, step=0.004):
    """A smooth line through the points (centripetal-free Catmull-Rom), at about step."""
    Q = np.asarray(points, float)
    P = np.vstack([2 * Q[0] - Q[1], Q, 2 * Q[-1] - Q[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        n = max(2, int(np.linalg.norm(p2 - p1) / step))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(Q[-1])
    return resample(np.array(out), step)


def transport(P, n0):
    """Normals along a path by parallel transport from n0 (no twist of its own)."""
    P = np.asarray(P, float)
    T = tangents(P)
    N = np.zeros_like(P)
    n = unit(np.asarray(n0, float) - T[0] * (np.asarray(n0, float) @ T[0]))
    N[0] = n
    for i in range(1, len(P)):
        axis = np.cross(T[i - 1], T[i])
        s = np.linalg.norm(axis)
        if s > 1e-9:
            axis = axis / s
            ang = math.atan2(s, float(T[i - 1] @ T[i]))
            n = n * math.cos(ang) + np.cross(axis, n) * math.sin(ang) + axis * (axis @ n) * (1 - math.cos(ang))
        n = unit(n - T[i] * (n @ T[i]))
        N[i] = n
    return N


def tangents(P):
    P = np.asarray(P, float)
    d = np.zeros_like(P)
    d[1:-1] = P[2:] - P[:-2]
    d[0], d[-1] = P[1] - P[0], P[-1] - P[-2]
    return unit(d)


def thin(P, tol=0.00025, *more):
    """Drop the points a polyline does not need: every point left out lies within tol of the line through the
    points kept (straight runs get one segment, bends keep their points). more: per-point arrays carried along."""
    P = np.asarray(P, float)
    keep = np.zeros(len(P), bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(P) - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d = P[b] - P[a]
        L = np.linalg.norm(d)
        Q = P[a + 1:b] - P[a]
        if L < 1e-12:
            dist = np.linalg.norm(Q, axis=1)
        else:
            dist = np.linalg.norm(Q - np.outer(Q @ d / L, d / L), axis=1)
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[a + 1 + k] = True
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    out = [P[keep]] + [np.asarray(m, float)[keep] for m in more]
    return out[0] if not more else out


class Geo:
    """A mesh being put together: points, faces (point ids, counter-clockwise from outside), a uv per face corner
    (metres), a material name per face; and the stitch lines that lie on it."""

    def __init__(self, name):
        self.name = name
        self.verts, self.faces, self.uvs, self.mats = [], [], [], []
        self.stitches = []

    def v(self, p):
        self.verts.append(tuple(float(x) for x in p))
        return len(self.verts) - 1

    def vs(self, P):
        return [self.v(p) for p in P]

    def face(self, ids, uv, mat):
        if len(ids) not in (3, 4):
            raise ValueError("a face has 3 or 4 points")
        self.faces.append(tuple(int(i) for i in ids))
        self.uvs.append(tuple((float(a), float(b)) for a, b in uv))
        self.mats.append(mat)

    def stitch(self, pts, kind="run", **kw):
        """A stitch line on this piece: kind "run" (a row of stitches), "tack" (a bar tack: dense zigzag, its
        width in kw["width"]). kw: thread (a color name), spi (stitches per inch), width; uv: the piece's own uv
        (metres) at each point, when the maker knows it (the baker then puts the stitch on exactly that spot of the
        texture instead of on the nearest triangle, which wanders where a strap twists)."""
        pts = np.asarray(pts, float)
        if len(pts) >= 2:
            self.stitches.append(dict(host=self.name, pts=pts, kind=kind, **kw))

    def add(self, other):
        """Another Geo's faces and stitches into this one (its stitches then lie on this piece)."""
        b = len(self.verts)
        self.verts += other.verts
        self.faces += [tuple(i + b for i in f) for f in other.faces]
        self.uvs += other.uvs
        self.mats += other.mats
        for s in other.stitches:
            self.stitches.append(dict(s, host=self.name))
        return self

    def arrays(self):
        return (np.array(self.verts, float).reshape(-1, 3), self.faces, self.uvs, self.mats)

    def bounds(self):
        V = np.array(self.verts)
        return V.min(0), V.max(0)


def strip_section(width, thick):
    """A flat strap's section as four sides (under, right edge, top, left edge), counter-clockwise seen with the
    path coming toward you, across to the right and out upward."""
    h = width / 2
    return [dict(pts=[(-h, 0.0), (h, 0.0)], name="under"), dict(pts=[(h, 0.0), (h, thick)], name="edge_r"),
            dict(pts=[(h, thick), (-h, thick)], name="top"), dict(pts=[(-h, thick), (-h, 0.0)], name="edge_l")]


def pad_section(width, thick, n=10, flat=0.55, base=0.25):
    """A padded strap's section: flat under (against the body), a full rounded top; two sides, under and top."""
    h = width / 2
    top = []
    for k in range(n + 1):
        a = math.pi * k / n                              # from the right edge over the top to the left
        c, s = math.cos(a), math.sin(a)
        top.append((h * math.copysign(abs(c) ** flat, c), thick * (base + (1 - base) * abs(s) ** 0.5) if 0 < k < n
                    else thick * base))
    under = [(-h, 0.0), (h, 0.0)]
    return [dict(pts=under, name="under"), dict(pts=[(h, 0.0)] + top + [(-h, 0.0)], name="top")]


class Sweep:
    """A section swept along a path: webbing (strip_section), a padded wing (pad_section), binding tape, a handle.

    path: points (M, 3); normal: the out direction at each point (M, 3) or one vector, made square to the path;
    the piece stands on the path: a section point (w, n) is at path + across * w + out * n, where
    along x across = out. sides: the section as a closed run of sides, each dict(pts=[(w, n), ...], name=...),
    counter-clockwise seen with the path coming toward you. Each side is a uv island: u = length along the path,
    v = minus the length across the side (so no island is mirrored); a side named in small gets its island scaled
    down (faces nobody sees closely). scale/offset at a point: taper (M,) multiplies the section there.
    """

    def __init__(self, geo, path, normal, sides, mat, small=("under",), small_scale=0.35, caps=True, mats=None,
                 taper=None, twist=None, u0=0.0):
        self.geo = geo
        self.small, self.small_scale = tuple(small), small_scale
        P = np.asarray(path, float)
        N = np.asarray(normal, float)
        if N.ndim == 1:
            N = np.repeat(N[None], len(P), 0)
        T = tangents(P)
        N = unit(N - T * np.sum(N * T, 1, keepdims=True))
        if twist is not None:                           # twist (M,) in radians about the path
            c, s = np.cos(twist)[:, None], np.sin(twist)[:, None]
            N = N * c + np.cross(T, N) * s
        W = np.cross(N, T)                              # along x across = out
        self.P, self.T, self.N, self.W = P, T, N, W
        self.s = arclen(P) + u0
        self.sides = sides
        self.taper = np.ones(len(P)) if taper is None else np.asarray(taper, float)
        mats = mats or {}
        for side in sides:
            pts = np.asarray(side["pts"], float)
            ell = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            k = small_scale if side["name"] in small else 1.0
            rows = [geo.vs(self._ring(pts[j])) for j in range(len(pts))]
            m = mats.get(side["name"], mat)
            for j in range(len(pts) - 1):
                for i in range(len(P) - 1):
                    geo.face((rows[j][i], rows[j + 1][i], rows[j + 1][i + 1], rows[j][i + 1]),
                             ((self.s[i] * k, -ell[j] * k), (self.s[i] * k, -ell[j + 1] * k),
                              (self.s[i + 1] * k, -ell[j + 1] * k), (self.s[i + 1] * k, -ell[j] * k)), m)
        if caps:
            loop = np.array([p for side in sides for p in side["pts"][:-1]], float)
            c2 = loop.mean(0)
            for end, flip in ((0, False), (len(P) - 1, True)):
                ring = [geo.v(self._pt(end, w, n)) for w, n in loop]
                cc = geo.v(self._pt(end, c2[0], c2[1]))
                for j in range(len(loop)):
                    a, b = j, (j + 1) % len(loop)
                    ids = (cc, ring[b], ring[a]) if not flip else (cc, ring[a], ring[b])
                    q = (loop[b], loop[a]) if not flip else (loop[a], loop[b])
                    sg = -1.0 if not flip else 1.0
                    geo.face(ids, ((0.0, 0.0), (sg * (q[0][0] - c2[0]) * 0.5, (q[0][1] - c2[1]) * 0.5),
                                   (sg * (q[1][0] - c2[0]) * 0.5, (q[1][1] - c2[1]) * 0.5)), mat)

    def _pt(self, i, w, n):
        k = self.taper[i]
        return self.P[i] + self.W[i] * (w * k) + self.N[i] * (n * k)

    def _ring(self, wn):
        return self.P + self.W * (wn[0] * self.taper)[:, None] + self.N * (wn[1] * self.taper)[:, None]

    @property
    def length(self):
        return float(self.s[-1] - self.s[0])

    def frame(self, s):
        """Point on the path, along, across, out at length s (from the path's start)."""
        s = np.clip(np.asarray(s, float) + self.s[0], self.s[0], self.s[-1])
        f = lambda A: np.stack([np.interp(s, self.s, A[:, k]) for k in range(3)], -1)
        return f(self.P), unit(f(self.T)), unit(f(self.W)), unit(f(self.N))

    def top(self, w):
        """Height of the section's upper outline at across position w (for a strip: its thickness)."""
        best = 0.0
        for side in self.sides:
            pts = np.asarray(side["pts"], float)
            for a, b in zip(pts[:-1], pts[1:]):
                lo, hi = min(a[0], b[0]), max(a[0], b[0])
                if hi - lo < 1e-12:
                    if abs(w - a[0]) < 1e-9:
                        best = max(best, a[1], b[1])
                elif lo - 1e-9 <= w <= hi + 1e-9:
                    best = max(best, a[1] + (b[1] - a[1]) * (w - a[0]) / (b[0] - a[0]))
        return best

    def at(self, s, w, lift=0.0):
        """Points on the piece's upper surface: length s along (array or number), w across from the middle."""
        s = np.atleast_1d(np.asarray(s, float))
        w = np.broadcast_to(np.asarray(w, float), s.shape)
        p, t, a, n = self.frame(s)
        k = np.interp(np.clip(s + self.s[0], self.s[0], self.s[-1]), self.s, self.taper)
        h = np.array([self.top(x) for x in w])
        return p + a * (w * k)[:, None] + n * ((h + lift) * k)[:, None]

    def uv_at(self, s, w):
        """The uv (as the faces carry it) of the points at(s, w) gives; NaN where w is not on the upper outline."""
        s = np.atleast_1d(np.asarray(s, float))
        w = np.broadcast_to(np.asarray(w, float), s.shape)
        u = np.clip(s + self.s[0], self.s[0], self.s[-1])
        out = np.full((len(s), 2), np.nan)
        for i, x in enumerate(w):
            h = self.top(x)
            for side in self.sides:
                pts = np.asarray(side["pts"], float)
                ell = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
                k = self.small_scale if side["name"] in self.small else 1.0
                for j, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
                    lo, hi = min(a[0], b[0]), max(a[0], b[0])
                    if hi - lo < 1e-12 or not (lo - 1e-9 <= x <= hi + 1e-9):
                        continue
                    f = (x - a[0]) / (b[0] - a[0])
                    if abs(a[1] + (b[1] - a[1]) * f - h) < 1e-9:
                        out[i] = (u[i] * k, -(ell[j] + (ell[j + 1] - ell[j]) * f) * k)
        return out

    def _sew(self, s, w, kind, **kw):
        self.geo.stitch(self.at(s, w), kind, uv=self.uv_at(s, w), **kw)

    # ---- stitch lines on the upper surface --------------------------------------------------------------------
    def row(self, s0, s1, w, step=0.0015, **kw):
        n = max(2, int(abs(s1 - s0) / step) + 1)
        self._sew(np.linspace(s0, s1, n), w, "run", **kw)

    def line(self, s0, w0, s1, w1, step=0.0015, **kw):
        n = max(2, int(math.hypot(s1 - s0, w1 - w0) / step) + 1)
        self._sew(np.linspace(s0, s1, n), np.linspace(w0, w1, n), "run", **kw)

    def edge_rows(self, s0, s1, half, inset=0.0025, **kw):
        for w in (-half + inset, half - inset):
            self.row(s0, s1, w, **kw)

    def box_x(self, s0, s1, half, inset=0.003, cross=True, **kw):
        """A box stitch (and its cross) between s0 and s1, inset from the edges at +-half."""
        a, b = -half + inset, half - inset
        self.line(s0, a, s1, a, **kw)
        self.line(s1, a, s1, b, **kw)
        self.line(s1, b, s0, b, **kw)
        self.line(s0, b, s0, a, **kw)
        if cross:
            self.line(s0, a, s1, b, **kw)
            self.line(s0, b, s1, a, **kw)

    def tack(self, s, half, inset=0.0015, width=0.0025, **kw):
        """A bar tack across the piece at length s."""
        n = max(2, int(2 * (half - inset) / 0.001) + 1)
        self._sew(np.full(n, s), np.linspace(-half + inset, half - inset, n), "tack", width=width, **kw)


class Sheet:
    """A piece of fabric as a grid: f(u, v) -> points (..., 3) for u, v arrays in metres along the piece; uv = (u, v).
    The outside is the side that d f/du x d f/dv points to. thick > 0 gives it a back face (its island small unless
    back_small is False) and edges. wrap: the u direction closes on itself (a tube: no edge faces at the u ends)."""

    def __init__(self, geo, f, u, v, mat, thick=0.0, back_mat=None, back_small=True, small_scale=0.35, wrap=False,
                 edges=True, flip=False):
        self.geo, self.f, self.u, self.v, self.thick, self.flip = geo, f, np.asarray(u, float), np.asarray(v, float), thick, flip
        U, V = np.meshgrid(self.u, self.v, indexing="ij")
        G = np.asarray(f(U, V), float)
        Nn = self.normals(U, V)
        nu, nv = len(self.u), len(self.v)
        ids = np.array(geo.vs(G.reshape(-1, 3))).reshape(nu, nv)
        for i in range(nu - 1):
            for j in range(nv - 1):
                q = (ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1])
                uv = ((self.u[i], self.v[j]), (self.u[i + 1], self.v[j]), (self.u[i + 1], self.v[j + 1]), (self.u[i], self.v[j + 1]))
                if flip:
                    q, uv = q[::-1], tuple((-a, b) for a, b in uv[::-1])
                geo.face(q, uv, mat)
        if thick > 0:
            k = small_scale if back_small else 1.0
            B = G - Nn * thick
            bid = np.array(geo.vs(B.reshape(-1, 3))).reshape(nu, nv)
            bm = back_mat or mat
            for i in range(nu - 1):
                for j in range(nv - 1):
                    q = (bid[i, j], bid[i, j + 1], bid[i + 1, j + 1], bid[i + 1, j])
                    uv = ((-self.u[i] * k, self.v[j] * k), (-self.u[i] * k, self.v[j + 1] * k),
                          (-self.u[i + 1] * k, self.v[j + 1] * k), (-self.u[i + 1] * k, self.v[j] * k))
                    if flip:
                        q, uv = q[::-1], tuple((-a, b) for a, b in uv[::-1])
                    geo.face(q, uv, bm)
            if edges:
                runs = [([(i, 0) for i in range(nu)], False), ([(i, nv - 1) for i in range(nu)], True)]
                if not wrap:
                    runs += [([(0, j) for j in range(nv)], True), ([(nu - 1, j) for j in range(nv)], False)]
                for run, rev in runs:
                    top = [G[i, j] for i, j in run]
                    bot = [B[i, j] for i, j in run]
                    s = arclen(np.array(top))
                    ta, ba = geo.vs(top), geo.vs(bot)
                    for n in range(len(run) - 1):
                        q = (ta[n], ba[n], ba[n + 1], ta[n + 1])
                        uv = ((s[n], 0.0), (s[n], -thick), (s[n + 1], -thick), (s[n + 1], 0.0))
                        if rev != flip:
                            q, uv = q[::-1], tuple((-a, b) for a, b in uv[::-1])
                        geo.face(q, uv, mat)

    def normals(self, U, V, e=2e-4):
        d_u = np.asarray(self.f(U + e, V), float) - np.asarray(self.f(U - e, V), float)
        d_v = np.asarray(self.f(U, V + e), float) - np.asarray(self.f(U, V - e), float)
        n = unit(np.cross(d_u, d_v))
        return -n if self.flip else n

    def at(self, u, v, lift=0.0):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        p = np.asarray(self.f(u, v), float)
        return p + self.normals(u, v) * lift if lift else p

    def line(self, u0, v0, u1, v1, step=0.0015, **kw):
        n = max(2, int(math.hypot(u1 - u0, v1 - v0) / step) + 1)
        self.geo.stitch(self.at(np.linspace(u0, u1, n), np.linspace(v0, v1, n)), "run", **kw)

    def box(self, u0, v0, u1, v1, cross=False, **kw):
        self.line(u0, v0, u1, v0, **kw)
        self.line(u1, v0, u1, v1, **kw)
        self.line(u1, v1, u0, v1, **kw)
        self.line(u0, v1, u0, v0, **kw)
        if cross:
            self.line(u0, v0, u1, v1, **kw)
            self.line(u0, v1, u1, v0, **kw)

    def tack(self, u0, v0, u1, v1, width=0.0025, **kw):
        n = max(2, int(math.hypot(u1 - u0, v1 - v0) / 0.001) + 1)
        self.geo.stitch(self.at(np.linspace(u0, u1, n), np.linspace(v0, v1, n)), "tack", width=width, **kw)


def face_normals(geo):
    V, F, _, _ = geo.arrays()
    out = np.zeros((len(F), 3))
    for k, f in enumerate(F):
        q = V[list(f)]
        c = np.cross(q[1] - q[0], q[2] - q[0])
        if len(f) == 4:
            c = c + np.cross(q[2] - q[0], q[3] - q[0])
        out[k] = c
    return out


def uv_area_signs(geo):
    """Sign of each face's area in uv: all must be positive (no mirrored islands)."""
    out = []
    for uv in geo.uvs:
        a = 0.0
        for k in range(len(uv)):
            (x0, y0), (x1, y1) = uv[k], uv[(k + 1) % len(uv)]
            a += x0 * y1 - x1 * y0
        out.append(a)
    return np.array(out)
