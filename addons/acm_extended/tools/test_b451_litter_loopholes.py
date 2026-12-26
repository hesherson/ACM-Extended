"""v1.4.1.2: litter faults found while the game tests were written.

A second medic could roll up the SKED under a casualty who was being strapped in; the timer that takes a litter out of a
large aircraft ended without effect; a litter unloaded on a deck went to the sea bed; a wheel case whose carrier was
deleted offered nothing any more; what a man held when he died stayed in his new hands. The real SQF runs in SQF-VM;
litters and units are namespaces there and the engine's own commands are stand-ins.
"""
import re

import pytest

import test_b282_respawn_reset as respawn
from test_b451_hands_free import ROOT, SKED, code, hands, sked, vm
from test_menu_death_lifecycle import adapt, execute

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
    assert re.findall(r'setVariable \["acme_sked_loading", (\w+), (\w+)\]', text) == [("true", "true"), ("nil", "true"), ("nil", "true")]


def test_he_counts_as_being_loaded_only_until_he_sits():
    """Marked for 3 s in any case, he was never put back on his litter when he was taken out of the vehicle within that time."""
    text = code(SKED / "functions/fn_loadLocal.sqf")
    until = text[text.index("isNull _patient ||"):text.index("}, {", text.index("isNull _patient ||"))]
    for old, new in (("!isNull objectParent _patient", "_sits"), ("isNull (_patient getVariable [\"acme_sked_litter\", objNull])", "!_litterHis"), ("isNull _patient", "false")):
        assert old in until
        until = until.replace(old, new)
    execute(f"""
        private _sits = false; private _litterHis = true; private _over = {{{until}}};
        [!(call _over), "on his way"] call _check;
        _sits = true; [!(call _over), "in the seat, the server has yet to put the litter away"] call _check;
        _litterHis = false; [call _over, "both"] call _check;
        _sits = false; [!(call _over), "no seat"] call _check;
    """)


@pytest.mark.parametrize("hold,patient,others", [
    ("nil", "objNull", True), ("[_medic, 95]", "objNull", False), ("[_medic, 60]", "objNull", True),
    ("[_medic, 95]", "_medic", True),           # he is in it: the work is done, the mark only runs out
])
def test_a_litter_somebody_is_strapped_into_is_not_dragged_away(hold, patient, others):
    text = code(SKED / "functions/fn_dragCan.sqf")
    rule = text[text.index('(_target getVariable ["acme_sked_placer", []])'):text.index('&& {_front || {getNumber')].rstrip().rstrip("}")
    rule = rule.replace('!isNull (_target getVariable ["acme_sked_patient", objNull])', '!((_target getVariable ["acme_sked_patient", objNull]) isEqualTo objNull)')
    execute(f"""
        private _serverTime = 100; private _target = missionNamespace; private _other = parsingNamespace; private _hold = {hold};
        _target setVariable ["acme_sked_placer", if (isNil "_hold") then {{[]}} else {{_hold}}];
        _target setVariable ["acme_sked_patient", {patient}];
        private _rule = {{{rule.replace("serverTime", "_serverTime")}}};
        private _unit = _other;
        [(call _rule) isEqualTo {str(others).lower()}, "another medic"] call _check;
        _unit = _medic;
        [call _rule, "the medic who straps"] call _check;
    """)


def test_nor_carried_away():
    text = code(ROOT / "addons/core/overrides/fnc_canCarry.sqf")
    # (an empty litter and one with a casualty: the marks below are mostly on the second)
    block = text.split('if (_target isKindOf "ACME_SKED_Base" && {', 1)[1].split("exitWith {false};", 1)[0]
    assert re.search(r'isNull \(_target getVariable \["acme_sked_patient", objNull\]\)\s*&& \{serverTime - '
                     r'\(\(_target getVariable \["acme_sked_placer", \[\]\]\) param \[1, -100\]\) < 30\}', block)


def test_the_loading_mark_ends_when_the_machine_that_set_it_left():
    handler = code(SKED / "XEH_postInit.sqf").split('["CAManBase", "Local", {', 1)[1].split("call CBA_fnc_addClassEventHandler", 1)[0]
    assert re.search(r'if \(local _unit && \{_unit getVariable \["acme_sked_loading", false\]\}\) then '
                     r'\{_unit setVariable \["acme_sked_loading", nil, true\];\};\s*\}, \[_unit\], 4\]', handler)


# ---- out of a vehicle ---------------------------------------------------------------------------------------------

def reach(action, to_litter, to_vehicle):
    text = code(SKED / "functions/fn_request.sqf")
    rule = text[text.index("private _inReach = "):text.index("if (isNull _target || {!(_target isKindOf \"ACME_SKED_Wrapped\")")]
    rule = rule.replace("!isNull _target", "true").replace("_actor distance _target", "_toLitter")
    rule = rule.replace('[_actor, _target getVariable ["acme_sked_inVehicle", _target]] call acme_sked_fnc_vehicleGap', "_toVehicle")
    execute(f'private _action = "{action}"; private _toLitter = {to_litter}; private _toVehicle = {to_vehicle};' + rule
            + '[_inReach, "refused"] call _check;')


def test_unload_reaches_as_far_as_its_timer():
    reach("vehicleLitterOut", 15.7, 6.2)
    with pytest.raises(AssertionError):
        reach("vehicleLitterOut", 9, 6.6)
    # and the timer itself stops a little before that distance
    assert "([_player, _vehicle] call acme_sked_fnc_vehicleGap) < 6}" in code(SKED / "functions/fn_vehicleLitter.sqf")


@pytest.mark.parametrize("at, gap", [([0, 17, -4], 1), ([0, 0, 0], 0), ([-8, 0, 0], 4), ([7, 20, 0], 5), ([0, 30, 0], 14)])
def test_the_gap_is_measured_from_the_hull(at, gap):
    """(the nose of a V-44 is 16 m from its middle: "Unload Litter" was offered there and stopped at once)"""
    text = code(SKED / "functions/fn_vehicleGap.sqf").replace("isNull _unit || {isNull _vehicle}", "false")
    text = text.replace("_vehicle worldToModel (ASLToAGL (getPosASL _unit))", str(at)).replace("(0 boundingBoxReal _vehicle)", "[[-4,-16,-5],[4,16,5]]")
    execute(f"private _gap = [_medic, _patient] call {{ {text} }}; [abs (_gap - {gap}) < 0.001, str _gap] call _check;")


def test_everything_else_stays_within_arms_reach():
    reach("takeHandle", 3.9, 99)
    for action in ("takeHandle", "unstrap", "selfGetUp", "lift", "setDown"):
        with pytest.raises(AssertionError):
            reach(action, 4.1, 0)


@pytest.mark.parametrize("low,floor,speed,stands", [
    (0.1, 5, 0, True),        # on the ground
    (39, 0.2, 0, True),       # on a ship: 39 m over the sea bed, 0.2 m over the deck
    (39, 2.9, 0, True),
    (39, 6, 0, False),        # it hovers over the deck
    (0.1, 5, 5, False),       # it drives
])
def test_a_vehicle_stands_on_a_deck_as_on_the_ground(low, floor, speed, stands):
    """Its height was taken from the terrain or the sea bed: on a ship or a roof no litter went in or out."""
    execute(f"""
        private _vehicle = missionNamespace;
        acme_sked_fnc_dragSupport = {{[9 - {floor}, [0, 0, 1]]}};
    """ + sked("vehicleStands", {"isNull _vehicle": "false", "abs (speed _vehicle)": str(speed), "getPosATL _vehicle": f"[0, 0, {low}]",
                                 "getPosASL _vehicle": "[0, 0, 9]"}) + f"""
        [([_vehicle] call acme_sked_fnc_vehicleStands) isEqualTo {str(stands).lower()}, "wrong answer"] call _check;
    """)


def test_a_vehicle_over_open_water_does_not_stand():
    execute("private _vehicle = missionNamespace; acme_sked_fnc_dragSupport = {[-0.6, [0, 0, 1]]};"
            + sked("vehicleStands", {"isNull _vehicle": "false", "abs (speed _vehicle)": "0", "getPosATL _vehicle": "[0, 0, 30]",
                                     "getPosASL _vehicle": "[0, 0, 1]"})
            + '[!([_vehicle] call acme_sked_fnc_vehicleStands), "put into the water"] call _check;')


def test_every_way_in_and_out_asks_whether_it_stands():
    assert "if ([_vehicle] call acme_sked_fnc_vehicleStands) then {" in code(SKED / "functions/fn_request.sqf").split('case "vehicleLitterOut"', 1)[1]
    assert "[_x] call acme_sked_fnc_vehicleStands" in code(SKED / "functions/fn_vehicleLitterNear.sqf")
    assert "class vehicleStands {};" in code(SKED / "config.cpp")
    menu = code(SKED / "config.cpp").split("class acme_sked_unloadVehicle {", 1)[1].split("};", 1)[0]
    assert "acme_sked_fnc_vehicleStands" in menu
    # (the vehicle's own entry, and since the kinds of vehicle are a setting its lines per casualty and the one for all)
    menu = code(SKED / "functions/fn_vehicleLitterKinds.sqf").split('"Unload Litter"', 1)[1].split("createAction", 1)[0]
    assert "acme_sked_fnc_vehicleStands" in menu
    assert code(SKED / "functions/fn_vehicleLitterActions.sqf").count("[_target] call acme_sked_fnc_vehicleStands") == 2
    assert "!([_target] call acme_sked_fnc_vehicleStands)" in code(SKED / "functions/fn_request.sqf").split('"vehicleLitterOutAll"', 1)[1].split("_later", 1)[0].split("exitWith {};", 1)[0]


@pytest.mark.parametrize("ground,others,where", [
    ({}, [], 2.9),                                    # his own side
    ({}, [2.9], 4.0),                                 # another litter lies there: farther out
    ({}, [(2.9, 1.6, 0)], 4.0),                       # pulled 1.6 m along the aircraft: the two would still lie on each other
    ({}, [(2.9, 2.6, 0)], 2.9),                       # clear of it
    ({}, [(4.4, 0, 90)], -2.9),                       # it lies across: no room on this side
    ({}, [2.9, 4.0, 5.1], -2.9),                      # no room on his side: the other one
    ({2.9: 1, 4.0: 1, 5.1: 1}, [], -2.9),             # a deck ends there (8 m lower): the other side
    ({3.0: 1}, [-2.9], 2.9),
    ({2.9: 1, 4.0: 1, 5.1: 1}, [-2.9, -4.0, -5.1], None),   # nowhere: it stays in, and he is told
])
def test_a_litter_comes_out_where_there_is_room(ground, others, where):
    text = code(SKED / "functions/fn_srvVehicleLitter.sqf")
    part = text[text.index("private _support = [];"):text.index("if (_full) exitWith {")]
    for old, new in {"!isNull _vehicle": "true", "isNull _actor": "false", "!false": "true",
                     "[-1, 1] select (((_vehicle worldToModel (ASLToAGL getPosASL _actor)) select 0) > 0)": "1",
                     "_vehicle worldToModel (ASLToAGL getPosASL _litter)": "[0, 0.5, 1]",
                     "_vehicle modelToWorld ": "", "getPosASL _vehicle": "[0, 0, 9]", "getPosASL _litter": "[0, 0, 10]", "getDir _vehicle": "0",
                     '(nearestObjects [_vehicle, ["ACME_SKED_Base", "ACME_WheeledLitterCarrier"], 12]) select {': "_lie select {",
                     '_x isNotEqualTo _litter && {(_x getVariable ["acme_sked_inVehicle", objNull]) isNotEqualTo _vehicle}': "true",
                     "(_vehicle worldToModel (ASLToAGL getPosASL _x))": "[_x select 0, 0.5 + (_x select 1), 0]",
                     "(_vehicle worldToModel _place)": "_place", "(getDir _x)": "(_x select 2)"}.items():
        assert old in part or old == "!false", old
        part = part.replace(old, new)
    low = "[" + ",".join(str(x) for x in ground) + "]"
    others = [list(x) if isinstance(x, tuple) else [x, 0, 0] for x in others]
    execute(f"""
        private _litter = missionNamespace; private _vehicle = missionNamespace; private _actor = missionNamespace;
        private _at = [0, 0, 0]; private _dir = 0; private _lie = {others};
        acme_sked_fnc_dragSupport = {{
            private _x0 = (_this select 0) select 0;
            [[9, 1] select (({low} findIf {{abs (_x - _x0) < 0.05}}) >= 0), [0, 0, 1]]
        }};
        {adapt(part)}
        [_full isEqualTo {str(where is None).lower()}, "refused: " + str _full] call _check;
        if (!_full) then {{[abs ((_at select 0) - ({where or 0})) < 0.01, "put at " + str _at] call _check;
            [(_support select 0) == 9, "over the edge"] call _check;}};
    """)


def test_a_litter_without_room_stays_in_the_vehicle():
    text = code(SKED / "functions/fn_srvVehicleLitter.sqf")
    assert text.index("if (_full) exitWith {") < text.index("_held set [_forEachIndex, objNull]") < text.index("detach _litter;")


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


def test_nobody_loads_the_litter_while_somebody_straps_a_casualty_in():
    begin = code(SKED / "functions/fn_request.sqf").split('_extra setVariable ["acme_sked_placer", [_actor, serverTime], true];', 1)[1]
    assert begin.lstrip().startswith('if (isNull attachedTo _extra) then {_extra setVariable ["ace_cargo_canLoad", false, true];};')
    end = code(SKED / "functions/fn_srvStrapAbort.sqf").split('_litter setVariable ["acme_sked_placer", nil, true];', 1)[1]
    assert end.lstrip().startswith('if (isNull attachedTo _litter) then {_litter setVariable ["ace_cargo_canLoad", nil, true];};')


def test_the_unload_bar_ends_when_the_aircraft_leaves():
    assert "[_vehicle] call acme_sked_fnc_vehicleStands" in code(SKED / "functions/fn_vehicleLitter.sqf")


def test_a_new_life_can_be_dragged_again():
    text = code(ROOT / "addons/acm_extended/functions/fn_registerRhythmLifecycleRuntime.sqf")
    assert re.search(r'if \(!isNil \{_newUnit getVariable "acme_sked_prevDrag"\}\) then \{\[_newUnit\] call acme_sked_fnc_srvDragOn;\};', text)
