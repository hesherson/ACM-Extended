"""Synthetic ultrasound image generator for the ACME eFAST feature, version 1.

Builds each frame the way a scanner does, in simplified form:
  1. a scene of tissues in millimeters (echogenicity per tissue, bright specular
     interfaces such as skin, fascia, rib cortex, pleura and diaphragm),
  2. random complex scatterers weighted by that scene, plus coherent interface echoes,
  3. a point spread function (short axially, wider laterally, widest away from focus),
  4. envelope detection, shadowing behind bone and air, depth gain, log compression,
  5. for the curved probe, scan conversion from beam space to the fan-shaped picture,
  6. light frame persistence.
Nothing here is a real patient image. Real images are look references only.

Probe set-ups (chosen to match common lung and eFAST practice):
  linear: 38 mm footprint, 60 mm depth, focus near the pleural line.
  curved: 45 mm radius, 70 degree sector, 150 mm depth, coronal view at the
          posterior axillary line, head to the screen left (marker side).

Chest wall geometry (linear): pleural line about 5 mm below the rib line and about
2.5 cm of pleural line between two rib shadows in an adult (Lichtenstein, the
pleural line and bat sign, NYSORA). A-lines repeat at the skin-to-pleura distance.

Usage: python3 gen_efast.py OUT_DIR [--size 512] [--frames 32] [--no-overlay]
Writes OUT_DIR/<kind>_<frame>.png for each loop and OUT_DIR/mmode_<kind>.png.
"""
import argparse
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ------------------------------------------------------------------ signal helpers


def gblur(a, sigma, axis):
    """Gaussian blur along one axis with FFT (works for complex arrays)."""
    if sigma < 0.3:
        return a
    r = int(math.ceil(4 * sigma))
    pw = [(0, 0)] * a.ndim
    pw[axis] = (r, r)
    b = np.pad(a, pw)
    n = b.shape[axis]
    g = np.exp(-2.0 * (math.pi * sigma * np.fft.fftfreq(n)) ** 2)
    sh = [1] * a.ndim
    sh[axis] = n
    out = np.fft.ifft(np.fft.fft(b, axis=axis) * g.reshape(sh), axis=axis)
    if not np.iscomplexobj(a):
        out = out.real
    sl = [slice(None)] * a.ndim
    sl[axis] = slice(r, r + a.shape[axis])
    return out[tuple(sl)]


def lat_blur(a, sig_rows):
    """Lateral blur (axis 1) whose width changes with depth (one sigma per row)."""
    lo, hi = float(sig_rows.min()), float(sig_rows.max())
    if hi - lo < 0.25:
        return gblur(a, (lo + hi) / 2, 1)
    lv = np.linspace(lo, hi, 5)
    outs = [gblur(a, s, 1) for s in lv]
    t = (sig_rows - lo) / (hi - lo) * (len(lv) - 1)
    i = np.clip(np.floor(t).astype(int), 0, len(lv) - 2)
    w = (t - i)[:, None]
    res = np.empty_like(outs[0])
    for k in range(len(lv) - 1):
        m = i == k
        res[m] = outs[k][m] * (1 - w[m]) + outs[k + 1][m] * w[m]
    return res


def cnoise(rng, shape):
    """Circular complex Gaussian scatterers, unit power."""
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)) / math.sqrt(2)


def streaks(rng, shape, sx, sy, power=2.0, shear=0.0):
    """Long thin bright streaks (muscle fibers, fat septa). sx, sy in pixels."""
    n = rng.standard_normal((shape[0], shape[1] + 64))
    if shear:
        rows = np.arange(shape[0])
        idx = (np.arange(shape[1])[None, :] + (rows[:, None] * shear).astype(int)) % n.shape[1]
        n = np.take_along_axis(n, idx, axis=1)
    else:
        n = n[:, :shape[1]]
    n = gblur(gblur(n, sx, 1), sy, 0)
    n /= n.std() + 1e-9
    return np.clip(n - 0.3, 0, None) ** power


def logc(amp, ref, dr=60.0, floor=5.0, gamma=1.08):
    """Log compression to display gray levels (fixed gain: ref is the same for a probe)."""
    db = 20 * np.log10(np.maximum(amp / ref, 1e-7))
    v = np.clip((db + dr) / dr, 0, 1) ** gamma
    return floor + (255 - floor) * v


def despeckle(img, amount=0.45, sx=1.6, sy=0.9):
    """Scanner-style speckle reduction: blend with a smoothed copy in the log domain."""
    sm = gblur(gblur(img, sx, 1), sy, 0)
    return (1 - amount) * img + amount * sm


def breath(ph):
    """Breath cycle 0..1: inspiration, expiration, end-expiratory pause. Returns 0..1."""
    ph %= 1.0
    if ph < 0.38:
        return 0.5 - 0.5 * math.cos(math.pi * ph / 0.38)
    if ph < 0.85:
        return 0.5 + 0.5 * math.cos(math.pi * (ph - 0.38) / 0.47)
    return 0.0


def persist(frames, keep=0.35):
    """Frame averaging as on a real scanner (cyclic so the loop has no seam)."""
    out = []
    for i, f in enumerate(frames):
        out.append((1 - keep) * f + keep * frames[i - 1])
    return out


# ------------------------------------------------------------------ linear probe, chest wall

LD, LW = 60.0, 38.0              # depth and footprint, mm
LH = 512                         # rows
DY = LD / LH                     # mm per pixel (same laterally)
LWP = int(round(LW / DY))        # 324 columns
PLEURA = 19.0                    # skin to pleural line, mm
RIB_LINE = 14.0                  # skin to rib surface, mm (pleura 5 mm deeper)
RIB_HALF = 9.5                   # half width of a rib under the probe, mm
SLIDE_MM = 2.2                   # lateral excursion of the visceral pleura per breath
MARGIN = 48                      # spare columns so the lung can slide


def mm(v):
    return v / DY


class LinearScene:
    """Static chest wall plus a sliding lung, for one probe position."""

    def __init__(self, ribs_mm, seed=11):
        self.rng = np.random.default_rng(seed)
        H, W = LH, LWP
        y = (np.arange(H)[:, None] + 0.5) * DY * np.ones((1, W))
        x = (np.arange(W)[None, :] + 0.5) * DY * np.ones((H, 1))
        self.y, self.x = y, x
        r = self.rng
        # diffuse echogenicity of the wall (power)
        E = np.full((H, W), 0.02)
        E[y < 1.6] = 0.30                                        # dermis
        fat = (y >= 1.6) & (y < 6.2)
        E[fat] = 0.05
        E += 0.9 * streaks(r, (H, W), mm(2.5), mm(0.06), shear=0.12) * fat
        mus = (y >= 6.2) & (y < 12.6)                             # pectoralis
        E[mus] = 0.11
        E += 0.9 * streaks(r, (H, W), mm(6.0), mm(0.05), shear=0.06) * mus
        icm = (y >= 12.6) & (y < PLEURA)                          # intercostal muscles
        E[icm] = 0.09
        E += 0.7 * streaks(r, (H, W), mm(3.5), mm(0.05), shear=-0.22) * icm
        # coherent interfaces (amplitude)
        wav = lambda a, p: a * np.sin(x / p + r.uniform(0, 6)) + 0.6 * a * np.sin(x / (p * 0.37) + r.uniform(0, 6))
        uneven = lambda: 0.55 + 0.9 * np.clip(gblur(r.standard_normal(W), mm(2.0), 0) * 6 + 0.5, 0, 1)[None, :]
        S = np.zeros((H, W))
        S += 3.0 * np.exp(-((y - 0.35) / 0.18) ** 2)                       # skin
        S += 1.3 * uneven() * np.exp(-((y - 6.2 - wav(0.45, 6.0)) / 0.16) ** 2)   # superficial fascia
        S += 1.2 * uneven() * np.exp(-((y - 12.6 - wav(0.35, 7.5)) / 0.16) ** 2)  # deep fascia
        for fy in (3.1, 4.4, 8.4, 10.3):                                     # minor septa
            S += 0.45 * uneven() * np.exp(-((y - fy - wav(0.5, 4.0 + fy)) / 0.13) ** 2) * (uneven() > 1.0)
        # ribs: bright curved cortex, shadow beneath
        shadow = np.ones((H, W))
        for rb in ribs_mm:
            # a rib is its center x, or (center x, half width, depth, curve) for other bones
            xc, half, rdep, curve = rb if isinstance(rb, tuple) else (rb, RIB_HALF, RIB_LINE, 1.3)
            d = (x - xc) / half
            on = np.abs(d) < 1.0
            top = rdep + curve * d * d
            cortex = np.exp(-((y - top) / 0.22) ** 2) * on * np.clip(1.25 - np.abs(d) ** 2, 0, 1)
            S += 4.0 * cortex
            E += 0.06 * on * (y > top) * (y < top + 1.2)                     # a little cancellous echo
            shadow = np.where(on & (y > top + 0.45), 0.05, shadow)
        self.E, self.S, self.shadow = E, S, shadow
        self.phase_s = np.exp(1j * gblur(r.standard_normal((H, W)), 6, 1) * 2.0)
        self.wall_sc = cnoise(r, (H, W))
        # lung side: wide fields so the visceral surface can slide
        Wl = W + 2 * MARGIN
        self.lung_sc = gblur(cnoise(r, (H, Wl)), mm(0.5), 1)
        self.lung_sc /= np.abs(self.lung_sc).std() * 1.25
        self.lung_tex = gblur(r.standard_normal(Wl), 10, 0)               # visceral pleura texture
        self.lung_tex = 0.75 + 0.5 * (self.lung_tex - self.lung_tex.min()) / np.ptp(self.lung_tex)
        self.bline_sc = 0.75 + 0.6 * gblur(cnoise(r, (H, Wl)), mm(3.0), 0)  # long vertical grain
                # point spread function: focus at the pleural line
        depth = y[:, 0]
        self.psf_lat = mm(0.22 + 0.010 * np.abs(depth - PLEURA))         # sigma in px
        self.psf_ax = mm(0.11)

    def frame(self, rng, shift_mm, ptx_from_mm=None, blines=(), aline_gain=1.0):
        """One frame. shift_mm: lateral lung position. ptx_from_mm: columns at or right of
        this x are pneumothorax (no lung against the wall); None = lung everywhere,
        -1 = pneumothorax everywhere."""
        H, W = LH, LWP
        y, x = self.y, self.x
        s = int(round(mm(shift_mm)))
        sl = slice(MARGIN - s, MARGIN - s + W)
        below = y > PLEURA + 0.25
        dep = np.clip(y - PLEURA, 0, None)
        # which columns touch the lung
        if ptx_from_mm is None:
            lungw = np.ones(W)
        elif ptx_from_mm < 0:
            lungw = np.zeros(W)
        else:
            lungw = np.clip((ptx_from_mm - x[0]) / 0.8 + 0.5, 0, 1)        # soft lung point edge
        lungw = lungw[None, :]
        # artifact field below the pleural line
        haze = 0.05 * np.exp(-dep / 28.0) + 0.012
        al = np.zeros((H, W))
        k = 2
        while PLEURA * k < LD + 5:
            al += 1.0 / (k - 1) ** 0.8 * np.exp(-((y - PLEURA * k) / (0.30 + 0.12 * k)) ** 2)
            k += 1
        moving = self.lung_sc[:, sl]
        shimmer = 0.55 * moving + 0.45 * cnoise(rng, (H, W))
        static = self.lung_sc[:, MARGIN:MARGIN + W]
        lung_field = lungw * shimmer + (1 - lungw) * static
        aline_amp = al * (1.0 + (aline_gain - 1.0) + 0.35 * (1 - lungw))
        field_below = np.sqrt(haze) * lung_field + np.sqrt(aline_amp * 0.9) * (0.6 + 0.4 * static)
        # B-lines: from the pleural line to the bottom, move with sliding, erase A-lines
        bmask = np.zeros((H, W))
        for bx in blines:
            cx = bx + shift_mm
            wid = 0.45 + dep * 0.010
            bmask = np.maximum(bmask, np.exp(-((x - cx) / wid) ** 2))
        if blines:
            bfield = np.sqrt(1.6 * np.exp(-dep / 160.0)) * self.bline_sc[:, sl]
            field_below = field_below * (1 - 0.92 * bmask) + bmask * bfield
        # pleural line: visceral side glitters when sliding
        tex = lungw[0] * self.lung_tex[sl] + (1 - lungw[0]) * self.lung_tex[MARGIN:MARGIN + W]
        pl_amp = 4.5 * tex[None, :] * np.exp(-((y - PLEURA) / 0.30) ** 2)
        field = np.sqrt(self.E) * self.wall_sc * ~below + field_below * below * self.shadow  # nothing deep to a rib
        field = field + (self.S + pl_amp * self.shadow) * self.phase_s
        field = field * self.shadow
        env = np.abs(lat_blur(gblur(field, self.psf_ax, 0), self.psf_lat))
        env = env + 0.010 * np.abs(gblur(cnoise(rng, (H, W)), 0.8, 0))  # receiver noise
        env *= (1.0 - 0.12 * y / LD)                                      # residual attenuation
        return env


LIN_REF = 6.5


def linear_loop(kind, frames, seed=11):
    ribs = {"on_rib": (19.0,), "on_rib_ptx": (19.0,), "along_space": (),
            "bone": ((19.0, 40.0, 7.5, 0.6),)}.get(kind, (19.0 - 12.5 - RIB_HALF, 19.0 + 12.5 + RIB_HALF))
    sc = LinearScene(ribs, seed)
    out = []
    for f in range(frames):
        ph = f / frames
        rng = np.random.default_rng(seed * 1000 + f)
        b = breath(ph)
        if kind in ("normal", "on_rib", "along_space", "bone"):
            env = sc.frame(rng, SLIDE_MM * b)
        elif kind == "blines":
            env = sc.frame(rng, SLIDE_MM * b, blines=(15.0, 24.5))
        elif kind in ("ptx", "on_rib_ptx"):
            env = sc.frame(rng, 0.0, ptx_from_mm=-1)
        elif kind == "pulse":          # apnea, lung against the wall: heartbeat only
            beats = 6
            env = sc.frame(rng, 0.18 * math.sin(2 * math.pi * beats * ph) ** 3)
        elif kind == "pulse1":         # one heartbeat per loop
            env = sc.frame(rng, 0.22 * math.sin(2 * math.pi * ph) ** 3)
        elif kind == "lung_point":     # lung comes into view on inspiration
            env = sc.frame(rng, SLIDE_MM * b, ptx_from_mm=12.0 + 15.0 * b)
        else:
            raise ValueError(kind)
        out.append(despeckle(logc(env, LIN_REF, dr=55.0)))
    return persist(out)


def linear_mmode(kind, seed=11, T=512, seconds=8.0):
    """M-mode line through the middle of the intercostal space."""
    sc = LinearScene((19.0 - 12.5 - RIB_HALF, 19.0 + 12.5 + RIB_HALF), seed)
    H = LH
    y = sc.y[:, 0]
    col = LWP // 2
    rng = np.random.default_rng(seed + 5)
    # wall column: static envelope
    wall = sc.frame(np.random.default_rng(1), 0.0, ptx_from_mm=-1)
    below = y > PLEURA + 0.25
    # lung: envelope of the wide lung field with the same PSF, sampled at the sliding position
    Wl = LWP + 2 * MARGIN
    dep = np.clip(y - PLEURA, 0, None)
    haze = (0.05 * np.exp(-dep / 28.0) + 0.012)[:, None]
    al = np.zeros(H)
    k = 2
    while PLEURA * k < LD + 5:
        al += 1.0 / (k - 1) ** 0.8 * np.exp(-((y - PLEURA * k) / (0.30 + 0.12 * k)) ** 2)
        k += 1
    psf = sc.psf_lat
    lung_env = np.abs(lat_blur(gblur(np.sqrt(haze) * sc.lung_sc, sc.psf_ax, 0), psf))
    static_al = np.abs(lat_blur(gblur(np.sqrt(al[:, None] * 0.9) * (0.6 + 0.4 * sc.lung_sc), sc.psf_ax, 0), psf))
    strip = np.zeros((H, T))
    for t in range(T):
        tsec = t / T * seconds
        b = breath(tsec / 4.0)
        if kind == "seashore":
            sliding = True
        elif kind == "barcode":
            sliding = False
        else:                                   # lung point: lung present while x_lp > col
            sliding = (12.0 + 15.0 * b) > LW / 2
        if sliding:
            pos = MARGIN + col - mm(SLIDE_MM * b)
            i0 = int(math.floor(pos))
            w = pos - i0
            lc = (1 - w) * lung_env[:, i0] + w * lung_env[:, i0 + 1]
            fresh = np.abs(gblur(cnoise(rng, H), sc.psf_ax * 1.5, 0)) * np.sqrt(haze[:, 0]) * 1.1
            lc = 0.35 * lc + 0.65 * fresh
            lc = lc + static_al[:, MARGIN + col] * 0.45
        else:
            lc = wall[:, col]
        c = np.where(below, lc, wall[:, col])
        c = c * (1 + 0.03 * rng.standard_normal(H))
        strip[:, t] = c
    strip = gblur(strip, 0.45, 1)
    return logc(strip, LIN_REF, dr=55.0)


# ------------------------------------------------------------------ curved probe, lung base

R0 = 45.0                     # probe radius, mm
CD = 150.0                    # depth, mm
HALF = math.radians(35.0)     # half sector angle
NR, NL = 600, 256             # beam-space samples (depth x lines)
DR = CD / NR
TH = np.linspace(-HALF, HALF, NL)
DTH = TH[1] - TH[0]
WALL = 16.0                   # chest wall thickness along the beam, mm
SPINE_Y = 138.0

WALL_C, LIVER, FLUID, LUNGT, AIR, BONE = 0, 1, 2, 3, 4, 5
CUR_REF = 6.0


class CurvedScene:
    """Coronal view of the right lung base: chest wall, liver, diaphragm, spine,
    and above the diaphragm either aerated lung (mirror image, curtain) or fluid."""

    def __init__(self, seed=21, ribs_deg=((-35.0, -30.5), (29.0, 35.0))):
        self.rng = np.random.default_rng(seed)
        r = (np.arange(NR) + 0.5) * DR
        self.r = r
        R, T = np.meshgrid(r, TH, indexing="ij")
        self.X = (R0 + R) * np.sin(T)
        self.Y = (R0 + R) * np.cos(T) - R0
        self.R = R
        g = self.rng
        # wall layers follow the probe face (arcs)
        E = np.full((NR, NL), 0.03)
        E[R < 1.4] = 0.25
        E += 0.35 * streaks(g, (NR, NL), 6, 0.5, shear=0.0) * ((R > 1.4) & (R < 6))
        E += 0.25 * streaks(g, (NR, NL), 9, 0.4) * ((R >= 6) & (R < WALL))
        self.wallE = E
        S = 2.4 * np.exp(-((R - 0.4) / 0.35) ** 2) + 0.9 * np.exp(-((R - 6.0) / 0.4) ** 2) + 0.7 * np.exp(-((R - WALL + 0.5) / 0.5) ** 2)
        self.wallS = S
        self.wall_sc = cnoise(g, (NR, NL))
        self.rib_lines = np.zeros(NL, bool)
        for a, b in ribs_deg:
            self.rib_lines |= (np.degrees(TH) >= a) & (np.degrees(TH) <= b)
        # Cartesian scatterer grid for moving organs (0.25 mm)
        self.gx0, self.gy0, self.gd = -125.0, -10.0, 0.25
        self.grid = cnoise(g, (int(175 / 0.25), int(250 / 0.25)))
        self.fluid_sc = None
        # beam width: focus near 80 mm
        self.psf_lat = (1.1 + 0.018 * np.abs(r - 80.0)) / ((R0 + r) * DTH)   # in lines
        self.psf_ax = 0.38 / DR

    def organ_field(self, dx):
        """Scatterers that move with the breath (liver, diaphragm), sampled into beam space."""
        ix = np.clip(((self.X - dx - self.gx0) / self.gd).astype(int), 0, self.grid.shape[1] - 1)
        iy = np.clip(((self.Y - self.gy0) / self.gd).astype(int), 0, self.grid.shape[0] - 1)
        return self.grid[iy, ix]

    def diaphragm_x(self, Y, b):
        """X of the diaphragm at depth Y: starts at the chest wall left of center, bulges
        toward the head (screen left) at mid depth, then curves back toward the spine."""
        return -42.0 + 10.0 * b + 0.00624 * (Y - 95.0) ** 2

    def frame(self, rng, ph, fluid_l=0.0):
        b = breath(ph)
        X, Y, R = self.X, self.Y, self.R
        dx = 10.0 * b                                         # liver moves toward the feet
        xd = self.diaphragm_x(Y, b)
        # curtain: on inspiration the lung tip slides over the top of the liver
        curtain = (4.0 + 16.0 * b) * np.exp(-np.clip(Y - 16.0, 0, None) / 22.0) if fluid_l <= 0.02 else 0.0
        thorax = X < xd
        C = np.full((NR, NL), LIVER)
        C[thorax] = AIR
        C[(X < xd + curtain) & ~thorax] = AIR
        if fluid_l > 0.02:
            v = min(fluid_l, 1.6) / 1.6
            # fluid gathers in the costophrenic recess first, then rises (wider deep, thin at the top)
            w = (8.0 + 42.0 * v) * np.clip((Y - 8.0) / 80.0, 0.12 + 0.5 * v, 1.0)
            flap = (2.0 + 3.0 * v) * math.sin(2 * math.pi * ph)
            lung_edge = xd - w + flap * np.clip((Y - 20) / 60, 0, 1)
            C[thorax & (X >= lung_edge)] = FLUID
            tip = thorax & (X < lung_edge) & (X >= lung_edge - 5.0 - 9.0 * v)
            C[tip] = LUNGT
        under = (C == LIVER) | (C == FLUID)
        u = np.mod(X + 7.0, 32.0) / 32.0                     # vertebral bodies about 32 mm apart
        top = SPINE_Y - 2.5 * np.sin(np.pi * u)
        C[(Y >= top) & under] = BONE
        self.disc = np.clip(np.abs(u - 0.5) * 2 - 0.82, 0, 1) / 0.18 if True else None
        C[R < WALL] = WALL_C
        rib = self.rib_lines[None, :] & (R >= 11.0)
        C[rib] = BONE
        idx = np.arange(NR)[:, None]
        lines = np.arange(NL)
        # bone stops the beam (rib shadow, spine shadow)
        bone = C == BONE
        ib = np.where(bone.any(0), bone.argmax(0), NR)
        after_bone = idx > ib[None, :]
        org = self.organ_field(dx)
        E = np.zeros((NR, NL))
        E[C == LIVER] = 0.06
        E[C == FLUID] = 0.0001 + 0.0002 * min(fluid_l, 1.0)   # fresh blood: nearly anechoic, faint swirl
        E[C == LUNGT] = 0.10
        # aerated lung: a haze of radial reverberation streaks, plus the mirror image of
        # the liver just above the diaphragm in the normal case
        air = C == AIR
        dist = np.clip(xd - X, 0, None)
        haze = 0.012 * np.exp(-np.clip(R - 20, 0, None) / 70.0)
        E[air] = haze[air]
        sc = np.where(C == FLUID, cnoise(rng, (NR, NL)), org)
        streak = gblur(cnoise(rng, (NR, NL)), 6.0 / DR, 0)
        streak /= np.abs(streak).std()
        sc = np.where(air, 0.55 * streak + 0.45 * cnoise(rng, (NR, NL)), sc)
        field = np.sqrt(E) * sc
        if fluid_l <= 0.02:
            # mirror: liver texture reflected across the diaphragm along x
            mx = 2 * xd - X
            ix = np.clip(((mx - dx - self.gx0) / self.gd).astype(int), 0, self.grid.shape[1] - 1)
            iy = np.clip(((Y - self.gy0) / self.gd).astype(int), 0, self.grid.shape[0] - 1)
            mir = np.sqrt(0.06) * 0.6 * self.grid[iy, ix] * np.exp(-dist / 18.0)
            field = np.where(air & (X < xd), field + mir, field)
        # liver vessels: dark tubes with bright walls (portal) or no walls (hepatic)
        for vx, vy, rx, ry, wl in ((25, 70, 4.5, 3.0, 0.5), (55, 100, 6.0, 4.0, 0.0),
                                   (10, 118, 3.0, 2.2, 0.6), (70, 55, 3.5, 3.5, 0.0)):
            q = ((X - dx - vx) / rx) ** 2 + ((Y - vy) / ry) ** 2
            liv = C == LIVER
            field = np.where((q < 1) & liv, field * 0.08, field)
            field = field + wl * np.exp(-((np.sqrt(q) - 1.0) / 0.10) ** 2) * liv * org
        if fluid_l > 0.02:
            dots = streaks(rng, (NR, NL), 1.0, 1.2, power=3)
            field = field + 0.5 * np.sqrt(dots) * org * (C == LUNGT)
        field = np.where(R < WALL, np.sqrt(self.wallE) * self.wall_sc, field)
        # coherent interfaces
        S = self.wallS.copy()
        phase = np.exp(1j * 2.0 * gblur(self.rng.standard_normal((NR, NL)), 3, 1))
        # diaphragm (bright, thick) wherever the liver meets the chest side
        d_dia = (X - xd)
        slope = 2 * 0.00624 * (Y - 95.0)                       # dX/dY of the diaphragm
        nx, ny = 1.0 / np.sqrt(1 + slope ** 2), -slope / np.sqrt(1 + slope ** 2)
        th = np.arctan2(X, Y + R0)
        inc = np.abs(nx * np.sin(th) + ny * np.cos(th))        # brightest where the beam hits it square
        S += (0.8 + 2.6 * inc ** 1.5) * np.exp(-(d_dia / 1.0) ** 2) * (Y > 12) * (Y < SPINE_Y)
        # surface of aerated lung against fluid or tissue
        if fluid_l > 0.02:
            S += 0.9 * np.exp(-((X - (lung_edge - 5.0 - 9.0 * v)) / 0.8) ** 2) * thorax * (Y > 12)
            S += 0.5 * np.exp(-((X - lung_edge) / 0.6) ** 2) * thorax * (Y > 12)   # visceral pleura in fluid
        else:
            # the curtain's leading edge
            S += 0.7 * np.exp(-((X - (xd + curtain)) / 1.2) ** 2) * (Y < 60) * (Y > 14) * (curtain > 1)
        # bone surfaces (rib cortex, vertebral bodies with dimmer disc spaces)
        disc = 1.0 - 0.75 * self.disc
        bone_prof = np.exp(-((idx - ib[None, :]) * DR / 0.7) ** 2) * (ib < NR)[None, :]
        S += 2.6 * bone_prof * np.where(self.rib_lines[None, :], 1.0, disc)
        field = field + S * phase
        field = np.where(after_bone, 0.02 * cnoise(rng, (NR, NL)), field)
        # attenuation along the beam, mostly compensated by depth gain; fluid barely attenuates
        alpha = np.where(C == FLUID, 0.0004, 0.0100)
        att = np.exp(-np.cumsum(alpha, axis=0) * DR + 0.0092 * self.R)
        field = field * att
        env = np.abs(lat_blur(gblur(field, self.psf_ax, 0), self.psf_lat))
        env = env + 0.006 * np.abs(cnoise(rng, (NR, NL)))
        return env


def scan_convert(beam_img, size):
    """Beam space (depth x line) to the fan picture, size x size."""
    span_x = 2 * (R0 + CD) * math.sin(HALF) * 1.02
    y_top = R0 * math.cos(HALF) - R0 - 2.0
    span_y = CD - y_top
    scale = max(span_x, span_y * 1.12) / size
    jj, ii = np.meshgrid(np.arange(size), np.arange(size))
    X = (jj - size / 2 + 0.5) * scale
    Y = y_top + (ii - (size - span_y / scale) / 2 + 0.5) * scale
    Rr = np.hypot(X, Y + R0) - R0
    Tt = np.arctan2(X, Y + R0)
    fi = Rr / DR - 0.5
    fl = (Tt + HALF) / DTH
    ok = (Rr >= 0) & (Rr < CD) & (np.abs(Tt) <= HALF)
    i0 = np.clip(np.floor(fi).astype(int), 0, NR - 2)
    l0 = np.clip(np.floor(fl).astype(int), 0, NL - 2)
    wi = np.clip(fi - i0, 0, 1)
    wl = np.clip(fl - l0, 0, 1)
    a = beam_img
    v = ((1 - wi) * (1 - wl) * a[i0, l0] + wi * (1 - wl) * a[i0 + 1, l0] +
         (1 - wi) * wl * a[i0, l0 + 1] + wi * wl * a[i0 + 1, l0 + 1])
    return np.where(ok, v, 0.0), (scale, size, span_y)


def curved_loop(fluid_l, frames, seed=21):
    sc = CurvedScene(seed)
    out = []
    for f in range(frames):
        rng = np.random.default_rng(seed * 1000 + f)
        env = sc.frame(rng, f / frames, fluid_l)
        out.append(despeckle(logc(env, CUR_REF, dr=55.0), 0.4, 1.2, 1.0))
    return persist(out)


# ------------------------------------------------------------------ display


def font(px):
    try:
        return ImageFont.load_default(size=px)
    except TypeError:
        return ImageFont.load_default()


def place_linear(img, size, overlay=True):
    """Linear image (tall rectangle) centered on a black square with a depth scale."""
    canvas = Image.new("L", (512, 512), 0)
    h = 488
    w = int(round(img.shape[1] * h / img.shape[0]))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR)
    x0, y0 = (512 - w) // 2, 12
    canvas.paste(im, (x0, y0))
    if overlay:
        d = ImageDraw.Draw(canvas)
        f = font(11)
        for cm in range(0, int(LD / 10) + 1):
            yy = y0 + int(cm * 10 / LD * (h - 1))
            d.line([(x0 + w + 6, yy), (x0 + w + 12, yy)], fill=170)
            d.text((x0 + w + 16, yy - 6), str(cm), fill=170, font=f)
        d.ellipse([x0 - 14, y0 + 2, x0 - 8, y0 + 8], fill=200)          # marker side
    return canvas.resize((size, size), Image.LANCZOS) if size != 512 else canvas


def place_curved(beam_img, size, overlay=True):
    pic, (scale, _, span_y) = scan_convert(beam_img, 512)
    canvas = Image.fromarray(np.clip(pic, 0, 255).astype(np.uint8))
    if overlay:
        d = ImageDraw.Draw(canvas)
        f = font(11)
        top = (512 - span_y / scale) / 2
        for cm in range(0, int(CD / 10) + 1, 2):
            yy = top + (cm * 10 + 2.0 + R0 - R0 * math.cos(HALF)) / scale
            d.line([(490, yy), (496, yy)], fill=170)
            d.text((470, yy - 6), str(cm), fill=170, font=f)
        d.ellipse([40, int(top) + 2, 46, int(top) + 8], fill=200)
    return canvas.resize((size, size), Image.LANCZOS) if size != 512 else canvas


def place_mmode(strip, size, overlay=True):
    canvas = Image.new("L", (512, 512), 0)
    im = Image.fromarray(np.clip(strip, 0, 255).astype(np.uint8)).resize((480, 488), Image.BILINEAR)
    canvas.paste(im, (8, 12))
    if overlay:
        d = ImageDraw.Draw(canvas)
        for s in range(0, 9):
            xx = 8 + int(s / 8 * 479)
            d.line([(xx, 502), (xx, 507)], fill=150)
    return canvas.resize((size, size), Image.LANCZOS) if size != 512 else canvas


LINEAR_KINDS = ("normal", "ptx", "lung_point", "pulse", "blines", "on_rib", "along_space")
CURVED_KINDS = {"base_normal": 0.0, "base_fluid_small": 0.3, "base_fluid_large": 1.2}
MMODE_KINDS = ("seashore", "barcode", "lungpoint")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--size", type=int, default=512)
    ap.add_argument("--frames", type=int, default=32)
    ap.add_argument("--no-overlay", action="store_true")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ov = not a.no_overlay
    only = set(a.only.split(",")) if a.only else None
    for k in LINEAR_KINDS:
        if only and k not in only:
            continue
        for i, fr in enumerate(linear_loop(k, a.frames)):
            place_linear(fr, a.size, ov).save(os.path.join(a.out, "%s_%02d.png" % (k, i)))
    for k, vol in CURVED_KINDS.items():
        if only and k not in only:
            continue
        for i, fr in enumerate(curved_loop(vol, a.frames)):
            place_curved(fr, a.size, ov).save(os.path.join(a.out, "%s_%02d.png" % (k, i)))
    for k in MMODE_KINDS:
        if only and "mmode_" + k not in only:
            continue
        place_mmode(linear_mmode(k), a.size, ov).save(os.path.join(a.out, "mmode_%s.png" % k))
    print("done:", a.out)


if __name__ == "__main__":
    main()
