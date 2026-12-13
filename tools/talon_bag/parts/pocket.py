"""The pocket: body fabric with its rolled lip hem (P1, P1a), the four PALS rows (P2), the base with its back welt
and the two front ears (P3), the side seams, the corner bar tacks and every stitch row on them.

    python tools/talon_bag/parts/pocket.py        writes work/parts/pocket/*.png

For other parts (all take path length s round the pocket, signed, + toward the wearer's left, and real height H):
    surface(s, h, off=0.0)    point(s) on the OUTSIDE of the finished fabric (bulge, pillows, creases, seam band)
    outer(s, h, off=0.0)      the same, but on top of a PALS strip where one lies there
    inside(s, h, off=0.0)     the pocket's INSIDE face (the first 60 mm below the lip), off toward the litter
    lip_point(s, off=0.0)     the top of the rolled lip, off upward
    pals_point(row, s, w=0.0, lift=0.0)   on the outer face of PALS row 0..3 (0 = top), w up across the strip
"""
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import layout as L                                   # noqa: E402
from tbl import geo as G                             # noqa: E402

MM = 0.001

# ---- numbers that are not in layout.py (SPEC.md section in brackets) -------------------------------------------
FRONT_BULGE = 0.007       # [0 envelope, 2.3 P1] the front bulges to D 212 at mid height
TAPER = 0.0016            # [6 "tapers about 5 mm each side toward the bottom"] with the 4 mm side bulge gone at the
#                           bottom this leaves the side 1 mm inside the plan there: 5 mm narrower than at mid height
LIP_FLARE = 0.0025        # [6] the lip stands 5-15 mm clear of the litter at the front corners
LIP_T = 0.0035            # [2.3 P1a] the hem is a soft roll 3-4 thick
R_LIP = LIP_T / 2
HEM_PUFF = 0.0007         # the doubled hem above row 1 stands this much prouder than the single fabric below it
FACING_DEEP = 0.051       # [2.3 P1a] facing about 50 deep, its lower edge held by stitch row 2
INSIDE_DEEP = 0.060       # the inside face is modelled this far below the lip
FABRIC_T = 0.0006         # one layer of 500D Cordura
SEAM_CLEAR = 0.0005       # the pocket's edge lies this far outside the back panel's side edge (seam allowance)
SEAM_RIDGE = 0.0006       # [4 T6] side seam "reads as a raised ridge": the band between seam and topstitch
CORNER_TACK_PASSES = (0.0014, 0.0027)           # [4 T3] corner tack: 3-4 passes; distance from the seam
H_BASE = -0.0008          # the base and the rolled-under rim pass this far under the panel's bottom edge
R_BOTTOM = 0.0070         # [2.3 P3] "rolls under about 8 mm below PALS row 4": a soft quarter roll
TUCK = 0.0020             # then this much flat to the seam with the base
GROOVE = 0.0006           # [4 T6] the bottom seam is a groove, no thread
WELT_H = 0.0070           # [2.3 P3] back welt 6-8 mm, one row at H 5-6
WELT_ROW = L.ROW_BOTTOM
WELT_T = 0.0013           # the lapped welt stands this far off the panel's outer face
WELT_LOW_A = (0.050, 0.054)   # outside this the welt is cut down to WELT_LOW_H so that it stays below the belt stub
WELT_LOW_H = 0.0024       # [2.5 W1: stub H 3..53, A 55..100]
WELT_LOW_T = 0.00085      # and thin enough to pass under the corner loop [3 H3: D -6..-1]
EAR_S = L.S_CORNER0 + L.CORNER_R * math.radians(65)   # [2.3 P3, 6] ears at the two front bottom corners
EAR_OUT = 0.0065          # pointed, 5-8 mm
PALS_CLEAR = 0.0004       # webbing under face to fabric at a tack
PALS_FLAT = 0.0015        # the webbing is held flat this far each side of a tack line [4 T3: tack 2-3 wide]
PALS_FOLD = 0.010         # [2.3 P2] ends folded under 10
PALS_FOLD_R = 0.0004      # inside radius of that fold: it does not press flat, the end stands proud
GAPS = ((0.033, 0.058, 0.0012), (0.083, 0.108, 0.0013), (0.133, 0.158, 0.0010))   # [6] pillows 1-3 mm per gap: the
#                           low end (first game run: at 2 mm the game's light made every gap a round tube)
SAG_H = (0.0, 0.006, 0.020, 0.070, 0.120, 0.146, 0.170, 0.197, 0.30)              # [6] rows sag 2-4 mm across
SAG_MM = (0.0, 0.3, 1.8, 3.0, 3.0, 2.7, 2.1, 1.2, 1.2)                            # the middle of the front

V0 = L.POCKET_H - R_LIP                       # where the lip roll starts (material height)
V_ROLL = R_BOTTOM + H_BASE                    # where the bottom roll starts
V_UNDER = V_ROLL - R_BOTTOM * math.pi / 2     # the rim's lowest line
V_SEAM = V_UNDER - TUCK                       # the seam with the base
S_MIDCORNER = (L.S_CORNER0 + L.S_CORNER1) / 2
TACK_S = np.array(sorted([-t for t in L.PALS_TACKS] + list(L.PALS_TACKS)))
LOOP_EDGES = np.r_[-L.PALS_END_TACK, TACK_S, L.PALS_END_TACK]

_rng = np.random.RandomState(435)
LOOP_BOW = _rng.uniform(0.0010, 0.0020, (4, len(LOOP_EDGES) - 1))           # [6] each loop bows 1-2 mm
for _i in range(len(LOOP_EDGES) - 1):
    _a, _b = abs(LOOP_EDGES[_i]), abs(LOOP_EDGES[_i + 1])
    if max(_a, _b) > L.S_CORNER0 and min(_a, _b) < L.S_CORNER1:
        LOOP_BOW[:, _i] *= 0.55                                             # pulled round the corner: closer
    if max(_a, _b) > L.PALS_TACKS[-1] + 1e-6:
        LOOP_BOW[:, _i] = 0.0005                                            # the short end loop
LOOP_TWIST = _rng.uniform(-0.10, 0.35, LOOP_BOW.shape)                      # share of the bow one edge gapes by
TACK_JIT = _rng.uniform(-0.0006, 0.0006, (4, len(LOOP_EDGES)))              # tack lines are not ruler straight
TACK_LEAN = _rng.uniform(-0.00045, 0.00045, (4, len(LOOP_EDGES)))
TACK_INSET = _rng.uniform(0.0003, 0.0015, (4, len(LOOP_EDGES), 2))          # 22-24.4 long
TACK_W = _rng.uniform(0.0017, 0.0023, (4, len(LOOP_EDGES)))   # 1.5-2.5 wide zigzag in the photos

# soft diagonal drag creases, tack to tack [6]: (tack line at the gap's top, at its bottom, gap index, height mm);
# tack lines are numbered 1.. outward from the middle, minus on the -A side
_CREASES = ((1, -1, 1, 1.4), (-2, -1, 1, 0.9), (4, 5, 1, 1.2), (-5, -4, 1, 1.1), (5, 6, 1, 0.8), (3, 2, 1, 0.7),
            (-6, -5, 1, 0.9),
            (-1, 1, 0, 1.2), (2, 1, 0, 1.0), (5, 6, 0, 1.3), (-4, -5, 0, 1.1), (-5, -6, 0, 0.8), (-2, -3, 0, 0.7),
            (4, 3, 0, 0.8),
            (-2, -1, 2, 0.6), (5, 4, 2, 0.6), (1, 2, 2, 0.5))
CREASE_W = 0.0050


def _tack_s(n):
    return math.copysign(L.PALS_TACKS[min(abs(n), len(L.PALS_TACKS)) - 1], n)


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def _lobe(x, power):
    """0 outside 0..1, a rounded hump inside."""
    return np.where((x > 0) & (x < 1), np.sin(np.pi * np.clip(x, 0.0, 1.0)) ** power, 0.0)


# ---- the fabric's shape ------------------------------------------------------------------------------------------
def _sag(s, hm):
    amp = np.interp(hm, SAG_H, SAG_MM) * MM
    x = np.clip((s - 0.006) / (L.S_CORNER0 + 0.055), -1.0, 1.0)   # a little off centre, gone round the corners
    return amp * np.cos(x * math.pi / 2) ** 2


def _lip_wave(s):
    """The lip is level but soft: it rides up and down a few tenths."""
    return 0.00022 * (np.sin(2 * math.pi * s / 0.113 + 0.8) + 0.6 * np.sin(2 * math.pi * s / 0.047 + 2.1)) \
        * _smooth((L.S_SEAM - 0.008 - np.abs(s)) / 0.03)


def _drop(s, hm):
    """How far below its material height a point of the fabric ends up."""
    return _sag(s, hm) - _lip_wave(s) * _smooth((hm - 0.186) / 0.009)


def _material(s, h):
    """The material height that ends up at real height h (rows sag across the front)."""
    hm = np.asarray(h, float)
    for _ in range(5):
        hm = h + _drop(s, hm)
    return hm


def _lip_r(s):
    x = L.S_SEAM - np.abs(s)
    return R_LIP * (0.08 * _smooth(x / 0.002) + 0.92 * _smooth((x - 0.006) / 0.010))   # pinched flat into the seam


def _rim_r(s):
    """How far in the bottom rim rolls: R_BOTTOM, but next to the seam the fabric drops straight past the panel's
    bottom edge before it turns under."""
    x = L.S_SEAM - np.abs(s)
    return 0.0004 * _smooth(x / 0.003) + (R_BOTTOM - 0.0004) * _smooth((x - 0.0055) / 0.016)


def _seam_band(s):
    """Offset of the fabric's last few millimetres: clear of the panel's side edge, a raised band between the seam
    and the topstitch (the allowance lies under it), a dimple along the topstitch, turned in onto the seam line."""
    x = L.S_SEAM - np.abs(s)
    close = 0.00002 + (SEAM_CLEAR - 0.00002) * _smooth(x / 0.0008)
    ridge = SEAM_RIDGE * _smooth((x - 0.0006) / 0.0010) * _smooth((0.0046 - x) / 0.0008)
    dent = -0.00025 * np.exp(-((x - L.SEAM_TOPSTITCH) / 0.0009) ** 2)
    return close + ridge + dent


def _bulge(s, hm):
    t = np.abs(s)
    x = np.clip(hm / L.POCKET_H, 0.0, 1.0)
    p = 0.15 + 2.8116 * x - 2.2416 * x * x                       # 0.15 at the rim, 1 at mid height, 0.72 at the lip
    wf = 1.0 - _smooth((t - 0.6 * L.S_CORNER0) / (L.S_CORNER1 + 0.012 - 0.6 * L.S_CORNER0))   # 1 front, 0 sides
    g = L.POCKET_BULGE + (FRONT_BULGE - L.POCKET_BULGE) * wf
    taper = -TAPER * (1.0 - wf) * (1.0 - x) ** 2
    flare = LIP_FLARE * np.exp(-((t - S_MIDCORNER) / 0.034) ** 2) * _smooth((hm - 0.150) / 0.045)
    wob = 0.0005 * (np.sin(2 * math.pi * s / 0.21 + 1.3) * np.sin(2 * math.pi * hm / 0.33 + 0.4)
                    + 0.5 * np.sin(2 * math.pi * s / 0.083 + 4.1) * np.cos(2 * math.pi * hm / 0.12 + 2.2))
    return (g * p + taper + flare + wob) * _smooth((L.S_SEAM - 0.006 - t) / 0.044)


def _tack_near(s):
    return np.exp(-((np.asarray(s, float)[..., None] - TACK_S) / 0.006) ** 2).max(-1)


def _pillow(s, hm):
    t = np.abs(s)
    out = np.zeros(np.broadcast(s, hm).shape)
    for k, (h0, h1, amp) in enumerate(GAPS):
        mod = 0.72 + 0.28 * np.sin(2 * math.pi * s / 0.097 + 1.7 * k + 0.5) * np.cos(2 * math.pi * s / 0.041 + 0.9 * k)
        out = out + amp * _lobe((hm - h0 - 0.0004) / (h1 - h0 - 0.0008), 0.75) * mod * (1.0 - 0.22 * _tack_near(s))
    out = out * (1.0 - 0.6 * np.exp(-((hm - L.LIP_ROW2) / 0.0028) ** 2))       # stitch row 2 pulls its gap in
    top = L.PALS_ROWS[0][1]
    out = out + 0.0005 * _lobe((hm - top) / (L.LIP_ROW - top), 0.8)            # between row 1 and the hem row
    for (na, nb, k, mm) in _CREASES:
        sa, sb = _tack_s(na), _tack_s(nb)
        h0, h1, _ = GAPS[k]
        if k == 2:
            h1 = L.LIP_ROW2 - 0.001                                            # held by row 2: lower half only
        pa, pb = np.array([sa, h1 - 0.002]), np.array([sb, h0 + 0.002])
        ln = float(np.linalg.norm(pb - pa))
        tx, ty = (pb - pa) / ln
        rs, rh = s - pa[0], hm - pa[1]
        d = -rs * ty + rh * tx
        env = _lobe((rs * tx + rh * ty) / ln, 0.6) * _lobe((hm - h0) / (h1 - h0), 0.5)
        out = out + 0.7 * mm * MM * env * (np.exp(-(d / CREASE_W) ** 2)
                                     - 0.45 * np.exp(-((d - 2.0 * CREASE_W) / (1.4 * CREASE_W)) ** 2))
    return out * _smooth((L.S_SEAM - 0.008 - t) / 0.014)


def _off(s, hm):
    """How far the fabric's outside stands off the pocket's plan at path length s, material height hm."""
    s, hm = np.broadcast_arrays(np.asarray(s, float), np.asarray(hm, float))
    hem = HEM_PUFF * _smooth((hm - (L.LIP_ROW + 0.0006)) / 0.002) * _lip_r(s) / R_LIP
    return _seam_band(s) + _bulge(s, hm) + _pillow(s, hm) + hem


def _smat(s, hm, off=0.0):
    """Outside of the fabric in material terms (hm = height before the sag)."""
    s, hm = np.broadcast_arrays(np.asarray(s, float), np.asarray(hm, float))
    return L.pocket_point(s, hm - _drop(s, hm), _off(s, hm) + off)


def _body(s, v):
    """The body sheet: v is length up the fabric; below V_ROLL it rolls under to the base seam, above V0 it rolls
    over the lip to the inside."""
    s, v = np.broadcast_arrays(np.asarray(s, float), np.asarray(v, float))
    hm = np.clip(v, V_ROLL, V0)
    r = _lip_r(s)
    phi = np.clip((v - V0) / R_LIP, 0.0, math.pi)
    psi = np.clip((V_ROLL - v) / R_BOTTOM, 0.0, math.pi / 2)
    tuck = np.clip(V_UNDER - v, 0.0, None)
    dn = -r * (1 - np.cos(phi)) - _rim_r(s) * (1 - np.cos(psi)) - tuck
    h = hm + r * np.sin(phi) - R_BOTTOM * np.sin(psi) + GROOVE * tuck / TUCK
    return L.pocket_point(s, h - _drop(s, hm), _off(s, hm) + dn)


def _inside_thick(s, hm):
    r = _lip_r(s)
    two = 2 * FABRIC_T + 0.0001                                   # fabric + facing
    th = np.where(hm < L.POCKET_H - FACING_DEEP, FABRIC_T,
                  two + (2 * r - two) * _smooth((hm - (L.LIP_ROW + 0.0005)) / (V0 - L.LIP_ROW - 0.0005)))
    return np.minimum(th, 2 * r + FABRIC_T * _smooth((L.S_SEAM - np.abs(s) - 0.006) / 0.010))


def _inside(s, hm, off=0.0):
    s, hm = np.broadcast_arrays(np.asarray(s, float), np.asarray(hm, float))
    hm = np.clip(hm, V_ROLL, V0)
    return L.pocket_point(s, hm - _drop(s, hm), _off(s, hm) - _inside_thick(s, hm) - off)


def _normal(s, hm, e=0.0008):
    ps = _smat(s + e, hm) - _smat(s - e, hm)
    ph = _smat(s, hm + e) - _smat(s, hm - e)
    return G.unit(np.cross(ph, ps)), G.unit(ps)


# ---- for other parts -------------------------------------------------------------------------------------------------
def surface(s, h, off=0.0):
    """(A, D, H) on the OUTSIDE of the finished pocket fabric at path length s and real height h (7 mm above the
    bottom up to the start of the lip roll, 195 mm), off metres farther out (along the plan's outward direction).
    Arrays in, arrays out (..., 3)."""
    s, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(h, float))
    hm = np.clip(_material(s, h), V_ROLL, V0)
    return L.pocket_point(s, h, _off(s, hm) + off)


def _pals_lift(s, hm):
    """Height of a PALS strip's outer face above the fabric at (s, hm); 0 where there is none."""
    s, hm = np.broadcast_arrays(np.asarray(s, float), np.asarray(hm, float))
    out = np.zeros(s.shape)
    for k, (h0, h1) in enumerate(L.PALS_ROWS):
        on = (hm >= h0) & (hm <= h1) & (np.abs(s) <= L.PALS_END)
        out = np.where(on, _pals_under(k, s) + L.PALS_T, out)
    return out


def outer(s, h, off=0.0):
    """Like surface(), but the outermost thing there: the PALS webbing's face where a strip lies, else the fabric."""
    s, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(h, float))
    hm = np.clip(_material(s, h), V_ROLL, V0)
    return L.pocket_point(s, h, _off(s, hm) + _pals_lift(s, hm) + off)


def inside(s, h, off=0.0):
    """(A, D, H) on the pocket's INSIDE face (hem facing down to 51 mm below the lip, bare fabric below), off metres
    farther in toward the litter."""
    s, h = np.broadcast_arrays(np.asarray(s, float), np.asarray(h, float))
    return _inside(s, _material(s, h), off)


def lip_point(s, off=0.0):
    """(A, D, H) of the top of the rolled lip at path length s (H 197 less up to 1.2 mm of sag in the middle of the
    front, pinched down 1.6 mm into the side seams), off metres higher."""
    p = _body(s, V0 + R_LIP * math.pi / 2)
    p[..., 2] += off
    return p


def pals_point(row, s, w=0.0, lift=0.0):
    """(A, D, H) on the outer face of PALS row 0..3 (0 = the top row) at path length s (|s| <= layout.PALS_END), w metres up
    from the strip's middle line, lift metres off its face."""
    s = np.asarray(s, float)
    hc = _pals_mid(row, s)
    n, ts = _normal(s, hc)
    up = np.cross(ts, n)
    return _smat(s, hc) + n * np.asarray(_pals_under(row, s) + L.PALS_T + lift)[..., None] + up * np.asarray(w, float)[..., None]


# ---- pieces --------------------------------------------------------------------------------------------------------------
def _columns():
    """Path lengths of the body's columns (one side, from the middle): 4.75 mm apart so that every tack line is a
    column, closer in the seam band."""
    last = L.PALS_TACKS[-1]
    step = (L.PALS_TACKS[1] - L.PALS_TACKS[0]) / 8
    a = np.arange(0, int(round(last / step)) + 1) * step                 # the middle .. the last tack line
    b = np.linspace(last, L.PALS_END, max(2, int(round((L.PALS_END - last) / step)) + 1))[1:]
    m0 = L.S_SEAM - 0.012
    m = np.linspace(L.PALS_END, m0, max(2, int(round((m0 - L.PALS_END) / 0.0055)) + 1))[1:] if m0 > L.PALS_END + 0.001 \
        else np.zeros(0)                                                 # (the strips now end inside the seam band)
    c = L.S_SEAM - np.array([8.5, 6.2, 5.0, 4.0, 2.6, 1.2, 0.4, 0.0]) * MM
    return np.r_[a, b, m, c]


def _rows():
    v = [V_SEAM, V_UNDER, V_ROLL - R_BOTTOM * math.pi / 3, V_ROLL - R_BOTTOM * math.pi / 6, V_ROLL, 0.008]
    for h0, h1, _ in GAPS[:2]:
        v += list(np.linspace(h0, h1, 7))
    v += [0.133, 0.1372, 0.1414, 0.1446, L.LIP_ROW2, 0.1474, 0.1506, 0.1545, 0.158]
    v += [0.183, 0.186, L.LIP_ROW, 0.1905, 0.1925, V0]
    v += [V0 + R_LIP * math.pi * k / 4 for k in (1, 2, 3, 4)]
    return np.array(v)


def _wander(x, seed):
    return 0.00022 * (np.sin(2 * math.pi * x / 0.047 + seed) + 0.6 * np.sin(2 * math.pi * x / 0.019 + 2.3 * seed)) / 1.6


def body():
    """The pocket fabric, outside: rim rolled under, bulge, pillows, creases, seam bands, lip rolled over; and the
    inside face of the first 60 mm."""
    g = G.Geo("pocket_body")
    c = _columns()
    u = np.r_[-c[::-1], c[1:]]                                           # u = -s: the outside is then outside
    sh = G.Sheet(g, lambda U, V: _body(-U, V), u, _rows(), "cordura")

    def run(s, v, **kw):
        g.stitch(_body(s, v), "run", **kw)

    s = np.arange(-L.S_SEAM + 0.0005, L.S_SEAM - 0.0005, 0.0015)
    run(s, L.LIP_ROW + _wander(s, 0.7))                                  # hem row
    run(s, L.LIP_ROW2 + _wander(s, 2.9) * 1.3)                           # row 2 (sags with the PALS: material height)
    for side in (1, -1):
        v = np.arange(0.0075, V0 - 0.0005, 0.0015)
        run(side * (L.S_SEAM - L.SEAM_TOPSTITCH + _wander(v, 1.1 + side) * 0.6), v)      # beside the side seam
        for k, x in enumerate(CORNER_TACK_PASSES):                       # dense tack at the top corner
            vv = np.arange(L.CORNER_TACK[0] + 0.0012 * (k % 2), V0 - 0.0003 * k, 0.001)
            g.stitch(_body(np.full(vv.shape, side * (L.S_SEAM - x)), vv), "tack", width=0.0012)

    gi = G.Geo("pocket_inside")
    ci = c[c <= L.S_SEAM - 0.0061]
    ui = np.r_[-ci[::-1], ci[1:]]
    edge = L.POCKET_H - FACING_DEEP
    vi = np.array([L.POCKET_H - INSIDE_DEEP, edge - 0.0006, edge + 0.0006, L.LIP_ROW, V0])
    G.Sheet(gi, _inside, ui, vi, "cordura_in")
    return g, gi, sh


def _pals_under(k, s):
    """Height of row k's under face above the fabric along its main run: on the fabric at each tack line, bowed
    between them, lifted over its own folded end."""
    s = np.asarray(s, float)
    i = np.clip(np.searchsorted(LOOP_EDGES, s) - 1, 0, len(LOOP_EDGES) - 2)
    a, b = LOOP_EDGES[i], LOOP_EDGES[i + 1]
    x = (s - a - PALS_FLAT) / (b - a - 2 * PALS_FLAT)
    bow = LOOP_BOW[k][i] * np.sin(np.pi * np.clip(x, 0.0, 1.0)) ** 2
    return PALS_CLEAR + bow + _pals_endlift(s)


def _pals_endlift(s):
    """The strip climbs onto its own folded end over the short last loop."""
    a, b = L.PALS_TACKS[-1] + PALS_FLAT, L.PALS_END_TACK - PALS_FLAT
    return (L.PALS_T + 2 * PALS_FOLD_R) * _smooth((np.abs(s) - a) / (b - a))


def _pals_mid(k, s):
    """Row k's middle line (material height): sewn on by hand, it wanders a little."""
    s = np.asarray(s, float)
    return sum(L.PALS_ROWS[k]) / 2 + 0.00025 * np.sin(2 * math.pi * s / 0.19 + 1.9 * k + 0.6) \
        * _smooth((L.PALS_END - 0.012 - np.abs(s)) / 0.03)


def _pals_s():
    """Where the strip's path has points along its main run."""
    cols = _columns()
    cols = np.r_[-cols[::-1], cols[1:]]
    out = [-L.PALS_END, L.PALS_END]
    for a, b in zip(LOOP_EDGES[:-1], LOOP_EDGES[1:]):
        out += [a + PALS_FLAT, b - PALS_FLAT]
        lo, hi = min(abs(a), abs(b)), max(abs(a), abs(b))
        if a < 0 < b:
            lo = 0.0
        inner = cols[(cols > a + PALS_FLAT + 0.003) & (cols < b - PALS_FLAT - 0.003)]
        if hi > L.S_CORNER0 - 0.002 and lo < L.S_CORNER1 + 0.002:
            out += list(inner)                                   # round the corner: every column
        elif b - a > 0.03:
            out += [a + PALS_FLAT + (b - a - 2 * PALS_FLAT) * q for q in (0.14, 0.31, 0.5, 0.69, 0.86)]
        else:
            out += [a + (b - a) * q for q in (0.3, 0.6)]
    return np.array(sorted(set(np.round(out, 6))))


def pals(k):
    """One PALS row: one strip of webbing from fold to fold, on the fabric at each tack line and bowed between."""
    g = G.Geo("pocket_pals%d" % (k + 1))
    sm = _pals_s()
    hc = _pals_mid(k, sm)
    y = _pals_under(k, sm)
    n, ts = _normal(sm, hc)
    P = [_smat(sm, hc) + n * y[:, None]]
    N = [n]
    i = np.clip(np.searchsorted(LOOP_EDGES, sm) - 1, 0, len(LOOP_EDGES) - 2)
    tw_main = LOOP_TWIST[k][i] * (y - PALS_CLEAR - _pals_endlift(sm)) / (L.PALS_W / 2)
    twist = [tw_main]
    for end in (1, -1):                                          # the fold at each end: under, back toward the middle
        se = end * L.PALS_END
        hc_e = float(_pals_mid(k, se))
        ne, te = _normal(np.array([se]), hc_e)
        ne, te = ne[0], te[0] * end                              # te: along the path, away from the pocket's middle
        y1 = float(_pals_under(k, se))
        base = _smat(se, hc_e)
        c0 = base + ne * (y1 - PALS_FOLD_R)
        pts, nrm = [], []
        for j in (1, 2, 3, 4):
            th = math.pi * j / 4
            d = te * math.sin(th) + ne * math.cos(th)
            pts.append(c0 + d * PALS_FOLD_R)
            nrm.append(d)
        sf = end * (L.PALS_END - PALS_FOLD)
        nf, _ = _normal(np.array([sf]), hc_e)
        pts.append(_smat(sf, hc_e) + nf[0] * (PALS_CLEAR + L.PALS_T))
        nrm.append(-nf[0])
        pts, nrm = np.array(pts), np.array(nrm)
        if end == 1:
            P.append(pts), N.append(nrm), twist.append(np.zeros(len(pts)))
        else:
            P.insert(0, pts[::-1]), N.insert(0, nrm[::-1]), twist.insert(0, np.zeros(len(pts)))
    P, N, twist = np.vstack(P), np.vstack(N), np.concatenate(twist)
    sw = G.Sweep(g, P, N, G.strip_section(L.PALS_W, L.PALS_T), "web_pals", twist=twist)
    along = sw.s[5:5 + len(sm)]                                  # path length at each main-run point
    half = L.PALS_W / 2
    for j, st in enumerate(LOOP_EDGES):                          # bar tacks: all four rows in line
        a = float(np.interp(st + TACK_JIT[k][j], sm, along))
        m = 26
        g.stitch(sw.at(np.linspace(a - TACK_LEAN[k][j], a + TACK_LEAN[k][j], m),
                       np.linspace(-half + TACK_INSET[k][j][0], half - TACK_INSET[k][j][1], m)),
                 "tack", width=float(TACK_W[k][j]))
    return g


def _panel_d(a, h):
    """The back panel's outer face (back.panel_shape), which the welt lies on."""
    try:
        from parts.back import panel_shape
        return panel_shape(a, h)[..., 1]
    except Exception:                                            # back.py missing or changed: its measured crease
        return 0.0013 * (1.0 - np.abs(np.asarray(a, float)) / L.HALF_W) + 0.0 * np.asarray(h, float)


def _oriented(g, ids, pts, want, mat, uv=None):
    """A face wound so that it looks toward want; uv planar (seen from below) unless given per point."""
    ids, pts = list(ids), [np.asarray(p, float) for p in pts]
    nrm = np.cross(pts[1] - pts[0], pts[2] - pts[0])
    if len(pts) == 4:
        nrm = nrm + np.cross(pts[2] - pts[0], pts[3] - pts[0])
    if nrm @ np.asarray(want, float) < 0:
        ids, pts = ids[::-1], pts[::-1]
        uv = uv[::-1] if uv is not None else None
    if uv is None:
        uv = [(-p[0], p[1]) for p in pts]
    g.face(ids, uv, mat)


def base():
    """The base: flat when the carrier stands, a groove where the pocket's rolled rim is seamed to it, and at the
    back lapped up onto the panel's outer face as a welt with one stitch row."""
    g = G.Geo("pocket_base")
    c = _columns()
    c = c[c <= L.S_SEAM - 0.0061]
    keep = np.r_[c[c < L.S_CORNER0 - 0.001][::4], c[(c >= L.S_CORNER0 - 0.001) & (c <= L.S_CORNER1 + 0.001)][::2],
                 c[c > L.S_CORNER1 + 0.001][::5], c[c > L.S_SEAM - 0.030], c[-1]]   # every column in the seam band
    keep = np.array(sorted(set(np.round(keep, 6))))
    s = np.r_[keep[::-1], -keep[1:]]                              # from the +A back corner round the front to -A
    edge = _body(s, np.full(s.shape, V_SEAM))
    a_dir, d_dir, na, nd = L.pocket_plan(s)
    # the base uses fewer columns than the body: its edge lies 0.4 mm inside the body's, so that its straight runs do
    # not cut through the body's finer edge round the corners (a hairline in the seam's groove)
    ring0 = edge - np.stack([na, nd, np.zeros(len(s))], 1) * 0.0004
    ring1 = edge - np.stack([na, nd, np.zeros(len(s))], 1) * 0.0014
    ring1[:, 2] = H_BASE - L.pocket_shear(ring1[:, 1])
    d_back = float(ring1[0, 1])
    acols = np.array([-0.080, -0.065, -WELT_LOW_A[1], -WELT_LOW_A[0], -0.038, -0.025, -0.012, 0.0,
                      0.012, 0.025, 0.038, WELT_LOW_A[0], WELT_LOW_A[1], 0.065, 0.080])
    back = np.stack([acols, np.full(acols.shape, d_back), np.full(acols.shape, H_BASE - float(L.pocket_shear(d_back)))], 1)
    down = (0.0, 0.0, -1.0)
    i0, i1 = g.vs(ring0), g.vs(ring1)
    for k in range(len(s) - 1):                                   # the seam groove
        _oriented(g, (i0[k], i0[k + 1], i1[k + 1], i1[k]), (ring0[k], ring0[k + 1], ring1[k + 1], ring1[k]), down, "cordura")
    loop = np.vstack([ring1, back])                               # the flat: ring, back edge, an inner ring, a fan
    li = i1 + g.vs(back)
    cen = np.array([0.0, 0.105, H_BASE - float(L.pocket_shear(0.105)) - 0.45 * L.POCKET_SHEAR - 0.002])   # it bellies
    inner = cen + (loop - cen) * 0.5
    inner[:, 2] -= 0.30 * L.POCKET_SHEAR + 0.0015                 # round, not a cone
    ii = g.vs(inner)
    ci = g.v(cen)
    m = len(loop)
    for k in range(m):
        k1 = (k + 1) % m
        _oriented(g, (li[k], li[k1], ii[k1], ii[k]), (loop[k], loop[k1], inner[k1], inner[k]), down, "cordura")
        _oriented(g, (ii[k], ii[k1], ci), (inner[k], inner[k1], cen), down, "cordura")

    # the back strip and the welt: one sheet from the flat's back edge, under the panel, up its outer face
    a_lo = float(abs(ring1[0, 0]))
    aw = np.r_[-a_lo, acols, a_lo]
    lens = np.r_[0.0, d_back, [WELT_T * math.pi / 6] * 3, WELT_H - 0.0010, 0.0010]
    w = np.cumsum(lens)

    def welt_shape(a, v):
        a, v = np.broadcast_arrays(np.asarray(a, float), np.asarray(v, float))
        low = _smooth((np.abs(a) - WELT_LOW_A[0]) / (WELT_LOW_A[1] - WELT_LOW_A[0]))
        t = WELT_T + (WELT_LOW_T - WELT_T) * low
        top = WELT_H + (WELT_LOW_H - WELT_H) * low
        d0 = _panel_d(a, np.zeros(a.shape)) - 0.0001
        rf = t - 0.0001
        knots_d = [np.full(a.shape, d_back), d0]
        knots_h = [np.full(a.shape, H_BASE), np.full(a.shape, H_BASE)]
        for q in (1, 2, 3):
            th = math.pi / 6 * q
            knots_d.append(d0 - rf * math.sin(th))
            knots_h.append(H_BASE + rf * (1 - math.cos(th)))
        knots_d.append(_panel_d(a, top - 0.0006) - t)
        knots_h.append(top - 0.0006)
        knots_d.append(_panel_d(a, top) - 0.0003)
        knots_h.append(top)
        kd, kh = np.stack(knots_d, -1), np.stack(knots_h, -1)
        j = np.clip(np.searchsorted(w, v, side="right") - 1, 0, len(w) - 2)
        f = np.clip((v - w[j]) / (w[j + 1] - w[j]), 0.0, 1.0)
        pick = lambda K: np.take_along_axis(K, j[..., None], -1)[..., 0] * (1 - f) \
            + np.take_along_axis(K, (j + 1)[..., None], -1)[..., 0] * f
        return np.stack([a, pick(kd), pick(kh)], -1)

    sh = G.Sheet(g, welt_shape, aw, w, "cordura")
    h_lo = H_BASE + WELT_T - 0.0001                               # where the upright part starts
    v_row = w[4] + (w[5] - w[4]) * (WELT_ROW - h_lo) / (WELT_H - 0.0006 - h_lo)
    a = np.arange(-WELT_LOW_A[0] + 0.001, WELT_LOW_A[0] - 0.001, 0.0015)
    g.stitch(welt_shape(a, v_row + _wander(a, 5.1) * 0.5), "run")
    return g


def ears():
    """The two small pointed ears of seam allowance at the front bottom corners."""
    g = G.Geo("pocket_ears")
    for side, skew in ((1, 0.002), (-1, -0.0015)):
        se = side * EAR_S
        va, vb = V_ROLL - R_BOTTOM * math.radians(28), V_ROLL - R_BOTTOM * math.radians(76)
        lift = 0.00015
        q = [_body(se - 0.006, va), _body(se + 0.006, va), _body(se + 0.004, vb), _body(se - 0.004, vb)]
        _, _, na, nd = L.pocket_plan(np.array(se))
        out = np.array([float(na), float(nd), 0.0])
        q = [p + out * lift for p in q]
        mid = _body(se + skew, V_ROLL - R_BOTTOM * math.radians(40))
        tip = mid + (out * math.cos(math.radians(16)) - np.array([0.0, 0.0, 1.0]) * math.sin(math.radians(16))) * EAR_OUT
        want = tip - np.mean(q, 0)
        ids = g.vs(q) + [g.v(tip)]
        for k in range(4):
            k1 = (k + 1) % 4
            p0, p1, p2 = q[k], q[k1], tip
            cen = (p0 + p1 + p2) / 3
            nrm = np.cross(p1 - p0, p2 - p0)
            tri = (ids[k], ids[k1], ids[4])
            if nrm @ (cen - (np.mean(q, 0) + want * 0.3)) < 0:
                tri, p0, p1 = (ids[k1], ids[k], ids[4]), p1, p0
            e = np.linalg.norm(p1 - p0)
            x = float((p2 - p0) @ (p1 - p0) / e)
            yv = float(np.linalg.norm((p2 - p0) - (p1 - p0) / e * x))
            g.face(tri, ((0.0, 0.0), (e, 0.0), (x, yv)), "cordura")
    return g


def build(pose=None):
    L.POCKET_SHEAR = float(getattr(pose, "pocket_shear", 0.0) or 0.0)
    b, inner, _ = body()
    return [b, inner] + [pals(k) for k in range(4)] + [base()]     # (ears(): spikes at this size; left out)


if __name__ == "__main__":
    import shape_preview as sp
    out = Path("F:/ACM-Extended/_review/talon-b435/work/parts/pocket")
    out.mkdir(parents=True, exist_ok=True)
    geos = build(L.worn() if "worn" in sys.argv else L.studio())
    print({g.name: len(g.faces) for g in geos}, "total", sum(len(g.faces) for g in geos),
          "stitch lines", sum(len(g.stitches) for g in geos))
    for g in geos:
        bad = int((G.uv_area_signs(g) <= 0).sum())
        if bad:
            print("  mirrored or empty uv:", g.name, bad)
    V = np.vstack([np.array(g.verts) for g in geos])
    print("bounds A %.4f..%.4f  D %.4f..%.4f  H %.4f..%.4f" % (V[:, 0].min(), V[:, 0].max(), V[:, 1].min(),
                                                              V[:, 1].max(), V[:, 2].min(), V[:, 2].max()))
    mid = (0.0, 0.10, 0.10, 0.17)
    sp.sheet(geos, ["front34r", "front", "side", "rear34"], str(out / "pocket.png"), size=1000, zoom=mid)
    sp.render(geos, (152, 12), str(out / "front34r.png"), size=1500, zoom=mid)
    sp.render(geos, (180, 6), str(out / "front.png"), size=1500, zoom=mid)
    sp.render(geos, (100, 8), str(out / "side.png"), size=1500, zoom=mid)
    sp.render(geos, (118, 8), str(out / "rowends.png"), size=1500, zoom=(0.10, 0.03, 0.12, 0.09))
    sp.render(geos, (25, 42), str(out / "lip.png"), size=1500, zoom=(0.03, 0.17, 0.19, 0.07))
    sp.render(geos, (150, 4), str(out / "rim.png"), size=1500, zoom=(0.06, 0.19, 0.02, 0.045))
    sp.render(geos, (20, -50), str(out / "under.png"), size=1100, zoom=(0.0, 0.10, 0.0, 0.17))
    sp.render(geos, (-25, 10), str(out / "rear_side.png"), size=1500, zoom=(-0.10, 0.02, 0.10, 0.125))
