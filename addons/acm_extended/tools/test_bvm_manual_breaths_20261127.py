"""Manual BVM breaths (2026-11-27): "convert the automatic breathing into manual BVM breaths with left click with a
brief cooldown so you cannot just spam click. the cooldown should be the same as the sfx" (bvm_squeeze.wav, 1.227 s).

Left click = one breath (sound, hands, bag, the breath itself), right click = stop, middle click = swap to
compressions; no pause. Static pins of the source text; the behaviour is checked in game."""
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
USE = (ROOT / "addons/breathing/functions/fnc_useBVM.sqf").read_text(encoding="utf-8")
POSE = (ROOT / "addons/acm_extended/functions/fn_bvmPose.sqf").read_text(encoding="utf-8")
TICK = (ROOT / "addons/acm_extended/functions/fn_bvmVisualTick.sqf").read_text(encoding="utf-8")
MOVES = (ROOT / "addons/acm_extended/BvmMoves.hpp").read_text(encoding="utf-8")
COMMIT = (ROOT / "addons/acm_extended/functions/fn_resusCommit.sqf").read_text(encoding="utf-8")
OXYGEN = (ROOT / "addons/core/overrides/fnc_updateOxygen.sqf").read_text(encoding="utf-8")
STRINGS = (ROOT / "addons/breathing/stringtable.xml").read_text(encoding="utf-8")
CONFIG = (ROOT / "addons/acm_extended/config.cpp").read_text(encoding="utf-8")
VENT = (ROOT / "addons/acm_extended/functions/fn_bvmVentilating.sqf").read_text(encoding="utf-8")
DISPATCH = (ROOT / "addons/acm_extended/functions/fn_ownerDispatch.sqf").read_text(encoding="utf-8")
SOUND = ROOT / "addons/breathing/sound/bvm_squeeze_1s.wav"


def test_the_cooldown_is_two_seconds_and_holds_the_squeeze_sound():
    # 2026-11-28: "the cooldown for giving breaths is once every 2 seconds"; the sound is the 1 s squeeze and the
    # 0.9 s refill (tools/build_bvm_squeeze_sound.py), inside it
    with wave.open(str(SOUND), "rb") as w:
        seconds = w.getnframes() / w.getframerate()
    assert abs(seconds - 1.9) < 0.001
    assert "#define BVM_BREATH_COOLDOWN 2\n" in USE
    assert "QPATHTO_R(sound\\bvm_squeeze_1s.wav)" in USE
    assert "GVAR(BVM_NextBreath) = CBA_missionTime + BVM_BREATH_COOLDOWN;" in USE


def test_left_click_asks_for_a_breath_right_stops_middle_swaps():
    assert "missionNamespace setVariable ['ACM_breathing_BVM_BreathRequest', true]; false" in USE
    assert 'GVAR(BVMToggle_MouseID) = [0xF0, [false, false, false], _breathCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;' in USE
    assert 'GVAR(BVMCancel_MouseID) = [0xF1, [false, false, false], _cancelCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;' in USE
    assert 'GVAR(BVMSwap_MouseID) = [0xF2, [false, false, false], _swapCode, "keydown", "", false, 0] call CBA_fnc_addKeyHandler;' in USE
    # no pause any more, and the swap no longer needs one
    assert "'toggle','bvm'" not in USE
    assert "LLSTRING(BVM_Pause)" not in USE
    assert "if (isNull (_t getVariable ['ACM_circulation_CPR_Medic', objNull])) then {missionNamespace setVariable ['ACM_breathing_SwapToCPR', true];" in USE
    assert USE.count("LLSTRING(BVM_GiveBreath), LLSTRING(BVM_Stop),") == 2
    assert '<Key ID="STR_ACM_Breathing_BVM_GiveBreath">' in STRINGS


def test_a_breath_needs_a_click_the_cooldown_and_the_hands_on_the_bag():
    assert "private _asked = missionNamespace getVariable [QGVAR(BVM_BreathRequest), false];" in USE
    # the request is cleared whether or not it gave a breath: clicks are not queued
    asked = USE.index("private _asked = missionNamespace getVariable [QGVAR(BVM_BreathRequest), false];")
    assert USE.index("GVAR(BVM_BreathRequest) = false;", asked) < USE.index("if (_asked && {CBA_missionTime >= GVAR(BVM_NextBreath)}", asked)
    assert 'if (_asked && {CBA_missionTime >= GVAR(BVM_NextBreath)} && {[_medic, _patient, "ready"] call ACME_fnc_bvmPose}) then {' in USE
    # nothing is given on a timer any more
    assert "GVAR(BVM_NextBreath) + 6" not in USE
    assert '[_medic, _patient, "start", serverTime + 1e6, _useOxygen] call ACME_fnc_bvmPose;' in USE
    # every squeeze through an open airway counts (the automatic rhythm threw the first one away)
    assert "if (GET_AIRWAYSTATE(_patient) > 0) then {" in USE
    assert "GVAR(BVM_BreathCount) > 1 &&" not in USE


def test_the_pose_squeezes_once_per_breath_and_rests_after_it():
    assert 'if (_what isEqualTo "ready") exitWith {' in POSE
    assert '_st isEqualTo [] || {((_st select 3) select 3) in ["hold", "loop"]}' in POSE
    breath = POSE[POSE.index('case "breath": {'):POSE.index('case "oxygen": {')]
    assert '_vis set [2, _a];' in breath and '_patient setVariable ["ACME_bvmVis", _vis, true];' in breath
    assert "[_medic, _state select 1] call _move;" in breath
    assert "_args set [4, CBA_missionTime + BREATH_TIME];" in breath
    loop = POSE[POSE.index('case "loop": {'):POSE.index("default {};")]
    assert '(_base + "_HOLD") call _switch;' in loop and '_args set [3, "hold"];' in loop
    assert "+ 6 * (1 + floor" not in loop
    # a breath leaves a provider who is held free where he is
    assert 'if (_what in ["start", "stop", "stance"]) then {[_medic] call ACME_fnc_poseReattach;};' in POSE


def test_bag_and_hands_squeeze_inside_the_sound():
    assert "private _t = _now - _t0;" in TICK and "mod 6" not in TICK
    # 2026-11-28: "provide the squeeze of the bag over 1 second": in over 1 s, out over 0.9 s
    assert "if (_t < 1) then {0.5 - 0.5 * cos (180 * _t)}" in TICK
    assert "if (_t < 1.9) then {0.5 + 0.5 * cos (180 * (_t - 1) / 0.9)} else {0}" in TICK
    # the loops: 6 s of frames (squeeze 1 s, refill 0.9 s) at their own speed, one loop each 6 s
    assert MOVES.count("speed = 0.166667;") == 22 and "speed = 0.263889;" not in MOVES
    assert abs(1 / 0.166667 - 6.0) < 0.001
    assert "#define BREATH_TIME 2\n" in POSE and (1.0 + 0.9) <= 2


def test_the_server_takes_breaths_as_close_as_the_cooldown():
    assert "{serverTime - (_row select 10) >= 1}}) then {" in COMMIT
    assert "{serverTime - (_row select 10) >= 4}}" not in COMMIT


def test_a_bag_that_is_not_squeezed_does_not_ventilate():
    # one rule for every body system: ACME_fnc_bvmVentilating (a ventilator, whose provider is the casualty, is left alone)
    assert "class bvmVentilating {};" in CONFIG and "class bvmBreathNote {};" in CONFIG
    assert "if !([_patient] call ACM_core_fnc_bvmActive) exitWith {false};" in VENT
    assert 'if ((_patient getVariable ["ACM_breathing_BVM_provider", objNull]) isEqualTo _patient) exitWith {true};' in VENT
    assert '(serverTime - (_patient getVariable ["ACME_bvm_lastBreathServer", -1e9])) < (missionNamespace getVariable ["ACME_bvm_manualFreshSec", 10])' in VENT
    assert "private _activeBVM = [_patient] call ACME_fnc_bvmVentilating;" in OXYGEN
    for rel, text in (
        ("addons/acm_extended/functions/fn_oxygenDelivery.sqf", "private _ppvOn = _ventDriving || {[_unit] call ACME_fnc_bvmVentilating};"),
        ("addons/acm_extended/functions/fn_respirationRate.sqf", "&& {!([_patient] call ACME_fnc_bvmVentilating)}) exitWith {0};"),
        ("addons/acm_extended/functions/fn_circHandle.sqf", '&& {(_bvmProvider isEqualTo _patient) || {(serverTime - (_patient getVariable ["ACME_bvm_lastBreathServer", -1e9]))'),
        ("addons/acm_extended/functions/fn_preoxygenationTick.sqf", '&& {(serverTime - (_u getVariable ["ACME_bvm_lastBreathServer", -1e9]))'),
        ("addons/acm_extended/functions/fn_blastLungTick.sqf", '&& {(serverTime - (_patient getVariable ["ACME_bvm_lastBreathServer", -1e9]))'),
        ("addons/circulation/functions/fnc_AED_MotionDetected.sqf", '&& {(serverTime - (_patient getVariable ["ACME_bvm_lastBreathServer", -1e9])) < 2};'),
        ("addons/circulation/functions/fnc_AED_AnalyzeRhythm.sqf", '&& {(serverTime - (_patient getVariable ["ACME_bvm_lastBreathServer", -1e9])) < 2};'),
    ):
        assert text in (ROOT / rel).read_text(encoding="utf-8"), rel


def test_the_rate_is_the_providers_own():
    rr = (ROOT / "addons/breathing/functions/fnc_updateRespirationRate.sqf").read_text(encoding="utf-8")
    assert "if ([_unit] call ACME_fnc_bvmVentilating) then {_rr = _effort max ([_unit, true] call ACME_fnc_bvmBreathNote);} else {" in rr
    assert "_rr = 10;" not in rr
    note = (ROOT / "addons/acm_extended/functions/fn_bvmBreathNote.sqf").read_text(encoding="utf-8")
    assert "3 * (count _times)" in note and "_x > _now - 20" in note
    # both paths of an accepted breath note it; a rate report is not a breath
    assert DISPATCH.count("[_patient] call ACME_fnc_bvmBreathNote;") == 1
    assert "[_patient] call ACME_fnc_bvmBreathNote;" in COMMIT
    tele = DISPATCH[DISPATCH.index('case "bvmTelemetry": {'):DISPATCH.index('case "breathingState": {')]
    assert "ACME_bvm_lastBreathServer" not in tele


def test_breaths_that_do_not_arrive_or_go_in_are_said():
    assert "GVAR(BVM_BreathCheck) = [serverTime, CBA_missionTime + 1];" in USE
    assert "if (GVAR(BVM_BreathMisses) >= 2) then {" in USE
    assert "The bag is hard to squeeze: no air is going in." in USE


def test_abnormal_ends_let_the_provider_go():
    # the casualty deleted: "stop" still runs, and the pose's own handler ends itself
    assert 'if (isNull _medic || {!local _medic} || {isNull _patient && {_what isNotEqualTo "stop"}}) exitWith {};' in POSE
    assert "if (isNull _anchor || {isNull _patient}) exitWith {" in POSE
    # nothing is played on a provider who is dead, unconscious or seated
    assert "if (!alive _medic || {!isNull objectParent _medic} || {!([_medic] call ace_common_fnc_isAwake)} || {isNull _anchor}) exitWith {" in POSE
    # the casualty moved away under the bag
    assert "((getPosWorld _patient) distance (_extraArgs select 5)) > 1.5" in USE
    runtime = (ROOT / "addons/breathing/functions/fnc_registerBVMRuntime.sqf").read_text(encoding="utf-8")
    assert '[_old, _session select 1, "stop", false] call ACME_fnc_bvmPose;' in runtime
    assert '_patient setVariable ["ACME_bvmVis", nil, true];' in runtime


def test_an_airway_change_is_followed_at_the_next_breath():
    breath = POSE[POSE.index('case "breath": {'):POSE.index('case "oxygen": {')]
    assert "if (_hasAw isNotEqualTo _wantAw) then {" in breath and "_args set [1, _base];" in breath
