"""B452: the medic whose LifePak the sensors hang on walks off, and a medic beside the casualty with his own takes over.

fnc_handOverAED.sqf runs in SQF-VM; the medics are namespaces and what the engine answers is given by name.
"""
import pytest

from test_b451_hands_free import code, vm
from test_menu_death_lifecycle import ROOT, execute


def setup():
    body = vm(code(ROOT / "addons/circulation/functions/fnc_handOverAED.sqf").replace('#include "..\\script_component.hpp"', ""), engine={
        "allPlayers": "_players", "alive _x": '(_x getVariable ["alive", true])', "_x distance _patient": '(_x getVariable ["far", 1])', "!local _patient": "false",
    }).replace("(_players - [_medic,_patient]) select", "(_players select {!(_x isEqualTo _medic) && {!(_x isEqualTo _patient)}}) select")
    return """
        private _one = parsingNamespace; private _two = missionNamespace; private _players = [_medic, _one, _two, _patient];
        { _x setVariable ["far", 2]; _x setVariable ["paks", 1]; } forEach [_one, _two]; _one setVariable ["far", 1.5];
        _patient setVariable ["ACM_circulation_AED_PFH", 7]; _medic setVariable ["ACM_circulation_AED_Target_Patient", _patient];
        private _connected = [_patient]; private _starts = []; private _stopped = []; private _told = [];
        ACM_circulation_fnc_hasAED = {(_this select 0) in _connected};
        ACM_circulation_fnc_handleAED = {_starts pushBack [_this select 0, _this select 2, (_this select 1) getVariable "ACM_circulation_AED_PFH"];};
        ace_common_fnc_isAwake = {!((_this select 0) getVariable ["out", false])};
        ACME_fnc_sameCabin = {!((_this select 0) getVariable ["seat", false])};
        ACME_fnc_patientInteractionDistance = {(_this select 0) getVariable ["far", 1]};
        ace_medical_treatment_fnc_isMedic = {!((_this select 0) getVariable ["layman", false])};
        ACME_fnc_itemCount = {if ((_this select 1) == "ACME_AED") then {(_this select 0) getVariable ["paks", 0]} else {0}};
        ace_common_fnc_getName = {"Kane"}; ace_medical_treatment_fnc_addToLog = {};
        CBA_fnc_removePerFrameHandler = {_stopped pushBack (_this select 0);}; CBA_fnc_targetEvent = {_told pushBack (_this select 2);};
        private _hand = {""" + body + "};"


def test_the_nearest_medic_with_a_lifepak_takes_over_and_the_readings_go_on():
    execute(setup() + """
        [[_patient, _medic] call _hand, "nobody took over"] call _check;
        [_starts isEqualTo [[_one, true, -1]] && {_stopped isEqualTo [7]}, str _starts] call _check;
        [(_medic getVariable "ACM_circulation_AED_Target_Patient") isEqualTo objNull, "he can't use his own LifePak on anybody else"] call _check;
        [_told isEqualTo [_medic, _one], "both hear of it"] call _check;
    """)


@pytest.mark.parametrize("change", [
    '_one setVariable ["alive", false];', '_one setVariable ["out", true];', '_one setVariable ["seat", true];', '_one setVariable ["far", 6];',
    '_one setVariable ["layman", true];', '_one setVariable ["paks", 0];', '_one setVariable ["ACM_circulation_AED_Target_Patient", _two]; _connected pushBack _two;',
])
def test_who_cannot_is_passed_over(change):
    execute(setup() + change + """
        [[_patient, _medic] call _hand && {((_starts select 0) select 0) isEqualTo _two}, "wrong medic"] call _check;
    """)


@pytest.mark.parametrize("change,taken", [
    ("_players = [_medic, _patient];", False),       # nobody else there: the sensors come off as before
    ("_connected = [];", False),                      # they are off already
    ("_medic = objNull; _players = [_one];", True),   # the first one left the game
])
def test_without_him_it_ends_as_before(change, taken):
    execute(setup() + change + f"""
        [([_patient, _medic] call _hand) isEqualTo {str(taken).lower()}, "taken"] call _check;
        [count _starts == {int(taken)} && {{count _told == {int(taken)}}}, str _told] call _check;
    """)


def test_the_end_of_the_leash_asks_first():
    text = (ROOT / "addons/circulation/functions/fnc_handleAED.sqf").read_text(encoding="utf-8")
    assert text.index("call FUNC(handOverAED)) exitWith {}") < text.index('[_medic, _patient, "body", 0, false, true] call FUNC(setAED)')
