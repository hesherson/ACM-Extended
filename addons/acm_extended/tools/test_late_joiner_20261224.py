"""v1.4.1.2: a player who joins late sees the strapped casualties on their litters, 2026-12-24.

The game starts a fall of its own on the joining machine for every incapacitated man; one who is fixed on a litter never
gets out of it there. His own machine ends that state while the straps hold him (measured in game with four machines:
tools/qa/missions/mp/late_joiner.VR). The mod's own code runs here in SQF-VM; units are namespaces.
"""
import re

import pytest

from test_second_search_20261224 import source
from test_owner_changes_20261224 import body
from test_menu_death_lifecycle import execute


@pytest.mark.parametrize("unconscious,state,attached,pose,ended", [
    (True, "INCAPACITATED", True, "acme_litter_talon", True),
    (False, "INCAPACITATED", True, "acme_litter_talon", False),   # awake for ACE: nothing to give back later
    (True, "HEALTHY", True, "acme_litter_talon", False),          # another player's join has seen to it already
    (True, "INCAPACITATED", False, "acme_litter_talon", False),   # not on the litter yet: he would stand up
    (True, "INCAPACITATED", True, "", False),                     # released, or being loaded into a vehicle
])
def test_his_own_machine_ends_the_fall_only_under_the_straps(unconscious, state, attached, pose, ended):
    code = body("acme_sked_ace/functions/fn_endFall.sqf")
    code = code.replace("lifeState _patient", "_state").replace("attachedTo _patient", "_on").replace("isNull _on", "(_on isEqualTo objNull)")
    code = re.sub(r"_patient setUnconscious (\w+);", r"_native pushBack \1;", code)
    assert "_native pushBack false;" in code
    execute(f"""
        private _state = "{state}"; private _native = []; private _posed = [];
        private _on = {"uiNamespace" if attached else "objNull"};
        acme_sked_fnc_securedPose = {{"{pose}"}};
        ace_common_fnc_doAnimation = {{_posed pushBack (_this select [1, 3]);}};
        _patient setVariable ["ACE_isUnconscious", {str(unconscious).lower()}];
        _patient setVariable ["acme_sked_deferredFall", false];
        [_patient] call {{ {code} }};
        [_native isEqualTo {"[false]" if ended else "[]"}, str _native] call _check;
        [(_patient getVariable ["acme_sked_deferredFall", false]) isEqualTo {str(ended).lower()}, "the state comes back when he is released"] call _check;
        [(_patient getVariable ["ACE_isUnconscious", false]) isEqualTo {str(unconscious).lower()}, "nothing medical changes"] call _check;
        [count _posed == {int(ended)}, str _posed] call _check;
        [{str(not ended).lower()} || {{(_posed select 0) isEqualTo ["unconscious", 2, true]}}, "he keeps the pose he is in"] call _check;
    """)


@pytest.mark.parametrize("flag,unconscious,seat,native,seated,settle", [
    (True, True, False, 1, 0, 15), (True, True, True, 0, 1, 0), (True, False, False, 0, 0, 0), (False, True, False, 0, 0, 0),
])
def test_the_fall_comes_back_on_release_and_in_a_seat(flag, unconscious, seat, native, seated, settle):
    """In a seat ACE has already taken him for awake: its own function gives him the slumped pose, and his seat is locked."""
    code = body("acme_sked_ace/functions/fn_resumeFall.sqf")
    code = code.replace("isNull objectParent _patient", "!_seat").replace("isNull objNull", "!_seat").replace("(objNull isEqualTo objNull)", "!_seat")
    code = code.replace("_patient setUnconscious true;", "_native = _native + 1;")
    assert "!_seat" in code and "_native" in code
    execute(f"""
        private _serverNow = 10; private _seat = {str(seat).lower()}; private _native = 0; private _seated = 0; private _locks = 0;
        ace_medical_engine_fnc_setUnconsciousAnim = {{if (_this select 1) then {{_seated = _seated + 1;}};}};
        CBA_fnc_targetEvent = {{if ((_this select 0) == "acme_sked_lockSeat") then {{_locks = _locks + 1;}};}};
        _patient setVariable ["ACE_isUnconscious", {str(unconscious).lower()}];
        _patient setVariable ["acme_sked_deferredFall", {str(flag).lower()}]; _patient setVariable ["acme_sked_fallUntil", 0];
        [_patient] call {{ {code} }};
        [[_native, _seated, _locks] isEqualTo [{native}, {seated}, {seated}], str [_native, _seated, _locks]] call _check;
        [(_patient getVariable ["acme_sked_fallUntil", 0]) == {settle}, "not strapped again before he lies still"] call _check;
    """)


def test_who_looks_for_the_held_back_fall():
    assert 'getVariable ["acme_sked_deferredFall", false]' in source("core/overrides/fnc_isAwake.sqf")
    post = source("acme_sked_ace/XEH_postInit.sqf")
    seat = post[post.index('["CAManBase", "GetInMan", {'):post.index('["CAManBase", "GetOutMan", {')]
    assert seat.index("call acme_sked_fnc_resumeFall;") < seat.index('if (isNull (_unit getVariable ["acme_sked_litter", objNull])) exitWith {};')
    lock = post[post.index('["acme_sked_lockSeat", {'):][:420]
    assert "local objectParent _patient" in lock and "call ace_medical_engine_fnc_lockUnconsciousSeat;" in lock
    # copied to a new body at respawn: he would count as unconscious there
    assert '"acme_sked_deferredFall"' in source("acm_extended/functions/fn_registerRhythmLifecycleRuntime.sqf")


def between(path, start, end):
    text = source(path)
    i = text.index(start) + len(start)
    return text[i:text.index(end, i)]


@pytest.mark.parametrize("state,held_back,offered", [("INCAPACITATED", False, True), ("HEALTHY", True, True), ("HEALTHY", False, False)])
def test_his_inventory_is_offered_to_others(state, held_back, offered):
    text = source("core/overrides/fnc_addInventoryActions.sqf")
    code = text[text.index("(_target isNotEqualTo ACE_player) &&"):text.index("{(hiddenActions [GEAR_ACTION_ENUM])")]
    code = code.replace("_target isNotEqualTo ACE_player", "true").replace("(lifeState _target)", f'"{state}"')
    execute(f"""
        private _target = _patient; _target setVariable ["acme_sked_deferredFall", {str(held_back).lower()}];
        [(call {{ {code} {{true}} }}) isEqualTo {str(offered).lower()}, "offered"] call _check;
    """)


@pytest.mark.parametrize("held_back,litter,held,resumed", [(True, False, False, 1), (True, True, False, 0), (False, False, False, 0), (True, False, True, 0)])
def test_the_order_that_got_lost_with_his_owner(held_back, litter, held, resumed):
    text = between("acme_sked_ace/XEH_postInit.sqf", '["CAManBase", "Local", {', "    // v1.4.1.2: the machine that was loading him")
    code = text.replace("!local _unit", "false").replace('isNull (_unit getVariable ["acme_sked_litter", objNull])', "!_onLitter").replace("isNull attachedTo _unit", "!_held").replace("isNull _unit", "false").replace("[attachedTo _unit] call acme_sked_fnc_isFieldCot", "_cot").replace("objNull", "missionNamespace")
    assert "attachedTo" not in code and "local _unit" not in code
    execute(f"""
        private _onLitter = {str(litter).lower()}; private _held = {str(held).lower()}; private _cot = false; private _resumed = 0; private _pending = [];
        acme_sked_fnc_releaseLocal = {{_resumed = _resumed + 1;}};   // (dresses him, and ends it: fn_releaseLocal.sqf)
        CBA_fnc_waitAndExecute = {{(_this select 1) call (_this select 0);}};
        CBA_fnc_waitUntilAndExecute = {{if ((_this select 2) call (_this select 0)) then {{(_this select 2) call (_this select 1);}} else {{_pending = _this;}};}};
        _patient setVariable ["acme_sked_deferredFall", {str(held_back).lower()}];
        [_patient, true] call {{ {code} }};
        [_resumed == {resumed}, str _resumed] call _check;
        if (_held) then {{   // somebody drags him: once he is let go
            [count _pending == 3, "waits"] call _check; _held = false;
            [(_pending select 2) call (_pending select 0), "now"] call _check; _held = true; _cot = true; [(_pending select 2) call (_pending select 0), "left on a cot"] call _check; (_pending select 2) call (_pending select 1); [_resumed == 1, "let go"] call _check;
        }};
        _resumed = 0; _held = false; [_patient, false] call {{ {code} }}; [_resumed == 0, "not his machine"] call _check;
    """)


def test_one_unconscious_for_ace_alone_can_be_strapped():
    """His fall ended, the order to give it back lost: ACE's own check knows him (fnc_isAwake.sqf), the engine's state does not."""
    for name in ("fn_validCasualty.sqf", "fn_dragOnto.sqf"):
        code = body("acme_sked_ace/functions/" + name)
        assert "call ace_common_fnc_isAwake" in code and "lifeState" not in code, name


def joined(units, setup=""):
    code = body("acme_sked_ace/functions/fn_joinCasualties.sqf")
    for native, stand_in in {
        "!didJIP": "!_jip", "!local _x": "!(_x getVariable 't_local')", "lifeState _x": "(_x getVariable 't_state')",
        "isNull objectParent _x": "!(_x getVariable 't_seat')", "!isNull attachedTo _x": "(_x getVariable 't_on')",
        '!isNull (_x getVariable ["acme_sked_litter", objNull])': "(_x getVariable 't_litter')", "allUnits": "_units",
        '(_x getVariable ["ace_medical_engine_waitForAnim", objNull]) isNotEqualTo _x': "!(_x getVariable 't_waits')", "time > 0": "_inGame",
        '_x setVariable ["ace_medical_engine_waitForAnim", _x];': "_x setVariable ['t_waits', true];",
        "animationState (_this select 0)": "_shownNow", "!isNull attachedTo (_this select 0)": "_carried",
        '(_this select 0) setVariable ["ace_medical_engine_waitForAnim", nil];': "(_this select 0) setVariable ['t_waits', false];", "animationState _unit": "_shownNow",
    }.items():
        assert native in code, native
        code = code.replace(native, stand_in)
    assert "objectParent" not in code and "attachedTo" not in code
    return f"""
        private _jip = true; private _shownNow = ""; private _carried = false; private _inGame = true; private _nowTime = 100; private _asked = 0; private _worker = {{}}; private _workArgs = []; private _removed = 0; private _started = 0;
        CBA_fnc_addPerFrameHandler = {{_started = _started + 1; _worker = _this select 0; _workArgs = _this select 2; 3}};
        CBA_fnc_targetEvent = {{if ((_this select 0) == "acme_sked_endFall" && {{(_this select 1 select 0) isEqualTo (_this select 2)}}) then {{_asked = _asked + 1;}};}};
        CBA_fnc_removePerFrameHandler = {{_removed = _removed + 1;}};
        private _waits = 0; private _wait = []; CBA_fnc_waitUntilAndExecute = {{_waits = _waits + 1; _wait = _this;}};
        private _given = []; ace_medical_engine_fnc_applyAnimAfterRagdoll = {{_given = [_this select 1, _this select 2];}};
        _patient setVariable ["ACE_isUnconscious", true];
        private _u = _patient; private _units = [_u];
        _u setVariable ["acme_sked_fallAsked", -10]; _u setVariable ["acme_sked_joinStrapped", false];
        {{_u setVariable [_x select 0, _x select 1];}} forEach [["t_local", false], ["t_state", "INCAPACITATED"], ["t_seat", false], ["t_on", true], ["t_litter", true], ["t_waits", false]];
        {setup}
        call {{ {code} }};
        private _again = {{for "_i" from 1 to _this do {{_nowTime = _nowTime + 1; [_workArgs, 3] call _worker;}};}};
        {units}
    """


@pytest.mark.parametrize("change,asked", [('["t_local", true]', 1),   # an AI of the group he now leads: his own machine shows the fall
    ('["t_local", false]', 1), ('["t_state", "HEALTHY"]', 0), ('["t_seat", true]', 0), ('["t_on", false]', 0), ('["t_litter", false]', 0)])
def test_strapped_casualties_are_asked_for(change, asked):
    execute(joined(f"""
        _u setVariable {change}; 1 call _again;
        [_asked == {asked}, str _asked] call _check;
    """))


def test_he_is_asked_for_once_and_again_after_five_seconds():
    execute(joined("""
        1 call _again; [_asked == 1, "at once"] call _check;
        4 call _again; [_asked == 1, "the answer takes a moment"] call _check;
        2 call _again; [_asked == 2, "no answer: again"] call _check;
        _u setVariable ["t_state", "HEALTHY"]; 22 call _again; [_asked == 2, "answered"] call _check;
        [_removed == 0, "still looking"] call _check;
        1 call _again; [_removed == 1, "done after half a minute"] call _check;
    """))


def test_the_half_minute_does_not_run_on_the_loading_screen_or_while_one_is_carried():
    execute(joined("""
        _u setVariable ["t_litter", false]; 100 call _again; [_removed == 0 && {_waits == 0}, "carried: his fall does not end here"] call _check;
        _u setVariable ["t_litter", true]; 1 call _again; [_asked == 1, "strapped now"] call _check;
        _u setVariable ["t_state", "HEALTHY"]; _inGame = false; 100 call _again; [_removed == 0, "in the briefing"] call _check;
        _inGame = true; 29 call _again; [_removed == 1, "over"] call _check;
    """))
    execute(joined("""
        _u setVariable ["t_litter", false]; 899 call _again; [_removed == 0, "a quarter of an hour"] call _check;
        1 call _again; [_removed == 1, "at most"] call _check;
    """))


@pytest.mark.parametrize("change,started", [
    ("", 1), ('_u setVariable ["t_on", true];', 0), ('_u setVariable ["t_seat", true];', 0), ('_u setVariable ["t_local", true];', 0),
    ('_u setVariable ["ACE_isUnconscious", false];', 0), ('_u setVariable ["t_waits", true];', 0),   # he passed out after the join: ACE waits already
])
def test_one_who_lies_free_gets_aces_own_wait_once(change, started):
    execute(joined(f"""
        _u setVariable ["t_on", false]; _u setVariable ["t_litter", false]; {change}
        2 call _again;
        [_waits == {started}, str _waits] call _check;
        [_asked == 0, "his owner has nothing to do"] call _check;
    """))


@pytest.mark.parametrize("shown,given", [
    (["ace_medical_engine_uncon_anim_7_1"], "ace_medical_engine_uncon_anim_7_1"),            # nobody touched him: ACE's own pose for him
    (["ace_medical_engine_uncon_anim_7_1", "AinjPpneMstpSnonWrflDnon"], "ainjppnemstpsnonwrfldnon"),   # rolled onto his back meanwhile
    (["ACM_LyingState"], "acm_lyingstate"),
    (["ACM_RecoveryPosition"], "acm_recoveryposition"),
    (["unconscious"], "unconscious"),                                                        # unstrapped before the join
    (["unconscious", "ace_medical_engine_uncon_anim_2"], "ace_medical_engine_uncon_anim_2"),
    (["ace_medical_engine_uncon_anim_2", "unconscious"], "ace_medical_engine_uncon_anim_2"),  # what the game shows in a fresh fall
    (["ainjppnemstpsnonwrfldnon_rolltoback"], ""), (["amovpercmstpsnonwnondnon"], ""), ([], ""),   # ACE's choice
])
def test_he_is_given_back_the_pose_everybody_else_sees(shown, given):
    steps = "".join(f'_shownNow = "{x}"; [!((_wait select 2) call (_wait select 0)), "still falling"] call _check;' for x in shown)
    execute(joined(f"""
        _u setVariable ["t_on", false]; _u setVariable ["t_litter", false]; 1 call _again;
        [_waits == 1 && {{(_wait select 3) == 20}}, "one wait, as long as ACE's"] call _check;
        {steps}
        _shownNow = "ace_medical_engine_uncon_anim_faceUp"; [(_wait select 2) call (_wait select 0), "the fall is over"] call _check;
        (_wait select 2) call (_wait select 1);
        [_given isEqualTo ["ace_medical_engine_uncon_anim_faceUp", "{given}"], str _given] call _check;
    """))


def test_one_who_is_carried_off_meanwhile():
    """Let go, he lies in another pose than before; and a fall that lasts as long as he is carried is waited for again."""
    execute(joined("""
        _u setVariable ["t_on", false]; _u setVariable ["t_litter", false]; 1 call _again;
        _shownNow = "ACM_LyingState"; (_wait select 2) call (_wait select 0); [(_wait select 2 select 1) == "acm_lyingstate", "seen"] call _check;
        _carried = true; _shownNow = "acme_drag_limp"; (_wait select 2) call (_wait select 0); [(_wait select 2 select 1) == "", "forgotten"] call _check;
        _carried = false; _shownNow = "unconscious"; (_wait select 2) call (_wait select 0); [(_wait select 2 select 1) == "unconscious", "let go"] call _check;
        1 call _again; [_waits == 1, "one at a time"] call _check;
        (_wait select 2) call (_wait select 4); 1 call _again; [_waits == 2, "waits again"] call _check;
    """))


def test_the_pose_he_was_seen_in_comes_after_the_litter_and_before_aces_choice():
    code = source("core/overrides/fnc_applyAnimAfterRagdoll.sqf")
    order = ['if (_secured != "") exitWith', 'switchMove "ACME_HeadElevPatientHold"', 'switchMove "ACME_Litter_Side"', "if (!isNull attachedTo _unit",
             'if (_synced != "") exitWith {_unit switchMove _synced;};', "ACME_fnc_patientAnimHeld}) exitWith", 'switchMove "ACM_LyingState"', "switchMove _unconsciousAnimation"]
    places = [code.index(x) for x in order]
    assert places == sorted(places)
    assert 'params ["_unit", "_anim", ["_synced", ""]];' in code   # ACE's own calls give none


def test_a_player_who_was_there_from_the_start_asks_nothing():
    execute(joined('[_started == 0, "no worker"] call _check;', setup="_jip = false;"))


@pytest.mark.parametrize("unconscious,shown,wrap,raised,put_right", [
    (True, "ace_medical_engine_uncon_anim_faceUp", "wrapped", False, True),       # the bare pose the game ends a fall in
    (True, "ace_medical_engine_uncon_anim_faceDown", "exposed", False, True),
    (True, "ace_medical_engine_uncon_anim_faceUp", "", True, True),
    (True, "ace_medical_engine_uncon_anim_faceDown", "", False, False),           # unstrapped: everybody sees this pose
    (True, "ace_medical_engine_uncon_anim_faceUp", "prepped", False, False),
    (True, "acme_litter_side", "wrapped", False, False), (True, "ace_medical_engine_uncon_anim_7_1", "wrapped", False, False),
    (False, "ace_medical_engine_uncon_anim_faceUp", "wrapped", False, False),
])
def test_the_bare_pose_at_the_end_of_a_fall_gives_way_to_his_own(unconscious, shown, wrap, raised, put_right):
    text = source("acm_extended/functions/fn_casualtyVisualTick.sqf")
    start = text.index("{\n        [_x, animationState _x] call ace_medical_engine_fnc_applyAnimAfterRagdoll;")
    code = text[start:text.index("});", start) + 3]
    code = code.replace("animationState _x", "_shown").replace("toLowerANSI", "toLower").replace("allUnits", "[_unit]")
    execute(f"""
        private _unit = _patient; private _shown = "{shown}"; private _put = [];
        ace_medical_engine_fnc_applyAnimAfterRagdoll = {{_put pushBack (_this select 1);}};
        _unit setVariable ["ACE_isUnconscious", {str(unconscious).lower()}];
        _unit setVariable ["ACME_hpmk_state", "{wrap}"]; _unit setVariable ["ACME_headElevated", {str(raised).lower()}];
        {code}
        [_put isEqualTo {f'["{shown}"]' if put_right else "[]"}, str _put] call _check;
    """)
    # which pose that is: the wrap's own, a raised head's, the litter's, or what ACE shows the others
    own = source("core/overrides/fnc_applyAnimAfterRagdoll.sqf")
    assert own.index("_unit switchMove _secured;") < own.index('_unit switchMove "ACME_HeadElevPatientHold";') < own.index('_unit switchMove "ACME_Litter_Side";')


def test_both_parts_are_in_the_mod():
    config = source("acme_sked_ace/config.cpp")
    assert "class endFall {};" in config and "class joinCasualties {};" in config
    post = source("acme_sked_ace/XEH_postInit.sqf")
    assert post.count('["acme_sked_endFall", {_this call acme_sked_fnc_endFall}] call CBA_fnc_addEventHandler;') == 1
    assert post.count("call acme_sked_fnc_joinCasualties;") == 1
