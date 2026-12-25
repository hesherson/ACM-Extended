"""B451: what goes to every machine now and then only, because nobody but the casualty's owner counts with it.

Measured with 30 casualties (tools/qa/missions/mp/load.VR): the circulation map every two seconds and the whole list of
drugs with each sample of a drip were most of what a client received. These tests run the real SQF in SQF-VM. Public
writes are recorded as packets; locality, the clock and the delivery itself are stand-ins, so the wire is not tested here.
"""
import re

from test_b205_network_snapshot_execution import function, instrument, setup
from test_menu_death_lifecycle import ROOT, adapt, execute, read

ADDONS = ROOT / "addons"
MACROS = {"VAR_BLOOD_VOL": "bloodVolume", "VAR_HEART_RATE": "heartRate", "VAR_BLOOD_PRESS": "bloodPressure", "VAR_SPO2": "spo2",
          "VAR_PERIPH_RES": "peripheralResistance", "VAR_PAIN_SUPP": "painSuppress", "VAR_PAIN": "pain", "VAR_MEDICATIONS": "medications",
          "VAR_WOUND_BLEEDING": "woundBleeding", "VAR_INTERNAL_BLEEDING": "internalBleeding"}


def source(path):
    return (ADDONS / path).read_text(encoding="utf-8").replace("\r\n", "\n")


def between(text, start, end):
    i = text.index(start)
    return text[i:text.index(end, i)]


def packets(text, component="core"):
    """Real code of an ACM component: a write with a literal public flag becomes a recorded packet."""
    for macro, name in MACROS.items():
        text = re.sub(rf"\b{macro}\b", f'"ace_medical_{name}"', text)
    text = re.sub(r"\blocal (_\w+)\b", "_patientLocal", text)
    text = re.sub(r"(_\w+) setVariable \[((?:Q\w*GVAR\([^)]*\)|\"[^\"]+\"|_x)), ((?:[^\n;]|\n(?!\n))*?), true\];", r"[\1, \2, \3] call _testPublish;", text)
    return adapt(text, component)


NET = setup() + "private _count = {private _n = _this; {(_x select 0) == toLower _n} count _packets};"


# ---- the state of the circulation

def test_the_circulation_map_goes_every_ten_seconds_and_a_change_that_matters_at_once():
    execute(NET + read("initNetworkSyncConfig") + """
        private _state = createHashMapFromArray [["lastTick", 0], ["shockActive", false]];
        for "_i" from 0 to 119 do {
            _nowTime = 10 + _i * 0.25; _state set ["lastTick", _nowTime];
            [_patient, _state] call ACME_fnc_circStateCommit;
        };
        [count _packets == 3, "30 s: at 10, 20 and 30, not every two seconds: " + str count _packets] call _check;
        [((_patient getVariable "ACME_circ_State") get "lastTick") == _nowTime, "his own machine has every tick"] call _check;
        _nowTime = _nowTime + 0.25; _state set ["shockActive", true];
        [_patient, _state] call ACME_fnc_circStateCommit;
        [count _packets == 4, "shock begins: at once"] call _check;
        _state set ["shockActive", false]; _nowTime = _nowTime + 0.25;
        [_patient, _state] call ACME_fnc_circStateCommit;
        [count _packets == 5, "and ends: at once"] call _check;
    """)


def test_the_machine_that_loses_him_hands_the_map_over():
    """A tick just before the change was not sent: the next owner would go on from a map up to ten seconds old."""
    init = read("ownerInit")
    lost = "private _circState" + between(init, "private _circState", "    [_unit, \"retire\"] call ACME_fnc_aiProtectionSync;").split("private _circState", 1)[1]
    lost = lost[:lost.rindex("};")].replace("alive _unit", "_patientAlive")
    code = NET + "private _unit = _patient; private _lost = {" + instrument(lost) + "};" + """
        private _state = createHashMapFromArray [["lastTick", 10]];
        [_patient, _state] call ACME_fnc_circStateCommit;
        _nowTime = 14; _state set ["lastTick", 14]; [_patient, _state] call ACME_fnc_circStateCommit;
        [count _packets == 1, "held back"] call _check;
        _patientLocal = false; call _lost;
        [count _packets == 2 && {(_wire get "acme_circ_state") == str _state}, "handed over"] call _check;
        _patientAlive = false; call _lost;
        [count _packets == 2, "not for a dead one"] call _check;
        _patientAlive = true; _patient setVariable ["ACME_circ_State", createHashMap]; call _lost;
        [count _packets == 2, "nor for a soldier who never had one"] call _check;
    """
    execute(code)


def test_the_shock_switch_works_on_his_own_machine():
    """It wrote back the whole map of the machine that pressed it."""
    code = adapt(re.sub(r"\blocal _patient\b", "_patientLocal", read("toggleShock")))
    execute(f"""
        private _patientLocal = false; private _commits = 0; private _texts = []; ACME_circ_activePatients = [];
        ACME_fnc_circStateCommit = {{_commits = _commits + 1;}}; ACME_fnc_netNotice = {{_texts pushBack (_this select 2);}};
        ACME_fnc_bpNative = {{[80, 120]}};
        private _toggle = {{ {code} }};
        [_medic, _patient, "body"] call _toggle;
        [_commits == 0 && {{count _events == 1}} && {{(_events select 0 select 0) == "ACME_ownerCommand"}} && {{(_events select 0 select 1 select 1) == "toggleShock"}}, "sent to his owner"] call _check;
        _patientLocal = true; [_medic, _patient, "body"] call _toggle;
        [_commits == 1 && {{_texts isEqualTo [_medic]}} && {{count _events == 1}}, "done there, and the medic is told"] call _check;
    """)
    assert 'case "toggleShock": {_args call ACME_fnc_toggleShock;};' in read("ownerDispatch")
    assert "displayText" not in read("toggleShock")


# ---- a drip: saline burden, level in the blood, what is still to act

def test_the_last_value_of_the_saline_burden_and_of_a_drug_level_arrives():
    track = instrument(read("salineAcidosisTrack")).replace("continue;", "")
    level = between(read("circHandle"), "        if (_pkDrive > 0 || {_lvl > 0}) then {", "    } forEach _hoistPkRows;")
    execute(NET + """
        ACME_fnc_clinicalTickDelta = {1}; ACME_circ_activePatients = [_patient];
        _patient setVariable ["ACME_circ_salineGivenMl", 0];
        [_patient, "ACME_circ_salineGivenMl", 20.2, 50, 10] call ACME_fnc_setVarNetApprox;
        for "_i" from 1 to 40 do {_nowTime = 10 + _i; """ + track + """};
        [(_patient getVariable "ACME_circ_salineGivenMl") == 0, "cleared here"] call _check;
        [(_wire get "acme_circ_salinegivenml") == "0", "and everywhere"] call _check;
        [("ACME_circ_salineGivenMl" call _count) <= 4, "in few steps: " + str ("ACME_circ_salineGivenMl" call _count)] call _check;

        private _pkRateScale = 1; private _pkClear = 1; private _pkHalf = 1; private _pkScale = 1; private _pkDt = 0.25;
        private _pkDrive = 1; private _lvlKey = "ACME_serum_Ketamine"; private _lvl = 0;
        for "_i" from 1 to 200 do {
            _nowTime = 60 + _i * 0.25; if (_i > 60) then {_pkDrive = 0;};
            _lvl = _patient getVariable [_lvlKey, 0];
    """ + instrument(level) + """
        };
        [(_patient getVariable _lvlKey) == 0 && {(_wire get "acme_serum_ketamine") == "0"}, "washed out everywhere"] call _check;

        // 1 g of TXA over ten minutes: hundreds of units, so any small step is passed several times a second
        _pkClear = 0.2; _pkHalf = 7200; _pkDrive = 100; _lvlKey = "ACME_serum_TXA"; _lvl = 0;
        for "_i" from 1 to 240 do {
            _nowTime = 120 + _i * 0.25; _lvl = _patient getVariable [_lvlKey, 0];
    """ + instrument(level) + """
        };
        private _sent = "ACME_serum_TXA" call _count;
        [_lvl > 2 && {_sent >= 6} && {_sent <= 7}, "a minute of it, once and then every ten seconds: " + str [_lvl, _sent]] call _check;
    """)
    assert '[_patient, "ACME_circ_salineGivenMl", ' in read("fluidCommit") and ", 50, 10] call ACME_fnc_setVarNetApprox;" in read("fluidCommit")


def drive():
    out = ""
    for name in ("medicationDriveAdd", "medicationDriveTick"):
        out += f"ACME_fnc_{name}={{" + instrument(read(name).replace("finite _amount", "true")) + "};"
    return NET + out + read("initNetworkSyncConfig") + """
        ACME_fnc_clinicalEpoch = {1}; ACME_fnc_deadPhysiologyFreeze = {};
        ACME_infusion_pk = createHashMapFromArray [["Norepinephrine", [1, 1]]];
        CBA_fnc_waitAndExecute = {_waits pushBack [_this select 0, _this select 1, _nowTime + (_this select 2), false];};
        private _due = {for "_w" from 0 to (count _waits - 1) do {private _job = _waits select _w; if (!(_job select 3) && {(_job select 2) <= _nowTime}) then {_job set [3, true]; (_job select 1) call (_job select 0);};};};
        missionNamespace setVariable ["ACME_driveIsInfusion", true]; missionNamespace setVariable ["ACME_hcEff_medications", true];
        private _step = {call _due; if (_this) then {[_patient, "Norepinephrine_IV", 1, 3] call ACME_fnc_medicationDriveAdd;}; [_patient, 0.25] call ACME_fnc_medicationDriveTick;};
    """


def test_a_drip_tells_its_queue_at_the_start_every_ten_seconds_and_at_the_end():
    execute(drive() + """
        // (a sample every three seconds, given over the next three: fn_infusionDeliver.sqf)
        for "_i" from 0 to 119 do {_nowTime = 10 + _i * 0.25; (_i % 12 == 0) call _step;};
        private _running = "ACME_medicationDriveQueue" call _count;
        [_running >= 3 && {_running <= 7}, "30 s of a drip, once a second before: " + str _running] call _check;
        [("ACME_medicationDriveQueue" call _count) > 0 && {(_packets select 0 select 0) == "acme_medicationdrivequeue"}, "its first sample at once"] call _check;
        for "_i" from 120 to 170 do {_nowTime = 10 + _i * 0.25; false call _step;};
        [(_wire get "acme_medicationdrivequeue") == "[]", "it stopped: the others have an empty queue within ten seconds"] call _check;
        private _before = "ACME_medicationDriveQueue" call _count;
        _nowTime = 53; missionNamespace setVariable ["ACME_driveIsInfusion", false]; true call _step;
        [("ACME_medicationDriveQueue" call _count) > _before, "a push: at once"] call _check;
    """)


def test_a_death_in_the_middle_of_a_drip_empties_the_queue_everywhere():
    code = instrument(re.sub(r"\balive _patient\b", "_patientAlive", read("deadPhysiologyFreeze")).replace('_patient getVariable [_name, nil]', '_patient getVariable _name')).replace(
        "_patient setVariable [_name, _value, true]", "[_patient, _name, _value] call _testPublish")
    execute(NET + f"""
        _patientAlive = false; private _freeze = {{ {code} }};
        _patient setVariable ["ACME_medicationDriveQueue", []]; _patient setVariable ["ACME_medicationDriveFlushToken", [7, 1, 10]];
        [_patient] call _freeze;
        [("ACME_medicationDriveQueue" call _count) == 1, "his queue is empty here, the others still have the last one"] call _check;
        _patient setVariable ["ACME_deadPhysiologyFrozenLocal", false]; _patient setVariable ["ACME_medicationDriveFlushToken", []];
        [_patient] call _freeze;
        [("ACME_medicationDriveQueue" call _count) == 1, "nothing waits: nothing to send"] call _check;
    """)


# ---- the list of drugs (network-2)

LIST = '"ace_medical_medications" call _count'


def medications():
    """The real way of a sample: record, exposure, and what goes out."""
    send = packets(source("core/functions/fnc_sendMedications.sqf"))
    # (the loop at its end writes with the name of the list item)
    assert "[_patient, _x, _value] call _testPublish;" in send
    add = packets(source("core/overrides/fnc_addMedicationAdjustment.sqf")); add = add[add.index("params ["):]
    add = re.sub(r"TRACE_7\([^\n]*\n", "\n", add); add = re.sub(r"WARNING_1\([^;]*;", "", add).replace("ACM_ROUTE_IM", "0")
    exposure = packets(between(read("medicationExposure"), "params [", "if (_class == \"Naloxone\")"))
    return NET + read("initNetworkSyncConfig") + f"""
        ACM_core_fnc_sendMedications = {{ {send} }}; private _add = {{ {add} }}; private _expose = {{ {exposure} }};
        ACME_fnc_compactMedicationRecords = {{_this select 0}};
        CBA_fnc_waitAndExecute = {{_waits pushBack [_this select 0, _this select 1, CBA_missionTime + (_this select 2), false];}};
        private _at = {{CBA_missionTime = _this; _nowTime = _this; for "_w" from 0 to (count _waits - 1) do {{private _job = _waits select _w; if (!(_job select 3) && {{(_job select 2) <= CBA_missionTime}}) then {{_job set [3, true]; (_job select 1) call (_job select 0);}};}};}};
        private _give = {{
            params ["_drug", "_drip"];
            [_patient, _drug, 60, 600, 0, 0, 0, 1, 60, 0, 0, 0, 0.1, _drug, -1, _drip] call _add;
            [_patient, _drug, 1, true, 10, ["", [], 3, ["bolus", "infusion"] select _drip]] call _expose;
        }};
        private _here = {{count (_patient getVariable ["ace_medical_medications", []])}};
    """


def test_a_drip_sends_the_list_of_drugs_at_its_start_and_every_ten_seconds():
    execute(medications() + f"""
        for "_t" from 0 to 57 step 3 do {{(100 + _t) call _at; ["Propofol_IV", true] call _give; if (_t == 0) then {{[({LIST}) == 1, "its start: at once"] call _check;}};}};
        [call _here == 20, "his own machine has every sample"] call _check;
        [({LIST}) >= 5 && {{({LIST}) <= 8}}, "a minute of a drip was 20 lists, now " + str ({LIST})] call _check;
        [("ACME_medicationAdmitted" call _count) == ({LIST}) && {{("ACME_medicationGenerations" call _count) == ({LIST})}}, "the two tables go with it"] call _check;
        [count _waits <= 6, "one waiting call in ten seconds, not one a sample: " + str count _waits] call _check;
        private _before = {LIST};
        ["Ketamine_IV", true] call _give;
        [({LIST}) == _before + 1, "a second drip starts: at once"] call _check;
        158 call _at; ["Fentanyl_IV", false] call _give;
        [({LIST}) == _before + 2 && {{(_wire get "ace_medical_medications") == str (_patient getVariable "ace_medical_medications")}}, "a push: at once, with all that waited"] call _check;
        160 call _at; ["Propofol_IV", true] call _give; [({LIST}) == _before + 2, "this one waits"] call _check;
        171 call _at;
        [({LIST}) == _before + 3 && {{(_wire get "ace_medical_medications") == str (_patient getVariable "ace_medical_medications")}}, "nothing more was given: the last sample still arrives"] call _check;
        300 call _at; [({LIST}) == _before + 3, "and then nothing goes out any more"] call _check;
        ["Propofol_IV", true] call _give; [({LIST}) == _before + 4, "it runs again after a pause: at once"] call _check;
    """)


def test_the_end_of_a_drip_sends_what_waits_and_only_that():
    deliver = instrument(read("infusionDeliver"))
    execute(medications() + f"""
        private _deliver = {{ {deliver} }}; ACME_infusion_minPulseDose = createHashMap; ACME_infusion_pulseInterval = 3;
        ace_medical_treatment_fnc_medicationLocal = {{["Propofol_IV", true] call _give;}};
        private _entry = []; _entry resize 26; {{_entry set [_forEachIndex, 0];}} forEach _entry;
        _entry set [11, "Propofol_IV"]; _entry set [12, "Propofol_IV"]; _entry set [17, 0.5];
        100 call _at; _entry set [15, 5]; [_patient, _entry] call _deliver;
        103 call _at; _entry set [15, 5]; [_patient, _entry] call _deliver;
        [({LIST}) == 1, "one waits"] call _check;
        104 call _at; [_patient, _entry, true] call _deliver;
        [({LIST}) == 2, "taken off with nothing left to give: the others get it now"] call _check;
        [_patient, _entry, true] call _deliver; [({LIST}) == 2, "once"] call _check;
        106 call _at; _entry set [15, 5]; [_patient, _entry, true] call _deliver;
        [({LIST}) == 3 && {{call _here == 3}}, "the last dose of a bag: at once"] call _check;
        _entry set [17, 0]; 107 call _at; ["Propofol_IV", true] call _give;
        [_patient, _entry, true] call _deliver;
        [({LIST}) == 3, "an empty bag left hanging does not send the samples of another drip"] call _check;
    """)
    loop = read("handleInfusions")
    stopped = between(loop, "if ((CBA_missionTime - (_e param [18, 0])) > 1.5) then {", "[_p, _e, (_bag select 1)")   # clamped, paused
    assert stopped.index("if ((_e param [17, 0]) > 0) then {[_p] call ACM_core_fnc_sendMedications;};") < stopped.index("_e set [17, 0];")


def test_a_machine_that_lost_him_sends_no_late_list():
    execute(medications() + f"""
        100 call _at; ["Propofol_IV", true] call _give; 103 call _at; ["Propofol_IV", true] call _give;
        [({LIST}) == 1, "one waits"] call _check;
        _patientLocal = false; 120 call _at;
        [({LIST}) == 1, "the new owner has the list now: not written over"] call _check;
        _patientLocal = true; ["Propofol_IV", true] call _give;
        [({LIST}) == 2, "he comes back: goes on"] call _check;
    """)


def test_a_sample_that_waited_at_a_death_does_not_silence_the_next_life():
    """At a respawn the new body gets a copy of the old one's variables. The send that waits still belongs to the old body."""
    execute(medications() + f"""
        100 call _at; ["Propofol_IV", true] call _give; 103 call _at; ["Propofol_IV", true] call _give;
        [({LIST}) == 1 && {{count _waits == 1}}, "one waits"] call _check;
        // the engine's copy: everything he had, on another object
        {{_medic setVariable [_x, _patient getVariable _x];}} forEach ((allVariables _patient) select {{(_x find "acm") == 0 || {{(_x find "ace_") == 0}}}});
        _patient = _medic; _patient setVariable ["ace_medical_medications", []];
        130 call _at; private _before = {LIST};
        ["Propofol_IV", true] call _give; [({LIST}) == _before + 1, "a drip in his new life starts: at once"] call _check;
        133 call _at; ["Propofol_IV", true] call _give; [({LIST}) == _before + 1, "the next one waits"] call _check;
        145 call _at;
        [({LIST}) == _before + 2 && {{(_wire get "ace_medical_medications") == str (_medic getVariable "ace_medical_medications")}}, "and arrives"] call _check;
    """)


def test_samples_that_run_out_do_not_send_everything():
    vitals = source("core/overrides/fnc_handleUnitVitals.sqf")
    code = packets(between(vitals, "    if (_deletedDose) then {", "\n};\n"))
    mark = between(vitals, "            if ((_x param [16, \"\"])", "            _adjustments deleteAt")
    execute(medications() + f"""
        private _unit = _patient; private _syncValues = false; private _adjustments = [];
        private _out = {{private _deleted = true; private _deletedDose = false; private _x = _this; {mark} {code}}};
        private _sample = ["Propofol_IV", 0, 60, 600, 0, 0, 0, 1, 60, 0, 0, 0, 0.1, "Propofol_IV", -1, "", "ACME_infusionPulse"];
        _patient setVariable ["ACM_core_MedicationsSentAt", 98]; 100 call _at;
        _sample call _out; [({LIST}) == 0 && {{!_syncValues}}, "a sample of a drip: neither the list nor the vital signs"] call _check;
        108 call _at; [({LIST}) == 1, "the shorter list follows"] call _check;
        (_sample select [0, 15]) call _out; [({LIST}) == 2 && {{_syncValues}}, "a push has worn off: at once, as before"] call _check;
    """)


# ---- vital signs (network-5)

def vitals():
    sync = packets(source("core/functions/fnc_syncVitals.sqf"))
    return NET + f"""
        ACM_core_fnc_syncVitals = {{ {sync} }}; private _go = {{CBA_missionTime = _this; _nowTime = _this; [_patient] call ACM_core_fnc_syncVitals;}};
        {{_patient setVariable [_x, 5];}} forEach ["ace_medical_bloodVolume", "ace_medical_heartRate", "ace_medical_spo2", "ACM_circulation_Plasma_Volume", "ACME_resp_neuralRR"];
        _patient setVariable ["ace_medical_bloodPressure", [80, 120]];
    """


def test_only_the_vital_signs_that_changed_go_out():
    execute(vitals() + """
        0 call _go; [count _packets == 6, "the first time: all he has, " + str count _packets] call _check;
        15 call _go; 30 call _go; [count _packets == 6, "nothing changed: silence"] call _check;
        _patient setVariable ["ace_medical_heartRate", 5.4]; _patient setVariable ["ace_medical_bloodPressure", [81, 120]];
        45 call _go;
        [count _packets == 8 && {(_wire get "ace_medical_heartrate") == "5.4"} && {(_wire get "ace_medical_bloodpressure") == "[81,120]"}, "what changed"] call _check;
        // an arrest elsewhere in the code tells the others 0 by itself, and the pulse is then as it was here
        ["_x"] call {}; _wire set ["ace_medical_heartrate", "0"];
        60 call _go; [(_wire get "ace_medical_heartrate") == "0", "not seen from here"] call _check;
        121 call _go; [count _packets == 14 && {(_wire get "ace_medical_heartrate") == "5.4"}, "put right by the two minutes' round"] call _check;
    """)


def test_a_new_owner_starts_anew():
    execute(vitals() + """
        0 call _go; _ownerNum = 9; private _before = count _packets;
        _patient setVariable ["ACME_net_scalarCache", createHashMap]; _patient setVariable ["ACME_net_cacheOwner", []];
        15 call _go; [count _packets == _before + 6, "all of it, once"] call _check;
        30 call _go; [count _packets == _before + 6, "then silence again"] call _check;
    """)


def test_the_tick_itself_sends_nothing_any_more():
    tick = source("core/overrides/fnc_handleUnitVitals.sqf")
    for name in ("updateOxygen", "updateHeartRate", "updatePainSuppress", "updatePeripheralResistance"):
        assert re.search(rf"_deltaT, false\] call ACEFUNC\(medical_vitals,{name}\);", tick), name
    assert tick.index("_unit setVariable [VAR_BLOOD_PRESS, _bloodPressure];") < tick.index("if (_syncValues) then {[_unit] call FUNC(syncVitals);};")
    assert "PREP(syncVitals);" in source("core/XEH_PREP.hpp") and "PREP(sendMedications);" in source("core/XEH_PREP.hpp")
    bleeding = source("core/overrides/fnc_updateWoundBloodLoss.sqf")
    assert not re.search(r"setVariable \[VAR_(?:WOUND|INTERNAL)_BLEEDING, [^\n]*, true\];", bleeding)
    assert len(re.findall(r"\[_unit, VAR_(?:WOUND|INTERNAL)_BLEEDING, [^\n]*\] call ACME_fnc_setVarNet;", bleeding)) == 4
    volumes = source("circulation/functions/fnc_getBloodVolumeChange.sqf"); sent = source("core/functions/fnc_syncVitals.sqf")
    kept = re.findall(r"_unit setVariable \[(QEGVAR\(\w+,\w+\)|\"\w+\"), \w+\];", volumes)
    assert len({name for name in kept if name in sent}) == 9, kept      # (kept on his machine, and each of them in the list that is sent)
    for name in re.findall(r"QEGVAR\(\w+,\w+\)|\"\w+\"", sent[sent.index("} forEach ["):]):
        assert not re.search(rf"setVariable \[{re.escape(name)}, [^\n]*, (?:true|_syncValues)\];", volumes), name
    assert '_unit setVariable ["ACME_resp_deliveredRR", _rr];' in source("breathing/functions/fnc_updateRespirationRate.sqf")


def test_the_machine_that_loses_him_sends_what_was_kept_back():
    text = source("core/functions/fnc_sendVitals.sqf")
    code = packets(text[text.index("{\n    private _value"):].replace("\ntrue", ""))
    execute(NET + f"""
        ACME_infusion_pk = createHashMapFromArray [["Ketamine", []], ["Propofol", []]];
        {{_patient setVariable [_x, 3];}} forEach ["ace_medical_medications", "ACME_medicationAdmitted", "ACME_medicationGenerations",
            "ACME_medicationDriveQueue", "ACME_vent_fightHRAdjust", "ACME_vent_fightResistAdjust", "ACME_circ_salineGivenMl", "ACME_serum_Ketamine"];
        _patient setVariable ["ACME_serum_Propofol", 0]; private _hand = {{ {code} }};
        call _hand;
        [count _packets == 5 && {{({LIST}) == 0}}, "nothing of the list waits, everybody has it: " + str (_packets apply {{_x select 0}})] call _check;
        [("ACME_serum_Ketamine" call _count) == 1 && {{("ACME_serum_Propofol" call _count) == 0}}, "only the drugs in his blood"] call _check;
        _patient setVariable ["ACM_core_MedicationsWait", true]; call _hand;
        [({LIST}) == 1 && {{("ACME_medicationAdmitted" call _count) == 1}} && {{("ACME_medicationGenerations" call _count) == 1}}, "samples of a drip wait: the list too"] call _check;
        [!(_patient getVariable "ACM_core_MedicationsWait"), "and wait no longer"] call _check;
    """)


def test_the_stress_of_fighting_a_ventilator_stays_with_his_owner_and_its_end_is_told():
    text = read("ventDriveTick")
    ease = instrument(between(text, "    private _fightEase = {", "    // A badly asynchronous mandatory breath"))
    release = instrument(between(text, "    {\n        _x params [\"_key\", \"_fall\"];", "\n};"))
    execute(NET + f"""
        private _dt = 0.25; private _fightHRTgt = 18; private _fightResTgt = 9;
        for "_i" from 1 to 240 do {{_nowTime = 10 + _i * 0.25; {ease}}};
        [count _packets == 0 && {{(_patient getVariable "ACME_vent_fightHRAdjust") > 5}} && {{(_patient getVariable "ACME_vent_fightResistAdjust") > 3}}, "a minute of it: only here"] call _check;
        // (the machine that lost him in between handed these over: the others have them)
        _wire set ["acme_vent_fighthradjust", "9"]; _wire set ["acme_vent_fightresistadjust", "5"];
        for "_i" from 1 to 60 do {{_nowTime = 70 + _i * 0.25; {release}}};
        [(_patient getVariable "ACME_vent_fightHRAdjust") == 0 && {{(_patient getVariable "ACME_vent_fightResistAdjust") == 0}}, "over within 15 s"] call _check;
        [(_wire get "acme_vent_fighthradjust") == "0" && {{(_wire get "acme_vent_fightresistadjust") == "0"}}, "and nobody keeps an old one"] call _check;
        [count _packets == 2, "each told once: " + str count _packets] call _check;
    """)
    assert '_patient setVariable ["ACME_vent_mlPerKg", _mlPerKg];' in text


# ---- monitors

def test_a_monitor_sends_a_number_when_it_changes():
    text = source("circulation/functions/fnc_handleAED.sqf")
    code = adapt(between(text, "    if (_capnographStatus) then {", "\n}, 0, [_patient, _medic]] call CBA_fnc_addPerFrameHandler;").replace("GET_RESPIRATION_RATE(_patient)", "_rate"), "circulation")
    execute(NET + f"""
        private _capnographStatus = true; private _rate = 14; private _co2 = 38; ACM_breathing_fnc_getEtCO2 = {{_co2}};
        private _run = {{for "_f" from 0 to 1000 do {{CBA_missionTime = _this + _f * 0.02; {code}}};}};
        100 call _run; [count _packets == 2, "20 s of the same numbers: " + str count _packets] call _check;
        _co2 = 22; 120 call _run; [count _packets == 3 && {{(_wire get "acm_circulation_aed_co2_display") == "22"}}, "the one that changed"] call _check;
        // taken off (0 for everybody) and put on again with the same number
        [_patient, "ACM_circulation_AED_CO2_Display", 0] call _testPublish; 140 call _run;
        [(_wire get "acm_circulation_aed_co2_display") == "22", "shown again"] call _check;
    """)
    assert not re.search(r"setVariable \[QGVAR\(AED_(?:Pads|PulseOximeter|RR|CO2)_Display\), round", text)


def test_the_finger_probe_sends_a_reading_when_it_changes():
    text = source("breathing/functions/fnc_handlePulseOximeter.sqf")
    code = between(text, "    private _displayArray = +", "            private _shown = ") + "}; } forEach [0];"
    code = adapt(code.replace("(GET_BLOOD_PRESSURE(_patient)) params", "[80, 120] params").replace("HAS_TOURNIQUET_APPLIED_ON(_patient,(_x + 2))", "_tight")
                 .replace("HAS_PULSE_P(_patient)", "true").replace("GET_HEART_RATE(_patient)", "_pulse"), "breathing")
    execute(NET + f"""
        private _tight = false; private _pulse = 80; ACM_breathing_fnc_getSpO2 = {{97}}; CBA_missionTime = 100;
        private _look = {{ {code} }};
        call _look; call _look; [count _packets == 1, "the same reading once"] call _check;
        _pulse = 90; call _look; [count _packets == 2 && {{(_wire get "acm_breathing_pulseoximeter_display") == "[[97,90],[0,0]]"}}, "a new one"] call _check;
        _tight = true; call _look; call _look; [count _packets == 3 && {{(_wire get "acm_breathing_pulseoximeter_display") == "[[0,0],[0,0]]"}}, "a tourniquet: no reading"] call _check;
    """)


def test_two_lifepaks_tick_for_compressions_each_on_its_own():
    text = source("circulation/functions/fnc_AED_TrackCPR.sqf")
    assert "GVAR(loopTime_cpr)" not in text
    body = between(text, "    if (((_patient getVariable [QGVAR(AED_CPRTickAt)", "\n}, 0, [_patient]] call CBA_fnc_addPerFrameHandler;")
    body = adapt(re.sub(r"playSound3D [^;]*;", "_ticks pushBack _patient;", body), "circulation")
    execute(f"""
        private _ticks = []; private _frame = {{private _patient = _this; {body}
        }};
        for "_f" from 0 to 100 do {{CBA_missionTime = 100 + _f * 0.05; _patient call _frame; _medic call _frame;}};
        private _one = {{_x isEqualTo _patient}} count _ticks; private _two = {{_x isEqualTo _medic}} count _ticks;
        [_one >= 7 && {{_one <= 9}} && {{_two == _one}}, "in 5 s: " + str [_one, _two]] call _check;
    """)


def test_the_leash_of_a_lifepak_does_not_run_out():
    text = source("circulation/functions/fnc_handleAED.sqf")
    leash = text[text.index("// The leash of these readings only"):]
    assert "}, [_patient, _medic, _inVehicle, _PFH]] call CBA_fnc_waitUntilAndExecute;" in leash      # (no time limit: CBA waits on)
    ends = adapt(between(leash, 'params ["_patient", "_medic", "", "_PFH"];', "\n}, {"), "circulation")
    execute(f"""
        ACME_fnc_patientInteractionDistance = {{_distance}}; ACM_circulation_AEDDistanceLimit = 8; private _near = true; ACME_fnc_sameCabin = {{_near}};
        private _ends = {{ {ends} }}; _patient setVariable ["ACM_circulation_AED_PFH", 4];
        [!([_patient, _medic, false, 4] call _ends), "beside him"] call _check;
        _distance = 9; [[_patient, _medic, false, 4] call _ends, "walked off"] call _check;
        _distance = 1; _patient setVariable ["ACM_circulation_AED_PFH", 5]; [[_patient, _medic, false, 4] call _ends, "connected anew"] call _check;
        [[objNull, _medic, false, 4] call _ends, "he is gone: it ends too"] call _check;
    """)


# ---- frame time

def test_an_ai_casualty_beside_a_player_is_counted_twice_a_second():
    assert '["circ", [0.25, missionNamespace getVariable ["ACME_perf_hotPeriodCircAI", 0.5]], ' in read("circHandle")
    code = adapt(re.sub(r"\bisPlayer _x\b", '(_x getVariable ["t_player", false])', read("sliceDue")).replace("diag_frameNo", "_frameNo"))
    execute(f"""
        private _frameNo = 0; ACME_perf_sliceBudgetMs = 1000; private _ai = parsingNamespace;
        ACME_fnc_sliceDue = {{ {code} }};
        _medic setVariable ["t_player", true]; _patient setVariable ["ACME_vent_connected", true];
        {{_x setVariable ["ACME_perf_hotUntil", 1e9];}} forEach [_ai, _patient];
        private _run = {{
            params ["_key", "_hot"]; private _n = [0, 0, 0];
            for "_f" from 0 to 1000 do {{
                _frameNo = _frameNo + 1; CBA_missionTime = CBA_missionTime + 0.02;
                {{private _i = [_medic, _patient, _ai] find _x; _n set [_i, (_n select _i) + 1];}} forEach ([_key, _hot, 1, {{[_medic, _patient, _ai]}}, 0.00001] call ACME_fnc_sliceDue);
            }};
            _n
        }};
        private _n = ["t_circ", [0.25, 0.5]] call _run;
        [(_n select 0) > 70 && {{(_n select 1) > 70}}, "a player and one on a ventilator, 20 s: " + str _n] call _check;
        [(_n select 2) > 36 && {{(_n select 2) < 42}}, "the AI: " + str _n] call _check;
        _n = ["t_plain", 0.25] call _run;
        [(_n select 2) > 70, "a worker with one period: as before " + str _n] call _check;
        ACME_perf_aiLod = false; _n = ["t_off", [0.25, 0.5]] call _run;
        [(_n select 2) > 70, "switched off: everybody four times a second " + str _n] call _check;
        [abs ((_n select 2) - (_n select 0)) <= 2, "at the player's own pace " + str _n] call _check;
        ACME_perf_aiLod = true; _ai setVariable ["ACME_perf_hotUntil", 0]; _n = ["t_far", [0.25, 0.5]] call _run;
        [(_n select 2) > 17 && {{(_n select 2) < 23}}, "nobody near: once a second " + str _n] call _check;
    """)


def tow():
    text = source("acme_sked_ace/functions/fn_towWebbingLocal.sqf")
    rest = "if (!_held && {!_wasHeld}" + between(text, "if (!_held && {!_wasHeld}", "    private _right = ").split("if (!_held && {!_wasHeld}", 1)[1]
    lies = between(text, "        private _under = ", "        _lies = [") + between(text, "        _lies = [", ";\n") + ";"
    engine = lambda s: re.sub(r"\btime\b", "_clock", s.replace("diag_frameNo", "_frameNo")).replace("isNull (_under param [2, _body])", "((_under param [2, _body]) isEqualTo objNull)").replace("random 2", "1")
    return engine(rest), engine(lies)


def test_a_sked_on_the_ground_probes_once_a_second_and_one_strap_a_frame_is_drawn_for_its_age():
    rest, lies = tow()
    execute(f"""
        private _clock = 0; private _frameNo = 0; private _probes = 0; private _z = 0; private _on = objNull; private _bodies = [];
        acme_sked_fnc_dragSupport = {{_probes = _probes + 1; [_z, [0, 0, 1], _on]}};
        private _held = false; private _wasHeld = false; private _flight = []; private _pose = 1; private _stamp = 1;
        private _at = [0, 0, 0]; private _ceiling = 1;
        private _new = {{private _body = _patient; private _lies = []; {lies} [_lies, _clock]}};
        private _frame = {{ // true: drawn again
            params ["_sked"]; private _lies = _sked select 0; private _next = _sked select 1; private _body = _patient;
            private _state = [0, 0, 0, 0, 0, 0, 0, 0, _next]; private _drawn = false;
            call {{ {rest} _drawn = true; }};
            _sked set [1, _state select 8]; _drawn
        }};
        private _run = {{
            params ["_skeds", "_from", "_seconds"]; private _redrawn = []; _probes = 0;
            for "_f" from 1 to (_seconds * 50) do {{
                _clock = _from + _f * 0.02; _frameNo = _frameNo + 1; private _n = 0;
                {{if ([_x] call _frame) then {{_n = _n + 1; private _made = call _new; _probes = _probes - 1; _x set [0, _made select 0]; _x set [1, _made select 1];}};}} forEach _skeds;
                if (_n > 0) then {{_redrawn pushBack _n;}};
            }};
            _redrawn
        }};
        private _twelve = []; for "_i" from 1 to 12 do {{_twelve pushBack (call _new);}};
        private _drawn = [_twelve, 0, 20] call _run;
        [_drawn isEqualTo [], "20 s on the ground: no strap drawn again " + str _drawn] call _check;
        [_probes >= 12 * 18 && {{_probes <= 12 * 21}}, "one probe a second each: " + str _probes] call _check;
        _drawn = [_twelve, 20, 25] call _run;
        [count _drawn == 12 && {{selectMax _drawn == 1}}, "all are due in one moment: one a frame, the others with their next probe " + str _drawn] call _check;
        _z = -0.4; _drawn = [[_twelve select 0], 45, 1.1] call _run;
        [_drawn isEqualTo [1], "the ground went away: within a second " + str _drawn] call _check;
        _on = _patient; private _deck = [call _new];
        _drawn = [_deck, _clock, 4] call _run;
        [_probes >= 18 && {{_probes <= 21}}, "on a deck: five probes a second, as before " + str _probes] call _check;
        _drawn = [_deck, _clock, 2] call _run; [_drawn isEqualTo [1], "and drawn again after five seconds"] call _check;
    """)
    support = source("acme_sked_ace/functions/fn_dragSupport.sqf")
    assert support.rstrip().endswith("[_z,_normal,_on]") and support.count("_on = _object;") == 1


def test_only_the_ventilated_are_listened_to_twenty_times_a_second():
    text = read("registerVentilatorAudioRuntime")
    code = adapt(between(text, "ACME_vent_alarmCandidates = _candidates select {", "ACME_vent_alarmDiscoverAt = _now + 0.5;"))
    execute(f"""
        private _candidates = [_medic, _patient, parsingNamespace];
        _patient setVariable ["ACME_vent_onPatient", true]; parsingNamespace setVariable ["ACME_vent_alarms", ["apnea"]];
        {code}
        [ACME_vent_alarmCandidates isEqualTo [_patient, parsingNamespace], "on a ventilator, or one still sounds"] call _check;
    """)


def test_a_players_machine_searches_only_around_casualties_near_its_own_people():
    text = read("downedNoPush")
    code = "private _mine = " + between(text, "private _mine = ", "private _walkers = [];").split("private _mine = ", 1)[1]
    code = code.replace("local _x", '(_x getVariable ["t_local", false])').replace("isNull objectParent _x", "true").replace("allUnits", "_all")
    reach = re.search(r"#define NOPUSH_RANGE (\d+)", text)[1]
    skip = re.search(r"    if \((_few && [^\n]*)\) then \{continue\};", text)[1].replace("NOPUSH_RANGE", reach).replace(
        "_x distance2D _p", 'abs ((_x getVariable "t_at") - (_p getVariable "t_at"))')
    run = lambda screen: f"""
        call {{ private _all = [_medic, _patient]; private _p = _patient; {code.replace("hasInterface", screen)}
            private _lp = _p getVariable ["t_local", false]; {skip} }}
    """
    execute(f"""
        _medic setVariable ["t_local", true]; _medic setVariable ["t_at", 0]; _patient setVariable ["t_at", 40];
        [{run("true")}, "far from me, of another machine: no search"] call _check;
        _patient setVariable ["t_at", {reach} + 0.5]; [!({run("true")}), "near me"] call _check;
        _patient setVariable ["t_at", {reach} + 1.5]; [{run("true")}, "out of reach of a push"] call _check;
        _patient setVariable ["t_at", 40]; _patient setVariable ["t_local", true]; [!({run("true")}), "my own casualty: always"] call _check;
        _patient setVariable ["t_local", false]; [!({run("false")}), "the server: always"] call _check;
    """)
