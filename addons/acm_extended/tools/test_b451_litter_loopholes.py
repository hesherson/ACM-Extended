"""v1.4.1.2: litter faults found while the game tests were written.

A second medic could roll up the SKED under a casualty who was being strapped in; the timer that takes a litter out of a
large aircraft ended without effect; a litter unloaded on a deck went to the sea bed; a wheel case whose carrier was
deleted offered nothing any more; what a man held when he died stayed in his new hands. The real SQF runs in SQF-VM;
litters and units are namespaces there and the engine's own commands are stand-ins.
"""
import re

import pytest

import test_b282_respawn_reset as respawn
from test_b451_hands_free import SKED, code, hands, sked, vm
from test_menu_death_lifecycle import execute

SHARED = {"serverTime": "_serverTime"}


# ---- one medic straps, the litter is his --------------------------------------------------------------------------

def empty_litter():
    return "private _serverTime = 100; private _litter = missionNamespace; private _other = parsingNamespace;" + sked("canHandleEmpty", {
        **SHARED, "alive _player": "true", "isNull objectParent _player": "true", "isNull attachedTo _obj": "true"})


@pytest.mark.parametrize("hold,others,his", [
    ("nil", True, True),                       # nobody straps anybody
    ("[_medic, 95]", False, True),             # he straps: his own bar goes on, the others wait
    ("[_medic, 60]", True, True),              # a hold older than 30 s is from one who left the game
    ("[objNull, 95]", False, False),           # he left a moment ago: the server frees the litter after 20 s
])
def test_a_litter_somebody_is_strapped_into_cannot_be_rolled_up(hold, others, his):
    execute(empty_litter() + f"""
        private _hold = {hold};
        if (isNil "_hold") then {{_litter setVariable ["acme_sked_placer", []];}} else {{_litter setVariable ["acme_sked_placer", _hold];}};
        [([_other, _litter] call acme_sked_fnc_canHandleEmpty) isEqualTo {str(others).lower()}, "another medic"] call _check;
        [([_medic, _litter] call acme_sked_fnc_canHandleEmpty) isEqualTo {str(his).lower()}, "the medic who straps"] call _check;
    """)


def test_every_way_to_put_an_empty_litter_away_asks_that_rule():
    request = code(SKED / "functions/fn_request.sqf")
    for action in ('_action == "slingSked"', '_action == "bagTalon"', '_action in ["foldTalon", "deployTalon"]',
                   '_action in ["stageHpmk", "unstageHpmk"]', '_action in ["layOut", "pickUp", "rollUp"]'):
        block = request.split(f"if ({action}) exitWith {{", 1)[1].split("exitWith {};", 1)[0]
        assert "acme_sked_fnc_canHandleEmpty" in block, action


def test_everyone_is_told_that_he_is_being_loaded():
    """The rescuers' menus read it on their own machines (fn_canUnstrapLitter.sqf, fn_dragCan.sqf and others)."""
    text = code(SKED / "functions/fn_loadLocal.sqf")
    assert re.findall(r'setVariable \["acme_sked_loading", (\w+), (\w+)\]', text) == [("true", "true"), ("nil", "true")]


# ---- out of a vehicle ---------------------------------------------------------------------------------------------

def reach(action, to_litter, to_vehicle):
    text = code(SKED / "functions/fn_request.sqf")
    rule = text[text.index("private _inReach = "):text.index("if (isNull _target || {!(_target isKindOf \"ACME_SKED_Wrapped\")")]
    rule = rule.replace("!isNull _target", "true").replace("_actor distance _target", "_toLitter")
    rule = rule.replace('_actor distance (_target getVariable ["acme_sked_inVehicle", _target])', "_toVehicle")
    execute(f'private _action = "{action}"; private _toLitter = {to_litter}; private _toVehicle = {to_vehicle};' + rule
            + '[_inReach, "refused"] call _check;')


def test_unload_reaches_as_far_as_its_timer():
    reach("vehicleLitterOut", 9, 11.5)
    with pytest.raises(AssertionError):
        reach("vehicleLitterOut", 9, 12.5)
    # and the timer itself stops at that distance
    assert "_player distance _vehicle < 12" in code(SKED / "functions/fn_vehicleLitter.sqf")


def test_everything_else_stays_within_arms_reach():
    reach("takeHandle", 3.9, 99)
    for action in ("takeHandle", "unstrap", "selfGetUp", "lift", "setDown"):
        with pytest.raises(AssertionError):
            reach(action, 4.1, 0)


def test_a_litter_taken_out_on_a_deck_lies_on_the_deck():
    text = code(SKED / "functions/fn_srvVehicleLitter.sqf")
    asked = text.index("call acme_sked_fnc_dragSupport")
    # what it hangs on does not count as ground, so the ground is looked for before it comes off
    assert asked < text.index("detach _litter;")
    part = text[text.index("if (_ground > "):text.index('_litter animateSource ["handles", 0, 3];')]
    part = part.replace("(getPosWorld _litter) vectorDiff (getPosASL _litter)", "[0, 0, 0.1]")
    part = part.replace("(getTerrainHeightASL [_at select 0, _at select 1])", "_terrain")
    part = part.replace("_litter setPosATL [_at select 0, _at select 1, 0]", '_did pushBack "terrain"')
    for ground, terrain, expected in ((8.0, -30.0, "deck"), (5.0, 5.0, "terrain"), (5.02, 5.0, "terrain")):
        execute(f"""
            private _at = [10, 20, 0]; private _dir = 90; private _up = [0, 0, 1]; private _litter = missionNamespace;
            private _ground = {ground}; private _terrain = {terrain}; private _did = []; private _where = [];
            CBA_fnc_targetEvent = {{if ((_this select 0) == "acme_drag_setDown") then {{_did pushBack "deck"; _where = _this select 1 select 1;}};}};
            {part}
            [_did isEqualTo ["{expected}"], "went to " + str _did] call _check;
            if ("deck" in _did) then {{[abs ((_where select 2) - {ground} - 0.12) < 0.001, "height " + str _where] call _check;}};
        """)


# ---- the wheel case -------------------------------------------------------------------------------------------------

def case_setup():
    return "private _serverTime = 100;" + hands() + """
        private _case = parsingNamespace; private _cart = missionNamespace;
        acme_sked_fnc_reach = {1}; acme_sked_fnc_carrierPair = {[]};
        _case setVariable ["acme_caseOpen", true]; _case setVariable ["acme_caseBusyUntil", -1];
        _case setVariable ["ace_common_owner", objNull]; _cart setVariable ["acme_cartOperator", objNull]; _cart setVariable ["acme_cartLitter", objNull];
    """ + "acme_sked_fnc_carrierCan = {" + vm(
        (SKED / "functions/fn_carrierCan.sqf").read_text(encoding="utf-8").replace("\r\n", "\n").split('if (typeOf _target != "ACME_WheeledLitterCarrier"', 1)[0],
        engine={"serverTime": "_serverTime", "isNull _target": "false", "!alive _actor": "false", "!isNull objectParent _actor": "false",
                'typeOf _target == "ACME_WheelCase"': "true", "!isNull attachedTo _target": "false",
                "isNull _cart": "(_cart isEqualTo objNull)", "_cart distance2D _target": "1"}) + "};"


@pytest.mark.parametrize("stage,offered", [(0, "frameOut"), (1, "wheelLOut"), (2, "wheelROut"), (3, "spreadFrame"), (4, "foldFrame")])
def test_the_case_goes_on_where_it_was(stage, offered):
    cart = "objNull" if stage == 0 else "_cart"
    execute(case_setup() + f"""
        _case setVariable ["acme_caseStage", {stage}]; _case setVariable ["acme_caseCarrier", {cart}];
        [[_medic, "{offered}", _case] call acme_sked_fnc_carrierCan, "not offered"] call _check;
        [{stage} == 0 || {{!([_medic, "frameOut", _case] call acme_sked_fnc_carrierCan)}}, "a second carrier"] call _check;
    """)


@pytest.mark.parametrize("stage", [1, 2, 3, 4])
def test_a_case_whose_carrier_was_deleted_is_packed_again(stage):
    execute(case_setup() + f"""
        _case setVariable ["acme_caseStage", {stage}]; _case setVariable ["acme_caseCarrier", objNull];
        [[_medic, "frameOut", _case] call acme_sked_fnc_carrierCan, "still nothing on offer"] call _check;
        {{[!([_medic, _x, _case] call acme_sked_fnc_carrierCan), "offered " + _x] call _check;}} forEach
            ["wheelLOut", "wheelROut", "spreadFrame", "foldFrame", "wheelRIn", "wheelLIn", "frameIn"];
    """)


def test_the_server_and_lift_in_front_count_it_the_same_way():
    assert 'private _stage = if (isNull _cart) then {0} else {_target getVariable ["acme_caseStage",0]};' in code(SKED / "functions/fn_carrierCommand.sqf")
    assert '|| {isNull (_target getVariable ["acme_caseCarrier",objNull])}' in code(SKED / "functions/fn_frontCan.sqf")


# ---- a new life has empty hands ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["acme_sked_bearing", "acme_cartInHand", "acme_frontObject", "acme_carry_litter", "acme_drag_target",
                                  "acme_drag_by", "acme_drag_state", "acme_slingWorkLitter", "acme_sked_approaching", "acme_pace_on"])
def test_what_he_held_when_he_died_is_not_in_his_new_hands(name):
    execute(respawn.setup() + f"""
        _oldUnit setVariable ["{name}", "held"]; _newUnit setVariable ["{name}", "held"];
        [_newUnit, _oldUnit] call _event;
        [isNil {{_newUnit getVariable "{name}"}}, "still marked"] call _check;
        [(_oldUnit getVariable ["{name}", ""]) isEqualTo "held", "the body's own mark is not ours to clear"] call _check;
    """)


def test_what_he_takes_hold_of_after_that_stays():
    execute(respawn.setup() + """
        _oldUnit setVariable ["acme_sked_bearing", "old"]; _newUnit setVariable ["acme_sked_bearing", "new"];
        [_newUnit, _oldUnit] call _event;
        [(_newUnit getVariable ["acme_sked_bearing", ""]) isEqualTo "new", "cleared"] call _check;
    """)
