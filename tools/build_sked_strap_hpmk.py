#!/usr/bin/env python3
"""The SKED's straps over a casualty in the HPMK, laid on the bag: addons/acme_sked/sked_strap_*_hpmk.p3d.

The user, 2026-11-28, of a casualty in the HPMK strapped in a SKED: "fix all the straps so they look natural and
not stretched". The models before this were the SKED's own straps with every point moved up or down
(tools/build_sked_strap_arcs.py, main("hpmk") and harness("hpmk")): a vertical move lengthens a band wherever
the new line is steeper than the modelled arch (its weave smeared along it), it leaves the long faces of the
model bridging the bag (faceted), it moved every loose piece of the selection on its own (the buckles of the
straps of the foot cover and of the shins hung in the air), and the bag they were laid on was the one before
B397 made it less tented, so they stood up to 3 cm off it (the strap over the feet up to 22 cm: it was left
where the SKED's own was).

Here each strap is laid again, as a strap is:
  - the bag's outer surface is the fitted shell as it lies on the casualty in the SKED (tools/fit_hpmk_worn.py
    leaves it as tools/assets/hpmk_worn_sked_preview.obj, in the scan's axes; here in the SKED model's axes);
    its height over a grid of 5 mm under each strap is baked into tools/assets/sked_hpmk_strap_profiles.json,
    with the straps' own lines, for addons/acm_extended/tools/test_b410_sked_straps_on_hpmk.py;
  - every band of webbing is made again along the bag's cross-section under it (three lines across its width,
    each its own height), CLEAR off the cloth along the surface's normal, in segments of STEP. Each segment
    keeps the length its weave has in the SKED's model (the picture is laid on by length, at the model's own
    scale): what the band needs more or less over the bag is where its tail ends, not a stretch. Each end
    leaves the bag pulled tight, for its fixing on the shell or (a fixing the bag lies over) for the floor
    under the bag's edge; a strap's free end past its buckle lies on the strap;
  - a band that crosses another lies on it (the chest harness: the two straps from the shoulders and the one
    across the chest);
  - buckles and the short pieces of webbing at them keep their shape and go with their strap: at the same
    length along it from its middle, turned with it. A piece of the selection that is not on a strap laid here
    stays where the SKED has it (fn_strapArcs.sqf hides the SKED's own selection for the model).
A casualty who is not in the HPMK keeps the straps of build_sked_strap_arcs.py (the _bare models and the SKED's
own), which this does not touch.

Axes as in the model file: x across (his left +), y up, z along (the head at +z).

  python tools/build_sked_strap_hpmk.py            (bake the profiles, write the five models, report)
  python tools/build_sked_strap_hpmk.py --report   (only report; write nothing)
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_talon_strap_arcs as talon  # noqa: E402  (read_lod0, write)
from build_litter_poses import sked_rise_at
import litter_body  # noqa: E402

ROOT = HERE.parent / "addons/acme_sked"
SOURCE = ROOT / "sked_wrapped.p3d"
ASSETS = HERE / "assets"
BAGS = {"closed": ASSETS / "hpmk_worn_sked_preview.obj", "open": ASSETS / "hpmk_worn_open_sked_preview.obj"}
PROFILES = ASSETS / "sked_hpmk_strap_profiles.json"
# where the casualty's pelvis is along the SKED, and how high he lies in it (measured in game; the same numbers
# as build_sked_strap_arcs.py): the scan's "along" is the SKED's z + THERE, its "up" the SKED's y - FLOOR
PELVIS, FLOOR = 0.056, 0.003
THERE = litter_body.TALON_PELVIS - PELVIS
CELL = 0.005          # the grid the bag's height is taken on
CLEAR = 0.004         # how far the webbing's underside stays off the cloth (along its normal)
STEP = 0.012          # the length of a segment of webbing (the SKED's model has 1.2 cm)
SAMPLE = 0.0025       # how finely the bag is followed along a strap
# the models: (file, the SKED's selection it is made from, which bag it lies on). acmeStrapArcHpmk[] and
# acmeStrapArcHpmkOpen[] of the SKED's class (the opened bag: the same models for pelvis, knee and feet; the
# straps over belly and chest are undone there).
MODELS = [("sked_strap_pelvis_hpmk.p3d", "strap_pelvis"), ("sked_strap_belly_hpmk.p3d", "strap_belly"),
          ("sked_strap_chest_hpmk.p3d", "strap_chest"), ("sked_strap_knee_hpmk.p3d", "strap_knee"),
          ("sked_strap_feet_hpmk.p3d", "strap_feet")]
BAND = 0.25           # a piece of webbing at least this long is a band of its own
REACH = 0.012         # a bag that reaches to within this of a strap's fixing has the strap go down its side
HARD_GAP = 0.0025     # the least a buckle's underside is over the cloth
BIG = 60              # faces: a piece of hardware this big is a part of a buckle that turns on its own
BEND = 0.012          # a segment whose chord is shorter than its webbing by more than this is cut in two
TILT_FROM, TILT_TO = 1.2, 2.4   # the bag's slope along a strap where its tilt across fades out (its sides)
MIN_GAP = 0.0025      # the least the webbing's underside is over what is under it (up)
TAIL_CLEAR = 0.0012   # how far a strap's free end is over the strap it lies on
SMOOTH = 0.0075       # over how much along (each way) the bag is followed smoothed: a strap bridges a crease no wider
# Straps of the SKED that are in no strap's selection of their own and are laid in the model of another, with
# the part of them that is: the long strap where it crosses his shins (along his sides it lies on the shell's
# floor by its wall, under the bag's edge, and is taken out with the rest of it), and the two straps of the foot
# cover (tools/build_sked_strap_hide.py names them; the SKED hides them over a casualty in the HPMK).
EXTRA = {"strap_feet": (("strap_u", lambda p: p[2] <= -0.615), ("strap_footcover", lambda p: True))}
SHIFT = {"strap_feet": 0.05}   # the strap over the feet: over the ankles, not the insteps (45 to 60 degrees there)
SETTLE = 0.0065       # webbing lying on the bag further off it than this (along its normal) is let down
CURL = 0.0015         # how far a line across the band may be off the straight line across it
MAX_TILT = math.radians(35)   # webbing tilted across further than this would stand on its edge
ROWS = 5             # lines across a band, each laid at its own height
UNDER = 0.03         # webbing lower than this lies on the SKED's floor, under the casualty and the bag


def chest_sweep(x):
    # Lead the chest band headward as it leaves each fixed side eye.
    # The head sling then has its own straight run past the outside of the arm.
    t = np.clip((.272 - np.abs(x)) / .041, 0., 1.)
    return .050 * t * t * (3. - 2. * t)


def read_obj(path):
    v, tris = [], []
    for line in open(path):
        t = line.split()
        if not t:
            continue
        if t[0] == "v":
            x, along, up = (float(a) for a in t[1:4])
            station = along - THERE
            v.append((x, up + FLOOR + sked_rise_at(station), station))
        elif t[0] == "f":
            f = [int(a) - 1 for a in t[1:]]
            for k in range(1, len(f) - 1):
                tris.append((f[0], f[k], f[k + 1]))
    return np.array(v), np.array(tris)


class Grid:
    """Heights over a grid in x and z (the highest face over each node; NaN where there is none)."""

    def __init__(self, x0, z0, nx, nz, top=None):
        self.x0, self.z0, self.nx, self.nz = x0, z0, nx, nz
        self.top = np.full((nx, nz), np.nan) if top is None else top

    @classmethod
    def of_mesh(cls, V, tris, x0, x1, z0, z1):
        g = cls(x0, z0, int(round((x1 - x0) / CELL)) + 1, int(round((z1 - z0) / CELL)) + 1)
        A, B, Cc = V[tris[:, 0]], V[tris[:, 1]], V[tris[:, 2]]
        lo = np.minimum(np.minimum(A, B), Cc)
        hi = np.maximum(np.maximum(A, B), Cc)
        keep = (hi[:, 0] >= x0) & (lo[:, 0] <= x1) & (hi[:, 2] >= z0) & (lo[:, 2] <= z1)
        top = np.full((g.nx, g.nz), -9.0)
        for a, b, c, l, h in zip(A[keep], B[keep], Cc[keep], lo[keep], hi[keep]):
            d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-12:
                continue
            i0, i1 = max(0, int(math.ceil((l[0] - x0) / CELL))), min(g.nx - 1, int(math.floor((h[0] - x0) / CELL)))
            j0, j1 = max(0, int(math.ceil((l[2] - z0) / CELL))), min(g.nz - 1, int(math.floor((h[2] - z0) / CELL)))
            if i1 < i0 or j1 < j0:
                continue
            px, pz = np.meshgrid(x0 + CELL * np.arange(i0, i1 + 1), z0 + CELL * np.arange(j0, j1 + 1), indexing="ij")
            s = ((px - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (pz - a[2])) / d
            t = ((b[0] - a[0]) * (pz - a[2]) - (px - a[0]) * (b[2] - a[2])) / d
            inside = (s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6)
            y = a[1] + s * (b[1] - a[1]) + t * (c[1] - a[1])
            sub = top[i0:i1 + 1, j0:j1 + 1]
            np.maximum(sub, np.where(inside, y, -9.0), out=sub)
        g.top = np.where(top < -8, np.nan, top)
        return g

    def at(self, x, z):
        """The height at (x, z): between four nodes linearly; at the bag's edge the highest node there is."""
        fx, fz = (x - self.x0) / CELL, (z - self.z0) / CELL
        i, j = int(math.floor(fx)), int(math.floor(fz))
        if i < 0 or j < 0 or i + 1 >= self.nx or j + 1 >= self.nz:
            return None
        q = self.top[i:i + 2, j:j + 2]
        if np.isnan(q).any():
            return None if np.isnan(q).all() else float(np.nanmax(q))
        u, w = fx - i, fz - j
        return float(q[0, 0] * (1 - u) * (1 - w) + q[1, 0] * u * (1 - w) + q[0, 1] * (1 - u) * w + q[1, 1] * u * w)


class Laid:
    """The tops of what has been laid already (straps and their buckles), on 5 mm cells."""

    def __init__(self):
        self.cells = {}

    def add(self, p):
        k = (int(math.floor(p[0] / CELL)), int(math.floor(p[2] / CELL)))
        if p[1] > self.cells.get(k, -9):
            self.cells[k] = p[1]

    def add_face(self, ps):
        ps = np.array(ps)
        for wa in np.linspace(0, 1, 9):
            for wb in np.linspace(0, 1, 9):
                if len(ps) == 4:
                    self.add((ps[0] * (1 - wa) + ps[1] * wa) * (1 - wb) + (ps[3] * (1 - wa) + ps[2] * wa) * wb)
                elif wa + wb <= 1:
                    self.add(ps[0] * (1 - wa - wb) + ps[1] * wa + ps[2] * wb)

    def at(self, x, z):
        # (the cell and the four next to it: a strap crossing another rises over it close to its edge)
        i, j = int(math.floor(x / CELL)), int(math.floor(z / CELL))
        h = max((self.cells.get((i + a, j + b), -9) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))))
        return None if h < -8 else h

    def at_cell(self, x, z):
        return self.cells.get((int(math.floor(x / CELL)), int(math.floor(z / CELL))))


def components(faces):
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for vs, *_ in faces:
        for v in vs[1:]:
            parent[find(v[0])] = find(vs[0][0])
    out = {}
    for f in faces:
        out.setdefault(find(f[0][0][0]), []).append(f)
    return list(out.values())


def geometric(ps):
    ps = np.array(ps)
    n = np.zeros(3)
    for k in range(1, len(ps) - 1):
        n += np.cross(ps[k] - ps[0], ps[k + 1] - ps[0])
    return n


class Curve:
    """A line in a strap's own plane: (a along it in plan, y up), with its length from an anchor."""

    def __init__(self, a, y, anchor):
        self.a, self.y = np.asarray(a, float), np.asarray(y, float)
        seg = np.hypot(np.diff(self.a), np.diff(self.y))
        s = np.concatenate([[0.0], np.cumsum(seg)])
        self.s = s - np.interp(anchor, self.a, s) if np.all(np.diff(self.a) > 0) else s - s[np.argmin(abs(self.a - anchor))]

    def point(self, s):
        return np.interp(s, self.s, self.a), np.interp(s, self.s, self.y)

    def angle(self, s, h=0.006):
        a0, y0 = self.point(s - h)
        a1, y1 = self.point(s + h)
        return math.atan2(y1 - y0, a1 - a0)

    def s_at(self, a):
        """The length at a place along (the curve's a must rise there)."""
        return float(np.interp(a, self.a, self.s))


class Band:
    """One band of webbing of the SKED's model: its line in plan, width, thickness, picture and underside."""

    def __init__(self, faces, pts, nrm):
        self.faces = faces
        ids = sorted({v[0] for f in faces for v in f[0]})
        P = np.array([pts[i][:3] for i in ids])
        self.pflags = pts[ids[0]][3]
        xz = P[:, [0, 2]] - P[:, [0, 2]].mean(0)
        w, vec = np.linalg.eigh(xz.T @ xz)
        d = vec[:, -1]
        if d[0] < 0 or (abs(d[0]) < 1e-6 and d[1] < 0):
            d = -d
        self.d = d                                   # along, in plan (x, z)
        self.e = np.array([-d[1], d[0]])             # across, in plan
        # (the middle of a band need not be straight in plan: across is measured from its middle line)
        # and its width is what it is across at each place (over every 2 cm along: the middle of the edges)
        self.bend = np.zeros(3)
        a, b = self.plan(P[:, 0], P[:, 2])
        mids, spans = [], []
        for q in np.unique(np.round(a / 0.02)):
            sel = np.round(a / 0.02) == q
            if sel.sum() >= 4:
                mids.append((a[sel].mean(), 0.5 * (b[sel].min() + b[sel].max())))
                spans.append(np.ptp(b[sel]))
        mids = np.array(mids)
        self.bend = np.polyfit(mids[:, 0], mids[:, 1], 2)
        a, b = self.plan(P[:, 0], P[:, 2])
        self.width = float(np.median(spans))
        self.b_lo, self.b_hi = -0.5 * self.width, 0.5 * self.width
        self.a_lo, self.a_hi = a.min(), a.max()
        # thickness: each point of the band has its partner on the other face of the webbing
        pair = []
        for k in range(len(P)):
            dd = np.linalg.norm(P - P[k], axis=1)
            dd[k] = 9
            close = (abs(b - b[k]) < 0.0007) & (dd > 0.0008) & (dd < 0.004)
            if close.any():
                pair.append((k, int(np.argmin(np.where(close, dd, 9)))))
        self.thick = float(np.median([np.linalg.norm(P[i] - P[j]) for i, j in pair])) if pair else 0.0018
        bottom = {i if P[i, 1] < P[j, 1] else j for i, j in pair}
        # the underside as modelled: the upper of what is under at each place along (the loops at the ends,
        # where it goes through the shell, are under the arch)
        bins = {}
        for k in bottom:
            q = int(round(a[k] / 0.006))
            bins[q] = max(bins.get(q, -9), P[k, 1])
        qs = sorted(bins)
        self.under = (np.array(qs) * 0.006, np.array([bins[q] for q in qs]))
        # the picture: u across the width, v along it
        rows = []
        idx = {i: k for k, i in enumerate(ids)}
        for vs, flags, tex, mat in faces:
            for pid, nid, u, v in vs:
                k = idx[pid]
                rows.append((a[k], b[k], P[k, 1], u, v))
        R = np.array(rows)
        coef = np.linalg.lstsq(np.c_[np.ones(len(R)), R[:, 1]], R[:, 3], rcond=None)[0]
        self.u_lo, self.u_hi = coef[0] + coef[1] * self.b_lo, coef[0] + coef[1] * self.b_hi
        self.u_lo, self.u_hi = (min(max(self.u_lo, 0.0), 1.0), min(max(self.u_hi, 0.0), 1.0))
        # v per metre along the webbing, and which way: from the faces' edges that run along it
        rate, sign = [], []
        for vs, flags, tex, mat in faces:
            for j in range(len(vs)):
                p, q = vs[j], vs[(j + 1) % len(vs)]
                kp, kq = idx[p[0]], idx[q[0]]
                if abs(b[kp] - b[kq]) > 0.001:
                    continue
                ln = np.linalg.norm(P[kp] - P[kq])
                if 0.004 < ln < 0.03 and abs(q[3] - p[3]) > 1e-4:
                    rate.append(abs(q[3] - p[3]) / ln)
                    sign.append(np.sign((q[3] - p[3]) * (a[kq] - a[kp])))
        self.dens = float(np.median(rate))
        self.vsign = 1.0 if np.mean(sign) >= 0 else -1.0
        # the weave's place at the middle of the band
        mid = 0.5 * (self.a_lo + self.a_hi)
        near = np.argmin(abs(R[:, 0] - mid) + 10 * (R[:, 4] < -50))
        self.anchor = mid
        self.top = Laid()
        self.quads = []
        self.shift = 0.0
        self.chest_band = False
        self.v_anchor = float(R[near, 4] - self.vsign * self.dens * 0.0)
        kinds = [(f[1], f[2], f[3]) for f in faces]
        self.flags, self.tex, self.mat = max(set(kinds), key=kinds.count)
        # which way round a face is drawn, and which way its normal is stored (taken from the model)
        up_faces = []
        for vs, flags, tex, mat in faces:
            g = geometric([pts[v[0]][:3] for v in vs])
            if np.linalg.norm(g) > 1e-9 and abs(g[1]) / np.linalg.norm(g) > 0.9 and all(idx[v[0]] not in bottom for v in vs):
                up_faces.append((g, vs))
        g, vs = max(up_faces, key=lambda gv: np.mean([pts[v[0]][1] for v in gv[1]]))
        self.wind = 1.0 if g[1] > 0 else -1.0
        self.nsign = 1.0 if np.dot(nrm[vs[0][1]], [0, 1, 0]) > 0 else -1.0

    def plan(self, x, z):
        a = x * self.d[0] + z * self.d[1]
        return a, x * self.e[0] + z * self.e[1] - np.polyval(self.bend, a)

    def world(self, a, b, y, moved=True):
        """moved: where the band is laid (moved across by `shift` from where the SKED's model has it)."""
        b = b + np.polyval(self.bend, a) + (self.shift if moved else 0.0)
        x = a * self.d[0] + b * self.e[0]
        z = a * self.d[1] + b * self.e[1]
        return (x, y, z + (chest_sweep(x) if moved and self.chest_band else 0.))

    def plan_vec(self, x, z):
        return x * self.d[0] + z * self.d[1], x * self.e[0] + z * self.e[1]

    def world_vec(self, a, b, y):
        return (a * self.d[0] + b * self.e[0], y, a * self.d[1] + b * self.e[1])

    def old_curve(self):
        # (smoothed a little: the underside is taken from the model's points, 6 mm apart)
        a, y = self.under
        return Curve(a, smooth_mean(np.asarray(y), 1), self.anchor)


def frame_axes(band, th, phi):
    """Across and normal of a strap at stations of it (th: its angle up along, phi: its tilt across)."""
    th, phi = np.atleast_1d(th), np.atleast_1d(phi)
    e0 = np.array(band.world_vec(0.0, 1.0, 0.0))
    n0 = np.array([band.world_vec(-math.sin(t), 0.0, math.cos(t)) for t in th])
    E = e0[None, :] * np.cos(phi)[:, None] + n0 * np.sin(phi)[:, None]
    N = n0 * np.cos(phi)[:, None] - e0[None, :] * np.sin(phi)[:, None]
    return E, N


def frame(band, curve, s, frames=None, chord=None, across=None, old=False):
    """Where a strap's underside is in its middle at a length along it, and its axes there (along, normal,
    across: the columns). chord: (from, to) lengths along: the axes are those of the line between them (a
    buckle is straight: it lies on the strap from one of its ends to the other)."""
    a, y = curve.point(s)
    if chord is None:
        th = curve.angle(s)
    else:
        a0, y0 = curve.point(chord[0])
        a1, y1 = curve.point(chord[1])
        th = math.atan2(y1 - y0, a1 - a0)
    phi = 0.0 if frames is None else float(np.interp(s, frames[0], frames[2]))
    E, N = frame_axes(band, th, phi)
    T = np.array(band.world_vec(math.cos(th), 0.0, math.sin(th)))
    if across is not None:
        # (a fixed across: only turned to stay square to the line)
        e = across - np.dot(across, T) * T
        e = e / np.linalg.norm(e)
        n = np.cross(e, T)
        n = n if n[1] >= 0 else -n
        return np.array(band.world(a, 0.0, y, not old)), np.c_[T, n, e]
    return np.array(band.world(a, 0.0, y, not old)), np.c_[T, N[0], E[0]]


def offset(curve, h):
    """The line h over a strap's line (along its normal), with the same lengths along it at the same places."""
    th = np.array([curve.angle(q) for q in curve.s])
    oa, oy = curve.a - h * np.sin(th), curve.y + h * np.cos(th)
    keep = [0]
    for i in range(1, len(oa)):
        if oa[i] > oa[keep[-1]] + 1e-6:
            keep.append(i)
    out = Curve(oa[keep], oy[keep], 0.0)
    # (its lengths counted from the same place as the strap's own)
    out.s = out.s - out.s[int(np.argmin(abs(curve.s[keep])))]
    return out


def top_over(quads, q):
    """The height of a band's top right over a place (in plan), or None where it is not over it."""
    for quad in quads:
        if not (quad[:, 0].min() <= q[0] <= quad[:, 0].max() and quad[:, 2].min() <= q[2] <= quad[:, 2].max()):
            continue
        for a, b, c in ((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])):
            d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-12:
                continue
            u = ((q[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (q[2] - a[2])) / d
            v = ((b[0] - a[0]) * (q[2] - a[2]) - (q[0] - a[0]) * (b[2] - a[2])) / d
            if u >= 0 and v >= 0 and u + v <= 1:
                return a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
    return None


def smooth_max(h, r):
    return np.array([h[max(0, i - r):i + r + 1].max() for i in range(len(h))])


def smooth_mean(h, r):
    return np.array([h[max(0, i - r):i + r + 1].mean() for i in range(len(h))])


def lay(band, base, bag, report, free=None, clear=CLEAR):
    """The band laid on what is under it. Its middle line follows the bag's cross-section under the band (the
    highest of it across the band's width, once the band is tilted across as the bag slopes under it), CLEAR
    off it along the surface's normal; each end leaves the bag pulled tight, for the shell or for the floor
    under the bag's edge. Returns the lines across (ROWS of them, edge to edge) as [row][station] points, their
    lengths along, and the middle line."""
    rows_b = np.linspace(band.b_lo, band.b_hi, ROWS)
    across = np.linspace(band.b_lo, band.b_hi, 2 * ROWS - 1)
    lo, hi = (band.a_lo, band.a_hi) if free is None else free
    A = np.arange(lo - 0.08, hi + 0.08, SAMPLE)
    Hs = np.full((len(A), len(across)), np.nan)
    Hb = np.full((len(A), len(across)), np.nan)
    for i, a in enumerate(A):
        for j, b in enumerate(across):
            x, _, z = band.world(a, b, 0)
            h = base(x, z)
            if h is not None:
                Hs[i, j] = h
            h = bag.at(x, z)
            if h is not None:
                Hb[i, j] = h
    has = ~np.isnan(Hs).all(1)
    full = ~np.isnan(Hb).any(1)
    # the tilt across: the bag's slope across the band (not a strap it crosses), where the bag is under all of
    # it and not steep along
    tilt = np.zeros(len(A))
    for i in np.where(full)[0]:
        tilt[i] = np.polyfit(across, Hb[i], 1)[0]
    top = np.where(has, np.nanmax(np.where(np.isnan(Hs), -9, Hs), 1), FLOOR)
    along_slope = np.abs(np.gradient(smooth_mean(top, 4), A))
    tilt *= np.clip((TILT_TO - along_slope) / (TILT_TO - TILT_FROM), 0, 1) * full
    tilt = np.clip(smooth_mean(tilt, int(round(0.015 / SAMPLE))), -math.tan(MAX_TILT), math.tan(MAX_TILT))
    # the middle's height that the tilted band needs to clear all of the bag under it
    need = np.where(has, np.nanmax(np.where(np.isnan(Hs), -9, Hs - tilt[:, None] * across[None, :]), 1), FLOOR)
    # followed closely, not kinked at every crease: the most within 2.5 mm, then the mean over 2 SMOOTH, and
    # where that is still under the cloth, raised by what is missing
    mean = smooth_mean(smooth_max(need, 1), int(round(SMOOTH / SAMPLE)))
    mean = np.maximum(mean, need)
    slope = np.gradient(mean, A)
    nrm = 1 / np.sqrt(1 + slope ** 2)
    qa, qy = A - clear * slope * nrm, mean + clear * nrm
    # (an offset line can fold back on itself in a hollow narrower than its offset: keep it going forward)
    keep = [0]
    for i in range(1, len(qa)):
        if qa[i] > qa[keep[-1]] + 1e-5:
            keep.append(i)
    qa, qy = qa[keep], qy[keep]
    # Each end: where the SKED's own strap is fixed (the end of its arch, at the shell). Is that clear of the
    # bag, the strap leaves the cloth where it would on its way there pulled tight (the place on the bag seen
    # highest from the fixing, where it touches the bag and nowhere between) and runs straight to it; does the
    # bag reach over it (a strap that goes on under the casualty, or a fixing the bag lies against), it goes the
    # same way down the bag's side to the floor just outside its edge, and on under it.
    path_a, path_y = list(qa), list(qy)
    ends, on = [], [-9.0, 9.0]
    if free is not None:
        # (the free end of a strap, past its buckle: it lies on the strap from where to where it is put)
        inside = (qa >= free[0]) & (qa <= free[1])
        path_a = [free[0]] + list(qa[inside]) + [free[1]]
        path_y = [np.interp(free[0], qa, qy)] + list(qy[inside]) + [np.interp(free[1], qa, qy)]
        ends = ["lying on its strap", "lying on its strap"]
    for way in ((-1, 1) if free is None else ()):
        ua, uy = band.under
        fa, fy = (ua[0], uy[0]) if way < 0 else (ua[-1], uy[-1])
        over = [bag.at(*band.world(q, 0.0, 0)[0::2]) for q in np.linspace(fa - way * REACH, fa, 5)]
        under_bag = any(h is not None and fy < h + 0.03 for h in over)
        if under_bag:
            # (the bag's edge: going outward, where there is no bag under the strap for 2 cm; a crease the grid
            # falls through is not its edge)
            order = np.where((A - band.anchor) * way > 0)[0]
            order = order if way > 0 else order[::-1]
            gone = [i for n, i in enumerate(order) if not has[order[n:n + 8]].any()]
            fa, fy = (A[gone[0]] if gone else fa), FLOOR + 0.002
        pa, py = np.array(path_a), np.array(path_y)
        side = (pa - band.anchor) * way > 0
        between = side & ((fa - pa) * way > 0.002)
        m = np.where(between, (py - fy) / np.maximum(abs(fa - pa), 1e-6), -9e9)
        t = int(np.argmax(m))
        on[(way + 1) // 2] = pa[t]
        ta, ty = pa[t], py[t]
        keep_i = np.arange(len(pa)) <= t if way > 0 else np.arange(len(pa)) >= t
        pa, py = pa[keep_i], py[keep_i]
        span = math.hypot(fa - ta, fy - ty)
        n = max(1, int(math.ceil(span / SAMPLE)))
        fill_a, fill_y = np.linspace(ta, fa, n + 1)[1:], np.linspace(ty, fy, n + 1)[1:]
        if way > 0:
            path_a, path_y = list(pa) + list(fill_a), list(py) + list(fill_y)
        else:
            path_a, path_y = list(fill_a[::-1]) + list(pa), list(fill_y[::-1]) + list(py)
        ends.append(("down the bag's side and under its edge (%.1f cm from where it leaves the top)" if under_bag else
                     "to its fixing on the shell, %.1f cm from where it leaves the bag") % (span * 100))
    middle = Curve(path_a, path_y, band.anchor)
    # stations along the middle every STEP or less: where it turns sharply (over the bag's edge) the segments
    # there are cut shorter, so that each is as long as the webbing it stands for
    n_seg = int(math.ceil((middle.s[-1] - middle.s[0]) / STEP))
    ss = list(np.linspace(middle.s[0], middle.s[-1], n_seg + 1))
    for _ in range(8):
        more = [0.5 * (s0 + s1) for s0, s1 in zip(ss[:-1], ss[1:])
                if np.hypot(*(np.array(middle.point(s1)) - np.array(middle.point(s0)))) < (1 - BEND) * (s1 - s0)]
        if not more:
            break
        ss = sorted(ss + more)
    # (and where the band twists, its edges are longer than its middle: those segments are cut too)
    for _ in range(6):
        ss = np.array(sorted(ss))
        pa_, py_ = middle.point(ss)
        phi = np.arctan(np.interp(pa_, A, tilt) * ((pa_ >= on[0]) & (pa_ <= on[1])))
        th = np.array([middle.angle(q) for q in ss])
        centre = np.array([band.world(a, 0.0, y) for a, y in zip(pa_, py_)])
        E, N = frame_axes(band, th, phi)
        under = np.array([centre + b * E for b in rows_b])
        seg = np.linalg.norm(np.diff(under, axis=1), axis=2).max(0)
        long_ = np.where(seg > STEP * 1.05)[0]
        if not len(long_):
            break
        ss = list(ss) + [0.5 * (ss[k] + ss[k + 1]) for k in long_]
    band.frames = (ss, th, phi)
    # Settled on what is under it: nothing of it in it, at its corners nor inside its faces (a station where
    # something is, is moved off it along the strap's normal, its neighbours a little with it), and where it
    # lies on the bag, nowhere more than SETTLE off it (a station that is, is let down onto it: the smoothed
    # line bridges a crease the cloth has under a strap pulled over it)
    lying = (pa_ >= on[0]) & (pa_ <= on[1])

    def gap_at(pt):
        h = base(pt[0], pt[2])
        if h is None:
            return None
        # (along its normal: on a slope that is less than straight up)
        hs = [bag.at(pt[0] + dx, pt[2] + dz) for dx, dz in ((0.005, 0), (-0.005, 0), (0, 0.005), (0, -0.005))]
        sl = 0.0 if None in hs else min(math.hypot(hs[0] - hs[1], hs[2] - hs[3]) / 0.01, 2.0)
        return (pt[1] - h) / math.sqrt(1 + sl * sl)

    def gaps(r, k):
        """The least and the most gap along the normal round point k of line r (it and half way to the next
        points along and across)."""
        out = []
        for dr in (-1, 0, 1):
            for dk in (-1, 0, 1):
                rr, kk = r + dr, k + dk
                if 0 <= rr < ROWS and 0 <= kk < len(ss):
                    g = gap_at(0.5 * (under[r, k] + under[rr, kk]))
                    if g is not None:
                        out.append(g)
        return (min(out), max(out)) if out else (None, None)

    # (each line on its own: the webbing gives a little across its width, as it does over a hollow)
    for _ in range(16):
        move = np.zeros((ROWS, len(ss)))
        for r in range(ROWS):
            for k in range(len(ss)):
                lo_g, hi_g = gaps(r, k)
                if lo_g is None:
                    continue
                if lo_g < MIN_GAP:
                    move[r, k] = min(MIN_GAP - lo_g, 0.002) + 0.0003
                elif lying[k] and hi_g > SETTLE and lo_g > MIN_GAP + 0.001:
                    move[r, k] = -min(hi_g - CLEAR, lo_g - MIN_GAP - 0.0005, 0.002)
        if np.abs(move).max() < 1e-4:
            break
        for r in range(ROWS):
            up = smooth_mean(smooth_max(np.maximum(move[r], 0), 1), 1)
            move[r] = up + np.minimum(move[r], 0) * (up == 0)
        # (and the lines across kept within a little of each other: a band, not five strings)
        move = 0.5 * move + 0.5 * np.vstack([move[max(0, r - 1):r + 2].mean(0) for r in range(ROWS)])
        under = under + move[:, :, None] * N[None, :, :]
        # (webbing is stiff across: nowhere more than CURL off the straight line across it, so that an edge
        # does not stand up as a flap; what that puts into the bag the next round lifts out again)
        off = np.einsum("rkc,kc->rk", under - under[ROWS // 2][None], N)
        fit = np.polyfit(rows_b, off, 1)
        line = np.outer(rows_b, fit[0]) + fit[1][None, :]
        under = under + (np.clip(off - line, -CURL, CURL) - (off - line))[:, :, None] * N[None, :, :]
    # (a segment the settling has drawn out longer than its share is cut in two; the new station between, it
    # too off what is under it)
    for _ in range(4):
        seg = np.linalg.norm(np.diff(under, axis=1), axis=2).max(0)
        long_ = set(np.where(seg > STEP * 1.25)[0])
        if not long_:
            break
        cols, ss2, ph2, ly2 = [], [], [], []
        for k in range(len(ss)):
            cols.append(under[:, k])
            ss2.append(ss[k])
            ph2.append(phi[k])
            ly2.append(lying[k])
            if k in long_:
                cols.append(0.5 * (under[:, k] + under[:, k + 1]))
                ss2.append(0.5 * (ss[k] + ss[k + 1]))
                ph2.append(0.5 * (phi[k] + phi[k + 1]))
                ly2.append(lying[k] and lying[k + 1])
        under, ss, phi, lying = np.stack(cols, axis=1), np.array(ss2), np.array(ph2), np.array(ly2)
        N = frame_axes(band, np.array([middle.angle(q) for q in ss]), phi)[1]
        for _ in range(4):
            up = np.zeros((ROWS, len(ss)))
            for r in range(ROWS):
                for k in range(len(ss)):
                    lo_g, hi_g = gaps(r, k)
                    if lo_g is not None and lo_g < MIN_GAP:
                        up[r, k] = min(MIN_GAP - lo_g, 0.002) + 0.0003
            if up.max() <= 0:
                break
            under = under + up[:, :, None] * N[None, :, :]
    pa_ = under[ROWS // 2, :, 0] * band.d[0] + under[ROWS // 2, :, 2] * band.d[1]
    # each line's length along (from the middle of the strap), its own: its weave is laid on by it
    lengths = []
    for r in range(ROWS):
        d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(under[r], axis=0), axis=1))])
        lengths.append(d - np.interp(0.0, ss, d))
    band.centre = under[ROWS // 2]
    # the middle line as it lies now (what the buckles are put on), and its stations' lengths and angles on it
    ca = band.centre[:, 0] * band.d[0] + band.centre[:, 2] * band.d[1]
    keep = [0]
    for i in range(1, len(ca)):
        if ca[i] > ca[keep[-1]] + 1e-5:
            keep.append(i)
    settled = Curve(ca[keep], band.centre[keep, 1], band.anchor)
    s_st = np.array([settled.s_at(q) for q in ca])
    band.frames = (s_st, np.array([settled.angle(q) for q in s_st]), phi)
    middle = settled
    band.lying = [[bool(x) for x in lying] for _ in range(ROWS)]
    report.append("   laid over %.3f m in %d segments (%.1f cm or less), from x %+.3f to %+.3f; tilted across by up to %.0f "
                  "degrees; its ends: %s" % (ss[-1] - ss[0], len(ss) - 1, STEP * 100, under[ROWS // 2][0][0], under[ROWS // 2][-1][0],
                                            math.degrees(np.abs(phi).max()), "; ".join(ends)))
    return rows_b, np.array(lengths), under, middle


def build_band(band, rows_b, stations, under, middle, points, normals, faces, laid):
    """Faces of the webbing: top and underside, its two edges and its two ends."""
    n_rows, n_st = stations.shape
    last = n_rows - 1
    # the normal of the webbing at each station (in the strap's own plane)
    ss, th, phi = band.frames
    E, nvec = frame_axes(band, th, phi)
    tvec = np.array([band.world_vec(math.cos(t), 0.0, math.sin(t)) for t in th])
    lo = np.array(under)                                   # [row][station] underside
    hi = lo + band.thick * nvec[None, :, :]
    base = len(points)
    ix = {}
    for layer, arr in ((0, lo), (1, hi)):
        for r in range(n_rows):
            for k in range(n_st):
                ix[(layer, r, k)] = len(points)
                points.append(tuple(float(c) for c in arr[r, k]) + (band.pflags,))
    us = list(np.linspace(band.u_lo, band.u_hi, n_rows))
    vr = band.v_anchor + band.vsign * band.dens * stations       # each line's v by its own length

    def face(keys, uvs, out):
        ps = [points[ix[k]][:3] for k in keys]
        g = geometric(ps)
        if np.dot(g, out) * band.wind < 0:
            keys, uvs = keys[::-1], uvs[::-1]
        nid = len(normals)
        o = np.asarray(out, float)
        o = o / (np.linalg.norm(o) + 1e-12) * band.nsign
        normals.append(tuple(float(c) for c in o))
        faces.append(([(ix[k], nid, float(u), float(v)) for k, (u, v) in zip(keys, uvs)], band.flags, band.tex, band.mat))

    for k in range(n_st - 1):
        nk = 0.5 * (nvec[k] + nvec[k + 1])
        for r in range(last):
            uv = [(us[r], vr[r, k]), (us[r], vr[r, k + 1]), (us[r + 1], vr[r + 1, k + 1]), (us[r + 1], vr[r + 1, k])]
            face([(1, r, k), (1, r, k + 1), (1, r + 1, k + 1), (1, r + 1, k)], uv, nk)
            face([(0, r, k), (0, r, k + 1), (0, r + 1, k + 1), (0, r + 1, k)], uv, -nk)
        for r, sgn in ((0, -1), (last, 1)):
            face([(0, r, k), (0, r, k + 1), (1, r, k + 1), (1, r, k)],
                 [(us[r], vr[r, k]), (us[r], vr[r, k + 1]), (us[r], vr[r, k + 1]), (us[r], vr[r, k])], sgn * (E[k] + E[k + 1]))
        quad = [points[ix[(1, 0, k)]][:3], points[ix[(1, 0, k + 1)]][:3], points[ix[(1, last, k + 1)]][:3], points[ix[(1, last, k)]][:3]]
        laid.add_face(quad)
        band.top.add_face(quad)
        band.quads.append(np.array(quad))
    for k, sgn in ((0, -1), (n_st - 1, 1)):
        for r in range(last):
            face([(0, r, k), (0, r + 1, k), (1, r + 1, k), (1, r, k)],
                 [(us[r], vr[r, k]), (us[r + 1], vr[r + 1, k]), (us[r + 1], vr[r + 1, k]), (us[r], vr[r, k])], sgn * tvec[k])
    return base


def place_piece(piece, pts, nrm, band, old, new, points, normals, faces, laid, rigid, bag):
    """A buckle (rigid: kept as it is, turned with the strap) or a piece of webbing lying along the band (bent
    with it, point by point by its length along), at the same length along the strap from its middle as in the
    SKED's model, in the strap's axes there (tilted across with it)."""
    ids = sorted({v[0] for f in piece for v in f[0]})
    P = np.array([pts[i][:3] for i in ids])
    a, b = band.plan(P[:, 0], P[:, 2])
    where, turn = {}, {}
    if rigid:
        sc = old.s_at(0.5 * (a.min() + a.max()))
        ends = (old.s_at(a.min()), old.s_at(a.max()))
        C0, R0 = frame(band, old, sc, None, ends, old=True)
        C1, R1 = frame(band, new, sc, band.frames, ends)
        R = R1 @ R0.T
        for k, i in enumerate(ids):
            where[i] = C1 + R @ (P[k] - C0)
            turn[i] = R
        lift = R1[:, 1]
    else:
        # (it lies on the band, its own thickness over the band's underside: it is bent along the line that far
        # over the band, as modelled and as laid, so that it keeps its length at its own height)
        y0 = np.interp(a, old.a, old.y)
        h0 = float(np.median(P[:, 1] - y0))
        old_h, new_h = offset(old, h0), offset(new, h0)
        # (tilted across as the band is at its middle, the whole of it: a piece 4 to 10 cm long twisted along
        # with the band would be pulled longer at one edge)
        sm = old.s_at(0.5 * (a.min() + a.max()))
        across = frame(band, new_h, sm, band.frames)[1][:, 2]
        for k, i in enumerate(ids):
            sk = old_h.s_at(a[k])
            C0, R0 = frame(band, old_h, sk, old=True)
            C1, R1 = frame(band, new_h, sk, None, None, across)
            where[i] = C1 + R1 @ (R0.T @ (P[k] - C0))
            turn[i] = R1 @ R0.T
        lift = np.array([0.0, 1.0, 0.0])
    # A buckle is seated on its strap: the webbing runs through it, its frame's underside as low as the middle
    # of the webbing (the bag curves under it more than the modelled arch did: one end stood off)
    if rigid:
        d = [p[1] - t for p in where.values() for t in [top_over(band.quads, p)] if t is not None]
        if d:
            drop = min(d) + 0.5 * band.thick
            where = {i: p - np.array([0.0, drop, 0.0]) for i, p in where.items()}
    # (nothing of it in the cloth: where a buckle is longer than the bag is flat under it, it is lifted off)
    need = max([HARD_GAP - (p[1] - h) for p in where.values() for h in [bag.at(p[0], p[2])] if h is not None] or [0.0])
    if need > 0:
        where = {i: p + lift * need / max(lift[1], 0.5) for i, p in where.items()}
    return emit(piece, pts, nrm, where, turn, points, normals, faces, laid)


def emit(piece, pts, nrm, where, turn, points, normals, faces, laid):
    new_ix = {}
    for i, p in where.items():
        new_ix[i] = len(points)
        points.append(tuple(float(c) for c in p) + (pts[i][3],))
    for vs, flags, tex, mat in piece:
        out = []
        for pid, nid, u, v in vs:
            n = np.array(nrm[nid])
            if turn is not None:
                n = turn[pid] @ n
            normals.append(tuple(float(c) for c in n))
            out.append((new_ix[pid], len(normals) - 1, u, v))
        faces.append((out, flags, tex, mat))
        laid.add_face([points[new_ix[v[0]]][:3] for v in vs])
    return new_ix


def build(selection, pts, nrm, recs, sels, bag, report, keep_lines, placed):
    ids = sels[selection]
    faces = [f for f in recs if all(v[0] in ids for v in f[0])]
    # (and the straps of the SKED that are laid in this model too: EXTRA)
    for name, keep in EXTRA.get(selection, ()):
        more = sels.get(name, set())
        faces += [f for f in recs if all(v[0] in more and keep(pts[v[0]]) for v in f[0])]
    comps = components(faces)

    def length(c):
        P = np.array([pts[v[0]][:3] for f in c for v in f[0]])
        return np.ptp(P[:, [0, 2]], axis=0).max()

    bands, rest, under_him = [], [], []
    for c in comps:
        if b"web" in c[0][2].lower() and length(c) >= BAND:
            # (a strap of the chest harness goes on over the shoulder and under him, on the SKED's floor: that
            # part is under the bag and stays as it is)
            floor = [f for f in c if max(pts[v[0]][1] for v in f[0]) < UNDER]
            under_him += floor
            bands.append(Band([f for f in c if max(pts[v[0]][1] for v in f[0]) >= UNDER], pts, nrm))
            bands[-1].own = all(v[0] in ids for f in c for v in f[0])
        else:
            rest.append(c)
    # the order they are laid in: a band that lies over another in the model is laid after it
    def over_count(bd):
        n = 0
        for other in bands:
            if other is bd:
                continue
            # where the two cross in plan
            M = np.array([[bd.d[0], -other.d[0]], [bd.d[1], -other.d[1]]])
            if abs(np.linalg.det(M)) < 1e-6:
                continue
            o1 = bd.world(0, 0.5 * (bd.b_lo + bd.b_hi), 0)
            o2 = other.world(0, 0.5 * (other.b_lo + other.b_hi), 0)
            t = np.linalg.solve(M, [o2[0] - o1[0], o2[2] - o1[2]])
            x, z = o1[0] + bd.d[0] * t[0], o1[2] + bd.d[1] * t[0]
            ya, _ = bd.plan(x, z)
            yb, _ = other.plan(x, z)
            if bd.a_lo <= ya <= bd.a_hi and other.a_lo <= yb <= other.a_hi:
                if np.interp(ya, *bd.under) > np.interp(yb, *other.under):
                    n += 1
        return n

    bands.sort(key=over_count)
    laid = Laid()
    points, normals, out_faces = [], [], []

    def base(x, z):
        h1, h2 = bag.at(x, z), laid.at(x, z)
        hs = [h for h in (h1, h2) if h is not None]
        return max(hs) if hs else None

    lines = []
    # Each piece that is not a band: a longer piece of webbing lying along a band goes with that band (bent with
    # it); the hardware is parts (the halves of each buckle, with what is at them), and each part goes with the
    # band it is on: its middle on the band, and turned as the band is (a buckle of another strap that only
    # lies near, turned its own way, is not this band's: it stays where the SKED has it).
    def along_of(c, bd):
        # (how long it is along the band, and none if it is not longer along it than across: the webbing looped
        # round a buckle's bar lies across its strap)
        P = np.array([pts[v[0]][:3] for f in c for v in f[0]])
        a, b = bd.plan_vec(P[:, 0], P[:, 2])
        return np.ptp(a) if np.ptp(a) > 2 * np.ptp(b) else 0.0

    def middle_on(c, bd, margin):
        P = np.array([pts[v[0]][:3] for f in c for v in f[0]])
        a, b = bd.plan(P[:, 0].mean(), P[:, 2].mean())
        return bd.b_lo - margin <= b <= bd.b_hi + margin and bd.a_lo <= a <= bd.a_hi, abs(b)

    soft_of, taken = {}, set()
    for n, c in enumerate(rest):
        if b"web" not in c[0][2].lower():
            continue
        for bd in bands:
            if middle_on(c, bd, 0.003)[0] and along_of(c, bd) >= 0.04:
                soft_of.setdefault(id(bd), []).append(c)
                taken.add(n)
                break
    hard_of, kept = {}, []
    parts = groups([c for n, c in enumerate(rest) if n not in taken], pts)
    heads = [max(g, key=len) for g in parts]
    mids = [np.array([pts[v[0]][:3] for f in h for v in f[0]]).mean(0) for h in heads]
    for group, head, mid in zip(parts, heads, mids):
        # (a buckle's two halves lie one after the other along their strap: the line from this half to the other
        # says which way its strap runs)
        other = [m for h, m in zip(heads, mids) if h is not head and len(h) >= BIG and 0.01 < np.linalg.norm((m - mid)[[0, 2]]) < 0.06]
        way = None
        if len(head) >= BIG and other:
            q = min(other, key=lambda m: np.linalg.norm((m - mid)[[0, 2]]))
            way = (q - mid)[[0, 2]] / np.linalg.norm((q - mid)[[0, 2]])
        best = None
        for bd in bands:
            ok, off = middle_on(head, bd, 0.003)
            square = way is None or abs(float(np.dot(way, bd.d))) > 0.9
            if ok and square and (best is None or off < best[0]):
                best = (off, bd)
        if best is None:
            kept.append([f for c in group for f in c])
        else:
            hard_of.setdefault(id(best[1]), []).append(group)
    # (a small piece of a buckle that is kept, a bar of it lying a little away from its halves, is kept with it)
    kept_boxes = [(P.min(0) - 0.015, P.max(0) + 0.015) for P in
                  (np.array([pts[v[0]][:3] for f in g for v in f[0]]) for g in kept) if len(P)]
    for key in list(hard_of):
        stay = []
        for group in hard_of[key]:
            if all(len(c) < BIG for c in group):
                mid = np.array([pts[v[0]][:3] for c in group for f in c for v in f[0]]).mean(0)
                if any(np.all(lo <= mid) and np.all(mid <= hi) for lo, hi in kept_boxes):
                    kept.append([f for c in group for f in c])
                    continue
            stay.append(group)
        hard_of[key] = stay
    for bd in bands:
        report.append("  band: along (%+.2f, %+.2f) in plan, %.1f cm wide, %.1f mm thick, %.2f m as modelled" % (
            bd.d[0], bd.d[1], bd.width * 100, bd.thick * 1000, bd.a_hi - bd.a_lo))
        # (a strap the bag is too steep under where the SKED has it is laid a little way along: SHIFT)
        bd.chest_band = selection == "strap_chest" and abs(bd.d[0]) > .98
        bd.shift = SHIFT.get(selection, 0.0) if bd.own else 0.0
        if bd.shift:
            report.append("   laid %+.0f cm along the SKED from where its model has it: the bag is too steep there" % (bd.shift * 100))
        rows_b, stations, under, middle = lay(bd, base, bag, report)
        first = len(points)
        build_band(bd, rows_b, stations, under, middle, points, normals, out_faces, laid)
        lines.append(dict(points=[first, len(points)], rows=[[[round(float(c), 5) for c in p] for p in row] for row in under],
                          length=[[round(float(s), 5) for s in row] for row in stations], thick=round(bd.thick, 5),
                          on_bag=bd.lying, u=[round(bd.u_lo, 4), round(bd.u_hi, 4)],
                          dens=round(bd.dens, 4)))
        old = bd.old_curve()
        mine = len(lines) - 1
        for c in soft_of.get(id(bd), []):
            # The free end past the buckle, lying on the strap: made again as a band of its own on top of it, at
            # the same length along the strap from its middle as in the model, as long as it is there.
            tail = Band(c, pts, nrm)
            ends = [middle.point(old.s_at(q))[0] for q in (tail.a_lo, tail.a_hi)]
            tail.d, tail.e, tail.bend = bd.d, bd.e, bd.bend
            P = np.array([pts[v[0]][:3] for f in c for v in f[0]])
            ta, tb = bd.plan(P[:, 0], P[:, 2])
            off = 0.5 * (tb.min() + tb.max())
            tail.bend = bd.bend + np.array([0.0, 0.0, off])
            tail.shift = bd.shift
            tail.chest_band = bd.chest_band
            tail.anchor = 0.5 * (ends[0] + ends[1])
            report.append("  its free end, %.1f cm, on it" % ((tail.a_hi - tail.a_lo) * 100))
            t_rows, t_len, t_under, t_mid = lay(tail, base, bag, report, free=(min(ends), max(ends)), clear=TAIL_CLEAR)
            first = len(points)
            build_band(tail, t_rows, t_len, t_under, t_mid, points, normals, out_faces, laid)
            lines.append(dict(points=[first, len(points)], rows=[[[round(float(c), 5) for c in p] for p in row] for row in t_under],
                              length=[[round(float(s), 5) for s in row] for row in t_len], thick=round(tail.thick, 5),
                              on_bag=tail.lying, u=[round(tail.u_lo, 4), round(tail.u_hi, 4)], dens=round(tail.dens, 4),
                              tail_of=len(lines) - 1))
        for group in hard_of.get(id(bd), []):
            m = place_piece([f for c in group for f in c], pts, nrm, bd, old, middle, points, normals, out_faces, laid, True, bag)
            placed.append(dict(kind="rigid", band=mine, map=sorted(m.items())))
    foreign = kept + ([under_him] if under_him else [])
    for c in foreign:
        ids_c = sorted({v[0] for f in c for v in f[0]})
        m = emit(c, pts, nrm, {i: np.array(pts[i][:3]) for i in ids_c}, None, points, normals, out_faces, laid)
        placed.append(dict(kind="kept", band=None, map=sorted(m.items())))
    if foreign:
        report.append("  %d pieces not on a strap laid here (buckles of other straps) left where the SKED has them" % len(foreign))
    keep_lines.extend(lines)
    return points, normals, out_faces


def groups(pieces, pts, gap=0.006):
    """The hardware of a strap as parts that move each on its own: each half of a buckle (a piece of at least
    BIG faces) with the small pieces at it (its bar, the webbing looped round it); a small piece far from any
    half is a part of its own."""
    boxes = []
    for c in pieces:
        P = np.array([pts[v[0]][:3] for f in c for v in f[0]])
        boxes.append((P.min(0), P.max(0), P.mean(0)))
    big = [i for i, c in enumerate(pieces) if len(c) >= BIG]
    out = {i: [pieces[i]] for i in big}
    for i, c in enumerate(pieces):
        if i in out:
            continue
        lo, hi, mid = boxes[i]
        best = None
        for j in big:
            # how far its middle is outside the half's box
            d = np.linalg.norm(np.maximum(0, np.maximum(boxes[j][0] - mid, mid - boxes[j][1])))
            if d <= gap and (best is None or d < best[0] or (d == best[0] and np.linalg.norm(mid - boxes[j][2]) < best[2])):
                best = (d, j, np.linalg.norm(mid - boxes[j][2]))
        if best is None:
            out[i] = [c]
        else:
            out[best[1]].append(c)
    return list(out.values())


def digest(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()[:16]


def main(write=True):
    pts, nrm, recs, sels = talon.read_lod0(SOURCE, pattern=True)
    V, T = read_obj(BAGS["closed"])
    bag = Grid.of_mesh(V, T, -0.35, 0.35, -1.10, 1.00)
    Vo, To = read_obj(BAGS["open"])
    bag_open = Grid.of_mesh(Vo, To, -0.35, 0.35, -1.10, 1.00)
    baked = dict(about="The HPMK bag's outer surface under each SKED strap, in the SKED model's axes (x across, y up, z "
                       "along, m); top: height of the bag at each 5 mm node, 0.1 mm units, null where there is no bag. "
                       "Made by tools/build_sked_strap_hpmk.py from the fitted shell (tools/fit_hpmk_worn.py).",
                 source={k: dict(file=p.name, sha1=digest(p)) for k, p in BAGS.items()}, cell=CELL, clear=CLEAR,
                 step=STEP, straps={})
    for name, selection in MODELS:
        report = ["%s (from %s of %s):" % (name, selection, SOURCE.name)]
        lines, placed = [], []
        points, normals, faces = build(selection, pts, nrm, recs, sels, bag, report, lines, placed)
        P = np.array([p[:3] for p in points])
        x0, x1 = P[:, 0].min() - 0.03, P[:, 0].max() + 0.03
        z0, z1 = P[:, 2].min() - 0.03, P[:, 2].max() + 0.03
        entry = dict(model=name, selection=selection, x0=round(x0 - (x0 % CELL), 3), z0=round(z0 - (z0 % CELL), 3), bands=lines,
                     pieces=[dict(kind=q["kind"], band=q["band"], source=[int(a) for a, b in q["map"]], points=[int(b) for a, b in q["map"]]) for q in placed])
        for which, grid in (("closed", bag), ("open", bag_open)):
            i0 = int(round((entry["x0"] - grid.x0) / CELL))
            j0 = int(round((entry["z0"] - grid.z0) / CELL))
            nx, nz = int((x1 - entry["x0"]) / CELL) + 2, int((z1 - entry["z0"]) / CELL) + 2
            sub = grid.top[i0:i0 + nx, j0:j0 + nz]
            entry[which] = [[None if np.isnan(h) else int(round(h * 10000)) for h in row] for row in sub]
        baked["straps"][name] = entry
        print("\n".join(report))
        print("   %d points, %d faces" % (len(points), len(faces)))
        if write:
            talon.write(ROOT / name, points, normals, faces)
            print("   wrote", ROOT / name)
    if write:
        PROFILES.write_text(json.dumps(baked, separators=(",", ":")))
        print("wrote", PROFILES)


if __name__ == "__main__":
    main(write="--report" not in sys.argv[1:])
