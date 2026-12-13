"""Hard parts in plain numpy, on top of geo.py: turned shapes, chamfered boxes and prisms, bars of round or
rounded-rectangle section, and placing a finished Geo somewhere.

Same rules as geo.py: metres, faces counter-clockwise from outside with 3 or 4 points, uv in metres on
never-mirrored islands.
"""
import math

import numpy as np

from .geo import Geo, Sweep, unit


def round_section(r, n=10, lift=None):
    """A round bar's section for Sweep: one closed side. The path runs through the bar's underside (lift = r), or
    give lift=0 for a bar centred on the path."""
    lift = r if lift is None else lift
    pts = [(r * math.sin(2 * math.pi * k / n), lift - r * math.cos(2 * math.pi * k / n)) for k in range(n + 1)]
    return [dict(pts=pts, name="round")]


def rrect_section(w, t, r=None, n=3):
    """A bar of rounded-rectangle section (width w across, thickness t out, corner radius r), standing on the
    path: one closed side, counter-clockwise seen with the path coming toward you."""
    r = min(w, t) * 0.3 if r is None else min(r, w / 2 - 1e-6, t / 2 - 1e-6)
    h = w / 2
    pts = []
    for cx, cy, a0 in ((h - r, r, -90), (h - r, t - r, 0), (-h + r, t - r, 90), (-h + r, r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pts.append(pts[0])
    return [dict(pts=pts, name="bar")]


def bar(geo, path, out, section, mat, caps=True):
    """A bar along a path (see Sweep). For a closed ring give a path whose first and last points are the same and
    lie in the middle of a straight run, and caps=False."""
    return Sweep(geo, path, out, section, mat, small=(), caps=caps)


def lathe(geo, profile, mat, n=20, cap_bottom=True, cap_top=True, mats=None):
    """A turned shape about the local z axis: profile [(radius, z), ...] from the bottom up (outside on the right
    when you walk up the profile). mats: one material per profile segment, if they differ."""
    prof = np.asarray(profile, float)
    ell = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]
    rref = float(prof[:, 0].mean())
    ang = np.linspace(0.0, 2 * math.pi, n + 1)
    rings = []
    for r, z in prof:
        rings.append([geo.v((r * math.cos(a), r * math.sin(a), z)) for a in ang[:-1]])
    for j in range(len(prof) - 1):
        m = mats[j] if mats else mat
        for i in range(n):
            i1 = (i + 1) % n
            geo.face((rings[j][i], rings[j][i1], rings[j + 1][i1], rings[j + 1][i]),
                     ((ang[i] * rref, ell[j]), (ang[i + 1] * rref, ell[j]), (ang[i + 1] * rref, ell[j + 1]),
                      (ang[i] * rref, ell[j + 1])), m)
    for do, j, up in ((cap_bottom, 0, False), (cap_top, len(prof) - 1, True)):
        r, z = prof[j]
        if not do or r < 1e-9:
            continue
        c = geo.v((0.0, 0.0, z))
        m = (mats[min(j, len(mats) - 1)] if mats else mat)
        for i in range(n):
            i1 = (i + 1) % n
            p0, p1 = (r * math.cos(ang[i]), r * math.sin(ang[i])), (r * math.cos(ang[i + 1]), r * math.sin(ang[i + 1]))
            if up:
                geo.face((c, rings[j][i], rings[j][i1]), ((0, 0), p0, p1), m)
            else:
                geo.face((c, rings[j][i1], rings[j][i]), ((0, 0), (-p1[0], p1[1]), (-p0[0], p0[1])), m)
    return geo


def prism(geo, outline, z0, z1, mat, chamfer=0.0, top_mat=None):
    """A convex outline [(x, y), ...] (counter-clockwise seen from +z) pulled from z0 up to z1, its top and bottom
    edges chamfered. Faces: bottom, top (fans from the middle), walls, chamfer bands; each a planar-uv island."""
    O = np.asarray(outline, float)
    n = len(O)
    c = O.mean(0)
    ch = min(chamfer, (z1 - z0) / 2 - 1e-6) if chamfer > 0 else 0.0
    inner = O
    if ch > 0:                                        # the top and bottom outlines, pulled in by the chamfer
        inner = np.zeros_like(O)
        for k in range(n):
            a, b, d = O[k - 1], O[k], O[(k + 1) % n]
            e0, e1 = unit(b - a), unit(d - b)
            n0, n1 = np.array([e0[1], -e0[0]]), np.array([e1[1], -e1[0]])     # outward for a ccw outline
            m = unit(n0 + n1)
            inner[k] = b - m * (ch / max(0.3, float(m @ n0)))
    per = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(np.vstack([O, O[:1]]), axis=0), axis=1))]

    def ring(P2, z):
        return [geo.v((p[0], p[1], z)) for p in P2]

    bot_in, bot, top, top_in = ring(inner, z0), ring(O, z0 + ch), ring(O, z1 - ch), ring(inner, z1)
    for k in range(n):
        k1 = (k + 1) % n
        u0, u1 = per[k], per[k + 1]
        geo.face((bot[k], bot[k1], top[k1], top[k]), ((u0, 0), (u1, 0), (u1, z1 - z0 - 2 * ch), (u0, z1 - z0 - 2 * ch)), mat)
        if ch > 0:
            w = ch * 1.414
            geo.face((top[k], top[k1], top_in[k1], top_in[k]), ((u0, 0), (u1, 0), (u1, w), (u0, w)), mat)
            geo.face((bot_in[k], bot_in[k1], bot[k1], bot[k]), ((u0, 0), (u1, 0), (u1, w), (u0, w)), mat)
    ct, cb = geo.v((c[0], c[1], z1)), geo.v((c[0], c[1], z0))
    tm = top_mat or mat
    for k in range(n):
        k1 = (k + 1) % n
        geo.face((ct, top_in[k], top_in[k1]), (tuple(c), tuple(inner[k]), tuple(inner[k1])), tm)
        geo.face((cb, bot_in[k1], bot_in[k]), ((-c[0], c[1]), (-inner[k1][0], inner[k1][1]), (-inner[k][0], inner[k][1])), mat)
    return geo


def cbox(geo, x0, x1, y0, y1, z0, z1, mat, chamfer=0.0005, corner=0.0, n=3, top_mat=None):
    """A box with chamfered top and bottom edges; corner > 0 rounds its four upright edges."""
    if corner > 0:
        r = min(corner, (x1 - x0) / 2 - 1e-6, (y1 - y0) / 2 - 1e-6)
        O = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            for k in range(n + 1):
                a = math.radians(a0 + 90.0 * k / n)
                O.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    else:
        O = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return prism(geo, O, z0, z1, mat, chamfer, top_mat)


def place(geo, origin, x, z, name=None):
    """A Geo built in its own frame, set down in the carrier's: local x along the vector x, local z along z (made
    square to x), local y = z cross x. Returns a new Geo; stitch lines move with it."""
    ex = unit(np.asarray(x, float))
    ez = np.asarray(z, float)
    ez = unit(ez - ex * (ez @ ex))
    ey = np.cross(ez, ex)
    R = np.stack([ex, ey, ez], 1)                     # columns: local axes in the carrier's frame
    o = np.asarray(origin, float)
    out = Geo(name or geo.name)
    V = np.array(geo.verts, float).reshape(-1, 3)
    out.verts = [tuple(p) for p in (V @ R.T + o)]
    out.faces, out.uvs, out.mats = list(geo.faces), list(geo.uvs), list(geo.mats)
    for s in geo.stitches:
        out.stitches.append(dict(s, host=out.name, pts=np.asarray(s["pts"], float) @ R.T + o))
    return out


def mirrored(geo, name=None):
    """The same piece on the other side (A -> -A): faces re-wound so they still face out; uv kept (the texture is
    then mirrored on that piece, which nobody can tell on webbing or plastic; do NOT use it for lettering)."""
    out = Geo(name or geo.name + "_r")
    out.verts = [(-p[0], p[1], p[2]) for p in geo.verts]
    out.faces = [tuple(reversed(f)) for f in geo.faces]
    out.uvs = [tuple((-u, v) for u, v in reversed(uv)) for uv in geo.uvs]
    out.mats = list(geo.mats)
    for s in geo.stitches:
        P = np.asarray(s["pts"], float).copy()
        P[:, 0] *= -1
        t = dict(s, host=out.name, pts=P)
        if s.get("uv") is not None:
            t["uv"] = np.asarray(s["uv"], float) * (-1.0, 1.0)
        out.stitches.append(t)
    return out
