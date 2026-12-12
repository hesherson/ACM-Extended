"""Build the medical-menu torso region overlays for addons/acme_torso (dev only).

Two selectable regions cut from ACE's own torso art along an approximate diaphragm (the real thorax/abdomen
split): two domes, the right one a little higher, a shallow dip at the midline where the heart sits, sloping down
to the lower ribs at the flanks. Same curve in game code: ACME_fnc_tzRegionOf (cm below the sternal notch by
degrees round the trunk, + = casualty's right = screen left in the front view).
Inputs (ACE medical_gui/data/body_image): torso.paa (fill, alpha up to ~77) and torso_s.paa (selection outline).
Output (128x256 crops of the 512 frame, x 192..320, y 64..320) in addons/acme_torso/ui/:
  region_chest_ca.paa, region_abdomen_ca.paa        torso fill above / below the cut
  region_chest_s_ca.paa, region_abdomen_s_ca.paa    ACE's torso outline above / below the cut, closed by a stroke
                                                    along the cut with the same 4 px profile as the outline
  region_cut_s_ca.paa                               the stroke along the cut alone
Usage: python tools/build_torso_zone_art.py PATH/TO/ace/medical_gui/data/body_image
"""
import sys
from collections import deque
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import acme_paa  # noqa: E402

CENTER_X = 255.5                 # midline of ACE's torso outline
HALF_W = 46.0                    # sets how the curve maps to columns; > the outline's half width (~39), so the
                                 # cut meets ACE's outline at a moderate slope instead of running down its inside
PX_PER_CM = 37.0 / 12.0          # xiphoid (17 cm, row 147) to the flank ribs (29 cm, row 184)
# Diaphragm, cm below the sternal notch by degrees round the trunk (front half), per side.
DIA_R = [(0, 26), (10, 25), (30, 24), (50, 25.5), (70, 29), (90, 34)]
DIA_L = [(0, 26), (10, 25.5), (30, 25), (50, 26.5), (70, 29.5), (90, 34)]


def cut_y(x):
    """Row of the diaphragm at column x (front view; screen left = casualty's right)."""
    u = min(1.0, abs(x - CENTER_X) / HALF_W)
    th = np.degrees(np.arcsin(u))
    tab = DIA_R if x < CENTER_X else DIA_L
    dcm = np.interp(th, [a for a, _ in tab], [c for _, c in tab])
    return 147.0 + (dcm - 17.0) * PX_PER_CM
CROP = (192, 64, 320, 320)


def save(path, a):
    x0, y0, x1, y1 = CROP
    img = np.zeros(a.shape + (4,), np.uint8)
    img[..., :3] = 255
    img[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    acme_paa.write_paa(str(path), img[y0:y1, x0:x1])


# ACE's torso_s stroke across the line from its outer edge (px -> alpha), measured on the straight runs of the
# sides and crotch with the corrected DXT5 decoder (sums about 650-700 across, peak 220-255).
EDGE_D = [0.0, 0.5, 1.5, 2.5, 3.5, 4.5, 5.0]
EDGE_A = [0, 50, 185, 240, 160, 40, 0]


def region_outline(mask):
    """Outline of a region drawn inside its edge with ACE's own stroke profile, so the outer edge matches
    torso_s and the cut edge and corners use the same stroke (one seamless line)."""
    h, w = mask.shape
    m = np.pad(mask, 1)
    edges = []
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        nb = m[1 + dy:h + 1 + dy, 1 + dx:w + 1 + dx]
        yy, xx = np.nonzero(mask & ~nb)
        edges.append(np.stack([yy + 0.5 + dy * 0.5, xx + 0.5 + dx * 0.5], 1))
    e = np.concatenate(edges)
    yy, xx = np.nonzero(mask)
    out = np.zeros((h, w), np.int32)
    d = np.full(len(yy), 99.0)
    for i in range(0, len(e), 256):
        c = e[i:i + 256]
        d = np.minimum(d, np.min(np.hypot((yy + 0.5)[:, None] - c[None, :, 0], (xx + 0.5)[:, None] - c[None, :, 1]), 1))
    out[yy, xx] = np.interp(d, EDGE_D, EDGE_A).astype(np.int32)
    return out


def main(src_dir, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    fill = acme_paa.read_paa(str(src_dir / "torso.paa"))[..., 3].astype(np.int32)
    s_alpha = acme_paa.read_paa(str(src_dir / "torso_s.paa"))[..., 3].astype(np.int32)
    h, w = s_alpha.shape
    ys = np.mgrid[0:h, 0:w][0]
    stroke = s_alpha > 40
    outside = np.zeros((h, w), bool)
    q = deque([(0, 0)])
    outside[0, 0] = True
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not outside[ny, nx] and not stroke[ny, nx]:
                outside[ny, nx] = True
                q.append((ny, nx))
    inner = ~outside & ~stroke
    xs = np.mgrid[0:h, 0:w][1]
    by = np.array([cut_y(x) for x in range(w)])          # boundary row per column
    # Stroke: distance to the boundary curve (sampled densely), 4 px wide with the outline's soft profile.
    px = np.linspace(150, 362, 2121)
    pts = np.stack([px, np.array([cut_y(x) for x in px])], 1)
    y0, y1, x0, x1 = 120, 240, 190, 330
    gy, gx = np.mgrid[y0:y1, x0:x1]
    d = np.full(gy.shape, 99.0)
    for cx, cy in pts:
        d = np.minimum(d, np.hypot(gx + 0.5 - cx, gy + 0.5 - cy))
    prof = np.interp(d, [0, 0.8, 1.6, 2.4], [230, 215, 90, 0])
    cut = np.zeros((h, w), np.int32)
    cut[y0:y1, x0:x1] = prof.astype(np.int32)
    cut = np.where(inner, cut, 0)
    upper = (ys + 0.5) < by[xs]
    # Region outlines: ACE's own outline, clipped at the curve with anti-aliased coverage, plus a stroke along the
    # curve drawn on the region's own side with ACE's edge profile (measured from the curve). The two meet at the
    # sides like a mitred corner: same outer edge, same profile, no gap or tail.
    dist = np.full((h, w), 99.0)
    dist[y0:y1, x0:x1] = d
    torso = ~outside
    cover_up = np.clip(by[xs] - ys, 0.0, 1.0)              # share of the pixel above the curve
    for name, cover, side in (("chest", cover_up, upper), ("abdomen", 1.0 - cover_up, ~upper)):
        edge = np.where(torso & side, np.interp(dist, EDGE_D, EDGE_A), 0)
        save(out_dir / f"region_{name}_s_ca.paa", np.maximum(s_alpha * cover, edge))
    save(out_dir / "region_chest_ca.paa", np.where(upper, fill, 0))
    save(out_dir / "region_abdomen_ca.paa", np.where(~upper, fill, 0))
    save(out_dir / "region_cut_s_ca.paa", cut)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(__file__).resolve().parent.parent / "addons" / "acme_torso" / "ui")
