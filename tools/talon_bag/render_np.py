"""Look at the baked carrier with its finished textures, in plain numpy (one process, no GPU): a product-shot
style render to hold beside the reference photos before anything goes into the game.

    python tools/talon_bag/render_np.py <bake dir> <texture dir> <out dir> [view ...]

Reads bag_mesh.npz (bake_np.py) and <name>_co/_nohq/_smdi/_as.png (paint.py). Views as in shape_preview.VIEWS, or
"az,el". Orthographic; key, fill and rim lights, sky light through the ambient-shadow map, Blinn highlights from
the gloss and specular maps. No cast shadows.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from shape_preview import VIEWS, _basis               # noqa: E402

Image.MAX_IMAGE_PIXELS = None


def lin(c):
    c = np.asarray(c, np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


class Scene:
    def __init__(self, bake_dir, tex_dir, name="talon_bag", flip_green=True, group=None):
        m = np.load(Path(bake_dir) / "bag_mesh.npz", allow_pickle=False)
        self.V, self.cv, self.cuv, self.cn = m["verts"], m["corner_vert"], m["corner_uv"], m["corner_normal"]
        fs, fc = m["face_start"], m["face_count"]
        if group is not None and "piece_group" in m:      # one of the two game models: shared pieces and its own
            keep = np.isin(m["piece_group"][m["face_piece"]], (0, group))
            fs, fc = fs[keep], fc[keep]
        q = fc == 4
        self.tri = np.vstack([np.stack([fs, fs + 1, fs + 2], 1), np.stack([fs[q], fs[q] + 2, fs[q] + 3], 1)])
        t = Path(tex_dir)
        self.co = lin(np.asarray(Image.open(t / (name + "_co.png")).convert("RGB")))
        n = np.asarray(Image.open(t / (name + "_nohq.png")).convert("RGB"), np.float32) / 255.0 * 2 - 1
        if flip_green:
            n[..., 1] = -n[..., 1]
        self.nm = n
        self.smdi = np.asarray(Image.open(t / (name + "_smdi.png")).convert("RGB"), np.float32) / 255.0
        self.ao = np.asarray(Image.open(t / (name + "_as.png")).convert("RGB"), np.float32)[..., 1] / 255.0
        # tangent frame of each triangle from its uv
        P = self.V[self.cv[self.tri]]
        U = self.cuv[self.tri]
        e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
        d1, d2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]
        det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
        det = np.where(np.abs(det) < 1e-20, 1e-20, det)
        T = (e1 * d2[:, [1]] - e2 * d1[:, [1]]) / det[:, None]
        B = (e2 * d1[:, [0]] - e1 * d2[:, [0]]) / det[:, None]
        self.T = T / np.maximum(np.linalg.norm(T, axis=1), 1e-20)[:, None]
        self.B = B / np.maximum(np.linalg.norm(B, axis=1), 1e-20)[:, None]

    def sample(self, img, uv):
        h, w = img.shape[:2]
        x = np.clip(uv[:, 0] * w - 0.5, 0, w - 1.001)
        y = np.clip((1 - uv[:, 1]) * h - 0.5, 0, h - 1.001)
        x0, y0 = x.astype(int), y.astype(int)
        fx, fy = (x - x0)[:, None], (y - y0)[:, None]
        if img.ndim == 2:
            fx, fy = fx[:, 0], fy[:, 0]
        return (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy)
                + img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)

    def render(self, view, path, size=1400, zoom=None, aspect=1.0, ss=2, exposure=2.6, bg=(1.0, 1.0, 1.0), rgba=False):
        if isinstance(view, str) and view not in VIEWS:
            view = tuple(float(x) for x in view.split(","))
        r, u, d = _basis(view)
        H, W = size * ss, int(size / aspect) * ss
        Pw = self.V[self.cv[self.tri]]
        X, Y, Z = Pw @ r, Pw @ u, Pw @ d
        if zoom is not None:
            c0 = np.array(zoom[:3])
            cx, cy, half = c0 @ r, c0 @ u, zoom[3]
        else:
            cx, cy = (X.min() + X.max()) / 2, (Y.min() + Y.max()) / 2
            half = max((Y.max() - Y.min()) / 2, (X.max() - X.min()) / 2 * aspect) * 1.04
        k = H / (2 * half)
        sx, sy = (X - cx) * k + W / 2, H / 2 - (Y - cy) * k
        n = np.cross(Pw[:, 1] - Pw[:, 0], Pw[:, 2] - Pw[:, 0])
        tid = np.full((H, W), -1, np.int32)
        b0 = np.zeros((H, W), np.float32)
        b1 = np.zeros((H, W), np.float32)
        zb = np.full((H, W), -1e9, np.float32)
        x0a = np.clip(np.floor(sx.min(1)).astype(int), 0, W - 1)
        x1a = np.clip(np.ceil(sx.max(1)).astype(int), 0, W - 1)
        y0a = np.clip(np.floor(sy.min(1)).astype(int), 0, H - 1)
        y1a = np.clip(np.ceil(sy.max(1)).astype(int), 0, H - 1)
        vis = (n @ d > 0) & (sx.max(1) >= 0) & (sx.min(1) < W) & (sy.max(1) >= 0) & (sy.min(1) < H)
        for i in np.where(vis)[0]:
            x, y, z = sx[i], sy[i], Z[i]
            den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(den) < 1e-12:
                continue
            gx = np.arange(x0a[i], x1a[i] + 1) + 0.5
            gy = (np.arange(y0a[i], y1a[i] + 1) + 0.5)[:, None]
            w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
            w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
            w2 = 1 - w0 - w1
            zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
            sl = (slice(y0a[i], y1a[i] + 1), slice(x0a[i], x1a[i] + 1))
            ok = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5) & (zz > zb[sl])
            if ok.any():
                zb[sl][ok] = zz[ok]
                tid[sl][ok] = i
                b0[sl][ok] = w0[ok]
                b1[sl][ok] = w1[ok]
        yy, xx = np.nonzero(tid >= 0)
        t = tid[yy, xx]
        w0, w1 = b0[yy, xx][:, None], b1[yy, xx][:, None]
        w2 = 1 - w0 - w1
        c = self.tri[t]
        uv = self.cuv[c[:, 0]] * w0 + self.cuv[c[:, 1]] * w1 + self.cuv[c[:, 2]] * w2
        N = self.cn[c[:, 0]] * w0 + self.cn[c[:, 1]] * w1 + self.cn[c[:, 2]] * w2
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
        tn = self.sample(self.nm, uv)
        Np = self.T[t] * tn[:, [0]] + self.B[t] * tn[:, [1]] + N * tn[:, [2]]
        Np /= np.maximum(np.linalg.norm(Np, axis=1), 1e-12)[:, None]
        alb = self.sample(self.co, uv)
        sm = self.sample(self.smdi, uv)
        ao = self.sample(self.ao, uv)
        spec, gloss = sm[:, 1], sm[:, 2]
        out = np.zeros_like(alb)
        lights = ((r * -0.55 + u * 0.60 + d * 0.60, 2.3), (r * 0.80 + u * 0.15 + d * 0.55, 0.9),
                  (r * 0.25 + u * 0.85 - d * 0.35, 0.7))
        power = 2.0 ** (2.0 + gloss * 8.0)
        for ldir, strength in lights:
            l = ldir / np.linalg.norm(ldir)
            nl = np.clip(Np @ l, 0, 1)
            h = l + d
            h /= np.linalg.norm(h)
            sp = np.clip(Np @ h, 0, 1) ** power * (power + 8) / 25.0 * spec * 0.10
            shadow = 0.35 + 0.65 * ao                      # a crease also takes less of the lamps
            out += (alb * nl[:, None] + sp[:, None] * (nl > 0)[:, None]) * (strength * shadow)[:, None]
        sky = 0.55 + 0.45 * np.clip(Np @ u, -1, 1)
        fres = (1 - np.clip(Np @ d, 0, 1)) ** 4
        out += alb * (0.95 * sky * ao)[:, None] + (0.05 * fres * spec * ao)[:, None]
        img = np.empty((H, W, 3), np.float32)
        img[:] = bg
        img[yy, xx] = to_srgb(out * exposure / (1 + out * exposure * 0.35))
        pic = Image.fromarray(np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8), "RGB")
        if rgba:                                           # cut out: what is not the carrier is clear
            pic.putalpha(Image.fromarray(((tid >= 0) * 255).astype(np.uint8), "L"))
        if ss > 1:
            pic = pic.resize((W // ss, H // ss), Image.Resampling.LANCZOS)
        pic.save(path)
        return pic


if __name__ == "__main__":
    bake_dir, tex_dir, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    views = [a for a in sys.argv[4:] if not a.startswith("--")]
    opt = dict(a[2:].split("=") for a in sys.argv[4:] if a.startswith("--"))     # --group=1 --exposure=1.4
    sc = Scene(bake_dir, tex_dir, group=int(opt["group"]) if "group" in opt else None)
    for v in (views or ["rear34", "front34r", "front34l"]):
        sc.render(v, exposure=float(opt.get("exposure", 2.6)), path=str(out / ("render_%s.png" % v.replace(",", "_"))), zoom=(0.0, 0.10, 0.27, 0.32))
        print("rendered", v)
