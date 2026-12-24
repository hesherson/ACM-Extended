"""Round 7 of the Talon II carry bag (2026-12-06): the worn strap is the bag's LEFT shoulder strap, the right one
hangs slack on the panel, and the bag hangs slouched from the left shoulder (SLOUCH_*), its belt ends still plumb.

  python -m pytest tools/test_talon_bag_round7.py -q
  (TALON_BAG_ADDON=<folder> checks models built somewhere else, such as a staging folder)
"""
import math
import os
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import build_talon_carry_bag as B  # noqa: E402
from build_talon_knuckles import read  # noqa: E402

ADDON = Path(os.environ.get("TALON_BAG_ADDON", TOOLS.parent / "addons/acme_talon"))
BAGS = ("talon_carry_bag", "talon_carry_bag_pack")
KITBAG = dict(zl=-0.075, yf=-0.21, yr=-0.37, xt=-0.21, xb=0.20)   # the worn Kitbag's box (torso frame, v5 kitbox.py)


def to_bag(P):
    bag = B.Bag()
    xm = (B.TOP + B.BOTTOM) / 2
    o = np.array([xm + B.POSE_XD, B.POSE_YC, B.POSE_ZC])
    return (np.asarray(P, float) - o) @ B.bag_rotation() + np.array([xm, bag.yc, bag.zc])


def placed_pts(P):
    bag = B.Bag()
    return np.array(B.placed({"points": [tuple(p) for p in P], "normals": [(0, 0, 0)] * len(P)}, bag)["points"])


@pytest.mark.parametrize("name", BAGS)
def test_worn_strap_is_the_bags_left_strap(name):
    B.use_variant(name)
    bag = B.Bag()
    line, _ = B.strap_line()
    ends = to_bag(np.array([line[0], line[-1]]))
    for p in ends:
        assert p[2] - bag.zc > 0.03, (name, p)                  # on the bag's left half (+z), by the left strap's line
        assert p[1] > bag.yc + bag.a - 0.02                       # sewn into the back panel
    assert ends[0][0] < B.TOP + 0.05 and ends[1][0] > B.BOTTOM - 0.06   # ladder-lock under the rim, foot at the bottom


@pytest.mark.parametrize("name", BAGS)
def test_top_run_is_straight_and_taut(name):
    B.use_variant(name)
    line, _ = B.strap_line()
    k = B.STRAP_FIT[name]["k"]
    end = np.array(B.PATH[k][:3])
    i = int(np.argmin(np.linalg.norm(line - end, axis=1)))
    run = line[1:i + 1]
    d = run[-1] - run[0]
    off = np.linalg.norm(np.cross(run - run[0], d / np.linalg.norm(d)), axis=1)
    assert off.max() < 0.004                                      # within 4 mm of a straight line


@pytest.mark.parametrize("name", BAGS)
def test_spare_right_strap_lies_on_the_panel(name):
    B.use_variant(name)
    bag = B.Bag()
    pts, outs = B.spare_strap_line(bag)
    P = np.array(pts)
    assert np.all(P[:, 2] < bag.zc - 0.03)                          # the bag's right half
    assert np.all(P[:, 2] > bag.zc - bag.b - 0.013)                 # never off past its right side
    assert np.all(P[:, 1] > bag.yc + 0.02)                          # on the panel or its right corner, not the front
    # resting on it: no more than 1.2 cm off the wall (middle line), and it sags: its middle is off the straight line
    per = B.fine_perimeter(bag, 0.0, step=0.002)
    ring = np.array([(p[0], p[1]) for p in per])
    gap = [np.min(np.hypot(ring[:, 0] - q[1], ring[:, 1] - q[2])) for q in P]
    assert max(gap) < 0.012
    assert abs(P[len(P) // 2, 2] - P[0, 2]) > 0.01 or abs(P[len(P) // 2, 1] - P[0, 1]) > 0.01


@pytest.mark.parametrize("name", BAGS)
def test_bag_hangs_slouched(name):
    """The pose the builder works in. The shipped talon_carry_bag (no backpack) is straightened after it is written
    (2026-12-23, tools/talon_bag/fixbag.py --warp, called by build_v10.py); only the one on a backpack keeps this."""
    B.use_variant(name)
    bag = B.Bag()
    tl, tr = (B.TOP, bag.yc, bag.zc + bag.b), (B.TOP, bag.yc, bag.zc - bag.b)
    P = placed_pts([tl, tr, ((B.TOP + B.BOTTOM) / 2, bag.yc, bag.zc)])
    roll = math.degrees(math.atan2(P[1][0] - P[0][0], P[0][2] - P[1][2]))
    assert 8.0 <= roll <= 12.0                                      # the unsupported right side sags
    v = B.VARIANTS[name]
    base = v["panel_y"]  # noqa: F841 (the drop is measured on the middle against the unslouched build)
    roll0, pitch0, drop0 = B.SLOUCH_ROLL, B.SLOUCH_PITCH, B.SLOUCH_DROP
    try:
        B.SLOUCH_ROLL = B.SLOUCH_PITCH = B.SLOUCH_DROP = 0.0
        B.use_variant(name)
        mid0 = placed_pts([((B.TOP + B.BOTTOM) / 2, bag.yc, bag.zc)])[0]
    finally:
        B.SLOUCH_ROLL, B.SLOUCH_PITCH, B.SLOUCH_DROP = roll0, pitch0, drop0
        B.use_variant(name)
    assert 0.03 <= P[2][0] - mid0[0] <= 0.06                        # lower overall


def test_pack_model_keeps_off_the_kitbag():
    B.use_variant("talon_carry_bag_pack")
    bag = B.Bag()
    G = [(x, p[0], p[1]) for x in np.linspace(B.TOP, B.BOTTOM, 25) for p in bag.perimeter()]
    G = placed_pts(G)
    K = KITBAG
    inbox = (G[:, 0] > K["xt"]) & (G[:, 0] < K["xb"]) & (G[:, 1] < K["yf"]) & (G[:, 1] > K["yr"])
    assert G[inbox, 2].min() - K["zl"] >= 0.014


@pytest.mark.parametrize("name", BAGS)
def test_belt_ends_hang_plumb_not_with_the_bag(name):
    B.use_variant(name)
    bag = B.Bag()
    R = B.bag_rotation()
    down = B.world_down(B.BELT_SWING)
    for side, half, pad, outs, web, wouts, d_end in B.belt_lines(bag):
        run = R @ B.unit(np.array(web[-1]) - np.array(web[0]))       # the whole hanging run, in the torso frame
        assert math.degrees(math.acos(np.clip(run @ down, -1, 1))) < 4.0
        assert 0.15 <= np.linalg.norm(np.array(web[-1]) - np.array(web[0])) <= 0.25


# what hung free below the bag, taken off each written model by tools/talon_bag/fixbag.py (2026-12-23)
BELT_WINGS = {"belt_%s_%s" % (side, part) for side in "LR" for part in ("wing", "front", "keeper", "buckle")}


@pytest.mark.parametrize("name", BAGS)
def test_shipped_models_match_current_worn_assembly(name, monkeypatch):
    """The tracked strap paths, not the local body scan; the assembly less the belt wings, and no point left over."""
    monkeypatch.syspath_prepend(str(TOOLS / "talon_bag"))
    import assemble
    import layout
    assert layout.worn_file(name) == TOOLS / "assets/talon_poses" / (name + ".npz")
    parts = assemble.build(layout.worn(name), quiet=True)
    assert BELT_WINGS <= {part.name for part in parts}
    parts = [part for part in parts if part.name not in BELT_WINGS]
    _, lods = read(ADDON / (name + ".p3d"))
    visual = next(level for level in lods if abs(level["res"] - 1.0) < 1e-6)
    assert len(visual["pts"]) == sum(len({v for f in part.faces for v in f}) for part in parts)
    assert [len(f[0]) for f in visual["faces"]] == [len(f) for part in parts for f in part.faces]
    for level in lods:
        if level["faces"]:
            assert len(level["pts"]) == len({v[0] for f in level["faces"] for v in f[0]}), level["res"]


def fix_file(path, lods, mlod):
    mlod.write(path, 257, lods, b"")
    return path


def small_level(mlod):
    """Two loose squares and one triangle: a belt wing (x 0.4 to 0.6), a piece of the bag, and a piece that is
    neither long nor low enough; with a selection, a UV set and sharp edges."""
    L = mlod.Lod()
    L.sig, L.maj, L.mi, L.flags, L.res = b"P3DM", 28, 256, 0, 1.0
    square = [(0.0, 0.0), (0.0, 0.1), (0.1, 0.1), (0.1, 0.0)]
    L.points = [[0.4 + 2 * a, b, 0.0, 0] for a, b in square] + [[a, b, 0.2, 0] for a, b in square]
    L.points += [[0.35, 0.0, 0.0, 0], [0.45, 0.0, 0.0, 0], [0.35, 0.1, 0.0, 0]]
    L.normals = [[0.0, 0.0, 1.0], [0.0, 1.0, 0.0], [1.0, 0.0, 0.0]]
    L.faces = [[4, [[i, 0, 0.1 * i, 0.0] for i in range(4)], 0, "a", "m"],
               [4, [[i, 1, 0.1 * i, 0.5] for i in range(4, 8)], 0, "b", "m"],
               [3, [[i, 2, 0.1 * i, 0.9] for i in range(8, 11)] + [[0, 0, 0.0, 0.0]], 0, "c", "m"]]
    uv = [c for f in L.faces for v in f[1][:f[0]] for c in v[2:]]
    L.tags = [[1, "part", bytes([1] * 4 + [2] * 4 + [3] * 3) + bytes([1, 2, 3])],
              [1, "#SharpEdges#", struct.pack("<8I", 0, 1, 3, 4, 5, 6, 9, 10)],
              [1, "#UVSet#", struct.pack("<I%df" % len(uv), 0, *uv)], [1, "#EndOfFile#", b""]]
    memory = mlod.Lod()
    memory.sig, memory.maj, memory.mi, memory.flags, memory.res = b"P3DM", 28, 256, 0, 1e15
    memory.points, memory.normals, memory.faces = [[0.1, 0.0, 0.0, 0], [0.7, 0.0, 0.0, 0]], [], []
    memory.tags = [[1, "center", b"\x01\x00"], [1, "top", b"\x00\x01"], [1, "#EndOfFile#", b""]]
    return [L, memory]


def test_the_bag_fix_renumbers_all_it_keeps_and_leaves_the_memory_level(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS / "talon_bag"))
    import fixbag
    import mlod
    src = fix_file(tmp_path / "in.p3d", small_level(mlod), mlod)
    fixbag.main(src, tmp_path / "out.p3d", False)
    was, (L, memory) = small_level(mlod)[0], mlod.read(tmp_path / "out.p3d")[1]
    assert [f[3] for f in L.faces] == ["b", "c"] and len(L.points) == 7 and len(L.normals) == 2
    for f, g in zip(L.faces, was.faces[1:]):
        assert np.allclose([L.points[v[0]] for v in f[1][:f[0]]], [was.points[v[0]] for v in g[1][:g[0]]])
        assert [L.normals[v[1]] for v in f[1][:f[0]]] == [was.normals[v[1]] for v in g[1][:g[0]]]
    tags = {name: data for _, name, data in L.tags}
    assert tags["part"] == bytes([2] * 4 + [3] * 3) + bytes([2, 3])
    assert struct.unpack("<4I", tags["#SharpEdges#"]) == (1, 2, 5, 6)          # the pairs with a point gone are gone
    assert np.allclose(np.frombuffer(tags["#UVSet#"][4:], "<f4").reshape(-1, 2),
                       [v[2:] for f in L.faces for v in f[1][:f[0]]])
    assert len(memory.points) == 2 and [t[1] for t in memory.tags] == ["center", "top", "#EndOfFile#"]


def test_the_bag_is_not_straightened_twice(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS / "talon_bag"))
    import fixbag
    import mlod
    src = fix_file(tmp_path / "in.p3d", small_level(mlod), mlod)
    fixbag.main(src, tmp_path / "once.p3d", True)
    with pytest.raises(SystemExit, match="fixed already"):
        fixbag.main(tmp_path / "once.p3d", tmp_path / "twice.p3d", True)
    assert not (tmp_path / "twice.p3d").exists()
    fixbag.main(tmp_path / "once.p3d", tmp_path / "again.p3d", False)            # the clean-up alone changes nothing more
    assert (tmp_path / "again.p3d").read_bytes() == (tmp_path / "once.p3d").read_bytes()
    build = (TOOLS / "talon_bag/build_v10.py").read_text(encoding="utf-8")
    assert build.index("B.write(path,") < build.index('fixbag.main(path, path, name == "talon_carry_bag")')


def test_talon_cloth_pulls_and_seams(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS / "talon_bag"))
    import cloth_finish as cloth

    # Side seams, the lower rim and the portion beneath the packed litter
    # stay put. The front and sides have opposing gathers under the tape.
    seam = np.array([[100., 0., 110.], [-100., 0., 83.], [0., 200., -28.]])
    np.testing.assert_allclose(cloth.pocket(seam), 0., atol=.001)
    front = np.array([(x, 205., z) for x in range(-75, 76, 3) for z in range(-10, 161, 3)])
    side = np.array([(104., y, z) for y in range(45, 161, 3) for z in range(5, 170, 4)])
    for points, axis in ((front, 1), (side, 0)):
        shift = cloth.pocket(points)
        assert shift[:, axis].min() < -2 and shift[:, axis].max() > 2
        assert np.linalg.norm(shift, axis=1).max() < 9
    edge = np.array([(x, 201., 437.) for x in range(-60,61)])
    assert 4 < np.ptp(cloth.mesh_wrap(edge)[:, 2]) < 13


def test_talon_cloth_preserves_hardware(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS / "talon_bag"))
    import cloth_finish as cloth

    positions = np.array([[.0,.204,.097],[.043,.186,.410],[.009,.179,.420]])
    normals = np.tile([0.,1.,0.], (3,1))
    data = dict(verts=positions.copy(), corner_normal=normals.copy(),
                corner_vert=np.arange(3), face_piece=np.arange(3), face_count=np.ones(3,int),
                piece_names=np.array(["pocket_body","litter_pack","litter_caps"]))
    cloth.fit(data)
    np.testing.assert_array_equal(data["verts"][-1], positions[-1])
    np.testing.assert_array_equal(data["corner_normal"][-1], normals[-1])
    np.testing.assert_allclose(np.linalg.norm(data["corner_normal"],axis=1),1.)
    assert np.all(np.linalg.norm(data["corner_normal"][:2]-normals[:2],axis=1)>.001)
