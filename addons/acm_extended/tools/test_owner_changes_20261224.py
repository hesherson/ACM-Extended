"""v1.4.1.2: what goes on when a casualty passes to another machine, and what is sent needlessly, 2026-12-24.

The mod's own code runs here in SQF-VM; units are namespaces and engine commands are plain variables.
"""
import re

import pytest

from test_second_search_20261224 import between, source, swap
from test_third_search_20261224 import macros
from test_menu_death_lifecycle import adapt, execute, read


def body(path, component="core"):
    """A function as it stands, with its header comment and includes gone."""
    text = re.sub(r"/\*.*?\*/", "", source(path), flags=re.S)
    return adapt(macros(text), component).replace("serverTime", "_serverNow")


def calls(*names):
    """Each of these functions only writes down that it was called."""
    return "private _called = [];" + "".join(f'{n} = {{_called pushBack ["{n}"] + [_this]; true}};' for n in names)


# ---------------------------------------------------------------- the workers a new owner starts again

RESUMED = ("ACM_disability_fnc_handleTourniquetEffects", "ACM_disability_fnc_fractureWorker", "ACM_circulation_fnc_resumeWorkers",
           "ACM_airway_fnc_resumeWorkers", "ACM_CBRN_fnc_resumeHazards")


@pytest.mark.parametrize("state,expected", [
    ("", set()),
    ('_patient setVariable ["ace_medical_woundBleeding", 0.1];', {"ACME_hemo_resumeLoops"}),
    ('_patient setVariable ["ACM_damage_InternalBleeding", 0.1];', {"ACME_hemo_resumeLoops"}),
    ('_patient setVariable ["ACM_breathing_Hemothorax_State", 4];', {"ACME_hemo_resumeLoops"}),
    ('_patient setVariable ["ace_medical_tourniquets", [0,0,3,0,0,0]];', {"ACM_disability_fnc_handleTourniquetEffects"}),
    ('_patient setVariable ["ACM_disability_TourniquetEffects_Necrosis", [0,0,2,0]];', {"ACM_disability_fnc_handleTourniquetEffects"}),
    ('_patient setVariable ["ACM_disability_Fracture_ReFracture", [false,false,true,false,false,false]];', {"ACM_disability_fnc_fractureWorker"}),
    ('ACM_CBRN_enable = true;', {"ACM_CBRN_fnc_resumeHazards"}),
    ('_patient setVariable ["ACME_vesicant_records", [["site", "leftarm", "X"]]]; _patient setVariable ["site", [1, 2]];', {"vesicant"}),
    ('_patient setVariable ["ACME_vesicant_records", [["site", "leftarm", "X"]]]; _patient setVariable ["site", []];', set()),
    ('_patientAlive = false; _patient setVariable ["ace_medical_woundBleeding", 0.1];', None),
])
def test_the_next_owner_starts_what_ran_on_the_last_one(state, expected):
    code = body("acm_extended/functions/fn_ownerResumeWorkers.sqf")
    always = {"ACM_circulation_fnc_resumeWorkers", "ACM_airway_fnc_resumeWorkers"}
    want = sorted((expected | always) - {"vesicant"}) if expected is not None else []
    enrolled = 1 if expected and "vesicant" in expected else 0
    execute(f"""
        private _patientAlive = true; ACM_CBRN_enable = false; ACME_vesicant_patients = [];
        _patient setVariable ["ACM_damage_ClottedWounds", createHashMap];
        {calls(*RESUMED)}
        CBA_fnc_localEvent = {{_called pushBack [_this select 0];}};
        {state}
        [_patient] call {{ {code} }};
        private _names = _called apply {{_x select 0}}; _names sort true;
        [_names isEqualTo {str(want).replace("'", '"')}, "started " + str _names] call _check;
        [count ACME_vesicant_patients == {enrolled}, "vesicant list " + str count ACME_vesicant_patients] call _check;
    """)


def test_it_is_asked_once_for_each_change_of_owner():
    text = source("acm_extended/functions/fn_ownerInit.sqf")
    assert text.count("ACME_fnc_ownerResumeWorkers") == 1
    assert "class ownerResumeWorkers {};" in source("acm_extended/config.cpp")
    for path in ("fn_ownerRegister.sqf", "fn_ownerRegisterNeedsRecovery.sqf"):
        assert "ownerResumeWorkers" not in source("acm_extended/functions/" + path)   # these run with every medicine and suction message


@pytest.mark.parametrize("state,expected", [
    ("", []),
    ('_patient setVariable ["pain", [[1,0]]];', ["ACM_circulation_fnc_handleIVComplication"]),
    ('_patient setVariable ["flow", [[1,0]]];', ["ACM_circulation_fnc_handleIVComplication"]),
    ('_patient setVariable ["ace_medical_inCardiacArrest", true];', []),
    ('_patient setVariable ["ACM_circulation_LozengeItem", "Fentanyl"];', ["ACM_circulation_fnc_setLozengeLocal"]),
])
def test_iv_site_and_lozenge_go_on(state, expected):
    code = body("circulation/functions/fnc_resumeWorkers.sqf", "circulation")
    code = code.replace("GET_IV_COMPLICATIONS_PAIN(_patient)", '_patient getVariable ["pain", [[0,0]]]') \
        .replace("GET_IV_COMPLICATIONS_FLOW(_patient)", '_patient getVariable ["flow", [[0,0]]]').replace("ACM_IV_PLACEMENT_DEFAULT_0", "[[0,0]]")
    execute(f"""
        private _patientAlive = true;
        ACM_circulation_IVComplicationsDeteriorate = true;
        {calls("ACM_circulation_fnc_handleIVComplication", "ACM_circulation_fnc_setLozengeLocal")}
        {state}
        [_patient] call {{ {code} }};
        [(_called apply {{_x select 0}}) isEqualTo {str(expected).replace("'", '"')}, "started " + str _called] call _check;
    """)


def test_no_iv_site_gets_worse_where_the_server_switched_that_off():
    code = body("circulation/functions/fnc_resumeWorkers.sqf", "circulation")
    code = code.replace("GET_IV_COMPLICATIONS_PAIN(_patient)", "[[1,0]]").replace("GET_IV_COMPLICATIONS_FLOW(_patient)", "[[0,0]]") \
        .replace("ACM_IV_PLACEMENT_DEFAULT_0", "[[0,0]]")
    execute(f"""
        private _patientAlive = true;
        {calls("ACM_circulation_fnc_handleIVComplication", "ACM_circulation_fnc_setLozengeLocal")}
        _patient setVariable ["ACM_circulation_LozengeItem", "Fentanyl"];
        ACM_circulation_IVComplicationsDeteriorate = false; [_patient] call {{ {code} }};
        [(_called apply {{_x select 0}}) isEqualTo ["ACM_circulation_fnc_setLozengeLocal"], "switched off " + str _called] call _check;
        ACM_circulation_IVComplicationsDeteriorate = true; [_patient] call {{ {code} }};
        [count _called == 3, "switched on " + str _called] call _check;
    """)


def test_a_lozenge_keeps_its_time_and_has_one_worker():
    code = body("circulation/functions/fnc_setLozengeLocal.sqf", "circulation").replace("_medicationList = +(_patient getVariable [VAR_MEDICATIONS,[]])", "_medicationList = []")
    head = code[:code.index("[{")]
    execute(f"""
        CBA_missionTime = 300; private _serverNow = 300; private _started = 0; private _time = -1;
        private _run = {{ {head} _started = _started + 1; _time = _insertTime; }};
        _patient setVariable ["ACM_circulation_LozengeItem", "Fentanyl"]; _patient setVariable ["ACM_circulation_LozengeItem_InsertTime", 200];
        [_medic, _patient, "Fentanyl", true] call _run;
        [_started == 1 && {{_time == 200}} && {{(_patient getVariable "ACM_circulation_LozengeItem_InsertTime") == 200}}, "goes on from its own time " + str _time] call _check;
        [_medic, _patient, "Fentanyl", true] call _run; [_started == 1, "no second worker"] call _check;
        [_medic, _patient, "Fentanyl"] call _run; [_started == 2 && {{_time == 300}}, "a fresh one starts anew"] call _check;
    """)
    assert "!local _patient" in source("circulation/functions/fnc_setLozengeLocal.sqf").split("params [\"_args\"")[1][:300]


@pytest.mark.parametrize("pending,watch,state,cancelled,watched", [
    ("[]", '["", -1]', "false", 0, 0),
    ('["r1"]', '["", -1]', "false", 1, 0),          # rolled on a machine that is gone
    ('["r1"]', '["r1", 99.9]', "false", 0, 0),       # begun here
    ('["r1"]', '["r1", 90]', "false", 1, 0),         # its watcher here has ended
    ("[]", '["", -1]', "true", 0, 1),
])
def test_the_recovery_position_is_watched_by_the_next_owner(pending, watch, state, cancelled, watched):
    code = body("airway/functions/fnc_resumeWorkers.sqf", "airway")
    execute(f"""
        private _patientAlive = true; CBA_missionTime = 100; private _cancelled = []; private _watched = 0;
        ACM_airway_fnc_setRecoveryPosition = {{_cancelled pushBack _this;}}; ACM_airway_fnc_handleRecoveryPosition = {{_watched = _watched + 1;}};
        ACM_airway_fnc_surgicalAirwayStrapWatch = {{}};
        _patient setVariable ["ACM_airway_RecoveryPosition_Pending", {pending}]; _patient setVariable ["ACME_recoveryWatch", {watch}];
        _patient setVariable ["ACM_airway_RecoveryPosition_State", {state}];
        [_patient] call {{ {code} }};
        [count _cancelled == {cancelled} && {{_watched == {watched}}}, str [_cancelled, _watched]] call _check;
        if ({cancelled} == 1) then {{[((_cancelled select 0) select [2, 4]) isEqualTo [false, true, "cancel", "r1"], str _cancelled] call _check;}};
    """)
    handler = source("airway/functions/fnc_handleRecoveryPosition.sqf")
    assert handler.count('setVariable ["ACME_recoveryWatch", [_token, CBA_missionTime]]') == 2


@pytest.mark.parametrize("tube,strap,on", [("true", "false", 1), ("true", "true", 0), ("false", "false", 0)])
def test_a_tube_without_its_strap_is_watched_by_the_next_owner(tube, strap, on):
    code = body("airway/functions/fnc_resumeWorkers.sqf", "airway")
    execute(f"""
        private _patientAlive = true; CBA_missionTime = 100; private _n = 0; ACM_airway_fnc_surgicalAirwayStrapWatch = {{_n = _n + 1;}};
        _patient setVariable ["ACM_airway_SurgicalAirway_State", {tube}]; _patient setVariable ["ACM_airway_SurgicalAirway_StrapSecure", {strap}];
        [_patient] call {{ {code} }}; [_n == {on}, str _n] call _check;
    """)


@pytest.mark.parametrize("progress,tube,cuts,wounds,left", [("true", "false", 2, 2, 0), ("true", "true", 2, 0, 2), ("false", "false", 2, 0, 2)])
def test_cuts_of_a_medic_who_left_become_wounds(progress, tube, cuts, wounds, left):
    code = adapt(between(source("airway/XEH_postInit.sqf"), "[QGVAR(surgicalAirwayAbandoned), {", "}] call CBA_fnc_addEventHandler;"), "airway")
    execute(f"""
        private _wounds = 0; CBA_fnc_targetEvent = {{if ((_this select 0) == "ace_medical_woundReceived") then {{_wounds = _wounds + 1;}};}}; ACM_airway_fnc_surgicalAirwayStrapWatch = {{}};
        _patient setVariable ["ACM_airway_SurgicalAirway_InProgress", {progress}]; _patient setVariable ["ACM_airway_SurgicalAirway_State", {tube}];
        _patient setVariable ["ACM_airway_SurgicalAirway_IncisionCount", {cuts}];
        [_patient] call {{ {code} }};
        [_wounds == {wounds} && {{(_patient getVariable "ACM_airway_SurgicalAirway_IncisionCount") == {left}}}, str [_wounds, _patient getVariable "ACM_airway_SurgicalAirway_IncisionCount"]] call _check;
        [!(_patient getVariable "ACM_airway_SurgicalAirway_InProgress"), "free for the next medic"] call _check;
    """)


@pytest.mark.parametrize("number,own,cough,restarted,cough_after", [
    (-1, "[]", -1, "[]", -1), (12, "[]", 13, '["Chemical_Sarin"]', -1), (12, "[12,13]", 13, "[]", 13), (12, "[13]", 13, '["Chemical_Sarin"]', 13),
])
def test_an_agent_goes_on_leaving_him_on_another_machine(number, own, cough, restarted, cough_after):
    code = body("cbrn/functions/fnc_resumeHazards.sqf", "CBRN")
    execute(f"""
        private _patientAlive = true; ACM_CBRN_HazardType_Array = ["Chemical_CS", "Chemical_Sarin"]; private _again = [];
        ACM_CBRN_fnc_initHazardUnit = {{_again pushBack (_this select 1); [(_patient getVariable "ACM_CBRN_chemical_sarin_PFH") == -1, "old number gone first"] call _check;}};
        _patient setVariable ["ACM_CBRN_chemical_sarin_PFH", {number}]; _patient setVariable ["ACM_CBRN_LocalHandlers", {own}]; _patient setVariable ["ACM_CBRN_CoughPFH", {cough}];
        [_patient] call {{ {code} }};
        [_again isEqualTo {restarted} && {{(_patient getVariable "ACM_CBRN_CoughPFH") == {cough_after}}}, str [_again, _patient getVariable "ACM_CBRN_CoughPFH"]] call _check;
    """)
    assert execute(f"""
        private _patientAlive = true; ACM_CBRN_HazardType_Array = ["Chemical_Sarin"]; ACM_CBRN_fnc_initHazardUnit = {{}};
        _patient setVariable ["ACM_CBRN_chemical_sarin_PFH", {number}]; _patient setVariable ["ACM_CBRN_LocalHandlers", {own}];
        {{_patient setVariable ["ACM_CBRN_chemical_sarin_" + _x, true];}} forEach ["Contaminated_State", "Exposed_State", "Exposed_External_State"];
        [_patient] call {{ {code} }};
        {{[(_patient getVariable ("ACM_CBRN_chemical_sarin_" + _x)) isEqualTo {str(number != -1).lower()}, "left over: " + _x] call _check;}} forEach ["Contaminated_State", "Exposed_State", "Exposed_External_State"];
    """) is None
    worker = source("cbrn/functions/fnc_initHazardUnit.sqf")
    assert worker.count("!local _patient") == 2 and worker.count("get (toLower _hazardType)") == 2


def test_a_worker_that_lost_its_casualty_ends():
    """Before, it went on for somebody who belongs to another machine, or stopped without anybody going on."""
    for path in ("disability/functions/fnc_handleTourniquetEffects.sqf", "disability/functions/fnc_fractureWorker.sqf", "circulation/functions/fnc_handleIVComplication.sqf",
                 "airway/functions/fnc_surgicalAirwayStrapWatch.sqf"):
        text = source(path)
        assert "!local _patient" in text[text.index('params ["_args", "_idPFH"];'):], path


def test_vomiting_is_drawn_once_for_each_time_he_is_out():
    text = source("airway/functions/fnc_handleAirway.sqf")
    code = adapt(text[text.index("if (GVAR(airwayObstructionVomitChance) > 0 &&"):], "airway").replace("(GET_BODYPART_DAMAGE(_patient) select 0)", "0")
    execute(f"""
        ACM_airway_airwayObstructionVomitChance = 1; private _drawn = 0; private _epoch = 1; private _airwayReflexDelay = 20;
        ACM_circulation_fnc_getNauseaMedicationEffects = {{_drawn = _drawn + 1; 1}}; CBA_fnc_waitAndExecute = {{}};
        private _run = {{ {code} }};
        call _run; call _run; [_drawn == 1, "drawn " + str _drawn] call _check;
        _patient setVariable ["ACME_vomitDrawn", false]; call _run; [_drawn == 2, "again the next time"] call _check;
    """)
    # (taken away: a value of any kind on a new body counts as care already begun, ACME_fnc_respawnClinicalReset)
    assert '["ACME_vomitDrawn", nil, true]' in source("airway/functions/fnc_resetVariables.sqf")
    assert '["ACME_vomitDrawn", "", true]' in source("acm_extended/functions/fn_clinicalFields.sqf")


# ---------------------------------------------------------------- medicines

def naloxone():
    code = body("circulation/functions/fnc_handleMed_NaloxoneLocal.sqf", "circulation").replace("VAR_MEDICATIONS", '"meds"')
    code = code[:code.index("[{", code.index("forEach _removedAdjustments"))]
    # this SQF-VM has no forEachReversed: the same walk with an index
    start = code.index("{", code.index("_medicationArray = _patient getVariable", code.index("_lastAt = -1e6")))
    end = code.index("} forEachReversed _medicationArray;")
    walk = "if (!_stop) then {" + code[start + 1:end].replace("then {break;};", "exitWith {_stop = true;};") + "};"
    assert "break" not in walk and "_stop = true" in walk
    return code[:start] + "private _stop = false; for '_forEachIndex' from (count _medicationArray - 1) to 0 step -1 do { private _x = _medicationArray select _forEachIndex; " + walk \
        + "};" + code[end + len("} forEachReversed _medicationArray;"):]


def record(kind, at, dose, group="Opioid", mode=""):
    return f'["{kind}",{at},0,0,0,0,0,0,0,0,0,0,{dose},"{group}",0,0,"{mode}"]'


@pytest.mark.parametrize("records,left", [
    ([record("Fentanyl_IV", 10, 3)], 0),                                                    # one push of a few seconds
    ([record("Fentanyl_IV", 10 + i, 0.1) for i in range(30)], 0),                            # the same over half a minute
    ([record("Fentanyl_IV", 10, 1)] + [record("Fentanyl_IV", 100 + i, 0.1) for i in range(20)], 1),  # an earlier dose stays
    ([record("Fentanyl_IV", 10, 0.4), record("Morphine_IV", 200, 0.4), record("Fentanyl_IV", 400, 0.4)], 0),   # small ones up to a full dose
    ([record("Fentanyl_IV", i, 0.1, mode="ACME_infusionPulse") for i in range(30)], 20),     # a drip: one dose of it
    ([record("Ketamine_IV", 10, 1, "Dissociative")], 1),
])
def test_naloxone_takes_away_the_whole_of_a_slow_push(records, left):
    execute(f"""
        _patient setVariable ["meds", [{",".join(records)}]]; ACM_circulation_fnc_removeMedicationAdjustment = {{[]}};
        [_patient] call {{ {naloxone()} }};
        private _n = count (_patient getVariable "meds");
        [abs (_n - {left}) <= 1 && {{({left} != 0) || {{_n == 0}}}}, "left " + str _n] call _check;
    """)


def test_a_timed_push_is_written_down_once_at_its_end():
    text = source("acm_extended/functions/fn_hardcorePushFinalize.sqf")
    code = adapt(between(text, 'if (_detached) exitWith {true};\n', 'missionNamespace setVariable ["ACME_HCMedPushJob",createHashMap];'))
    code = code.replace('getNumber (configFile >> "ACM_Medication" >> "Concentration" >> (_x select 0) >> "concentration")', "50")
    execute(f"""
        ACME_flushReqMeds = ["Amiodarone"]; private _log = []; private _card = []; private _given = [];
        ACME_fnc_medicationLogText = {{_given = _this select 0; ["150 mg", "L arm"]}}; ace_common_fnc_getName = {{"Medic"}};
        ace_medical_treatment_fnc_addToLog = {{_log pushBack ((_this select 3) select 1);}}; ace_medical_treatment_fnc_addToTriageCard = {{_card pushBack (_this select 1);}};
        private _run = {{params ["_job"]; {code} }};
        [createHashMapFromArray [["patient", _patient], ["pushedMl", 6], ["logParts", [["Amiodarone", 0.5]]]]] call _run;
        [_log isEqualTo ["administered 150 mg to L arm (flush required)"] && {{_card isEqualTo ["150 mg"]}} && {{((_given select 0) select 1) == 150}}, str [_log, _card, _given]] call _check;
        [createHashMapFromArray [["patient", _patient], ["pushedMl", 0], ["logParts", [["Amiodarone", 0.5]]]]] call _run;
        [createHashMapFromArray [["patient", _patient], ["pushedMl", 6]]] call _run;
        [count _log == 1, "nothing given, nothing written"] call _check;
    """)
    assert '["logParts",_sourceParts apply {[_x select 0,(_x select 1)/_total]}]' in source("acm_extended/functions/fn_hardcorePushStart.sqf")


@pytest.mark.parametrize("left,rejected", [("[]", 0), ('["n9"]', 1), ('["other"]', 0)])
def test_a_push_to_a_machine_that_left_ends(left, rejected):
    text = source("acm_extended/functions/fn_syringeDeliveryServerTick.sqf")
    code = adapt(between(text, "        // That machine has left the game.", "        _b set [5,CBA_missionTime+5];"))
    code = code[code.index("if (_nonce in"):].replace("continue;", "_ended = true;")
    assert "_ended = true;" in code
    execute(f"""
        private _receipts = []; ACME_fnc_syringeDeliveryBroker = {{_receipts pushBack _this;}}; ACME_syringeDeliveryLeft = {left};
        private _j = createHashMapFromArray [["session", "s1"]]; private _b = [0,1,2,3,4,5,9]; private _ended = false;
        private _nonce = "n9"; private _request = "r"; private _batchId = "b"; private _id = "i"; {code}
        [count _receipts == {rejected} && {{_ended isEqualTo {str(rejected == 1).lower()}}}, str _receipts] call _check;
        if ({rejected} == 1) then {{[(_receipts select 0 select 0) == "receipt" && {{(_receipts select 0 select 3) == 9}} && {{(_receipts select 0 select 4 select 4) isEqualTo false}}, "refused, so the syringe gets it back"] call _check;}};
    """)
    init = source("acm_extended/functions/fn_inventoryLedgerInit.sqf")
    assert init.index("if (isServer) then {") < init.index('addMissionEventHandler ["PlayerDisconnected"') < init.index('["ACME_syringeDelivery",{')


def test_a_request_that_is_stopping_is_not_sent_again_each_time():
    text = source("acm_extended/functions/fn_syringeDeliveryBroker.sqf")
    code = "{_j set [\"state\",\"stopping\"];call _publish;};"
    assert text.count('if ((_j get "state") in ["awaitBegin","active"]) then ' + code) == 2
    assert "call _publish;call _finish;" not in text
    assert "_public deleteAt _request;" in source("acm_extended/functions/fn_inventoryLedgerBroker.sqf")


# ---------------------------------------------------------------- the four of the circulation

@pytest.mark.parametrize("arrest,asked", [("true", 0), ("false", 1)])
def test_a_running_arrest_leaves_no_request_behind(arrest, asked):
    text = source("acm_extended/functions/fn_arrestLocal.sqf")
    line = adapt(re.search(r"\[_patient, \[_rhythm, 0\][^\n]*", text)[0])
    execute(f"""
        private _asked = -1; ACM_circulation_fnc_setCardiacArrestTargetRhythm = {{_asked = _this select 1;}}; private _rhythm = 1;
        _patient setVariable ["ace_medical_inCardiacArrest", {arrest}]; {line} [_asked == {asked}, str _asked] call _check;
    """)


@pytest.mark.parametrize("have,wanted,back,written", [("true", "true", 1, 0), ("false", "false", 0, 0), ("false", "true", 0, 1), ("true", "false", 0, 1)])
def test_two_medics_with_a_cuff_for_the_same_arm(have, wanted, back, written):
    code = adapt(between(source("circulation/functions/fnc_setPressureCuffLocal.sqf"), "// (two medics at the same arm", "\n};") + "\n};", "circulation")
    code = code[code.index("\n"):]
    execute(f"""
        private _back = 0; private _written = 0;
        CBA_fnc_targetEvent = {{if (_this isEqualTo ["ACME_itemReturn", [_medic, "ACME_PressureCuff"], _medic]) then {{_back = _back + 1;}}}};
        private _pressureCuffState = [{have}, false]; private _partIndex = 2; private _state = {wanted};
        [] call {{ {code} _written = 1; }};
        [_back == {back} && {{_written == {written}}}, str [_back, _written]] call _check;
    """)


def test_a_junctional_wound_tells_only_what_changed():
    text = source("acm_extended/functions/fn_junctionalStartBleed.sqf")
    lines = [x for x in re.findall(r'^.*setVariable \["ACME_JuncLeakNext".*$', text, flags=re.M) if "// reset, so the next bleed" not in x]
    assert len(lines) == 2
    for line in lines:
        assert 'if ((_unit getVariable ["ACME_JuncLeakNext", -1]) != ' in line, line


def test_a_bag_that_could_not_be_hung_is_given_back():
    text = source("acm_extended/functions/fn_rehangUsedBagCommit.sqf")
    assert not re.search(r"serverTime - _issued > 10\}[^\n]*exitWith \{false\}", text)
    assert text.count("ACME_rehangUsedBagResult") >= 3


# ---------------------------------------------------------------- what goes over the network

def ptx():
    text = source("acm_extended/functions/fn_ptxPublish.sqf")
    return adapt(text[text.index("params"):text.index("if (_tension && {!_wasTension")])


def test_the_state_of_a_pneumothorax_is_sent_every_three_seconds_and_at_once_when_something_happens():
    execute(f"""
        private _sent = 0; private _pairs = [];
        ACME_fnc_setVarNet = {{params ["_p", "_n", "_v"]; _p setVariable [_n, _v]; _sent = _sent + 1;}};
        ACM_breathing_fnc_setRuntimeState = {{params ["_p", "_c", "_public"]; {{_p setVariable [["ACM_breathing_Pneumothorax_State", "ACM_breathing_TensionPneumothorax_State"] select ((_x select 0) == "tensionPneumothorax"), _x select 1];}} forEach _c; _pairs pushBack _public;}};
        private _run = {{ {ptx()} }};
        CBA_missionTime = 100; [_patient, [1, 1, 0.2, 0, 0, 0, 1, 1, 0.5]] call _run; [_sent == 1, "first"] call _check;
        for "_i" from 1 to 8 do {{CBA_missionTime = 100 + _i / 4; [_patient, [1, 1 + _i / 1000, 0.2, _i, 0, 0, 1, 1, 0.5]] call _run;}};
        [_sent == 1 && {{((_patient getVariable "ACME_ptx_state") select 3) == 8}}, "exact here, not sent: " + str _sent] call _check;
        [(_patient getVariable "ACM_breathing_Pneumothorax_State") == ((_patient getVariable "ACME_ptx_state") select 7), "state and native value agree"] call _check;
        CBA_missionTime = 103; [_patient, [1, 1.01, 0.2, 9, 0, 0, 1, 1, 0.5]] call _run; [_sent == 2, "after 3 s"] call _check;
        CBA_missionTime = 103.25; [_patient, [1, 1.01, 0.2, 9, 0, 1, 1, 1, 0.5]] call _run; [_sent == 3, "a needle"] call _check;
        CBA_missionTime = 103.5; [_patient, [1, 1.01, 0.2, 9, 0, 1, 1, 1, 0.5], true] call _run; [_sent == 4, "tension"] call _check;
        CBA_missionTime = 103.75; [_patient, [1, 0, 0, 9, 0, 1, 1, 0, 0], false] call _run; [_sent == 5, "all air gone: the others must not keep the last bit"] call _check;
        [!(false in _pairs) || {{(_pairs select 0)}}, "pairs"] call _check;
    """)


@pytest.mark.parametrize("mode,changed,force,sent", [("off", "false", "false", 0), ("off", "true", "false", 1), ("hand", "false", "false", 1), ("off", "false", "true", 1)])
def test_an_open_airway_window_that_suctions_nothing_is_quiet(mode, changed, force, sent):
    text = source("acm_extended/functions/fn_suctionPublish.sqf")
    code = adapt(between(text, "// Nothing is suctioned and nothing changed", "private _totals"))
    code = "if" + code.split("\nif", 1)[1]
    execute(f"""
        private _n = 0; ACME_fnc_ownerDispatch = {{_n = _n + 1;}}; private _mode = "{mode}"; private _changed = {changed}; private _force = {force};
        private _pin = false; private _epoch = 1; private _token = "t"; private _type = 1; {code}
        [_n == {sent}, str _n] call _check;
    """)


def test_the_time_of_the_last_breath_is_exact_here_and_sent_now_and_then():
    code = body("breathing/functions/fnc_setRuntimeState.sqf", "breathing")
    code = re.sub(r"owner _patient", "7", code).replace(", _public];", "];")
    execute(f"""
        private _sent = 0; ACME_fnc_setVarNetApprox = {{params ["_p", "_n", "_v", "_e", "_a"]; _p setVariable [_n, _v]; [[_e, _a] isEqualTo [5, 5], "five seconds"] call _check; _sent = _sent + 1;}};
        private _run = {{ {code} }};
        [_patient, [["bvmLastBreath", 12.5], ["bvmLastBreathOxygen", 12.5]], true] call _run;
        [_sent == 2 && {{(_patient getVariable "ACM_breathing_BVM_lastBreath") == 12.5}}, str _sent] call _check;
        [_patient, [["bvmLastBreath", 12.5]], true] call _run; [_sent == 2, "nothing new"] call _check;
        [_patient, [["bvmLastBreath", 13]], false] call _run; [_sent == 2 && {{(_patient getVariable "ACM_breathing_BVM_lastBreath") == 13}}, "only here"] call _check;
    """)


def steady(stage, extra=""):
    text = source("acm_extended/functions/fn_breathSoundsStart.sqf")
    code = adapt(text[text.index('private _mode = _u getVariable ["ACME_bs_mode", ""];'):text.index("}, 0.25, [_patient]]")]).replace("serverTime", "_serverNow")
    code = code.replace("allPlayers inAreaArray [ASLToAGL getPosASL _u, _dist, _dist, 0, false, _dist]", "[1]").replace('selectRandomWeighted ["S", 0.25, "M", 0.55, "D", 0.2]', '"M"')
    return f"""
        CBA_missionTime = 100; private _serverNow = 100; private _u = _patient; private _killed = 0; private _played = []; private _kill = {{_killed = _killed + 1;}}; ACME_sys_ncdLeak = true;
        CBA_fnc_targetEvent = {{_played pushBack ((_this select 1) select 1);}}; CBA_fnc_waitAndExecute = {{}};
        _u setVariable ["ACME_bs_mode", "steady"]; _u setVariable ["ACME_bs_stage", "{stage}"]; _u setVariable ["ACME_bs_stageAt", 0]; _u setVariable ["ACME_ncd_leak", 0.3];
        _u setVariable ["ACM_breathing_RespirationRate", 18]; {extra}
        private _run = {{ {code} }}; call _run;
    """


def test_the_breathing_of_a_leaking_chest_is_steady():
    execute(steady("apnea") + """
        [(_u getVariable "ACME_bs_stage") == "in" && {(_u getVariable "ACME_bs_gap") == 3.4} && {(_u getVariable "ACME_bs_tier") == "S"}, "one rhythm, one depth"] call _check;""")
    execute(steady("out", '_u setVariable ["ACME_bs_left", 1]; _u setVariable ["ACME_bs_gap", 3.4]; _u setVariable ["ACME_bs_tier", "S"];') + """
        [((_u getVariable "ACME_bs_stageAt") - 100) < 4 && {((_played select 0) find "_S_") > 0}, "no pause between two groups " + str [_u getVariable "ACME_bs_stageAt", _played]] call _check;""")


@pytest.mark.parametrize("change,ends", [("", 0), ('_u setVariable ["ACME_ncd_leak", 0];', 1), ('_u setVariable ["ACME_cs_active", true];', 1), ('_u setVariable ["ACM_breathing_RespirationRate", 0];', 1)])
def test_it_ends_when_the_chest_is_drained_or_he_breathes_otherwise(change, ends):
    execute(steady("apnea", change) + f"[_killed == {ends}, str _killed] call _check;")


@pytest.mark.parametrize("change,starts", [
    ("", 1), ('_patient setVariable ["ACME_bs_pfh", 4];', 0), ('_patient setVariable ["ACME_bs_pfh", -1];', 1), ('_patient setVariable ["ACME_cs_active", true];', 0),
    ('_patient setVariable ["ace_medical_inCardiacArrest", true];', 0), ("_leak = 0.1;", 0),
])
def test_the_sound_comes_back_after_another_one(change, starts):
    text = source("acm_extended/functions/fn_ncdAirLeakTick.sqf")
    code = adapt(text[text.index("if (_leak > (missionNamespace", text.index("// the steady breath sounds run until")):text.index("// the effect itself.")])
    execute(f"""
        private _n = 0; ACME_fnc_breathSoundsStart = {{_n = _n + 1;}}; private _leak = 0.3; _patient setVariable ["ACME_ncd_evacFlagged", true]; {change}
        {code} [_n == {starts}, str _n] call _check;
    """)


def test_no_machine_makes_an_empty_group_when_it_joins():
    mission = source("mission/XEH_postInit.sqf")
    assert "GVAR(TrainingCasualtyGroup) =" not in mission and "GVAR(TrainingBluforGroup)" in mission
    assert "GVAR(CasualtyGroup) =" not in source("evacuation/XEH_postInit.sqf")
    for path, use in (("mission/functions/fnc_generatePatient.sqf", "GVAR(TrainingCasualtyGroup) createUnit"),
                      ("mission/functions/fnc_spawnCustomPatient.sqf", "GVAR(TrainingCasualtyGroup) createUnit"),
                      ("evacuation/functions/fnc_convertCasualty.sqf", "joinSilent GVAR(CasualtyGroup)")):
        text = source(path)
        assert 0 < text.index("createGroup [civilian, true]") < text.index(use), path


@pytest.mark.parametrize("token,ended,failed", [('"mine"', 0, 0), ('"later"', 1, 0), ('""', 1, 1)])
def test_a_turn_for_the_stethoscope_gives_way_to_a_later_one(token, ended, failed):
    """Chosen twice on a casualty lying face down: the first turn failed aloud, brought the menu back and ended the second."""
    code = body("acm_extended/functions/fn_stethoscopeEntryFlipTick.sqf").replace("isNull objectParent _provider", "true").replace("local _provider", "true")
    code = code.replace("animationState _provider", '""').replace("(_provider distance _patient)", "1")
    execute(f"""
        private _patientAlive = true; private _alive = true; private _nowTime = 10; private _ended = 0; private _failed = 0;
        CBA_fnc_removePerFrameHandler = {{_ended = _ended + 1;}}; CBA_fnc_localEvent = {{_failed = 1;}}; ace_common_fnc_displayTextStructured = {{}};
        ACME_fnc_chestSealCanPhysicalRoll = {{true}}; ACME_fnc_treatmentPoseStop = {{}};
        _medic setVariable ["ACME_rollProviderSource", "stethoscopeEntry"]; _medic setVariable ["ACME_rollProviderToken", {token}]; _medic setVariable ["ACME_treatmentPoseState", [3, "roll", "", 0]];
        [[_medic, _patient, "body", 3, "mine", 1.85, -1, 15], 7] call {{ {code} }};
        [_ended == {ended} && {{_failed == {failed}}}, str [_ended, _failed]] call _check;
    """)
