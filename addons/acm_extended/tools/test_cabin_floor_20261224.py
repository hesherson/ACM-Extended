"""A casualty flown on a litter on the cabin floor is in that vehicle too; items two medics take off at one moment; the kit of
a casualty carried out of a vehicle (fourth review of 2026-12-24).

The mod's own code runs here in SQF-VM. Medics, casualties, litters and vehicles are namespaces; what the engine answers is
given by name.
"""
import re

import pytest

from test_second_search_20261224 import between, source, swap
from test_menu_death_lifecycle import ROOT, adapt, execute, namespace_public_arguments, read

ADDONS = ROOT / "addons"
SQF = [p for p in ADDONS.rglob("*.sqf") if "tools" not in p.parts]


def code_of(path):
    text = re.sub(r"/\*.*?\*/", "", path.read_text(encoding="utf-8", errors="replace"), flags=re.S)
    return re.sub(r"//[^\n]*", "", text)


# ---------------------------------------------------------------- the vehicle he is in

@pytest.mark.parametrize("seat,litter,aboard,vehicle", [
    ("objNull", "objNull", "objNull", "objNull"),        # on the ground
    ("_heli", "objNull", "objNull", "_heli"),            # in a seat
    ("objNull", "_litter", "objNull", "objNull"),        # on a litter on the ground
    ("objNull", "_litter", "_heli", "_heli"),            # on a litter on the cabin floor
])
def test_the_vehicle_of_a_casualty_is_his_seat_or_the_floor_his_litter_stands_on(seat, litter, aboard, vehicle):
    code = read("patientVehicle").split("*/", 1)[1]
    code = swap(code, [("[objNull]]]", "[profileNamespace]]]"), ("objectParent _patient", '(_patient getVariable ["seat", objNull])')])
    code = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", code)
    execute(f"""
        private _heli = parsingNamespace; private _litter = missionNamespace;
        ACME_fnc_patientVehicle = {{ {code} }};
        _patient setVariable ["seat", {seat}]; _patient setVariable ["acme_sked_litter", {litter}];
        _litter setVariable ["acme_sked_inVehicle", {aboard}];
        [([_patient] call ACME_fnc_patientVehicle) isEqualTo {vehicle}, "wrong vehicle"] call _check;
    """)


BY_VEHICLE = {
    "acm_extended/functions/fn_tbiHandle.sqf": "{!isNull ([_patient] call ACME_fnc_patientVehicle)}};",
    "acm_extended/functions/fn_ivLineSnap.sqf": "if (!isNull ([_patient] call ACME_fnc_patientVehicle)) exitWith {0};",
    "acm_extended/functions/fn_ivStandServer.sqf": "case (!isNull ([_patient] call ACME_fnc_patientVehicle) && {!(call _onBoard)})",
    "acm_extended/functions/fn_ventBatteryTick.sqf": "private _veh = [_pat] call ACME_fnc_patientVehicle;",
    "acm_extended/functions/fn_ventLeashTick.sqf": '"ACME_vent_mountVeh", [_patient] call ACME_fnc_patientVehicle]',
    "acm_extended/functions/fn_ventCustodyTick.sqf": '["lastVehicle", [_patient] call ACME_fnc_patientVehicle]',
    "acm_extended/functions/fn_flightNeedsTick.sqf": "private _parent = [_patient] call ACME_fnc_patientVehicle;",
    "acm_extended/functions/fn_flightExposure.sqf": "private _parent = [_patient] call ACME_fnc_patientVehicle;",
    "acm_extended/functions/fn_flightEnclosed.sqf": "private _parent = [_patient] call ACME_fnc_patientVehicle;",
    "acm_extended/functions/fn_flightChill.sqf": "private _veh = [_unit] call ACME_fnc_patientVehicle;",
    "cbrn/functions/fnc_initHazardUnit.sqf": "private _vehicle = [_patient] call ACME_fnc_patientVehicle;",
}


@pytest.mark.parametrize("path", BY_VEHICLE)
def test_what_goes_by_his_vehicle_counts_the_cabin_floor(path):
    assert source(path).count(BY_VEHICLE[path]) == 1


def test_the_function_is_registered_and_the_aid_kit_asks_it():
    config = (ADDONS / "acm_extended/config.cpp").read_text(encoding="utf-8")
    assert "class patientVehicle {};" in config
    kit = config.split("class PersonalAidKit: BasicBandage {", 1)[1][:600]
    assert "{!isNull ([_patient] call ACME_fnc_patientVehicle)}" in kit


@pytest.mark.parametrize("vehicle,engine,external,level", [
    ("objNull", True, "false", "< 50"), ("_heli", False, "false", "< 50"), ("_heli", True, "true", "> 50"),
])
def test_the_ventilator_runs_on_the_aircrafts_power(vehicle, engine, external, level):
    code = source("acm_extended/functions/fn_ventBatteryTick.sqf")
    code = namespace_public_arguments(swap(code, [("isEngineOn _veh", str(engine).lower())]))
    code = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", code)
    execute(f"""
        private _heli = parsingNamespace; ACME_fnc_patientVehicle = {{ {vehicle} }}; CBA_missionTime = 110;
        ACME_fnc_setVarNet = {{params ["_o", "_n", "_v"]; _o setVariable [_n, _v];}}; ACME_fnc_setVarNetApprox = ACME_fnc_setVarNet;
        ACME_fnc_ventEffectiveSettings = {{[false]}};
        _patient setVariable ["ACME_vent_connected", true]; _patient setVariable ["ACME_vent_battLastT", 100];
        _patient setVariable ["ACME_vent_battery", 50];
        [_patient] call {{ {code} }};
        [(_patient getVariable "ACME_vent_battExternal") isEqualTo {external}, "power"] call _check;
        [(_patient getVariable "ACME_vent_battery") {level}, "level " + str (_patient getVariable "ACME_vent_battery")] call _check;
    """)


# ---------------------------------------------------------------- comparisons and distances

def test_two_seats_are_never_compared_with_equals():
    # objNull == objNull is false and objNull != objNull is true: a casualty held upright by hand was let go at once
    wrong = re.compile(r"objectParent \w+\)? *(==|!=) *\(?objectParent")
    assert [p.name for p in SQF if wrong.search(code_of(p))] == []


@pytest.mark.parametrize("medic_seat,patient_seat,held", [("objNull", "objNull", True), ("_heli", "objNull", False)])
def test_a_casualty_held_upright_by_hand_on_the_ground_stays_so(medic_seat, patient_seat, held):
    code = source("acm_extended/functions/fn_headElevEffective.sqf")
    code = swap(code, [("objectParent _medic", medic_seat), ("objectParent _patient", patient_seat), ("vehicle _medic == vehicle _patient", "false"),
                       ("alive _patient", "true"), ("alive _medic", "true"), ("isPlayer _medic", "true")])
    code = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", code)
    watch = between(source("acm_extended/functions/fn_headElevWatch.sqf"), "_releaseHold = isNull _medic", "if (CBA_missionTime - _started > 4)")
    watch = "private _release = isNull _medic" + watch
    watch = swap(watch, [("objectParent _medic", medic_seat), ("objectParent _patient", patient_seat), ("vehicle _medic != vehicle _patient", "true"),
                         ("alive _medic", "true"), ("isPlayer _medic", "true")])
    watch = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", watch)
    execute(f"""
        private _heli = parsingNamespace; ACME_fnc_patientInteractionDistance = {{1}};
        _patient setVariable ["ACME_headElevated", true]; _patient setVariable ["ACME_headElev_hold", [_medic, "t", 1]];
        _medic setVariable ["ACME_headElev_holding", [_patient, "t"]];
        [([_patient] call {{ {code} }}) isEqualTo {str(held).lower()}, "counts as raised"] call _check;
        {watch}
        [_release isEqualTo {str(not held).lower()}, "let go"] call _check;
    """)


def test_no_care_measures_a_seated_medic_to_a_casualty_by_the_raw_distance():
    # at 80 m/s the seat and what hangs on the vehicle read metres apart
    raw = re.compile(r"(_medic|ACE_player|_player) distance _(patient|supplyPatient) *(>|<=) *5\b")
    assert [p.name for p in SQF if "acme_equipment" not in p.parts and raw.search(code_of(p))] == []


# ---------------------------------------------------------------- items

NET = """
    private _sent = []; CBA_fnc_targetEvent = {_sent pushBack [_this select 0, (_this select 1) param [1, ""]];};
    ACM_breathing_fnc_handlePulseOximeter = {}; ace_medical_engine_fnc_updateDamageEffects = {}; ace_medical_fractures = 2;
    CBA_fnc_waitUntilAndExecute = {}; CBA_missionTime = 5;
"""


def macros(code):
    code = code.split("*/", 1)[1]
    for name, var in (("GET_PULSEOX", "ACM_breathing_PulseOximeter_Placement"),):
        code = re.sub(name + r"\((_\w+)\)", rf'(\1 getVariable ["{var}", [false,false]])', code)
    code = re.sub(r"GET_SPLINTS\((_\w+)\)", r'(\1 getVariable ["ACM_disability_SplintStatus", [0,0,0,0,0,0]])', code)
    code = re.sub(r"GET_FRACTURES\((_\w+)\)", r'(\1 getVariable ["ace_medical_fractures", [0,0,0,0,0,0]])', code)
    code = re.sub(r"GET_BODYPART_INDEX\((_\w+)\)", r"(ALL_BODY_PARTS find \1)", code)
    code = code.replace("ALL_BODY_PARTS", '["head","body","leftarm","rightarm","leftleg","rightleg"]')
    code = code.replace("VAR_SPLINTS", '"ACM_disability_SplintStatus"').replace("VAR_FRACTURES", '"ace_medical_fractures"')
    code = code.replace("ACM_FRACTURE_COMPLEX", "3")
    return re.sub(r"TRACE_\d\([^)]*\);", "", code)


@pytest.mark.parametrize("on,state,given", [(True, False, 1), (False, False, 0), (False, True, 0), (True, True, 1)])
def test_a_pulse_oximeter_comes_off_once(on, state, given):
    code = adapt(macros(source("breathing/functions/fnc_setPulseOximeterLocal.sqf")), "breathing")
    execute(NET + f"""
        _patient setVariable ["ACM_breathing_PulseOximeter_Placement", [{str(on).lower()}, false]];
        [_medic, _patient, "leftarm", {str(state).lower()}] call {{ {code} }};
        [({{_x isEqualTo ["ACME_itemReturn", "ACME_PulseOximeter"]}} count _sent) == {given}, "handed out " + str _sent] call _check;
        [((_patient getVariable "ACM_breathing_PulseOximeter_Placement") select 0) isEqualTo {str(state).lower()}, "state"] call _check;
    """)


def test_the_medics_machine_hands_out_no_oximeter_itself():
    text = source("breathing/functions/fnc_setPulseOximeter.sqf")
    assert text.count("addToInventory") == 1        # only the one he brought to an arm that has one


@pytest.mark.parametrize("before,given", [(1, 1), (2, 1), (0, 0)])
def test_a_splint_comes_off_once(before, given):
    code = adapt(macros(source("disability/functions/fnc_removeSplintLocal.sqf")), "disability")
    execute(NET + f"""
        _patient setVariable ["ACM_disability_SplintStatus", [0,0,{before},0,0,0]];
        [_medic, _patient, "leftarm"] call {{ {code} }};
        [count _sent == {given}, "handed out " + str _sent] call _check;
        [((_patient getVariable "ACM_disability_SplintStatus") select 2) == 0, "still on"] call _check;
    """)


@pytest.mark.parametrize("before,given", [(0, 0), (1, 1), (2, 1)])
def test_the_second_splint_on_a_limb_goes_back_to_its_medic(before, given):
    code = adapt(macros(source("disability/functions/fnc_splintLocal.sqf")), "disability")
    code = code.replace("random [", "selectMax [")
    execute(NET + f"""
        ACM_disability_enableFractureSeverity = true; ACM_disability_splintFallOffTime = 600;
        _patient setVariable ["ACM_disability_SplintStatus", [0,0,{before},0,0,0]];
        [_medic, _patient, "leftarm", "ApplySAMSplint"] call {{ {code} }};
        [count _sent == {given}, "handed back " + str _sent] call _check;
        [((_patient getVariable "ACM_disability_SplintStatus") select 2) == {max(before, 1)}, "state"] call _check;
    """)


@pytest.mark.parametrize("mouth,cheek,back", [("", "", 0), ("OPA", "", 1), ("", "Fentanyl", 1)])
def test_a_lozenge_he_cannot_take_goes_back_to_the_medic(mouth, cheek, back):
    code = adapt(source("circulation/functions/fnc_setLozenge.sqf").split("*/", 1)[1], "circulation")
    code = code.replace('format ["text", _medic]', '"text"')
    execute(f"""
        private _back = 0; private _given = 0; ace_common_fnc_addToInventory = {{_back = _back + 1;}};
        ace_common_fnc_displayTextStructured = {{}}; ace_common_fnc_getName = {{"x"}}; ace_medical_treatment_fnc_addToTriageCard = {{}};
        ace_medical_treatment_fnc_addToLog = {{}};
        CBA_fnc_targetEvent = {{if ((_this select 0) == "ACM_circulation_setLozengeLocal") then {{_given = _given + 1;}};}};
        _patient setVariable ["ACM_airway_AirwayItem_Oral", "{mouth}"]; _patient setVariable ["ACM_circulation_LozengeItem", "{cheek}"];
        [_medic, _patient, "Fentanyl"] call {{ {code} }};
        [_back == {back} && {{_given == {1 - back}}}, "back " + str _back + " given " + str _given] call _check;
    """)


def test_an_item_for_a_medic_is_added_on_his_own_machine():
    handler = between(source("acm_extended/functions/fn_ownerInit.sqf"), '["ACME_itemReturn", {', "}] call CBA_fnc_addEventHandler;")
    assert "local _receiver" in handler and "ace_common_fnc_addToInventory" in handler
    for path in ("circulation/functions/fnc_setPressureCuffLocal.sqf", "breathing/functions/fnc_setPulseOximeterLocal.sqf"):
        assert "addToInventory" not in source(path), path


@pytest.mark.parametrize("where,text", [("carried", "HPMK picked up."), ("ground", "No room for the HPMK. It lies at your feet.")])
def test_a_dropped_hpmk_goes_to_one_player_and_is_never_lost(where, text):
    runtime = source("acm_extended/functions/fn_registerHpmkVisualRuntime.sqf")
    server = between(runtime, '["ACME_hpmkPickUp", {', "}] call CBA_fnc_addEventHandler;")
    client = between(runtime, '["ACME_hpmkPickedUp", {', "}] call CBA_fnc_addEventHandler;")
    server = adapt(swap(server, [("alive _player", "true"), ("deleteVehicle _blanket;", "_deleted = _deleted + 1;")]))
    client = adapt(client.replace("local _player", "true"))
    server, client = (re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", c).replace("[objNull]]]", "[profileNamespace]]]") for c in (server, client))
    execute(f"""
        private _deleted = 0; private _took = 0; private _said = "";
        ACME_fnc_providerStoreItem = {{_took = _took + 1; [(_this select 2)] call _check; "{where}"}};
        ace_common_fnc_displayTextStructured = {{_said = _this select 0;}};
        CBA_fnc_targetEvent = {{(_this select 1) call {{ {client} }};}};
        _patient setVariable ["ACME_hpmk_dropped", true];
        for "_i" from 1 to 2 do {{[_patient, _medic] call {{ {server} }};}};
        [_deleted == 1 && {{_took == 1}}, "taken " + str _took] call _check;
        [_said == "{text}", _said] call _check;
    """)


# ---------------------------------------------------------------- carried out of a vehicle

def test_the_kit_comes_back_after_carry_patient_out_of_a_vehicle():
    text = source("acme_sked_ace/functions/fn_srvRestore.sqf")
    give = between(text, "private _giveBack = {", "// Lay the SKED along the body")
    assert '[_p, "cotSeatGear", [_p]] call acme_sked_fnc_sendLocal;' in give
    wait = between(give, "[{", "}, {")
    wait = swap(wait, [("objectParent _p", '(_p getVariable ["seat", objNull])'), ("attachedTo _p", '(_p getVariable ["on", objNull])')])
    wait = re.sub(r"isNull (\((?:[^()]|\([^()]*\))*\))", r"((\1) isEqualTo objNull)", wait)
    wait = re.sub(r"isNull (_\w+)", r"(\1 isEqualTo objNull)", wait)
    execute(f"""
        private _over = {{[_patient] call {{ {wait} }}}};
        _patient setVariable ["on", _medic]; _patient setVariable ["ace_common_owner", _medic];
        [!(call _over), "dressed in the medic's arms"] call _check;
        _patient setVariable ["on", objNull];
        [!(call _over), "dressed while he is still claimed"] call _check;
        _patient setVariable ["ace_common_owner", objNull];
        [call _over, "not dressed after he was put down"] call _check;
        _patient setVariable ["on", _medic]; _patient setVariable ["seat", _medic];
        [call _over, "waits on in the next vehicle"] call _check;
    """)


@pytest.mark.parametrize("seat,litter,state,dressed", [
    ("_medic", "objNull", "", True), ("objNull", "objNull", "", True), ("objNull", "_medic", "", False), ("objNull", "objNull", "wrapped", False),
])
def test_he_is_dressed_unless_a_litter_or_the_hpmk_has_him(seat, litter, state, dressed):
    case = between(source("acme_sked_ace/functions/fn_applyLocal.sqf"), 'case "cotSeatGear": {', 'case "attachLocal"')
    case = case.rsplit("}", 1)[0]
    case = swap(case, [("objectParent _unit", '(_unit getVariable ["seat", objNull])')])
    case = re.sub(r"isNull (\(_unit getVariable \[[^\]]*\]\))", r"(\1 isEqualTo objNull)", case)
    execute(f"""
        private _unit = _patient; private _dressed = false; acme_sked_fnc_gearShow = {{_dressed = true;}};
        _patient setVariable ["seat", {seat}]; _patient setVariable ["acme_sked_litter", {litter}]; _patient setVariable ["ACME_hpmk_state", "{state}"];
        {case}
        [_dressed isEqualTo {str(dressed).lower()}, "dressed " + str _dressed] call _check;
    """)
