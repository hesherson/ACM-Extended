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
    # (the chests' own handles and latches come from their source package, which is not in the repository)
    if not W.HARDIGG_SOURCE:
        pytest.skip("ACME_HARDIGG_SOURCE is not set: the unpacked acme_medchest_b2.zip is needed")
    m = PModel()
    W.carrying_case(m, False)
    return m


def spread(m):
    return file_points(m, set(range(len(m.pts))) - set(m.weights["folded_frame"]))


def test_deployed_size_is_the_published_one(carrier):
    p = spread(carrier)
    size = p.max(0) - p.min(0)
    assert 0.006 < size[2] - 56.29 * INCH < 0.008, size         # length, and the grip end plugs stand 7 mm proud
    low = p[p[:, 1] < 0.6]                                      # (the pulled-out handles, higher up, reach past the wheels)
    assert abs(low[:, 0].max() - low[:, 0].min() - 27.5 * INCH) < 0.004, size     # width over the axles' ends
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
    # a memory point is named by an action's selection, by an action's position script, or by the drag's acmeDragPoint
    used = set(re.findall(r'selection = "(\w+)";', hpp))
    used |= set(re.findall(r"selectionPosition \['(\w+)','Memory'\]", hpp))
    used |= set(re.findall(r'acmeDragPoint = "(\w+)";', hpp))
    assert used == {"rail_seat", "handle_actions", "chest_actions", "frame_point", "wheel_l_point", "wheel_r_point"}, used
    # the drag takes the carrier by its handles
    assert 'acmeDragPoint = "handle_actions";' in hpp
    # pushing and parking are offered at the handles, not in the middle of the frame (B422: "move the ace options
    # for the carrier handles closer to the actual handles", 2026-12-07: a fixed spot just over the bar ends)
    # (B425: one node there, "Wheeled carrier", with wheel, mount and park inside it as a list)
    for action in ("cartHandles",):
        block = hpp[hpp.index("class " + action):]
        block = block[:block.index("};")]
        found = re.search(r'position = "\[([-\d.]+),([-\d.]+),([-\d.]+)\]";', block)
        assert found, action
        x, fwd, up = (float(v) for v in found.groups())
        assert x == 0, action
        # B423: exactly between the two grips, at grip height ("right between the handles", 2026-12-08)
        mid = grip_middle()
        assert abs(fwd - mid[2]) <= 0.005 and abs(up - mid[1]) <= 0.005, (action, fwd, up, mid)


def grip_middle():
    """The middle of a handle's grip: the outer 12 cm of its tube (build_wheeled_carrier.side_frame), in the
    generator's axes (x, up, along). Both handles are the same either side, so the point between them is x 0."""
    h0 = np.array([W.RAIL, W.HANDLE_Y, W.REAR_Z])
    h1 = np.array([W.RAIL + 0.045, W.HANDLE_Y + 0.030, W.HANDLE_Z])
    grip = h1 - (h1 - h0) / np.linalg.norm(h1 - h0) * 0.06
    return np.array([0.0, grip[1], grip[2]])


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
    """B421: the carrier is wheeled by the ACME drag (fn_carrierCommand cartPull sends dragLocal), which moves it every
    frame; fn_carrierRoll only turns the wheels, on the wheeling client, from the way it rolled."""
    command = (SKED / "functions/fn_carrierCommand.sqf").read_text(encoding="utf-8")
    push = command[command.index('case "cartPull"'):]
    push = push[:push.index("\n    case ")]
    assert '[_actor,"dragLocal",[_actor,_target]] call acme_sked_fnc_sendLocal;' in push
    drag = (SKED / "functions/fn_dragLocal.sqf").read_text(encoding="utf-8")
    assert "[_body] call acme_sked_fnc_carrierRoll;" in drag
    hpp = (SKED / "WheelCarrier.hpp").read_text(encoding="utf-8")
    lift = re.search(r"acmeDragLift = ([\d.]+);", hpp)
    assert lift and 0.1 < float(lift.group(1)) < 0.4, lift
    roll = (SKED / "functions/fn_carrierRoll.sqf").read_text(encoding="utf-8")
    # the carrier is no longer moved here (no per-frame handler, no setPosWorld): only its wheels' phase is set
    assert "CBA_fnc_addPerFrameHandler" not in roll and "setPosWorld" not in roll
    assert "getPosWorldVisual _cart" in roll and "diag_tickTime" in roll
    # a wheel turn for each circumference rolled, counted the other way to the carrier's +Y (B421 video, 2026-12-07)
    assert "{-((_move vectorDotProduct _forward) / 1.596)}" in roll and abs(2 * np.pi * W.WHEEL_R - 1.596) < 0.001
    # sent at most five times a second, at a speed that reaches the goal in that fifth of a second, capped
    assert "_sendAt = diag_tickTime + 0.2;" in roll
    # stopped: no look-ahead, and sent at once, so the wheels do not run on past the stop and back (B421 v2 video)
    assert "if (abs _speed < 0.05) then {if (abs _rate > 0.05) then {_sendAt = 0}; _rate = 0; _ahead = 0; _since = -1};" in roll
    # slowing fast: no look-ahead, sent at once
    assert "if (abs _speed < 0.5 * abs _rate) then {_ahead = 0; _sendAt = 0};" in roll
    assert "private _goal = _turns + _rate * _ahead;" in roll
    # the handles are drawn up to the walker's fist: the reach is fn_dragLocal's floor
    assert re.search(r"acmeDragReach = 0\.2;", hpp)
    # and raised to it: the bar under the one-hand fist (B421 v3: 0.22 left it 3-4 cm under)
    assert re.search(r"acmeDragLift = 0\.26;", hpp)
    # starting: sent at once rather than after the timer
    assert "if (abs _rate < 0.05 && {abs _speed >= 0.05}) then {" in roll
    assert "_rate = _speed; _sendAt = 0; _since = diag_tickTime;" in roll
    # (and the smoothing is skipped that frame: it is in the else)
    assert re.search(r"\} else \{\n(?:[^\n]*\n){3}    _rate = _rate \+ \(_speed - _rate\) \* \(\(_dt \* 6\) min 1\);\n\};", roll)
    # every frame for the first 0.3 s of a roll
    assert "if (_since >= 0 && {diag_tickTime - _since < 0.3}) then {_sendAt = 0};" in roll
    assert '"_sendAt", ["_since", -1]]' in roll and "[_at, _turns, _rate, diag_tickTime, _sendAt, _since]" in roll
    assert '_cart animateSource ["travel", _goal, ((abs (_goal - _shown)) / 0.2) max 0.05 min 8];' in roll
    assert re.search(r'class travel \{source="user"; animPeriod=1; initPhase=0;\};', hpp)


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


def test_b423_carrier_pivots_on_its_wheels_when_pulled():
    """B423: pulled, the handles stay at his hand and the carrier swings about its wheel axle ("allow the wheels to be
    the pivot point", 2026-12-08). B422's rigid turn with his heading (acmePushTurn, acme_cartPushDir) is gone, and
    since B425 so is the push (acmePushReach)."""
    hpp = (SKED / "WheelCarrier.hpp").read_text(encoding="utf-8")
    drag = (SKED / "functions/fn_dragLocal.sqf").read_text(encoding="utf-8")
    command = (SKED / "functions/fn_carrierCommand.sqf").read_text(encoding="utf-8")
    for old in ("acmePushTurn", "acme_cartPushDir", "acmePushReach", "acme_cartPushCfg"):
        assert old not in hpp and old not in drag and old not in command, old
    # the hold (B426: the pivot hold, fn_carrierHold.sqf, test_b426_pivot_hold.py), set for a wheeled carrier
    assert '_unit setVariable ["acme_pivotHold", nil];' in drag
    assert re.search(r"acmeGripLean = 0\.164;", hpp)
    frame = drag[drag.index("private _pfh = [{"):]
    assert 'private _pivotHold = _unit getVariable ["acme_pivotHold", []];' in frame
    # it is steered from a point behind him: its heading is the line from its axle to that point
    assert "private _ux = _vx - (_rearAt select 0);" in frame
    # the carrier's whole length is the axle: it pivots on its wheels, not on a short sled behind the handles
    assert 'if (_body isKindOf "ACME_WheeledLitterCarrier" || {_pivots}) then {_axle = _length;};' in drag
    # he is put at the handles first, facing away from the wheels
    pull = command[command.index('case "cartPull"'):]
    pull = pull[:pull.index("\n    case ")]
    assert '([_target] call acme_sked_fnc_carrierHold) params ["", "", "_holdLean", "_standOff"];' in pull
    assert ('[_actor,"carrierGrip",[_actor,_target,_litter,true,_at,(getDir _target) + 180]] '
            'call acme_sked_fnc_sendLocal;') in pull
    assert pull.index('"carrierGrip"') < pull.index('"dragLocal"')


def test_b423_carrier_options_only_on_an_empty_carrier_and_at_the_grips():
    """B423 (2026-12-08): "the interaction should be right between the handles and the other should be raised above
    the casualty but not too high. the litter carrier options should only become available when the litter is off"."""
    hpp = (SKED / "WheelCarrier.hpp").read_text(encoding="utf-8")
    carrier = hpp[hpp.index("class ACME_WheeledLitterCarrier"):hpp.index("class ACME_WheeledLitterCarrier_Shown")]
    actions = carrier[carrier.index("class ACE_Actions"):]
    # every action of the carrier, and each one hidden while a litter is on it
    names = re.findall(r"class (\w+)(?:: \w+)? \{", actions)[1:]
    assert names == ["cartDock", "ACE_MainActions", "cartHandles", "cartPull", "cartMount", "cartPark"], names
    assert 'position = "[0,0,0.75]";' in actions                     # ACE's menu off the ground, under the rails
    for name in [n for n in names if n != "ACE_MainActions"]:
        block = actions[actions.index("class " + name):]
        block = block[:block.index("\n            };")]
        cond = re.search(r'condition = "(.*)";', block).group(1)
        # (cartDock's and cartMount's own rules, in fn_carrierCan / fn_carrierPair: only onto an empty carrier)
        assert "isNull (_target getVariable ['acme_cartLitter',objNull])" in cond or name in ("cartDock", "cartMount"), (name, cond)
    # (cartDock's own rule, in fn_carrierCan: only onto an empty carrier)
    can = (SKED / "functions/fn_carrierCan.sqf").read_text(encoding="utf-8")
    assert 'if (_action == "cartDock") exitWith {' in can and "isNull _litter && {!isNull _held}" in can
    # the carrier is never dragged or carried with ACE, and is loaded into vehicles only while empty
    assert "ace_dragging_canCarry = 0;" in carrier and "ace_dragging_canDrag = 0;" in carrier
    mount = (SKED / "functions/fn_carrierMount.sqf").read_text(encoding="utf-8")
    assert '_cart setVariable ["ace_cargo_canLoad",false,true];' in mount
    # folding it back into its case (the case's own steps) needs the carrier empty and parked
    assert "{isNull (_cart getVariable [\"acme_cartLitter\",objNull])};" in can
    for step in ("wheelLOut", "wheelROut", "spreadFrame", "foldFrame", "wheelRIn", "wheelLIn", "frameIn"):
        assert re.search(r'case "%s": \{_open && \{_stage == \d\} && \{_near\}\};' % step, can), step
    # the docked Talon's node (B425: at its own head handles, test_b425) offers park as well
    talon = (SKED / "Talon.hpp").read_text(encoding="utf-8")
    assert talon.count("class acme_talon_cartPark: acme_talon_cartPull {") == 2
    assert talon.count("typeOf _cart == 'ACME_WheeledLitterCarrier' && {(_cart getVariable ['acme_cartLitter',objNull]) isEqualTo _target}") == 2
    # the docked Talon's own menu floats 0.30 m over the casualty's torso, found by a ray down through his chest
    # (v1.4.1.2: over the litter's middle at that height, where "Release clamps and lift Talon" belongs, not over the chest)
    menu = (SKED / "functions/fn_menuPos.sqf").read_text(encoding="utf-8")
    # (B439: the Talon sits on the carrier's seat point: its carrier is found through it, fn_holder.sqf)
    assert 'typeOf ([_litter] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"' in menu
    assert "[_mid select 0, _mid select 1, (_chest select 2) + 0.42]" in menu


def test_b425_the_push_is_gone_and_the_pull_is_b423s():
    """B425 (2026-12-08): "there is no need for a push ahead mode for the litter carrier as the normal pull mode does
    what i want". B424's heavy push (acmePush*, acme_cartPushHeavy, acme_cart_coef) is gone; the pull is B423's
    (mavis: pulling "feels great")."""
    hpp = (SKED / "WheelCarrier.hpp").read_text(encoding="utf-8")
    talon = (SKED / "Talon.hpp").read_text(encoding="utf-8")
    drag = (SKED / "functions/fn_dragLocal.sqf").read_text(encoding="utf-8")
    stop = (SKED / "functions/fn_dragStop.sqf").read_text(encoding="utf-8")
    pace = (SKED / "functions/fn_paceApply.sqf").read_text(encoding="utf-8")
    command = (SKED / "functions/fn_carrierCommand.sqf").read_text(encoding="utf-8")
    can = (SKED / "functions/fn_carrierCan.sqf").read_text(encoding="utf-8")
    request = (SKED / "functions/fn_request.sqf").read_text(encoding="utf-8")
    for text in (hpp, talon, drag, stop, pace, command, can, request):
        text = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", text, flags=re.S))
        for old in ("cartPush", "acmePush", "acme_cartPushing", "acme_cartPushHeavy", "acme_cartPushState", "acme_cart_coef",
                    "Push (wheels ahead)", "Pull behind you"):
            assert old not in text, old
    # one way to wheel it, plainly named, on the empty carrier and in the docked Talon's node
    assert hpp.count('displayName = "Wheel carrier";') == 1 and talon.count('displayName = "Wheel carrier";') == 2
    # pulling: B424's (test_b426_pivot_hold.py: the same path with the stand-off off)
    assert 'private _pivotHold = _unit getVariable ["acme_pivotHold", []];' in drag
    assert "_rearAt set [0, (_towAt select 0) - _hx * _axle];" in drag
    # he may jog with it again (as before B424), and it may ride on him again once steady (it never did pushed)
    assert "if (_pickupTime >= 1) then {[_unit, \"acme_drag\"] call acme_sked_fnc_dragPace;};" in drag
    # (B433, _settling: only a SKED on its strap that is coming down off a step, never the carrier, whose _bend is -1:
    # test_b433_sked_steps.py)
    assert "private _steady = _reachTakenUp && {!_adjusting} && {!_settling} && {isNull _mate}" in drag
    assert "private _settling = false; if (_bend >= 0 && {_state select 3}) then {" in " ".join(drag.split())
    assert 'if (_lift <= 0 && {getNumber (configOf _body >> "acmeDragStrap") > 0}) then { (0 boundingBoxReal _body) params ["_low", "_high"]; _bend =' in " ".join(drag.split())
    assert "acmeDragStrap" not in hpp[hpp.index("class ACME_WheeledLitterCarrier"):hpp.index("class ACME_WheelCase")]
    assert '_unit setVariable ["acme_pivotHold", nil];' in stop
