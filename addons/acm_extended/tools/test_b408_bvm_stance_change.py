"""B408 (2026-11-28): "i want to ensure the ability to go prone while doing breaths so that in the event we start taking
fire, we can go prone without having to cancel a bunch of menus". Static pins of the source text; the behaviour was run
in game (kneel to prone and back, from the side pose, during a breath, stopped half way down)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
POSE = (ROOT / "addons/acm_extended/functions/fn_bvmPose.sqf").read_text(encoding="utf-8")
USE = (ROOT / "addons/breathing/functions/fnc_useBVM.sqf").read_text(encoding="utf-8")
LOOK = (ROOT / "addons/acm_extended/functions/fn_poseLookCam.sqf").read_text(encoding="utf-8")
STRINGS = (ROOT / "addons/breathing/stringtable.xml").read_text(encoding="utf-8")


def stance_case():
    return POSE[POSE.index('case "stance": {'):POSE.index('case "breath": {')]


def test_the_pose_changes_stance_without_ending_the_session():
    case = stance_case()
    # only from a settled pose, only to the other stance
    assert 'if !((_args select 3) in ["hold", "loop"]) exitWith {false};' in case
    assert 'if ((_a == "PRONE") isEqualTo _isProne) exitWith {false};' in case
    # the bag, the mask and the oxygen stay as they are: the pose starts again with the oxygen it had
    assert 'private _oxygen = (_patient getVariable ["ACME_bvmVis", []]) param [3, false];' in case
    assert '[_medic, _patient, "start", serverTime + 1e6, _oxygen] call ACME_fnc_bvmPose;' in case
    # hands off the bag blended, not cut
    assert '["ACME_poseMove", [_medic, ["AmovPknlMstpSnonWnonDnon", "AmovPpneMstpSnonWnonDnon"] select _isProne]] call CBA_fnc_globalEvent;' in case
    # a provider held free is fixed to the casualty again before he is moved
    assert 'if (_what in ["start", "stop", "stance"]) then {[_medic] call ACME_fnc_poseReattach;};' in POSE


def test_no_lying_down_at_a_raised_litter_and_a_way_back_when_blocked():
    case = stance_case()
    assert 'getNumber (configOf _litter >> "acmeLitterBedHeight") >= 0.1}) exitWith {false};' in case
    # the place of the other stance is blocked: back into the stance he had, never left without a pose
    assert '_medic setVariable ["ACME_bvmStanceWant", ["KNEEL", "PRONE"] select _isProne, false];' in case
    assert '_nowBase != "" && {("PRONE" in _nowBase) isEqualTo (_a == "PRONE")}' in case


def test_the_start_takes_the_stance_asked_for():
    assert 'private _wantStance = _medic getVariable ["ACME_bvmStanceWant", ""];' in POSE
    assert 'private _prone = ([stance _medic == "PRONE", _wantStance == "PRONE"] select (_wantStance != "")) && {!_raised};' in POSE
    # he does not walk or crawl a loop to the place 0.6 m away: one slide as long as going down takes
    assert 'private _walk = _d > WALK_MIN && {_wantStance == ""};' in POSE
    assert 'if (_wantStance != "") then {_moveT = STANCE_SLIDE; _t2 = _now + STANCE_TIME;};' in POSE
    assert "#define STANCE_SLIDE 1.0" in POSE and "#define STANCE_TIME 1.5" in POSE


def test_his_own_stance_keys_ask_for_it():
    assert '(inputAction "Prone") > 0' in USE and '(inputAction "MoveDown") > 0' in USE
    assert '((inputAction "Crouch") > 0) || {(inputAction "Stand") > 0} || {(inputAction "MoveUp") > 0}' in USE
    # a key held from before the start does nothing; a press is the change from up to down
    assert "GVAR(BVM_StanceKeys) = [true, true, true];" in USE
    assert "if ((_stanceKeys select 0) && {!(_stanceWas select 0)}) then {_stanceAsk = \"TOGGLE\";};" in USE
    # not while a window is open (typing in chat or a menu)
    assert 'if (_stanceAsk == "" && {!dialog}) then {' in USE
    assert '[_medic, _patient, "stance", _stanceAsk] call ACME_fnc_bvmPose' in USE
    # one change at a time
    assert "GVAR(BVM_StanceNext) = CBA_missionTime + 3.5;" in USE
    # breaths stay behind the pose's own "ready": none while the hands are off the bag
    assert '{[_medic, _patient, "ready"] call ACME_fnc_bvmPose}' in USE


def test_reposition_releases_native_freelook_until_the_provider_is_settled():
    watch = (ROOT / "addons/acm_extended/functions/fn_poseFreeWatch.sqf").read_text()
    assert 'private _posed = (_anim select [0, 8]) == "acme_cpr" && {(_medic getVariable ["ACME_bvmPose", []]) isEqualTo []};' in LOOK
    # (B451: walking beside a litter he is attached to nothing and held by no hold, and looks round all the same)
    assert '&& {_walking || {_free isNotEqualTo []}} && {isNull attachedTo _medic}' in watch
    assert 'enableFreeLook ACME_bvmPreviousFreelook;' in watch
    assert watch.index('if (!_marked) exitWith') < watch.rindex('ACME_bvmPreviousFreelook = enableFreeLook true;')


def test_he_is_told_once():
    assert '<Key ID="STR_ACM_Breathing_BVM_ProneHint">' in STRINGS
    assert "LLSTRING(BVM_ProneHint)" in USE and "ACME_bvmProneHintShown = true;" in USE
