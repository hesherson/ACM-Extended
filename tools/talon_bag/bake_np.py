"""Bake the carrier's texture atlas in plain numpy (one process, no GPU, no Blender): pack the uv islands, give each
material its weave, colour, gloss and relief at true size, shade the creases (ambient occlusion through a voxel
grid), and write what tools/talon_bag/paint.py and the game builder need.

    python tools/talon_bag/bake_np.py <out dir> [size=4096] [pose=studio]

Writes bake_albedo/gloss/spec/normal/ao.png and bag_mesh.npz (mesh with atlas uv and smooth corner normals, the
stitch lines in atlas pixels).
"""
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout as L                                   # noqa: E402

Image.MAX_IMAGE_PIXELS = None
T0 = time.time()

# texel density of a material's islands against fabric (plain hard parts need less)
DENSITY = {"plastic": 0.55, "plastic_gloss": 0.55, "cap": 0.6, "olive": 0.6, "olive_btn": 0.5, "rivet": 0.5,
           "cordura_in": 0.5}
PAD = 5                                              # pixels kept free round every island
KINDS = {"run": 0, "tack": 1}


def log(*a):
    print("[%6.1fs]" % (time.time() - T0), *a, flush=True)


# ---- the mesh as arrays -----------------------------------------------------------------------------------------
class Mesh:
    def __init__(self, geos):
        self.geos = geos
        V, cv, cuv, fs, fc, fm, fg = [], [], [], [], [], [], []
        self.mats = list(L.MATERIALS)
        base = 0
        for gi, g in enumerate(geos):
            V += g.verts
            for f, uv, m in zip(g.faces, g.uvs, g.mats):
                fs.append(len(cv))
                fc.append(len(f))
                fm.append(self.mats.index(m))
                fg.append(gi)
                cv += [i + base for i in f]
                cuv += list(uv)
            base += len(g.verts)
        self.V = np.array(V, float)
        self.cv = np.array(cv, np.int64)
        self.cuv = np.array(cuv, float)              # metres, each island's own
        self.fs, self.fc = np.array(fs, np.int64), np.array(fc, np.int64)
        self.fm, self.fg = np.array(fm, np.int64), np.array(fg, np.int64)
        # triangles as corner indices
        q = self.fc == 4
        t3 = np.stack([self.fs, self.fs + 1, self.fs + 2], 1)
        t4 = np.stack([self.fs[q], self.fs[q] + 2, self.fs[q] + 3], 1)
        self.tri = np.vstack([t3, t4])
        self.tri_face = np.r_[np.arange(len(self.fs)), np.where(q)[0]]
        self.face_normal = self._face_normals()
        self.cn = self._corner_normals()
        self.isl = self._islands()

    def _face_normals(self):
        p = self.V[self.cv[self.tri]]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        out = np.zeros((len(self.fs), 3))
        np.add.at(out, self.tri_face, n)             # area weighted
        return out

    def _corner_normals(self, limit=50.0):
        """Smooth shading inside a piece: a corner's normal is the area-weighted mean of the faces that meet at
        that point (same piece) and face within limit degrees of this corner's face."""
        cface = np.repeat(np.arange(len(self.fs)), self.fc)
        fn = self.face_normal
        fa = np.linalg.norm(fn, axis=1)
        fu = fn / np.where(fa < 1e-18, 1.0, fa)[:, None]
        key = np.round(self.V[self.cv] / 2e-5).astype(np.int64)
        key = np.c_[key, self.fg[cface]]
        _, grp = np.unique(key, axis=0, return_inverse=True)
        grp = grp.ravel()
        order = np.argsort(grp, kind="stable")
        cuts = np.r_[0, np.where(np.diff(grp[order]))[0] + 1, len(order)]
        out = fu[cface].copy()
        cosl = math.cos(math.radians(limit))
        for a, b in zip(cuts[:-1], cuts[1:]):
            if b - a < 2:
                continue
            ids = order[a:b]
            f = cface[ids]
            ok = (fu[f] @ fu[f].T) > cosl
            s = ok @ fn[f]
            ln = np.linalg.norm(s, axis=1)
            good = ln > 1e-18
            out[ids[good]] = s[good] / ln[good][:, None]
        return out

    def _islands(self):
        """A uv island: faces joined across edges that share both points AND their uv."""
        parent = np.arange(len(self.fs))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        seen = {}
        cuvr = np.round(self.cuv * 1e6).astype(np.int64)
        for f in range(len(self.fs)):
            s, n = self.fs[f], self.fc[f]
            for k in range(n):
                a, b = s + k, s + (k + 1) % n
                va, vb = self.cv[a], self.cv[b]
                ka, kb = (va, cuvr[a, 0], cuvr[a, 1]), (vb, cuvr[b, 0], cuvr[b, 1])
                key = (ka, kb) if ka <= kb else (kb, ka)
                g = seen.get(key)
                if g is None:
                    seen[key] = f
                else:
                    ra, rb = find(f), find(g)
                    if ra != rb:
                        parent[ra] = rb
        root = np.array([find(f) for f in range(len(self.fs))])
        _, isl = np.unique(root, return_inverse=True)
        return isl.ravel()


# ---- packing ----------------------------------------------------------------------------------------------------
def pack(mesh, size):
    """Every island into the square atlas at one density (times its material's), turned a quarter where that packs
    better. Returns px_per_m and the corners' atlas positions in pixels (x right, y DOWN from the top)."""
    cface = np.repeat(np.arange(len(mesh.fs)), mesh.fc)
    cisl = mesh.isl[cface]
    n = int(mesh.isl.max()) + 1
    k = np.ones(n)
    for i, m in zip(mesh.isl, mesh.fm):
        k[i] = DENSITY.get(mesh.mats[m], 1.0)
    lo = np.full((n, 2), 1e9)
    hi = np.full((n, 2), -1e9)
    np.minimum.at(lo, cisl, mesh.cuv)
    np.maximum.at(hi, cisl, mesh.cuv)
    ext = (hi - lo) * k[:, None]
    turn = ext[:, 1] > ext[:, 0]                      # lay every island on its long side
    w = np.where(turn, ext[:, 1], ext[:, 0])
    h = np.where(turn, ext[:, 0], ext[:, 1])
    order = np.argsort(-h, kind="stable")

    def place(ppm):
        pw = np.ceil(w * ppm).astype(int) + 2 * PAD
        ph = np.ceil(h * ppm).astype(int) + 2 * PAD
        if pw.max() > size:
            return None
        pos = np.zeros((n, 2), int)
        x = y = row = 0
        for i in order:
            if x + pw[i] > size:
                x, y, row = 0, y + row, 0
            pos[i] = (x, y)
            x += pw[i]
            row = max(row, ph[i])
        return pos if y + row <= size else None

    a, b = 200.0, 20000.0
    for _ in range(40):
        mid = (a + b) / 2
        if place(mid) is None:
            b = mid
        else:
            a = mid
    ppm = a
    pos = place(ppm)
    rel = (mesh.cuv - lo[cisl]) * k[cisl][:, None] * ppm
    t = turn[cisl]
    x = np.where(t, ext[cisl, 1] * ppm - rel[:, 1], rel[:, 0])      # a quarter turn: (u, v) -> (-v, u)
    y = np.where(t, rel[:, 0], rel[:, 1])
    hpx = np.where(t, ext[cisl, 0], ext[cisl, 1]) * ppm
    px = np.stack([pos[cisl, 0] + PAD + x, pos[cisl, 1] + PAD + (hpx - y)], 1)   # image y runs down
    used = float(np.sum(w * h) * ppm * ppm / size / size)
    log("packed %d islands at %.0f px per m (%.3f mm per px), %.0f%% of the atlas used" % (n, ppm, 1000 / ppm, 100 * used))
    return ppm, px, k


def rasterize(mesh, px, size):
    """Which triangle covers each texel centre, and where in it."""
    tid = np.full((size, size), -1, np.int32)
    b0 = np.zeros((size, size), np.float32)
    b1 = np.zeros((size, size), np.float32)
    P = px[mesh.tri]                                  # (T, 3, 2)
    x, y = P[:, :, 0], P[:, :, 1]
    x0 = np.clip(np.floor(x.min(1) - 0.5).astype(int), 0, size - 1)
    x1 = np.clip(np.ceil(x.max(1) + 0.5).astype(int), 0, size - 1)
    y0 = np.clip(np.floor(y.min(1) - 0.5).astype(int), 0, size - 1)
    y1 = np.clip(np.ceil(y.max(1) + 0.5).astype(int), 0, size - 1)
    den = (y[:, 1] - y[:, 2]) * (x[:, 0] - x[:, 2]) + (x[:, 2] - x[:, 1]) * (y[:, 0] - y[:, 2])
    eps = 0.02
    for t in np.where(np.abs(den) > 1e-9)[0]:
        gx = np.arange(x0[t], x1[t] + 1) + 0.5
        gy = (np.arange(y0[t], y1[t] + 1) + 0.5)[:, None]
        w0 = ((y[t, 1] - y[t, 2]) * (gx - x[t, 2]) + (x[t, 2] - x[t, 1]) * (gy - y[t, 2])) / den[t]
        w1 = ((y[t, 2] - y[t, 0]) * (gx - x[t, 2]) + (x[t, 0] - x[t, 2]) * (gy - y[t, 2])) / den[t]
        ok = (w0 >= -eps) & (w1 >= -eps) & (w0 + w1 <= 1 + eps)
        if ok.any():
            sl = (slice(y0[t], y1[t] + 1), slice(x0[t], x1[t] + 1))
            keep = ok & (tid[sl] < 0)
            tid[sl][keep] = t
            b0[sl][keep] = w0[keep]
            b1[sl][keep] = w1[keep]
    return tid, b0, b1


# ---- noise ------------------------------------------------------------------------------------------------------
def _hash(ix, iy, seed):
    h = (ix.astype(np.uint32) * np.uint32(374761393) + iy.astype(np.uint32) * np.uint32(668265263)
         + np.uint32(seed) * np.uint32(2246822519))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    h = h ^ (h >> np.uint32(16))
    return (h & np.uint32(0xFFFFFF)).astype(np.float32) / np.float32(0xFFFFFF)


def vnoise(x, y, seed=0):
    """Smooth value noise in 0..1, one lump per unit."""
    xf, yf = np.floor(x), np.floor(y)
    ix, iy = xf.astype(np.int64), yf.astype(np.int64)
    fx, fy = (x - xf).astype(np.float32), (y - yf).astype(np.float32)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, seed), _hash(ix + 1, iy, seed)
    c, d = _hash(ix, iy + 1, seed), _hash(ix + 1, iy + 1, seed)
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy


def fbm(x, y, seed=0, octaves=3):
    out, amp, tot = 0.0, 1.0, 0.0
    for o in range(octaves):
        out = out + amp * vnoise(x * (2 ** o), y * (2 ** o), seed + 17 * o)
        tot += amp
        amp *= 0.5
    return out / tot


# ---- materials: (u, v) in metres along and across the piece -> colour (sRGB 0..255), gloss, spec, height (m) -----
def srgb(c):
    return np.array(c, np.float32)


BLACK_GAIN = 0.72          # linear. First game stills (v12, VR world): fabric painted 38 of 255 showed as 79, a
#                            charcoal; the game's own black kit is painted near 25. Applies to the black materials only


def _tone(base, f):
    k = BLACK_GAIN if max(base) < 60 else 1.0
    return srgb(base)[None, :] * (k * f)[:, None]


TEXEL = 0.0002                                       # metres per texel of the bake in hand (bake() sets it)


def _fade(pitch):
    """How much of a repeating detail of this pitch the atlas can hold: 0 under 2 texels, all of it from 3.5."""
    return float(np.clip((pitch / TEXEL - 2.0) / 1.5, 0.0, 1.0))


def _creases(u, v, seed, size):
    """Soft handling creases: a few long ridges per `size` metres, running mostly along v. -1..1."""
    wu = u + 0.35 * size * (fbm(u / (size * 1.7), v / (size * 2.6), seed + 2, 2) - 0.5)
    r = fbm(wu / size, v / (size * 3.2), seed, 3)
    return np.clip(1.0 - np.abs(r - 0.5) * 7.0, 0.0, 1.0) * 2.0 - 1.0


def _wrinkles(u, v, seed, lam=0.019):
    """The creases pack cloth keeps: a few long thin ridges per hand's width, slanting a little and wandering, each
    several centimetres long and fading out at its ends, and a sparser set that crosses them at a steeper slant.
    0..1, 1 on a crest. Two earlier tries, both read wrong in review against the maker's photos: ridges along the
    level lines of a noise field close into loops (cracked paint), and dense wavy ridges every centimetre read as
    crushed vinyl. The real Cordura is smooth with only a few sharp creases running from tack to tack."""
    warp = fbm(u / 0.060, v / 0.030, seed, 3)
    crest = (0.5 + 0.5 * np.cos(2 * math.pi * ((v + 0.22 * u) / lam + 2.4 * warp))) ** 7
    amp = np.clip((fbm(u / 0.045, v / 0.012, seed + 7, 3) - 0.50) / 0.14, 0.0, 1.0)      # one crease long, one wide
    warp2 = fbm(u / 0.05, v / 0.05, seed + 13, 2)
    crest2 = (0.5 + 0.5 * np.cos(2 * math.pi * ((v - 0.60 * u) / (lam * 1.9) + 2.0 * warp2))) ** 8
    amp2 = np.clip((fbm(u / 0.03, v / 0.03, seed + 19, 2) - 0.58) / 0.12, 0.0, 1.0)
    where = np.clip((fbm(u / 0.11, v / 0.08, seed + 23, 2) - 0.44) / 0.16, 0.0, 1.0)      # long stretches lie smooth
    return np.clip(crest * amp + 0.7 * crest2 * amp2, 0.0, 1.0) * (0.1 + 0.9 * where)


def m_cordura(u, v, N, crease=1.0, used=1.0):
    """500D Cordura. Its yarns are half a millimetre apart, finer than the atlas holds, so the weave is drawn as a
    faint grain, not as a grid (a grid a texel or three wide read as carbon fibre). The colour is even: what shape
    the cloth has is in the relief and in a little sheen on each crease, not in light and dark blotches.
    crease: how much of the creasing this piece takes (the stiff back panel: none); used: dust and rubbing."""
    p = max(0.00056, 2.9 * TEXEL)
    w = np.sin(math.pi * u / p) * np.sin(math.pi * v / p)
    grain = N("grain", lambda: fbm(u / 0.0007, v / 0.0007, 15, 2))
    slub = N("slub", lambda: fbm(u / 0.0035, v / 0.0009, 3) * 0.5 + fbm(u / 0.0009, v / 0.0035, 5) * 0.5)
    mott = N("mott", lambda: fbm(u / 0.045, v / 0.045, 9, 4))
    bloom = N("bloom", lambda: fbm(u / 0.11, v / 0.14, 23, 4))
    rub = N("rub", lambda: fbm(u / 0.018, v / 0.026, 29, 3))
    soft = N("soft", lambda: fbm(u / 0.030, v / 0.045, 39, 3))
    wr = N("wr", lambda: _wrinkles(u, v, 45)) * crease
    dust = np.clip((bloom - 0.46) * 2.0, 0.0, 1.0) * (0.55 + 0.45 * rub) * used
    f = (0.96 + 0.030 * w + 0.07 * (grain - 0.5) + 0.09 * (slub - 0.5) + 0.07 * (mott - 0.5) + 0.04 * dust
         + 0.13 * wr - 0.05 * (soft - 0.5) * crease)
    col = _tone((39, 37, 35), f)
    col = col + dust[:, None] * np.array([0.3, 0.5, 0.8], np.float32)[None, :]      # dust reads cooler than the dye
    h = (0.000022 * w + 0.00003 * (grain - 0.5) + 0.00003 * (slub - 0.5) + 0.00050 * (soft - 0.5) * crease
         + 0.00050 * wr)
    return col, 0.20 + 0.02 * w - 0.03 * dust + 0.14 * wr, 0.11 + 0.01 * w + 0.07 * wr, h


def m_cordura_in(u, v, N):
    c, g, s, h = m_cordura(u, v, N)
    return c * 0.9, g, s, h


def m_cordura_taut(u, v, N):
    """The same cloth over the back panel's stiff plates and round the shoulder straps' sleeves: taut, no creases."""
    return m_cordura(u, v, N, crease=0.0, used=0.6)


def _ribbed(u, v, N, rib, pick, depth, base, contrast, gloss, spec, seed):
    """Strap webbing: faint lengthwise ribs, and across them the picks of the weave, which are what the eye reads
    first on the real straps (review against the maker's photos: strong even ribs read as corduroy or ribbed
    rubber)."""
    k = np.floor(v / rib)
    r = np.abs(np.sin(math.pi * v / rib)) ** 0.55              # each lengthwise rib is round
    pick = max(pick, 2.6 * TEXEL)
    pk = 0.5 + 0.5 * np.cos(2 * math.pi * u / pick + math.pi * k)   # the picks along it, staggered rib to rib
    wear = N("wear", lambda: fbm(u / 0.02, v / 0.006, seed, 3))
    fine = N("fine", lambda: fbm(u / 0.0012, v / 0.0012, seed + 3, 2))
    fuzz = N("fuzz", lambda: fbm(u / 0.06, v / 0.02, seed + 7, 3))  # handled webbing greys in soft patches
    wob = N("wob", lambda: fbm(u / 0.004, v / 0.05, seed + 11, 2))  # no two ribs are quite alike
    f = (1.0 - contrast) + contrast * r * (0.55 + 0.45 * pk) * (0.85 + 0.3 * wob) + 0.10 * (wear - 0.5) \
        + 0.12 * (fine - 0.5) + 0.10 * np.clip(fuzz - 0.5, 0, 1)
    h = depth * r * (0.6 + 0.4 * pk)
    return _tone(base, f * 1.12), gloss * (0.8 + 0.4 * r), spec * (0.7 + 0.5 * r), h


def m_web_strap(u, v, N):
    return _ribbed(u, v, N, 0.00195, 0.00105, 0.00008, (42, 41, 39), 0.24, 0.38, 0.27, 21)


def m_web_ret(u, v, N):
    """The thin retention straps: satin, and lighter than the Cordura in every photo."""
    return _ribbed(u, v, N, 0.0020, 0.00105, 0.00006, (46, 45, 43), 0.20, 0.46, 0.32, 31)


def m_web_pals(u, v, N):
    """Coarse PALS webbing as the maker's close shots show it: fine ribs straight across the webbing, a little over
    a millimetre apart, unbroken from edge to edge, over faint lengthwise bands (the first version staggered the
    ribs band by band, and what showed in the game was the bands: stripes along the row, which the real webbing
    does not have)."""
    band, bar = 0.0031, max(0.0011, 3.0 * TEXEL)
    k = np.floor(v / band)
    edge = 0.84 + 0.16 * np.abs(np.sin(math.pi * v / band)) ** 0.4
    b = np.abs(np.sin(math.pi * (u / bar + 0.07 * np.sin(1.7 * k)))) ** 0.7
    wear = N("wear", lambda: fbm(u / 0.03, v / 0.008, 41, 3))
    fine = N("fine", lambda: fbm(u / 0.0015, v / 0.0015, 43, 2))
    f = 0.58 + 0.50 * b * edge + 0.14 * (wear - 0.5) + 0.08 * (fine - 0.5)
    return _tone((37, 36, 34), f * 1.1), 0.26 + 0.14 * b * edge, 0.16 + 0.10 * b * edge, 0.00022 * b * edge


def m_mesh(u, v, N):
    """Vinyl-coated open mesh: yarn pairs round small square holes, a heavier rib every fourth row."""
    c = 0.0026
    fu, fv = u / c - np.floor(u / c), v / c - np.floor(v / c)
    rib = (np.floor(v / c) % 4 == 0)
    du, dv = np.abs(fu - 0.5), np.abs(fv - 0.5)
    half = np.where(rib, 0.16, 0.27)
    hole = np.clip((half - np.maximum(du, dv * np.where(rib, 1.6, 1.0))) / 0.07, 0, 1)     # 1 inside a hole
    yarn = 1.0 - hole
    glint = N("glint", lambda: vnoise(u / 0.0007, v / 0.0007, 51)) ** 3
    lump = np.cos(math.pi * np.clip(np.minimum(du, dv) / 0.5, 0, 1)) * 0.5 + 0.5
    fold = N("fold", lambda: _creases(v, u, 57, 0.045))            # the mesh lies in stacked folds
    f = 0.16 + 0.84 * yarn * (0.72 + 0.25 * lump) + 1.1 * glint * yarn       # black holes, small glints on the vinyl
    f = f * (1.0 + 0.06 * np.maximum(fold, 0))
    return (_tone((27, 27, 26), f * 1.15), 0.12 + 0.50 * yarn, 0.03 + 0.46 * yarn,
            -0.00038 * hole + 0.00008 * lump * yarn + 0.00030 * np.maximum(fold, 0))


def m_litter_web(u, v, N):
    """The litter's own 2 in straps: a heavy basket weave, each cell a short float over two, staggered row to row."""
    cu, cv = 0.0034, 0.0017
    k = np.floor(v / cv)
    fu = (u / cu + 0.5 * k) % 1.0
    fv = (v / cv) % 1.0
    cell = (np.sin(math.pi * fu) ** 0.6) * (np.sin(math.pi * fv) ** 0.5)       # one rounded float per cell
    wear = N("wear", lambda: fbm(u / 0.02, v / 0.01, 61, 3))
    fine = N("fine", lambda: fbm(u / 0.0012, v / 0.0012, 63, 2))
    f = 0.66 + 0.44 * cell + 0.14 * (wear - 0.5) + 0.06 * (fine - 0.5)
    return _tone((31, 31, 30), f), 0.26 + 0.10 * cell, 0.14 + 0.10 * cell, 0.00020 * cell


def _plain(u, v, N, base, gloss, spec, seed, grain=0.07, scratch=0.0, mottle=0.06):
    """Moulded plastic or anodised metal: an even tone with the mould's fine grain, a faint unevenness and, where
    asked, a few fine pale scratches (never blotches: handled plastic rubs, it does not chip)."""
    g = N("g", lambda: fbm(u / 0.0008, v / 0.0008, seed, 2))
    mo = N("mo", lambda: fbm(u / 0.020, v / 0.020, seed + 5, 3))
    f = 1.0 + grain * (g - 0.5) + mottle * (mo - 0.5)
    col = _tone(base, f)
    gl = gloss * (0.94 + 0.12 * mo)
    if scratch:
        def lines():
            a = fbm(u / 0.030, v / 0.0006, seed + 9, 2)
            b = fbm(u / 0.0006, v / 0.022, seed + 11, 2)
            gate = fbm(u / 0.012, v / 0.012, seed + 13, 2)
            return np.clip((np.maximum(a, b) - 0.74) / 0.08, 0, 1) * np.clip((gate - 0.5) / 0.15, 0, 1)
        sc = N("sc", lines)
        col = col * (1.0 + scratch * sc[:, None])
        gl = gl * (1.0 - 0.25 * sc)
    return col, gl, spec * (0.94 + 0.12 * mo), 0.000012 * (g - 0.5)


MAT_FUNCS = {
    "cordura": m_cordura, "cordura_in": m_cordura_in, "web_strap": m_web_strap, "web_pals": m_web_pals,
    "web_ret": m_web_ret, "mesh": m_mesh, "litter_web": m_litter_web,
    "cordura_taut": m_cordura_taut,
    # black acetal is the shiniest thing on the carrier: satin, with broad highlights, and no scratch lines (the
    # crossed scratches read as a hard case's wear, not a buckle's)
    "plastic": lambda u, v, N: _plain(u, v, N, (21, 21, 21), 0.74, 0.55, 71, grain=0.04, mottle=0.04),
    "plastic_gloss": lambda u, v, N: _plain(u, v, N, (17, 17, 17), 0.86, 0.68, 73, grain=0.03, mottle=0.03),
    "cap": lambda u, v, N: _plain(u, v, N, (35, 35, 34), 0.30, 0.18, 75, grain=0.14, scratch=0.30),
    "olive": lambda u, v, N: _plain(u, v, N, (88, 90, 60), 0.46, 0.30, 77, grain=0.05, scratch=0.10, mottle=0.05),
    "olive_btn": lambda u, v, N: _plain(u, v, N, (104, 106, 68), 0.45, 0.30, 79),
    "rivet": lambda u, v, N: _plain(u, v, N, (170, 170, 165), 0.78, 0.80, 81, grain=0.04),
}


def shade_materials(mesh, face, u, v, foot):
    """Per texel: colour, gloss, spec, height. Periodic weaves are averaged over the texel's footprint (2 x 2)."""
    n = len(face)
    col = np.zeros((n, 3), np.float32)
    gloss = np.zeros(n, np.float32)
    spec = np.zeros(n, np.float32)
    height = np.zeros(n, np.float32)
    isl = mesh.isl[face]
    # every island gets its own patch of the noise fields
    ou = (isl * 0.37) % 7.0
    ov = (isl * 0.61) % 5.0
    mat = mesh.fm[face]
    for mi in np.unique(mat):
        name = mesh.mats[mi]
        sel = np.where(mat == mi)[0]
        for a in range(0, len(sel), 1500000):
            s = sel[a:a + 1500000]
            uu, vv, ff = u[s], v[s], foot[s]
            cache = {}

            # the slow noise fields once, at the texel centre, each island offset
            un, vn = uu + ou[s], vv + ov[s]

            def N0(key, fn):
                if key not in cache:
                    cache[key] = fn()
                return cache[key]

            # first pass at the centre to fill the cache (its lambdas close over un, vn through the call below)
            acc = None
            for k, (dx, dy) in enumerate(((0, 0), (-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25))):
                if k == 0:
                    MAT_FUNCS[name](un, vn, N0)
                    continue
                c, g, sp, h = MAT_FUNCS[name](uu + dx * ff, vv + dy * ff, lambda key, fn: cache[key])
                g, sp, h = (np.broadcast_to(np.asarray(z, np.float32), uu.shape) for z in (g, sp, h))
                acc = [c, g, sp, h] if acc is None else [acc[0] + c, acc[1] + g, acc[2] + sp, acc[3] + h]
            col[s], gloss[s], spec[s], height[s] = acc[0] / 4, acc[1] / 4, acc[2] / 4, acc[3] / 4
        log("  %-13s %9d texels" % (name, len(sel)))
    return np.clip(col, 0, 255), np.clip(gloss, 0, 1), np.clip(spec, 0, 1), height


# ---- ambient occlusion through a voxel grid ----------------------------------------------------------------------
class Voxels:
    def __init__(self, mesh, vox=0.001, levels=5, keep=None):
        """keep: which triangles to put in (all when None)."""
        V = mesh.V
        self.vox = vox
        self.lo = V.min(0) - 0.012
        dims = np.ceil((V.max(0) + 0.012 - self.lo) / vox).astype(int)
        m = 2 ** (levels - 1)
        dims = (dims + m - 1) // m * m
        g = np.zeros(dims, bool)
        P = V[mesh.cv[mesh.tri if keep is None else mesh.tri[keep]]]
        e = np.maximum(np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 0], axis=1))
        e = np.maximum(e, np.linalg.norm(P[:, 2] - P[:, 1], axis=1))
        nn = np.maximum(1, np.ceil(e / (0.55 * vox)).astype(int))
        for n in np.unique(nn):
            T = P[nn == n]
            i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1), indexing="ij")
            ok = i + j <= n
            a, b = (i[ok] / n)[None, :, None], (j[ok] / n)[None, :, None]
            Q = T[:, None, 0] * (1 - a - b) + T[:, None, 1] * a + T[:, None, 2] * b
            idx = np.floor((Q.reshape(-1, 3) - self.lo) / vox).astype(int)
            g[idx[:, 0], idx[:, 1], idx[:, 2]] = True
        self.g = [g]
        for _ in range(levels - 1):
            a = self.g[-1]
            s = a.shape
            self.g.append(a.reshape(s[0] // 2, 2, s[1] // 2, 2, s[2] // 2, 2).max(axis=(1, 3, 5)))
        log("voxels %s at %.1f mm, %.1f%% filled" % (tuple(dims), vox * 1000, 100 * g.mean()))

    def hit(self, Q, level):
        s = self.vox * (2 ** level)
        g = self.g[level]
        idx = np.floor((Q - self.lo) / s).astype(np.int64)
        ok = ((idx >= 0) & (idx < np.array(g.shape))).all(1)
        out = np.zeros(len(Q), bool)
        i = idx[ok]
        out[ok] = g[i[:, 0], i[:, 1], i[:, 2]]
        return out


def ambient(vox, pos, nrm, rays=20, reach=0.10, seed=3):
    """Open sky seen from each point, 0..1: cosine-weighted rays marched through the voxel pyramid; a near hit
    darkens more than a far one."""
    rng = np.random.default_rng(seed)
    steps = np.array([1.0, 2.0, 3.0, 4.5, 6.5, 9.0, 12.5, 17.0, 23.0, 31.0, 42.0, 57.0, 77.0, 100.0]) * 0.001
    steps = steps[steps <= reach + 1e-9]
    level = np.clip(np.floor(np.log2(np.maximum(steps / 0.001 / 3.5, 1.0))).astype(int), 0, len(vox.g) - 1)
    out = np.zeros(len(pos), np.float32)
    # one set of directions for all points, in each point's own frame (n, t, b)
    r1, r2 = (np.arange(rays) + rng.random(rays)) / rays, rng.random(rays)
    cz = np.sqrt(1 - r1)
    sr = np.sqrt(r1)
    ph = 2 * math.pi * (np.arange(rays) * 0.61803398875 + r2 * 0.2)
    for a in range(0, len(pos), 400000):
        p, n = pos[a:a + 400000], nrm[a:a + 400000]
        ref = np.where(np.abs(n[:, [2]]) < 0.9, np.array([[0.0, 0.0, 1.0]]), np.array([[1.0, 0.0, 0.0]]))
        t = np.cross(ref, n)
        t /= np.linalg.norm(t, axis=1)[:, None]
        b = np.cross(n, t)
        p0 = p + n * 0.0016
        open_ = np.zeros(len(p), np.float32)
        for k in range(rays):
            d = t * (sr[k] * math.cos(ph[k])) + b * (sr[k] * math.sin(ph[k])) + n * cz[k]
            vis = np.ones(len(p), np.float32)
            alive = np.ones(len(p), bool)
            for s, lv in zip(steps, level):
                idx = np.where(alive)[0]
                if not len(idx):
                    break
                h = vox.hit(p0[idx] + d[idx] * s, lv)
                got = idx[h]
                vis[got] = 1.0 - (1.0 - s / reach) ** 1.5
                alive[got] = False
            open_ += vis
        out[a:a + 400000] = open_ / rays
    return out


def skylight(vox, pos, nrm, axis=(0.0, 0.45, 0.9), spread=0.5, rays=10, reach=0.05, seed=5):
    """Soft shadow of a broad light from above and outside (axis, in the carrier's frame: it is worn upright, the
    pocket's front away from him): the share of that light, 0..1, that reaches each point past the rest of the
    carrier. A point turned away from the light gets 1: that light never reached it and the game shades it."""
    rng = np.random.default_rng(seed)
    ax = np.array(axis, float)
    ax /= np.linalg.norm(ax)
    e1 = np.cross(ax, [1.0, 0.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(ax, e1)
    r = np.sqrt((np.arange(rays) + rng.random(rays)) / rays) * spread
    ph = 2 * math.pi * (np.arange(rays) * 0.61803398875 + rng.random(rays) * 0.2)
    D = ax[None, :] + (r * np.cos(ph))[:, None] * e1[None, :] + (r * np.sin(ph))[:, None] * e2[None, :]
    D /= np.linalg.norm(D, axis=1)[:, None]
    steps = np.array([1.0, 2.0, 3.0, 4.5, 6.5, 9.0, 12.5, 17.0, 23.0, 31.0, 42.0, 57.0, 77.0, 100.0]) * 0.001
    steps = steps[steps <= reach + 1e-9]
    level = np.clip(np.floor(np.log2(np.maximum(steps / 0.001 / 3.5, 1.0))).astype(int), 0, len(vox.g) - 1)
    out = np.ones(len(pos), np.float32)
    for a in range(0, len(pos), 400000):
        p, n = pos[a:a + 400000], nrm[a:a + 400000]
        p0 = p + n * 0.0016
        got_light = np.zeros(len(p), np.float32)
        faced = np.zeros(len(p), np.float32)
        for k in range(rays):
            d = D[k]
            face = (n @ d) > 0.08
            idx0 = np.where(face)[0]
            vis = np.ones(len(idx0), np.float32)
            alive = np.ones(len(idx0), bool)
            for s, lv in zip(steps, level):
                idx = np.where(alive)[0]
                if not len(idx):
                    break
                h = vox.hit(p0[idx0[idx]] + d[None, :] * s, lv)
                got = idx[h]
                vis[got] = 1.0 - (1.0 - s / reach) ** 1.5
                alive[got] = False
            got_light[idx0] += vis
            faced[idx0] += 1.0
        ok = faced > 0
        res = np.ones(len(p), np.float32)
        res[ok] = got_light[ok] / faced[ok]
        out[a:a + 400000] = res
    return out


def skylight2(vox, pos, nrm):
    """skylight for both faces: what faces away from the wearer is lit from above and in front, what faces him
    (the back panel with its straps, handle ends and tabs) from above and behind, so the spare strap and every
    tab throw their soft shadow on the panel too."""
    front = skylight(vox, pos, nrm)
    rear = skylight(vox, pos, nrm, axis=(0.0, -0.45, 0.9), seed=6)
    return np.where(nrm[:, 1] < -0.15, rear, front).astype(np.float32)


# ---- stitch lines into atlas pixels ------------------------------------------------------------------------------
def closest_on_tris(p, A, B, C):
    """Closest point on each triangle (K, 3) x 3 to the point p; returns barycentric weights (K, 3) and distance."""
    ab, ac, ap = B - A, C - A, p - A
    d1, d2 = np.sum(ab * ap, 1), np.sum(ac * ap, 1)
    bp = p - B
    d3, d4 = np.sum(ab * bp, 1), np.sum(ac * bp, 1)
    cp = p - C
    d5, d6 = np.sum(ab * cp, 1), np.sum(ac * cp, 1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = va + vb + vc
    den = np.where(np.abs(den) < 1e-30, 1e-30, den)
    v, w = vb / den, vc / den
    W = np.stack([1 - v - w, v, w], 1)
    # outside the face: clamp to the edges
    bad = (W < 0).any(1)
    if bad.any():
        best = np.full(bad.sum(), 1e9)
        Wb = W[bad].copy()
        for i0, i1, P0, P1 in ((0, 1, A, B), (1, 2, B, C), (2, 0, C, A)):
            e = (P1 - P0)[bad]
            t = np.clip(np.sum((p - P0[bad]) * e, 1) / np.maximum(np.sum(e * e, 1), 1e-30), 0, 1)
            q = P0[bad] + e * t[:, None]
            dd = np.linalg.norm(q - p, axis=1)
            better = dd < best
            best = np.where(better, dd, best)
            cand = np.zeros_like(Wb)
            cand[:, i0], cand[:, i1] = 1 - t, t
            Wb[better] = cand[better]
        W[bad] = Wb
    Q = A * W[:, [0]] + B * W[:, [1]] + C * W[:, [2]]
    return W, np.linalg.norm(Q - p, axis=1)


def stitch_table(mesh, px):
    tri_geo = mesh.fg[mesh.tri_face]
    P = mesh.V[mesh.cv[mesh.tri]]
    cen = P.mean(1)
    names = {g.name: i for i, g in enumerate(mesh.geos)}
    rows, start, count, kind, width, spi, thread, threads = [], [], [], [], [], [], [], []
    lost = hinted = 0
    for g in mesh.geos:
        tsel = np.where(tri_geo == names[g.name])[0]
        if not len(tsel):
            continue
        A, B, C, cn = P[tsel, 0], P[tsel, 1], P[tsel, 2], cen[tsel]
        Tuv = mesh.cuv[mesh.tri[tsel]]
        rad = np.linalg.norm(P[tsel] - cn[:, None], axis=2).max(1)
        for s in g.stitches:
            pts = np.asarray(s["pts"], float)
            seg = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            out = []
            hint = s.get("uv")
            hint = None if hint is None else np.asarray(hint, float)
            for i, (p, d) in enumerate(zip(pts, seg)):
                dc = np.maximum(np.linalg.norm(cn - p, axis=1) - rad, 0.0)     # no triangle is nearer than this
                up = np.linalg.norm(A - p, axis=1)                             # and each is at least this near
                near = np.where(dc <= up.min() + 0.002)[0]
                W, dist = closest_on_tris(p, A[near], B[near], C[near])
                j = int(np.argmin(dist))
                if dist[j] > 0.003:
                    lost += 1
                    continue
                Wj = W[j]
                if hint is not None and np.isfinite(hint[i]).all():
                    # the maker gave this point's own uv: the triangle of this piece that holds that uv AND lies
                    # where the point is (several islands of a piece can share uv values)
                    ok = np.where(dist < 0.002)[0]
                    T = Tuv[near[ok]]
                    e0, e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], hint[i] - T[:, 0]
                    den = e0[:, 0] * e1[:, 1] - e0[:, 1] * e1[:, 0]
                    den = np.where(np.abs(den) < 1e-18, 1e-18, den)
                    b1 = (e2[:, 0] * e1[:, 1] - e2[:, 1] * e1[:, 0]) / den
                    b2 = (e0[:, 0] * e2[:, 1] - e0[:, 1] * e2[:, 0]) / den
                    bw = np.stack([1 - b1 - b2, b1, b2], 1)
                    inside = bw.min(1) > -0.02
                    if inside.any():
                        at3 = (A[near[ok]] * bw[:, [0]] + B[near[ok]] * bw[:, [1]] + C[near[ok]] * bw[:, [2]])
                        off = np.where(inside, np.linalg.norm(at3 - p, axis=1), 9.0)
                        m = int(np.argmin(off))
                        if off[m] < 0.0015:
                            j, Wj = int(ok[m]), np.clip(bw[m], 0.0, 1.0) / np.clip(bw[m], 0.0, 1.0).sum()
                            hinted += 1
                q = (px[mesh.tri[tsel[near[j]]]] * Wj[:, None]).sum(0)
                out.append((q[0], q[1], d, mesh.tri_face[tsel[near[j]]]))
            if len(out) < 2:
                continue
            start.append(len(rows))
            count.append(len(out))
            rows += out
            kind.append(KINDS[s["kind"]])
            width.append(float(s.get("width", 0.0)))
            spi.append(float(s.get("spi", 0.0)))
            t = s.get("thread", "grey")
            if t not in threads:
                threads.append(t)
            thread.append(threads.index(t))
    if lost:
        log("stitch points more than 3 mm off their piece (dropped): %d" % lost)
    log("stitch points placed by their own uv: %d" % hinted)
    return dict(st_pts=np.array(rows, np.float64).reshape(-1, 4), st_start=np.array(start, np.int64),
                st_count=np.array(count, np.int64), st_kind=np.array(kind, np.int64), st_width=np.array(width),
                st_spi=np.array(spi), st_thread=np.array(thread, np.int64), st_threads=np.array(threads))


# ---- all of it --------------------------------------------------------------------------------------------------
def dilate(img, valid, n=PAD + 3):
    """Colours spread outward from the islands into the empty atlas, so filtering never drags the background in."""
    img = img.copy()
    valid = valid.copy()
    for _ in range(n):
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            src = np.roll(valid, (dy, dx), (0, 1))
            take = src & ~valid
            if take.any():
                img[take] = np.roll(img, (dy, dx), (0, 1))[take]
                valid = valid | take
    return img


def bake(geos, out_dir, size=4096, ao_size=None, rays=20, groups=None):
    """groups: per piece 0 (in every variant of the model) or 1, 2, ... (in that variant only). The pieces of one
    variant do not shade the pieces of another; what is in every variant is shaded as it stands in variant 1."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    mesh = Mesh(geos)
    log("mesh: %d pieces, %d faces, %d triangles, %d islands" % (len(geos), len(mesh.fs), len(mesh.tri), mesh.isl.max() + 1))
    ppm, px, kden = pack(mesh, size)
    global TEXEL
    TEXEL = 1.0 / ppm
    tid, b0, b1 = rasterize(mesh, px, size)
    valid = tid >= 0
    log("rasterized: %.1f%% of texels covered" % (100 * valid.mean()))
    yy, xx = np.nonzero(valid)
    t = tid[yy, xx]
    w0, w1 = b0[yy, xx].astype(np.float64), b1[yy, xx].astype(np.float64)
    w2 = 1 - w0 - w1
    c = mesh.tri[t]
    face = mesh.tri_face[t]
    uvm = mesh.cuv[c[:, 0]] * w0[:, None] + mesh.cuv[c[:, 1]] * w1[:, None] + mesh.cuv[c[:, 2]] * w2[:, None]
    foot = (1.0 / (ppm * kden[mesh.isl[face]])).astype(np.float64)
    col, gloss, spec, height = shade_materials(mesh, face, uvm[:, 0], uvm[:, 1], foot)
    # relief -> tangent-space normal (x right, y up in uv, z out)
    hmap = np.zeros((size, size), np.float32)
    hmap[yy, xx] = height
    kmap = np.ones((size, size), np.float32)
    kmap[yy, xx] = kden[mesh.isl[face]]
    hmap = dilate(hmap, valid)
    gy, gx = np.gradient(hmap)
    nrm = np.stack([-gx * ppm * kmap, gy * ppm * kmap, np.ones_like(hmap)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    del hmap, gx, gy
    # ambient occlusion on a coarser grid of the same atlas
    step = max(1, size // (ao_size or min(size, 2048)))
    sub = (yy % step == 0) & (xx % step == 0)
    cs = c[sub]
    pos = (mesh.V[mesh.cv[cs[:, 0]]] * w0[sub, None] + mesh.V[mesh.cv[cs[:, 1]]] * w1[sub, None]
           + mesh.V[mesh.cv[cs[:, 2]]] * w2[sub, None])
    nn = mesh.cn[cs[:, 0]] * w0[sub, None] + mesh.cn[cs[:, 1]] * w1[sub, None] + mesh.cn[cs[:, 2]] * w2[sub, None]
    nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    if groups is None or not any(groups):
        vx = Voxels(mesh)
        ao = ambient(vx, pos, nn, rays)
        sky = skylight2(vx, pos, nn)
    else:
        grp = np.asarray(groups)
        tri_grp = grp[mesh.fg[mesh.tri_face]]
        pt_grp = grp[mesh.fg[face[sub]]]
        ao = np.zeros(len(pos), np.float32)
        sky = np.ones(len(pos), np.float32)
        for g in range(1, int(grp.max()) + 1):
            mine = (pt_grp == g) | ((pt_grp == 0) & (g == 1))
            if mine.any():
                vx = Voxels(mesh, keep=(tri_grp == 0) | (tri_grp == g))
                ao[mine] = ambient(vx, pos[mine], nn[mine], rays)
                sky[mine] = skylight2(vx, pos[mine], nn[mine])
    log("ambient occlusion: %d points, mean %.2f; light from above: mean %.2f" % (len(ao), ao.mean(), sky.mean()))

    def to_atlas(vals):
        m = np.zeros((size // step, size // step), np.float32)
        vs = np.zeros(m.shape, bool)
        m[yy[sub] // step, xx[sub] // step] = vals
        vs[yy[sub] // step, xx[sub] // step] = True
        m = dilate(m, vs, 4)
        return Image.fromarray(np.clip(m * 255 + 0.5, 0, 255).astype(np.uint8), "L").resize((size, size), Image.Resampling.BILINEAR)

    ao_img = to_atlas(ao)
    sky_img = to_atlas(sky)
    # write
    u8 = lambda a: np.clip(a + 0.5, 0, 255).astype(np.uint8)
    cmap = np.zeros((size, size, 3), np.float32)
    cmap[yy, xx] = col
    Image.fromarray(u8(dilate(cmap, valid)), "RGB").save(out_dir / "bake_albedo.png")
    for name, arr in (("gloss", gloss), ("spec", spec)):
        m = np.zeros((size, size), np.float32)
        m[yy, xx] = arr * 255
        Image.fromarray(u8(dilate(m, valid)), "L").save(out_dir / ("bake_%s.png" % name))
    Image.fromarray(u8((nrm * 0.5 + 0.5) * 255), "RGB").save(out_dir / "bake_normal.png")
    ao_img.save(out_dir / "bake_ao.png")
    sky_img.save(out_dir / "bake_sky.png")
    table = stitch_table(mesh, px)
    log("stitch lines: %d, points %d" % (len(table["st_start"]), len(table["st_pts"])))
    np.savez_compressed(out_dir / "bag_mesh.npz", size=size, px_per_m=ppm, verts=mesh.V, corner_vert=mesh.cv,
                        corner_uv=np.stack([px[:, 0] / size, 1.0 - px[:, 1] / size], 1), corner_normal=mesh.cn,
                        face_start=mesh.fs, face_count=mesh.fc, face_mat=mesh.fm, face_piece=mesh.fg,
                        mat_names=np.array(mesh.mats), piece_names=np.array([g.name for g in geos]),
                        piece_group=np.array(groups if groups is not None else [0] * len(geos)), **table)
    log("wrote", out_dir)
    return mesh


if __name__ == "__main__":
    import assemble
    out = sys.argv[1]
    size = int(sys.argv[2]) if len(sys.argv) > 2 else 4096
    geos = assemble.build(L.studio(), quiet=True)
    bake(geos, out, size)
