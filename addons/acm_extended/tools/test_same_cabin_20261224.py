"""A medic in a seat and a casualty on a litter on the same cabin floor, and what a medic who leaves the game holds
(third review of 2026-12-24).

The mod's own code runs here in SQF-VM. Medics, casualties and vehicles are namespaces; what the engine answers is given by
name.
"""
import re

import pytest

from test_b275_piggyback import move_setup
from test_b282_medical_contact import contact_code, setup as contact_setup
from test_second_search_20261224 import between, source, swap
from test_menu_death_lifecycle import ROOT, adapt, execute, read

ADDONS = ROOT / "addons"
CABIN = "sameCabin"


def rules():
    text = contact_code(CABIN).replace("_seat isEqualTo _patientSeat", "str _seat == str _patientSeat")
    return contact_setup() + text + """
        private _truck = parsingNamespace;
        private _sit = {params ["_who", "_in"]; _who setVariable ["fixtureParent", _in];};
        private _near = [101,202,10000.02]; private _far = [120,202,10000.02];
        ACME_fnc_flightAirframe = {objNull};
    """


@pytest.mark.parametrize("medic,patient,litter,far,same,contact", [
    ("objNull", "objNull", "objNull", False, True, True),       # both on foot
    ("objNull", "objNull", "objNull", True, True, False),       # both on foot, far apart: the distance is another question
    ("_truck", "_truck", "objNull", True, True, True),          # two seats of one vehicle
    ("_truck", "objNull", "_truck", False, True, True),         # in a seat beside a litter on the cabin floor
    ("_truck", "objNull", "_truck", True, True, False),         # the same, at the other end of a long cabin
    ("_truck", "objNull", "objNull", False, False, False),      # in a seat, the casualty on the ground beside the vehicle
    ("objNull", "_truck", "objNull", False, False, False),      # beside the vehicle, the casualty in its seat
])
def test_in_one_place_as_far_as_vehicles_go(medic, patient, litter, far, same, contact):
    execute(rules() + f"""
        [_medic, {medic}] call _sit; [_patient, {patient}] call _sit; _patient setVariable ["fixtureAttachedTo", {litter}];
        _patient setVariable ["fixturePosition", {"_far" if far else "_near"}];
        [([_medic, _patient] call ACME_fnc_sameCabin) isEqualTo {str(same).lower()}, "same cabin"] call _check;
        [([_medic, _patient] call ACME_fnc_patientInteractionContact) isEqualTo {str(contact).lower()}, "contact"] call _check;
    """)


def test_the_distance_to_a_litter_in_the_cabin_is_taken_on_one_frame():
    # at 80 m/s the seat and what hangs on the vehicle were metres apart
    execute(rules() + """
        [_medic, _truck] call _sit; _patient setVariable ["fixtureAttachedTo", _truck];
        _medic setVariable ["fixturePosition", [110,202,10000.02]];
        _medic setVariable ["fixtureVisual", [102,202,10000.02]]; _patient setVariable ["fixtureVisual", [101,202,10000.02]];
        [([_medic, _patient] call ACME_fnc_patientInteractionDistance) == 1, "not on one frame"] call _check;
    """)


SEATED_CARE = [
    "acm_extended/functions/fn_ventPanelNavClick.sqf", "acm_extended/functions/fn_nrbTick.sqf",
    "acm_extended/functions/fn_ivFinishCommit.sqf", "acm_extended/functions/fn_ivFinishTick.sqf",
    "acm_extended/functions/fn_ivCatheterPull.sqf", "acm_extended/functions/fn_fbtkHangCommit.sqf",
    "acm_extended/functions/fn_feelSkinStart.sqf", "acm_extended/functions/fn_feelSkinTick.sqf",
    "acm_extended/functions/fn_assessmentProgress.sqf", "acm_extended/functions/fn_respirationStart.sqf",
    "acm_extended/functions/fn_respirationTick.sqf", "circulation/functions/fnc_handleAED.sqf",
    "circulation/functions/fnc_feelPulse.sqf", "acme_gloves/functions/fn_examGlovesOn.sqf",
]


@pytest.mark.parametrize("path", SEATED_CARE)
def test_care_goes_by_the_shared_rule_and_not_by_the_two_seats(path):
    text = source(path)
    assert "call ACME_fnc_sameCabin" in text
    assert not re.search(r"objectParent _\w+\)?\s+(?:isNotEqualTo|isEqualTo|!=|==)\s+\(?objectParent", text)


@pytest.mark.parametrize("name", ["directPressureClaimLocal", "chestSealBurp", "thoraAftercareLocal", "pressureInfuserCommit"])
def test_two_far_seats_of_one_vehicle_are_in_reach(name):
    text = read(name)
    assert "(_medic distance _patient)" not in text
    assert re.search(r"\[_medic, ?_patient\] call ACME_fnc_patientInteractionDistance", text)


# ---------------------------------------------------------------- care from outside

@pytest.mark.parametrize("name,seated,inside,contact,refused", [
    ("CPR", False, True, False, True), ("ACME_DirectPressure", False, True, False, True), ("UseBVM", False, True, False, True),
    ("CPR", True, True, True, False), ("CPR", False, False, True, False),
    ("ApplyTourniquet", False, True, False, False), ("Morphine", False, True, False, False),   # these do reach in
])
def test_hands_on_care_from_outside_says_why_it_does_not_start(name, seated, inside, contact, refused):
    text = source("core/overrides/fnc_treatment.sqf")
    part = "if (" + between(text, "say it here, before anything starts.\nif (", "// Head positioning is provider theatre")
    part = swap(part, [("isNull _medicVehicle", "!_seated"), ("!isNull objectParent _patient", "_inside")])
    execute(f"""
        private _seated = {str(seated).lower()}; private _inside = {str(inside).lower()}; private _classname = "{name}";
        ACME_fnc_patientInteractionContact = {{{str(contact).lower()}}};
        private _told = []; ace_common_fnc_displayTextStructured = {{_told pushBack (_this select 0);}};
        private _went = false; call {{ {adapt(part)}; _went = true; }};
        [_went isEqualTo {str(not refused).lower()}, "went on"] call _check;
        [count _told == {int(refused)}, "the reason"] call _check;
    """)


# ---------------------------------------------------------------- the medic left the game

def test_the_casualtys_own_oxygen_flows_on_when_the_medic_is_gone():
    text = read("nrbOxygenDraw")
    line = next(line.strip() for line in text.splitlines() if '"ACME_nrb_medic", objNull]) is' in line)
    condition = line.removeprefix("&& {").rstrip("}").replace("_patient getVariable [\"ACME_nrb_medic\", objNull]", "_recorded")
    execute(f"""
        private _recorded = objNull; private _medic = objNull; [{condition}, "both gone"] call _check;
        _medic = profileNamespace; [!({condition}), "another medic's request"] call _check;
    """)


@pytest.mark.parametrize("state,ends", [("", False), ("isHandcuffed", True), ("isSurrendering", True)])
def test_a_timed_push_ends_in_handcuffs(state, ends):
    part = "if (_medic" + between(read("hardcorePushTick"), "as with every hold.\nif (_medic", "// One hand holds the syringe")
    before = f'_medic setVariable ["ace_captives_{state}", true];' if state else ""
    execute(before + f"""
        private _ended = []; ACME_fnc_hardcorePushStop = {{_ended pushBack (_this select 0);}};
        private _went = false; call {{ {adapt(part)}; _went = true; }};
        [_ended isEqualTo {'["manual"]' if ends else '[]'} && {{_went isEqualTo {str(not ends).lower()}}}, "ended " + str _ended] call _check;
    """)


@pytest.mark.parametrize("age,free", [(10, False), (130, True)])
def test_a_bag_is_not_kept_by_a_medic_who_is_gone(age, free):
    # medic A pressed Move and his game crashed; his unit stays in the world as AI
    execute(move_setup() + """ACME_fnc_clinicalBagRecover={""" + adapt(read("clinicalBagRecover")) + "};" + f"""
        private _notices=[]; ACME_fnc_clinicalNotice={{_notices pushBack (_this select 1);}};
        call _reserve;
        private _moves=_patient getVariable "ACME_bagMoves"; private _old=_moves get "secondary";
        _old set [2, uiNamespace]; _old set [3, CBA_missionTime-{age}]; _old set [5,"other"]; _moves set ["secondary",_old];
        call _reserve;
        private _now=(_patient getVariable "ACME_bagMoves") get "secondary";
        [((_now select 5) == "move1") isEqualTo {str(free).lower()}, "whose claim"] call _check;
        [count _notices == {int(not free)}, "told"] call _check;
    """)


def test_the_server_ends_the_chest_access_of_a_medic_who_left():
    text = read("registerChestAccessVestRuntime")
    part = between(text, 'addMissionEventHandler ["HandleDisconnect", {', "    }];\n};")
    part = swap(part, [("allUnits + allDeadMen", "_all")])
    # (SQF-VM has no forEach over a hashmap)
    part = swap(part, [("(_y param [0, objNull])", "((_leases get _x) param [0, objNull])"),
                       ('(_y param [2, ""]) != "manualplatecarrier"', '((_leases get _x) param [2, ""]) != "manualplatecarrier"'),
                       ('_y param [2, ""]];', '(_leases get _x) param [2, ""]];'),
                       ('forEach (_patient getVariable ["ACME_chestAccess_leases", createHashMap]);', "forEach (keys _leases);"),
                       ("private _patient = _x;", 'private _patient = _x; private _leases = _patient getVariable ["ACME_chestAccess_leases", createHashMap];')])
    execute(f"""
        private _other = parsingNamespace; private _all = [_patient, _other];
        _patient setVariable ["ACME_chestAccess_leases", createHashMapFromArray [
            ["a", [_medic, 1, "cpr"]], ["b", [_other, 1, "inspectchest"]], ["c", [_medic, 1, "manualplatecarrier"]]]];
        private _ended = []; ACME_fnc_chestAccessVestEvent = {{_ended pushBack [_this select 2, _this select 3, _this select 4];}};
        private _said = [_medic] call {{ {adapt(part)} }};
        [_said isEqualTo false, "a true here would keep his unit from being handled"] call _check;
        [count _waits == 1, "no wait"] call _check;
        ((_waits select 0) select 1) call ((_waits select 0) select 0);
        [_ended isEqualTo [["a", false, "cpr"]], "ended " + str _ended] call _check;
    """)
