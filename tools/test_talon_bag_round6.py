"""Round 6 of the Talon II carry bag (2026-12-06): what the models and pictures must keep.

  python -m pytest tools/test_talon_bag_round6.py -q
"""
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from build_talon_knuckles import read, selection  # noqa: E402

ADDON = TOOLS.parent / "addons/acme_talon"
BAGS = ("talon_carry_bag", "talon_carry_bag_pack")


def level(lods, res):
    return next(L for L in lods if abs(L["res"] - res) < res * 1e-6)


def open_edges(L):
    edges = {}
    for vs, _, _, _ in L["faces"]:
        ids = [v[0] for v in vs]
        for i in range(len(ids)):
            e = (ids[i], ids[(i + 1) % len(ids)])
            edges[e] = edges.get(e, 0) + 1
    return sum(1 for e, k in edges.items() if k != 1 or edges.get((e[1], e[0]), 0) != 1)


def volume(L):
    P = np.array([p[:3] for p in L["pts"]])
    v = 0.0
    for vs, _, _, _ in L["faces"]:
        ids = [x[0] for x in vs]
        for j in range(1, len(ids) - 1):
            v += np.dot(P[ids[0]], np.cross(P[ids[j]], P[ids[j + 1]])) / 6
    return v


@pytest.mark.parametrize("name", BAGS)
def test_shadow_volume_is_one_closed_sharp_triangulated_solid(name):
    _, lods = read(ADDON / (name + ".p3d"))
    sv = level(lods, 1e4)
    assert all(len(vs) == 3 for vs, _, _, _ in sv["faces"])
    assert open_edges(sv) == 0
    assert volume(sv) < 0                     # the file's winding: faces out (as the Talon's own shadow box)
    sharp = next(blob for act, nm, blob in sv["tags"] if nm == "#SharpEdges#")
    assert len(sharp) // 8 == len(sv["faces"]) * 3 // 2   # every edge sharp


@pytest.mark.parametrize("name", BAGS)
def test_geometry_blocks_closed_and_outward(name):
    _, lods = read(ADDON / (name + ".p3d"))
    for res in (1e13, 6e15, 7e15):
        g = level(lods, res)
        assert open_edges(g) == 0 and volume(g) < 0
        c1 = {i for i, x in enumerate(selection(g, "Component01")[0]) if x}
        c2 = {i for i, x in enumerate(selection(g, "Component02")[0]) if x}
        assert len(c1) == 24 and len(c2) == 8 and not c1 & c2
        # v6b: each hanging belt half's free end is a slim box of its own
        c3 = {i for i, x in enumerate(selection(g, "Component03")[0]) if x}
        c4 = {i for i, x in enumerate(selection(g, "Component04")[0]) if x}
        assert len(c3) == 8 and len(c4) == 8 and not (c3 | c4) & (c1 | c2) and not c3 & c4


@pytest.mark.parametrize("name", BAGS)
def test_bag_has_an_inside_floor_facing_up(name):
    import build_talon_carry_bag as B
    B.use_variant(name)
    bag = B.Bag()
    m = B.PModel(B.MATS)
    B.bag_body(m, bag)
    lv = m.level(1)
    P = np.array(lv["points"])
    up = 0
    for corners, _, _ in lv["faces"]:
        q = P[[c[0] for c in corners]]
        if np.allclose(q[:, 0], B.FLOOR, atol=1e-6):
            n = np.cross(q[1] - q[0], q[2] - q[0])
            up += 1 if n[0] > 0 else 0          # file winding: cross points into the surface, so +x = shows upward
    assert up >= 20


def test_waist_belt_has_one_male_and_one_female_end():
    import build_talon_carry_bag as B
    halves = B.buckle_halves()
    assert halves["male"] and halves["female"]
    assert len(halves["male"]) + len(halves["female"]) == len(B.buckle_mesh()[2])


def test_handle_buttons_face_inboard():
    for name, res_list in (("talon_open", (1, 2, 3, 4)), ("talon_folded", (1, 2, 3))):
        _, lods = read(ADDON / (name + ".p3d"))
        for res in res_list:
            L = level(lods, res)
            P = np.array([p[:3] for p in L["pts"]])
            if name == "talon_open":
                for bone, side in (("bfl", -1), ("bfr", 1), ("bhl", -1), ("bhr", 1)):
                    f = [i for i, x in enumerate(selection(L, bone)[1]) if x]
                    pts = P[[v[0] for i in f for v in L["faces"][i][0]]]
                    # off the pole's middle line toward the litter's middle, not up
                    assert np.all(-side * (pts[:, 0] - side * 0.2473) > 0.017), (name, res, bone)
                    assert np.all(np.abs(pts[:, 1] - 0.1226) < 0.012), (name, res, bone)
    _, lods = read(ADDON / "talon_open.p3d")
    mem = next(L for L in lods if L["res"] > 9e14 and selection(L, "ax_bfl_in"))
    sel = selection(mem, "ax_bfl_in")[0]
    pts = [mem["pts"][i][:3] for i, x in enumerate(sel) if x]
    assert pts[0][0] > pts[1][0] and abs(pts[0][1] - pts[1][1]) < 1e-6      # pressed outward, into the pole


def test_mesh_material_has_its_macro_map():
    rv = (ADDON / "data/talon_mesh.rvmat").read_text(encoding="utf-8")
    assert "talon_mesh_mc.paa" in rv
    assert (ADDON / "data/talon_mesh_mc.paa").stat().st_size > 1000


@pytest.mark.parametrize("name", BAGS)
def test_waist_belt_halves_dangle(name):
    """v6b (mavis: "should just dangle"): each half hangs down beside the bag, its end 15-25 cm below the pad,
    never more than a few centimetres out from the bag's side."""
    import build_talon_carry_bag as B
    B.use_variant(name)
    bag = B.Bag()
    for side, half, pad, outs, web, wouts, d_end in B.belt_lines(bag):
        # v7: the bag hangs turned (SLOUCH_ROLL) and the free webbing hangs plumb, so in the bag's own axes it moves
        # off the low side; the pad on the side stays close (test_talon_bag_round7 checks the webbing is plumb)
        P = np.array([p for p in pad if p[0] <= B.BOTTOM])
        assert np.max(np.abs(P[:, 2] - bag.zc) - bag.b) < 0.035          # close to the side
        drop = web[-1][0] - pad[-1][0]
        assert 0.15 <= drop <= 0.25
        assert (B.bag_rotation() @ d_end)[0] > 0.95                      # hanging down at its end (v7: in his frame)
        assert pad[-1][0] > B.BOTTOM                                     # the pad reaches just below the bottom
