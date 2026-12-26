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
  python tools/build_sked_strap_hpmk.py --bag      (the bag changed beside the straps, not under them: bake only
                                                    its surface again and keep the straps; see bake_bag)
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

from build_litter_poses import sked_rise_at  # bare SKED only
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
CLEAR = 0.003         # how far the webbing's underside stays off the cloth (along its normal)
STEP = 0.010          # the length of a segment of webbing (the SKED's model has 1.2 cm)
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
SETTLE = 0.0045       # webbing lying on the bag further off it than this (along its normal) is let down
CURL = 0.0021         # how far a line across the band may be off the straight line across it
MAX_TILT = math.radians(35)   # webbing tilted across further than this would stand on its edge
ROWS = 5             # lines across a band, each laid at its own height
UNDER = 0.03         # webbing lower than this lies on the SKED's floor, under the casualty and the bag


def chest_sweep(x):
    # Constant lead across the thorax, easing toward the two side eyes.
    # Monotone on each half, so there is no extra loop around the upper arm.
    return .050 - .016 * np.minimum(np.abs(x) / .298, 1.) ** 9


class PosedCover(np.ndarray):
    """Closed shell including raised tape and card."""


def read_obj(path):
    v, tris = [], []
    for line in open(path):
        t = line.split()
        if not t:
            continue
        if t[0] == "v":
            x, along, up = (float(a) for a in t[1:4])
            station = along - THERE
            # Wrapped and exposed patients use ACME_Litter_Side (fn_patientPose),
            # the same pose used for the shell preview, without the bare SKED lift.
            v.append((x, up + FLOOR, station))
        elif t[0] == "f":
            f = [int(a) - 1 for a in t[1:]]
            for k in range(1, len(f) - 1):
                tris.append((f[0], f[k], f[k + 1]))
    if path == BAGS["closed"]:
        # The card and tape are fitted after the preview export. Sample their
        # posed vertices as well, excluding the non-bone "tape" selection.
        import hpmk_tccc_card as card
        L=card.F.read(card.HPMK/"hpmk_worn_sked.p3d")[0]
        L["tags"]=[(k,b) for k,b in L["tags"] if k in card.M or k.startswith("#")]
        V=card.posed(L)[0]
        body=card.H.Body()
        q=(V*[-1,-1,1])@body.axes.T+body.origin-[0,THERE,card.H.DECK-FLOOR]
        for vs,_,tex,_ in L["faces"]:
            if tex!=card.TEX and card.kind(vs,tex)!="tape":continue
            a=len(v)
            v.extend(q[i,[0,2,1]] for i,*_ in vs)
            tris.extend((a,a+k,a+k+1) for k in range(1,len(vs)-1))
    return np.array(v).view(PosedCover if path==BAGS["closed"] else np.ndarray), np.array(tris)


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
        # At the raised paper and tape edges the web bridges the step under
        # tension. Fit a short tangent ramp, local to the card perimeter.
        if isinstance(V, PosedCover):
            xs=x0+CELL*np.arange(g.nx)
            zs=z0+CELL*np.arange(g.nz)
            use=np.ix_((xs>-.057)&(xs<.14),(zs>.22)&(zs<.45))
            patch=g.top[use]
            if patch.size and np.nanmax(patch)>.22:
                for _ in range(4):
                    rise=patch.copy()
                    for axis in [0,1]:
                        for sign in [-1,1]:
                            q=np.roll(patch,sign,axis=axis)
                            q[(0 if sign==1 else -1) if axis==0 else slice(None),
                              (0 if sign==1 else -1) if axis==1 else slice(None)]=np.nan
                            rise=np.fmax(rise,q-.0024)
                    patch=np.where(np.isnan(patch),patch,rise)
                g.top[use]=patch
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
        # Side eyelets sit below the rolled lip. Route over it, then down
        # the outside to the eye, even where the bag meets the wall.
        if band.group in ("strap_belly","strap_knee") or band.chest_band:
            under_bag=False
            fa,fy=(way*.254,.141) if band.group=="strap_knee" else (way*.298,.116)
        elif band.group=="strap_feet" and abs(band.d[0])>.95:
            under_bag=False
            fa,fy=way*.256, .109 if band.own else .127
        elif band.group=="strap_feet" and way*band.d[1]>0:
            # Pin the outer ends of the two toe diagonals above the lip.
            # Their upper tangent spans the hollow in front of the ankle.
            under_bag=False
            fy=.127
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
        if band.group=="strap_feet" and abs(band.d[0])<.6 and way*band.d[1]>0:
            # Contact on the instep, then one unbroken span passing over
            # the transverse ankle band. A low point here would add slack.
            between = (py > .235) & ((fa - pa) * way > .080)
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
    # Stop the pressure-fit section of the harness above each wall. The
    # sewn runs to the inner tabs take over here (eye_returns).
    if (band.group=="strap_chest" and not band.chest_band) or band.group=="strap_pelvis":
        centre=under[ROWS//2]
        cutoff=.061 if band.group=="strap_pelvis" else np.where(centre[:,2]>.5,.103,.1045)
        keep=np.flatnonzero(centre[:,1] > cutoff)
        span=slice(keep[0],keep[-1]+1)
        under,ss,phi,lying=under[:,span],np.asarray(ss)[span],phi[span],lying[span]
    if band.group=="strap_chest" and not band.chest_band and under[ROWS//2,0,2]>.5:
        # On the left shoulder the steep cover can project neighbouring
        # samples backwards past each other. Re-space the last short bend
        # along one continuous curve before measuring UV distances.
        t=np.linspace(0.,1.,8)[None,:,None]
        control=under[:,2:3].copy()
        control[:,:,1]+=.001
        under[:,:8]=(1-t)**2*under[:,:1]+2*t*(1-t)*control+t**2*under[:,7:8]
    # Leave the last straight segment for the rolled edge. The swept
    # return continues the fitted tangent through the corner, down to the eye.
    if band.group in ("strap_belly","strap_knee","strap_feet") or band.chest_band:
        line=under[ROWS//2]
        arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(line,axis=0),axis=1))]
        start=np.searchsorted(arc,.014) if line[0,2]>-.90 else 0
        stop=np.searchsorted(arc,arc[-1]-.014) if line[-1,2]>-.90 else len(line)
        span=slice(start,stop)
        under,ss,phi,lying=under[:,span],np.asarray(ss)[span],phi[span],lying[span]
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
        # Keep the outer foot-cover stitch on the broad face before the
        # strap turns down the side, including on the steeper left edge.
        shift = .019 if len(ids)==4 and band.d[0]<.6 and P[:,0].mean()<0 and P[:,2].mean()>-.8 else 0.
        if band.group=="strap_feet" and band.d[0]<.6:
            # Both foot-cover buckles sit on the straight span, clear of
            # the crossing and with their free ends laid down the diagonal.
            shift = (.030 if band.d[1]<0 else -.052)
        ends = (old.s_at(a.min()), old.s_at(a.max()))
        C0, R0 = frame(band, old, sc, None, ends, old=True)
        C1, R1 = frame(band, new, sc+shift, band.frames, np.asarray(ends)+shift)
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
    if rigid and len(ids)==4:
        # Flat bar tacks belong on the top of the belt. Place the decal in
        # the frame of a real quad so it never levitates above a bend.
        mid=np.mean(list(where.values()),axis=0)
        def score(q):
            c=q.mean(0)
            return np.linalg.norm(c-mid) + (.045 if bag.at(c[0],c[2]) is None else 0)
        q=min(band.quads,key=score)
        along=q[1]-q[0]
        across=q[3]-q[0]
        u=along/np.linalg.norm(along)
        w=across-u*(across@u)
        w/=np.linalg.norm(w)
        n=np.cross(w,u)
        if n[1]<0:n=-n
        B=np.column_stack((u,n,w))
        R=B@R0.T
        for k,i in enumerate(ids):
            where[i]=q.mean(0)+n*.00045+R@(P[k]-P.mean(0))
            turn[i]=R
        return emit(piece, pts, nrm, where, turn, points, normals, faces, laid)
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


EYE_ROWS = 13


def eye_returns(group, lines, points, normals, faces, bag):
    # Bore centres, outward axes and radii from the wrapped model.
    hardware = {}
    for key,level in (("strap_chest",425),("strap_belly",140),("strap_knee",-407),
                      ("ankle",-782),("shin",-600),("boot",-715)):
        for sign in (-1,1):
            hardware[key,sign]=min(bag.eyes, key=lambda eye:
                abs(eye[0][2]-.001*level) + (eye[0][0]*sign<0))

    # Millimetres in wrapped shell space, measured from the outer eyelets.
    targets={"strap_belly": [(296,76,140),(294,48,140),(290,37,140),(283,31,140),(274,30,140)],
             "strap_chest": [(296,76,425),(294,48,425),(290,37,425),(283,31,425),(274,30,425)],
             "strap_knee": [(253,102,-407),(252,77,-407),(248,64,-407),(243,58,-407),(233,56,-407)],
             "ankle": [(253,93,-752),(251,65,-772),(243,45,-781),(226,28,-782),(207,24,-782)],
             "shin": [(255,108,-631),(252,86,-612),(249,68,-601),(243,59,-600),(233,56,-600)]}
    anchors=[]
    for b,band in enumerate(lines):
        route=group
        if group=="strap_chest" and b!=2:route="shoulder"
        if group=="strap_pelvis":route="hip tab"
        if group=="strap_feet":route=["ankle","shin","boot","boot"][b]
        if route not in targets and route not in ("shoulder","boot","hip tab"):continue
        a,z=band["points"]
        main=np.arange(a,z).reshape(2,ROWS,-1)
        template=next(f for f in faces if f[0][0][0] in range(a,z))
        for sign in [-1,1]:
            rim=main[:,:,0 if sign<0 else -1]
            end=np.array(points)[rim,:3]
            root=end.mean((0,1))
            eye=route
            if route=="hip tab":
                path_mm=[(274,61,-30),(276,58,-30)]
            elif route=="shoulder":
                if root[2]>.5:
                    path_mm=[(254,93,620),(237,68,606),(225,39,593),(215,9,584)]
                    eye="upper tab"
                else:
                    path_mm=[(265,92,226),(268,80,234),(270,67,242),(272,53,245)]
                    eye="lower tab"
            elif route=="boot":
                if root[2]<-.90:continue
                path_mm=[(252,104,-702),(253,90,-707),(247,68,-712),(238,54,-715),(225,44,-715)]
            else:
                path_mm=targets[route]
            path=np.vstack([root,np.array(path_mm)*[sign*.001,.001,.001]])
            rounded = route in targets or route=="boot"
            if rounded:
                # Join the last free span to the vertical leg at matching
                # tangents. Hold the bend outside the shell on both sides.
                prev=np.asarray(points)[main[:,:,1 if sign<0 else -2],:3].mean((0,1))
                incoming=(root-prev)/np.linalg.norm(root-prev)
                leave=(path[2]-path[1])/np.linalg.norm(path[2]-path[1])
                wall={"strap_belly":.298,"strap_chest":.298,"strap_knee":.255,
                      "ankle":.256,"shin":.257,"boot":.254}[route]
                reach=np.clip((wall-abs(root[0]))/max(.24,incoming[0]*sign),.011,.041)
                control=root+incoming*reach
                corner=path[1].copy()
                corner[0]=sign*wall
                corner[1]=max(corner[1],control[1]-.016)
                if route=="strap_chest":corner[2]=.443
                if route=="boot":corner[1]=.093
                handle=corner-leave*.011
                t=np.linspace(0.,1.,16)[:,None]
                arc=(1-t)**3*root+3*(1-t)**2*t*control+3*(1-t)*t**2*handle+t**3*corner
                path=np.vstack((arc,path[1:])) if np.linalg.norm(corner-path[1])>.003 else np.vstack((arc,path[2:]))
                # Roll into the measured eye on its normal. The last span
                # crosses the entire flange and exits inside the shell.
                centre,axis,bore=hardware[route,sign]
                up=np.array([-axis[1]*sign,abs(axis[0]),0.])
                up/=np.linalg.norm(up)
                lead=centre+axis*.012+up*.023
                through=centre+axis*.006
                bend=centre+axis*.012+up*.002
                # Follow the outer wall and round the turn into the hole.
                turn=(1-t)**2*lead+2*t*(1-t)*bend+t**2*through
                join=corner+(lead-corner)*.45
                join[0]=max(abs(join[0]),abs(lead[0])+.001)*sign
                bridge=(1-t)**2*corner+2*t*(1-t)*join+t**2*lead
                path=np.vstack((arc,bridge[1:],turn[1:],centre-axis*.009))
            dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
            times=np.linspace(0,dist[-1],max(3,int(dist[-1]/(.0023 if rounded else .006))+2))
            times=times[np.r_[np.diff(times)>.001,True]]
            count=EYE_ROWS if rounded else ROWS
            rows=[] if rounded else [rim]
            start=len(points)
            for d in (times if rounded else times[1:]):
                q=np.array([np.interp(d,dist,path[:,i]) for i in range(3)])
                delta=lambda k:np.array([np.interp(d+k,dist,path[:,i]) for i in range(3)])
                span=.0035 if rounded else .012
                along=delta(span)-delta(-span)
                n=np.array([-sign*along[1],sign*along[0],0])
                n/=np.linalg.norm(n)
                w=np.cross(n,along)*(-sign)
                w/=np.linalg.norm(w)
                if rounded:
                    # Keep the selvedges parallel over the rolled rim. Rotating
                    # a wide cross-section to every change in the direction
                    # of a narrow bend folds its inside edge back on itself.
                    width=end[0,-1]-end[0,0]
                    t=min(1.,d/.048)
                    w=(1-t)*width/np.linalg.norm(width)+t*np.array([0.,0.,1.])
                    w/=np.linalg.norm(w)
                    n=np.cross(w,along)
                    n/=np.linalg.norm(n)
                width=end[0,-1]-end[0,0]
                if w@width<0:w=-w
                if rounded:
                    n*=sign
                elif n@(end[1,2]-end[0,2])<0:
                    n=-n
                u=np.linspace(-1,1,count)
                half=np.linalg.norm(width)/2
                thick=band["thick"]/2
                if rounded:
                    # Curl the two selvedges up into a C. Keep the developed
                    # length of all twelve panels across the width, even at
                    # full compression. Only the projection gets narrower.
                    radius=bore-.00115
                    phi=(count-1)*np.arcsin(half/((count-1)*radius))
                    remain=dist[-1]-d
                    weight=np.clip((.067-remain)/.048,0.,1.)
                    weight=weight**2*(3.-2.*weight)
                    angle=max(1e-6,phi*weight)
                    # Pinch along two creases before the web fully rolls
                    # over. Integrate the direction of each strip to keep
                    # the original length across the entire section.
                    mid=(u[1:]+u[:-1])*.5
                    pleat=np.sin(weight*np.pi)**2
                    turn=angle*mid-pleat*1.02*np.sin(mid*2*np.pi)
                    step=half*2/(count-1)
                    lateral=np.r_[0,np.cumsum(np.cos(turn))]*step
                    lateral-=lateral[count//2]
                    depth=np.r_[0,-np.cumsum(np.sin(turn))]*step
                    depth-=depth.mean()
                    depth+=weight**5*(radius-depth[count//2])
                    side=np.outer(lateral,w)+np.outer(depth,n)
                    tilt=np.r_[-angle,(turn[1:]+turn[:-1])*.5,angle]
                    facing=np.outer(np.cos(tilt),n)+np.outer(np.sin(tilt),w)
                    shape=q+side+np.array([-1,1])[:,None,None]*thick*facing
                else:
                    shape=np.array([[q+w*(v*half)+n*layer*thick for v in u] for layer in [-1,1]])
                f=min(1,d/(.032 if eye.endswith("tab") else .011))
                original=np.stack([np.array([np.interp(u,np.linspace(-1,1,ROWS),vals)
                                  for vals in row.T]).T for row in end])
                shape=f*shape+(1-f)*(original-root+q)
                if route=="shoulder":
                    # Follow the actual blanket, tapering inside the upper
                    # lip where the shell presses the insulation inward.
                    upper=eye=="upper tab"
                    fraction=d/dist[-1]
                    cols=end.mean(0)
                    target=np.tile(path[-1],(count,1))
                    target[:,2]+=half*u*np.sign(width[2])
                    line=(1-fraction)*cols+fraction*target
                    for k,pt in enumerate(line):
                        y,z=pt[1:]
                        outside=bag.sides[sign].at(y,z)
                        if outside is None:continue
                        slack=min(1.,fraction*7.,(1.-fraction)*6.)
                        limit=.281 if not upper else .255-.25*(z-.62)
                        lip=.080-.15*(z-.62)
                        if upper:
                            limit+=min(.045,max(0.,y-lip-.001)*1.32)
                            if y<lip:
                                # Continue from inside the rim to the tab,
                                # keeping clear of the sloping plastic wall.
                                f=(y-.009)/(lip-.009)
                                pt[0]=sign*(.215+f*(limit-.215))
                                continue
                        pt[0]+=sign*slack*(min(outside+.004,limit)-abs(pt[0]))
                    if upper:
                        # Leave the shoulder tangent to its last station.
                        # Turning inward before the thickness axis rotates
                        # inverts the first panel on the outside of the bend.
                        t=min(1.,fraction/.18)
                        blend=t*t*(3.-2.*t)
                        line[:,[0,2]]=(1.-blend)*cols[:,[0,2]]+blend*line[:,[0,2]]
                    # Preserve material thickness all the way down to the
                    # sewn end. Blend the normal out of the fitted seam.
                    direction=np.array([sign,0.,0.])
                    if direction@(end[1,2]-end[0,2])<0:direction=-direction
                    skin=(end[1]-end[0])*.5
                    mix=min(1.,fraction*(22. if upper else 7.))
                    offset=(1.-mix)*skin+mix*direction*thick
                    shape=np.stack((line-offset,line+offset))
                rows.append(np.arange(len(points),len(points)+2*count).reshape(2,count))
                points.extend([(*p,0) for p in shape.reshape(-1,3)])
            ids=np.array(rows)
            P=np.array(points)[:,:3]
            broad=[]
            def quad(keys,inside):
                vv=[(ids[i,l,r],len(normals),np.interp(r,[0,count-1],band["u"]),times[i]/.30) for i,l,r in keys]
                ps=P[[v[0] for v in vv]]
                n=geometric(ps)
                if keys[0][1]==keys[2][1]:
                    inside=np.mean([P[ids[i,1-l,r]] for i,l,r in keys],axis=0)
                if n@(ps.mean(0)-inside)>0:
                    vv.reverse()
                    n=-n
                normals.append(n/max(np.linalg.norm(n),1e-10))
                if (rounded or route=="shoulder") and keys[0][1]==keys[2][1]:
                    broad.append(len(faces))
                faces.append((vv,*template[1:]))
            for i in range(len(rows)-1):
                inside=P[ids[i:i+2]].mean((0,1,2))
                for l in [0,1]:
                    for r in range(count-1):
                        quad([(i,l,r),(i+1,l,r),(i+1,l,r+1),(i,l,r+1)],inside)
                for r in [0,count-1]:
                    quad([(i,0,r),(i,1,r),(i+1,1,r),(i+1,0,r)],inside)
            # Share normals across the curved surface, keeping a distinct
            # normal at the narrow thickness faces of each woven edge.
            sums={}
            for index in broad:
                for v,ni,_,_ in faces[index][0]:
                    sums[v]=sums.get(v,0)+normals[ni]
            smooth={}
            for v,total in sums.items():
                smooth[v]=len(normals)
                normals.append(total/max(np.linalg.norm(total),1e-10))
            for index in broad:
                vs,*attrs=faces[index]
                faces[index]=([(v,smooth[v],u,t) for v,_,u,t in vs],*attrs)
            anchors.append([start,len(points),b,sign,eye])
    return anchors


def cinch_ends(selection, lines, placed, points, normals, faces):
    """Follow each adjusted web back out from its hardware, with a loose tip."""
    def unit(v):
        return v/max(np.linalg.norm(v),1e-9)
    choices = {"strap_pelvis":[(0,1,.100),(0,2,.112)], "strap_belly":[(0,1,.163)],
               "strap_chest":[(0,0,.105),(1,1,.089),(2,1,.149)],
               "strap_knee":[(0,1,.148)],
               "strap_feet":[(0,1,.123),(1,1,.139),(2,0,.088),(3,1,.086)]}
    P = np.array(points)[:,:3]
    result = []
    for b,side,length in choices[selection]:
        band=lines[b]
        a,z=band["points"]
        lo,hi=P[a:z].reshape(2,ROWS,-1,3)
        centre = hi[ROWS//2]
        arc = np.r_[0,np.cumsum(np.linalg.norm(np.diff(centre,axis=0),axis=1))]
        clips = [piece for piece in placed if piece["band"]==b and len(piece["map"])>100]
        clips.sort(key=lambda piece:P[[i for _,i in piece["map"]],0].mean())
        ids = {i for _,i in clips[side]["map"]}
        wrap, = [part for part in components([f for f in faces if f[0][0][0] in ids and b"web" in f[2]]) if len(part)==18]
        rim = np.array(sorted({v[0] for f in wrap for v in f[0]})).reshape(-1,4)
        sign = 1 if side%2 else -1
        edge = max((rim[0],rim[-1]),key=lambda row:sign*P[row,0].mean())
        start=P[edge].mean(0)
        distances=np.linalg.norm(centre-start,axis=1)
        k=distances.argmin()
        tangent=unit(centre[min(k+1,len(arc)-1)]-centre[max(k-1,0)])
        at=arc[k]+(start-centre[k])@tangent
        width=unit(hi[-1,k]-hi[0,k])
        up=unit(hi[2,k]-lo[2,k])
        # Sort by width and thickness to match the four corners of the feed.
        w=(P[edge]-start)@width
        h=(P[edge]-start)@up
        left,right=np.argsort(w).reshape(2,2)
        order=[*left[np.argsort(h[left])],*right[np.argsort(-h[right])]]
        anchor=P[edge[order]]
        rings=[anchor]
        for d in np.linspace(0,length,1+int(np.ceil(length/.005)))[1:]:
            s=at+d*sign
            j=np.searchsorted(arc,s).clip(1,len(arc)-1)
            f=np.clip((s-arc[j-1])/(arc[j]-arc[j-1]),0,1)
            top=hi[:,j-1]*(1-f)+hi[:,j]*f
            base=lo[:,j-1]*(1-f)+lo[:,j]*f
            W=unit(top[-1]-top[0])
            N=unit(top[2]-base[2])
            t=d/length
            roll=np.clip((t-.65)/.35,0,1)
            drift=(.017 if length>.115 else .012)*sign*t*t
            rise=.0017+.006*np.exp(-(d/.014)**2)+.005*np.sin(t*5.6)**2*t+.0035*roll**2
            q=top[[0,0,-1,-1]]+W*drift+N*rise
            q+=np.outer([-.0009,.0009,.0009,-.0009],N)
            q+=np.outer([-1,-1,1,1],N)*.003*roll
            blend=min(1,d/.016)
            rings.append(q+(1-blend)*(anchor-start-(q-q.mean(0))))
        import sked_web_finish as seal
        rings=seal.sealed(np.asarray(rings))
        first=len(points)
        points.extend([(*p,0) for p in rings.reshape(-1,3)])
        u0=.5 if band['u'][0]>.5 else 0.
        uv=[u0+.032,u0+.032,u0+.468,u0+.468]
        dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(rings.mean(1),axis=0),axis=1))]
        def panel(index,outward):
            corners=[(first+4*i+j,len(normals),uv[j],dist[i]/.30) for i,j in index]
            n=unit(geometric([rings[i,j] for i,j in index]))
            if n@outward>0:
                n=-n
                corners.reverse()
            normals.append(n)
            faces.append((corners,*wrap[0][1:]))
        for i in range(len(rings)-1):
            for j in range(4):
                l=(j+1)%4
                panel([(i,j),(i,l),(i+1,l),(i+1,j)],rings[i,[j,l]].mean(0)-rings[i].mean(0))
        for i,j in [(0,1),(len(rings)-1,len(rings)-2)]:
            panel([(i,r) for r in range(4)],rings[i].mean(0)-rings[j].mean(0))
        seal.finish(faces,u0>.25)
        result.append(dict(points=[first,len(points)],anchor=list(map(int,edge)),band=b))
    return result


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

    taken = set()
    for n, c in enumerate(rest):
        if b"web" not in c[0][2].lower():
            continue
        for bd in bands:
            if middle_on(c, bd, 0.003)[0] and along_of(c, bd) >= 0.04:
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
        bd.group=selection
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
        # Replace the flat stock overlap by a return from the actual axle.
        for group in hard_of.get(id(bd), []):
            m = place_piece([f for c in group for f in c], pts, nrm, bd, old, middle, points, normals, out_faces, laid, True, bag)
            placed.append(dict(kind="rigid", band=mine, map=sorted(m.items())))
    anchors = eye_returns(selection, lines, points, normals, out_faces, bag)
    returns = cinch_ends(selection, lines, placed, points, normals, out_faces)
    foreign = kept + ([under_him] if under_him else [])
    for c in foreign:
        ids_c = sorted({v[0] for f in c for v in f[0]})
        m = emit(c, pts, nrm, {i: np.array(pts[i][:3]) for i in ids_c}, None, points, normals, out_faces, laid)
        placed.append(dict(kind="kept", band=None, map=sorted(m.items())))
    if foreign:
        report.append("  %d pieces not on a strap laid here (buckles of other straps) left where the SKED has them" % len(foreign))
    keep_lines.extend(lines)
    return points, normals, out_faces, returns, anchors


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
    bag.eyes=[]
    for group in components([f for f in recs if b"eyes." in f[-1]]):
        if len(group)!=144:continue
        cloud=np.asarray(pts)[sorted({v[0] for f in group for v in f[0]}),:3]
        c=cloud.mean(0)
        axis=np.linalg.svd(cloud-c,full_matrices=False)[2][-1]
        if axis[0]*c[0]<0:axis=-axis
        bore=np.linalg.norm(cloud-c-np.outer((cloud-c)@axis,axis),axis=1).min()
        bag.eyes.append((c,axis,bore))
    bag.sides={side:Grid.of_mesh(V[:,[1,0,2]]*[1,side,1], T, -.04,.50,-1.1,1.)
               for side in (-1,1)}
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
        points, normals, faces, returns, anchors = build(selection, pts, nrm, recs, sels, bag, report, lines, placed)
        P = np.array([p[:3] for p in points])
        x0, x1 = P[:, 0].min() - 0.03, P[:, 0].max() + 0.03
        z0, z1 = P[:, 2].min() - 0.03, P[:, 2].max() + 0.03
        entry = dict(model=name, selection=selection, x0=round(x0 - (x0 % CELL), 3), z0=round(z0 - (z0 % CELL), 3), bands=lines, returns=returns, anchors=anchors,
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


def bake_bag():
    """(B452) Only the bag's surface under the straps is baked again. The straps' models and their lines in the
    profiles are kept as they are. For a bag that changed beside the straps and not under them (B452: the hood's
    cord set on the cloth, between the two straps from the shoulders): addons/acm_extended/tools/
    test_b410_sked_straps_on_hpmk.py then says whether the straps as they are still lie on the bag as it is. Where
    it says they do not, lay them again (no argument), with what is fitted to them after that."""
    baked = json.loads(PROFILES.read_text())
    for which, path in BAGS.items():
        V, T = read_obj(path)
        grid = Grid.of_mesh(V, T, -0.35, 0.35, -1.10, 1.00)
        for name, entry in baked["straps"].items():
            i0 = int(round((entry["x0"] - grid.x0) / CELL))
            j0 = int(round((entry["z0"] - grid.z0) / CELL))
            sub = grid.top[i0:i0 + len(entry[which]), j0:j0 + len(entry[which][0])]
            new = [[None if np.isnan(h) else int(round(h * 10000)) for h in row] for row in sub]
            moved = [abs(a - b) / 10.0 for old, now in zip(entry[which], new) for a, b in zip(old, now)
                     if a is not None and b is not None and a != b]
            other = sum((a is None) != (b is None) for old, now in zip(entry[which], new) for a, b in zip(old, now))
            if moved or other:
                print("%s, %s bag: %d nodes of its surface moved, by up to %.1f mm; %d are there or gone" % (
                    name, which, len(moved), max(moved, default=0.0), other))
            entry[which] = new
    baked["source"] = {k: dict(file=p.name, sha1=digest(p)) for k, p in BAGS.items()}
    PROFILES.write_text(json.dumps(baked, separators=(",", ":")))
    print("wrote", PROFILES)


if __name__ == "__main__":
    if "--bag" in sys.argv[1:]:
        bake_bag()
    else:
        main(write="--report" not in sys.argv[1:])
