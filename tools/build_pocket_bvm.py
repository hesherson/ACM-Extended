"""The pocket BVM and the oxygen it runs on, drawn by script: addons/acm_extended/models/

  acme_pbvm_mask.p3d       the clear adult face mask: a pear-shaped inflated cushion (115 x 95 mm, a 9 mm tube that
                           follows the saddle of a face), the rigid clear dome and its 22 mm connector
  acme_pbvm_bag.p3d        what hangs on the mask: the clear patient valve with its orange-red duckbill and ring and
                           its side exhaust port, the frosted ribbed silicone bag (235 mm, 140 mm across), the tail
                           inlet valve with the green oxygen nipple, and the 2.5 l reservoir, collapsed or inflated.
                           Animated (model.cfg, ACME_PBVM_Bag_Skeleton): "squeeze" 0..1 presses the bag's middle
                           together across x (a sixth of its width a side at 1); "reservoir" 0..1 shows the limp collapsed reservoir
                           below 0.05 and the inflated one at and above it, its thickness (across x) growing with the
                           source: half at 0.5, full (140 mm across, 320 mm long) at 1. Bones are soft (vertex weights).
  acme_pbvm_canister.p3d   the closed olive-drab screw canister (115 x 65 mm) with its red and white lid label; the
                           ground / inventory model of the stored kit, with a geometry LOD of 0.4 kg
  (acme_o2_dcyl.p3d is no longer written here: it is the Ventway's own D cylinder, tools/build_o2_cylinder_from_ventway.py;
   build_dcyl() is kept for reference only)
  acme_o2_tube_segment.p3d one piece of clear oxygen tubing, 6 mm across, as the IV line's segment is made: along +y from
                           its origin, 0.036 m long

Model axes are the game's (x right, y up, z forward). Internally points are kept as Model (build_airway_adjuncts)
keeps them, (x, z, y) of that, so its winding and normals rules hold: faces show the side they are wound against the
clock from, which in the file is cross(p1 - p0, p2 - p0) pointing into the surface, and normals are stored inward.
Each surface here is given a direction that is "out" and its faces are turned to show that side, so nothing can be
inside out by a slip of ring order.

Colours are about half as bright as the thing is (the game shows colours about twice as bright in daylight).
Translucent parts use procedural colours with alpha (suffix ca).

  python tools/build_pocket_bvm.py            (needs numpy and PIL; hemtt on the path for the pictures)
"""
import math
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_airway_adjuncts import Model          # noqa: E402  points, (x, z, y) inside
from p3d_skinned import weight_byte              # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "addons/acm_extended/models"
DATA = ROOT / "addons/acm_extended/data/pbvm"
TEXPATH = "acm_extended\\data\\pbvm\\"


def col(r, g, b, a=1.0):
    return "#(argb,8,8,3)color(%.3f,%.3f,%.3f,%.3f,%s)" % (r, g, b, a, "co" if a >= 1.0 else "ca")


# ---- colours (half of what is to be seen) -------------------------------------------------------------------------
CUSHION = col(0.63, 0.66, 0.65, 0.35)     # soft clear cushion
DOME = col(0.73, 0.78, 0.79, 0.19)        # rigid clear polycarbonate
CONN = col(0.68, 0.74, 0.75, 0.36)        # clear connector / valve housing, thicker walls
VALVE = col(0.71, 0.76, 0.77, 0.27)       # the patient valve's clear housing
DUCK = col(0.43, 0.10, 0.04)              # orange-red duckbill and ring
DARK = col(0.03, 0.03, 0.03)              # an opening seen into
SILICONE = col(0.57, 0.59, 0.56, 0.61)    # frosted white silicone bag
INLET = col(0.40, 0.41, 0.40, 0.86)       # white translucent inlet valve
NIPPLE = col(0.04, 0.27, 0.12, 0.92)      # green oxygen nipple
COLLAR = col(0.41, 0.42, 0.41)            # white ring holding the reservoir neck
FILM = col(0.37, 0.40, 0.40, 0.30)        # inflated reservoir film
FILM_LIMP = col(0.37, 0.40, 0.40, 0.42)   # crumpled reservoir film (more layers, looks denser)
OD = col(0.165, 0.170, 0.105)             # olive drab canister body
OD_LID = col(0.155, 0.160, 0.098)
ALU = col(0.36, 0.37, 0.37)               # brushed aluminium
ALU_DULL = col(0.30, 0.31, 0.31)          # regulator body
O2GREEN = col(0.04, 0.22, 0.09)           # US medical oxygen green
CHROME = col(0.40, 0.40, 0.40)
BRASS = col(0.38, 0.30, 0.13)
STEEL = col(0.18, 0.18, 0.19)
BLACK = col(0.03, 0.03, 0.03)
GLASS = col(0.40, 0.42, 0.42, 0.22)
TUBE = col(0.30, 0.42, 0.34)               # oxygen tubing: solid light green, seen as an IV line is (B398)
LABEL = TEXPATH + "pbvm_label_co.paa"
GAUGE = TEXPATH + "o2_gauge_co.paa"
KNOB = TEXPATH + "o2_knob_co.paa"
CYLLABEL = TEXPATH + "o2_label_co.paa"

# ---- attach frames ------------------------------------------------------------------------------------------------
# B398: the connector stands straight up when he lies face up (17 deg from the face's +z toward the chin), and the
# bag comes off it level through a right-angled elbow, as on a real BVM (the user's reference photos, 2026-11-24)
MASK_AXIS = np.array((0.0, -0.2924, 0.9563))
# (B404: 13 mm higher than before, 0.0652: the dome was low for an adult mask, "the face mask needs to be a little bit
# more accurate", 2026-11-26; ACME_fnc_bvmVisualTick has the same point)
MASK_PORT = np.array((0.0, -0.0054, 0.0780))                                          # the connector's top centre
CONN_LEN = 0.020
# The bag model's origin is the elbow's foot, on the mask's connector top, its +y up the connector; the elbow turns to
# +z, along which the patient valve, bag, inlet valve and reservoir lie, ELBOW_H up and ELBOW_Z out from the origin.
ELBOW_H = 0.034                        # the bag's axis (and the valve housing's) this high over the connector's top
ELBOW_Z = 0.0                          # the bag's own origin (its body from BAG_Z0) straight over the port
ELBOW_SHIFT = np.array((0.0, ELBOW_H, ELBOW_Z))
# The bag's body: from BAG_Z0 along it, BAG_LEN long, BAG_RMAX at its widest (B404: 235 x 140 mm, an adult bag;
# before 200 x 125, "i think the bag is a bit small in my opinion", 2026-11-26). TAIL_D: how far its tail end (the
# inlet valve, the oxygen nipple, the reservoir) lies beyond where the first, 200 mm bag had it.
BAG_Z0, BAG_LEN, BAG_RMAX = 0.042, 0.235, 0.070
TAIL_D = BAG_Z0 + BAG_LEN - 0.242
SQUEEZE = BAG_RMAX / 3              # the most a point of the bag's side goes in at squeeze 1 (squeeze_dent): each
                                    # side a sixth of its width, so under the hand it narrows by a third ("we
                                    # should only squeeze the bag 1/3rd", 2026-11-24; "depress 1/3rd of the bag,
                                    # basically pressing both fingers at the top of the bag together", 2026-11-26)
O2_INLET = np.array((0.052, 0.0, 0.255 + TAIL_D)) + ELBOW_SHIFT
O2_BARB = np.array((0.034, 0.044, 0.284))
SEGMENT = 0.036                     # tubing segment length (as iv_line_segment.p3d: y 0 .. 0.036)


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def R(p):
    """File axes (x, y up, z forward) to the inside axes (x, z, y) and back: the same swap."""
    return np.asarray(p, float)[..., [0, 2, 1]]


class PModel(Model):
    """Model with faces that carry uv and material, and points with selection weights."""

    def __init__(self, materials=None):
        super().__init__()
        self.materials = materials or {}
        self.weights = {}

    def addf(self, p):
        return self.add(R(p))

    def filept(self, i):
        return R(self.pts[i])

    def quad(self, ids, tex, out, smooth=True, uv=None, mat=""):
        keep, kuv = [], []
        for k, i in enumerate(ids):
            if keep and (i == keep[-1] or np.linalg.norm(self.pts[i] - self.pts[keep[-1]]) < 1e-9):
                continue
            keep.append(i)
            kuv.append(uv[k] if uv else (0.5, 0.5))
        if len(keep) > 2 and (keep[0] == keep[-1] or np.linalg.norm(self.pts[keep[0]] - self.pts[keep[-1]]) < 1e-9):
            keep.pop(); kuv.pop()
        if len(keep) < 3:
            return
        q = [self.pts[i] for i in keep]
        c = np.cross(q[1] - q[0], q[2] - q[0])
        if len(keep) == 4:
            c = c + np.cross(q[2] - q[0], q[3] - q[0])
        if c @ R(out) < 0:
            keep, kuv = keep[::-1], kuv[::-1]
        self.faces.append((keep, tex, smooth, kuv, mat or self.materials.get(tex, "")))

    def grid(self, G, tex, O, wrap_cols=True, wrap_rows=False, smooth=True, uvf=None, mat=""):
        """A surface through rows of points (file axes); O is "out" at each point (array) or a function of a point."""
        G = np.asarray(G, float)
        n, m = G.shape[:2]
        ids = []
        for i in range(n):
            if np.ptp(G[i], axis=0).max() < 1e-9:
                k = self.addf(G[i][0])
                ids.append([k] * m)
            else:
                ids.append([self.addf(p) for p in G[i]])
        for i in range(n if wrap_rows else n - 1):
            ii = (i + 1) % n
            for j in range(m if wrap_cols else m - 1):
                jj = (j + 1) % m
                corners = [(i, j), (i, jj), (ii, jj), (ii, j)]
                pf = [G[a][b] for a, b in corners]
                if callable(O):
                    out = O(np.mean(pf, axis=0))
                else:
                    out = np.mean([O[a][b] for a, b in corners], axis=0)
                uv = [uvf(p) for p in pf] if uvf else None
                if uvf and wrap_cols and jj == 0:
                    uv = [uvf(p, seam=(b == 0)) for p, (a, b) in zip(pf, corners)]
                self.quad([ids[a][b] for a, b in corners], tex, out, smooth, uv, mat)
        return ids

    def revolve(self, profile, origin, axis, up, sides, tex, rmod=None, smooth=True, uvf=None, mat="", th0=0.0):
        """A surface of revolution; profile [(r, h)] runs so that its outside is on the right (r right, h up):
        out = (dh, -dr). rmod(r, h, theta) may change the radius by angle (ribs)."""
        a = unit(axis)
        U = np.asarray(up, float)
        U = unit(U - a * (U @ a))
        V = np.cross(a, U)
        prof = np.asarray(profile, float)
        k = len(prof)
        th = th0 + 2 * math.pi * np.arange(sides) / sides
        G = np.zeros((k, sides, 3))
        O = np.zeros((k, sides, 3))
        for i in range(k):
            d = prof[min(i + 1, k - 1)] - prof[max(i - 1, 0)]
            nr, nh = d[1], -d[0]
            for j, t in enumerate(th):
                rad = math.cos(t) * U + math.sin(t) * V
                r = prof[i][0] if rmod is None else rmod(prof[i][0], prof[i][1], t)
                G[i, j] = origin + a * prof[i][1] + rad * r
                O[i, j] = rad * nr + a * nh
        return self.grid(G, tex, O, smooth=smooth, uvf=uvf, mat=mat)

    def revolve_segments(self, segments, origin, axis, up, sides, tex, **kw):
        for seg in segments:
            if isinstance(seg, tuple) and isinstance(seg[1], str):
                self.revolve(seg[0], origin, axis, up, sides, seg[1], **kw)
            else:
                self.revolve(seg, origin, axis, up, sides, tex, **kw)

    def roundbox(self, centre, axis, up, half_len, half_w, half_h, tex, sides=24, power=8.0):
        """A box with rounded long edges: superellipse section along an axis, flat ends."""
        a, U = unit(axis), np.asarray(up, float)
        U = unit(U - a * (U @ a))
        V = np.cross(a, U)
        th = 2 * math.pi * (np.arange(sides) + 0.5) / sides
        sec = [(np.sign(math.cos(t)) * abs(math.cos(t)) ** (2 / power) * half_h,
                np.sign(math.sin(t)) * abs(math.sin(t)) ** (2 / power) * half_w) for t in th]
        c = np.asarray(centre, float)
        rows = []
        for h in (-half_len, half_len):
            rows.append([c + a * h + U * su + V * sv for su, sv in sec])
        G = np.array(rows)
        self.grid(G, tex, lambda p: p - (c + a * ((p - c) @ a)))
        for h, s in ((-half_len, -1), (half_len, 1)):
            cap = np.array([[c + a * h + U * su + V * sv for su, sv in sec], [c + a * h] * sides])
            self.grid(cap, tex, lambda p, s=s: a * s, smooth=False)

    def level(self, res, props=None, mass=None):
        P = np.array(self.pts) if self.pts else np.zeros((0, 3))
        faces = [f if len(f) == 5 else (f[0], f[1], f[2], None, "") for f in self.faces]
        smooth = np.zeros((len(P), 3))
        flat = []
        for ids, tex, is_smooth, uv, mat in faces:
            q = P[ids]
            c = np.cross(q[1] - q[0], q[2] - q[0])
            if len(ids) == 4:
                c = c + np.cross(q[2] - q[0], q[3] - q[0])
            if is_smooth:
                for i in ids:
                    smooth[i] += c
            flat.append(c / (np.linalg.norm(c) or 1.0))
        smooth /= np.maximum(np.linalg.norm(smooth, axis=1), 1e-12)[:, None]
        nrm, out = [], []
        for k, (ids, tex, is_smooth, uv, mat) in enumerate(faces):
            q = P[ids]
            if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) < 1e-13:
                continue
            corners = []
            for n_, i in enumerate(ids):
                o = smooth[i] if is_smooth else flat[k]
                nrm.append((-o[0], -o[2], -o[1]))
                u, v = uv[n_] if uv else (0.5, 0.5)
                corners.append((i, len(nrm) - 1, float(u), float(v)))
            out.append((corners, tex if isinstance(tex, str) else tex.decode(), mat))
        return dict(res=res, points=[(p[0], p[2], p[1]) for p in P], normals=nrm, faces=out,
                    weights=self.weights, props=props or {}, mass=mass)


def write(path, levels):
    """MLOD as p3d_skinned.write, with a mass array for a geometry level."""
    b = bytearray(b"MLOD" + struct.pack("<II", 257, len(levels)))
    for lv in levels:
        points, normals, faces = lv["points"], lv["normals"], lv["faces"]
        b += b"P3DM" + struct.pack("<6I", 28, 256, len(points), len(normals), len(faces), 0)
        for p in points:
            b += struct.pack("<3fI", p[0], p[1], p[2], 0)
        for n in normals:
            b += struct.pack("<3f", *n)
        for vs, tex, mat in faces:
            b += struct.pack("<I", len(vs))
            for j in range(4):
                b += struct.pack("<IIff", *(vs[j] if j < len(vs) else (0, 0, 0.0, 0.0)))
            b += struct.pack("<I", 0) + tex.encode("latin1") + b"\0" + mat.encode("latin1") + b"\0"
        b += b"TAGG"
        for sel, by_point in lv.get("weights", {}).items():
            blob = bytearray(len(points) + len(faces))
            for p, w in by_point.items():
                blob[p] = weight_byte(w)
            for f, (vs, tex, mat) in enumerate(faces):
                if all(blob[v[0]] for v in vs):
                    blob[len(points) + f] = 1
            b += b"\x01" + sel.encode("latin1") + b"\0" + struct.pack("<I", len(blob)) + blob
        if lv.get("mass") is not None:
            data = struct.pack("<%df" % len(points), *lv["mass"])
            b += b"\x01#Mass#\0" + struct.pack("<I", len(data)) + data
        for name, value in lv.get("props", {}).items():
            b += b"\x01#Property#\0" + struct.pack("<I", 128)
            b += name.encode("latin1").ljust(64, b"\0") + str(value).encode("latin1").ljust(64, b"\0")
        b += b"\x01#EndOfFile#\0" + struct.pack("<I", 0) + struct.pack("<f", lv["res"])
    Path(path).write_bytes(bytes(b))


RES_PROPS = {"autocenter": "0", "lodnoshadow": "1"}


def memory(points, bones=None):
    """A memory level: {name: point}; bones {name: bone} puts that point also in a bone's selection."""
    m = PModel()
    for name, p in points.items():
        i = m.addf(p)
        m.weights.setdefault(name, {})[i] = 1.0
        if bones and name in bones:
            m.weights.setdefault(bones[name], {})[i] = 1.0
    return m.level(1e15, {"autocenter": "0"})


# ==== the mask =====================================================================================================
# (B404: an adult mask, 131 x 105 mm over its cushion, more of a pear; before 116 x 96)
AY, K_PEAR = 0.0530, 0.38
_phi = np.linspace(0, 2 * math.pi, 721)
AX = 0.0400 / np.max(np.abs(np.sin(_phi) * (1 - K_PEAR * np.cos(_phi))))


def outline(phi):
    """The cushion tube's centre line seen from above: (x, y), phi 0 at the nose (+y), clockwise."""
    return np.array((AX * math.sin(phi) * (1 - K_PEAR * math.cos(phi)), AY * math.cos(phi)))


def inward(phi):
    e = 1e-4
    t = outline(phi + e) - outline(phi - e)
    n = np.array((t[1], -t[0]))
    return n / np.linalg.norm(n)


def contact_z(phi):
    """Height of the face under the cushion: higher at the nose bridge and chin than at the cheeks."""
    return 0.0045 * math.cos(2 * phi) + 0.0012 * math.cos(phi)


BVM_MATERIALS = {
    SILICONE: TEXPATH + "silicone.rvmat",
    CUSHION: TEXPATH + "cushion.rvmat",
    **{color: TEXPATH + "molded_plastic.rvmat" for color in (DOME, CONN, VALVE, INLET, NIPPLE)},
    FILM: TEXPATH + "reservoir_film.rvmat",
    FILM_LIMP: TEXPATH + "reservoir_film.rvmat",
}


def build_mask(q):
    m = PModel(BVM_MATERIALS)
    nphi = int(72 * q) // 4 * 4
    npsi = max(10, int(18 * q))
    phis = 2 * math.pi * np.arange(nphi) / nphi
    # cushion: a fat soft air cuff, wider than high, round the pear (B404: 25 x 20 mm; before 19 x 17, a thin ring)
    RH, RV = 0.0125, 0.0100
    G = np.zeros((nphi, npsi, 3)); O = np.zeros_like(G)
    for i, ph in enumerate(phis):
        c2 = outline(ph); n2 = inward(ph)
        C = np.array((c2[0], c2[1], contact_z(ph) + RV))
        out_h = -np.array((n2[0], n2[1], 0.0))
        for j in range(npsi):
            s = 2 * math.pi * j / npsi
            G[i, j] = C + out_h * RH * math.cos(s) + np.array((0, 0, 1.0)) * RV * math.sin(s)
            O[i, j] = G[i, j] - C
    m.grid(G, CUSHION, O, wrap_rows=True)

    # dome: from inside the cushion's top up to the collar under the connector
    a = MASK_AXIS
    w = np.array((0.0, a[2], -a[1]))                       # across the axis, toward the nose
    xh = np.array((1.0, 0, 0))
    Bc = MASK_PORT - a * (CONN_LEN + 0.003)                # bottom of the collar
    RCOL = 0.0145
    ns = max(6, int(16 * q))
    D = np.zeros((ns, nphi, 3))
    for j, ph in enumerate(phis):
        c2 = outline(ph); n2 = inward(ph)
        P0 = np.array((c2[0] + 0.0040 * n2[0], c2[1] + 0.0040 * n2[1], contact_z(ph) + 0.0175))
        rad = math.sin(ph) * xh + math.cos(ph) * w
        P1 = Bc + RCOL * rad
        L = 1.15 * np.linalg.norm(P1 - P0)
        # (rising steeper off the cushion and rounding in late: the bell of an adult mask's dome)
        T0 = unit(0.22 * np.array((n2[0], n2[1], 0)) + np.array((0, 0, 1.0))) * L * 1.15
        T1 = unit(-0.8 * rad + 0.6 * a) * L
        for i in range(ns):
            s = i / (ns - 1)
            h00, h10, h01, h11 = 2 * s**3 - 3 * s**2 + 1, s**3 - 2 * s**2 + s, -2 * s**3 + 3 * s**2, s**3 - s**2
            D[i, j] = h00 * P0 + h10 * T0 + h01 * P1 + h11 * T1
    M = np.array((0, 0.0, 0.016))
    gs = np.gradient(D, axis=0)
    gp = (np.roll(D, -1, axis=1) - np.roll(D, 1, axis=1))
    N = np.cross(gs, gp)
    N *= np.sign(np.sum(N * (D - M), axis=2))[..., None]
    N /= np.linalg.norm(N, axis=2)[..., None]
    m.grid(D, DOME, D - M)
    Din = D - 0.0016 * N
    m.grid(Din, DOME, M - Din)
    m.grid(np.array([D[0], Din[0]]), DOME, lambda p: np.array((0, 0, -1.0)))
    bore_bottom = np.array([Bc - 0.002 * a + 0.0075 * (math.sin(ph) * xh + math.cos(ph) * w) for ph in phis])
    m.grid(np.array([Din[-1], bore_bottom]), CONN, lambda p: -a)
    # the collar, the 22 mm connector (a slight taper), its top and its 15 mm bore
    top = CONN_LEN + 0.003
    segs = [
        [(RCOL, 0.0), (RCOL, 0.003)],
        [(RCOL, 0.003), (0.0111, 0.003)],
        [(0.0111, 0.003), (0.0109, top - 0.0015), (0.01065, top - 0.0003), (0.0102, top)],
        [(0.0102, top), (0.0075, top)],
        [(0.0075, top), (0.0075, -0.002)],
    ]
    m.revolve_segments(segs, Bc, a, w, int(40 * q) // 2 * 2, CONN, th0=0.0)
    # a hook ring round the collar's foot (the head-strap ring of an adult mask)
    m.revolve_segments([[(0.0142, -0.0005), (0.0185, -0.0005)], [(0.0185, -0.0005), (0.0190, 0.0008), (0.0185, 0.0021)],
                        [(0.0185, 0.0021), (0.0143, 0.0021)]], Bc, a, w, int(40 * q) // 2 * 2, CONN)
    # the cushion's inflation valve: a small white stem with a cap on the cuff's outside at the nose end
    vo = np.array((0.0, AY + RH * 0.80, contact_z(0.0) + RV * 1.55))
    va = unit(np.array((0.0, 0.75, 0.66)))
    m.revolve_segments([[(0.0024, -0.002), (0.0024, 0.0050)], [(0.0024, 0.0050), (0.0034, 0.0050)],
                        [(0.0034, 0.0050), (0.0034, 0.0072), (0.0028, 0.0080)], [(0.0028, 0.0080), (0.0, 0.0080)]],
                       vo, va, xh, max(8, int(14 * q)) // 2 * 2, COLLAR)
    for k in range(4):
        ang = math.pi / 4 + k * math.pi / 2
        rad = math.sin(ang) * xh + math.cos(ang) * w
        tip = Bc + a * 0.0008 + rad * 0.0228
        m.roundbox(Bc + a * 0.0008 + rad * 0.0200, rad, a, 0.0030, 0.0021, 0.0011, CONN, sides=12)
    return m


def mask_model():
    levels = [build_mask(1.0).level(1.0, RES_PROPS), build_mask(0.5).level(3.0, RES_PROPS),
              memory({"port": MASK_PORT, "port_axis": MASK_PORT + MASK_AXIS * 0.05})]
    write(OUT / "acme_pbvm_mask.p3d", levels)


# ==== the bag ======================================================================================================
_zf = np.linspace(BAG_Z0 - 0.01, BAG_Z0 + BAG_LEN + 0.01, 2001)


def _bag_raw(z):
    t = (z - BAG_Z0) / BAG_LEN
    rn = 0.0225 + (0.0190 - 0.0225) * smoothstep(t)
    u = np.clip((t - 0.07) / 0.86, 0, 1)
    belly = np.where((t > 0.07) & (t < 0.93), np.sin(math.pi * u) ** 0.55, 0.0)
    return rn + (BAG_RMAX - rn) * belly


def _gauss_smooth(y, sigma_pts):
    n = int(round(4 * sigma_pts))
    k = np.arange(-n, n + 1)
    ker = np.exp(-0.5 * (k / sigma_pts) ** 2)
    ker /= ker.sum()
    yp = np.pad(y, len(k) // 2, mode="edge")
    return np.convolve(yp, ker, mode="valid")


_dz = _zf[1] - _zf[0]
_rs = _gauss_smooth(_bag_raw(_zf), 0.0045 / _dz)
_rs *= BAG_RMAX / _rs.max()
RIB_U = [0.15 + 0.14 * k for k in range(6)]
RIB_Z = [BAG_Z0 + BAG_LEN * (0.07 + 0.86 * u) for u in RIB_U]


def bag_envelope(z):
    """The bag's radius without its ribs."""
    return np.interp(z, _zf, _rs)


def bag_r(z):
    r = bag_envelope(z)
    for zk in RIB_Z:
        r += 0.0024 * ((bag_envelope(zk) - 0.022) / (BAG_RMAX - 0.022)) ** 0.6 * math.exp(-((z - zk) / 0.0028) ** 2)
    r += 0.0012 * math.exp(-((z - (BAG_Z0 + 0.005)) / 0.002) ** 2)      # the bead at the valve end
    return r


def squeeze_dent(t, c, sn):
    """How much of SQUEEZE a point of the bag's skin goes in across (x): t along the body (0..1), c = |x| / r and
    sn = y / r round it. The pinch is on the upper third (thumb on one side, index and middle on the other, as a
    teabag is held, 2026-11-24): the thumb and the fingers close on each other over the bag's middle and upper sides,
    which go in fully (B402: before, the middle went in half, 9 mm, and the squeeze hardly showed); below the middle
    less, the bottom half as much."""
    t = np.clip(t, 0, 1)
    return (np.sin(np.pi * t) ** 2 * np.clip(c, 0, 1) ** 0.8 * np.clip(1.0 + 0.5 * np.asarray(sn), 0, 1))


def squeeze_weight(p):
    t = (p[2] - BAG_Z0) / BAG_LEN
    if t <= 0 or t >= 1:
        return 0.0
    r = bag_envelope(p[2])
    return float(squeeze_dent(t, abs(p[0]) / r, p[1] / r))


def path_bend(start, e0, straight0, d1, rb, length, n_neck, n_body):
    """Centre line: straight along e0, an arc of radius rb to d1, then straight along d1 for 'length'.
    Returns stations (s, point, tangent), s from the start, and s where the body begins."""
    e0, d1 = unit(e0), unit(d1)
    ang = math.acos(np.clip(e0 @ d1, -1, 1))
    nrm = unit(d1 - (d1 @ e0) * e0)
    st = []
    for k in range(n_neck):
        st.append((straight0 * k / n_neck, start + e0 * straight0 * k / n_neck, e0))
    Q1 = start + e0 * straight0
    na = max(4, int(ang / 0.15))
    for k in range(na):
        ph = ang * k / na
        st.append((straight0 + rb * ph, Q1 + rb * (math.sin(ph) * e0 + (1 - math.cos(ph)) * nrm),
                   math.cos(ph) * e0 + math.sin(ph) * nrm))
    s0 = straight0 + rb * ang
    Q2 = Q1 + rb * (math.sin(ang) * e0 + (1 - math.cos(ang)) * nrm)
    for k in range(n_body + 1):
        u = k / n_body
        u = 0.5 - 0.5 * math.cos(math.pi * u)      # closer stations at the two ends
        st.append((s0 + length * u, Q2 + d1 * length * u, d1))
    return st, s0


def loft(m, stations, half_w, half_t, sides, tex, disp=None, power=2.4, skin=0.0006):
    """A closed film bag round a centre line: superellipse sections, width across B, thickness across x.
    half_w/half_t(s, theta) -> metres; disp(s, b, p) -> displacement; both an outer and an inner skin, the open
    neck end joined by a band, the far end closed in a point."""
    A = np.array((1.0, 0, 0))
    outer, inner, cen = [], [], []
    for s, c, T in stations:
        B = unit(np.cross(T, A))
        ro, ri = [], []
        for j in range(sides):
            th = 2 * math.pi * j / sides
            cb, sa = math.cos(th), math.sin(th)
            fb = np.sign(cb) * abs(cb) ** (2 / power)
            fa = np.sign(sa) * abs(sa) ** (2 / power)
            W, Tk = half_w(s, th), half_t(s, th)
            p = c + B * W * fb + A * Tk * fa
            pi_ = c + B * max(0.0, W - skin) * fb + A * max(0.0, Tk - skin) * fa
            if disp is not None:
                d = disp(s, fb, p)
                p, pi_ = p + d, pi_ + d
            ro.append(p); ri.append(pi_)
        outer.append(ro); inner.append(ri); cen.append(c)
    outer, inner = np.array(outer), np.array(inner)
    C = np.array(cen)[:, None, :]
    m.grid(outer, tex, outer - C)
    m.grid(inner, tex, C - inner)
    m.grid(np.array([outer[0], inner[0]]), tex, lambda p: -stations[0][2])
    return outer


def reservoir_full(m, q):
    # straight on from the level bag's tail, sagging a little
    d = unit(np.array((0, -0.2, 1.0)))
    LB, RN = 0.300, 0.0122
    st, s0 = path_bend(np.array((0, 0, 0.277 + TAIL_D)), (0, 0, 1), 0.012, d, 0.022, LB, 3, int(44 * q))

    def env(s):
        tau = np.clip((s - s0) / LB, 0, 1)
        return tau, (max(0.0, 1 - abs(2 * tau - 1) ** 2.6)) ** 0.5

    def hw(s, th):
        tau, e = env(s)
        neck = RN * (1 - smoothstep(tau / 0.4))
        W = math.sqrt((0.068 * e) ** 2 + neck ** 2)
        fin = 0.004 * e * (math.exp(-(th / 0.10) ** 2) + math.exp(-((th - math.pi) / 0.10) ** 2)
                           + math.exp(-((th - 2 * math.pi) / 0.10) ** 2))
        wr = (0.022 * (1 - e) ** 1.5 * math.sin(9 * th + 40 * s) + 0.010 * math.sin(5 * th - 70 * s + 1.3)) * (1 - 0.6 * e)
        pleat = 0.0010 * math.sin(10 * th) * (1 - smoothstep(tau / 0.15))
        return W * (1 + wr) + fin + pleat

    def ht(s, th):
        tau, e = env(s)
        neck = RN * (1 - smoothstep(tau / 0.4))
        T = math.sqrt((0.058 * e) ** 2 + neck ** 2)
        wr = 0.020 * (1 - e) ** 1.5 * math.sin(7 * th - 33 * s + 0.4) * (1 - 0.6 * e)
        pleat = 0.0010 * math.sin(10 * th) * (1 - smoothstep(tau / 0.15))
        return T * (1 + wr) + pleat

    return loft(m, st, hw, ht, int(36 * q) // 2 * 2, FILM)


def reservoir_limp(m, q):
    LB, RN = 0.270, 0.0122
    # limp, it hangs down off the level bag's tail
    g = unit(np.array((0, -1.0, 0.35)))
    st, s0 = path_bend(np.array((0, 0, 0.277 + TAIL_D)), (0, 0, 1), 0.012, g, 0.03, LB, 3, int(50 * q))

    def tau_of(s):
        return np.clip((s - s0) / LB, 0, 1)

    def hw(s, th):
        tau = tau_of(s)
        e = (max(0.0, 1 - abs(1.15 * tau - 0.6) ** 3 / 0.064)) ** 0.5 if tau < 0.98 else 0.0
        e = min(1.0, e) * (1 - smoothstep((tau - 0.93) / 0.07))
        return math.sqrt((0.040 * (0.25 + 0.75 * e) * (1 - smoothstep((tau - 0.95) / 0.05))) ** 2
                         + (RN * (1 - smoothstep(tau / 0.12))) ** 2)

    def ht(s, th):
        tau = tau_of(s)
        return math.sqrt(0.0016 ** 2 + (RN * (1 - smoothstep(tau / 0.15))) ** 2) * (1 - 0.5 * smoothstep((tau - 0.95) / 0.05))

    A = np.array((1.0, 0, 0))
    Bg = unit(np.cross(g, A))

    def disp(s, b, p):
        tau = tau_of(s)
        amp = 0.0065 * smoothstep(tau / 0.18)
        da = amp * (0.55 * math.sin(23 * tau + 2.1 * b) + 0.35 * math.sin(41 * tau - 3.3 * b + 0.7)
                    + 0.10 * math.sin(67 * tau + 5.0 * b + 2.0) + 0.30 * math.sin(4 * b + 11 * tau))
        sway = 0.014 * math.sin(math.pi * 1.2 * tau) * smoothstep(tau / 0.3)
        db = 0.004 * math.sin(13 * tau + 0.5) * smoothstep(tau / 0.2) * b
        return A * (da + sway) + Bg * db

    return loft(m, st, hw, ht, int(28 * q) // 2 * 2, FILM_LIMP, disp=disp, power=2.0, skin=0.0007)


def build_bag(q):
    m = PModel(BVM_MATERIALS)
    Z, up = np.array((0, 0, 1.0)), np.array((0, 1.0, 0))
    O0 = np.zeros(3)
    sides = int(36 * q) // 2 * 2
    # the bag: frosted silicone, ribbed, an outer and an inner skin
    body0 = len(m.pts)
    nz = int(130 * q)
    zs = BAG_Z0 + BAG_LEN * np.linspace(0, 1, nz)
    outer = [(bag_r(z), z) for z in zs]
    inner = [(bag_r(z) - 0.0015, z) for z in zs[::-1]]
    m.revolve_segments([[(outer[0][0] - 0.0015, BAG_Z0), (outer[0][0], BAG_Z0)], outer,
                        [(outer[-1][0], zs[-1]), (outer[-1][0] - 0.0015, zs[-1])], inner],
                       O0, Z, up, sides, SILICONE)
    body1 = len(m.pts)
    # the tail inlet valve, its reservoir spigot and the green oxygen nipple
    tz = lambda seg: [(r, z + TAIL_D) for r, z in seg]          # (heights as on the first, 200 mm bag)
    m.revolve_segments([tz(seg) for seg in (
        [(0.0172, 0.234), (0.0172, 0.2425), (0.0198, 0.2430), (0.0203, 0.2460), (0.0203, 0.2620), (0.0196, 0.2670),
         (0.0165, 0.2710), (0.0128, 0.2735), (0.0108, 0.2740)],
        [(0.0108, 0.2740), (0.0108, 0.2840), (0.0117, 0.2855), (0.0117, 0.2875), (0.0104, 0.2890), (0.0104, 0.2920)],
        [(0.0104, 0.2920), (0.0080, 0.2920)],
        [(0.0080, 0.2920), (0.0080, 0.2800)],
    )], O0, Z, up, sides, INLET)
    m.revolve(tz([(0.0080, 0.2800), (0.0, 0.2800)]), O0, Z, up, sides, DARK)
    no, nx = np.array((0.017, 0, 0.255 + TAIL_D)), np.array((1.0, 0, 0))
    ns = max(10, int(18 * q))
    prof = [(0.0058, 0.0), (0.0058, 0.0080), (0.0045, 0.0095), (0.0030, 0.0110), (0.0030, 0.0180)]
    for a0 in (0.0180, 0.0235, 0.0290):
        prof += [(0.0037, a0 + 0.0045), (0.0030, a0 + 0.0048)]
    m.revolve_segments([prof + [(0.0030, 0.0338)], [(0.0030, 0.0338), (0.0030, 0.0345), (0.0026, 0.0350), (0.0016, 0.0350)],
                        [(0.0016, 0.0350), (0.0016, 0.0280)]], no, nx, up, ns, NIPPLE)
    m.revolve([(0.0016, 0.0280), (0.0, 0.0280)], no, nx, up, ns, DARK)
    m.revolve_segments([tz(seg) for seg in ([(0.0122, 0.2780), (0.0138, 0.2780)], [(0.0138, 0.2780), (0.0141, 0.2795),
                        (0.0141, 0.2835), (0.0138, 0.2850)], [(0.0138, 0.2850), (0.0122, 0.2850)])], O0, Z, up, sides, COLLAR)
    # the reservoir, inflated (res_full) and collapsed (res_flat)
    full0 = len(m.pts)
    reservoir_full(m, q)
    full1 = len(m.pts)
    reservoir_limp(m, q)
    flat1 = len(m.pts)
    P = np.array([m.filept(i) for i in range(len(m.pts))])
    cv = float(np.max(np.abs(P[full0:full1, 0])))
    W = {k: {} for k in ("pbvm_root", "squeeze_l", "squeeze_r", "res_full", "res_vp", "res_vn", "res_flat")}
    for i, p in enumerate(P):
        if body0 <= i < body1:
            w = squeeze_weight(p)
            if w > 0.002:
                W["squeeze_l" if p[0] < 0 else "squeeze_r"][i] = w
            if w < 0.998:
                W["pbvm_root"][i] = 1 - w
        elif full0 <= i < full1:
            w = min(1.0, abs(p[0]) / cv)
            if w > 0.002:
                W["res_vp" if p[0] > 0 else "res_vn"][i] = w
            if w < 0.998:
                W["res_full"][i] = 1 - w
        elif full1 <= i < flat1:
            W["res_flat"][i] = 1.0
        else:
            W["pbvm_root"][i] = 1.0
    shift = R(ELBOW_SHIFT)
    for i in range(len(m.pts)):
        m.pts[i] = m.pts[i] + shift
    e0 = len(m.pts)
    housing(m, q)
    for i in range(e0, len(m.pts)):
        W["pbvm_root"][i] = 1.0
    m.weights = W
    return m, cv


def tube_along(m, st, r, tex, sides, sign=1):
    """A round tube of radius r along a centre line [(s, point, tangent)] that lies in the y-z plane."""
    A = np.array((1.0, 0, 0))
    rings, cen = [], []
    for _, c, T in st:
        B = unit(np.cross(T, A))
        rings.append([c + r * (math.cos(2 * math.pi * j / sides) * B + math.sin(2 * math.pi * j / sides) * A)
                      for j in range(sides)])
        cen.append(c)
    rings = np.array(rings)
    m.grid(rings, tex, (rings - np.array(cen)[:, None, :]) * sign)


def housing(m, q):
    """The patient valve as on the Pocket BVM in use (the user's photos): a clear housing on the end of the level bag,
    along its axis (+z) round the point ELBOW_H over the origin, its outer end (-z) a notched rim round the orange
    valve; its short side port (the right angle) points straight down (-y) into the mask's 22 mm connector at the
    origin; the bag's silicone neck runs on from the housing into the bag's body."""
    sides = max(16, int(40 * q)) // 2 * 2
    Y, Zu = np.array((0, 1.0, 0)), np.array((0, 0, 1.0))
    C = np.array((0.0, ELBOW_H, 0.0))
    z0, z1 = -0.021, 0.012                         # the housing's outer end and its end at the bag's neck
    # the housing's wall along the bag's axis; twelve notches round the outer rim
    notch = lambda r, h, t: r - (0.0016 if (h < z0 + 0.008 and math.cos(12 * t) > 0.55) else 0.0)
    m.revolve([(0.0180, z0), (0.0192, z0 + 0.001), (0.0192, z0 + 0.008), (0.0170, z0 + 0.009), (0.0170, z1)],
              C, Zu, Y, sides, CONN, rmod=notch)
    # the outer end: the rim's face, and inside it the orange valve seen face on
    m.revolve([(0.0125, z0 + 0.003), (0.0125, z0), (0.0180, z0)], C, Zu, Y, sides, CONN)
    m.revolve([(0.0124, z0 + 0.006), (0.0124, z0 + 0.003)], C, Zu, Y, sides, DUCK)
    m.revolve([(0.0, z0 + 0.006), (0.0124, z0 + 0.006)], C, Zu, Y, sides, DUCK)
    m.revolve([(0.0040, z0 + 0.0062), (0.0040, z0 + 0.010), (0.0, z0 + 0.011)], C, Zu, Y, sides, DUCK)
    # the orange ring inside the clear wall, toward the bag
    m.revolve([(0.0155, z1 - 0.010), (0.0155, z1 - 0.004)], C, Zu, Y, sides, DUCK)
    # the side port: from the housing's underside straight down over the mask's connector (its foot at -0.012)
    ps = max(12, int(28 * q)) // 2 * 2
    foot = -0.012
    m.revolve([(0.0136, foot), (0.0136, ELBOW_H - 0.010)], np.zeros(3), Y, Zu, ps, CONN)
    m.revolve([(0.0113, ELBOW_H - 0.010), (0.0113, foot), (0.0136, foot)], np.zeros(3), Y, Zu, ps, VALVE)
    m.revolve_segments([[(0.0136, foot + 0.004), (0.0150, foot + 0.004)], [(0.0150, foot + 0.004), (0.0150, foot + 0.009)],
                        [(0.0150, foot + 0.009), (0.0136, foot + 0.010)]], np.zeros(3), Y, Zu, ps, CONN)
    # the bag's neck, from the housing into the bag's body
    m.revolve([(0.0168, z1 - 0.002), (0.0172, z1 + 0.006), (0.0190, BAG_Z0 + 0.002)], C, Zu, Y, sides, SILICONE)


def bag_model():
    hi, cv = build_bag(1.0)
    lo, cv_lo = build_bag(0.5)
    # No memory points in the bones: binarize then reports "Subskeleton index out of range" for the memory LOD.
    mem = memory({
        "o2_inlet": O2_INLET,
        "squeeze_axis_b": (0, 0, BAG_Z0 + BAG_LEN / 2) + ELBOW_SHIFT,
        "squeeze_axis_e": (SQUEEZE, 0, BAG_Z0 + BAG_LEN / 2) + ELBOW_SHIFT,
        "res_axis_b": (0, 0, 0.30 + TAIL_D) + ELBOW_SHIFT, "res_axis_e": (cv, 0, 0.30 + TAIL_D) + ELBOW_SHIFT,
    })
    write(OUT / "acme_pbvm_bag.p3d", [hi.level(1.0, RES_PROPS), lo.level(3.0, RES_PROPS), mem])
    return cv, cv_lo


# ==== the canister =================================================================================================
def build_canister(q):
    m = PModel()
    Y, X = np.array((0, 1.0, 0)), np.array((0, 0, 1.0))
    O0 = np.zeros(3)
    sides = int(96 * q) // 4 * 4
    ribs = 40
    lid_sides = ribs * (5 if q >= 1 else 3)
    body = [(0.0570, y) for y in np.arange(0.0035, 0.0370, 0.0008 if q >= 1 else 0.0016)] + [(0.0570, 0.0370)]
    body = [(r + 0.0011 * (math.exp(-((y - 0.012) / 0.0012) ** 2) + math.exp(-((y - 0.028) / 0.0012) ** 2)), y) for r, y in body]
    m.revolve_segments([
        [(0.0, 0.0015), (0.0480, 0.0015), (0.0495, 0.0003), (0.0545, 0.0), (0.0562, 0.0010), (0.0570, 0.0035)],
        body,
        [(0.0570, 0.0370), (0.0566, 0.0380), (0.0560, 0.0385)],
        [(0.0560, 0.0385), (0.0577, 0.0385)],
    ], O0, Y, X, sides, OD)

    def rib(r, h, th):
        fade = smoothstep((h - 0.0395) / 0.002) * smoothstep((0.0605 - h) / 0.002)
        return r + 0.0011 * fade * (0.5 + 0.5 * math.cos(ribs * th)) ** 2.5
    lid = [(0.0577, h) for h in np.linspace(0.0385, 0.0615, 16 if q >= 1 else 8)]
    m.revolve(lid, O0, Y, X, lid_sides, OD_LID, rmod=rib)
    m.revolve_segments([
        [(0.0577, 0.0615), (0.0573, 0.0637), (0.0561, 0.0648), (0.0540, 0.0650)],
        [(0.0540, 0.0650), (0.0505, 0.0650), (0.0500, 0.0644)],
    ], O0, Y, X, lid_sides, OD_LID)
    RL = 0.0500

    def uv(p, seam=False):
        return (0.5 + p[0] / (2 * RL), 0.5 - p[2] / (2 * RL))
    m.revolve([(RL, 0.0644), (0.0, 0.0644)], O0, Y, X, sides, LABEL, uvf=uv, smooth=False)
    return m


def canister_geometry():
    m = PModel()
    m.revolve_segments([[(0.0, 0.0), (0.057, 0.0)], [(0.057, 0.0), (0.057, 0.065)], [(0.057, 0.065), (0.0, 0.065)]],
                       np.zeros(3), (0, 1.0, 0), (0, 0, 1.0), 16, col(0.2, 0.2, 0.2), smooth=False)
    n = len(m.pts)
    m.weights = {"Component01": {i: 1.0 for i in range(n)}}
    return m.level(1e13, {"autocenter": "0"}, mass=[0.4 / n] * n)


def canister_model():
    write(OUT / "acme_pbvm_canister.p3d",
          [build_canister(1.0).level(1.0, RES_PROPS), build_canister(0.5).level(3.0, RES_PROPS), canister_geometry()])


# ==== the D cylinder ===============================================================================================
CYL_R = 0.0555


def build_dcyl(q):
    m = PModel()
    O = np.array((0, CYL_R, 0.0))
    Z, Y, X = np.array((0, 0, 1.0)), np.array((0, 1.0, 0)), np.array((1.0, 0, 0))
    sides = int(48 * q) // 4 * 4
    sh = [(0.0150 + 0.0405 * math.cos(t), 0.145 + 0.060 * math.sin(t)) for t in np.linspace(0, math.pi / 2, int(14 * q) + 2)]
    m.revolve_segments([
        ([(0.0, -0.2085), (0.0350, -0.2088), (0.0450, -0.2096), (0.0500, -0.2100), (0.0535, -0.2085), (0.0550, -0.2060),
          (0.0555, -0.2020)], ALU),
        ([(0.0555, -0.2020), (0.0555, 0.1350)], ALU),
        ([(0.0555, 0.1350), (0.0555, 0.1450)] + sh[1:], O2GREEN),
        ([(0.0150, 0.2050), (0.0150, 0.2125)], ALU),
        ([(0.0150, 0.2125), (0.0120, 0.2125)], ALU),
    ], O, Z, Y, sides, ALU)
    # the cylinder's label: OXYGEN on white, round the upper side of the body
    th_half = math.radians(55)
    nth, nzl = int(20 * q) + 2, 3
    rows = []
    for zz in np.linspace(-0.090, 0.060, nzl):
        rows.append([O + Z * zz + (Y * math.cos(t) + X * math.sin(t)) * (CYL_R + 0.0002)
                     for t in np.linspace(-th_half, th_half, nth)])
    G = np.array(rows)

    def uvl(p, seam=False):
        d = p - O
        t = math.atan2(d[0], d[1])
        return (0.5 + t / (2 * th_half), 0.5 - (d[2] + 0.015) / 0.150)
    m.grid(G, CYLLABEL, lambda p: np.array((p[0], p[1] - CYL_R, 0.0)), wrap_cols=False, uvf=uvl)
    # post valve
    m.revolve_segments([[(0.0120, 0.2125), (0.0120, 0.2220)], [(0.0120, 0.2220), (0.0, 0.2220)]], O, Z, Y, sides, CHROME)
    m.roundbox(O + Z * 0.2400, Z, Y, 0.0180, 0.0135, 0.0135, CHROME, sides=int(28 * q))
    # regulator: body on the outlet side (+x), the yoke over the valve, the T-handle opposite
    rb = O + np.array((0.034, 0.004, 0.240))
    m.roundbox(rb, Z, Y, 0.0200, 0.0190, 0.0210, ALU_DULL, sides=int(32 * q))
    m.roundbox(O + np.array((-0.003, 0, 0.2635)), X, Y, 0.0230, 0.0045, 0.0080, ALU_DULL, sides=int(20 * q))
    m.roundbox(O + np.array((-0.022, 0, 0.2440)), Z, Y, 0.0240, 0.0040, 0.0080, ALU_DULL, sides=int(20 * q))
    ts = max(8, int(16 * q))
    m.revolve_segments([[(0.0040, 0.0), (0.0040, 0.0150)], [(0.0040, 0.0150), (0.0, 0.0150)]],
                       O + np.array((-0.026, 0, 0.240)), -X, Y, ts, STEEL)
    m.revolve_segments([[(0.0, 0.0), (0.0040, 0.0)], [(0.0040, 0.0), (0.0048, 0.004), (0.0048, 0.032), (0.0040, 0.036)],
                        [(0.0040, 0.036), (0.0, 0.036)]], O + np.array((-0.043, 0, 0.222)), Z, Y, ts, STEEL)
    # the gauge on top: bezel, dial, lens
    gc = O + np.array((0.034, 0.004 + 0.0210, 0.236))
    gs = int(36 * q)
    m.revolve_segments([[(0.0, 0.0), (0.0165, 0.0)], [(0.0165, 0.0), (0.0172, 0.003), (0.0172, 0.0095), (0.0165, 0.0105)],
                        [(0.0165, 0.0105), (0.0150, 0.0105), (0.0148, 0.0095)]], gc, Y, Z, gs, CHROME)
    GR = 0.0148

    def uvg(p, seam=False):
        d = p - gc
        return (0.5 + d[2] / (2 * GR), 0.5 + d[0] / (2 * GR))     # read from the +x side, where it faces
    m.revolve([(GR, 0.0080), (0.0, 0.0080)], gc, Y, Z, gs, GAUGE, uvf=uvg, smooth=False)
    m.revolve([(GR, 0.0093), (0.0, 0.0096)], gc, Y, Z, gs, GLASS)
    # the flow selector knob on the end, ribbed, numbers on its face
    kc = O + np.array((0.034, 0.0105, 0.260))
    KR = 0.0155

    def krib(r, h, th):
        return r + (0.0007 * (0.5 + 0.5 * math.cos(24 * th)) ** 2 if 0.001 < h < 0.010 else 0.0)
    m.revolve([(KR, 0.0), (KR, 0.0035), (KR, 0.0070), (KR, 0.0105), (KR - 0.0007, 0.0110)], kc, Z, Y, int(96 * q), BLACK,
              rmod=krib)

    def uvk(p, seam=False):
        d = p - kc
        return (0.5 - d[0] / (2 * KR), 0.5 - d[1] / (2 * KR))     # read from in front of it (+z)
    m.revolve([(KR - 0.0007, 0.0110), (0.0, 0.0112)], kc, Z, Y, gs, KNOB, uvf=uvk, smooth=False)
    # the barbed outlet below it
    bo = O2_BARB - Z * 0.024
    prof = [(0.0055, 0.0), (0.0055, 0.0040), (0.0040, 0.0050), (0.0030, 0.0060), (0.0030, 0.0090)]
    for a0 in (0.0090, 0.0140, 0.0190):
        prof += [(0.0036, a0 + 0.0042), (0.0030, a0 + 0.0045)]
    m.revolve_segments([prof + [(0.0030, 0.0235)], [(0.0030, 0.0235), (0.0026, 0.0240), (0.0015, 0.0240)],
                        [(0.0015, 0.0240), (0.0015, 0.0180)]], bo, Z, Y, max(10, int(18 * q)), BRASS)
    m.revolve([(0.0015, 0.0180), (0.0, 0.0180)], bo, Z, Y, max(10, int(18 * q)), DARK)
    return m


def dcyl_model():
    write(OUT / "acme_o2_dcyl.p3d", [build_dcyl(1.0).level(1.0, RES_PROPS), build_dcyl(0.5).level(3.0, RES_PROPS),
                                     memory({"o2_barb": O2_BARB})])


# ==== the tubing segment ===========================================================================================
def build_tube(sides):
    m = PModel()
    Y, Z = np.array((0, 1.0, 0)), np.array((0, 0, 1.0))
    m.revolve([(0.0035, 0.0), (0.0035, SEGMENT)], np.zeros(3), Y, Z, sides, TUBE)
    m.revolve([(0.0025, SEGMENT), (0.0025, 0.0)], np.zeros(3), Y, Z, sides, TUBE)
    m.weights = {"rope": {i: 1.0 for i in range(len(m.pts))}}
    return m


def tube_model():
    write(OUT / "acme_o2_tube_segment.p3d", [build_tube(10).level(1.0, RES_PROPS), build_tube(6).level(3.0, RES_PROPS),
                                             memory({"seg_start": (0, 0, 0), "seg_end": (0, SEGMENT, 0)})])


# ==== pictures =====================================================================================================
def _font(size, bold=True, italic=False):
    from PIL import ImageFont
    name = {(True, False): "arialbd.ttf", (True, True): "arialbi.ttf", (False, False): "arial.ttf",
            (False, True): "ariali.ttf"}[(bold, italic)]
    try:
        return ImageFont.truetype("C:/Windows/Fonts/" + name, size)
    except OSError:
        return ImageFont.load_default()


def _centre_text(d, xy, text, font, fill):
    l, t, r, b = d.textbbox((0, 0), text, font=font)
    d.text((xy[0] - (r - l) / 2 - l, xy[1] - (b - t) / 2 - t), text, font=font, fill=fill)


# Half the colour that is to be seen (white shows as white at about 128).
P_WHITE, P_RED, P_INK, P_GREEN = (128, 127, 122), (112, 16, 14), (22, 22, 22), (10, 70, 30)


def picture_label():
    from PIL import Image, ImageDraw
    n = 1024
    im = Image.new("RGB", (n, n), (42, 43, 27))
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((4, 4, n - 4, n - 4), fill=P_RED)
    d.ellipse((46, 46, n - 46, n - 46), fill=P_WHITE)
    d.rectangle((46, 418, n - 46, 604), fill=P_RED)
    d.ellipse((46, 46, n - 46, n - 46), outline=P_RED, width=6)
    _centre_text(d, (c, 512), "pocket BVM", _font(150, True, True), P_WHITE)
    _centre_text(d, (c, 300), "Manual Resuscitator", _font(64, True), P_RED)
    _centre_text(d, (c, 372), "with O2 reservoir", _font(44, False), P_INK)
    _centre_text(d, (c, 690), "Adult size", _font(80, True), P_RED)
    _centre_text(d, (c, 772), "Single patient use - Latex free", _font(36, False), P_INK)
    _centre_text(d, (c, 830), "TWIST TO OPEN", _font(34, True), P_INK)
    # the twist arrow
    d.arc((112, 112, n - 112, n - 112), 238, 298, fill=P_RED, width=14)
    end, rr = math.radians(298), (n - 224) / 2
    ex, ey = c + rr * math.cos(end), c + rr * math.sin(end)
    tx, ty = -math.sin(end), math.cos(end)
    d.polygon([(ex + 34 * tx, ey + 34 * ty), (ex + 20 * ty, ey - 20 * tx), (ex - 20 * ty, ey + 20 * tx)], fill=P_RED)
    for k in range(5):
        x = 330 + k * 90
        d.rectangle((x, 880, x + 60, 892), fill=P_INK)
    return im


def picture_gauge():
    from PIL import Image, ImageDraw
    n = 512
    im = Image.new("RGB", (n, n), (120, 120, 118))
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((6, 6, n - 6, n - 6), fill=P_WHITE)
    a0, a1 = 225.0, -45.0              # 0 at lower left, 4000 psi at lower right, clockwise
    # PIL angles: 0 at 3 o'clock, clockwise; our dial angle measured counter-clockwise from 3 o'clock
    def pt(angle_ccw, r):
        return (c + r * math.cos(math.radians(angle_ccw)), c - r * math.sin(math.radians(angle_ccw)))
    def arc_band(f0, f1, colour, r0, r1):
        for f in np.linspace(f0, f1, 80):
            ang = a0 + (a1 - a0) * f
            d.line([pt(ang, r0), pt(ang, r1)], fill=colour, width=6)
    arc_band(0.0, 0.125, P_RED, 170, 200)
    arc_band(0.45, 0.80, P_GREEN, 170, 200)
    for k in range(41):
        f = k / 40
        ang = a0 + (a1 - a0) * f
        r0 = 168 if k % 5 == 0 else 186
        d.line([pt(ang, r0), pt(ang, 208)], fill=P_INK, width=6 if k % 5 == 0 else 3)
        if k % 10 == 0:
            _centre_text(d, pt(ang, 130), str(k * 100 // 1), _font(34, True), P_INK)
    _centre_text(d, (c, c + 70), "PSI x 100", _font(28, False), P_INK)
    _centre_text(d, (c, c - 70), "OXYGEN", _font(40, True), P_GREEN)
    _centre_text(d, (c, c + 150), "USE NO OIL", _font(24, True), P_RED)
    ang = a0 + (a1 - a0) * 0.55
    d.line([pt(ang + 180, 30), pt(ang, 185)], fill=P_INK, width=9)
    d.ellipse((c - 18, c - 18, c + 18, c + 18), fill=P_INK)
    return im


def picture_knob():
    from PIL import Image, ImageDraw
    n = 512
    im = Image.new("RGB", (n, n), (8, 8, 8))
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse((30, 30, n - 30, n - 30), fill=(14, 14, 14))
    vals = ["0", ".5", "1", "2", "3", "4", "6", "8", "10", "15", "25"]
    for k, v in enumerate(vals):
        ang = math.radians(90 - k * 360 / len(vals))
        _centre_text(d, (c + 180 * math.cos(ang), c - 180 * math.sin(ang)), v, _font(44, True), P_WHITE)
    d.rounded_rectangle((c - 22, c - 130, c + 22, c + 130), radius=18, fill=(30, 30, 30))
    _centre_text(d, (c, c + 60), "LPM", _font(36, True), P_WHITE)
    d.polygon([(c, 60 - 30), (c - 18, 30 + 26), (c + 18, 30 + 26)], fill=P_WHITE)
    return im


def picture_cylinder_label():
    from PIL import Image, ImageDraw
    w, h = 1024, 1024
    im = Image.new("RGB", (w, h), P_WHITE)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, 120), fill=P_GREEN)
    _centre_text(d, (w / 2, 60), "MEDICAL GAS", _font(78, True), P_WHITE)
    _centre_text(d, (w / 2, 300), "OXYGEN", _font(210, True), P_GREEN)
    _centre_text(d, (w / 2, 450), "COMPRESSED, USP  UN1072", _font(60, True), P_INK)
    for k in range(7):
        y = 540 + k * 50
        d.rectangle((90, y, w - 90 - (k % 3) * 120, y + 18), fill=(70, 70, 68))
    # the oxidizer diamond
    cx, cy, r = w - 170, 880, 110
    d.polygon([(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)], fill=(120, 108, 18), outline=P_INK)
    _centre_text(d, (cx, cy + 40), "5.1", _font(40, True), P_INK)
    d.polygon([(cx - 150 - r, cy), (cx - 150, cy - r), (cx - 150 + r, cy), (cx - 150, cy + r)], fill=P_GREEN, outline=P_INK)
    _centre_text(d, (cx - 150, cy + 40), "2", _font(40, True), P_WHITE)
    d.rectangle((0, h - 40, w, h), fill=P_GREEN)
    return im


def pictures():
    hemtt = shutil.which("hemtt")
    DATA.mkdir(parents=True, exist_ok=True)
    made = {"pbvm_label_co": picture_label(), "o2_gauge_co": picture_gauge(), "o2_knob_co": picture_knob(),
            "o2_label_co": picture_cylinder_label()}
    with tempfile.TemporaryDirectory() as tmp:
        for name, im in made.items():
            png = Path(tmp) / (name + ".png")
            im.save(png)
            paa = DATA / (name + ".paa")
            if hemtt is None:
                print("hemtt not found: %s.paa not made" % name)
                continue
            if paa.exists():
                paa.unlink()                    # hemtt does not overwrite
            subprocess.run([hemtt, "utils", "paa", "convert", str(png), str(paa)], check=True,
                           stdout=subprocess.DEVNULL)
            print("wrote", paa.relative_to(ROOT))
    return made


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if "--no-pictures" not in sys.argv:
        pictures()
    mask_model()
    cv, _ = bag_model()
    canister_model()
    # acme_o2_dcyl.p3d is the Ventway's own cylinder now: tools/build_o2_cylinder_from_ventway.py
    tube_model()
    print("mask port", MASK_PORT, "axis", MASK_AXIS.round(4))
    print("bag o2_inlet", O2_INLET, "reservoir thickness axis length", round(cv, 4))
    print("cylinder o2_barb", O2_BARB, "tube segment +y 0 ..", SEGMENT)


if __name__ == "__main__":
    main()
