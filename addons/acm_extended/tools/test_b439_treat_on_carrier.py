"""B439 (2026-12-12), treatment at a litter that moves, mavis's words:
"i want you to ensure that there is a CPR animation for when the litter is on a litter carrier so that it does not make
the provider go to the floor CPR animation. you must also ensure that fixed animations like CPR or BVM cancel
immediately if the litter is moved by someone. you must also ensure that if an HPMK is staged and is has not been
wrapped before moving a casualty that it does it automatically. this is to prevent weird visual glitches where the
blanket is fully splayed out."

1. A Talon II docked on the wheeled carrier has the sternum 1.19 m up, about a standing man's elbows. No installed mod
   has a standing CPR or bagging animation, so standing sets were made from the Talon (_T) sets,
   tools/build_standing_poses.py: ACME_CPR_S* and ACME_BVM_*_ST*. He stands beside (or at the head of) the litter,
   leaning in, and goes to and from the stand instead of the kneel.
2. Every start of a move of a casualty or the litter he lies on raises one global event, "acme_patient_moving"; each
   machine ends its own provider's compressions and continuous treatment (the BVM among them) on it. Nothing per frame.
3. On that event the server wraps an HPMK that is laid out under him ("prepped") at once, without the treatment's timer.
"""
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
SKED = ROOT / "addons/acme_sked_ace"
EXT = ROOT / "addons/acm_extended"
CIRC = ROOT / "addons/circulation"
sys.path.insert(0, str(ROOT / "tools"))


def read(path):
    return Path(path).read_text(encoding="utf-8")


def code(text):
    """SQF without its comments."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


# --- 2. cancel on move ------------------------------------------------------------------------------------------------

MOVE_STARTS = {
    "fn_dragSrvBegin.sqf": '[_target, "drag"] call acme_sked_fnc_moveStart;',
    "fn_carrySrvBegin.sqf": '[_litter, "carry"] call acme_sked_fnc_moveStart;',
    "fn_frontCarry.sqf": '[_object, "front"] call acme_sked_fnc_moveStart;',
    "fn_srvLift.sqf": '[_litter, "lift"] call acme_sked_fnc_moveStart;',
    "fn_srvLoad.sqf": '[_patient, "transfer"] call acme_sked_fnc_moveStart;',
    "fn_srvVehicleLitter.sqf": '[_litter, "vehicle"] call acme_sked_fnc_moveStart;',
    "fn_carrierMount.sqf": '[_litter,"mount"] call acme_sked_fnc_moveStart;',
}


def test_move_start_is_registered_and_raises_one_global_event():
    cfg = read(SKED / "config.cpp")
    for fn in ("moveStart", "moveWrap"):
        assert "class %s {};" % fn in cfg, fn
    start = code(read(SKED / "functions/fn_moveStart.sqf"))
    assert start.count("CBA_fnc_globalEvent") == 1
    assert '["acme_patient_moving", [_patient, _kind]] call CBA_fnc_globalEvent;' in start
    # from the carrier to what lies on it, from a litter to who lies on it
    assert 'isKindOf "ACME_WheeledLitterCarrier"' in start and '"acme_cartLitter"' in start
    assert '"acme_sked_patient"' in start


def test_every_way_of_moving_a_casualty_or_his_litter_starts_with_the_event():
    for name, call in MOVE_STARTS.items():
        assert call in code(read(SKED / "functions" / name)), name
    command = code(read(SKED / "functions/fn_carrierCommand.sqf"))
    assert '[_litter,"unmount"] call acme_sked_fnc_moveStart;' in command
    assert '[_target,"pull"] call acme_sked_fnc_moveStart;' in command
    request = code(read(SKED / "functions/fn_request.sqf"))
    # (the carrier's Load Patient; the other way into a vehicle went with the old vehicle list)
    assert request.count("call acme_sked_fnc_moveStart;") == 1
    # ACE's own drag and carry of the body
    post = code(read(SKED / "XEH_postInit.sqf"))
    assert '} forEach ["ace_dragging_setupDrag", "ace_dragging_setupCarry"];' in post
    assert 'select (_thisArgs == "ace_dragging_setupCarry")] call acme_sked_fnc_moveStart;' in post


def test_every_machine_ends_its_own_compressions_and_bagging_on_the_event():
    post = code(read(SKED / "XEH_postInit.sqf"))
    i = post.index('["acme_patient_moving", {')
    block = post[i:post.index("}] call CBA_fnc_addEventHandler;", i)]
    assert '"ACM_circulation_CPR_LocalSession"' in block
    assert '(_session select 0) setVariable ["ACM_circulation_CPR_Cancel", true];' in block
    assert "[false] call ACM_core_fnc_setContinuousActionActive;" in block
    assert '"ACM_core_ContinuousAction_Session"' in block
    assert "if (isServer) then {[_patient] call acme_sked_fnc_moveWrap;};" in block
    # an event, nothing per frame, and only for this casualty's provider
    assert "PerFrameHandler" not in block and "waitUntil" not in block
    assert "isEqualTo _patient" in block


def test_compressions_end_on_the_cancel_flag_the_event_sets():
    begin = code(read(CIRC / "functions/fnc_beginCPR.sqf"))
    assert "QGVAR(CPR_Cancel)" in begin


# --- 3. HPMK wrapped before the move ----------------------------------------------------------------------------------

def test_a_prepped_hpmk_is_wrapped_on_the_move_without_the_timer():
    wrap = code(read(SKED / "functions/fn_moveWrap.sqf"))
    assert 'if (!isServer || {isNull _patient}) exitWith {};' in wrap
    assert '!= "prepped") exitWith {};' in wrap
    assert '[_patient getVariable ["ACME_hpmk_provider", objNull], _patient, true] call ACME_fnc_hpmkWrap;' in wrap
    assert "progressBar" not in wrap and "sleep" not in wrap
    hpmk = code(read(EXT / "functions/fn_hpmkWrap.sqf"))
    assert "private _auto = (_this param [2, false]) isEqualTo true;" in hpmk
    # (the automatic wrap is not refused for the CPR the move has just ended, and only turns a prepped kit)
    assert "if (!_auto && {_patient isEqualType objNull} && {" in hpmk
    assert 'if (_auto && {(_patient getVariable ["ACME_hpmk_state", ""]) != "prepped"}) exitWith {};' in hpmk
    assert '"HPMK wrapped before the move."' in hpmk


# --- 1. standing sets ----------------------------------------------------------------------------------------------

def rtm(path):
    import build_cpr_raised as C
    return C.read(str(path))


def test_standing_cpr_moves_exist_and_go_to_and_from_the_stand():
    moves = read(CIRC / "CfgMoves.hpp")
    for cls in ("ACME_CPR_S_In", "ACME_CPR_S_In_L", "ACME_CPR_S", "ACME_CPR_S_L", "ACME_CPR_S_Hold", "ACME_CPR_S_Out"):
        assert re.search(r"class %s:" % cls, moves), cls
    i = moves.index("class ACME_CPR_S_In:")
    assert 'ConnectFrom[] = {"AmovPercMstpSnonWnonDnon", 0.1};' in moves[i:i + 400]
    o = moves.index("class ACME_CPR_S_Out:")
    assert 'ConnectTo[] = {"AmovPercMstpSnonWnonDnon", 0.1};' in moves[o:o + 600]
    for name in ("acme_cpr_in_s", "acme_cpr_loop_s", "acme_cpr_loop_l_s", "acme_cpr_out_s"):
        assert "anim\\\\%s.rtm" % name in moves or "anim\\%s.rtm" % name in moves, name


def test_standing_bvm_moves_exist_and_the_side_ones_return_to_standing_compressions():
    moves = read(EXT / "BvmMoves.hpp")
    for stem in ("Head_ST", "Head_ST_AW", "Side_ST", "Side_ST_L", "Side_ST_AW", "Side_ST_AW_L"):
        for part in ("_In", "", "_Hold", "_Out"):
            assert "class ACME_BVM_%s%s:" % (stem, part) in moves, stem + part
    side = moves[moves.index("class ACME_BVM_Side_ST_Out:"):]
    assert 'connectTo[] = {"ACME_CPR_S", 0.02};' in side[:400]
    head = moves[moves.index("class ACME_BVM_Head_ST_Out:"):]
    assert 'connectTo[] = {"AmovPercMstpSnonWnonDnon", 0.02};' in head[:400]


def test_standing_animations_are_whole_and_their_loops_close():
    files = [CIRC / "anim" / ("acme_cpr_%s_s.rtm" % k) for k in ("in", "loop", "loop_l", "out")]
    for stem in ("head_st", "head_st_aw", "side_st", "side_st_l", "side_st_aw", "side_st_aw_l"):
        files += [EXT / "animations" / ("acme_bvm_%s_%s.rtm" % (stem, k)) for k in ("in", "loop", "out")]
    for f in files:
        a = rtm(f)
        assert len(a["names"]) > 40 and len(a["times"]) >= 30, f.name
        assert np.isfinite(a["R"]).all() and np.isfinite(a["T"]).all(), f.name
        if "_loop" in f.name:
            assert np.abs(a["R"][0] - a["R"][-1]).max() < 1e-3, f.name
            assert np.abs(a["T"][0] - a["T"][-1]).max() < 1e-3, f.name
    # the standing loops keep the Talon loops' timing (strokes and breaths stay in step with the sounds)
    for s, t in (("acme_cpr_loop_s", "acme_cpr_loop_t"),):
        assert len(rtm(CIRC / "anim" / (s + ".rtm"))["times"]) == len(rtm(CIRC / "anim" / (t + ".rtm"))["times"])
    assert len(rtm(EXT / "animations/acme_bvm_head_st_loop.rtm")["times"]) == len(
        rtm(EXT / "animations/acme_bvm_head_t_loop.rtm")["times"])


def test_the_cpr_place_takes_the_standing_set_when_the_chest_is_high_over_the_ground_there():
    spot = code(read(CIRC / "functions/fnc_cprSpot.sqf"))
    assert "#define CPR_STAND_MIN 0.8" in read(CIRC / "functions/fnc_cprSpot.sqf")
    assert "private _stand = ((_sternum select 2) - _placeGround) > CPR_STAND_MIN;" in spot
    assert 'case _stand: {"ACME_CPR_S"};' in spot
    # the rest state comes with the set; the carrier under the litter is no floor
    assert '["AmovPknlMstpSnonWnonDnon", "AmovPercMstpSnonWnonDnon"] select _stand]' in spot
    # (placed as the Talon set is: from the sternum over the ground under the litter, the carrier chain skipped;
    # probe B439 round 1: a fixed hand height put him 0.2 m into the ground)
    assert "|| {_obj in _under};" in spot and "while {!isNull _u} do {_under pushBack _u;" in spot
    assert "CPR_STAND_HANDS" not in spot
    assert "private _lineH = [0.9, 1.5] select _stand;" in spot


def test_compressions_stand_rather_than_kneel_for_the_standing_set():
    begin = code(read(CIRC / "functions/fnc_beginCPR.sqf"))
    assert '["_spotRest", "AmovPknlMstpSnonWnonDnon"]' in begin
    assert "[_spotEntry, _spotLoop, _spotHold, _spotOut, _spotRest]" in begin
    rest = '(_medic getVariable [QGVAR(CPR_Moves), []]) param [4, "AmovPknlMstpSnonWnonDnon"]'
    assert begin.count(rest) >= 4
    # the only plain kneels left are the defaults, the choice between kneel and stand, and the one step up from
    # lying before he goes there crouched (on the way, not where he treats)
    plain = [line.strip() for line in begin.splitlines() if '"AmovPknlMstpSnonWnonDnon"' in line
             and "AmovPercMstpSnonWnonDnon" not in line and "param [4," not in line and "_rest ==" not in line and '["_spotRest",' not in line]
    assert plain == ['[_medic, "AmovPknlMstpSnonWnonDnon", 1] call ACEFUNC(common,doAnimation);'], plain
    i = begin.index('if (stance _medic == "PRONE" && {CBA_missionTime < _alignEnd + CPR_PREP_TIME}) exitWith {')
    assert plain[0] in begin[i:i + 300]
    retire = code(read(CIRC / "functions/fnc_cprRetireAnimLocal.sqf"))
    assert '(_pose select [0, 10]) == "acme_cpr_s"' in retire and '"_st" in _pose' in retire


def test_bagging_stands_at_a_high_litter_and_goes_back_to_standing_compressions():
    raw = read(EXT / "functions/fn_bvmPose.sqf")
    bvm = code(raw)
    assert "#define FACE_STAND 0.8" in raw and "#define SEAT_ST 1.154" in raw
    assert '["_T", "_ST"] select (((_pilot select 2) + FACE_PILOT - _gFace) > FACE_STAND)' in bvm
    assert 'if ("ACME_CPR_S" in _loop) then {"_ST"}' in bvm
    # Ground Talon bed is 124 mm. The carrier standing set stays at its authored height.
    assert "acmeLitterBedHeight = 0.124;" in read(SKED / "Talon.hpp")
    assert "[0.359, SEAT_ST] select ((_face - _gFace) > FACE_STAND)" in bvm
    assert 'if ("_T" in _base) then {0.359}' in bvm
    assert 'if ("_ST" in _base) then {SEAT_ST}' in bvm
    assert 'private _t = if ("_ST" in _base) then {"_S"}' in bvm
    # no kneel-or-prone choice left that forgets the stand
    assert '["AmovPknlMstpSnonWnonDnon", "AmovPpneMstpSnonWnonDnon"] select ("PRONE" in' not in bvm
    assert bvm.count("REST_OF(") >= 5
    # the height re-pick (flat or _LO) leaves the standing sets alone
    assert '{!("_T" in _base)} && {!("_ST" in _base)}' in bvm


def test_standing_set_names_never_read_as_talon_sets():
    # the code tells the Talon sets by the substring "_T"; the standing token must not contain it
    for name in ("ACME_BVM_HEAD_ST", "ACME_BVM_SIDE_ST_AW_L", "ACME_CPR_S", "ACME_CPR_S_L"):
        assert "_T" not in name


def test_a_treatment_ended_by_a_move_reopens_no_medical_menu():
    post = code(read(SKED / "XEH_postInit.sqf"))
    i = post.index('["acme_patient_moving", {')
    assert '_patient setVariable ["ACME_movedAt", CBA_missionTime];' in post[i:i + 300]
    core = code(read(ROOT / "addons/core/XEH_postInit.sqf"))
    j = core.index("[QGVAR(openMedicalMenu), {")
    assert 'CBA_missionTime - (_target getVariable ["ACME_movedAt", -100]) < 3}) exitWith {};' in core[j:j + 400]
