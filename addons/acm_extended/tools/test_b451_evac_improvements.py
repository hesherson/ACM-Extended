"""Litters, vehicles, the oxygen of a casualty on a litter, and refusals that said nothing (B451 improvements).

The mod's own SQF runs in SQF-VM. Medics, casualties, litters, vehicles and stands are namespaces there; what the engine
answers is given by name.
"""
import re

import pytest

import test_b276_vent_oxygen as oxygen
from test_b222_niv import drive_setup
from test_b451_hands_free import SKED, code, null_checks, sked, vm
from test_menu_death_lifecycle import ROOT, adapt, execute, read
from test_player_casualty_20261224 import BARE as NAKED, owns
from test_second_search_20261224 import dressed

FUNCTIONS = ROOT / "addons/acm_extended/functions"
BARE = '["","","","",[],[],""]'
SAY = 'private _said = []; ace_common_fnc_displayTextStructured = {_said pushBack (_this select 0);};'


def between(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


# ---------------------------------------------------------------- oxygen of a kit that is put away (evac-1)

def stored():
    source = oxygen.function("oxygenStored")
    assert "!local _unit" in source
    return source.replace("!local _unit", "!_unitLocal") + "private _unitLocal = true;"


def kit(uniform="[]", vest="[]", pack="[]"):
    return f'_patient setVariable ["acme_sked_gear", [[[],[],[],{uniform},{vest},{pack},"","",[],["","","","","",""]], [], "name", []]];'


TANK = "ACME_OxygenTank_425"


def test_the_tanks_of_a_stored_kit_are_listed_with_what_is_left():
    execute(oxygen.setup() + stored() + kit(
        f'["uniform", [["{TANK}", 2, 283], ["30Rnd", 4, 30], ["FirstAidKit", 3], ["{TANK}", 1, 0]]]', '["vest", []]', f'["pack", [["{TANK}", 1, 7]]]') + f"""
        [([_patient, "list"] call ACME_fnc_oxygenStored) isEqualTo [["{TANK}", 283, 3, -1], ["{TANK}", 283, 3, -1], ["{TANK}", 7, 5, -1]],
            str ([_patient, "list"] call ACME_fnc_oxygenStored)] call _check;
        _patient setVariable ["acme_sked_gear", []];
        [([_patient, "list"] call ACME_fnc_oxygenStored) isEqualTo [], "a kit that is back on"] call _check;
    """)


def test_what_is_breathed_on_the_litter_comes_off_that_tank_and_no_other():
    execute(oxygen.setup() + stored() + kit(f'["uniform", [["{TANK}", 2, 283]]]') + f"""
        for "_i" from 1 to 3 do {{[_patient, "draw", "{TANK}", 284 - _i] call ACME_fnc_oxygenStored;}};
        private _was = +(_patient getVariable "acme_sked_gear");
        private _back = [_patient, "settle", _was select 0] call ACME_fnc_oxygenStored;
        [((_back select 3) select 1) isEqualTo [["{TANK}", 1, 283], ["{TANK}", 1, 280]], str (_back select 3)] call _check;
        [(((_was select 0) select 3) select 1) isEqualTo [["{TANK}", 2, 283]], "the kept copy was changed"] call _check;
        [!([_patient, "emptied"] call ACME_fnc_oxygenStored), "not empty yet"] call _check;
    """)


def test_a_tank_used_up_comes_back_as_an_empty_bottle():
    execute(oxygen.setup() + stored() + kit(pack=f'["pack", [["{TANK}", 1, 2]]]') + f"""
        [[_patient, "draw", "{TANK}", 2] call ACME_fnc_oxygenStored, "first unit"] call _check;
        [[_patient, "draw", "{TANK}", 1] call ACME_fnc_oxygenStored, "last unit"] call _check;
        [!([_patient, "draw", "{TANK}", 1] call ACME_fnc_oxygenStored), "a unit that is not there"] call _check;
        [([_patient, "list"] call ACME_fnc_oxygenStored) isEqualTo [] && {{[_patient, "emptied"] call ACME_fnc_oxygenStored}}, "used up"] call _check;
        private _back = [_patient, "settle", (_patient getVariable "acme_sked_gear") select 0] call ACME_fnc_oxygenStored;
        [((_back select 5) select 1) isEqualTo [["{TANK}_Empty", 1]], str (_back select 5)] call _check;
    """)


def test_only_his_own_machine_writes_it_down():
    execute(oxygen.setup() + stored() + kit(f'["uniform", [["{TANK}", 1, 5]]]') + f"""
        _unitLocal = false;
        [!([_patient, "draw", "{TANK}", 5] call ACME_fnc_oxygenStored) && {{isNil {{_patient getVariable "acme_sked_gearOxygen"}}}}, "drawn elsewhere"] call _check;
    """)


def test_a_shell_worn_as_a_vest_is_still_on_him():
    execute(oxygen.setup() + stored() + kit(vest=f'["ACME_HPMK_Worn_T2", [["{TANK}", 1, 283]]]') + """
        [([_patient, "list"] call ACME_fnc_oxygenStored) isEqualTo [], "counted twice"] call _check;
    """)


def test_a_kit_cleared_meanwhile_gets_no_tank_back():
    execute(oxygen.setup() + stored() + kit(f'["uniform", [["{TANK}", 1, 283]]]') + f"""
        [_patient, "draw", "{TANK}", 283] call ACME_fnc_oxygenStored;
        private _bare = [[],[],[],["uniform", []],[],[],"","",[],[]];
        [([_patient, "settle", _bare] call ACME_fnc_oxygenStored) isEqualTo _bare, "a tank out of nothing"] call _check;
    """)


def test_the_ventilator_goes_on_from_the_tank_beside_him():
    """The whole way: source on the ventilator, reserve reading, a unit drawn, the tank when the kit goes back on."""
    execute(oxygen.setup() + stored() + '_patient setVariable ["fixtureTanks", [[],[],[]]];' + kit(f'["uniform", [["{TANK}", 1, 283]]]') + f"""
        [([_patient] call ACME_fnc_ventOxygenReserve) select [0, 2] isEqualTo [true, 283], str ([_patient] call ACME_fnc_ventOxygenReserve)] call _check;
        [[_patient,"attach",_medic,95,_patient,"device",_liveEpoch,"",1] call ACME_fnc_ventOxygenCommit, "his own tank refused"] call _check;
        call _roundtrip;
        [([_patient] call ACME_fnc_ventOxygenState) select 0, "not attached"] call _check;
        call _prepay;
        [[_patient, 0.5, 95] call ACME_fnc_ventOxygenUse == 95, "no oxygen from the stored tank"] call _check;
        [(_patient getVariable "acme_sked_gearOxygen") isEqualTo [[3, "{TANK}", 283, 282]], str (_patient getVariable "acme_sked_gearOxygen")] call _check;
        [([_patient] call ACME_fnc_ventOxygenReserve) select 1 == 282, "the reading stood still"] call _check;
        [_debits == 0, "taken from a kit he wears"] call _check;
    """)


def bottles():
    """The stored-tank function and the two it needs, for a fixture that does not have the ventilator's."""
    return ('ACME_oxygenTankFamilyCache = createHashMapFromArray [["ACME_OxygenTank_425", 1]];'
            + oxygen.function("oxygenTankTypes") + oxygen.function("oxygenTankFamily") + stored())


@pytest.mark.parametrize("left,row", [(281, f'["{TANK}", 1, 281]'), (0, f'["{TANK}_Empty", 1]')])
def test_he_is_dressed_again_with_the_tank_as_it_is_now(left, row):
    """The real undressing and dressing: the kit he gets back holds what is left, and the next kit starts from nothing."""
    dressed(bottles() + f"""
        _patient setVariable ["acme_sked_gearOxygen", [[5, "{TANK}", 283, 9]]];
        (_kit select 3) set [1, [["bandage", 1], ["{TANK}", 1, 283]]];
        _wears = +_kit; [_patient, objNull] call acme_sked_fnc_gearHide;
        [isNil {{_patient getVariable "acme_sked_gearOxygen"}}, "a list left from an earlier kit"] call _check;
        _patient setVariable ["acme_sked_gearOxygen", []]; // (SQF-VM gives no default for a variable that was set to nil)
        for "_i" from 283 to {left + 1} step -1 do {{[_patient, "draw", "{TANK}", _i] call ACME_fnc_oxygenStored;}};
        [_patient] call acme_sked_fnc_gearShow;
        [((_wears select 3) select 1) isEqualTo [["bandage", 1], {row}], str _wears] call _check;
        [isNil {{_patient getVariable "acme_sked_gearOxygen"}} && {{_beside isEqualTo []}}, "written down for good"] call _check;
    """)


def test_a_new_body_owns_the_tank_as_it_is_now():
    kit_now = f'[[],[],[],["uniform",[["{TANK}",1,283]]],[],[],"","",[],["","","","","",""]]'
    owns(bottles() + f'_wears = [[{NAKED}], []]; _patient setVariable ["acme_sked_gear", [{kit_now}, [{kit_now}, []], "name", []]];'
         f'[_patient, "draw", "{TANK}", 283] call ACME_fnc_oxygenStored;', f"""
        [((_l select 3) select 1) isEqualTo [["{TANK}", 1, 282]], str _l] call _check;
        [((((_patient getVariable "acme_sked_gear") select 0) select 3) select 1) isEqualTo [["{TANK}", 1, 283]], "the kept copy was changed"] call _check;
    """)


def test_out_of_the_blanket_he_gets_the_tank_as_it_is_now():
    text = code(FUNCTIONS / "fn_hpmkDress.sqf")
    start = text.index('([_patient,"settle",')
    unpack = text[start:text.index("private _left = ", start)]
    execute(oxygen.setup() + stored() + kit(f'["uniform", [["{TANK}", 1, 283]]]', '["vest", [["mag", 2, 30]]]', f'["pack", [["{TANK}", 1, 1]]]') + f"""
        [_patient, "draw", "{TANK}", 283] call ACME_fnc_oxygenStored; [_patient, "draw", "{TANK}", 1] call ACME_fnc_oxygenStored;
        private _kept = _patient getVariable "acme_sked_gear";
        {adapt(unpack)}
        [_uni == "uniform" && {{_uniItems isEqualTo [["{TANK}", 1, 282]]}}, str _uniItems] call _check;
        [_vestClass == "vest" && {{_vestItems isEqualTo [["mag", 2, 30]]}}, str _vestItems] call _check;
        [_pack == "pack" && {{_packItems isEqualTo [["{TANK}_Empty", 1]]}}, str _packItems] call _check;
    """)


def test_the_kit_is_given_back_with_the_used_tank():
    for path in (SKED / "functions/fn_gearShow.sqf", SKED / "functions/fn_ownLoadout.sqf", FUNCTIONS / "fn_hpmkDress.sqf"):
        assert re.search(r'"settle",\s*_\w+', code(path)), path.name
    for path in (SKED / "functions/fn_gearShow.sqf", SKED / "functions/fn_gearHide.sqf", FUNCTIONS / "fn_hpmkDress.sqf"):
        assert re.search(r'setVariable \["acme_sked_gearOxygen",\s*nil,\s*true\]', code(path)), path.name


# ---------------------------------------------------------------- the probe (network-3)

def test_an_attached_tank_is_asked_every_four_seconds():
    execute(oxygen.setup() + """
        call _attach;
        private _probes = {count (_events select {(_x select 0) == "ACME_ventOxygenDraw"})};
        private _was = call _probes;
        for "_i" from 1 to 12 do {_serverTime = _serverTime + 1; [_patient] call ACME_fnc_ventOxygenTick;
            if ((_patient getVariable ["ACME_vent_o2Pending", []]) isNotEqualTo []) then {call _roundtrip;};};
        [(call _probes) - _was == 3, format ["%1 questions in 12 s", (call _probes) - _was]] call _check;
        [([_patient] call ACME_fnc_ventOxygenState) select 0, "attached all the time"] call _check;
    """)


def test_a_slow_answer_does_not_put_him_on_room_air():
    """Every question is answered a tick and a retry late: the answer before it still holds."""
    execute(oxygen.setup() + """
        call _attach; private _air = []; private _asked = -1;
        for "_i" from 1 to 40 do {
            _serverTime = _serverTime + 0.5;
            if !(([_patient] call ACME_fnc_ventOxygenState) select 1) then {_air pushBack _serverTime;};
            [_patient] call ACME_fnc_ventOxygenTick;
            if ((_patient getVariable ["ACME_vent_o2Pending", []]) isEqualTo []) then {_asked = -1;} else {
                if (_asked < 0) then {_asked = _serverTime;};
                if (_serverTime - _asked >= 2) then {call _roundtrip;};
            };
        };
        [_air isEqualTo [], format ["room air at %1", _air]] call _check;
    """)


# ---------------------------------------------------------------- the ventilator's oxygen alarm (evac-6)

def alarm(state):
    return drive_setup() + "private _clock = 50;" + "ACME_fnc_ventAlarmTick = {" + adapt(read("ventAlarmTick").replace("serverTime", "_clock")) + "};" + """
        _patient setVariable ["ACME_vent_fio2", 60]; _patient setVariable ["ACME_vent_o2Session", "s"];
        private _shows = {[_patient] call ACME_fnc_ventAlarmTick; "O2 SUPPLY" in (_patient getVariable ["ACME_vent_alarms", []])};
    """ + state


@pytest.mark.parametrize("state,shown", [
    ('_patient setVariable ["ACME_vent_o2Status", "EMPTY"];', True),
    ('_patient setVariable ["ACME_vent_o2Status", "UNAVAILABLE"];', True),
    ('_patient setVariable ["ACME_vent_o2Status", "CONNECTED"];', False),
    ('_patient setVariable ["ACME_vent_o2Status", "NONE"];', False),                                             # never attached, taken off
    ('_patient setVariable ["ACME_vent_o2Status", "EMPTY"]; _patient setVariable ["ACME_vent_fio2", 21];', False),  # room air is wanted
])
def test_the_ventilator_says_when_its_oxygen_is_gone(state, shown):
    execute(alarm(state) + f"""
        [(call _shows) isEqualTo {str(shown).lower()}, str (_patient getVariable "ACME_vent_alarms")] call _check;
        if ({str(shown).lower()}) then {{[(_patient getVariable "ACME_vent_alarmPrio") == 2, "not the beep of its other warnings"] call _check;}};
    """)


def test_the_silence_key_ends_it_only_when_the_tank_left_with_its_carrier():
    execute(alarm('_patient setVariable ["ACME_vent_o2Status", "EMPTY"];') + """
        call _shows; _patient setVariable ["ACME_vent_alarmSilencedUntil", 170];
        [call _shows, "an empty tank that is still attached goes on"] call _check;
        _patient setVariable ["ACME_vent_o2Status", "UNAVAILABLE"]; _patient setVariable ["ACME_vent_o2Session", ""];
        [!(call _shows) && {(_patient getVariable "ACME_vent_o2Status") == "NONE"}, "nothing left to disconnect, and it would never end"] call _check;
    """)


def test_the_oxygen_warning_is_heard_like_every_other_one():
    """B452: a silence that was for another alarm ends when the oxygen goes, and the silence key works on this one too."""
    execute(alarm('_patient setVariable ["ACME_vent_o2Status", "CONNECTED"]; _patient setVariable ["ACM_breathing_RespirationRate", 0];') + """
        call _shows; private _prio = _patient getVariable "ACME_vent_alarmPrio";
        [_prio == 3, "no alarm to silence"] call _check;
        _patient setVariable ["ACME_vent_alarmSilencedUntil", 170];
        _patient setVariable ["ACME_vent_o2Status", "UNAVAILABLE"]; _patient setVariable ["ACME_vent_o2Session", ""];
        [call _shows && {(_patient getVariable "ACME_vent_alarmSilencedUntil") == 0}, "still silenced: nobody hears it"] call _check;
        [call _shows, "gone before anybody saw it: that silence was for the other alarm"] call _check;
        [(_patient getVariable "ACME_vent_alarmPrio") == _prio, "the other alarm changed"] call _check;
        _clock = 60; _patient setVariable ["ACME_vent_alarmSilencedUntil", 180];
        [!(call _shows), "the silence key does not end it"] call _check;
    """)


def test_the_carrier_of_the_tank_leaves_the_game():
    execute(oxygen.setup() + """
        call _attach; _patient setVariable ["ACME_vent_o2Source", objNull];
        [_patient] call ACME_fnc_ventOxygenTick;
        [(_patient getVariable "ACME_vent_o2Status") == "UNAVAILABLE" && {(_patient getVariable "ACME_vent_o2Session") == ""}, "status"] call _check;
        [_patient] call ACME_fnc_ventOxygenTick;
        [(_patient getVariable "ACME_vent_o2Status") == "UNAVAILABLE", "forgotten a tick later"] call _check;
    """)


# ---------------------------------------------------------------- whose casualty was evacuated (evac-2)

def test_the_ticket_goes_to_the_casualtys_own_side():
    text = code(ROOT / "addons/evacuation/functions/fnc_defineEvacuationPoint.sqf")
    body = "{" + between(text, '"",\n{', "\n},") + "}"
    body = vm(body, engine={"deleteVehicle _casualty;": '_casualty setVariable ["ACM_evacuation_CasualtySide", nil];'}).replace("alive _casualty", "true")
    body = body.replace("ACM_core_", "ACM_evacuation_")
    execute(f"""
        private _tickets = []; {re.search(r"(\w+_fnc_)setCasualtyTicket", body).group(1)}setCasualtyTicket = {{_tickets pushBack _this;}};
        ace_dragging_fnc_dropObject_carry = {{}}; ace_common_fnc_displayTextStructured = {{}};
        _medic setVariable ["ace_dragging_carriedObject", _patient]; _patient setVariable ["ACM_evacuation_CasualtySide", 2];
        [objNull, _medic] call {body};
        [_tickets isEqualTo [[true, 2]], str _tickets] call _check;
    """)


# ---------------------------------------------------------------- vehicles that take litters (evac-3, evac-4)

def kinds():
    text = vm(code(SKED / "functions/fn_vehicleLitterKinds.sqf"))
    text = re.sub(r"private _cfg = [^;]+;", "private _cfg = _x;", text)
    text = re.sub(r'!isClass _cfg \|\| \{count getArray \([^{}]+?\) < 2\}', "!(_cfg in _bays)", text, count=1)
    text = text.replace("isClass _cfg", "(_cfg in _known)").replace('isClass (configFile >> "CfgVehicles" >> _x)', "(_x in _known)")
    text = text.replace("diag_log text", "_log pushBack")
    assert "configFile" not in text, text
    return """
        private _known = ["vtx_H60_base", "Heli_A", "Heli_B"]; private _bays = ["vtx_H60_base", "Heli_A"]; private _log = []; private _entries = [];
        ace_interact_menu_fnc_createAction = {_this}; ace_interact_menu_fnc_addActionToClass = {_entries pushBack _this;};
        acme_sked_vehicleLitterKinds = nil; acme_sked_vehicleLitterSet = nil; acme_sked_vehicleLitterMenus = nil;
        acme_sked_fnc_vehicleLitterKinds = {""" + text + "};"


def test_the_default_is_the_h60_as_before():
    execute(kinds() + """
        ["vtx_H60_base"] call acme_sked_fnc_vehicleLitterKinds;
        [acme_sked_vehicleLitterKinds isEqualTo ["vtx_H60_base"] && {_entries isEqualTo []} && {_log isEqualTo []}, "before postInit"] call _check;
        acme_sked_vehicleLitterMenus = []; [] call acme_sked_fnc_vehicleLitterKinds;
        [(_entries apply {_x select 0}) isEqualTo ["vtx_H60_base"], "one entry"] call _check;
        [((_entries select 0) select 2) isEqualTo ["ACE_MainActions"], "inside the existing menu"] call _check;
    """)


@pytest.mark.parametrize("own", ['["Heli_A"]', "[]"])
def test_a_missions_own_list_stays_while_the_setting_is_left_alone(own):
    execute(kinds() + f"""
        acme_sked_vehicleLitterKinds = {own};
        for "_i" from 1 to 2 do {{["vtx_H60_base"] call acme_sked_fnc_vehicleLitterKinds;}};
        [acme_sked_vehicleLitterKinds isEqualTo {own}, "overwritten by the default"] call _check;
    """ + """
        ["Heli_B"] call acme_sked_fnc_vehicleLitterKinds;
        [acme_sked_vehicleLitterKinds isEqualTo ["Heli_B"], "the server's own choice"] call _check;
        ["vtx_H60_base"] call acme_sked_fnc_vehicleLitterKinds;
        [acme_sked_vehicleLitterKinds isEqualTo ["vtx_H60_base"], "set back again"] call _check;
    """)


@pytest.mark.parametrize("change", ['acme_sked_vehicleLitterKinds = ["vtx_H60_base", "Heli_A"];', 'acme_sked_vehicleLitterKinds pushBack "Heli_A";'])
def test_a_list_the_mission_sets_after_the_start_stays_too(change):
    """The setting's script runs at the start, before a mission's init.sqf, and again whenever the settings are refreshed."""
    execute(kinds() + f"""
        ["vtx_H60_base"] call acme_sked_fnc_vehicleLitterKinds; {change}
        ["vtx_H60_base"] call acme_sked_fnc_vehicleLitterKinds;
        [acme_sked_vehicleLitterKinds isEqualTo ["vtx_H60_base", "Heli_A"], str acme_sked_vehicleLitterKinds] call _check;
    """)


@pytest.mark.parametrize("text,expected", [
    ("Heli_A, Heli_B", ["Heli_A", "Heli_B"]), ("Heli_A,Heli_B,", ["Heli_A", "Heli_B"]), ("", []), (" ", []),
    ("[''Heli_A'',''Heli_B'']", ["Heli_A", "Heli_B"]),
])
def test_the_setting_is_read_however_it_is_written(text, expected):
    names = "[" + ", ".join(f'"{n}"' for n in expected) + "]"
    execute(kinds() + f'["{text}"] call acme_sked_fnc_vehicleLitterKinds; [acme_sked_vehicleLitterKinds isEqualTo {names}, str acme_sked_vehicleLitterKinds] call _check;')


def test_a_class_added_during_the_game_gets_one_entry_and_the_server_hears_of_a_wrong_one():
    execute(kinds() + """
        acme_sked_vehicleLitterMenus = []; ["vtx_H60_base"] call acme_sked_fnc_vehicleLitterKinds;
        ["vtx_H60_base, Heli_B, Nothing"] call acme_sked_fnc_vehicleLitterKinds;
        ["vtx_H60_base, Heli_B, Nothing"] call acme_sked_fnc_vehicleLitterKinds;
        [(_entries apply {_x select 0}) isEqualTo ["vtx_H60_base", "Heli_B"], str (_entries apply {_x select 0})] call _check;
        private _first = _log select [0, 2];
        [((_first select 0) find "Heli_B has no cargo bay") >= 0 && {((_first select 1) find "Nothing is not a vehicle") >= 0}, str _first] call _check;
    """)


def litters():
    """Two or three litters with casualties in a vehicle."""
    return """
        private _vehicle = missionNamespace; private _one = parsingNamespace; private _two = uiNamespace;
        private _names = createHashMap; private _asks = [];
        _one setVariable ["who", "Miller"]; _two setVariable ["who", "Kane"];
        _one setVariable ["acme_sked_patient", _one]; _two setVariable ["acme_sked_patient", _two];
        _one setVariable ["acme_sked_inVehicle", _vehicle]; _two setVariable ["acme_sked_inVehicle", _vehicle];
        _vehicle setVariable ["acme_sked_litters", [_one, objNull, _two]];
        ace_common_fnc_getName = {(_this select 0) getVariable "who"};
        ace_medical_treatment_fnc_getTriageStatus = {[[0, "None"], [3, "Immediate"]] select ((_this select 0) isEqualTo _two)};
        ace_interact_menu_fnc_createAction = {_this}; private _stands = true;
        acme_sked_fnc_vehicleStands = {_stands}; acme_sked_fnc_vehicleLitter = {_asks pushBack _this;};
        private _seated = []; acme_sked_fnc_vehicleSeated = {_seated}; ace_common_fnc_isAwake = {(_this select 0) getVariable ["awake", false]};
    """


def test_with_several_litters_the_menu_names_each_and_offers_all():
    text = vm(code(SKED / "functions/fn_vehicleLitterActions.sqf")).replace("netId _x", '(_x getVariable "who")')
    text = re.sub(r"!isNull _x\b", "!(_x isEqualTo objNull)", text)
    execute(litters() + "private _menu = {" + text + """};
        private _rows = [_vehicle, _medic] call _menu;
        [(_rows apply {(_x select 0) select 1}) isEqualTo ["All (2)", "Miller", "Kane (Immediate)"], str (_rows apply {(_x select 0) select 1})] call _check;
        private _kane = (_rows select 2) select 0; [_vehicle, _medic, _kane select 6] call (_kane select 3);
        private _all = (_rows select 0) select 0; [_vehicle, _medic] call (_all select 3);
        [((_asks select 0) select 1) isEqualTo _two && {((_asks select 1) select 1) isEqualTo objNull}, "wrong litter asked for"] call _check;
        [[_vehicle, _medic, _two] call (_kane select 4), "offered while it is in there"] call _check;
        _two setVariable ["acme_sked_inVehicle", objNull]; [!([_vehicle, _medic, _two] call (_kane select 4)), "out already"] call _check;
        _vehicle setVariable ["acme_sked_litters", [_one]]; [([_vehicle, _medic] call _menu) isEqualTo [], "one litter needs no list"] call _check;
    """)


def out_all():
    text = code(SKED / "functions/fn_request.sqf")
    start = text.index('if (_action == "vehicleLitterOutAll")')
    body = text[text.index("{", start) + 1:text.index("\n};", start)]
    body = null_checks(body)
    body = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", body)
    return litters() + SAY + """
        private _later = []; CBA_fnc_waitAndExecute = {_later pushBack _this;}; private _told = []; CBA_fnc_targetEvent = {_told pushBack ((_this select 1) select 0);};
        private _gap = 2; acme_sked_fnc_vehicleGap = {_gap}; private _full = []; private _set = [];
        acme_sked_fnc_srvVehicleLitter = {params ["", "_l"]; if (_l in _full) exitWith {false}; _set pushBack _l; _l setVariable ["acme_sked_inVehicle", objNull]; true};
        private _ask = {params ["_actor", "_target"]; """ + adapt(body) + """};
        private _run = {{(_x select 1) call (_x select 0);} forEach _later;};
    """


def test_all_litters_are_set_down_one_after_the_other():
    execute(out_all() + """
        [_medic, _vehicle] call _ask;
        [(_later apply {_x select 2}) isEqualTo [0, 0.5] && {_set isEqualTo []}, "in one moment"] call _check;
        call _run; [_set isEqualTo [_one, _two] && {_told isEqualTo []}, str _told] call _check;
    """)


@pytest.mark.parametrize("change,text", [
    ("_full = [_two];", "No room to put everybody down here. Still in the vehicle: Kane."),
    ("_full = [_one, _two];", "No room to put everybody down here. Still in the vehicle: Miller, Kane."),
    ("_stands = false;", "Still in the vehicle: Miller, Kane."),
])
def test_he_hears_who_stayed_in_the_vehicle(change, text):
    execute(out_all() + f'[_medic, _vehicle] call _ask; {change} call _run; [_told isEqualTo ["{text}"], str _told] call _check;')


# (B452: those in the seats come out too, after the litters, as ACE takes them out)

def test_all_counts_and_takes_out_those_in_the_seats():
    text = vm(code(SKED / "functions/fn_vehicleLitterActions.sqf")).replace("netId _x", '(_x getVariable "who")')
    text = re.sub(r"!isNull _x\b", "!(_x isEqualTo objNull)", text)
    execute(litters() + "private _menu = {" + text + """};
        _seated = [_patient]; private _names = ([_vehicle, _medic] call _menu) apply {(_x select 0) select 1};
        [_names isEqualTo ["All (3, 1 in Seats)", "Miller", "Kane (Immediate)"], str _names] call _check;
        _vehicle setVariable ["acme_sked_litters", [_one]]; _names = ([_vehicle, _medic] call _menu) apply {(_x select 0) select 1};
        [_names isEqualTo ["All (2, 1 in Seats)", "Miller"], str _names] call _check;
        _vehicle setVariable ["acme_sked_litters", []]; [([_vehicle, _medic] call _menu) isEqualTo [], "no litter, no list"] call _check;
    """)


@pytest.mark.parametrize("change,comes", [("", True), ('_patient setVariable ["awake", true];', False), ('_patient setVariable ["seat", objNull];', False), ("_stands = false;", False)])
def test_those_in_the_seats_follow_the_litters(change, comes):
    source = out_all().replace("{(objNull) isNotEqualTo _vehicle}", '{(_patient getVariable ["seat", _vehicle]) isNotEqualTo _vehicle}').replace(
        "private _told = []; CBA_fnc_targetEvent = {", "private _unloads = []; private _told = []; CBA_fnc_targetEvent = {if ((_this select 0) == \"ace_unloadPersonEvent\") exitWith {_unloads pushBack (_this select 1);}; ")
    assert "getVariable [\"seat\"" in source and "_unloads pushBack" in source
    execute(source + f"""
        _seated = [_patient]; [_medic, _vehicle] call _ask; {change} call _run;
        [(_later apply {{_x select 2}}) isEqualTo [0, 0.5, 1], "order"] call _check;
        [_unloads isEqualTo {"[[_patient, _vehicle, _medic]]" if comes else "[]"}, str _unloads] call _check;
    """)


def test_nothing_is_set_down_from_far_away_or_while_it_moves():
    execute(out_all() + """
        _gap = 6.6; [_medic, _vehicle] call _ask; _gap = 2; _stands = false; [_medic, _vehicle] call _ask;
        [_later isEqualTo [], "asked for from too far, or moving"] call _check;
    """)


# ---------------------------------------------------------------- refusals (menus-7)

@pytest.mark.parametrize("want,kind,done,refused", [
    ("litter", "litter", True, False), ("litter", "litter", False, True), ("litter", "", True, True),
    ("rack", "rack", True, False), ("rack", "rack", False, True), ("rack", "seat", True, True), ("seat", "seat", True, False),
])
def test_a_transfer_the_server_cannot_make_is_answered(want, kind, done, refused):
    text = code(SKED / "functions/fn_request.sqf")
    start = text.index('if (_action in ["transfer_cot"')
    body = text[text.index("{", start) + 1:text.index("\n};", start)]
    body = re.sub(r"_selectedPatient != _patient", "_selectedPatient isNotEqualTo _patient", body).replace("serverTime", "100")
    body = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", null_checks(body))
    execute(f"""
        private _litter = missionNamespace; private _dest = parsingNamespace; private _told = [];
        _litter setVariable ["acme_sked_patient", _patient]; CBA_fnc_targetEvent = {{_told pushBack _this;}};
        acme_sked_fnc_transferKind = {{"{kind}"}}; acme_sked_fnc_moveStart = {{}}; acme_sked_fnc_sendLocal = {{}};
        acme_sked_fnc_srvLoad = {{[objNull, _dest] select {str(done).lower()}}}; acme_sked_fnc_srvVehicleLitter = {{{str(done).lower()}}};
        private _ask = {{params ["_actor", "_action", "_target", "_extra", "_selectedPatient"]; {adapt(body)}}};
        [_medic, "transfer_{want}", _litter, _dest, _patient] call _ask;
        [(count _told == 1) isEqualTo {str(refused).lower()}, str _told] call _check;
        if ({str(refused).lower()}) then {{[(_told select 0) isEqualTo ["acme_sked_transferRefused", [_litter, _dest], _medic], "to whom"] call _check;}};
    """)


def test_a_casualty_who_left_that_litter_meanwhile_is_said():
    """Two medics move the same casualty: the second one's wait ends at once, and nothing is done to the litter."""
    text = code(SKED / "functions/fn_request.sqf")
    start = text.index('if (_action in ["transfer_cot"')
    body = text[text.index("{", start) + 1:text.index("\n};", start)].replace("serverTime", "100")
    body = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", null_checks(body.replace("_selectedPatient != _patient", "_selectedPatient isNotEqualTo _patient")))
    execute(f"""
        private _litter = missionNamespace; private _dest = parsingNamespace; private _told = []; private _done = 0;
        CBA_fnc_targetEvent = {{_told pushBack _this;}}; acme_sked_fnc_transferKind = {{"litter"}}; acme_sked_fnc_srvLoad = {{_done = _done + 1; _dest}};
        private _ask = {{params ["_actor", "_action", "_target", "_extra", "_selectedPatient"]; {adapt(body)}}};
        {{
            _litter setVariable ["acme_sked_patient", _x]; [_medic, "transfer_litter", _litter, _dest, _patient] call _ask;
        }} forEach [objNull, _medic];
        [_told isEqualTo [["acme_sked_transferRefused", [_litter, _dest, "This casualty is not on that litter any more."], _medic],
            ["acme_sked_transferRefused", [_litter, _dest, "This casualty is not on that litter any more."], _medic]] && {{_done == 0}}, str _told] call _check;
    """)


def seat():
    text = null_checks(code(SKED / "functions/fn_loadLocal.sqf"))
    for old, new in (("!local _patient", "!_his"), ("!alive _patient", "!_lives"), ("detach _patient;", "_loose = _loose + 1;"), ("isNull objectParent _patient", "!_sits")):
        assert old in text, old
        text = text.replace(old, new)
    text = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", text)
    return """
        private _litter = missionNamespace; private _vehicle = parsingNamespace; private _his = true; private _lives = true; private _sits = false;
        private _loose = 0; private _told = []; private _wait = []; private _aligned = 0;
        CBA_fnc_targetEvent = {_told pushBack _this;}; CBA_fnc_localEvent = {}; CBA_fnc_waitUntilAndExecute = {_wait = _this;};
        acme_sked_fnc_align = {_aligned = _aligned + 1;}; acme_sked_fnc_poseGuard = {};
        _patient setVariable ["acme_sked_litter", _litter]; _litter setVariable ["acme_sked_patient", _patient];
        private _load = {[_patient, _vehicle, _medic, _litter] call {""" + adapt(text) + "}};"


@pytest.mark.parametrize("state", ["_his = false;", "_lives = false;", "_sits = true;", '_patient setVariable ["acme_sked_litter", objNull];',
                                   '_patient setVariable ["acme_sked_loading", true];'])
def test_a_seat_refused_on_the_casualtys_machine_is_answered(state):
    execute(seat() + state + """ call _load;
        [_told isEqualTo [["acme_sked_transferRefused", [_litter, _vehicle, "This casualty cannot be loaded right now."], _medic]], str _told] call _check;
        [_loose == 0 && {_wait isEqualTo []}, "loaded all the same"] call _check;
    """)


@pytest.mark.parametrize("sits", [True, False])
def test_no_seat_after_all_is_answered_and_a_seat_is_not(sits):
    execute(seat() + f"""
        call _load; [_loose == 1 && {{_told isEqualTo []}} && {{_wait select 3 == 3}}, "refused too early"] call _check;
        _sits = {str(sits).lower()}; (_wait select 2) call (_wait select 4);
        [(_told apply {{_x select 1}}) isEqualTo {'[]' if sits else '[[_litter, _vehicle, "No seat was free for this casualty."]]'}, str _told] call _check;
        [_aligned == {int(not sits)}, "his place on the litter"] call _check;
    """)


def waiting():
    """The wait after a click on a destination, with the handler of a refusal."""
    handler = between(code(SKED / "XEH_postInit.sqf"), '["acme_sked_transferRefused", {', "}] call CBA_fnc_addEventHandler;")
    handler = handler.replace("(findDisplay 46)", "_display")
    assert "_display getVariable" in handler
    select = code(SKED / "functions/fn_transferSelect.sqf")
    wait = select[select.index("            [{\n"):]
    wait = wait[wait.index("[{"):wait.index("call CBA_fnc_waitUntilAndExecute")].rstrip()
    wait = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", wait).replace("attachedTo _patient == _lit", "false")
    wait = wait.replace("_lit != _source", "_lit isNotEqualTo _source")
    return SAY + """
        private _display = missionNamespace; private _source = parsingNamespace; private _dest = uiNamespace; private _kind = "litter";
        private _selection = [_medic, _source, true, _patient, true, [_dest, "litter", false]];
        _display setVariable ["acme_transferSelection", _selection];
        private _refused = {""" + adapt(handler) + "}; private _wait = " + adapt(wait) + ";"


def test_a_refusal_ends_the_wait_with_one_message():
    execute(waiting() + """
        [!((_wait select 2) call (_wait select 0)), "waits"] call _check;
        [_source, _dest] call _refused;
        [!(_selection select 4) && {_said isEqualTo ["That place is not free any more."]}, str _said] call _check;
        [(_wait select 2) call (_wait select 0), "goes on waiting"] call _check;
        (_wait select 2) call (_wait select 1); (_wait select 2) call (_wait select 4);
        [count _said == 1, str _said] call _check;
    """)


def test_the_reason_that_came_with_a_refusal_is_said():
    execute(waiting() + '[_source, _dest, "No seat was free for this casualty."] call _refused; [_said isEqualTo ["No seat was free for this casualty."], str _said] call _check;')


def test_a_late_refusal_does_not_end_the_next_transfer():
    execute(waiting() + """
        [_source, _patient] call _refused; [_patient, _dest] call _refused;
        [(_selection select 4) && {_said isEqualTo []}, "ended by another one's refusal"] call _check;
        (_wait select 2) call (_wait select 1); [_said isEqualTo ["Patient transferred."] && {!(_selection select 4)}, str _said] call _check;
    """)


def test_a_wait_that_runs_out_says_so():
    execute(waiting() + '(_wait select 2) call (_wait select 4); [_said isEqualTo ["Patient transfer could not be confirmed."], str _said] call _check;')


@pytest.mark.parametrize("free,near,said", [
    (False, True, "This litter is not free or too far away."), (True, False, "No casualty within reach of the litter."),
])
def test_loading_says_what_is_missing(free, near, said):
    text = vm(code(SKED / "functions/fn_strapNearest.sqf").split('private _move = "";')[0])
    text = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", text)
    text = text.replace("_player distance _patient", "1").replace("_patient distance _litter", "1")
    execute(SAY + f"""
        private _litter = missionNamespace; uiNamespace setVariable ["ace_interact_menu_cursorMenuOpened", false];
        acme_sked_fnc_canHandleEmpty = {{{str(free).lower()}}}; acme_sked_fnc_findCasualty = {{[objNull, _patient] select {str(near).lower()}}};
        acme_sked_fnc_validCasualty = {{true}};
        [_medic, _litter] call {{ {text} }};
        [_said isEqualTo ["{said}"], str _said] call _check;
    """)


@pytest.mark.parametrize("there,reach,said", [
    (False, 1, "That line is gone. Nothing was given."), (True, 6, "You are too far from the casualty. Nothing was given."), (True, 1, ""),
])
def test_an_injection_that_gives_nothing_says_so(there, reach, said):
    text = code(FUNCTIONS / "fn_skInjectSite.sqf")
    start = text.index("if (!_selectedPresent) exitWith")
    block = text[start:text.index("\n};", start) + 3]
    execute(SAY + f"""
        private _selectedPresent = {str(there).lower()}; ACME_fnc_patientInteractionDistance = {{{reach}}}; private _given = false;
        call {{ {adapt(block)} _given = true; }};
        [(_said param [0, ""]) isEqualTo "{said}" && {{_given isEqualTo {str(not said).lower()}}}, str _said] call _check;
    """)


def test_a_line_gone_at_the_confirmation_is_said_too():
    text = code(FUNCTIONS / "fn_skConfirmInjection.sqf")
    start = text.index("if (!_present) exitWith {")
    block = text[start:text.index("\n};", start) + 3]
    execute(SAY + f"""
        private _present = false; private _drawn = 0; ACME_fnc_skBodyActionRender = {{_drawn = _drawn + 1;}};
        uiNamespace setVariable ["ACME_SK_PendingInjection", ["leftarm"]];
        private _got = call {{ {adapt(block)} true }};
        [!_got && {{_drawn == 1}} && {{(uiNamespace getVariable "ACME_SK_PendingInjection") isEqualTo []}} && {{_said isEqualTo ["That line is gone. Nothing was given."]}}, str _said] call _check;
    """)


# ---------------------------------------------------------------- the litter's own menu (menus-3)

def test_load_casualty_works_by_itself_and_the_tow_handle_is_on_the_first_level():
    config = (SKED / "config.cpp").read_text(encoding="utf-8")
    entry = between(config, "class acme_sked_strapNearest {", "};")
    assert 'statement = "[_player, _target] call acme_sked_fnc_strapNearest";' in entry
    assert "insertChildren" in entry and "Load Casualty (%1)" in entry
    assert "class acme_movement" not in config
    assert len(re.findall(r"\n {16}class acme_sked_towHandle \{", config)) == 2, "inside ACE_MainActions of both litters"


def test_the_entry_names_the_casualty_it_would_load():
    config = (SKED / "config.cpp").read_text(encoding="utf-8")
    line = re.search(r'modifierFunction = "(.+acme_sked_fnc_findCasualty.+)";', config).group(1)
    line = line.replace("isNull _near", "(_near isEqualTo objNull)")
    execute(f"""
        private _found = _patient; acme_sked_fnc_findCasualty = {{_found}}; ace_common_fnc_getName = {{"Miller"}};
        private _named = {{params ["_target", "_player"]; {line}}};
        private _action = ["id", "Load Casualty"]; [_medic, _medic, [], _action] call _named;
        [(_action select 1) == "Load Casualty (Miller)", _action select 1] call _check;
        _found = objNull; _action = ["id", "Load Casualty"]; [_medic, _medic, [], _action] call _named;
        [(_action select 1) == "Load Casualty", _action select 1] call _check;
    """)


# ---------------------------------------------------------------- bearers at the ends (menus-2, the hint only)

def bearer():
    text = code(SKED / "functions/fn_bearerLocal.sqf")
    start = text.index('if !(_litter getVariable ["acme_sked_side", false]) then {')
    block = text[start:text.index("\n        };", start) + 11]
    block = re.sub(r"!isNull _x && \{alive _x\}", "!(_x isEqualTo objNull)", block).replace("currentWeapon _unit", "_weapon")
    return SAY + """
        private _litter = missionNamespace; private _unit = _medic; private _args = [_unit, _litter]; private _can = false; private _weapon = "";
        acme_sked_fnc_bearerLimits = {[2, 4]}; acme_sked_fnc_canLift = {_can};
        _litter setVariable ["acme_sked_side", false]; _litter setVariable ["acme_sked_lifted", false];
        private _look = {""" + adapt(block) + "};"


def test_a_bearer_at_an_end_is_told_once_what_is_missing():
    # (B452: a left click lifts it; until then he was sent through the self menu)
    execute(bearer() + """
        _litter setVariable ["acme_sked_bearers", [_unit, objNull, objNull, objNull]];
        call _look; call _look;
        [_said isEqualTo ["Waiting for a partner at another handle. Right-click to let go."], str _said] call _check;
        _litter setVariable ["acme_sked_bearers", [_unit, _patient, objNull, objNull]];
        call _look; [count _said == 1, "not ready to be lifted yet"] call _check;
        _can = true; call _look; call _look;
        [count _said == 2 && {(_said select 1) == "Ready to lift: left-click."}, str _said] call _check;
        _litter setVariable ["acme_sked_lifted", true]; call _look; _litter setVariable ["acme_sked_lifted", false]; call _look;
        [count _said == 2, "said to those who have just set it down"] call _check;
    """)


def test_at_the_sides_nothing_new_is_said():
    execute(bearer() + '_litter setVariable ["acme_sked_side", true]; _litter setVariable ["acme_sked_bearers", [_unit]]; call _look; [_said isEqualTo [], str _said] call _check;')


# ---------------------------------------------------------------- a bag left on a stand (evac-9)

def moving():
    text = code(FUNCTIONS / "fn_ivStandServer.sqf")
    body = between(text, 'case "moving": {', '\n    };\n    case "request"')
    body = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", body)
    body = body.replace('isKindOf "ACME_IVCarabiner"', "call _kindOf").replace("alive _x", "true").replace("_x distance _patient", '(_x getVariable ["far", 1])')
    body = body.replace("allPlayers", "_players")
    return """
        private _stand = missionNamespace; private _far = parsingNamespace; _far setVariable ["far", 9]; _medic setVariable ["far", 1]; _patient setVariable ["far", 0];
        private _players = [_medic, _far, _patient]; private _board = false; private _onBoard = {_board}; private _cord = false; private _kindOf = {_cord};
        private _told = []; private _message = {_told pushBack _this;};
        ACME_ivStand_hung = [[_stand, 0, _patient, "jip", "leftarm", []], [_stand, 1, _patient, "jip2", "rightarm", []]];
        private _moves = {private _args = _this; """ + adapt(body) + "};"


@pytest.mark.parametrize("state,kind,told", [
    ("", "drag", "stand"), ("_cord = true;", "aceCarry", "cord"), ("_board = true;", "drag", None), ("", "vehicle", None),
    # (off his own Talon onto another litter: its pole stays with it, and is still his when the move is announced)
    ("_board = true;", "transfer", "stand"), ("", "transfer", "stand"), ("_board = true;", "vehicle", None),
    ("ACME_ivStand_hung = [];", "drag", None), ('(ACME_ivStand_hung select 0) set [2, _medic]; (ACME_ivStand_hung select 1) set [2, _medic];', "drag", None),
])
def test_whoever_moves_him_hears_of_the_bag_on_the_stand(state, kind, told):
    expected = f'[[_medic, "IV bag still on the {told}: take it down before you move him."]]' if told else "[]"
    execute(moving() + state + f'[_patient, "{kind}"] call _moves; [_told isEqualTo {expected}, str _told] call _check;')


def test_the_server_listens_to_the_move_and_a_client_cannot_ask_as_the_server():
    text = code(FUNCTIONS / "fn_ivStandInit.sqf")
    server = text[text.index("if (isServer) then {"):]
    assert '["moving", _this] call ACME_fnc_ivStandServer' in between(server, '["acme_patient_moving", {', "}] call CBA_fnc_addEventHandler;")
    assert '["request", _this select [0,7]] call ACME_fnc_ivStandServer' in server


# ---------------------------------------------------------------- the pole through a ride in a seat (evac-7)

def ride():
    stow = vm(code(SKED / "functions/fn_srvStow.sqf"))
    stow = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", stow).replace("isNull objNull", "false").replace("deleteVehicle _litter;", "_gone = true;")
    stow = stow.replace("maxLoad objNull", "_room").replace('"ACME_ivStand_rideIn", objNull', '"ACME_ivStand_rideIn", _vehicle')
    show = code(SKED / "functions/fn_srvRestore.sqf")
    show = show[show.index("private _litter = [objNull, _patient, _open, true]"):]
    show = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", null_checks(show)).replace("attachedTo _patient", '(_patient getVariable ["on", objNull])')
    return """
        private _litter = missionNamespace; private _pole = parsingNamespace; private _vehicle = uiNamespace; private _gone = false; private _room = 100;
        _patient setVariable ["acme_sked_litter", _litter]; _litter setVariable ["acme_talon_pole", _pole]; _pole setVariable ["acme_talon_step", 13];
        _pole setVariable ["ACME_ivStand_holder", _pole]; _pole setVariable ["ACME_ivStand_seatLines", []];
        acme_sked_fnc_isFieldCot = {false}; acme_sked_fnc_srvRelease = {}; acme_sked_fnc_srvDragOn = {}; acme_sked_fnc_sendLocal = {};
        private _arm = ["leftarm", [2, true, "bag-a"]]; private _leg = ["rightleg", [0, false, "bag-b"]];
        ACME_ivStand_hung = [[_pole, 0, _patient, "jip", _arm select 0, _arm select 1], [_medic, 0, _patient, "jip", "leftleg", []], [_pole, 1, _medic, "jip", "rightarm", []]];
        private _poles = []; private _hangs = []; private _back = 0; private _later = [];
        acme_sked_fnc_talonPole = {_poles pushBack _this;}; ACME_fnc_ivStandServer = {_hangs pushBack _this;};
        CBA_fnc_waitUntilAndExecute = {_later pushBack _this;}; CBA_fnc_waitAndExecute = {(_this select 1) call (_this select 0);};
        private _loaded = _litter; acme_sked_fnc_srvLoad = {_loaded}; private _giveBack = {_back = _back + 1;}; private _open = _litter;
        private _stow = {""" + stow + "}; private _restore = {private _pole = _this; " + adapt(show) + "};"


def test_the_pole_and_its_bags_are_kept_for_the_ride():
    execute(ride() + """
        [_patient] call _stow;
        [_gone && {(_patient getVariable "acme_sked_stowedPole") isEqualTo [13, [_arm]]}, str (_patient getVariable "acme_sked_stowedPole")] call _check;
        [(_pole getVariable "ACME_ivStand_rideIn") isEqualTo _vehicle, "the staged set stays behind"] call _check;
    """)


def test_a_bag_the_watch_took_down_a_moment_before_is_kept_as_well():
    execute(ride() + """
        ACME_ivStand_hung = []; _pole setVariable ["ACME_ivStand_seatLines", [_leg + [_nowTime - 1], _arm + [_nowTime - 60]]];
        [_patient] call _stow;
        [(_patient getVariable "acme_sked_stowedPole") isEqualTo [13, [_leg]], str (_patient getVariable "acme_sked_stowedPole")] call _check;
    """)


def test_without_a_pole_an_old_ride_is_forgotten():
    execute(ride() + """
        _patient setVariable ["acme_sked_stowedPole", [0, [_arm]]]; _litter setVariable ["acme_talon_pole", objNull];
        [_patient] call _stow; [(_patient getVariable "acme_sked_stowedPole") isEqualTo [], "kept"] call _check;
    """)


def test_back_on_a_litter_the_pole_stands_as_high_and_the_bags_hang():
    execute(ride() + """
        [13, [_arm, _leg]] call _restore;
        [_poles isEqualTo [[_litter, "restore", objNull, objNull, [13]]] && {_hangs isEqualTo []}, "before he lies on it"] call _check;
        private _w = _later select 0; [(_w select 3) > 15, "gives up while he still settles from a fall (9 s)"] call _check;
        [!((_w select 2) call (_w select 0)), "waits for him"] call _check;
        _patient setVariable ["on", _litter]; [(_w select 2) call (_w select 0), "lies on it"] call _check;
        (_w select 2) call (_w select 1);
        [(_hangs apply {(_x select 1) select [3, 5]}) isEqualTo [[objNull, "leftarm", _arm select 1, "", true], [objNull, "rightleg", _leg select 1, "", true]], str _hangs] call _check;
        _hangs = []; _patient setVariable ["acme_sked_litter", objNull]; (_w select 2) call (_w select 1);
        [_hangs isEqualTo [], "unstrapped meanwhile"] call _check;
    """)


@pytest.mark.parametrize("loaded,pole,back,poles", [("objNull", "[13, []]", 1, 0), ("_litter", "[]", 0, 0), ("_litter", "[0, []]", 0, 1)])
def test_no_litter_no_pole(loaded, pole, back, poles):
    execute(ride() + f'_loaded = {loaded}; {pole} call _restore; [_back == {back} && {{count _poles == {poles}}} && {{_later isEqualTo []}}, "wrong"] call _check;')


def test_only_the_server_itself_restores_a_pole():
    # (a client's "restore" is the casualty's, and ends there: no request reaches the pole with that word)
    request = code(SKED / "functions/fn_request.sqf")
    assert request.count('"restore"') == 1
    assert request.index('if (_action == "restore") exitWith {[_actor] call acme_sked_fnc_srvRestore;};') < request.index("acme_sked_fnc_talonPole")
    pole = code(SKED / "functions/fn_talonPole.sqf")
    for line in ('if (!(_op in ["swap","transport","restore"]) &&', 'if (_op in ["poleAttach","restore"] && {isNull _head}) then {',
                 'if (_op in ["poleAttach","swap","transport","restore"]) then {', 'if (_op in ["poleAttach","swap","restore"]) then {'):
        assert line in pole, line


@pytest.mark.parametrize("adjust,step", [("[0]", 0), ("[13]", 13), ("[27]", 27), ("[40]", 27), ("[]", 27)])
def test_the_pole_is_as_high_as_it_was(adjust, step):
    line = re.search(r'if \(_op == "restore"\) then \{_step = [^}]+\};', code(SKED / "functions/fn_talonPole.sqf")).group(0)
    execute(f'private _op = "restore"; private _step = 5; private _adjust = {adjust}; {line} [_step == {step}, str _step] call _check;')


def test_the_watch_tells_the_pole_what_hung_on_it():
    text = code(FUNCTIONS / "fn_ivStandServer.sqf")
    start = text.index('if (_why == "casualty in a vehicle"')
    block = text[start:text.index("\n                };", start) + 19]
    execute("""
        private _stand = parsingNamespace; private _litter = missionNamespace; private _part = "leftarm"; private _line = [2, true, "a"];
        _patient setVariable ["acme_sked_litter", _litter]; _litter setVariable ["acme_talon_pole", _stand]; _stand setVariable ["ACME_ivStand_seatLines", []];
        private _down = {private _why = _this; """ + adapt(block) + """};
        "bag ran dry" call _down; [(_stand getVariable "ACME_ivStand_seatLines") isEqualTo [], "a dry bag"] call _check;
        "casualty in a vehicle" call _down; [(_stand getVariable "ACME_ivStand_seatLines") isEqualTo [["leftarm", _line, _nowTime]], "not kept"] call _check;
        _litter setVariable ["acme_talon_pole", _medic]; "casualty in a vehicle" call _down;
        [count (_stand getVariable "ACME_ivStand_seatLines") == 1, "a stand that is not his litter's"] call _check;
    """)


@pytest.mark.parametrize("alive,where", [(True, "_vehicle"), (False, "_ground")])
def test_a_staged_set_rides_along_once(alive, where):
    text = code(FUNCTIONS / "fn_ivStandServer.sqf")
    start = text.index("private _cargo = magazinesAmmoCargo _holder;\n                if (_cargo isNotEqualTo []) then {")
    block = text[start:text.index("deleteVehicle _holder;", start)]
    for old, new in (("magazinesAmmoCargo _holder", "_cargoNow"), ("alive _drop", str(alive).lower()), ("alive _x", "true"), ("objectParent _x", "_vehicle"),
                     ("_x distance _holder", "1"), ("allPlayers", "[_medic]"), ("_drop addMagazineAmmoCargo", "_added pushBack [_drop] +")):
        assert old in block, old
        block = block.replace(old, new)
    block = re.sub(r"createVehicle \[.*?\]\s*;", "_ground;", block)
    block = block.replace("_added pushBack [_drop] + [_x select 0, 1, _x select 1]", "_added pushBack [_drop, _x select 0, 1, _x select 1]")
    execute(f"""
        private _holder = missionNamespace; private _vehicle = parsingNamespace; private _ground = uiNamespace; private _added = []; private _told = [];
        _holder setVariable ["ACME_ivStand_rideIn", _vehicle]; CBA_fnc_targetEvent = {{_told pushBack _this;}};
        private _cargoNow = [["ACME_PreparedSet", 41]];
        {adapt(block)}
        [_added isEqualTo [[{where}, "ACME_PreparedSet", 1, 41]], str _added] call _check;
        [count _told == {int(alive)}, "told"] call _check;
    """)
