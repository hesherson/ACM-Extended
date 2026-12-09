"""The non-rebreather mask seen on a casualty's face (B409, 2026-11-28: "make an NRB model and ensure it does not clip
with the airway models we have so far"; the user's eight reference pictures of the same day).

  acme_nrb_mask.p3d       the mask on the face: a clear soft vinyl shell with a rolled rim, the aluminium nose clip, an
                          exhalation port with its flap on each cheek, the green elastic strap round the head, and at
                          its front the port, the valve housing with the oxygen nipple and the green collar the bag
                          hangs from. Fixed to the head as the Pocket BVM's mask is: origin the middle of where it
                          lies on the face, +z out of the face, +y to the top of the head, +x to his right.
                          Memory points: "o2_inlet" the nipple's tip, "bag" the collar's end, "bag_axis" 5 cm on.
  acme_nrb_bag.p3d        the reservoir bag with oxygen in it: from its neck (the origin) along +z, lying flat, +y up.
  acme_nrb_bag_limp.p3d   the same bag empty.

Placed by ACME_fnc_nrbVisualTick. Under the shell there is room for the NPA's flange in a nostril (to 25 mm over the
origin's plane) and the OPA's flange on the lips (to 22 mm): the shell is 30 mm and more over both. No pictures are
needed: the parts are plain colours, half as bright as they are to be seen (as tools/build_pocket_bvm.py).

    python tools/build_nrb_mask.py
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_pocket_bvm import PModel, RES_PROPS, col, contact_z, memory, unit, write    # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "addons/acm_extended/models"

# ---- colours ------------------------------------------------------------------------------------------------------
SHELL = col(0.37, 0.41, 0.40, 0.26)        # clear soft vinyl
RIM = col(0.38, 0.41, 0.40, 0.42)          # its rolled edge: more layers
PORT = col(0.38, 0.41, 0.41, 0.52)         # the rigid clear port and the valve housing
FLAP = col(0.43, 0.43, 0.40)               # the silicone flaps of the valves
PIN = col(0.40, 0.41, 0.41, 0.80)          # a flap's retainer
ALU = col(0.36, 0.37, 0.37)                # the nose clip
GREEN = col(0.030, 0.225, 0.095)           # the collar
GREEN_DARK = col(0.022, 0.150, 0.065)      # the elastic strap
NIPPLE = col(0.40, 0.42, 0.41, 0.78)       # the oxygen nipple, white
FILM = col(0.45, 0.47, 0.47, 0.66)         # the bag: milky film
SEAM = col(0.45, 0.47, 0.47, 0.80)         # its welded border

# ---- the mask's outline on the face ---------------------------------------------------------------------------------
# A pear, 116 mm from the bridge of the nose (+y) to under the lip of the chin, 88 mm across the cheeks.
Y_MID, Y_HALF, K_PEAR, X_HALF = -0.008, 0.058, 0.38, 0.044
_phi = np.linspace(0, 2 * math.pi, 721)
_AX = X_HALF / np.max(np.abs(np.sin(_phi) * (1 - K_PEAR * np.cos(_phi))))
RIM_R = 0.0018                             # the rolled edge
RIM_UP = 0.0030                            # its middle over the face
APEX = np.array((0.0, -0.004, 0.047))      # the shell's top: 47 mm over the origin's plane
POWER = 2.3                                # how square the shell's section is (steep walls, a flat top)
NOSE_RIDGE = 0.0075                        # the ridge over the nose: this much higher along the midline, toward the bridge
WALL = 0.0009

# ---- the port at the front, down toward the chin ---------------------------------------------------------------------
PORT_Y = -0.026                            # where its axis leaves the shell, on the midline
PORT_TILT = math.radians(55)               # from out of the face toward the chin
PORT_AXIS = np.array((0.0, -math.sin(PORT_TILT), math.cos(PORT_TILT)))
PORT_R = 0.0122                            # the mask's own rigid port
HOUSING_R = 0.0136                         # the valve housing on it
H_PORT = (-0.014, 0.012)                   # along the axis from the shell: the port,
H_HOUSING = (0.011, 0.034)                 # the housing,
H_COLLAR = (0.033, 0.048)                  # the green collar
BAG_AT = H_COLLAR[1] + 0.009          # centre of the flexible joint outside the rigid lip
NIPPLE_H = 0.0235                          # the nipple leaves the housing here, to his right
NIPPLE_LEN = 0.017

# ---- the strap -------------------------------------------------------------------------------------------------------
# Round the head below the ears, from a lug at each cheek, on the head's own shape: how far its surface is from its
# middle (the mask's x 0, z HEAD_Z) by the angle from out of the face round toward his right, each 15 degrees to the
# back, at three heights (the mask's y). Measured in game on 2026-11-28 (rays at the shape the game keeps of a man,
# B_Soldier_F, the mask where ACME_fnc_nrbVisualTick puts it); the strap lies `clear` over it (7 mm: at 4 mm the skin under the ear stood through it), and leaves the lug
# for the head over the first `blend` radians. It rises from the lugs' height to y1 at the nape.
HEAD_Z = -0.085
HEAD_Y = (-0.024, -0.010, 0.004)
HEAD_R = ((85, 81, 80, 71, 63, 60, 62, 68, 69, 75, 82, 84, 86),
          (88, 84, 79, 71, 66, 64, 65, 72, 73, 79, 86, 88, 89),
          (91, 87, 79, 72, 67, 67, 68, 75, 76, 82, 90, 93, 93))
STRAP = dict(y1=0.002, clear=0.007, blend=0.5, width=0.007, thick=0.0012)


def head_radius(th, y):
    """th 0 .. pi from out of the face to the back of the head."""
    a = min(max(th / math.radians(15), 0.0), 11.999)
    k, fa = int(a), a - int(a)
    rows = [(row[k] * (1 - fa) + row[k + 1] * fa) / 1000.0 for row in HEAD_R]
    if y <= HEAD_Y[0]:
        return rows[0]
    if y >= HEAD_Y[2]:
        return rows[2]
    j = 0 if y < HEAD_Y[1] else 1
    fy = (y - HEAD_Y[j]) / (HEAD_Y[j + 1] - HEAD_Y[j])
    return rows[j] * (1 - fy) + rows[j + 1] * fy


LUG_PHI = math.pi / 2 + 0.25               # where on the rim the lugs are (toward the chin from the widest place)

# ---- the bag ---------------------------------------------------------------------------------------------------------
BAG_LEN = 0.272
BAG_HALF_W = 0.076
BAG_NECK_R = 0.0070
BAG_SHOULDER = (0.014, 0.066)              # the neck opens to the full width between these
BAG_CORNER = 0.030
BAG_THICK = {"full": 0.038, "limp": 0.007}
BAG_SEAM = 0.0045


def outline(phi):
    return np.array((_AX * math.sin(phi) * (1 - K_PEAR * math.cos(phi)), Y_MID + Y_HALF * math.cos(phi)))


def rim_point(phi):
    o = outline(phi)
    return np.array((o[0], o[1], contact_z(phi) + RIM_UP))


def shell_point(phi, t):
    """The shell's outside, t from its rim (0) to its top (1)."""
    r = rim_point(phi) + np.array((0, 0, RIM_R * 0.6))
    h = (1 - (1 - t) ** POWER) ** (1 / POWER)
    x, y = r[0] + (APEX[0] - r[0]) * t, r[1] + (APEX[1] - r[1]) * t
    # the ridge the nose lies under: along the midline from over the mouth to the bridge, fading into the walls
    f = min(1.0, max(0.0, (y + 0.012) / 0.030))
    ridge = NOSE_RIDGE * math.exp(-(x / 0.013) ** 2) * (f * f * (3 - 2 * f)) * min(1.0, 3.0 * t)
    return np.array((x, y, r[2] + (APEX[2] - r[2]) * h + ridge))


def shell_normal(phi, t):
    e = 1e-3
    t = min(max(t, 0.02), 0.97)
    n = np.cross(shell_point(phi + e, t) - shell_point(phi - e, t), shell_point(phi, t + e) - shell_point(phi, t - e))
    p = shell_point(phi, t)
    if n @ (p - np.array((0, Y_MID, 0.01))) < 0:
        n = -n
    return unit(n)


def midline_t(y):
    """t of the shell's midline point at height y (chin side below the apex, nose side above)."""
    phi = math.pi if y < APEX[1] else 0.0
    y0 = rim_point(phi)[1]
    return phi, (y - y0) / (APEX[1] - y0)


def frame(axis, toward):
    a = unit(axis)
    u = np.asarray(toward, float)
    u = unit(u - a * (u @ a))
    return a, u, np.cross(a, u)


def ribbon(m, centre, across, out, half_w, thick, tex):
    """A flat band along a line of points: `across` and `out` at each point; closed section, open ends capped."""
    rows, outs = [], []
    for c, w, o in zip(centre, across, out):
        rows.append([c - w * half_w - o * 0, c + w * half_w, c + w * half_w + o * thick, c - w * half_w + o * thick])
        outs.append([-o - w, -o + w, o + w, o - w])
    G, O = np.array(rows), np.array(outs)
    m.grid(G, tex, O, smooth=False)
    for k, s in ((0, -1), (len(rows) - 1, 1)):
        t = unit(centre[min(k + 1, len(centre) - 1)] - centre[max(k - 1, 0)]) * s
        m.quad([m.addf(p) for p in G[k]], tex, t, smooth=False)


def build_mask(q):
    m = PModel()
    nphi = max(24, int(72 * q)) // 4 * 4
    nt = max(7, int(16 * q))
    phis = 2 * math.pi * np.arange(nphi) / nphi

    # ---- inside first (what is seen through the shell is drawn before it)
    # the port's stub, the valve housing and its flap, the collar
    phi_p, t_p = midline_t(PORT_Y)
    Bc = shell_point(phi_p, t_p)
    a, w, xh = frame(PORT_AXIS, (0.0, 1.0, 0.0))
    xh = np.array((1.0, 0, 0)) if xh[0] > 0 else -xh
    sides = max(12, int(36 * q)) // 2 * 2
    # the valve's flap inside the housing: a white disc seen through it
    m.revolve_segments([[(0.0, 0.0), (0.0104, 0.0)], [(0.0104, 0.0), (0.0104, 0.0012)], [(0.0104, 0.0012), (0.0, 0.0012)]],
                       Bc + a * 0.0205, a, w, sides, FLAP, smooth=False)
    m.revolve_segments([[(0.0, 0.0012), (0.0026, 0.0012)], [(0.0026, 0.0012), (0.0026, 0.0034), (0.0, 0.0034)]],
                       Bc + a * 0.0205, a, w, max(8, sides // 3), PIN)
    # the green collar, with a lip at each end
    c0, c1 = H_COLLAR
    m.revolve_segments([
        [(0.0100, c0), (0.0146, c0)],
        [(0.0146, c0), (0.0149, c0 + 0.0012), (0.0146, c0 + 0.0024), (0.0141, c0 + 0.0030)],
        [(0.0141, c0 + 0.0030), (0.0135, c1 - 0.0028)],
        [(0.0135, c1 - 0.0028), (0.0140, c1 - 0.0020), (0.0140, c1 - 0.0006), (0.0134, c1)],
        [(0.0134, c1), (0.0098, c1)],
        [(0.0098, c1), (0.0098, c0)],
    ], Bc, a, w, sides, GREEN)
    # The welded neck stays seated inside the collar. The flexible film turns on the
    # rounded end, so the mouth cannot rotate out through the side of the green lip.
    m.revolve_segments([[(0.0088, c1 - 0.009), (0.0088, c1), (0.0076, c1 + 0.004),
                         (0.0076, BAG_AT), (0.0065, BAG_AT + 0.004),
                         (0.0040, BAG_AT + 0.0065), (0.0, BAG_AT + 0.0076)]],
                       Bc, a, w, sides, FILM)
    # the oxygen nipple: out of the housing's side to his right, stepped for the tubing
    n0 = Bc + a * NIPPLE_H
    nd = unit(xh + 0.12 * a)
    start = HOUSING_R - 0.002
    steps = [(0.0046, start), (0.0046, start + 0.004), (0.0034, start + 0.0048)]
    for k in range(3):
        s0 = start + 0.0048 + k * 0.0036
        steps += [(0.0036, s0), (0.0030, s0 + 0.0034)]
    steps += [(0.0026, start + NIPPLE_LEN), (0.0016, start + NIPPLE_LEN)]
    m.revolve_segments([steps, [(0.0016, start + NIPPLE_LEN), (0.0016, start + NIPPLE_LEN - 0.006), (0.0, start + NIPPLE_LEN - 0.006)]],
                       n0, nd, a, max(8, sides // 2), NIPPLE)
    inlet = n0 + nd * (start + NIPPLE_LEN)

    # ---- the strap round the head, from a lug at each cheek
    S = STRAP
    ns = max(24, int(72 * q))
    lug = [rim_point(s * LUG_PHI) for s in (1, -1)]
    y0 = lug[0][1]
    start = lug[0] + np.array((0.004, 0, -0.002))
    th0 = math.atan2(start[0], start[2] - HEAD_Z)            # where the lug is round the head, and how far out
    r0 = math.hypot(start[0], start[2] - HEAD_Z)
    centre, across, out = [], [], []
    for i in range(ns + 1):
        th = th0 + (2 * math.pi - 2 * th0) * i / ns          # from his right cheek round the back to his left
        side = min(th, 2 * math.pi - th)                     # (the head is taken as the same on both sides)
        f = 0.5 - 0.5 * math.cos(math.pi * min(1.0, (math.pi - side) / (math.pi - th0)))   # 0 at the nape, 1 at a lug
        y = S["y1"] + (y0 - S["y1"]) * f
        g = min(1.0, (side - th0) / S["blend"])              # off the lug onto the head over the first of the way
        r = r0 + (head_radius(side, y) + S["clear"] - r0) * (g * g * (3 - 2 * g))
        centre.append(np.array((r * math.sin(th), y, HEAD_Z + r * math.cos(th))))
        across.append(np.array((0.0, 1.0, 0.0)))
        out.append(np.array((math.sin(th), 0.0, math.cos(th))))
    ribbon(m, centre, across, out, S["width"] / 2, S["thick"], GREEN_DARK)

    # ---- the shell: its inside, then the nose clip and the cheek ports, then its outside and the rim
    ts = (np.arange(nt) / (nt - 1)) ** 1.45
    D = np.array([[shell_point(ph, t) for ph in phis] for t in ts])
    N = np.array([[shell_normal(ph, t) for ph in phis] for t in ts])
    Din = D - WALL * N
    m.grid(Din, SHELL, -N)
    # the port through the shell: rigid, clear, a ring where the housing sits on it
    p0, p1 = H_PORT
    h0, h1 = H_HOUSING
    m.revolve_segments([
        [(0.0100, p0), (PORT_R, p0)],
        [(PORT_R, p0), (PORT_R, p1)],
        [(0.0100, p1), (0.0100, p0)],
    ], Bc, a, w, sides, PORT)
    m.revolve_segments([
        [(0.0102, h0), (HOUSING_R + 0.0008, h0)],
        [(HOUSING_R + 0.0008, h0), (HOUSING_R + 0.0008, h0 + 0.0030), (HOUSING_R, h0 + 0.0038)],
        [(HOUSING_R, h0 + 0.0038), (HOUSING_R, h1 - 0.0030)],
        [(HOUSING_R, h1 - 0.0030), (HOUSING_R + 0.0006, h1 - 0.0022), (HOUSING_R + 0.0006, h1)],
        [(0.0102, h1), (0.0102, h0)],
    ], Bc, a, w, sides, PORT)
    # the nose clip: a strip of soft aluminium across the bridge of the nose, on the shell
    nclip = max(8, int(22 * q))
    cc, ca, co = [], [], []
    for i in range(nclip + 1):
        ph = -0.92 + 1.84 * i / nclip
        t = 0.185
        p, n = shell_point(ph, t), shell_normal(ph, t)
        along = unit(shell_point(ph + 0.02, t) - shell_point(ph - 0.02, t))
        cc.append(p + n * 0.0003); co.append(n); ca.append(unit(np.cross(n, along)))
    ribbon(m, cc, ca, co, 0.0027, 0.0007, ALU)
    # an exhalation port on each cheek: a low ring moulded into the shell, the flap on it, its retainer
    for s in (1, -1):
        ph, t = s * (math.pi / 2 - 0.06), 0.37
        c, n = shell_point(ph, t), shell_normal(ph, t)
        toward = unit(shell_point(ph, t + 0.05) - c)
        ps = max(10, int(26 * q)) // 2 * 2
        m.revolve_segments([[(0.0122, -0.0015), (0.0122, 0.0016)], [(0.0122, 0.0016), (0.0106, 0.0016)], [(0.0106, 0.0016), (0.0106, -0.0015)]],
                           c, n, toward, ps, PORT)
        m.revolve_segments([[(0.0, 0.0014), (0.0101, 0.0014)], [(0.0101, 0.0014), (0.0098, 0.0022), (0.0, 0.0026)]], c, n, toward, ps, FLAP)
        m.revolve_segments([[(0.0024, 0.0026), (0.0020, 0.0042), (0.0, 0.0044)]], c, n, toward, max(6, ps // 3), PIN)
    # a lug at each cheek the strap is tied through
    for s, L in zip((1, -1), lug):
        side = np.array((float(s), 0, 0))
        m.roundbox(L + side * 0.0045 + np.array((0, 0, 0.0004)), side, np.array((0, 0, 1.0)), 0.0048, 0.0058, 0.0009, PORT, sides=10)
    m.grid(D, SHELL, N)
    # the rolled rim
    nr = max(6, int(10 * q))
    G = np.zeros((nphi, nr, 3)); O = np.zeros_like(G)
    for i, ph in enumerate(phis):
        c = rim_point(ph)
        o2 = outline(ph + 1e-3) - outline(ph - 1e-3)
        outw = unit(np.array((o2[1], -o2[0], 0.0)))
        if outw @ np.array((c[0], c[1] - Y_MID, 0)) < 0:
            outw = -outw
        for j in range(nr):
            s = 2 * math.pi * j / nr
            G[i, j] = c + RIM_R * (math.cos(s) * outw + math.sin(s) * np.array((0, 0, 1.0)))
            O[i, j] = G[i, j] - c
    m.grid(G, RIM, O, wrap_rows=True)
    return m, inlet, Bc + a * BAG_AT, a


def bag_half_width(z):
    z0, z1 = BAG_SHOULDER
    if z <= z0:
        w = BAG_NECK_R
    elif z < z1:
        f = (z - z0) / (z1 - z0)
        w = BAG_NECK_R + (BAG_HALF_W - BAG_NECK_R) * (f * f * (3 - 2 * f)) ** 0.8
    else:
        w = BAG_HALF_W
    e = BAG_LEN - BAG_CORNER
    if z > e:                                   # the rounded far corners
        w -= BAG_CORNER - math.sqrt(max(0.0, BAG_CORNER ** 2 - (z - e) ** 2))
    return max(w, 0.0)


def bag_half_thick(z, kind):
    """Half the bag's thickness on its midline at z: round at the neck, a pillow (or flat film) along it, shut at the end."""
    T = BAG_THICK[kind] / 2
    z0, z1 = BAG_SHOULDER
    if z <= z0:
        return BAG_NECK_R
    f = min(1.0, (z - z0) / (z1 - z0 + 0.03))
    body = T * math.sin(math.pi * min(1.0, (z - z0) / (BAG_LEN - z0))) ** 0.55
    return BAG_NECK_R + (body - BAG_NECK_R) * (f * f * (3 - 2 * f))


def build_bag(q, kind):
    m = PModel()
    nz = max(18, int(46 * q))
    nu = max(8, int(20 * q))
    rng = np.random.default_rng(912)
    zs = [BAG_LEN * (i / nz) ** 0.9 for i in range(nz + 1)]
    us = [math.sin(math.pi * (j / nu - 0.5)) for j in range(nu + 1)]          # -1 .. 1, closer near the edges
    # creases: a few soft folds along the bag, deeper in the empty one
    folds = [(rng.uniform(-0.7, 0.7), rng.uniform(0.12, 0.3), rng.uniform(0.3, 1.0), rng.uniform(0, math.pi)) for _ in range(5)]

    def crease(u, z):
        f = (z - BAG_SHOULDER[0]) / (BAG_LEN - BAG_SHOULDER[0])
        if f <= 0:
            return 0.0
        c = sum(amp * math.exp(-((u - u0 - 0.25 * math.sin(3.1 * f + ph)) / wd) ** 2) for u0, wd, amp, ph in folds)
        return c * min(1.0, 4 * f) * min(1.0, 5 * (1 - f))

    top, bot = [], []
    for z in zs:
        hw, ht = bag_half_width(z), bag_half_thick(z, kind)
        rt, rb = [], []
        for u in us:
            lens = math.sqrt(max(0.0, 1 - u * u))
            dent = crease(u, z) * (0.0016 if kind == "full" else 0.0011) * lens
            y = ht * lens
            if kind == "limp" and z > BAG_SHOULDER[0]:
                y = max(0.0007 * lens, y - 0.6 * dent)
                rt.append((u * hw, y + 1.4 * dent, z)); rb.append((u * hw, -y * 0.25, z))
            else:
                rt.append((u * hw, y - dent, z)); rb.append((u * hw, -y * (0.82 if kind == "full" else 1.0) + 0.4 * dent, z))
        top.append(rt); bot.append(rb)
    top, bot = np.array(top), np.array(bot)
    up = np.array((0.0, 1.0, 0.0))
    m.grid(bot, FILM, lambda p: -up + 0.4 * np.array((p[0], 0, 0)) / BAG_HALF_W, wrap_cols=False)
    # the welded border round the bag's body, flat, a little denser
    edge = [(-bag_half_width(z), z) for z in zs if z >= BAG_SHOULDER[0] + BAG_SEAM]
    edge += [(bag_half_width(z), z) for z in reversed(zs) if z >= BAG_SHOULDER[0] + BAG_SEAM]
    inner, outer = [], []
    for k, (x, z) in enumerate(edge):
        a0, a1 = edge[max(k - 1, 0)], edge[min(k + 1, len(edge) - 1)]
        tx, tz = a1[0] - a0[0], a1[1] - a0[1]
        n = np.array((tz, -tx)); n = n / (np.linalg.norm(n) or 1.0)
        if n @ np.array((x, z - BAG_LEN / 2)) < 0:
            n = -n
        inner.append((x, 0.0, z)); outer.append((x + n[0] * BAG_SEAM, 0.0, z + n[1] * BAG_SEAM))
    for sgn in (1, -1):
        m.grid(np.array([inner, outer]), SEAM, lambda p, s=sgn: up * s, wrap_cols=False, smooth=False)
    m.grid(top, FILM, lambda p: up + 0.4 * np.array((p[0], 0, 0)) / BAG_HALF_W, wrap_cols=False)
    return m


def models():
    hi, inlet, bag_at, axis = build_mask(1.0)
    lo = build_mask(0.5)[0]
    write(OUT / "acme_nrb_mask.p3d", [hi.level(1.0, RES_PROPS), lo.level(3.0, RES_PROPS),
                                      memory({"o2_inlet": inlet, "bag": bag_at, "bag_axis": bag_at + axis * 0.05})])
    print("acme_nrb_mask.p3d: %d / %d faces, o2_inlet %s, bag %s, axis %s" % (
        len(hi.faces), len(lo.faces), np.round(inlet, 4).tolist(), np.round(bag_at, 4).tolist(), np.round(axis, 3).tolist()))
    for kind, name in (("full", "acme_nrb_bag.p3d"), ("limp", "acme_nrb_bag_limp.p3d")):
        b1, b2 = build_bag(1.0, kind), build_bag(0.5, kind)
        write(OUT / name, [b1.level(1.0, RES_PROPS), b2.level(3.0, RES_PROPS), memory({"neck": (0, 0, 0), "end": (0, 0, BAG_LEN)})])
        print("%s: %d / %d faces" % (name, len(b1.faces), len(b2.faces)))
    return inlet, bag_at, axis


if __name__ == "__main__":
    models()
