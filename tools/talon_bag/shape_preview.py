"""A quick look at the pieces' SHAPE without Blender (plain numpy, one core, a few seconds): flat-lit, each
material a grey of its own, stitch lines drawn in. For checking layout and proportions against the photos; the
real look (weave, thread, shading) comes from the Blender bake.

    from shape_preview import render
    render([geo, ...], "rear34", "out.png", size=1000, zoom=(A, D, H, half_height_m), talon=inputs_npz_path)

Views are tbl.bl.VIEWS' angles: azimuth 0 looks at the back panel from the wearer's side.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

VIEWS = {"rear": (0, 8), "rear34": (-28, 14), "front34r": (152, 12), "front34l": (212, 14), "front": (180, 8),
         "side": (90, 8), "side_r": (-90, 8), "top": (160, 62), "under": (20, -50)}
TONES = {"cordura": (74, 74, 78), "cordura_taut": (74, 74, 78), "web": (48, 48, 52), "web_wide": (52, 52, 56), "binding": (60, 58, 56),
         "plastic": (24, 24, 26), "mesh": (58, 58, 62), "talon": (70, 84, 60), "cap": (38, 38, 40),
         "olive": (98, 106, 72), "rivet": (170, 170, 165), "litter": (40, 40, 44)}
THREAD = (214, 214, 206)
THREADS = {"grey": THREAD, "black": (8, 8, 8), "red": (214, 70, 50)}


def _basis(view):
    az, el = VIEWS[view] if isinstance(view, str) else view
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    f = -d
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, d


def render(geos, view, path, size=1000, zoom=None, talon=None, stitches=True, aspect=1.25, bg=(236, 236, 236), tones=None):
    r, u, d = _basis(view)
    tone = dict(TONES, **(tones or {}))
    tris, cols = [], []
    for g in geos:
        V = np.array(g.verts, float)
        for f, m in zip(g.faces, g.mats):
            c = tone.get(m, tone.get(m.split("_")[0], (120, 100, 100)))
            tris.append(V[[f[0], f[1], f[2]]])
            cols.append(c)
            if len(f) == 4:
                tris.append(V[[f[0], f[2], f[3]]])
                cols.append(c)
    if talon is not None:
        t = np.load(talon)
        P, cp, fs, fc = t["talon_points"], t["talon_corner_point"], t["talon_face_start"], t["talon_face_count"]
        tex = t["talon_face_tex"]
        tt = [(40, 40, 42), (30, 30, 32), (64, 76, 52)]
        for k in range(len(fs)):
            ids = cp[fs[k]:fs[k] + fc[k]]
            c = tt[int(tex[k]) % 3]
            tris.append(P[[ids[0], ids[1], ids[2]]])
            cols.append(c)
            if fc[k] == 4:
                tris.append(P[[ids[0], ids[2], ids[3]]])
                cols.append(c)
    T = np.array(tris)
    C = np.array(cols, float)
    X, Y, Z = T @ r, T @ u, T @ d
    if zoom is not None:
        c0 = np.array(zoom[:3])
        cx, cy, half = c0 @ r, c0 @ u, zoom[3]
    else:
        cx, cy = (X.min() + X.max()) / 2, (Y.min() + Y.max()) / 2
        half = max((Y.max() - Y.min()) / 2, (X.max() - X.min()) / 2 * aspect) * 1.04
    H, W = size, int(size / aspect)
    k = H / (2 * half)
    sx, sy = (X - cx) * k + W / 2, H / 2 - (Y - cy) * k
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    ln = np.linalg.norm(n, axis=1)
    n = n / np.where(ln < 1e-15, 1, ln)[:, None]
    light = np.array(r) * 0.45 + np.array(u) * 0.55 + np.array(d) * 0.75
    light /= np.linalg.norm(light)
    facing = n @ d
    shade = 0.30 + 0.80 * np.clip(n @ light, 0, 1)
    img = np.empty((H, W, 3))
    img[:] = bg
    zb = np.full((H, W), -1e9)
    for i in np.where((facing > 0) & (ln > 1e-15))[0]:
        x, y, z = sx[i], sy[i], Z[i]
        x0, x1 = int(max(0, math.floor(x.min()))), int(min(W - 1, math.ceil(x.max())))
        y0, y1 = int(max(0, math.floor(y.min()))), int(min(H - 1, math.ceil(y.max())))
        if x1 < x0 or y1 < y0:
            continue
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-12:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
        w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
        w2 = 1 - w0 - w1
        zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        ok = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6) & (zz > sub)
        if ok.any():
            sub[ok] = zz[ok]
            img[y0:y1 + 1, x0:x1 + 1][ok] = C[i] * shade[i]
    pic = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    if stitches:
        dr = ImageDraw.Draw(pic)
        for g in geos:
            for s in g.stitches:
                P = np.asarray(s["pts"], float)
                px, py, pz = (P @ r - cx) * k + W / 2, H / 2 - (P @ u - cy) * k, P @ d
                wid = 1 if s["kind"] == "run" else max(2, int(s.get("width", 0.0025) * k))
                for j in range(len(P) - 1):
                    xi, yi = int(px[j]), int(py[j])
                    if 0 <= xi < W and 0 <= yi < H and pz[j] >= zb[yi, xi] - 0.004:
                        if s["kind"] == "run" and (j // 2) % 2:
                            continue                                  # dashes
                        dr.line([(px[j], py[j]), (px[j + 1], py[j + 1])], fill=THREADS.get(s.get("thread", "grey"), THREAD), width=wid)
    pic.save(path)
    return pic


def sheet(geos, views, path, size=900, talon=None, **kw):
    """Several views side by side."""
    pics = [render(geos, v, path, size=size, talon=talon, **kw) for v in views]
    W = sum(p.width for p in pics)
    out = Image.new("RGB", (W, size), (236, 236, 236))
    x = 0
    for p in pics:
        out.paste(p, (x, 0))
        x += p.width
    out.save(path)
    return out
