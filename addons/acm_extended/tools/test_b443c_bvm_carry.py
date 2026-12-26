"""B443c (2026-12-13), mavis: "sometimes i cannot initiate the BVM" and "the dual litter carry also doesn't work. it
doesn't lift the patient on both sides to look like we're actually carrying him, doesn't allow us to drag him in unison
and sometimes leaves the patient behind as well".

What is checked here is what the files say; how it moves was judged in game (the B443c probe)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EXT = ROOT / "addons/acm_extended/functions"
BR = ROOT / "addons/breathing/functions"
SKED = ROOT / "addons/acme_sked_ace/functions"


def code(path):
    text = Path(path).read_text(encoding="utf-8")
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return "\n".join(line.split("//")[0] for line in text.splitlines())


# ---- BVM ----
def test_own_stale_reservation_does_not_hide_the_bvm_action():
    s = code(BR / "fnc_canUseBVM.sqf")
    own = s.index("private _ownStale")
    gate = s.index("if (!_inProgress && {!_ownStale}")
    assert own < gate
    assert "BVM_LocalSession" in s[own:gate] and "ContinuousAction_Active" in s[own:gate]
    assert "_reservedBy isEqualTo _medic" in s[own:gate] and "local _medic" in s[own:gate]


def test_single_player_start_releases_his_own_old_reservation():
    s = code(BR / "fnc_useBVM.sqf")
    gate = s.index("if (_grant isEqualTo [] && {!(_reserved isEqualTo _medic")
    release = s.index("call FUNC(bvmRelease);")
    assert gate < release


def test_owner_retires_the_same_providers_activated_row_on_a_new_ask():
    s = code(EXT / "fn_resusCommit.sqf")
    claim = s.index('if (_op == "claim") exitWith {')
    retire = s.index("{(_row select 0) isEqualTo _medic} && {(_row select 1) != _token} && {_row select 7}", claim)
    old_valid = s.index("_oldValid = !isNull _oldMedic", claim)
    assert retire < old_valid
    legacy = s.index("private _legacyValid", claim)
    exempt = s.index("if (_legacyValid && {_legacy isEqualTo _medic} && {count _row != 11})", claim)
    accepted = s.index("private _accepted", claim)
    assert legacy < exempt < accepted


def test_cleanup_clears_his_bagging_flag_only_for_his_own_session():
    s = code(BR / "fnc_bvmCleanupLocal.sqf")
    leave = s.index("exitWith {false};")
    clear = s.index("_medic setVariable [QGVAR(isUsingBVM), false, true];")
    assert leave < clear


def test_he_is_marked_as_bagging_from_the_start_to_the_end_of_his_session():
    """The mark followed the casualty's provider field, which another machine sets a moment later: on a server it stayed off."""
    s = code(BR / "fnc_useBVM.sqf")
    marks = [line.strip() for line in s.splitlines() if "QGVAR(isUsingBVM)" in line]
    assert marks == ["_medic setVariable [QGVAR(isUsingBVM), true, true];"]
    assert s.index("GVAR(BVM_LocalSession) = [_medic, _patient, _epoch];") < s.index(marks[0])


# ---- two-person carry ----
def test_foot_end_starts_at_carry_height():
    s = code(SKED / "fn_carrySrvBegin.sqf")
    assert '_litter setVariable ["acme_carry_liftLevel",0.4,true];' in s
    assert '"acme_carry_liftLevel",0,' not in s


def test_foot_end_margin_wider():
    s = code(SKED / "fn_carryRearLocal.sqf")
    assert "_stretch > 1.6 || {_stretch < -2.0}" in s


def test_side_follower_walks_off_only_far_away():
    s = code(SKED / "fn_bearerLocal.sqf")
    assert "[3.5, 8] select" in s


def test_no_lift_or_drag_while_he_hangs_on_another_litter():
    for f, name in (("fn_canSideLift.sqf", "_litter"), ("fn_canLift.sqf", "_litter"), ("fn_dragCan.sqf", "_target")):
        s = code(SKED / f)
        assert '!(_pt getVariable ["acme_sked_loading", false])' in s, f
        assert "(attachedTo _pt) isEqualTo %s" % name in s, f


def lock_block(s, start):
    i = s.index(start)
    return s[i:i + 4600]


def test_locked_bearers_make_nothing_and_publish_nothing():
    for f, start in (("fn_bearerLocal.sqf", 'if (missionNamespace getVariable ["acme_sked_bearerLock", true]'),
                     ("fn_carryRearLocal.sqf", "private _logic = attachedTo _litter;")):
        b = lock_block(code(SKED / f), start)
        for bad in ("createVehicle", "createUnit", "createSimpleObject", "publicVariable", "remoteExec"):
            assert bad not in b, (f, bad)
        assert not re.search(r"setVariable \[[^\]]*,\s*true\]", b), f
        # (the side bearer is moved every frame, the foot end rides on the drag's carrier)
        assert ("setVelocityTransformation [" if f == "fn_bearerLocal.sqf" else "attachTo [") in b and "playMoveNow" in b, f


def test_locked_bearers_let_go_free():
    s = code(SKED / "fn_bearerRelease.sqf")
    stands = ('if (alive _unit && {isNull objectParent _unit} && {stance _unit != "PRONE"} && {!(_unit getVariable ["ACE_isUnconscious", false])}) '
              'then {_unit playMoveNow "AmovPercMstpSnonWnonDnon";};')
    # one who was knocked out, got into a vehicle or lay down plays nothing
    assert "detach _unit" in s and stands in s
    s = code(SKED / "fn_carryRearStop.sqf")
    det = s.index('if ((attachedTo _unit) getVariable ["acme_drag_carrier", false]) then {detach _unit;};')
    assert det < s.index('"forceWalk", "acme_carry", false') and stands in s


def test_locked_foot_bearer_skips_the_rubber_band():
    s = code(SKED / "fn_carryRearLocal.sqf")
    # (rides on the drag's carrier, which turns with the litter: x11e, on the first one he swung round with him)
    assert "_unit attachTo [_logic, _off];" in s and "-0.5 * _h" in s
    assert s.index("if (_rode) exitWith {};") < s.index("call acme_sked_fnc_carryBand;")
    # a band from before he rode is taken off him as he starts to
    ride = s.index("_unit attachTo [_logic, _off];")
    assert ride < s.index("[_unit] call acme_sked_fnc_carryBandEnd;", ride) < s.index("_rode = true;")


# ---- wheeled carrier ----
def test_drag_carrier_is_born_on_what_it_carries():
    # every kind of thing: born at the medic's feet, what it carries jumps there and back on other players' screens
    s = code(SKED / "fn_dragLocal.sqf")
    made = s.index('createUnit ["ACME_DragCarrier"')
    born = s.index('_carrier setPosWorld getPosWorld _body;')
    fixed = s.index('_body attachTo [_carrier, [0, 0, 0]];')
    assert made < born < fixed
    assert 'createUnit ["ACME_DragCarrier", ASLToAGL getPosASL _body' in s and "if (" not in s[made:born]
    assert "getPosWorld _unit" not in s[made:fixed]


# ---- semi-Fowler's ----
CORE = ROOT / "addons/core/overrides"


def test_no_semi_fowler_lift_on_a_litter_or_while_laid_on_one():
    s = code(EXT / "fn_headElevApplyTilt.sqf")
    guard = s.index('{!isNull (_patient getVariable ["acme_sked_placing", objNull])}) exitWith {false};')
    assert guard < s.index('"ACME_HeadElevPatientGrab"')
    assert "!isNull attachedTo _patient" in s[:guard]


def test_resume_waits_while_laid_and_ends_on_the_litter():
    s = code(EXT / "fn_headElevTryResume.sqf")
    wait = s.index('if (!isNull (_patient getVariable ["acme_sked_placing", objNull])')
    end = s.index('if (!isNull attachedTo _patient || {!isNull (_patient getVariable ["acme_sked_litter", objNull])}) exitWith {')
    assert wait < end < s.index("call ACME_fnc_headElevResume;")


def test_after_ragdoll_hold_not_on_anything():
    s = code(CORE / "fnc_applyAnimAfterRagdoll.sqf")
    hold = s.index('_unit switchMove "ACME_HeadElevPatientHold";')
    assert 'isNull attachedTo _unit} && {isNull (_unit getVariable ["acme_sked_placing", objNull])}' in s[s.rindex("if (", 0, hold):hold]


# ---- wheeled carrier sound ----
def test_cart_sound_rolls_with_its_stand_in():
    s = code(SKED / "fn_cartSoundLocal.sqf")
    assert 'private _shown = _cart getVariable ["acme_cart_shown", objNull];' in s
    assert "([_shown, _cart] select (isNull _shown)) modelToWorldVisualWorld _axle" in s
    assert "{!isObjectHidden _cart || {!isNull _shown}}" in s


def test_stand_in_gets_no_drag_scrape():
    s = code(SKED / "fn_dragSoundLocal.sqf")
    assert '{_thing isKindOf "ACME_WheeledLitterCarrier_Shown"}) exitWith {};' in s


# ---- team lift right click ----
def test_bearer_right_click_sets_down_or_lets_go():
    x = code(ROOT / "addons/acme_sked_ace/XEH_postInit.sqf")
    assert '["MouseButtonDown", {_this call acme_sked_cancelClick}] call CBA_fnc_addDisplayHandler;' in x
    rmb = x[x.index("acme_sked_cancelClick = {"):x.index("{_this call acme_sked_cancelClick}")]
    team = rmb[rmb.index('private _held = _unit getVariable ["acme_sked_bearing",objNull];'):]
    assert '_display setVariable ["ACME_cancelMouseUp",true];' in team
    assert "call acme_sked_fnc_setDown;} else {[_unit] call acme_sked_fnc_letGo;}" in team
    # one path: drag, foot end and Lift in Front still there
    # (the foot end's right click sets the litter down for both: fn_request.sqf "carryRearDown")
    assert "acme_sked_fnc_dragStop" in rmb and '"carryRearDown"' in rmb and '"frontPlace"' in rmb
    s = code(SKED / "fn_bearerLocal.sqf")
    assert '[_lift, _hint] call ace_interaction_fnc_showMouseHint;' in s
    assert "displayAddEventHandler" not in s
    assert "hideMouseHint" in code(SKED / "fn_bearerRelease.sqf")


def test_no_self_menu_set_down_for_team_lift():
    c = (ROOT / "addons/acme_sked_ace/config.cpp").read_text(encoding="utf-8")
    assert "class acme_sked_setDown" not in c and "class acme_sked_letGo" not in c and "class acme_carry_letGo" not in c


def test_foot_end_has_the_set_down_hint():
    assert '["", "Set down"] call ace_interaction_fnc_showMouseHint;' in code(SKED / "fn_carryRearLocal.sqf")
    assert "hideMouseHint" in code(SKED / "fn_carryRearStop.sqf")
