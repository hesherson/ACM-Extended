"""v10 of the carrier's two game models (the carrier alone, and on a backpack), from the parts in tools/talon_bag.

    python tools/talon_bag/build_v10.py <out dir> [atlas size=4096] [--picture] [--models-only] [--install]

Use --reuse-bake with baked inputs in bake/ and painted inputs in tex/ to rerun
the cloth fit and ray tracing only. --models-only uses an existing fitted atlas.
Use --fit-from-scan only when rebuilding the poses from local character scans (worn_fit.py: ACME_TALON_SCAN); the
new poses go to <out dir>/poses, never over the tracked ones (tools/assets/talon_poses).

The offline build uses NumPy, Pillow, scipy and embreex: the worn poses (worn_fit), the parts (assemble), ONE texture
atlas shared by the two models (bake_np, paint), then the two p3d files with their distance levels, shadow and
geometry levels, the PAA textures and the material. It writes into <out dir>; --install copies the result into
addons/acme_talon (the addon another thread's build would then ship, so only once it is ready).

The two models differ only in how the loose parts lie (the worn strap, the hanging belt halves): the pieces that
are the same in both are baked once, the others once per model, side by side in the atlas. Each written model then
goes through fixbag.py (2026-12-23): the hanging belt wings off, the one without a backpack straightened.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import build_talon_carry_bag as B          # noqa: E402
import assemble                            # noqa: E402
import bake_np                             # noqa: E402
import fixbag                              # noqa: E402
import frame as F                          # noqa: E402
import game as G                           # noqa: E402
import layout as L                         # noqa: E402
import worn_fit                            # noqa: E402

MODELS = ("talon_carry_bag", "talon_carry_bag_pack")
# the distance levels: (resolution, grid cell of the vertex clustering in metres, pieces left out)
LODS = ((2.0, 0.006, ()), (3.0, 0.012, ()), (4.0, 0.024, ()), (5.0, 0.050, ()))
# the litter's block above the panel for the shadow and geometry levels: half depth, half width (blocks() draws
# 0.105 x 0.14 times these)
LITTER_BLOCK = (0.090 / 0.105, 0.086 / 0.14)


def union(ga, gb):
    """The pieces of the two models as one list for one atlas, and per piece 0 (the same in both), 1 or 2 (in
    that model only; model 2's are renamed <name>@2)."""
    other = {g.name: g for g in gb}
    out, groups = [], []
    for g in ga:
        h = other.pop(g.name, None)
        same = (h is not None and len(h.verts) == len(g.verts) and len(h.faces) == len(g.faces)
                and np.allclose(np.array(g.verts), np.array(h.verts), atol=1e-7))
        out.append(g)
        groups.append(0 if same else 1)
        if h is not None and not same:
            h.name += "@2"
            out.append(h)
            groups.append(2)
    for h in other.values():
        h.name += "@2"
        out.append(h)
        groups.append(2)
    return out, groups


def only(car, group):
    """The carrier with just the faces of one model (pieces of group 0 and `group`)."""
    keep = np.isin(car.group[car.piece], (0, group))
    sub = G.Carrier.__new__(G.Carrier)
    sub.__dict__.update(car.__dict__)
    sub.fs, sub.fc, sub.piece, sub.mat = car.fs[keep], car.fc[keep], car.piece[keep], car.mat[keep]
    return sub


def belt_boxes_from(pose):
    """The hanging belt halves as slim boxes for the shadow and the geometry (as the builder's belt_boxes)."""
    def boxes(bag):
        out = []
        for side in (-1, 1):
            P, N = pose.belt[side]
            idx = np.linspace(0, len(P) - 1, 6).round().astype(int)
            pts = [F.bag_from_spec(P[i] + N[i] * 0.005, B) for i in idx]
            outs = [B.unit(F.dir_bag_from_spec(N[i])) for i in idx]
            out.append((pts, outs, 0.060, 0.010))
        return out
    return boxes


def build_model(name, group, car, out_dir):
    B.use_variant(name)
    bag = B.Bag()
    pose = L.worn(name)
    B.belt_boxes = belt_boxes_from(pose)
    sub = only(car, group)
    levels = [B.placed(G.level(sub, B, 1.0, B.RES_PROPS), bag)]
    counts = [len(levels[0]["faces"])]
    for res, cell, drop in LODS:
        V, inv, faces = G.decimate(sub, cell, drop)
        levels.append(B.placed(G.level(sub, B, res, B.RES_PROPS, faces=faces, verts=V, corner_point=inv), bag))
        counts.append(len(faces))
    sv = B.PModel()
    edges = B.shadow_volume(sv, bag)
    shadow = B.placed(sv.level(1e4, {"autocenter": "0"}), bag)
    shadow["sharp"] = edges
    bad = B.closed_edges(shadow)
    if bad or any(len(c) != 3 for c, _, _ in shadow["faces"]):
        raise SystemExit("%s: shadow volume not a closed triangulated solid (%d open edges)" % (name, bad))
    if B.signed_volume(shadow) >= 0:
        raise SystemExit("%s: shadow volume is inside out" % name)
    levels.append(shadow)
    for res in (1e13, 6e15, 7e15):
        g = B.PModel()
        B.blocks(g, bag, 0.0)
        n = len(g.pts)
        g.weights["Component01"] = {i: 1.0 for i in range(24)}
        g.weights["Component02"] = {i: 1.0 for i in range(24, n)}
        for k, (pts, outs, w, th) in enumerate(B.belt_boxes(bag)):
            a0 = len(g.pts)
            B.box_tube(g, [pts[3], pts[-1]], [outs[3], outs[3]], w, th)
            g.weights["Component%02d" % (3 + k)] = {i: 1.0 for i in range(a0, len(g.pts))}
        mass = None
        if res == 1e13:
            nb = len(g.pts) - n
            mass = [7.9 / n] * n + [0.1 / nb] * nb       # the Talon II (6.8 kg) in its carrier; the belt ends 0.1 kg
        levels.append(B.placed(g.level(res, {"autocenter": "0"}, mass), bag))
    levels.append(B.placed(B.memory({"center": [(B.TOP + B.BOTTOM) / 2, bag.yc, bag.zc],
                                     "top": [B.TALON_TOP, bag.yc, bag.zc]}), bag))
    # Visual, shadow and memory levels only (2026-12-13): the launcher slot's model is blank and every machine draws
    # the bag itself, a local object on the wearer's upper spine or lying in a weapon holder (fn_talonWorn.sqf), so
    # it sits right under any animation pack (the 10th SFG ones carry the launcher slot 7 to 10 cm low). A local
    # object with geometry, fire or view geometry would stop that machine's own bullets and block its walking.
    path = Path(out_dir) / (name + ".p3d")
    B.write(path, [B.turned(lv) for lv in levels if lv["res"] < 1e13 or 1e15 <= lv["res"] < 6e15])
    print("wrote %s: visual levels %s faces, shadow %d faces, %.1f MB" % (
        path.name, counts, len(shadow["faces"]), path.stat().st_size / 1e6))
    # on a backpack the bag keeps its slouch: only the model without one is turned upright and moved in
    fixbag.main(path, path, name == "talon_carry_bag")
    print("fixed %s: %.1f MB" % (path.name, path.stat().st_size / 1e6))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    out = Path(args[0])
    size = int(args[1]) if len(args) > 1 else 4096
    (out / "data").mkdir(parents=True, exist_ok=True)
    worn_fit.patch()
    B.TALON_SQUEEZE = LITTER_BLOCK
    if "--fit-from-scan" in sys.argv:            # (else the tracked strap paths, layout.POSES: no body scan needed)
        L.POSES = out / "poses"
        for name in MODELS:
            worn_fit.make(name, L.POSES)
    poses = [L.worn(name) for name in MODELS]
    bake = out / "bake"
    fitted = out / "fitted"
    if "--models-only" not in sys.argv and "--reuse-bake" not in sys.argv:
        geos, groups = union(assemble.build(poses[0], quiet=True), assemble.build(poses[1], quiet=True))
        assemble.check(geos)
        print("pieces: %d in both models, %d and %d of their own" % (groups.count(0), groups.count(1), groups.count(2)))
        bake_np.bake(geos, bake, size, groups=groups)
        subprocess.run([sys.executable, str(HERE / "paint.py"), str(bake), str(out / "tex"), "talon_bag"], check=True)
    if "--models-only" not in sys.argv:
        import cloth_finish
        cloth_finish.build(bake, out / "tex", fitted)
        G.install_textures(fitted / "tex", out / "data")
    mesh = fitted / "bag_mesh.npz"
    if not mesh.exists():
        raise FileNotFoundError("Run a full build or use --reuse-bake to fit the original atlas first")
    car = G.Carrier(mesh)
    car.group = np.load(mesh)["piece_group"]
    for k, name in enumerate(MODELS):
        build_model(name, k + 1, car, out)
    if "--picture" in sys.argv:                      # the inventory picture (its own small bake of the studio pose)
        subprocess.run([sys.executable, str(HERE / "picture.py"), str(out / "pic"),
                        str(out / "data" / "talon_carry_bag_x_ca.paa")], check=True)
    for f in sorted((out / "data").iterdir()):
        print("  data/%s  %.1f MB" % (f.name, f.stat().st_size / 1e6))
    if "--install" in sys.argv:
        for name in MODELS:
            shutil.copy2(out / (name + ".p3d"), B.ADDON / (name + ".p3d"))
        for f in (out / "data").iterdir():
            shutil.copy2(f, B.DATA / f.name)
        print("installed into", B.ADDON)


if __name__ == "__main__":
    main()
