"""B452: a sealed vehicle that took gas in through a door becomes clean again after some minutes in clean air.

It stayed contaminated for the whole mission. The server's look at the contaminated vehicles runs here in SQF-VM;
which vehicle stands in which zone is the engine's own area test and is a stand-in here.
"""
import re

from test_b451_gas_repairs import CBRN, SETUP, real
from test_b451_hands_free import code
from test_menu_death_lifecycle import F, execute
from test_second_search_20261224 import source

AIR = source(CBRN.format("vehicleAirOut"))
POST = code(F.parents[1] / "cbrn/XEH_postInit.sqf")
PREP = (F.parents[1] / "cbrn/XEH_PREP.hpp").read_text(encoding="utf-8")


def look(steps):
    # (every value that is sent goes through _setVar of the gas tests, which notes it)
    body = AIR
    for old, new in ((r"\bisServer\b", "_server"), (r"\bvehicles\b", "_all"), (r"\bCBA_missionTime\b", "_time"),
                     (r"\(_zones findIf \{_vehicle inArea _x\}\) >= 0", "(_vehicle in _inGas)")):
        assert re.search(old, body), old
        body = re.sub(old, new, body)
    body = real(body)
    execute(SETUP + f"""
        private _server = true; private _time = 1000;
        private _car = _medic; private _truck = _patient; private _all = [_car, _truck]; private _inGas = [];
        ACM_CBRN_HazardType_Array = ["Chemical_CS"];
        missionNamespace setVariable ["ACM_CBRN_chemical_cs_HazardZones", createHashMapFromArray [[1, ["x", "zone"]]]];
        {{_x setVariable ["ACM_CBRN_Vehicle_Contaminated_State", false]; _x setVariable ["ACM_CBRN_Vehicle_Exposed_State", false]; _x setVariable ["ACM_CBRN_Vehicle_CleanAirSince", -1];}} forEach _all;
        private _dirty = {{_this getVariable ["ACM_CBRN_Vehicle_Contaminated_State", false]}};
        private _pass = {{_time = _time + 30; call {{{body}}};}};
        {steps}
    """)


def test_five_minutes_in_clean_air_make_it_clean():
    look("""
        _car setVariable ["ACM_CBRN_Vehicle_Contaminated_State", true];
        call _pass;
        for "_i" from 1 to 9 do {call _pass; [_car call _dirty, "clean after " + str (_i * 30) + " s"] call _check;};
        call _pass;
        [!(_car call _dirty), "still contaminated after 5 minutes"] call _check;
        // the other vehicle was never touched
        [(_truck getVariable "ACM_CBRN_Vehicle_CleanAirSince") == -1, "a clean vehicle was timed"] call _check;
    """)


def test_back_in_the_gas_the_count_starts_again():
    look("""
        _car setVariable ["ACM_CBRN_Vehicle_Contaminated_State", true];
        for "_i" from 1 to 8 do {call _pass;};
        _inGas = [_car]; call _pass; call _pass;
        [(_car getVariable "ACM_CBRN_Vehicle_CleanAirSince") == -1, "the time in the gas counted"] call _check;
        _inGas = [];
        for "_i" from 1 to 10 do {call _pass;};
        [_car call _dirty, "clean too early after the second gas"] call _check;
        call _pass;
        [!(_car call _dirty), "never clean"] call _check;
    """)


def test_a_vehicle_that_was_left_in_gas_that_ended_is_out_of_the_gas_too():
    look("""
        _car setVariable ["ACM_CBRN_Vehicle_Contaminated_State", true]; _car setVariable ["ACM_CBRN_Vehicle_Exposed_State", true];
        for "_i" from 1 to 11 do {call _pass;};
        [!(_car call _dirty) && {!(_car getVariable "ACM_CBRN_Vehicle_Exposed_State")}, "the next door would contaminate it again"] call _check;
    """)


def test_zero_keeps_it_contaminated_and_only_the_server_looks():
    look("""
        ACME_cbrn_vehicleAirOutMinutes = 0;
        _car setVariable ["ACM_CBRN_Vehicle_Contaminated_State", true];
        for "_i" from 1 to 30 do {call _pass;};
        [_car call _dirty, "clean with the option at 0"] call _check;
        ACME_cbrn_vehicleAirOutMinutes = 1; _server = false;
        for "_i" from 1 to 30 do {call _pass;};
        [_car call _dirty, "a client cleaned it"] call _check;
        _server = true; call _pass; call _pass; call _pass;
        [!(_car call _dirty), "one minute"] call _check;
        ACME_cbrn_vehicleAirOutMinutes = nil;
    """)


def test_it_is_sent_once_and_the_server_starts_the_look():
    look("""
        _car setVariable ["ACM_CBRN_Vehicle_Contaminated_State", true]; _car setVariable ["ACM_CBRN_Vehicle_Exposed_State", true];
        for "_i" from 1 to 20 do {call _pass;};
        [("ACM_CBRN_Vehicle_Contaminated_State" call _sentOf) isEqualTo [false] && {("ACM_CBRN_Vehicle_Exposed_State" call _sentOf) isEqualTo [false]}, str _sent] call _check;
        // the count is the server's own
        [count _sent == 2, str _sent] call _check;
    """)
    assert "if (isServer) then {\n    [LINKFUNC(vehicleAirOut), 30] call CBA_fnc_addPerFrameHandler;\n};" in POST.replace("\r\n", "\n")
    assert PREP.count("PREP(vehicleAirOut);") == 1
    # nothing to look at: no zone is read
    assert AIR.index("if (_dirty isEqualTo []) exitWith {};") < AIR.index("private _zones = [];")


def test_a_ride_through_gas_between_two_looks_starts_the_count_again():
    # (run with the zone's own look in test_b451_gas_repairs.py)
    zone = code(F.parents[1] / "cbrn/functions/fnc_initHazardZone.sqf")
    start = zone.index("private _ride = objectParent _x;")
    part = zone[start:zone.index("} forEach _unitsInZone;", start)]
    assert zone.index("_unitsInZone = (allPlayers select {alive _x}) inAreaArray _hazardRadius;") < start
    assert "if (!isNull _ride && {(_ride getVariable [QGVAR(Vehicle_CleanAirSince), -1]) >= 0}) then {" in part
    assert part.count("setVariable") == 1 and "_ride setVariable [QGVAR(Vehicle_CleanAirSince), -1];" in part
