"""Head look during CPR and the BVM (2026-11-27): "fix the CPR animation not allowing my head to move. this should
be the same for the BVM animation" / "the head should be free moving by default".

Arma takes all look control from a player attached with attachTo, and the poses attach the provider to the
casualty. Measured in game the same day: a free provider at the compression place is pushed 0.7 m out of the
casualty's shape in 2 s with collision on, and drifts 1 mm in 20 s with collision between the two off. So a posed
provider is let go and held without the attachment (ACME_fnc_poseFreeWatch), and attached again before any pose
code moves him (ACME_fnc_poseReattach). Static pins of the source text; the behaviour is checked in game.

The walk to the casualty is here too: the game's own walk loop dropped a held provider back to a stand after a
frame (he slid there standing, measured), so the walk and crawl are states of the mod without actions."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WATCH = (ROOT / "addons/acm_extended/functions/fn_poseFreeWatch.sqf").read_text(encoding="utf-8")
BACK = (ROOT / "addons/acm_extended/functions/fn_poseReattach.sqf").read_text(encoding="utf-8")
POST = (ROOT / "addons/acm_extended/functions/fn_postInit.sqf").read_text(encoding="utf-8")
REG = (ROOT / "addons/acm_extended/functions/fn_registerPoseFreeRuntime.sqf").read_text(encoding="utf-8")
CONFIG = (ROOT / "addons/acm_extended/config.cpp").read_text(encoding="utf-8")
SETTINGS = (ROOT / "addons/acm_extended/XEH_settings.hpp").read_text(encoding="utf-8")
BVM = (ROOT / "addons/acm_extended/functions/fn_bvmPose.sqf").read_text(encoding="utf-8")
CPR = (ROOT / "addons/circulation/functions/fnc_beginCPR.sqf").read_text(encoding="utf-8")
MOVES = (ROOT / "addons/circulation/CfgMoves.hpp").read_text(encoding="utf-8")


def test_registered_and_run_every_frame_on_machines_with_a_player():
    assert "class poseFreeWatch {};" in CONFIG
    assert "class poseReattach {};" in CONFIG
    assert "class registerPoseFreeRuntime {};" in CONFIG
    assert "call ACME_fnc_registerPoseFreeRuntime;" in POST
    assert "ACME_poseFreePFH = [{call ACME_fnc_poseFreeWatch}, 0, []] call CBA_fnc_addPerFrameHandler;" in REG
    assert 'if (hasInterface && {isNil "ACME_poseFreePFH"}) then {' in REG
    assert '"ACME_pose_freeLook"' in SETTINGS


def test_collision_is_switched_where_each_of_the_two_is_local():
    # the event is registered on every machine (the casualty may be the server's), before the interface check
    assert REG.index('ACME_poseCollisionEH = ["ACME_poseCollision", {') < REG.index('if (hasInterface && {isNil "ACME_poseFreePFH"}) then {')
    assert "if (_on) then {_a enableCollisionWith _b;} else {_a disableCollisionWith _b;};" in REG
    assert "_medic disableCollisionWith _other;" in WATCH
    assert '["ACME_poseCollision", [_other, _medic, false], _other] call CBA_fnc_targetEvent;' in WATCH
    assert "_medic enableCollisionWith _other;" in WATCH
    assert '["ACME_poseCollision", [_other, _medic, true], _other] call CBA_fnc_targetEvent;' in WATCH


def test_only_the_controlled_player_in_a_loop_or_hold_that_has_stopped_moving():
    assert "private _medic = call ACME_fnc_controlledProvider;" in WATCH
    assert "if (isNull _medic || {!local _medic}) exitWith {};" in WATCH
    assert '_marked = ((_anim select [0, 8]) in ["acme_cpr", "acme_bvm"]) && {!("in" in _parts)} && {!("out" in _parts)};' in WATCH
    assert "if (isNull _anchor || {!_marked} || {!isPlayer _medic}) exitWith {" in WATCH
    assert "if (_now < (_track select 4) + POSE_FREE_STEADY) exitWith {};" in WATCH
    assert "#define POSE_FREE_STEADY 0.6" in WATCH


def test_let_go_keeps_the_place_and_remembers_the_way_back():
    free = WATCH.index("_medic disableCollisionWith _other;")
    assert WATCH.index("detach _medic;", free) < WATCH.index("_medic setPosWorld _pos;", free)
    assert '_medic setVariable ["ACME_poseFree", [_anchor, _offset, _relDir, _pos, _dir, _anchorPos, getDir _anchor, -1], false];' in WATCH
    # displaced or turned: put back; what he was attached to moves: attached again
    # (B435: only across the ground; his height is the game's)
    assert "if (!_refuse && {(_at distance2D _pos) > POSE_FREE_POS_TOL}) then {" in WATCH
    assert "_medic setPosWorld [_pos select 0, _pos select 1, _at select 2];" in WATCH
    assert "if (([getDir _medic, _dir] call _fnc_angle) > POSE_FREE_DIR_TOL) then {_medic setDir _dir;};" in WATCH
    assert "[_medic] call ACME_fnc_poseReattach;" in WATCH


def test_b435_no_fight_with_the_ground():
    # "when we are doing CPR or BVM on a casualty on the ground, sometimes we vibrate or bounce" (2026-12-11):
    # never put back up or down every frame against the game's own ground height
    hold = WATCH[WATCH.index("// ---- held free"):WATCH.index("// ---- attached by the pose code")]
    assert "_medic setPosWorld _pos;" not in hold
    assert "private _refuse = abs ((_at select 2) - (_pos select 2)) > POSE_FREE_Z_TOL;" in hold
    assert "if (count _fights > POSE_FREE_FIGHT_MAX) then {_refuse = true;}" in hold
    # a refused place stays attached and is not let go again until the place or the casualty changes
    assert hold.index("if (_refuse) exitWith {") < hold.index("_medic setDir _dir;")
    assert '_medic setVariable ["ACME_poseFreeRefused", [_anchor, _offset], false];' in hold
    let_go = WATCH[WATCH.index("// ---- attached by the pose code"):]
    assert "if (_refused isNotEqualTo []) exitWith {};" in let_go
    # let go only where the ground under him is at his height
    assert let_go.index("if (abs ((_feet select 2) - _ground) > POSE_FREE_Z_TOL) exitWith {") < let_go.index("detach _medic;")
    assert "#define POSE_FREE_Z_TOL 0.03" in WATCH


def test_free_on_a_litter_too_but_not_inside_a_vehicle():
    # Talon II, measured in game: a free provider beside the litter is not pushed, with collision on or off
    assert 'if (!(_anchor isKindOf "CAManBase") && {_anchor isKindOf "LandVehicle" || {_anchor isKindOf "Air"} || {_anchor isKindOf "Ship"}}) exitWith {};' in WATCH
    assert "if (!isNull _other) then {" in WATCH


def test_reattach_puts_him_back_where_the_pose_code_had_him():
    assert '_free params ["_anchor", "_offset", "_relDir"];' in BACK
    assert BACK.count("_medic attachTo [_anchor, _offset];") == 2
    assert BACK.count("_medic setDir _relDir;") == 2
    assert '_medic setVariable ["ACME_poseFree", [], false];' in BACK


def test_pose_code_attaches_him_again_before_it_moves_him():
    assert BVM.index("[_medic] call ACME_fnc_poseReattach;") < BVM.index("switch (_what) do {")
    mask = BVM.index("if (!isNull _mask &&")
    correction = BVM.index("private _off = _w distance _here;", mask)
    reattach = BVM.index("[_medic] call ACME_fnc_poseReattach;", correction)
    anchored = BVM.index("if ((attachedTo _medic) isEqualTo _anchor)", reattach)
    assert anchored < BVM.index("_args set [11, [_from, _to", correction)
    assert CPR.index("[_medic] call ACME_fnc_poseReattach;") < CPR.index("private _reserved = _patient getVariable [QGVAR(CPR_Medic), objNull];")
    stop = CPR.index("private _started = (_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch;")
    assert stop < CPR.index("if (local _medic) then {[_medic] call ACME_fnc_poseReattach;};", stop) < CPR.index("private _keepAnchor = attachedTo _medic;")


def test_walk_and_crawl_are_states_without_actions():
    assert "class ACME_WalkIn: AmovPercMwlkSnonWnonDf {" in MOVES
    assert "class ACME_CrawlIn: AmovPpneMrunSnonWnonDf {" in MOVES
    for name in ("ACME_WalkIn", "ACME_CrawlIn"):
        body = MOVES[MOVES.index("class " + name + ":"):]
        body = body[:body.index("};") + 2]
        assert 'actions = "NoActions";' in body
    assert '#define CPR_WALK_MOVE "ACME_WalkIn"' in CPR
    assert '#define WALK_ANIM "ACME_WalkIn"' in BVM
    assert '#define CRAWL_ANIM "ACME_CrawlIn"' in BVM


def test_hold_keeps_his_direction_tightly():
    # (the poses' own look settings are pinned in test_b408_look_gait_rifle_oxygen.py: the view is a camera now)
    assert "ACME_Look" not in MOVES
    assert "#define POSE_FREE_DIR_TOL 0.05" in WATCH


def test_review_of_abnormal_ends_20261127():
    cleanup = (ROOT / "addons/circulation/functions/fnc_cprCleanupLocal.sqf").read_text(encoding="utf-8")
    retire = (ROOT / "addons/circulation/functions/fnc_cprRetireAnimLocal.sqf").read_text(encoding="utf-8")
    runtime = (ROOT / "addons/circulation/functions/fnc_registerCPRRuntime.sqf").read_text(encoding="utf-8")
    # a casualty deleted on a litter: the provider is let go of the litter
    assert "private _onAnchor = !isNull _anchor && {(attachedTo _medic) isEqualTo _anchor};" in cleanup
    # a provider who arrives on another machine still attached and in the pose
    assert "if (isNull _held && {local _unit} && {!isNull attachedTo _unit}) then {" in retire
    # the player leaves the unit: attached again, cleaned up, out of the loop
    assert runtime.index("[_old] call ACME_fnc_poseReattach;") < runtime.index("_session call FUNC(cprCleanupLocal);")
    # the watcher: the unit the player left, a hold switched off, a long outside move, collision only back when clear
    assert 'if (!isNull _prev && {(_prev getVariable ["ACME_poseFree", []]) isNotEqualTo []}) then {[_prev] call ACME_fnc_poseReattach;};' in WATCH
    assert 'if !(missionNamespace getVariable ["ACME_pose_freeLook", true]) exitWith {[_medic] call ACME_fnc_poseReattach;};' in WATCH
    assert "if (((getPosWorld _medic) distance _pos) > POSE_FREE_GONE) exitWith {" in WATCH
    assert "{_now > _endedAt + POSE_FREE_COLLISION_MAX && {(_medic distance2D _other) > POSE_FREE_COLLISION_FAR}}" in WATCH
    # two providers: nothing is decided before the compressions have started
    assert "if ((_cprChanged || _bvmChanged) && {(_medic getVariable [QGVAR(CPR_StartedEpoch), -1]) == _epoch}) then {" in CPR
    # the casualty moved away, a carried litter, a lost start in multiplayer
    assert "private _patientMoved = _notInVehicle" in CPR
    assert "CPR not started: the patient is being carried. Put the litter down first." in CPR
    assert 'missionNamespace setVariable ["ACME_cprStartNext", CBA_missionTime + 0.5];' in CPR
    for name in ("fnc_canDrag.sqf", "fnc_canCarry.sqf"):
        text = (ROOT / "addons/core/overrides" / name).read_text(encoding="utf-8")
        assert "call EFUNC(circulation,cprSessionValid)" in text and "call EFUNC(breathing,bvmSessionValid)" in text
