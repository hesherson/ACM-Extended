"""B410 (2026-11-28): "the dragging we have is great except that the animation needs work because the arms kind of
just vibrate and flap around. also, when in an HPMK, there should be no animation, they should just always stay
wrapped up in the HPMK." The source and the drag RTM are read as text and data; how it plays was not run in game.

What it was (tools/build_drag_poses.py has the numbers): the casualty hangs on the drag's carrier, which hangs on the
rescuer, and a unit attached through two links plays its animations at twice their speed, so the one-second loop
ran at 1.9 Hz with an abs(sin) bounce at 3.8 Hz; the elbows opened and closed 29 degrees in it; and the drag
switchMoved between that loop and a held pose whenever the rescuer's speed crossed 0.4 m/s."""
import math
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_litter_poses as L  # noqa: E402
import build_drag_poses as D  # noqa: E402

FUN = ROOT / "addons/acme_sked_ace/functions"
IN_HPMK = '["wrapped", "exposed"]'
ARM = ("arm", "forearm", "hand", "handindex3", "handmiddle3", "handpinky3", "handthumb3")


def read(name):
    return (FUN / name).read_text(encoding="utf-8")


def per_frame(drag):
    start = drag.index("private _pfh = [{")
    return drag[start:drag.index("}, 0, [_unit, _target, _body", start)]


def sway_block(drag):
    pfh = re.sub(r"//[^\n]*", "", per_frame(drag))                # the code, not its notes
    block = pfh[pfh.index("if (_limp && {!((_body getVariable"):]
    return pfh, block[:block.index("    if (_state select 0 && {_rate > 300}) then {")]


def test_he_lies_still_at_the_start_and_sways_only_while_pulled_with_one_move_a_switch():
    drag = read("fn_dragLocal.sqf")
    start = drag[:drag.index("private _pfh = [{")]
    assert start.count('["ace_common_switchMove", [_body, "ACME_Drag_Rest"]] call CBA_fnc_globalEvent;') == 1
    assert "ace_common_fnc_doAnimation" not in start
    pfh, block = sway_block(drag)
    for word in ("playMove", "playAction", "switchAction", "Gesture", "setAnimSpeedCoef", "doAnimation"):
        assert word not in pfh, word
    # every move in the per-frame part is in the sway block, one global switchMove each
    still = pfh[pfh.index("private _still = {"):pfh.index("    if (_limp && {!((_body getVariable")]
    assert pfh.count("switchMove") == block.count("switchMove") + still.count("switchMove") == 3
    assert still.count('["ace_common_switchMove", [_body, "ACME_Drag_Rest"]] call CBA_fnc_globalEvent;') == 1
    assert '_unit setVariable ["acme_drag_sway", false];' in still
    hpmk = still.index('(_body getVariable ["ACME_hpmk_state", ""]) in ' + IN_HPMK)
    assert hpmk < still.index("ace_common_switchMove")
    assert block.count('["ace_common_switchMove", [_body, _to]] call CBA_fnc_globalEvent;') == 1
    assert block.count('["ace_common_switchMove", [_body, _want]] call CBA_fnc_globalEvent;') == 1
    # start: above 0.5 m/s for 0.3 s, while it rides; stop: below 0.15 m/s for 0.5 s, or it no longer rides
    assert "if (_speed > 0.5 && {_riding}) then {" in block
    assert "if (_speed < 0.15) then {" in block
    # (and not while a ride re-set of the carrier is still to come: each attachTo threw his animation ahead)
    assert "{_now - _fastSince > 0.3} && {(_state select 17) <= 0}) then {_to = \"ACME_Drag_Limp\";};" in block
    assert "if (_free && {_slowSince >= 0 && {_now - _slowSince > 0.5}}" in block
    # ... and only where the loop comes round to its first frame (the still pose), or when it is not playing;
    # moveTime counts seconds of the animation, so the window is a share of the loop's length from the config
    assert "private _phase = moveTime _body;" in block
    assert '&& {_anim != "acme_drag_limp" || {_phase >= 0.97 * (_unit getVariable ["acme_drag_loop", 3.2])} || {_phase < _last}}) then {_to = "ACME_Drag_Rest";};' in block
    assert '_unit setVariable ["acme_drag_loop", abs getNumber (configFile >> "CfgMovesMaleSdr" >> "States" >> "ACME_Drag_Limp" >> "speed")];' in drag
    assert "3.2])" in block and D.LOOP_SECONDS == 3.2                # the fallback is the builder's length
    # at most one change a second; the repair once a second, after two wrong looks, at most every 4 s
    assert 'private _free = _now > (_unit getVariable ["acme_drag_swayAt", -100]) + 1;' in block
    assert block.count("_free && {") == 2
    assert "_state set [12, _now + 1];" in block
    assert '_miss >= 2 && {_now > (_unit getVariable ["acme_drag_poseAt", -100]) + 4}' in block
    assert "_speed > 0.4);" not in pfh                            # the old toggle at 0.4 m/s is gone


def test_no_attach_of_the_carrier_or_the_casualty_can_run_while_he_sways():
    """Game log 2026-11-28: every attachTo of the carrier, with the casualty on it, threw his animation about a
    second ahead (26 mm in one frame). Each one is right after the still pose is put on him (call _still)."""
    drag = read("fn_dragLocal.sqf")
    pfh = re.sub(r"//[^\n]*", "", per_frame(drag))
    lines = [line.strip() for line in pfh.splitlines() if line.strip()]
    attaches = [i for i, line in enumerate(lines) if " attachTo " in line]
    carrier = [i for i in attaches if lines[i].startswith("_carrier attachTo")]
    assert len(carrier) == 2
    for i in carrier:
        assert lines[i - 1] == "call _still;", lines[i - 1]
    # the casualty is put on the carrier once, in the same frame and after the carrier's attach that stilled him
    body = [i for i in attaches if lines[i].startswith("_body attachTo")]
    assert len(body) == 1 and carrier[1] < body[0]
    assert lines[body[0] - 1] == "if !(_state select 3) then {"
    # _still is made before either attach and before the sway block can start the loop
    assert pfh.index("private _still = {") < pfh.index("call _still;")
    assert pfh.index("private _still = {") < pfh.index('_to = "ACME_Drag_Limp"')
    # the ride re-sets are the only thing that sets _state 17 above 0, and they all come before the sway may start
    assert pfh.count("_state set [17, 3];") == 1


def test_a_casualty_in_an_hpmk_gets_no_drag_animation_at_any_call_site():
    drag = read("fn_dragLocal.sqf")
    assert '_wrapped = {(_this getVariable ["ACME_hpmk_state", ""]) in ' + IN_HPMK + '};' in drag
    # the drag's pose at the start: never for a wrapped casualty, nor for the clone of a wrapped dead one
    limp = drag[drag.index("private _limp = "):drag.index("if (_body isKindOf \"CAManBase\") then {")]
    assert "{!(_body call _wrapped)} && {!(_target call _wrapped)};" in limp
    at = drag.index('["ace_common_switchMove", [_body, "ACME_Drag_Rest"]]')
    assert drag.index("private _limp = ") < drag.rindex("if (_limp) then {", 0, at) < at
    # the clone of a dead casualty who was wrapped lies in the wrapped pose, not the lying one
    clone = drag[drag.index("ace_dragging_fnc_createClone"):drag.index("if (isNull _body) exitWith")]
    assert 'if (_target call _wrapped && {isClass (configFile >> "CfgMovesMaleSdr" >> "States" >> "ACME_Litter_Side")}) then {_lying = "ACME_Litter_Side";};' in clone
    # the per-frame part: the whole sway block is gated on him and on the one he stands in for
    pfh, block = sway_block(drag)
    head = block[:block.index("private _now")]
    assert '{!((_body getVariable ["ACME_hpmk_state", ""]) in ' + IN_HPMK + ')}' in head
    assert '{!((_target getVariable ["ACME_hpmk_state", ""]) in ' + IN_HPMK + ')}) then {' in head
    # release: a wrapped casualty goes to the wrapped pose, never to the ACE pose (rescuer's machine, server, SKED)
    for name, unit in (("fn_dragStop.sqf", "_body"), ("fn_dragFree.sqf", "_thing"), ("fn_releaseLocal.sqf", "_patient")):
        text = read(name)
        var = "_back" if name != "fn_releaseLocal.sqf" else "_anim"
        line = 'if ((%s getVariable ["ACME_hpmk_state", ""]) in %s) then {%s = "ACME_Litter_Side";};' % (unit, IN_HPMK, var)
        assert line in text, name
        assert text.index(line) < text.index("[%s, %s, 2] call ace_common_fnc_doAnimation;" % (unit, var)), name


def test_every_move_the_drag_files_issue_is_one_of_the_gated_ones():
    allowed = {
        "fn_dragLocal.sqf": ['["ace_common_switchMove", [_body, _lying]] call CBA_fnc_globalEvent;',
                             '["ace_common_switchMove", [_body, "ACME_Drag_Rest"]] call CBA_fnc_globalEvent;',
                             '["ace_common_switchMove", [_body, "ACME_Drag_Rest"]] call CBA_fnc_globalEvent;',
                             '["ace_common_switchMove", [_body, _to]] call CBA_fnc_globalEvent;',
                             '["ace_common_switchMove", [_body, _want]] call CBA_fnc_globalEvent;'],
        "fn_dragStop.sqf": ["[_body, _back, 2] call ace_common_fnc_doAnimation;"],
        "fn_dragFree.sqf": ["[_thing, _back, 2] call ace_common_fnc_doAnimation;"],
    }
    for path in sorted(FUN.glob("fn_drag*.sqf")):
        if path.name.startswith("fn_dragStrap"):
            continue
        calls = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
                 if re.search(r"doAnimation|switchMove|playMove|playAction|switchAction|Gesture", line) and not line.strip().startswith("//")]
        assert calls == allowed.get(path.name, []), path.name


def read_loop():
    names, mats = L.read_rtm(ROOT / "addons/acme_sked_ace/anim/acme_drag_limp.rtm")
    lower = [n.lower() for n in names]
    joints = {b: np.array([m[lower.index(b), :3, :3] @ L.PIV[b] + m[lower.index(b), :3, 3] for m in mats]) for b in lower if b in L.PIV}
    return names, mats, joints


def loop_seconds():
    config = (ROOT / "addons/acme_sked_ace/config.cpp").read_text(encoding="utf-8")
    block = config[config.index("class ACME_Drag_Limp: ACME_Litter_Side {"):]
    block = block[:block.index("};")]
    return -float(re.search(r"speed = (-?[0-9.]+);", block).group(1))


def test_the_loop_is_one_slow_sway_in_the_config_and_on_the_carrier():
    seconds = loop_seconds()
    assert seconds == D.LOOP_SECONDS
    # on the carrier (two links: twice the speed) and, if a machine plays it at its plain speed, once
    for hz in (2 / seconds, 1 / seconds):
        assert 0.3 <= hz <= 0.8, hz


def test_the_arms_move_only_at_the_loops_own_frequency_and_little():
    names, mats, joints = read_loop()
    assert len(mats) == D.FRAMES + 1
    assert np.allclose(mats[0], mats[-1])                        # it closes: no jump where it loops
    for side in ("left", "right"):
        for b in ARM:
            p = joints[side + b][:-1]
            c = p - p.mean(0)
            spec = np.linalg.norm(np.abs(np.fft.rfft(c, axis=0)) * 2 / len(c), axis=1)
            # nothing faster than the one sway (the old loop had an abs(sin) corner: its second harmonic was 18 %)
            assert spec[2:].sum() <= 0.05 * max(spec[1], 1e-6) + 1e-4, (side + b, np.round(spec[:5], 4))
            # small: the wrist sways 1.5 cm either way about the shoulder
            assert spec[1] <= 0.022, (side + b, spec[1])
            assert (p[:, 2] >= 0.01).all(), side + b             # nothing of the arm into the ground
        # the elbow stays bent and hardly opens or closes (it was 113 to 142 degrees each loop)
        angles = []
        for k in range(D.FRAMES):
            s, e, w = joints[side + "arm"][k], joints[side + "forearm"][k], joints[side + "hand"][k]
            a, b = s - e, w - e
            angles.append(math.degrees(math.acos(a @ b / np.linalg.norm(a) / np.linalg.norm(b))))
        assert max(angles) - min(angles) <= 6, (side, min(angles), max(angles))
        assert 130 <= min(angles) and max(angles) <= 165, (side, angles)


def test_the_arms_stay_out_beside_the_body_and_the_still_pose_is_the_loops_first_frame():
    names, mats, joints = read_loop()
    lower = [n.lower() for n in names]
    pose = {b: mats[0, i] for i, b in enumerate(lower)}
    origin, head, left, up = L.body_frame(pose)
    for side, sign in (("left", 1), ("right", -1)):
        for b in ("forearm", "hand"):
            lateral = (joints[side + b][:-1] - origin) @ left * sign
            assert (lateral >= 0.2).all(), (side + b, lateral.min())
    # the still pose is the loop's first frame exactly: the drag changes between them only there, with no snap
    rest_names, rest = L.read_rtm(ROOT / "addons/acme_sked_ace/anim/acme_drag_rest.rtm")
    assert rest_names == names
    for frame in rest:
        assert np.allclose(frame, mats[0], atol=1e-6)
