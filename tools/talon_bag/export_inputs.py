"""What Blender needs from the game side, as one file: the folded Talon (its real game model, to build the carrier
round and to shade against), and the worn shoulder strap's fitted line for each of the two models.

    python tools/talon_bag/export_inputs.py <work dir>

Writes <work dir>/inputs.npz and the Talon's textures as PNG beside it.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_talon_carry_bag as B          # noqa: E402
import frame as F                          # noqa: E402


def main():
    work = Path(sys.argv[1])
    work.mkdir(parents=True, exist_ok=True)
    P, N, recs = B.talon_top()
    height = float(P[:, 1].max())
    S = F.spec_from_talon(P, height)
    cp, cuv, fs, fc, ft, tex = [], [], [], [], [], []
    for vs, flags, t, m in recs:
        t = t.decode("latin1")
        if t not in tex:
            tex.append(t)
        fs.append(len(cp))
        fc.append(len(vs))
        ft.append(tex.index(t))
        for p, n, u, v in vs:
            cp.append(p)
            cuv.append((u, 1.0 - v))
    out = dict(talon_points=S, talon_corner_point=np.array(cp), talon_corner_uv=np.array(cuv), talon_face_start=np.array(fs),
               talon_face_count=np.array(fc), talon_face_tex=np.array(ft), talon_tex=np.array(tex),
               talon_height=np.array(height))
    # winding check: counter-clockwise from outside in the spec frame = the stored normal turned into it, negated
    q = [S[[cp[fs[k] + j] for j in range(3)]] for k in range(0, len(fs), 37)]
    geo = np.array([np.cross(a[1] - a[0], a[2] - a[0]) for a in q])
    Nn = np.asarray(N, float)
    stored = np.array([Nn[recs[k][0][0][1]] for k in range(0, len(fs), 37)])
    out_dir = -np.stack([stored[:, 2] / F.SQUEEZE[1], stored[:, 0] / F.SQUEEZE[0], -stored[:, 1]], -1)
    agree = float(np.mean(np.sum(geo * out_dir, 1) > 0))
    print("talon: %d points, %d faces, %.3f m tall; faces wound outward in the spec frame: %.1f%%" % (
        len(S), len(fs), height, 100 * agree))
    for name in B.VARIANTS:
        B.use_variant(name)
        line, nrm = B.strap_line()
        bag_pts = B.to_bag_frame(line)
        bag_nrm = np.asarray(nrm, float) @ B.bag_rotation()
        out["strap_%s_pts" % name] = F.spec_from_bag(bag_pts, B)
        out["strap_%s_nrm" % name] = F.dir_spec_from_bag(bag_nrm)
        a = out["strap_%s_pts" % name]
        print("%s strap: %d points, starts A %.3f D %.3f H %.3f, ends A %.3f D %.3f H %.3f" % (
            name, len(a), *a[0], *a[-1]))
    np.savez_compressed(work / "inputs.npz", **out)
    for t in tex:
        src = B.ROOT / "addons" / t.replace("\\", "/")
        if src.exists():
            B.paa_convert(src, work / (Path(t).stem + ".png"))
    print("wrote", work / "inputs.npz", "and", ", ".join(Path(t).stem + ".png" for t in tex))


if __name__ == "__main__":
    main()
