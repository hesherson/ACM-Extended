"""The back panel (B1) with its stitch rows, and the grab handle (B2).

    python tools/talon_bag/parts/back.py        writes work/parts/back.png
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import layout as L                                   # noqa: E402
from tbl import geo as G                             # noqa: E402


# The soft top (no plate, SPEC 6 "Back panel") across the panel: how far its top edge stands toward +D (in toward
# the litter) at |A|, per side. It is pushed OUT (-D) where the litter's rear pole caps stand behind it (collars at
# A +-72, 6 mm from the panel's outer plane: the adjuster straps pass between them and the panel), dips in a little
# between the handle's ends, and is straight across each sewn handle end (A 35..67: webbing and panel are one
# there). Straight between the knots; the panel's grid has a line on every knot.
SOFT_KNOTS = (0.0, 0.020, 0.035, 0.067, 0.092, 0.100)
SOFT_D = {1: (0.0008, 0.0004, 0.0001, -0.0012, -0.0013, -0.0006),
          -1: (0.0008, 0.0006, 0.0003, -0.0012, -0.0012, -0.0003)}
TOP_ROLL = 0.0021         # the turned top edge rolls over with this radius (SPEC 2.1 B1: "top edge turned")


def panel_shape(a, h):
    """The panel's outer face (the wearer's side): flat and taut on its two plates, a faint valley along the centre
    seam; the top PANEL_SOFT_TOP has no plate: it waves a little (see SOFT_D), sags between the handle ends and
    droops at the corners."""
    a, h = np.asarray(a, float), np.asarray(h, float)
    t = np.clip((h - (L.PANEL_H - L.PANEL_SOFT_TOP)) / L.PANEL_SOFT_TOP, 0.0, 1.0) ** 2
    d = 0.0013 * (1.0 - np.abs(a) / L.HALF_W)                               # the crease: 1.3 mm deep at the seam
    soft = np.where(a >= 0, np.interp(np.abs(a), SOFT_KNOTS, SOFT_D[1]), np.interp(np.abs(a), SOFT_KNOTS, SOFT_D[-1]))
    d = d + t * soft
    sag = 0.0030 * np.cos(np.clip(a / L.HANDLE_END_A, -1, 1) * math.pi / 2) ** 2      # between the handle ends
    droop = 0.0040 * np.clip((np.abs(a) - 0.088) / 0.012, 0.0, 1.0) ** 2              # the corners outside the straps
    free = np.clip((np.abs(np.abs(a) - L.HANDLE_END_A) - L.HANDLE_W / 2 - 0.0005) / 0.003, 0.0, 1.0)   # 0 under a handle end
    ripple = 0.0005 * free * np.sin(a * 2 * math.pi / 0.021) * np.exp(-((h - L.ROW_TOP_HEM) / 0.006) ** 2)
    return np.stack([a, d + ripple, h - t * (sag + droop)], -1)


def panel_normal(a, h, e=2e-4):
    """The outer face's out direction (toward the wearer) at (a, h)."""
    da = panel_shape(np.asarray(a, float) + e, h) - panel_shape(np.asarray(a, float) - e, h)
    dh = panel_shape(a, np.asarray(h, float) + e) - panel_shape(a, np.asarray(h, float) - e)
    return G.unit(np.cross(da, dh))


def _band(g, rails, mat, outward, v_scale=1.0):
    """Faces between rails (lines of the same number of points, side by side), facing outward; uv: length along
    the first rail, length across."""
    R = [np.asarray(r, float) for r in rails]
    s = G.arclen(R[0])
    across = np.r_[0.0, np.cumsum([np.linalg.norm(b - a, axis=1).mean() for a, b in zip(R[:-1], R[1:])])] * v_scale
    ids = [g.vs(r) for r in R]
    nq = np.cross(R[0][1] - R[0][0], R[1][0] - R[0][0])
    flip = float(nq @ np.asarray(outward, float)) < 0                       # (rail 0 -> rail 1 is then the wrong way)
    for j in range(len(R) - 1):
        for i in range(len(s) - 1):
            q = (ids[j][i], ids[j][i + 1], ids[j + 1][i + 1], ids[j + 1][i])
            uv = ((s[i], across[j]), (s[i + 1], across[j]), (s[i + 1], across[j + 1]), (s[i], across[j + 1]))
            if flip:
                q, uv = q[::-1], tuple((-u, v) for u, v in uv[::-1])
            g.face(q, uv, mat)


def panel():
    g = G.Geo("panel")
    knots = [k for k in SOFT_KNOTS if 0.0 < k < L.HALF_W]
    a = np.unique(np.round(np.r_[np.linspace(-L.HALF_W, L.HALF_W, 21), -0.003, 0.003, -0.094, 0.094, -0.097, 0.097,
                                 knots, [-k for k in knots]], 6))
    a = a[np.r_[True, np.diff(a) > 0.0019]]                                 # (no slivers beside a knot)
    # (on its plates the face is straight up and down: lines are only needed where the soft top starts to move)
    h = np.unique(np.r_[np.linspace(0.0, L.PANEL_H - 0.050, 6), np.linspace(L.PANEL_H - 0.050, L.PANEL_H, 11)])
    sh = G.Sheet(g, panel_shape, a, h, "cordura_taut", thick=L.PANEL_T, back_mat="cordura_in", back_small=False, edges=False)
    # the edges: bottom and sides cut square (they are in the seams); the top edge is turned and rolls over
    U, V = np.meshgrid(a, h, indexing="ij")
    F = sh.at(U, V)
    B = F - sh.normals(U, V) * L.PANEL_T
    _band(g, [F[:, 0], B[:, 0]], "cordura_taut", (0, 0, -1))
    _band(g, [F[0, :], B[0, :]], "cordura_taut", (-1, 0, 0))
    _band(g, [F[-1, :], B[-1, :]], "cordura_taut", (1, 0, 0))
    mid, half = 0.5 * (F[:, -1] + B[:, -1]), 0.5 * (B[:, -1] - F[:, -1])
    up = np.array([0.0, 0.0, 1.0])
    rails = [mid - half * math.cos(th) + up * (TOP_ROLL * math.sin(th)) for th in np.linspace(0.0, math.pi, 6)]
    _band(g, rails, "cordura_taut", (0, 0, 1))
    W = L.HALF_W - 0.0015
    sh.line(-W, L.ROW_TOP_HEM, W, L.ROW_TOP_HEM)                            # top hem
    for r in L.ROW_DOUBLE:
        sh.line(-W, r, W, r)
    sh.line(-W, L.ROW_SINGLE, W, L.ROW_SINGLE)
    sh.line(-W, L.ROW_BOTTOM, W, L.ROW_BOTTOM)
    sh.line(-L.CENTRE_TOPSTITCH, 0.002, -L.CENTRE_TOPSTITCH, L.ROW_DOUBLE[0] + 0.004)  # the strong row; it overruns
    sh.line(L.CENTRE_TOPSTITCH, 0.002, L.CENTRE_TOPSTITCH, L.ROW_DOUBLE[0])                    # its twin, 6 mm away
    return g, sh


class _Band(G.Sweep):
    """A Sweep whose width and thickness change separately along the path: kw, kn (M,) multiply the section's
    across and out measures."""

    def __init__(self, geo, path, normal, sides, mat, kw, kn, **kwargs):
        self.kw, self.kn = np.asarray(kw, float), np.asarray(kn, float)
        first = len(geo.uvs)
        super().__init__(geo, path, normal, sides, mat, taper=self.kw, **kwargs)
        # the texture keeps its true size where the band narrows (webbing folded in half shows half its ribs, each
        # as wide as before): every side's v is drawn in toward that side's middle by the same measure as its points
        for side in sides:
            pts = np.asarray(side["pts"], float)
            ell = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            k = self.small_scale if side["name"] in self.small else 1.0
            c = -ell[-1] * k / 2
            kk = self.kw if np.ptp(pts[:, 0]) >= np.ptp(pts[:, 1]) else self.kn
            for j in range(len(pts) - 1):
                for i in range(len(self.P) - 1):
                    uv = geo.uvs[first]
                    geo.uvs[first] = tuple((u, c + (v - c) * kk[i + (q >= 2)]) for q, (u, v) in enumerate(uv))
                    first += 1

    def uv_at(self, s, w):
        uv = super().uv_at(s, w)
        top = [side for side in self.sides if side["name"] == "top"][0]
        pts = np.asarray(top["pts"], float)
        c = -float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1))) / 2
        u = np.clip(np.atleast_1d(np.asarray(s, float)) + self.s[0], self.s[0], self.s[-1])
        uv[:, 1] = c + (uv[:, 1] - c) * np.interp(u, self.s, self.kw)
        return uv

    def _pt(self, i, w, n):
        return self.P[i] + self.W[i] * (w * self.kw[i]) + self.N[i] * (n * self.kn[i])

    def _ring(self, wn):
        return self.P + self.W * (wn[0] * self.kw)[:, None] + self.N * (wn[1] * self.kn)[:, None]

    def at(self, s, w, lift=0.0):
        s = np.atleast_1d(np.asarray(s, float))
        w = np.broadcast_to(np.asarray(w, float), s.shape)
        p, _, a, n = self.frame(s)
        u = np.clip(s + self.s[0], self.s[0], self.s[-1])
        kw, kn = np.interp(u, self.s, self.kw), np.interp(u, self.s, self.kn)
        h = np.array([self.top(x) for x in w])
        return p + a * (w * kw)[:, None] + n * ((h + lift) * kn)[:, None]


def handle(pose, sheet):
    """One strip of webbing: sewn end, limp arch over the top edge, sewn end. The sewn ends are one layer, flat on
    the panel (they follow its face and its lean, 0.4 mm clear). Over the arch the webbing is folded in half along
    its length and sewn shut along the open edge, which is why the grip reads as a band half as wide as its ends,
    almost a rolled tube on the black carrier (ref/maker/black_60-0009_rear_straps_belt_fullres.jpg); it turns a
    quarter on the way over."""
    g = G.Geo("handle")
    f = pose.handle_flop
    e, lo, hi = L.HANDLE_END_A, L.HANDLE_END_H[0], L.HANDLE_END_H[1]
    off = 0.0004                                                            # the underside just clear of the panel

    def on_panel(a, h):
        return panel_shape(a, h) + panel_normal(a, h) * off

    # SPEC 2.1 B2: top at H 520-535 standing (layout's 540 is above that range and makes the free arch longer than
    # its 170 mm), 505-510 flopped over the caps
    # (the path is the band's middle line: over the top the folded band is tilted, its upper edge 4 mm above it)
    apex_h = min(L.HANDLE_TOP_H, 0.535) - 0.004 - 0.022 * f
    apex_d = -0.004 + 0.038 * f
    top = L.PANEL_H
    rise = apex_h - top
    sewn = (lo, lo + 0.030, lo + 0.055, top - 0.022, top - 0.012, top - 0.005, top - 0.0005)
    # a round arch, as a limp band hangs between two roots: it leaves each root straight up, its top sits a
    # centimetre off centre and one shoulder hangs lower than the other
    arch = []
    for deg in (9, 21, 35, 51, 68, 86, 104, 121, 137, 152, 165, 174):
        t = math.radians(deg)
        sn = math.sin(t)
        arch.append((e * math.cos(t) - 0.010 * sn * sn,
                     -0.0050 + 0.004 * f * sn + (apex_d + 0.0050 - 0.004 * f) * sn ** 1.6,
                     top + rise * sn ** 0.85 - 0.0035 * math.sin(2 * t) * sn))
    pts = [on_panel(e, h) for h in sewn] + arch + [on_panel(-e, h) for h in sewn[::-1]]
    P = G.catmull(pts, 0.003)
    s = G.arclen(P)
    free0 = s[np.argmin(np.abs(P[:, 2] - L.PANEL_H) + (P[:, 0] < 0) * 9)]
    free1 = s[np.argmin(np.abs(P[:, 2] - L.PANEL_H) + (P[:, 0] > 0) * 9)]
    mid = np.clip((s - free0) / max(1e-9, free1 - free0), 0.0, 1.0)
    past = np.clip(np.minimum(s - free0, free1 - s), 0.0, None)             # how far past the top edge
    # out: as the panel's face where it is sewn down. A ribbon cannot bend edgewise, so to go over the top it turns
    # a quarter about its own length on the way up each leg (its face then looks outward along A, clear of the pole
    # caps behind it) and bends flatwise over the top, its face up and a little toward the wearer
    ang = math.pi * mid
    arch = G.unit(np.stack([np.cos(ang), -0.25 - 0.30 * np.sin(ang), np.sin(ang)], 1))
    flat = panel_normal(np.where(mid < 0.5, 1.0, -1.0) * e, np.minimum(P[:, 2], L.PANEL_H))
    w = np.clip((past - 0.008) / 0.058, 0.0, 1.0)[:, None]
    w = w * w * (3 - 2 * w)
    out = G.unit(flat * (1 - w) + arch * w)
    k = np.clip((past - 0.002) / 0.022, 0.0, 1.0)
    k = k * k * (3 - 2 * k)
    cup = 1.0 - 0.5 * k                                                     # folded in half: half as wide,
    dbl = 1.0 + 1.1 * k                                                     # two layers thick (and the fold's roll)
    T = G.tangents(P)
    out = G.unit(out - T * np.sum(out * T, 1, keepdims=True))
    for _ in range(12):                                                     # the turn is even (free part only)
        sm = G.unit(0.5 * out[1:-1] + 0.25 * (out[:-2] + out[2:]))
        out[1:-1] = np.where(past[1:-1, None] > 0.004, sm, out[1:-1])
        out = G.unit(out - T * np.sum(out * T, 1, keepdims=True))
    # the points the shape needs: the path's bends and the turn of its face (so that no face is twisted much)
    keep = G.thin(np.hstack([P, out * (L.HANDLE_W / 2)]), 0.00012, np.arange(len(P))[:, None])[1][:, 0].astype(int)
    P, out, cup, dbl = P[keep], out[keep], cup[keep], dbl[keep]
    sw = _Band(g, P, out, G.strip_section(L.HANDLE_W, L.HANDLE_T), "web_strap", cup, dbl, small=())
    half = L.HANDLE_W / 2
    ends = ((0.0, hi - lo), (sw.length - (hi - lo), sw.length))
    for k_end, (s0, s1) in enumerate(ends):
        up = 1 if k_end == 0 else -1                                        # the direction of rising H along s
        at = (lambda hh: s0 + (hh - lo)) if up == 1 else (lambda hh: s1 - (hh - lo))
        for row in (L.ROW_TOP_HEM, L.ROW_DOUBLE[0], L.ROW_DOUBLE[1], lo + 0.0015):
            sw.line(at(row), -half + 0.001, at(row), half - 0.001)          # the panel's rows go straight through
        a0, a1 = sorted((at(L.HANDLE_BOXX[0]), at(L.HANDLE_BOXX[1])))
        sw.box_x(a0 + 0.001, a1 - 0.001, half, inset=0.006)                 # box-X 20 x 44 (SPEC 4, T4)
    sw.row(ends[0][1] + 0.030, ends[1][0] - 0.030, half - 0.0045)             # the fold is sewn shut along its open edge
    for s_a, s_b in ((ends[0][1] + 0.027, ends[0][1] + 0.033), (ends[1][0] - 0.033, ends[1][0] - 0.027)):
        sw.line(s_a, -half + 0.004, s_b, half - 0.004)                        # and across at each end of the fold
    return g


def build(pose):
    p, sh = panel()
    return [p, handle(pose, sh)]


if __name__ == "__main__":
    import shape_preview as sp
    out = Path("F:/ACM-Extended/_review/talon-b435/work/parts")
    out.mkdir(parents=True, exist_ok=True)
    geos = build(L.studio())
    print({g.name: len(g.faces) for g in geos}, "stitch lines", sum(len(g.stitches) for g in geos))
    sp.sheet(geos, ["rear", "rear34", "side", "front34r"], str(out / "back.png"), size=1100)
    sp.render(geos, "rear34", str(out / "back_top.png"), size=1100, zoom=(0.0, 0.0, L.PANEL_H - 0.01, 0.09))
