"""B408, after the user tried it (2026-11-27/28): "my gun floats when switching from CPR to BVM", "i can only look up and
down, not side to side freely", "fix the O2 line for the BVM as well it's not connected", "make sure that we can crouch
walk into place if we are currently crouched", "make sure the animations flow seemlessly so it does not magically make
you teleport to walking to BVM", and "it says CPR cancelled a window was opened".
Static pins of the source text and of the pose files; the behaviour is checked in game."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import build_bvm_poses as poses                                 # noqa: E402
LOOK = (ROOT / "addons/acm_extended/functions/fn_poseLookCam.sqf").read_text(encoding="utf-8")
REG = (ROOT / "addons/acm_extended/functions/fn_registerPoseFreeRuntime.sqf").read_text(encoding="utf-8")
CONFIG = (ROOT / "addons/acm_extended/config.cpp").read_text(encoding="utf-8")
SETTINGS = (ROOT / "addons/acm_extended/XEH_settings.hpp").read_text(encoding="utf-8")
POSE = (ROOT / "addons/acm_extended/functions/fn_bvmPose.sqf").read_text(encoding="utf-8")
USE = (ROOT / "addons/breathing/functions/fnc_useBVM.sqf").read_text(encoding="utf-8")
CPR = (ROOT / "addons/circulation/functions/fnc_beginCPR.sqf").read_text(encoding="utf-8")
MOVES = (ROOT / "addons/circulation/CfgMoves.hpp").read_text(encoding="utf-8")
BVM_MOVES = (ROOT / "addons/acm_extended/BvmMoves.hpp").read_text(encoding="utf-8")
CONT = (ROOT / "addons/core/functions/fnc_beginContinuousAction.sqf").read_text(encoding="utf-8")
GEN = (ROOT / "tools/build_bvm_poses.py").read_text(encoding="utf-8")
RIDERS = ("weapon", "launcher")


def frames(path):
    names, mats = poses.L.read_rtm(path)
    return [{n.lower(): m.astype(float) for n, m in zip(names, frame)} for frame in mats]


def twin(path):
    """acme_bvm_side_lo_aw_l_loop.rtm -> acme_bvm_side_lo_aw_loop.rtm"""
    parts = path.stem.split("_")
    i = len(parts) - 1 - parts[::-1].index("l")
    return path.with_name("_".join(parts[:i] + parts[i + 1:]) + ".rtm")


def ride(pose, bone):
    return np.linalg.inv(pose["spine3"]) @ pose[bone]


def test_the_slung_rifle_rides_the_back_in_the_mirrored_side_poses():
    # The pose files themselves: every mirrored file's weapon bone rides the chest as in its unmirrored twin. The
    # reaches out of and back to compressions start from the left side's own loop, not from the right one reflected:
    # there it is as in the twin where the reach starts and ends, and on the way where that reach itself carries it.
    # The standing reaches are the Talon ones made to stand: on the way the rifle rides the chest as it does there.
    paths = sorted(poses.OUT.glob("acme_bvm_side*_l_*.rtm"))
    reaches = [p for p in paths if p.stem.split("_")[-1] in ("in", "out")]
    assert len(paths) == 24 and len(reaches) == 16
    for path in paths:
        mine, other_side = frames(path), frames(twin(path))
        assert len(mine) == len(other_side), path.name
        for bone in RIDERS:
            if path not in reaches:
                for pose, other in zip(mine, other_side):
                    assert np.abs(pose[bone] - pose["spine3"] @ ride(other, bone)).max() <= 1e-3, (path.name, bone)
                continue
            for i in (0, -1):
                assert np.abs(mine[i][bone] - mine[i]["spine3"] @ ride(other_side[i], bone)).max() <= 1e-3, (path.name, bone, i)
        if path not in reaches:
            continue
        if "_st_" in path.stem:
            talon = frames(path.with_name(path.name.replace("_st_", "_t_")))
            assert len(mine) == len(talon), path.name
            for i, (pose, other) in enumerate(zip(mine, talon)):
                for bone in RIDERS:
                    assert np.abs(pose[bone] - pose["spine3"] @ ride(other, bone)).max() <= 1e-3, (path.name, bone, i)
            continue
        way = mine if path.stem.endswith("_in") else mine[::-1]
        held = frames(path.with_name(twin(path).stem.rsplit("_", 1)[0] + "_loop.rtm"))[0]
        start = poses.mirror(way[0])
        times = np.linspace(0, 1, len(way))
        if "_side_t_" in path.stem:
            # (the Talon reach goes the same way at its own pace)
            times = poses.pace(poses.side_reach(start, held), poses.talon_limit("_aw_" in path.stem, True))
        for i, (pose, s) in enumerate(zip(way, times)):
            want = poses.mirror(poses.reach(start, held, held, s))
            for bone in RIDERS + ("spine3",):
                assert np.abs(pose[bone] - want[bone]).max() <= 1e-3, (path.name, bone, i)
    # and the generator no longer reflects the rifle's bone
    mirror = GEN[GEN.index("def mirror(p):"):GEN.index("def blend(")]
    assert 'ride = out["spine3"] @ np.linalg.inv(p["spine3"])' in mirror
    assert 'for b in ("weapon", "launcher"):' in mirror


def test_mouse_look_is_a_camera_that_turns_like_a_head():
    assert "class poseLookCam {};" in CONFIG
    assert "ACME_poseLookPFH = [{call ACME_fnc_poseLookCam}, 0, []] call CBA_fnc_addPerFrameHandler;" in REG
    assert '"ACME_pose_lookCam"' in SETTINGS
    # Only compressions use the scripted camera. Bagging uses the player's eyes.
    assert 'private _posed = (_anim select [0, 8]) == "acme_cpr" && {(_medic getVariable ["ACME_bvmPose", []]) isEqualTo []};' in LOOK
    assert "if (!_want) exitWith {" in LOOK and "[_cam, _medic] call _fnc_end;" in LOOK
    assert '_cam cameraEffect ["terminate", "back"];' in LOOK and "camDestroy _cam;" in LOOK
    # the mouse: the same input that aims him, scaled by what a real turn gave per unit of it
    assert 'private _aimX = (inputAction "AimRight") - (inputAction "AimLeft");' in LOOK
    assert 'private _aimY = (inputAction "AimUp") - (inputAction "AimDown");' in LOOK
    assert "private _k = ((_turn / _aimX) max 0.005) min 2;" in LOOK
    assert "private _yaw = (missionNamespace getVariable [\"ACME_lookYaw\", 0]) + _k * _aimX;" in LOOK
    # sideways as far as a head turns in first person; first and third person
    assert "#define LOOK_YAW_MAX 100" in LOOK
    assert 'if (_viewKey && {!(missionNamespace getVariable ["ACME_lookViewKey", false])}) then {ACME_lookThird = !ACME_lookThird;};' in LOOK
    # third person looks past people (the camera ended up inside the casualty)
    assert 'select {!((_x select 2) isKindOf "CAManBase")}' in LOOK


def test_poses_keep_the_arms_under_a_script_camera():
    base = MOVES[MOVES.index("class ACME_CPR_Base: Default {"):MOVES.index("class ACME_CPR_In: ACME_CPR_Base {")]
    assert "forceAim = 1;" in base and "forceAim = 0;" not in base
    bvm = BVM_MOVES[BVM_MOVES.index("class ACME_BVM_Base: Default {"):BVM_MOVES.index("class ACME_BVM_Head_In")]
    assert "forceAim = 0;" in bvm and "forceAim = 1;" not in bvm
    assert "ACME_Look" not in MOVES


def test_a_crouched_provider_goes_there_crouched():
    assert "class ACME_CrouchWalkIn: AmovPknlMwlkSnonWnonDf {" in MOVES
    crouch = MOVES[MOVES.index("class ACME_CrouchWalkIn:"):]
    assert 'actions = "NoActions";' in crouch[:crouch.index("};") + 2]
    # the bag
    assert 'private _gait = if (_prone) then {2} else {[0, 1] select (stance _medic == "CROUCH")};' in POSE
    assert "private _loopAnim = [WALK_ANIM, CROUCH_ANIM, CRAWL_ANIM] select _gait;" in POSE
    assert "_moveT = _d / ([WALK_PACE, CROUCH_PACE, CRAWL_PACE] select _gait);" in POSE
    # compressions
    assert '_crouched = stance _medic != "STAND";' in CPR
    assert "private _walkMove = [CPR_WALK_MOVE, CPR_CROUCH_MOVE] select _crouched;" in CPR
    # the paces are the game's own for these loops (measured 2026-11-28: 1.97 and 1.27 m/s)
    assert "#define WALK_PACE 1.95" in POSE and "#define CROUCH_PACE 1.27" in POSE
    assert "#define CPR_WALK_SPEED 1.95" in CPR and "#define CPR_CROUCH_SPEED 1.27" in CPR


def test_the_walk_is_blended_in_not_cut():
    assert 'ACME_poseMoveEH = ["ACME_poseMove", {' in REG
    assert "_unit switchMove [_state, 0, _blend, false];" in REG
    assert 'missionNamespace getVariable ["ACME_pose_blend", 0.05]' in REG
    assert "_loopAnim call _blendTo;" in POSE
    assert '["ACME_poseMove", [_medic, [CPR_WALK_MOVE, CPR_CROUCH_MOVE] select _crouched]] call CBA_fnc_globalEvent;' in CPR


def test_oxygen_stays_connected_through_a_swap_to_compressions():
    assert '_medic setVariable ["ACME_bvmSwapOxygen", if (_swapToCPR && {!isNull _patient}) then {' in USE
    assert 'private _ox = _medic getVariable ["ACME_bvmSwapOxygen", []];' in CPR
    assert "[_medic, _patient, _useOxygen, _portable] call EFUNC(breathing,useBVM);" in CPR
    assert "[_medic, _patient, false] call EFUNC(breathing,useBVM);" not in CPR
    # only when its source is still there
    assert '[_medic, _patient, "portable"] call ACME_fnc_bvmOxygenSourceAllowed' in CPR


def test_a_window_does_not_cancel_the_start():
    # compressions: any window from the click until a second after the first compression is closed
    assert "private _dialogGrace = (_startedAt < 0 || {CBA_missionTime < _startedAt + 1})" in CPR
    assert "if (dialog && {_dialogGrace}) then {" in CPR
    # ... and during that time an open window is never the reason to stop: the menu CPR is started from is still
    # there on the next frames (closeDialog is not immediate), which ended every start without a carrier
    assert "private _dialogOpen = dialog && {!_dialogGrace};" in CPR
    assert "|| _swapToBVM || _lowerTimedOut || _dialogOpen" in CPR and "|| _lowerTimedOut || dialog" not in CPR
    # the bag: a longer protected start through the controller
    assert 'missionNamespace setVariable ["ACME_continuousDialogGraceUntil", diag_tickTime + 5];' in USE
    assert '(_dialogStartupUntil max (missionNamespace getVariable ["ACME_continuousDialogGraceUntil", 0]))' in CONT
