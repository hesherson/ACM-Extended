"""CPR start, terrain and walk-in (2026-11-27): "starting CPR is unreliable at times ... if the person has no vest
on. also sometimes depending on the terrain" and "not make the person glide into place ... show an animation of them
walking instead". Static pins of the source text; the behaviour itself is checked in game."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CPR = (ROOT / "addons/circulation/functions/fnc_beginCPR.sqf").read_text(encoding="utf-8")
SPOT = (ROOT / "addons/circulation/functions/fnc_cprSpot.sqf").read_text(encoding="utf-8")
STOP = (ROOT / "addons/acm_extended/functions/fn_headElevateStop.sqf").read_text(encoding="utf-8")
CLEAN = (ROOT / "addons/circulation/functions/fnc_cprCleanupLocal.sqf").read_text(encoding="utf-8")


def test_owner_waits_for_the_episode_instead_of_dropping_the_lower_request():
    assert '["_cprWaited", false, [false]]' in STOP
    assert 'if (_cprEpoch >= 0 && {!_cprEpisodeHere || _cprLowerBusy}) exitWith {' in STOP
    assert '"ACME_cprLowerWait"' in STOP
    assert 'CBA_fnc_waitUntilAndExecute' in STOP
    assert '(_this + [true]) call ACME_fnc_headElevateStop;' in STOP
    # a replaced episode or a waited request still gives up
    assert 'if (_cprWaited || {(_medic getVariable ["ACM_circulation_CPR_Epoch", -1]) > _cprEpoch}) exitWith {};' in STOP


def test_provider_retries_sooner_and_says_why_a_start_failed():
    assert 'private _lowerRetryAt = CBA_missionTime + 0.25;' in CPR
    assert 'private _lowerRetries = 4;' in CPR
    assert 'ACEGVAR(medical_gui,pendingReopen) = false;' in CPR.split('ACME_fnc_resusRequest')[1][:200]
    assert 'CPR not started: too far from the patient.' in CPR
    assert 'CPR could not start: the patient could not be laid flat. Try again.' in CPR
    assert 'closeDialog 0;' in CPR and 'private _dialogOpen = dialog && {!_dialogGrace};' in CPR and '|| _lowerTimedOut || _dialogOpen' in CPR


def test_place_ignores_terrain_and_takes_its_height_from_the_casualty():
    assert '_pos set [2, _medicPos select 2];' not in SPOT
    assert '#define CPR_MAX_STEP 0.25' in SPOT
    assert 'private _authored = (_sternum select 2) - _bedGround;' in SPOT
    assert "if ((_hits findIf {!isNull (_x select 2)}) >= 0) exitWith {[]};" in SPOT
    assert '_to set [2, _from select 2];' not in CPR


def test_walk_to_the_place_then_turn_and_kneel():
    for macro in ('#define CPR_WALK_MIN 0.5', '#define CPR_WALK_SPEED 1.95', '#define CPR_WALK_MOVE "ACME_WalkIn"',
                  '#define CPR_SHUFFLE_TIME 0.4', '#define CPR_TURN_TIME 0.3'):
        assert macro in CPR
    assert 'if (_alignMode == "walk") exitWith {' in CPR
    # (2026-11-28: blended in, and crouched when he was crouched)
    assert '["ACME_poseMove", [_medic, [CPR_WALK_MOVE, CPR_CROUCH_MOVE] select _crouched]] call CBA_fnc_globalEvent;' in CPR
    assert 'if ((_medic getVariable [QGVAR(CPR_Align), []]) isNotEqualTo []) exitWith {};' in CPR
    # the attachment is still made twice, and the hand-overs keep their paths
    assert CPR.count('_medic attachTo [_anchor, _from];') == 2
    assert 'if (_notInVehicle && {_fromBVM isEqualTo []}) then {' in CPR


def test_cleanup_takes_a_walking_provider_out_of_the_walk():
    assert '(_walk param [7, ""]) isEqualTo "walk"' in CLEAN
    assert '[QACEGVAR(common,switchMove), [_medic, ["AmovPercMstpSnonWnonDnon", "AmovPknlMstpSnonWnonDnon"] select (_walk param [12, false])]] call CBA_fnc_globalEvent;' in CLEAN
