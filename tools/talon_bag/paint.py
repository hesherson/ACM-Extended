"""Finish the baked atlas outside Blender: sew the stitches in, shade, and write the game's four textures.

    python tools/talon_bag/paint.py <bake dir> <out dir> [name]

Reads bake_albedo/gloss/spec/normal/ao.png and bag_mesh.npz (bl.bake), writes <name>_co.png, _nohq.png, _smdi.png,
_as.png (name defaults to talon_bag). Every stitch line arrives as points in atlas pixels with the true length
along it, so stitches have their real length (25.4 / spi mm), the thread its real thickness, and the fabric dips
along each row as a sewn seam does.
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

Image.MAX_IMAGE_PIXELS = None

THREADS = {"": (40, 39, 37), "grey": (40, 39, 37), "black": (16, 16, 17), "red": (192, 54, 40), "coyote": (120, 98, 70),
           "olive": (74, 78, 56)}
THREAD_WIDE = {"red": 1.7}  # the litter's red rows are heavy thread: a recognition feature, seen across a room
THREAD_D = 0.00046          # thread thickness as drawn (m): Tex 70-90 bonded nylon, a touch over size to read
THREAD_H = 0.00022          # how far a stitch stands proud (m)
GAP = 0.0015                # between stitches, where the thread dives (m): wide enough to read as dashes
SPI = 5.6                   # stitches per inch unless a line says otherwise (4.5 mm: 3 mm of thread, a gap)
TACK_SCALE = 0.72           # bar tacks are slim on the real carrier: about 1.8 mm where the parts ask for 2.5
PUCKER_W, PUCKER_H = 0.0028, 0.00014      # the dip along a row: width and depth (m)
FLIP_GREEN = True           # the game's normal maps: green down (DirectX)
AO_IN_COLOR = 0.50          # how much of the ambient shadow also goes into the color
SKY_IN_COLOR = 0.30         # and of the soft shadow of the light from above (bake_sky.png): the shadow under every
#                             strap, PALS row and buckle that the game's own shadows are too coarse to draw
NORMAL_GAIN = 1.5           # the baked weave relief, steepened: the game's lighting is flatter than a studio's


def load(path, mode):
    return np.asarray(Image.open(path).convert(mode), np.float32) / 255.0


def pieces(pts, ppm):
    """Split a line where it jumps to another uv island (pixels moved far more than its true length allows)."""
    xy, d = pts[:, :2], pts[:, 2]
    step_px = np.linalg.norm(np.diff(xy, axis=0), axis=1)
    step_m = np.maximum(np.diff(d), 1e-6)
    cut = np.where(step_px > 3.0 * step_m * ppm + 2.0)[0]
    out, a = [], 0
    for c in cut:
        if c + 1 - a >= 2:
            out.append((xy[a:c + 1], d[a:c + 1]))
        a = c + 1
    if len(xy) - a >= 2:
        out.append((xy[a:], d[a:]))
    return out


def stroke(draw, a, b, width, fill):
    draw.line([tuple(a), tuple(b)], fill=fill, width=max(1, int(round(width))))
    r = width / 2.0
    if r >= 1.0:
        for p in (a, b):
            draw.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)


def sew(table, size, ss=2, seed=7):
    """Masks at ss x the atlas: thread (L), its color (RGB), the dip along rows (L)."""
    W = size * ss
    ppm = float(table["px_per_m"]) * ss
    rng = np.random.default_rng(seed)
    thread = Image.new("L", (W, W), 0)
    color = Image.new("RGB", (W, W), (0, 0, 0))
    dip = Image.new("L", (W, W), 0)
    dt, dc, dd = ImageDraw.Draw(thread), ImageDraw.Draw(color), ImageDraw.Draw(dip)
    names = [str(x) for x in table["st_threads"]]
    n_st = 0
    for k in range(len(table["st_start"])):
        a, n = int(table["st_start"][k]), int(table["st_count"][k])
        pts = table["st_pts"][a:a + n].copy()
        pts[:, :2] *= ss
        tname = names[int(table["st_thread"][k])]
        base = np.array(THREADS.get(tname, THREADS[""]), float)
        wide = THREAD_WIDE.get(tname, 1.0)
        kind = int(table["st_kind"][k])
        spi = float(table["st_spi"][k]) or SPI
        for xy, d in pieces(pts, ppm):
            f = lambda t: np.array([np.interp(t, d, xy[:, 0]), np.interp(t, d, xy[:, 1])])
            total = d[-1] - d[0]
            if kind == 0:                                         # a row of stitches
                L = 0.0254 / spi
                m = max(1, int(round(total / L)))
                L = total / m
                dd.line([tuple(p) for p in xy], fill=255, width=max(1, int(PUCKER_W * ppm)))
                for i in range(m):
                    t0, t1 = d[0] + i * L + GAP / 2, d[0] + (i + 1) * L - GAP / 2
                    if t1 <= t0:
                        continue
                    if rng.random() < 0.02:                       # now and then a stitch has sunk out of sight
                        continue
                    tone = float(np.clip(rng.normal(1.0, 0.10), 0.7, 1.25))
                    col = tuple(int(c) for c in np.clip(base * tone, 0, 255))
                    j = rng.normal(0, 0.12 * THREAD_D * ppm, 4)   # a hand-fed seam is never dead straight
                    p0, p1 = f(t0) + j[:2], f(t1) + j[2:]
                    stroke(dt, p0, p1, THREAD_D * wide * ppm, 255)
                    stroke(dc, p0, p1, THREAD_D * wide * ppm + 2, col)
                    n_st += 1
            else:                                                 # a bar tack: a tight zigzag across the line
                wid = (float(table["st_width"][k]) or 0.0025) * TACK_SCALE * float(rng.uniform(0.85, 1.15)) * ppm
                pitch = 0.00042
                # each tack is its own: it leans a few degrees, stops a little short at either end, and one is
                # sewn a shade heavier than the next (the first build's were one stamp, a barcode of white ticks)
                lean = math.tan(math.radians(float(rng.normal(0.0, 3.5))))
                t_lo = d[0] + float(rng.uniform(0.0, 0.0012))
                t_hi = d[-1] - float(rng.uniform(0.0, 0.0012))
                if t_hi - t_lo < 0.003:
                    t_lo, t_hi = d[0], d[-1]
                mid_t = 0.5 * (t_lo + t_hi)
                f0 = f

                def f(t, f0=f0, lean=lean, mid_t=mid_t):
                    q = f0(min(t + 0.001, d[-1])) - f0(max(t - 0.001, d[0]))
                    q = q / (np.linalg.norm(q) or 1.0)
                    return f0(t) + np.array([-q[1], q[0]]) * (lean * (t - mid_t) * ppm)
                tb = base * float(rng.uniform(0.86, 1.10))
                total = t_hi - t_lo
                m = max(2, int(total / pitch))
                dd.line([tuple(p) for p in xy], fill=255, width=max(1, int(wid + 0.0012 * ppm)))
                prev = None
                for i in range(m + 1):
                    t = t_lo + total * i / m
                    p = f(t)
                    q = f(min(t + pitch, d[-1])) - f(max(t - pitch, d[0]))
                    q = q / (np.linalg.norm(q) or 1.0)
                    side = np.array([-q[1], q[0]]) * (wid / 2) * (1 if i % 2 else -1)
                    cur = p + side
                    if prev is not None:
                        tone = float(np.clip(rng.normal(1.0, 0.06), 0.8, 1.2))
                        col = tuple(int(c) for c in np.clip(tb * tone, 0, 255))
                        stroke(dt, prev, cur, 0.8 * THREAD_D * ppm, 255)
                        stroke(dc, prev, cur, 0.8 * THREAD_D * ppm + 2, col)
                    prev = cur
                n_st += m
    return thread, color, dip, n_st


def main():
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    name = sys.argv[3] if len(sys.argv) > 3 else "talon_bag"
    dst.mkdir(parents=True, exist_ok=True)
    table = np.load(src / "bag_mesh.npz", allow_pickle=False)
    size = int(table["size"])
    ppm = float(table["px_per_m"])
    co = load(src / "bake_albedo.png", "RGB")
    gloss = load(src / "bake_gloss.png", "L")
    spec = load(src / "bake_spec.png", "L")
    nrm = load(src / "bake_normal.png", "RGB") * 2.0 - 1.0
    ao = load(src / "bake_ao.png", "L")
    sky = load(src / "bake_sky.png", "L") if (src / "bake_sky.png").exists() else np.ones_like(ao)
    nrm[..., :2] *= NORMAL_GAIN
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    ss = 2 if size <= 4096 else 1
    thread, tcol, dip, n_st = sew(table, size, ss)
    down = lambda im: np.asarray(im.resize((size, size), Image.Resampling.LANCZOS), np.float32) / 255.0
    blur_px = lambda metres: max(0.6, metres * ppm * ss)
    t_mask = down(thread)
    t_col = np.asarray(tcol.resize((size, size), Image.Resampling.LANCZOS), np.float32) / 255.0
    t_round = down(thread.filter(ImageFilter.GaussianBlur(blur_px(THREAD_D * 0.35))))
    t_shadow = down(thread.filter(ImageFilter.GaussianBlur(blur_px(THREAD_D * 1.1))))
    d_soft = down(dip.filter(ImageFilter.GaussianBlur(blur_px(PUCKER_W * 0.45))))
    del thread, tcol, dip
    # color: the thread over the fabric, a little shadow round each stitch, the row's dip a touch darker
    shade = 1.0 - 0.30 * np.clip(t_shadow - t_mask, 0, 1) - 0.10 * d_soft
    lit = 0.80 + 0.35 * t_round                                   # a stitch is brighter along its crown
    sew_col = np.where(t_mask[..., None] > 0.02, t_col / np.maximum(t_mask[..., None], 0.02), 0.0)
    co = co * shade[..., None] * (1 - t_mask[..., None]) + np.clip(sew_col * lit[..., None], 0, 1) * t_mask[..., None]
    ao2 = np.clip(ao * (1.0 - 0.25 * np.clip(t_shadow - t_mask, 0, 1)), 0, 1)
    co = co * (1.0 - AO_IN_COLOR * (1.0 - ao2[..., None])) * (1.0 - SKY_IN_COLOR * (1.0 - sky[..., None]))
    # relief: stitches proud, rows dipped; into the baked normal
    h = THREAD_H * t_round - PUCKER_H * d_soft
    gy, gx = np.gradient(h)                                        # per pixel: rows (down), columns (right)
    n2 = np.stack([-gx * ppm, gy * ppm, np.ones_like(h)], -1)      # +y is up the image (uv v)
    n2 /= np.linalg.norm(n2, axis=-1, keepdims=True)
    n = np.stack([nrm[..., 0] + n2[..., 0], nrm[..., 1] + n2[..., 1], np.maximum(nrm[..., 2], 0.05) * n2[..., 2]], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if FLIP_GREEN:
        n[..., 1] = -n[..., 1]
    gloss = gloss * (1 - t_mask) + 0.30 * t_mask
    spec = spec * (1 - t_mask) + 0.16 * t_mask
    u8 = lambda a: np.clip(a * 255.0 + 0.5, 0, 255).astype(np.uint8)
    one = np.full_like(gloss, 1.0)
    Image.fromarray(u8(co), "RGB").save(dst / (name + "_co.png"))
    Image.fromarray(u8(n * 0.5 + 0.5), "RGB").save(dst / (name + "_nohq.png"))
    Image.fromarray(u8(np.stack([one, spec, gloss], -1)), "RGB").save(dst / (name + "_smdi.png"))
    Image.fromarray(u8(np.stack([one, ao2, one], -1)), "RGB").save(dst / (name + "_as.png"))
    print("painted %d stitches into %d px (%.2f px per mm): %s" % (n_st, size, ppm / 1000, dst))


if __name__ == "__main__":
    main()
