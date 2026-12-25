"""B451: whoever bags a casualty on a moving litter walks along beside the head ("sync up BVM guy while walking so we can
deliver breaths during evac").

fn_bvmWalk.sqf itself runs here in SQF-VM, frame by frame, against a small model of the litter: a place, a way it points, a
height, and who has it in his hands. Only engine commands are stood in for; every decision and all the movement is the
function's own.
"""
import re
import subprocess
import tempfile
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
AE = ROOT / "addons/acm_extended"
WALK = (AE / "functions/fn_bvmWalk.sqf").read_text(encoding="utf-8")
POSE = (AE / "functions/fn_bvmPose.sqf").read_text(encoding="utf-8")
USE = (ROOT / "addons/breathing/functions/fnc_useBVM.sqf").read_text(encoding="utf-8")
TICK = (AE / "functions/fn_bvmVisualTick.sqf").read_text(encoding="utf-8")
MOVED = (ROOT / "addons/acme_sked_ace/XEH_postInit.sqf").read_text(encoding="utf-8")
MOVES = (AE / "BvmWalkMoves.hpp").read_text(encoding="utf-8")
GESTURES = (AE / "BvmWalkGestures.hpp").read_text(encoding="utf-8")
CONFIG = (AE / "config.cpp").read_text(encoding="utf-8")
FREE = (AE / "functions/fn_registerPoseFreeRuntime.sqf").read_text(encoding="utf-8")


def swap(code, pairs):
    for old, new in pairs:
        assert old in code, old
        code = code.replace(old, new)
    return code


def model(code):
    """The function with its engine commands answered by the model below (names in capitals)."""
    code = re.sub(r"/\*.*?\*/", "", code, count=1, flags=re.S)
    code = re.sub(r"_w set \[\"maskAt\", \(\(_w get \"maskAt\"\) vectorMultiply 0\.6\).*?vectorMultiply 0\.4\)\];", "", code, flags=re.S)
    code = re.sub(r"_medic setVelocityTransformation \[.*?\];", "M_POS = _to; M_DIR = _dir; M_SENT = M_SENT + 1;", code)
    code = re.sub(r"lineIntersectsSurfaces \[\[_to select 0.*?\"ROADWAY\", \"NONE\"\]", "(call L_GROUND)", code)
    code = re.sub(r"lineIntersectsSurfaces \[_to vectorAdd.*?\"NONE\"\]", "(call L_PATH)", code)
    code = re.sub(r"lineIntersectsSurfaces \[_mask vectorAdd.*?\"NONE\"\]", "(call L_WALL)", code)
    code = re.sub(r"lineIntersectsSurfaces \[_chest, .*?\"NONE\"\]", "(call L_LOW)", code)
    code = re.sub(r"_litter worldToModelVisual \(ASLToAGL .*?FACE_PILOT\]\)\);", "[0,0,0];", code)
    code = re.sub(r"addMissionEventHandler \[\"EachFrame\", \{.*?\}, \[_medic, _patient, _w\]\]", "(call {M_LOOP = true; 1})", code, flags=re.S)
    code = re.sub(r"removeMissionEventHandler \[\"EachFrame\", _w get \"eh\"\]", "M_LOOP = false", code)
    return swap(code, [
        ("vectorDirVisual _litter", "([sin L_DIR, cos L_DIR, 0])"), ("(vectorUp _litter) select 2", "L_UP"),
        ('_litter modelToWorldVisualWorld (_w get "maskAt")', "(+L_MASK)"),
        ("getPosASL _medic", "(+M_POS)"), ("getDirVisual _medic", "M_DIR"), ("getPosASLVisual _lead", "L_LEAD"),
        ("getTerrainHeightASL _to", "L_FLOOR"), ("surfaceIsWater _to", "L_WET"), ("animationState _medic", "M_ANIM"),
        ("CBA_missionTime", "T_NOW"), ("serverTime", "T_NOW"), ("diag_deltaTime", "T_STEP"),
        ("attachedTo _this", "L_ON"), ("attachedTo _on", "objNull"), ("attachedTo _top", "objNull"), ("typeOf _on", '""'),
        ('_on isKindOf "ACME_WheeledLitterCarrier"', "L_CART"), ('_on isKindOf "CAManBase"', "L_MAN"), ('_on isKindOf "Logic"', "L_GLIDE"), ('_of isKindOf "CAManBase"', "false"),
        ('getNumber (configOf _litter >> "acmeDragLift")', "L_LIFT"),
        ("local _medic", "M_LOCAL"), ("alive _medic", "M_ALIVE"), ("stance _medic", '"STAND"'), ("currentWeapon _medic", '""'),
        ("objectParent _medic", "M_SEAT"), ("objectParent _patient", "objNull"), ("isNull attachedTo _medic", "true"),
        # (SQF-VM gives nil for a variable set to nil, whatever the default asked for; the game gives the default)
        ('_medic setVariable ["ACME_bvmWalk", nil, false];', '_medic setVariable ["ACME_bvmWalk", createHashMap];'),
        ("_medic setPosASL (_w get \"safe\");", "M_POS = _w get \"safe\";"), ("_medic setVelocity [0, 0, 0];", ""), ("detach _medic;", ""),
        ("_medic disableCollisionWith _cart;", ""), ("_cart disableCollisionWith _medic;", ""),
        ("_medic enableCollisionWith _cart; _cart enableCollisionWith _medic;", ""),
        ("_medic enableCollisionWith _before; _before enableCollisionWith _medic;", "GIVEN = GIVEN + 1;"), ("(_cpr distance2D _medic)", "L_CPR"),
        ('(_x select 2) isKindOf "CAManBase"', "true"),
        ("toLowerANSI", "toLower"),
    ]).replace(", false];", "];").replace("[], 0]], true];", "[], 0]]];").replace(", 0, []], true];", ", 0, []]];")


def run(body, step=0.02):
    code = re.sub(r"\bisNull (M_SEAT|objNull|L_ON|_\w+)", r"(\1 isEqualTo objNull)", model(WALK))
    # (a namespace stands for each object, and has no two-argument "is not" of its own)
    source = """
        M_POS = [0,0.62,0]; M_DIR = 180; M_ANIM = "ACME_BVM_HEAD_ST"; M_SENT = 0; M_LOOP = false; M_LOCAL = true; M_ALIVE = true; M_SEAT = objNull;
        L_DIR = 0; L_UP = 1; L_MASK = [0,0,1.17]; L_FLOOR = 0; L_WET = false; L_ON = objNull; L_CART = false; L_MAN = false; L_LIFT = 0; L_LEAD = [0,0,0];
        L_SPEED = 0; L_GROUND = {[[[0,0,L_FLOOR],[0,0,1],objNull,objNull]]}; L_WALL = {[]}; L_LOW = {[]}; L_GLIDE = false;
        L_PATH = {[]}; L_CPR = 9; GIVEN = 0; T_NOW = 100; T_STEP = %s; STARTED = 0; START_OK = true; SAID = []; PLAYED = []; ENDED = false;
        private _medic = uiNamespace; private _patient = profileNamespace; private _litter = missionNamespace; private _cart = parsingNamespace;
        private _fine = true;
        private _check = {if !(_this select 0) then {_fine = false; diag_log ("WALK_FAIL " + (_this select 1));};};
        CBA_fnc_globalEvent = {if ((_this select 0) == "ACME_poseMove") then {M_ANIM = (_this select 1) select 1; PLAYED pushBack [T_NOW, M_ANIM];};};
        CBA_fnc_removePerFrameHandler = {};
        ace_common_fnc_displayTextStructured = {SAID pushBack (_this select 0);};
        ace_common_fnc_doAnimation = {}; ace_common_fnc_isAwake = {true}; ace_weaponselect_fnc_putWeaponAway = {};
        ACM_core_fnc_setContinuousActionActive = {ACM_core_ContinuousAction_Active = _this select 0; ENDED = true;};
        ACME_fnc_bvmPose = {STARTED = STARTED + 1; START_OK};
        ACME_fnc_bvmWalk = {%s};
        _patient setVariable ["acme_sked_litter", _litter];
        ACM_breathing_BVM_LocalSession = [_medic, _patient, 3];
        ACM_core_ContinuousAction_Active = true;
        _medic setVariable ["ACM_core_ContinuousAction_Session", [_patient]];
        _medic setVariable ["ACME_bvmPose", [_patient, "ACME_BVM_HEAD_ST", 4, [_medic, "ACME_BVM_HEAD_ST", objNull, "hold"]]];
        _patient setVariable ["ACME_bvmVis", [_medic, "head", 90, true, false, false, 0, []]];
        private _go = {
            // seconds, with the litter at L_SPEED along the way it points
            private _n = round (_this / T_STEP);
            for "_i" from 1 to _n do {
                T_NOW = T_NOW + T_STEP;
                L_MASK = L_MASK vectorAdd [(sin L_DIR) * L_SPEED * T_STEP, (cos L_DIR) * L_SPEED * T_STEP, 0];
                if (M_LOOP) then {[_medic, _patient, "frame", _medic getVariable "ACME_bvmWalk"] call ACME_fnc_bvmWalk;};
            };
        };
        private _offer = {[_medic, _patient, "offer", _this] call ACME_fnc_bvmWalk};
        private _ready = {[_medic, _patient, "ready"] call ACME_fnc_bvmWalk};
        private _at = {
            // his place seen from the middle of the mask, in the litter's axes: [right, toward the head]
            // (L_MASK is the casualty's eyes; the mask's middle is 7 cm toward the chin, as it is drawn)
            private _d = M_POS vectorDiff (L_MASK vectorAdd [-0.07 * sin L_DIR, -0.07 * cos L_DIR, 0]);
            [(_d select 0) * (cos L_DIR) - (_d select 1) * (sin L_DIR), (_d select 0) * (sin L_DIR) + (_d select 1) * (cos L_DIR)]
        };
        private _near = {params ["_p", "_x", "_y"]; abs ((_p select 0) - _x) < 0.03 && {abs ((_p select 1) - _y) < 0.03}};
        private _wheels = {L_ON = _cart; L_CART = true; _cart setVariable ["acme_drag_by", _this];};
        private _way = {((M_DIR - _this + 540) mod 360) - 180};
        %s
        if (_fine) then {diag_log "WALK_OK";};
    """ % (step, code, body)
    # each object is a namespace here: null tests are the tests above, and there is nobody else
    source = re.sub(r"\bisNull (\(_\w+ getVariable \[[^\]]*\]\))", r"(\1 isEqualTo objNull)", source)
    folder = Path(tempfile.mkdtemp(prefix="acme-walk-"))
    try:
        case = folder / "case.sqf"
        case.write_text(source, encoding="utf-8")
        exe = shutil.which("sqfvm")
        assert exe, "sqfvm is not installed"
        out = subprocess.run([exe, "-a", "--input-sqf", str(case)], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        text = out.stdout + out.stderr
        assert "[ERR]" not in text and "WALK_FAIL" not in text and "WALK_OK" in text, "\n".join(
            line[:300] for line in text.splitlines() if "WALK" in line or "ERR" in line or "WRN" in line)[:4000]
    finally:
        shutil.rmtree(folder, ignore_errors=True)


@pytest.mark.parametrize("step", [0.05, 0.02, 0.008])
def test_he_walks_from_the_head_to_the_side_and_bags_there(step):
    run("""
        [("pull" call _offer), "he does not go along with a carrier that is taken"] call _check;
        [(_medic getVariable "ACME_bvmPose") select 3 select 3 == "walk", "no walk"] call _check;
        0.2 call _go;
        _medic call _wheels;
        L_SPEED = 1.27;
        [!(call _ready), "ready before his hands are there"] call _check;
        2 call _go;
        [[call _at, -0.62, -0.10] call _near, format ["not at his place: %1", call _at]] call _check;
        [abs (0 call _way) < 1, format ["he does not face the way it goes: %1", M_DIR]] call _check;
        [M_ANIM == "ACME_BVM_Walk_A118_F_L", M_ANIM] call _check;
        [call _ready, "not ready at his place"] call _check;
        [count PLAYED <= 4, format ["too many changes of step: %1", PLAYED]] call _check;
        20 call _go;
        [[call _at, -0.62, -0.10] call _near && {M_LOOP} && {count PLAYED <= 4}, "he does not keep it up"] call _check;
        [(_medic getVariable ["ACME_bvmWalkMark", ""]) == "held", "not marked as moving"] call _check;
        [SAID isEqualTo ["You walk beside the litter and keep bagging."], str SAID] call _check;
    """, step)


def test_he_never_goes_over_the_litter_to_reach_his_side():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 0;
        for "_k" from 1 to 40 do {
            0.05 call _go;
            private _p = call _at;
            // the litter is about 0.3 to each side of the face and ends a hand's breadth behind it
            [!(abs (_p select 0) < 0.3 && {(_p select 1) < 0.3}), format ["he walks through the litter: %1", _p]] call _check;
        };
        [[call _at, -0.62, -0.10] call _near, str (call _at)] call _check;
        [M_ANIM == "ACME_BVM_Walk_A118_S_L", M_ANIM] call _check;
    """)


def test_steps_follow_the_litter_and_he_turns_round_only_when_it_has_really_turned_back():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        L_SPEED = -1.03; 0.8 call _go;
        [M_ANIM == "ACME_BVM_Walk_A118_B_L", "backing up a little he should step back: " + M_ANIM] call _check;
        L_SPEED = 1.27; 1 call _go;
        [M_ANIM == "ACME_BVM_Walk_A118_F_L" && {abs (0 call _way) < 1}, "a short way back turned him round"] call _check;
        L_SPEED = -1.03; 1.75 call _go;
        [!(call _ready), "he gives breaths while he turns round"] call _check;
        2 call _go;
        [M_ANIM == "ACME_BVM_Walk_B118_F" && {abs (180 call _way) < 1}, format ["feet first: %1 %2", M_ANIM, M_DIR]] call _check;
        [[call _at, -0.62, 0.10] call _near && {call _ready}, format ["feet first: %1", call _at]] call _check;
        L_SPEED = 0; 1 call _go;
        [M_ANIM == "ACME_BVM_Walk_B118_S", "standing: " + M_ANIM] call _check;
        L_SPEED = -3; 1 call _go;
        [M_ANIM == "ACME_BVM_Walk_B118_R", "at a jog: " + M_ANIM] call _check;
        [M_LOOP && {call _ready}, "lost on the way"] call _check;
    """)


def test_pushed_feet_first_from_the_start_he_turns_at_once():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = -1.1; 2.2 call _go;
        [M_ANIM == "ACME_BVM_Walk_B118_F" && {call _ready}, M_ANIM] call _check;
    """)


def test_he_goes_round_a_corner_with_it():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        for "_k" from 1 to 90 do {L_DIR = L_DIR + 1; 0.02 call _go;};
        0.6 call _go;
        [[call _at, -0.62, -0.10] call _near && {abs (L_DIR call _way) < 6}, format ["%1 %2", call _at, M_DIR]] call _check;
        [M_ANIM == "ACME_BVM_Walk_A118_F_L" && {call _ready}, M_ANIM] call _check;
    """)


def test_he_stays_on_the_side_he_is_on_and_a_tube_and_the_height_change_his_hands():
    run("""
        M_POS = [0.9, 0.1, 0]; "pull" call _offer; _medic call _wheels; L_SPEED = 1.27;
        _patient setVariable ["ACME_ETT_Inserted", true];
        2 call _go;
        [M_ANIM == "ACME_BVM_Walk_A118_AW_F" && {[call _at, 0.62, -0.10] call _near}, format ["%1 %2", M_ANIM, call _at]] call _check;
        L_MASK = [L_MASK select 0, L_MASK select 1, 0.96]; _patient setVariable ["ACME_ETT_Inserted", false];
        1 call _go;
        [M_ANIM == "ACME_BVM_Walk_A93_F", "two men carrying: " + M_ANIM] call _check;
        private _n = count PLAYED;
        // (between two heights he takes one and keeps it)
        for "_k" from 1 to 40 do {L_MASK set [2, 0.99 + 0.02 * (_k mod 2)]; 0.1 call _go;};
        [count PLAYED <= _n + 1, format ["his hands jump between two heights: %1", count PLAYED - _n]] call _check;
    """)


def test_parked_he_stays_beside_it_and_set_down_he_kneels_at_the_head_again():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        L_SPEED = 0; objNull call _wheels; 6 call _go;
        [M_LOOP && {call _ready} && {STARTED == 0}, "parked he should stay where he is"] call _check;
        [(_medic getVariable ["ACME_bvmWalkMark", ""]) == "parked", "compressions are still refused"] call _check;
        _medic call _wheels; ["pull" call _offer, "taken again"] call _check; L_SPEED = 1.27; 2 call _go;
        [M_LOOP && {(_medic getVariable ["ACME_bvmWalkMark", ""]) == "held"}, "not on his way again"] call _check;
        // from here on: lifted by its handles, then set down
        L_ON = objNull; L_CART = false; _litter setVariable ["acme_sked_lifted", true]; L_MASK set [2, 0.8]; 2 call _go;
        [M_ANIM == "ACME_BVM_Walk_A80_F_L", "a lifted SKED: " + M_ANIM] call _check;
        L_SPEED = 0; _litter setVariable ["acme_sked_lifted", false]; L_MASK set [2, 0.2]; 0.3 call _go;
        [M_ANIM == "AmovPercMstpSnonWnonDnon" && {!(call _ready)}, "his hands stay up in the air: " + M_ANIM] call _check;
        1 call _go;
        [STARTED == 1 && {!M_LOOP} && {!ENDED}, format ["he does not kneel down to go on: %1 %2", STARTED, ENDED]] call _check;
    """)


def test_whoever_set_it_down_still_stands_at_the_head():
    body = """
        L_LIFT = 0.65; L_MASK = [0,0,0.9]; "drag" call _offer; _litter setVariable ["acme_drag_by", _cart]; L_SPEED = 1; 3 call _go;
        L_PATH = {[[[0,0,0],[0,0,1],_cart,_cart]]};
        L_SPEED = 0; _litter setVariable ["acme_drag_by", objNull]; L_MASK set [2, 0.25]; 5 call _go;
        [M_LOOP && {STARTED == 0} && {!ENDED} && {({_x find "at the head" >= 0} count SAID) == 1}, format ["he waits: %1 %2 %3", M_LOOP, STARTED, SAID]] call _check;
        """
    run(body + """
        L_PATH = {[]}; 0.5 call _go;
        [!M_LOOP && {STARTED == 1} && {!ENDED}, "the place is free, he should go on there"] call _check;
    """)
    run(body + """
        START_OK = false; 9 call _go;
        [!M_LOOP && {STARTED == 1} && {ENDED} && {"Cannot reach the head from here." in SAID}, format ["he waits for ever: %1", SAID]] call _check;
    """)


def test_the_hint_and_a_failed_try_count_for_one_stop_only():
    run("""
        L_LIFT = 0.65; L_MASK = [0,0,0.9]; "drag" call _offer; _litter setVariable ["acme_drag_by", _cart]; L_SPEED = 1; 3 call _go;
        L_PATH = {[[[0,0,0],[0,0,1],_cart,_cart]]};
        for "_k" from 1 to 2 do {
            L_SPEED = 0; _litter setVariable ["acme_drag_by", objNull]; L_MASK set [2, 0.25]; 4 call _go;
            "drag" call _offer; _litter setVariable ["acme_drag_by", _cart]; L_MASK set [2, 0.9]; L_SPEED = 1; 3 call _go;
        };
        [({_x find "at the head" >= 0} count SAID) == 2, format ["the second time nothing is said: %1", SAID]] call _check;
    """)


def test_he_never_kneels_down_fixed_to_the_helper_of_a_glide():
    run("""
        L_MASK = [0,0,0.8]; _litter setVariable ["acme_sked_lifted", true]; "lift" call _offer; L_SPEED = 1; 3 call _go;
        // set down: the word comes first, then it glides down on an invisible helper
        L_SPEED = 0; _litter setVariable ["acme_sked_lifted", false]; L_ON = _cart; L_GLIDE = true; L_MASK set [2, 0.2]; 0.9 call _go;
        [M_LOOP && {STARTED == 0}, "he kneels while the litter still hangs on the helper"] call _check;
        L_ON = objNull; L_GLIDE = false; 0.8 call _go;
        [!M_LOOP && {STARTED == 1} && {!ENDED}, format ["and not after it either: %1", STARTED]] call _check;
    """)
    assert 'while {!isNull attachedTo _anchor && {!((attachedTo _anchor) isKindOf "ACME_GlideCarrier")}} do' in POSE


def test_a_litter_that_never_comes_to_rest_does_not_leave_him_standing_there():
    run("""
        L_MASK = [0,0,0.8]; _litter setVariable ["acme_sked_lifted", true]; "lift" call _offer; L_SPEED = 1; 3 call _go;
        L_SPEED = 0.6; _litter setVariable ["acme_sked_lifted", false]; L_MASK set [2, 0.2]; 5 call _go;
        [M_LOOP, "given up too soon"] call _check;
        3 call _go;
        [!M_LOOP && {ENDED} && {"Stopped: the casualty is being moved." in SAID}, str SAID] call _check;
    """)


def test_he_does_not_walk_on_when_the_bagging_is_over():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        ACM_breathing_BVM_LocalSession = []; 0.5 call _go;
        [!M_LOOP && {(_medic getVariable ["ACME_bvmPose", [1]]) isEqualTo []}, "he walks on by himself"] call _check;
    """)


def test_a_lift_from_the_ground_and_one_nobody_goes_through_with():
    run("""
        L_MASK = [0,0,0.2]; _litter setVariable ["acme_sked_lead", _cart]; L_LEAD = [0.8, -0.9, 0];
        ["lift" call _offer, "a lift"] call _check;
        0.4 call _go; _litter setVariable ["acme_sked_lifted", true];
        for "_k" from 1 to 25 do {L_MASK set [2, 0.2 + 0.0236 * _k]; 0.02 call _go;};
        L_SPEED = 1; 2 call _go;
        // (beside the one who leads: he turns with it)
        [M_ANIM == "ACME_BVM_Walk_A80_F" && {[call _at, 0.62, -0.10] call _near}, format ["%1 %2", M_ANIM, call _at]] call _check;
    """)
    run("""
        L_MASK = [0,0,0.2]; "lift" call _offer; 2.5 call _go;
        [M_LOOP && {STARTED == 0}, "given up too soon"] call _check;
        1.5 call _go;
        [STARTED == 1 && {!M_LOOP} && {!ENDED}, "he should go back to the head"] call _check;
    """)


def test_a_talon_taken_by_the_head_end_keeps_him_and_by_the_foot_end_alone_does_not():
    run("""
        L_LIFT = 0.65; L_MASK = [0,0,0.9];
        ["drag" call _offer, "a Talon by its handles"] call _check;
        _litter setVariable ["acme_drag_by", _cart]; L_SPEED = 1; 2 call _go;
        [M_ANIM == "ACME_BVM_Walk_A93_F_L", M_ANIM] call _check;
        ["carry" call _offer, "a second rescuer"] call _check; 1 call _go;
        [M_LOOP, "ended by the second rescuer"] call _check;
    """)
    run("""
        L_LIFT = 0.65; L_MASK = [0,0,0.3];
        "drag" call _offer; _litter setVariable ["acme_carry_footFirst", true]; _litter setVariable ["acme_drag_by", _cart]; 1 call _go;
        [!M_LOOP && {ENDED} && {"Stopped: the casualty is being moved." in SAID}, str SAID] call _check;
    """)


def test_what_ends_it_as_before():
    run("""
        {
            [!(_x call _offer), "he should not go along with: " + _x] call _check;
        } forEach ["mount", "unmount", "front", "transfer", "vehicle", "aceDrag", "aceCarry", "drag", ""];
        [!M_LOOP, "begun all the same"] call _check;
        ACME_bvm_walkBeside = false;
        [!("pull" call _offer), "switched off"] call _check;
        ACME_bvm_walkBeside = true; ACME_interventionAnimations = false;
        [!("pull" call _offer), "without poses"] call _check;
        ACME_interventionAnimations = true; ACM_breathing_BVM_LocalSession = [];
        [!("pull" call _offer), "nobody bags"] call _check;
        ACM_breathing_BVM_LocalSession = [_medic, _medic, 3];
        [!("pull" call _offer), "he bags somebody else"] call _check;
    """)


@pytest.mark.parametrize("what,said", [
    ("L_WALL = {[[[0,0,0],[0,0,1],_cart,_cart]]};", "there is no room beside the litter"),
    ("L_WET = true; L_FLOOR = -1.2;", "the water is too deep"),
    ("L_GROUND = {[]};", "there is no ground beside the litter"),
    ("L_SPEED = 7;", "too fast to keep up with"),
    ("L_MASK set [2, 1.9];", "you cannot reach the face from here"),
    ("L_UP = 0.5;", "you cannot reach the face from here"),
    ("M_POS = [50, 50, 0];", "you are too far from the casualty"),
    ("_patient setVariable [\"acme_sked_litter\", objNull];", "the casualty is being moved"),
])
def test_where_he_cannot_go_on(what, said):
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 4 call _go;
        private _pos = +M_POS; private _from = T_NOW;
        %s
        3 call _go;
        [!M_LOOP && {ENDED} && {(SAID findIf {(_x find "%s") >= 0}) >= 0}, format ["%%1 %%2", M_LOOP, SAID]] call _check;
        [count SAID == 2, "said more than once: " + str SAID] call _check;
        [M_ANIM == "AmovPercMstpSnonWnonDnon", "he is left in a walk: " + M_ANIM] call _check;
        [(_medic getVariable ["ACME_bvmPose", [1]]) isEqualTo [] && {isNil {_medic getVariable "ACME_bvmWalkMark"}}, "a state is left"] call _check;
    """ % (what, said))


def test_a_door_frame_passes_and_a_wall_leaves_him_where_he_had_room():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 4 call _go;
        L_WALL = {[[[0,0,0],[0,0,1],_cart,_cart]]}; 0.5 call _go; L_WALL = {[]}; 2 call _go;
        [M_LOOP, "a door frame ended it"] call _check;
        private _room = +M_POS;
        L_WALL = {[[[0,0,0],[0,0,1],_cart,_cart]]}; 2 call _go;
        [!M_LOOP && {(M_POS distance _room) < 0.35}, format ["left inside the wall, %1 m on", M_POS distance _room]] call _check;
    """)


@pytest.mark.parametrize("what", ["L_WALL", "L_LOW"])
def test_knocked_out_in_a_place_without_room_he_is_put_where_others_reach_him(what):
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 4 call _go;
        private _room = +M_POS;
        %s = {[[[0,0,0],[0,0,1],_cart,_cart]]}; 0.7 call _go;
        [M_LOOP, "ended before it happened"] call _check;
        M_ALIVE = false; [_medic, _patient, "end"] call ACME_fnc_bvmWalk;
        [(M_POS distance _room) < 0.35, format ["he lies in it, %%1 m on", M_POS distance _room]] call _check;
    """ % what)


def test_sandbags_and_crates_are_seen_too():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 4 call _go;
        L_LOW = {[[[0,0,0],[0,0,1],_cart,_cart]]}; 1.2 call _go; L_LOW = {[]}; 2 call _go;
        [M_LOOP, "a single crate ended it"] call _check;
        private _room = +M_POS;
        L_LOW = {[[[0,0,0],[0,0,1],_cart,_cart]]}; 3 call _go;
        [!M_LOOP && {(M_POS distance _room) < 0.35} && {"Stopped: there is no room beside the litter." in SAID}, format ["left standing in it, %1 m on", M_POS distance _room]] call _check;
    """)


@pytest.mark.parametrize("gone", ["M_ALIVE = false;", "M_LOCAL = false;", "M_SEAT = _cart;", '_medic setVariable ["ACE_isUnconscious", true];'])
def test_dead_knocked_out_or_seated_nothing_moves_him_any_more(gone):
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        %s
        private _sent = M_SENT; private _n = count PLAYED;
        0.5 call _go;
        [!M_LOOP && {M_SENT == _sent} && {count PLAYED == _n}, "still moved, or something played on him"] call _check;
    """ % gone)


def test_he_climbs_steps_and_slopes_with_his_feet_on_them():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        L_FLOOR = 0.2; L_MASK set [2, 1.37]; 0.5 call _go;
        [abs ((M_POS select 2) - 0.2) < 0.01, format ["his feet: %1", M_POS select 2]] call _check;
        [M_ANIM == "ACME_BVM_Walk_A118_F_L", M_ANIM] call _check;
    """)


@pytest.mark.parametrize("step", [0.05, 0.0167])
def test_on_stairs_and_slopes_his_feet_are_on_the_ground_all_the_way(step):
    # (stairs of 35 degrees up at a walk, a hill of 15 degrees down at a jog)
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        {
            _x params ["_speed", "_rise"];
            L_SPEED = _speed; private _y0 = L_MASK select 1; private _z0 = L_FLOOR; private _worst = 0;
            for "_k" from 1 to round (3 / T_STEP) do {
                L_FLOOR = _z0 + _rise * ((L_MASK select 1) + L_SPEED * T_STEP - _y0);
                L_MASK set [2, L_FLOOR + 1.17];
                T_STEP call _go;
                _worst = _worst max abs ((M_POS select 2) - L_FLOOR);
            };
            [_worst < 0.03, format ["his feet are %1 m off the ground at %2 m/s", _worst, _speed]] call _check;
            [M_LOOP && {call _ready}, "lost on the way"] call _check;
        } forEach [[1.27, 0.7], [3.4, -0.268]];
    """, step)


def test_a_face_a_little_low_or_high_on_a_hill_does_not_end_it():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        {L_MASK set [2, _x]; 4 call _go; [M_LOOP && {call _ready}, format ["ended with the face at %1 m: %2", _x, SAID]] call _check;} forEach [0.55, 1.45];
        L_MASK set [2, 1.65]; 4 call _go;
        [!M_LOOP, "nobody reaches that high"] call _check;
    """)


def test_past_the_edge_of_a_bridge_he_is_left_on_it():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        // the deck ends to his side further on
        private _end = (M_POS select 1) + 1;
        missionNamespace setVariable ["EDGE", _end];
        L_GROUND = {if ((M_POS select 1) > EDGE) then {[]} else {[[[0,0,L_FLOOR],[0,0,1],objNull,objNull]]}};
        4 call _go;
        [!M_LOOP && {(SAID findIf {(_x find "there is no ground") >= 0}) >= 0}, format ["%1", SAID]] call _check;
        [(M_POS select 1) < _end + 0.1, format ["left in the air %1 m past the edge", (M_POS select 1) - _end]] call _check;
    """)
    # let go by himself in that second: on the deck too
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        private _y = M_POS select 1; L_GROUND = {[]}; 0.5 call _go;
        [_medic, _patient, "end"] call ACME_fnc_bvmWalk;
        [(M_POS select 1) < _y + 0.3, format ["%1 m on", (M_POS select 1) - _y]] call _check;
    """)


def test_after_a_hang_he_is_on_the_hill_where_the_litter_is_now():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        // (the look for the ground finds it only between half a metre over his feet and 1.2 m under them)
        L_GROUND = {private _z = _w get "z"; if (L_FLOOR < _z + 0.5 && {L_FLOOR > _z - 1.2}) then {[[[0,0,L_FLOOR],[0,0,1],objNull,objNull]]} else {[]}};
        T_NOW = T_NOW + 2; L_MASK = L_MASK vectorAdd [0, 6, 1.6]; L_FLOOR = L_FLOOR + 1.6;
        2 call _go;
        [M_LOOP && {call _ready} && {abs ((M_POS select 2) - L_FLOOR) < 0.02}, format ["%1 at %2, ground %3", SAID, M_POS select 2, L_FLOOR]] call _check;
    """)


def test_at_four_frames_a_second_a_walk_is_still_a_walk():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 12 call _go;
        [M_LOOP && {"_F" in M_ANIM}, format ["%1 %2", M_ANIM, SAID]] call _check;
        L_SPEED = 4.2; 6 call _go;
        [M_LOOP, format ["%1", SAID]] call _check;
    """, 0.25)


def test_his_hands_do_not_flip_between_two_heights_on_uneven_ground():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        private _n = count PLAYED;
        // half a second to either side of the border between two heights, again and again
        for "_k" from 1 to 20 do {L_MASK set [2, [1.16, 1.06] select (_k mod 2)]; 0.5 call _go;};
        [count PLAYED <= _n + 1, format ["%1 changes in ten seconds", count PLAYED - _n]] call _check;
        L_MASK set [2, 1.06]; 1 call _go;
        [M_ANIM == "ACME_BVM_Walk_A106_F_L", M_ANIM] call _check;
    """)


def test_an_old_word_of_feet_first_does_not_turn_him_round():
    run("""
        _litter setVariable ["acme_carry_footFirst", true];
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 0.8 call _go;
        [((_medic getVariable "ACME_bvmWalk") get "lead") == 1, "he faces the feet"] call _check;
    """)
    run("""
        L_LIFT = 0.65; L_MASK = [0,0,0.9]; _litter setVariable ["acme_carry_footFirst", true]; _litter setVariable ["acme_carry_rear", _cart];
        "carry" call _offer; _litter setVariable ["acme_drag_by", _cart]; 0.4 call _go;
        [((_medic getVariable "ACME_bvmWalk") get "lead") == -1, "carried feet first he should face the feet"] call _check;
    """)


def test_on_a_parked_carrier_he_makes_room_for_compressions():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        L_SPEED = 0; objNull call _wheels; _patient setVariable ["ACM_circulation_CPR_Medic", _cart]; 3 call _go;
        [M_LOOP && {STARTED == 0}, "somebody at the other side is not in his way"] call _check;
        L_CPR = 0.4; 1 call _go;
        [!M_LOOP && {STARTED == 1} && {!ENDED}, "he should go behind the head"] call _check;
    """)
    # no way there: he stays, and does not try again and again
    run("""
        START_OK = false;
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        L_SPEED = 0; objNull call _wheels; _patient setVariable ["ACM_circulation_CPR_Medic", _cart]; L_CPR = 0.4; 8 call _go;
        [M_LOOP && {STARTED == 1} && {!ENDED} && {call _ready}, format ["%1 %2 %3", M_LOOP, STARTED, SAID]] call _check;
    """)


def test_moved_to_another_machine_nothing_of_it_stays_behind():
    run("""
        "pull" call _offer; _medic call _wheels; L_SPEED = 1.27; 3 call _go;
        M_LOCAL = false; 0.1 call _go; M_LOCAL = true;
        [!M_LOOP && {(_medic getVariable ["ACME_bvmPose", [1]]) isEqualTo []} && {isNil {_medic getVariable "ACME_bvmWalkMark"}}
            && {count (_medic getVariable "ACME_bvmWalk") == 0}, "a state is left"] call _check;
    """)


def test_every_move_and_gesture_the_script_can_ask_for_exists_with_its_file():
    made = dict(re.findall(r'class (ACME_BVM_Walk_\w+): ACME_BVM_Walk_Base \{ file = "\\acm_extended\\animations\\(\w+\.rtm)";', MOVES))
    # one who stands makes no steps to be heard, one who walks makes the game's own
    for line in MOVES.splitlines():
        if ": ACME_BVM_Walk_Base" in line:
            assert ("soundEnabled = 0;" in line) == bool(re.search(r"_S(_L)?:", line)), line
    want = ["ACME_BVM_Walk_%s%d%s_%s%s" % (k, h, a, g, l) for k in "AB" for h in (80, 93, 106, 118) for a in ("", "_AW") for g in "SFBR" for l in ("", "_L")]
    assert sorted(made) == sorted(want)
    for name, file in made.items():
        assert file == name.lower().replace("acme_bvm_walk", "acme_bvm_walk") + ".rtm" and (AE / "animations" / file).is_file(), name
    assert '#include "BvmWalkMoves.hpp"' in CONFIG and '#include "BvmWalkGestures.hpp"' in CONFIG
    squeeze = re.findall(r'class (ACME_BvmWalkSqueeze_\w+): ACME_BvmWalkSqueeze[RL] \{ file = "\\acm_extended\\animations\\(\w+\.rtm)";', GESTURES)
    assert sorted(n for n, _ in squeeze) == sorted("ACME_BvmWalkSqueeze_%s%s%s" % (k, a, l) for k in "AB" for a in ("", "_AW") for l in ("", "_L"))
    for _, file in squeeze:
        assert (AE / "animations" / file).is_file(), file
    for side in ("Right", "Left"):
        mask = re.search(r"ACME_BvmWalkFingers%s\[\] = \{(.*?)\};" % side[0], CONFIG).group(1)
        bones = re.findall(r'"(\w+)"', mask)
        # the fingers and nothing above them: the arm keeps the bag where the walk holds it
        assert len(bones) == 16 and all(b.startswith(side + "Hand") and b != side + "Hand" for b in bones)


def test_the_poses_and_the_script_use_the_same_place_and_bag_direction():
    tool = (ROOT / "tools/build_bvm_walk_poses.py").read_text(encoding="utf-8")
    fx, fy = map(float, re.search(r"FX, FY = ([\d.]+), (-[\d.]+)", tool).groups())
    assert float(re.search(r"#define SIDE_D ([\d.]+)", WALK).group(1)) == fx
    assert float(re.search(r"#define AHEAD_D ([\d.]+)", WALK).group(1)) == -fy
    heights = re.search(r"HEIGHTS = \(([^)]*)\)", tool).group(1)
    assert re.search(r"_better = _x;\};\n\s*\} forEach \[([^\]]*)\];", WALK.replace("\r", "")).group(1) == heights
    # his place goes by the middle of the mask as it is drawn: that far toward the chin from the eyes
    assert re.search(r"#define MASK_CHIN 0\.07\b", WALK) and "vectorAdd (_fwd vectorMultiply -MASK_CHIN);" in WALK
    assert re.search(r"\[0\.010, 0\.032, -0\.072\]", TICK) and "(_axis vectorMultiply 0.07)" in POSE
    bx, by = map(float, re.search(r"BAGWAY = \((-[\d.]+), (-[\d.]+)\)", tool).groups())
    # (the game's model axes are the pose files' turned half round)
    x, y = map(float, re.search(r'if \("walk" in _parts\) then \{\[\[([\d.]+), ([\d.]+), 0\]', TICK).groups())
    size = (bx * bx + by * by) ** 0.5
    assert abs(x + bx / size) < 0.002 and abs(y + by / size) < 0.002


def test_the_word_that_it_moves_asks_him_first_and_the_bagging_counts_him_as_there():
    block = MOVED[MOVED.index('["acme_patient_moving", {'):]
    block = block[:block.index("call CBA_fnc_addEventHandler;")]
    assert block.index('"offer", _kind] call ACME_fnc_bvmWalk') < block.index("[false] call ACM_core_fnc_setContinuousActionActive;")
    # compressions end as before, before anybody is asked
    assert block.index("ACM_circulation_CPR_Cancel") < block.index("ACME_fnc_bvmWalk")
    assert '== "walk") exitWith {(_st select 0) isEqualTo _patient && {[_medic, _patient, "ready"] call ACME_fnc_bvmWalk}};' in POSE
    assert 'if (_walkMark != "") then {_extraArgs set [5, getPosWorld _patient];};' in USE
    assert USE.index("private _walkMark") < USE.index("private _patientMoved")
    # no swap to compressions while it is on its way
    assert "'ACM_breathing_BVM_WalkMark', '']) == 'held') exitWith {false};" in USE
    assert "class bvmWalk {};" in CONFIG


def test_nothing_is_sent_every_frame():
    frame = WALK[WALK.index('if (_what isEqualTo "frame") exitWith {'):WALK.index("switch (_what) do {")]
    assert not re.search(r"setVariable \[[^;]*, true\];", frame) and "remoteExec" not in frame and "publicVariable" not in frame
    assert frame.count("CBA_fnc_globalEvent") == 1 and 'if (_gait != (_w get "state")' in frame
    # looks for the ground (what one can walk on, never up onto what stands beside the way) and for walls, five times a second
    # (and, once it has been set down, for somebody in his way to the head)
    assert frame.count("lineIntersectsSurfaces") == 4
    assert 'if (_now >= (_w get "groundAt")) then {' in frame and '_z0 + 0.5]' in frame
    assert '_w set ["groundAt", _now + ([0, 0.1] select (_hit isEqualTo [] || {_hit param [1, true]}))];' in frame
    # who joined meanwhile is told his steps with each breath, and plays them only where he is shown in others
    assert '["ACME_poseMove", [_medic, _steps, 0.1, true]] call CBA_fnc_globalEvent;' in POSE
    assert "if (_ifOther && {(toLowerANSI animationState _unit) == toLowerANSI _state}) exitWith {};" in FREE
    assert frame.index('if (_now < (_w get "lookAt")) exitWith {};') < frame.rindex("lineIntersectsSurfaces")


def test_the_walking_poses_shove_nobody():
    """The default shape of a pose is a standing man with a rifle held out: over the casualty it pushed the medic away."""
    base = MOVES[MOVES.index("class ACME_BVM_Walk_Base"):].split("};", 1)[0] + MOVES[MOVES.index("class ACME_BVM_Walk_Base"):].split("};", 2)[1]
    assert 'collisionShape = "A3\\Anims_F\\Data\\Geom\\Sdr\\geom_empty.p3d";' in base
    assert MOVES.count("collisionShape") == 1
