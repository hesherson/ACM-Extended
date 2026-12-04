"""B417: the wheeled litter carrier and its case, remodelled from the user's photographs and the published figures
(2026-12-04: "either remodel, or heavily overhaul the textures, look and function of the wheeled carrier. the crate
also needs some serious work too ... looking at all of the real dimensions and spec sheets").

The models are written by tools/build_wheeled_carrier.py; this pins their measures to the specification sheet, and
the names the game drives them by (model.cfg, WheelCarrier.hpp, fn_carrierCommand.sqf) to what the builder makes.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_wheeled_carrier as W                    # noqa: E402
from build_pocket_bvm import PModel                  # noqa: E402

INCH = 0.0254
CARRIER = ROOT / "addons/acme_talon/carrier"
SKED = ROOT / "addons/acme_sked_ace"


def file_points(m, ids=None):
    pts = np.array(m.pts)[:, [0, 2, 1]]              # kept as (x, z, y): to file axes x right, y up, z forward
    return pts if ids is None else pts[sorted(ids)]


@pytest.fixture(scope="module")
def carrier():
    m = PModel()
    W.frame(m, False)
    return m


@pytest.fixture(scope="module")
def case():
    m = PModel()
    W.carrying_case(m, False)
    return m


def spread(m):
    return file_points(m, set(range(len(m.pts))) - set(m.weights["folded_frame"]))


def test_deployed_size_is_the_published_one(carrier):
    p = spread(carrier)
    size = p.max(0) - p.min(0)
    assert abs(size[2] - 56.29 * INCH) < 0.004, size            # length
    assert abs(size[0] - 27.5 * INCH) < 0.004, size             # width over the axles' ends
    assert abs(size[1] - 36.2 * INCH) < 0.012, size             # height to the clamps' tops
    assert abs(p[:, 1].min()) < 0.002                           # it stands on the ground


def test_wheels_are_twenty_inch_and_stand_on_the_ground(carrier):
    for k, s in (("l", -1), ("r", 1)):
        p = file_points(carrier, carrier.weights["wheel_" + k])
        assert abs((p[:, 1].max() - p[:, 1].min()) - 20 * INCH) < 0.004
        assert abs(p[:, 1].min()) < 0.002
        assert abs(p[:, 0].mean() - s * W.WHEEL_X) < 0.004
        assert abs((p[:, 2].max() + p[:, 2].min()) / 2 - W.AXLE_Z) < 0.002


def test_wheels_stand_outside_the_posts_and_clear_them(carrier):
    inner_wall = W.WHEEL_X - W.TYRE_HALF
    assert inner_wall - (W.RAIL + W.POST) > 0.005


def test_folded_frame_is_as_long_as_the_folded_figure(carrier):
    p = file_points(carrier, carrier.weights["folded_frame"])
    assert abs(p[:, 1].max() - 42.1 * INCH) < 0.004
    # (the published 9.84 in is with the wheels on; the frame alone is a flat bundle)
    assert p[:, 2].max() - p[:, 2].min() < 9.84 * INCH


def test_folded_front_posts_carry_the_axles_where_the_wheels_are(carrier):
    """The wheels are fitted to the folded frame (fn_carrierCommand: wheelLOut and wheelROut come before spreadFrame),
    so the folded frame's axles must be where the wheels' selection stands."""
    p = file_points(carrier, carrier.weights["folded_frame"])
    near = p[(abs(p[:, 1] - W.WHEEL_R) < 0.012) & (abs(p[:, 2] - W.AXLE_Z) < 0.012) & (abs(p[:, 0]) > W.RAIL + W.POST)]
    assert len(near) >= 8 and near[:, 0].min() < 0 < near[:, 0].max()


def test_clamps_hold_the_talon_poles(carrier):
    """The dock command attaches the litter at rail_seat; its poles lie at +/-RAIL."""
    assert abs(W.RAIL - 0.24725) < 1e-6 and abs(W.SEAT_Y - 0.894) < 1e-6
    for name in ("jaw_lf", "jaw_lb", "jaw_rf", "jaw_rb"):
        p = file_points(carrier, carrier.weights[name])
        sign = -1 if name[4] == "l" else 1
        assert p[:, 0].min() < sign * W.RAIL < p[:, 0].max()                # the bail goes over the pole
        assert p[:, 1].max() > W.SEAT_Y + 0.0185                           # and over its top


def test_every_name_the_model_config_drives_is_made(carrier, case):
    cfg = (CARRIER / "model.cfg").read_text(encoding="utf-8")
    bones = re.findall(r'skeletonBones\[\]=\{([^}]*)\}', cfg)
    carrier_bones = {b for b in re.findall(r'"([^"]*)"', bones[0]) if b}
    case_bones = {b for b in re.findall(r'"([^"]*)"', bones[1]) if b}
    assert carrier_bones <= set(carrier.weights), carrier_bones - set(carrier.weights)
    assert case_bones <= set(case.weights), case_bones - set(case.weights)
    for name in carrier_bones | case_bones:
        assert len((carrier if name in carrier_bones else case).weights[name]) > 8, name


def test_no_point_belongs_to_two_bones(carrier, case):
    for m in (carrier, case):
        seen = {}
        for name, w in m.weights.items():
            for i in w:
                assert i not in seen, (name, seen[i])
                seen[i] = name


def test_memory_points_the_game_uses():
    src = (ROOT / "tools/build_wheeled_carrier.py").read_text(encoding="utf-8")
    for name in ("chest_actions", "frame_point", "rail_seat", "handle_actions", "wheel_l_point", "wheel_r_point", "hinge0", "hinge1"):
        assert '"%s"' % name in src, name
    hpp = (SKED / "WheelCarrier.hpp").read_text(encoding="utf-8")
    used = set(re.findall(r'selection = "(\w+)";', hpp))
    assert used == {"rail_seat", "handle_actions", "chest_actions", "frame_point", "wheel_l_point", "wheel_r_point"}, used
    # pushing and parking are done at the handles, not in the middle of the frame
    for action in ("cartPush", "cartPark"):
        block = hpp[hpp.index("class " + action):]
        assert 'selection = "handle_actions";' in block[:block.index("};")]


def test_case_is_the_published_size_and_holds_the_carrier(case):
    shell = file_points(case)
    lid = set(case.weights["lid"])
    base = file_points(case, set(range(len(case.pts))) - lid - set(case.weights["packed_frame"]) - set(case.weights["packed_l"]) - set(case.weights["packed_r"]))
    assert abs(W.CASE_L - 48 * INCH) < 1e-6 and abs(W.CASE_W - 29.5 * INCH) < 1e-6 and abs(W.CASE_H - 12.5 * INCH) < 1e-6
    assert shell[:, 1].max() - shell[:, 1].min() < W.CASE_H + 0.012          # (the lid's stacking lugs stand over it)
    assert abs(base[:, 1].min()) < 0.002
    inside_x, inside_z = W.CASE_L / 2 - W.WALL, W.CASE_W / 2 - W.WALL
    for name in ("packed_frame", "packed_l", "packed_r"):
        p = file_points(case, case.weights[name])
        assert abs(p[:, 0]).max() < inside_x and abs(p[:, 2]).max() < inside_z, name
        assert p[:, 1].min() > 0.012 and p[:, 1].max() < W.CASE_H - 0.02, name


def test_packed_wheels_lie_side_by_side_on_the_frame(case):
    frame = file_points(case, case.weights["packed_frame"])
    left, right = (file_points(case, case.weights[k]) for k in ("packed_l", "packed_r"))
    assert left[:, 0].max() < right[:, 0].min()
    for w in (left, right):
        assert w[:, 1].max() - w[:, 1].min() < 0.09                       # flat
        assert w[:, 1].min() >= np.percentile(frame[:, 1], 90) - 0.02       # on the frame, not through it


def test_carrier_rolls_every_frame_and_no_faster_than_a_run():
    roll = (SKED / "functions/fn_carrierRoll.sqf").read_text(encoding="utf-8")
    assert "min (4.5 * _dt)" in roll and "min .18" not in roll
    assert re.search(r'\},0,\[_cart,_actor,_cart animationSourcePhase "travel",diag_tickTime\]\] call CBA_fnc_addPerFrameHandler', roll)
    # a wheel turn for each circumference rolled
    assert "/ 1.596)" in roll and abs(2 * np.pi * W.WHEEL_R - 1.596) < 0.001


def test_pictures_are_the_carriers_own():
    for name in ("wlc_co.paa", "wlc_nohq.paa", "wlc_smdi.paa", "wlc.rvmat", "wlc_case_co.paa", "wlc_case_nohq.paa", "wlc_case_smdi.paa", "wlc_case.rvmat"):
        assert (CARRIER / "data" / name).stat().st_size > 500, name
    for model in ("wheel_carrier.p3d", "wheel_case.p3d"):
        data = (CARRIER / model).read_bytes()
        assert b"acme_talon\\carrier\\data\\wlc" in data and b"talon_hw_co" not in data, model


def test_case_shell_is_smooth_charcoal_plastic():
    """2026-12-04, the user on the case's paint, three times: "the splotchy exterior texture"; "more subtle and look
    more worn into the crate instead of like chipped paint ... made from plastic"; "still looks way too splotchy,
    noisey and bad overall. you need to make more photorealistic and closer to the reference". The shell is one even
    charcoal with soft shade and soft rubbing: no grain, no blotches, nothing pale."""
    sys.path.insert(0, str(ROOT / "tools"))
    import wheeled_carrier_textures as P
    maps = P.case_maps()
    colour = np.asarray(maps["co"], float) / 255
    grey = colour.mean(-1)
    # the base is a colour the 5:6:5 picture format holds exactly (between two steps a dark colour blotches)
    assert np.allclose(P.CASE_BASE * (31, 63, 31), np.round(P.CASE_BASE * (31, 63, 31)), atol=1e-9)
    assert 0.10 < np.median(grey) < 0.15                              # charcoal, not jet
    assert np.percentile(grey, 99.9) < 0.20 and np.percentile(grey, 0.1) > 0.07     # nothing pale, nothing punched dark
    # no grain: a flat panel of the lid between two channels, and a flat piece of wall, are even to about a step
    span = P.ATLAS / P.CASE["span"]
    px = lambda x: int((0.01 + (x + P.CASE["L"] / 2) / P.CASE["span"]) * P.ATLAS)                    # noqa: E731
    pz = lambda z: int((0.01 + (z + P.CASE["W"] / 2) / P.CASE["span"]) * P.ATLAS)                    # noqa: E731
    panel = grey[pz(-0.20):pz(0.20), px(0.235):px(0.285)]
    assert panel.std() * 255 < 2.2, panel.std() * 255
    assert span > 1500                                                # (so that the numbers above are in texels)
    # no orange peel in the surface either: the height map has only slow waviness and hairlines
    body = (ROOT / "tools/wheeled_carrier_textures.py").read_text(encoding="utf-8")
    body = body[body.index("def case_maps("):body.index("LOOKS = {")]
    assert "hgt = 0.020 * band(rng, shp, 200, 900) - 0.10 * lone" in body
    normal = np.asarray(maps["nohq"], float)[pz(-0.20):pz(0.20), px(0.235):px(0.285), :2]
    assert np.abs(normal - 127.5).max() < 12
    # and the material is the chests' case.rvmat
    mat = (ROOT / "addons/acm_extended/data/medical_chest/hardigg/case.rvmat").read_text(encoding="utf-8")
    assert "specular[] = {0.28, 0.28, 0.28, 1};" in mat and "specularPower = 34;" in mat
    ours = (CARRIER / "data/wlc_case.rvmat").read_text(encoding="utf-8")
    assert "specular[] = {0.28, 0.28, 0.28, 1};" in ours and "specularPower = 34;" in ours and "fresnel(1.38,0.4)" in ours


def test_case_wears_the_chests_own_handles_and_latches(case):
    """2026-12-04: "this hardigg case should share the same characteristics of the existing hardiggs we have, mostlly
    the handles". They are the chests' parts (build_hardigg_fittings.handle_parts and latch_parts) on the chests'
    fittings picture, the handles in pockets moulded into the walls."""
    src = (ROOT / "tools/build_wheeled_carrier.py").read_text(encoding="utf-8")
    assert "F.handle_parts(K, level, floor)" in src and "F.latch_parts(K, level)" in src
    assert "def handle(m, c, across, out, detail):" not in src and "def latch(m, x, detail):" not in src
    data = (CARRIER / "wheel_case.p3d").read_bytes()
    assert b"acm_extended\\data\\medical_chest\\hardigg\\fittings_co.paa".replace(b"\\\\", b"\\") in data
    assert b"fittings.rvmat" in data
    faces = [f for f in case.faces if "fittings_co" in (f[1] if isinstance(f[1], str) else f[1].decode())]
    assert len(faces) > 150
    pts = np.array(case.pts)[:, [0, 2, 1]]
    ids = sorted({i for f in faces for i in f[0]})
    fit = pts[ids]
    hx, hz = W.CASE_L / 2, W.CASE_W / 2
    # two handles in the front wall and one in each end, each sunk in its pocket: nothing of it stands out of the wall
    for (at, n) in W.handle_spots():
        at, n = np.asarray(at, float), np.asarray(n, float)
        near = fit[np.linalg.norm((fit - at) * (1 - np.abs(n)), axis=1) < 0.09]
        near = near[np.abs((near - at) @ n) < 0.05]
        assert len(near) > 40, at
        assert ((near - at) @ n).max() < 0.0005, ((near - at) @ n).max()
        assert ((near - at) @ n).min() > -W.POCKET_DEPTH - 0.002
    # the three latches sit over the seam, and their moving parts are the selections the game turns
    for i, x in enumerate(W.LATCH_X):
        sel = pts[sorted(case.weights["latch_%d" % (i + 1)])]
        assert abs(sel[:, 0].mean() - x) < 0.01 and sel[:, 1].max() <= W.PART_Y + 0.02 and sel[:, 2].max() < -hz
    assert abs(fit[:, 0]).max() <= hx + 0.001
