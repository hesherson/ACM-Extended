"""v1.4.1.2: faults found by reading what no in-game mission had touched (2026-12-24), each checked by a second reader.

The mod's own code runs here in SQF-VM; units are namespaces and engine commands are plain variables.
"""
import re
from pathlib import Path

import pytest

from test_menu_death_lifecycle import adapt, execute, read

ROOT = Path(__file__).resolve().parents[3]
ADDONS = ROOT / "addons"


def source(path):
    return (ADDONS / path).read_text(encoding="utf-8")


def between(text, start, end):
    assert text.count(start) == 1, (text.count(start), start)
    return text.split(start, 1)[1].split(end, 1)[0]


def swap(code, pairs):
    for old, new in pairs:
        assert old in code, old
        code = code.replace(old, new)
    return code


# ---------------------------------------------------------------- the LifePak

def test_a_lifepak_with_no_sensor_on_anybody_can_be_connected_to_the_next_casualty():
    code = adapt(source("circulation/functions/fnc_canConnectAED.sqf").split("*/", 1)[1], "circulation")
    execute(f"""
        ACME_fnc_itemCount = {{1}}; private _old = parsingNamespace;
        ACM_circulation_fnc_hasAED = {{(_this select 0) getVariable ["on", false]}};
        private _can = {{[_medic, _patient] call {{ {code} }}}};
        [call _can, "nothing connected yet"] call _check;
        _medic setVariable ["ACM_circulation_AED_Target_Patient", _old]; _old setVariable ["on", true];
        [!(call _can), "still on the other casualty"] call _check;
        _old setVariable ["on", false];
        [call _can, "its sensors came off, his mark stayed"] call _check;
    """)


@pytest.mark.parametrize("pfh,has,theirs,ask,starts,answer", [
    (-1, "true", "true", "false", 1, "true"),
    (-1, "true", "true", "true", 0, "true"),       # only asked
    (4, "true", "true", "false", 0, "false"),      # they run here already
    (-1, "false", "true", "false", 0, "false"),    # no sensor on him
    (-1, "true", "false", "false", 0, "false"),    # his medic is with somebody else by now
])
def test_the_next_owner_goes_on_with_the_readings(pfh, has, theirs, ask, starts, answer):
    code = adapt(read("aedAdopt")).replace("(!(_medic isEqualTo objNull)", "(!(_medic isEqualTo objNull)")
    execute(f"""
        private _starts = [];
        ACM_circulation_fnc_hasAED = {{{has}}}; ACM_circulation_fnc_handleAED = {{_starts pushBack _this;}};
        _patient setVariable ["ACM_circulation_AED_PFH", {pfh}]; _patient setVariable ["ACME_aed_medic", _medic];
        _medic setVariable ["ACM_circulation_AED_Target_Patient", if ({theirs}) then {{_patient}} else {{parsingNamespace}}];
        private _said = [_patient, {ask}] call {{ {code} }};
        [_said isEqualTo {answer}, "answered " + str _said] call _check;
        [count _starts == {starts}, "started " + str _starts] call _check;
        if ({starts} > 0) then {{[((_starts select 0) select 2) isEqualTo true, "as a take-over, not a new LifePak"] call _check;}};
    """)


def watch():
    return adapt(read("aedWatch")).replace("allPlayers findIf {(getPlayerUID _x) == _operator}", "_uids findIf {_x == _operator}") \
        .replace("playSound3D [", "_sounds pushBack [").replace("getPosASL _patient", "[0,0,0]") \
        .replace("setVariable [_since, nil", 'setVariable [_since, -1')


def circulation_setter():
    """The setter of the circulation part, with its fields read from its source."""
    fields = re.findall(r'case "(\w+)": \{ _accepted = \[QGVAR\((\w+)\), _value\] call _publish; \};', source("circulation/functions/fnc_setRuntimeState.sqf"))
    assert len(fields) > 30
    return "ACM_circulation_fnc_setRuntimeState = {params [\"_unit\", \"_changes\"]; private _fields = " \
        + "[" + ",".join(f'["{a}","ACM_circulation_{b}"]' for a, b in fields) + "]; {_x params [\"_f\", \"_v\"]; private _i = _fields findIf {(_x select 0) == _f}; " \
        + "[_i >= 0, \"no such field \" + _f] call _check; _unit setVariable [(_fields select _i) select 1, _v];} forEach _changes;};"


def test_marks_whose_timer_left_with_a_medic_come_off():
    execute(f"""
        {circulation_setter()}
        private _uids = ["7"]; private _sounds = [];
        private _look = {{CBA_missionTime = _this; [_patient] call {{ {watch()} }}; }};
        private _is = {{_patient getVariable ["ACM_circulation_AED_" + (_this select 0), false]}};
        {{_patient setVariable ["ACM_circulation_AED_" + _x, true];}} forEach ["PressureCuffBusy", "TrackingCPR", "InUse", "Charged", "Analyze_Busy"];
        _patient setVariable ["ACM_circulation_AED_TrackedCPR_Time", 100]; _patient setVariable ["ACME_aed_operator", "7"];
        100 call _look; 114 call _look;
        [["PressureCuffBusy"] call _is, "a reading takes ten seconds"] call _check;
        116.5 call _look;
        [!(["PressureCuffBusy"] call _is), "nobody will end this one"] call _check;
        [["InUse"] call _is && {{["Charged"] call _is}}, "its medic is here"] call _check;
        _uids = []; 118 call _look; 121 call _look;
        [["InUse"] call _is, "he may only be changing bodies"] call _check;
        123 call _look;
        [!(["InUse"] call _is) && {{!(["Charged"] call _is)}} && {{!(["Analyze_Busy"] call _is)}}, "he left the game"] call _check;
        [count _sounds == 1, "three beeps"] call _check;
        [["TrackingCPR"] call _is, "the two minutes still run"] call _check;
        224 call _look; [["TrackingCPR"] call _is, "still"] call _check;
        226 call _look; [!(["TrackingCPR"] call _is), "over"] call _check;
    """)


def test_the_old_leash_leaves_another_medics_lifepak_alone():
    text = source("circulation/functions/fnc_handleAED.sqf")
    leash = text[text.index("// The leash of these readings only"):]
    condition = between(leash, "[{", "}, {")
    action = leash.split("}, {", 1)[1].split("}, [_patient, _medic, _inVehicle, _PFH]]", 1)[0]
    seats = [("!([_medic, _patient] call ACME_fnc_sameCabin)", "_otherSeat"), ("([_medic, _patient] call ACME_fnc_patientInteractionDistance) > GVAR(AEDDistanceLimit)", "_far")]
    condition = adapt(swap(condition, seats), "circulation")
    action = re.sub(r'\[(?:_patient, "activity"|QACEGVAR).*?;\n', "", action)
    action = adapt(action, "circulation")
    execute(f"""
        private _off = []; private _otherSeat = false; private _far = false;
        ACM_circulation_fnc_setAED = {{_off pushBack _this;}}; ACM_circulation_fnc_handOverAED = {{false}};
        private _args = [_patient, _medic, false, 3]; private _ends = {{_args call {{ {condition} }}}}; private _do = {{_args call {{ {action} }}}};
        _patient setVariable ["ACM_circulation_AED_PFH", 3];
        [!(call _ends), "near"] call _check;
        _far = true; [call _ends, "walked away"] call _check; call _do; [count _off == 4, "all four sensors off"] call _check;
        _off = []; _far = false; _patient setVariable ["ACM_circulation_AED_PFH", 8];
        [call _ends, "the readings are another medic's by now"] call _check; call _do;
        [_off isEqualTo [], "his LifePak stays on"] call _check;
        _args = [_patient, _medic, true, 8]; [!(call _ends), "connected in a vehicle"] call _check;
        _far = true; [call _ends, "both got out and walked apart"] call _check; _far = false;
        _otherSeat = true; [call _ends, "one of them got out"] call _check;
    """)


def test_the_cuff_reading_is_taken_from_the_casualty():
    text = source("circulation/functions/fnc_AED_MeasureBP.sqf")
    late = text[text.index('params ["", "_patient", "_sound"];'):]
    assert "_patient" in late[40:]
    assert 'params ["", "", "_sound"]' not in text


def test_everything_a_lifepak_leaves_on_him_goes_with_a_new_body_or_a_full_heal():
    reset = source("circulation/functions/fnc_resetVariables.sqf")
    for name in ("AED_Charged", "AED_MotionDetected_Active", "AED_TrackingCPR", "AED_TrackedCPR_Time"):
        assert f"QGVAR({name})" in reset, name
    respawn = read("registerRhythmLifecycleRuntime")
    for name in ("ACM_circulation_AED_Target_Patient", "ACM_circulation_AED_Medic_InUse", "ACME_aed_medic", "ACME_aed_operator"):
        assert f'"{name}"' in respawn, name


# ---------------------------------------------------------------- an eye shield, and what he owns while undressed

EMPTY = '[[], [], [], [], [], [], "", "", [], ["", "", "", "", "", ""]]'


def kit(name):
    code = source(f"acme_sked_ace/functions/fn_{name}.sqf") if name.startswith("gear") else read(name)
    code = re.sub(r"/\*.*?\*/", "", code, count=1, flags=re.S)
    code = code.replace("getUnitLoadout _patient", "(+_wears)").replace("vest _patient", "((_wears select 4) param [0, \"\"])")
    code = re.sub(r"_patient setUnitLoadout \[(_\w+), false\];", r"_wears = +\1;", code)
    code = re.sub(r"\[_patient, \[_back, _extended select 1\], false\] call CBA_fnc_setLoadout;", "_wears = +_back;", code)
    code = code.replace("name _patient", '"he"').replace("createHashMapFromArray", "").replace("alive _patient", "true")
    return adapt(code)


def dressed(body):
    execute(f"""
        private _wears = {EMPTY}; private _beside = []; private _pocketed = [];
        ace_common_fnc_addToInventory = {{_pocketed pushBack (_this select 1);}};
        acme_sked_fnc_gearLook = {{[]}}; acme_sked_fnc_gearLookApply = {{}}; acme_sked_fnc_traceTransport = {{}};
        acme_sked_fnc_gearDrop = {{_beside pushBack (_this select 1);}}; ACME_fnc_hpmkPose = {{}};
        ACM_ophthalmology_fnc_shieldStowNvg = {{ {adapt(re.sub(r"/[*].*?[*]/", "", source("ophthalmology/functions/fnc_shieldStowNvg.sqf"), count=1, flags=re.S), "ophthalmology")} }};
        acme_sked_fnc_gearHide = {{ {kit("gearHide")} }}; acme_sked_fnc_gearShow = {{ {kit("gearShow")} }};
        private _slot = {{(_wears select 9) select 5}};
        private _kit = [["rifle"], [], [], ["uniform", [["bandage", 1]]], ["carrier", []], [], "helmet", "", [], ["map", "", "", "", "", "nvg"]];
        private _bare = {EMPTY};
        {body}
    """)


def test_a_shield_put_on_a_litter_stays_and_his_night_vision_goes_into_a_pocket():
    dressed("""
        _wears = +_kit; [_patient, objNull] call acme_sked_fnc_gearHide;
        [_wears isEqualTo _bare, "undressed: " + str _wears] call _check;
        (_wears select 9) set [5, "ACME_EyeCover_Left"];
        [_patient] call acme_sked_fnc_gearShow;
        [(call _slot) == "ACME_EyeCover_Left", "the shield stays: " + str _wears] call _check;
        [(_wears select 0) isEqualTo ["rifle"] && {(_wears select 6) == "helmet"}, "and he is dressed"] call _check;
        [_pocketed isEqualTo ["nvg"] && {(_patient getVariable ["ACM_ophthalmology_shieldDisplacedHmd", ""]) == "nvg"}, "night vision kept"] call _check;
        [_beside isEqualTo [], "nothing laid beside him: " + str _beside] call _check;
    """)


def test_a_shield_he_already_had_stays_through_the_litter():
    dressed("""
        _wears = +_kit; (_wears select 9) set [5, "ACME_EyeCover_Right"];
        [_patient, objNull] call acme_sked_fnc_gearHide;
        [(call _slot) == "ACME_EyeCover_Right", "still on his face"] call _check;
        [(((_patient getVariable ["acme_sked_gear", []]) select 0) select 9) select 5 == "", "not kept with the kit"] call _check;
        (_wears select 9) set [5, ""];
        [_patient] call acme_sked_fnc_gearShow;
        [(call _slot) == "", "a shield taken off meanwhile does not come back"] call _check;
        [_pocketed isEqualTo [] && {_beside isEqualTo []}, "nothing else"] call _check;
    """)


def test_without_a_shield_nothing_changed():
    dressed("""
        _wears = +_kit; [_patient, objNull] call acme_sked_fnc_gearHide; [_patient] call acme_sked_fnc_gearShow;
        [_wears isEqualTo _kit, "all of it back: " + str _wears] call _check;
        [_pocketed isEqualTo [] && {_beside isEqualTo []}, "nothing else"] call _check;
    """)


def test_the_blanket_neither_takes_nor_loses_a_shield():
    code = kit("hpmkDress")
    code = re.sub(r"if !\(isClass \(configFile[^;]*;", "", code)
    code = code.replace("isClass (configFile >> \"CfgWeapons\" >> ", "([\"x\"] isEqualTo ").replace(
        '(typeOf (_patient getVariable ["acme_sked_litter", objNull])) == "ACME_SKED_Wrapped"', "false")
    for strip in ("true", "false"):
        dressed(f"""
            acme_sked_strip = {strip};
            private _dress = {{[_patient] call {{ {code} }};}};
            _wears = +_kit; (_wears select 9) set [5, "ACME_EyeCover_Left"];
            _patient setVariable ["ACM_ophthalmology_shieldDisplacedHmd", "nvg"];
            _patient setVariable ["ACME_hpmk_state", "wrapped"]; call _dress;
            [((_wears select 4) param [0, ""]) == "ACME_HPMK_Worn", "wrapped: " + str _wears] call _check;
            [(call _slot) == "ACME_EyeCover_Left", "the shield is still on in the blanket"] call _check;
            _patient setVariable ["ACME_hpmk_state", ""]; call _dress;
            [(call _slot) == "ACME_EyeCover_Left", "and out of it"] call _check;
            [((_wears select 4) param [0, ""]) == "carrier" && {{(_wears select 6) == "helmet"}}, "his own kit: " + str _wears] call _check;
            [_beside isEqualTo [], "nothing beside him"] call _check;
        """)


# ---------------------------------------------------------------- Zeus

def test_zeus_asks_the_casualtys_own_machine():
    arrest = source("zeus/functions/fnc_inflictCardiacArrest.sqf")
    stops = arrest[arrest.index("case 1:"):]
    assert "setVariable" not in stops and "FatalVitals" not in stops
    assert stops.count("call ACME_fnc_arrestLocal;") == 4
    assert "call ACME_fnc_ownerDispatch;" in read("arrestLocal")
    chest = source("zeus/functions/fnc_inflictChestInjury.sqf")
    assert "[QEGVAR(breathing,handlePneumothorax), [_patient], _patient] call CBA_fnc_targetEvent;" in chest
    assert "[QGVAR(handlePneumothorax), LINKFUNC(handlePneumothorax)] call CBA_fnc_addEventHandler;" in source("breathing/XEH_postInit.sqf")


# ---------------------------------------------------------------- systems switched off while they were working

def test_a_cold_casualty_clots_normally_once_the_cold_is_switched_off():
    code = adapt(read("coagulationBase"))
    execute(f"""
        ACME_hypo_coagStartTemp = 35; ACME_hypo_coagFullTemp = 32; ACME_hypo_coagMaxMult = 1.6;
        _patient setVariable ["ACME_hypo_temp", 30]; _patient setVariable ["ACME_circ_State", createHashMap];
        private _cold = {{([_patient, 1.2, 0] call {{ {code} }}) select 2}};
        ACME_sys_hypothermia = true; [(call _cold) > 1.5, "cold blood does not clot: " + str (call _cold)] call _check;
        ACME_sys_hypothermia = false; [(call _cold) == 1, "switched off: " + str (call _cold)] call _check;
    """)


def test_the_other_places_ask_the_switch_too():
    circ = read("circHandle")
    assert 'private _temp = if (missionNamespace getVariable ["ACME_sys_hypothermia", true])' in circ
    assert circ.count('missionNamespace getVariable ["ACME_sys_tbi", true]') >= 3
    assert 'if (_coolDrop > 0 && {missionNamespace getVariable ["ACME_sys_hypothermia", true]}) then {' in source("circulation/functions/fnc_getBloodVolumeChange.sqf")
    assert 'if (_map < _hypoFloor && {missionNamespace getVariable ["ACME_sys_permHypo", true]}) then {' in read("tbiHandle")
    lido = read("lidoToxTick")
    assert lido.count('missionNamespace getVariable ["ACME_sys_tbi", true]') == 2
    bleed = read("junctionalStartBleed")
    assert '|| {!(missionNamespace getVariable ["ACME_sys_junc", true])}) exitWith {' in bleed


@pytest.mark.parametrize("on", ["true", "false"])
def test_junctional_wounds_bleed_on_only_while_switched_on(on):
    code = adapt(read("junctionalResume"))
    execute(f"""
        private _started = 0; private _unit = _patient; ACME_sys_junc = {on};
        ACME_fnc_clinicalEpoch = {{0}}; ACME_fnc_junctionalStartBleed = {{_started = _started + 1;}};
        _unit setVariable ["ACME_Junc_leftleg", "open"];
        [_unit] call {{ {code.replace("alive _unit", "true").replace("local _unit", "true")} }};
        [_started == (if ({on}) then {{1}} else {{0}}), "started " + str _started] call _check;
    """)


def test_the_brain_lets_go_of_the_vitals():
    code = adapt(re.sub(r"/\*.*?\*/", "", read("tbiReleaseVitals"), count=1, flags=re.S)).replace("isNil {_patient getVariable", "isNil {_patient getVariable")
    execute(f"""
        private _set = []; ACME_fnc_setVarNet = {{_set pushBack [_this select 1, _this param [2, "gone"]];}};
        _patient setVariable ["ACME_cs_active", true]; _patient setVariable ["ACME_tbi_savedRRTarget", 12];
        private _state = createHashMap;
        [_patient, _state] call {{ {code} }};
        private _names = _set apply {{_x select 0}};
        {{[_x in _names, _x] call _check;}} forEach ["ACME_hrTarget_tbi", "ACME_rrDrive_tbi", "ACME_tbi_bpDiaOffset", "ACME_tbi_bpSysOffset",
            "ACME_tbi_pulsePressureTarget", "ACME_tbi_resistAdd", "ACME_cs_active"];
        [(_set select 0) isEqualTo ["ACME_hrTarget_tbi", -1], "no target"] call _check;
    """)
    handle = read("tbiHandle")
    off = handle[handle.index("[_patient, _state, _dt] call ACME_fnc_tbiApplyVitals;"):]
    assert re.match(r'.*?\} else \{.*?"patternEngaged", false.*?"patternBlend", 0.*?call ACME_fnc_tbiReleaseVitals;\s*\};', off, re.S)
    assert "[_patient, _state] call ACME_fnc_tbiReleaseVitals;" in read("tbiApplyVitals")


# ---------------------------------------------------------------- herniation that comes back during recovery

@pytest.mark.parametrize("stage,after,pupils,motor", [(0, 1, 2, 5), (0.4, 1, 2, 5), (1, 2, 3, 3), (1.7, 2, 3, 3), (2.3, 3, 3, 1), (2, 3, 3, 1)])
def test_each_stage_shows_also_when_he_was_getting_better(stage, after, pupils, motor):
    text = read("tbiHandle")
    code = "_clock = _clock - _dt;" + between(text, "            _clock = _clock - _dt;", "    } else {\n        // with ICP controlled")
    code = code.rstrip()[:-2].rstrip()   # the close of "if (!_evacuated)"
    execute(f"""
        private _stage = {stage}; private _clock = 0.5; private _dt = 1; private _pupils = 1; private _state = createHashMap;
        {code}
        [_stage == {after} && {{_pupils == {pupils}}} && {{(_state get "gcsMotor") == {motor}}}, str [_stage, _pupils, _state get "gcsMotor"]] call _check;
        [_clock > 100, "a new clock"] call _check;
    """)


def test_the_depth_of_stage_one_counts_while_a_clock_runs():
    assert "if ((floor _stage) == 1 && {_clock >= 0} && {!_evacuated}) then {" in read("tbiHandle")


# ---------------------------------------------------------------- critical vitals, and who owns him

@pytest.mark.parametrize("state,pfh,arrest,starts,flag", [
    ("true", -1, "false", 1, "true"), ("true", -1, "true", 0, "false"), ("true", 4, "false", 0, "true"), ("false", -1, "false", 0, "false"),
])
def test_a_countdown_that_stayed_with_the_old_owner_goes_on_here(state, pfh, arrest, starts, flag):
    code = 'if (_patient getVariable ["ACM_core_CriticalVitals_State", false]' + between(
        read("ownerRegister"), 'if (_patient getVariable ["ACM_core_CriticalVitals_State", false]', "// Rebuild newly integrated")
    begin = adapt(between((ROOT / "addons/core/functions/fnc_handleCriticalVitals.sqf").read_text(encoding="utf-8"), 'params ["_patient", ["_takeOver", false]];', "if ((_patient getVariable [QEGVAR(circulation,CardiacArrest_TargetRhythm)"), "core") \
        .replace("IN_CRDC_ARRST(_patient)", '(_patient getVariable ["ace_medical_inCardiacArrest", false])').replace(", false, true];};", ", false];};")
    begin = 'params ["_patient", ["_takeOver", false]];' + begin
    execute(f"""
        private _starts = 0; ACM_core_fnc_handleCriticalVitals = {{ {begin} _starts = _starts + 1; _patient setVariable ["ACM_core_CriticalVitals_State", true];}};
        _patient setVariable ["ACM_core_CriticalVitals_State", {state}]; _patient setVariable ["ACM_core_CriticalVitals_PFH", {pfh}];
        _patient setVariable ["ace_medical_inCardiacArrest", {arrest}];
        private _later = []; CBA_fnc_waitAndExecute = {{_later pushBack _this;}};
        {adapt(code).replace("isNull _patient", "false")}
        [_starts == 0 && {{(_patient getVariable "ACM_core_CriticalVitals_State") isEqualTo {state}}}, "not before the old owner's last numbers are here"] call _check;
        {{ [(_x select 2) > 1, "after his first own count"] call _check; (_x select 1) call (_x select 0); }} forEach _later;
        [_starts == {starts} && {{(_patient getVariable "ACM_core_CriticalVitals_State") isEqualTo {flag}}}, "started " + str _starts] call _check;
    """)
    assert '"ACM_core_CriticalVitals_PFH"]' in read("ownerInit")
    assert '["ACM_core_CriticalVitals_PFH"] call _missing' in read("ownerRegisterNeedsRecovery")


# ---------------------------------------------------------------- a cooler whose medic dropped out

@pytest.mark.parametrize("packing,his,finishes,wanted", [
    ("true", "true", "false", '["placed", "cancel"]'),   # nothing in his hands yet
    ("true", "true", "true", '["placed"]'),               # he had it already
    ("true", "false", "false", "[]"),                     # somebody else's pickup
    ("false", "true", "false", "[]"),
])
def test_a_cooler_pickup_ends_with_the_connection(packing, his, finishes, wanted):
    code = between(read("inventoryLedgerInit"), '["HandleDisconnect", {\n', "\n    }];")
    code = code.replace("!isNull _box", "true").replace("!isNull _unit", "true").replace(
        "values (missionNamespace getVariable [\"ACME_coolerPackingBoxes\", createHashMap])", "[_box]")
    execute(f"""
        private _box = _patient; private _asked = []; private _unit = _medic;
        _box setVariable ["ACME_coolerPacking", {packing}]; _box setVariable ["ACME_boxCoolerToken", 5];
        _box setVariable ["ACME_coolerPackOwner", if ({his}) then {{_medic}} else {{parsingNamespace}}];
        ACME_inventoryToken_5 = ["cooler", "sid", [], _medic, "request", "packing", 1, [], "class"];
        ACME_fnc_coolerBoxBroker = {{
            _asked pushBack (_this select 0);
            [(_this select [1, 4]) isEqualTo [_medic, "sid", _box, "request"], "asks for his own pickup"] call _check;
            if ({finishes}) then {{_box setVariable ["ACME_coolerPacking", false];}};
        }};
        private _said = [_medic] call {{ {code} }};
        [_said isEqualTo false, "his body is not kept"] call _check;
        [_asked isEqualTo {wanted}, "asked " + str _asked] call _check;
    """)


# ---------------------------------------------------------------- a save loaded by a freshly started Arma

def test_clocks_of_the_old_arma_are_due_at_once():
    text = read("registerSavedClocks")
    code = between(text, '["Loaded", {\n', "\n}];").replace("!isNull _cylinder", "!(_cylinder isEqualTo objNull)") \
        .replace('entities "ACME_WheeledLitterCarrier"', "[_cart]").replace('setVariable ["acme_cartSound", nil]', 'setVariable ["acme_cartSound", []]') \
        .replace('values (missionNamespace getVariable ["ACME_bvmVisuals", createHashMap])', "_masks") \
        .replace('values (missionNamespace getVariable ["ACME_nrbVisuals", createHashMap])', "_nrbs") \
        .replace("_unit setVariable [_x, nil];", "_unit setVariable [_x, -1];").replace("(allUnits + allDeadMen)", "[_medic]")
    execute(f"""
        ACME_eqCableScanAt = 7200; ACME_bvmVisScanAt = 7200; private _cart = _medic; _cart setVariable ["acme_cartSound", [1]];
        private _masks = [[0, 0, 0, _patient, 0, 0, 0, 0, 0, 7200, 1, 0, 0, 7200], [0, 0, 0, objNull, 0, 0, 0, 0, 0, 0, 1, 0]];
        private _nrbs = [[0, 0, 0, 0, 0, 0, 0, 7200], [0, 0, 0, 0, 0, 0, 0, 0]];
        _patient setVariable ["ACME_o2CheckAt", 7200];
        _medic setVariable ["acme_drag_ontoAt", 7200]; _medic setVariable ["ACME_hpmk_poseAt", 7200];
        {code}
        [(_medic getVariable "acme_drag_ontoAt") == -1 && {{(_medic getVariable "ACME_hpmk_poseAt") == -1}}, "clocks on people"] call _check;
        [ACME_eqCableScanAt == 0 && {{ACME_bvmVisScanAt == 0}} && {{ACME_coolerAutoStoreSuppressUntil == 0}}, "scans"] call _check;
        [((_masks select 0) select 9) == 0.01 && {{((_masks select 0) select 13) == 0}}, "a mask that was about to show"] call _check;
        [((_masks select 1) select 9) == 0 && {{count (_masks select 1) == 12}}, "one that already did"] call _check;
        [((_nrbs select 0) select 7) == 0.01 && {{((_nrbs select 1) select 7) == 0}}, "non-rebreather masks"] call _check;
        [(_patient getVariable "ACME_o2CheckAt") == 0 && {{(_cart getVariable "acme_cartSound") isEqualTo []}}, "tank and carrier"] call _check;
    """)
    # every clock named here is one that is really compared with diag_tickTime
    used = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in ADDONS.rglob("*.sqf") if p.name != "fn_registerSavedClocks.sqf")
    for name in re.findall(r'"(\w+)"', text.split("forEach [", 1)[1].split("];", 1)[0]):
        assert re.search(r"diag_tickTime\s*(?:>=|>|<)\s*\(missionNamespace getVariable \[\"" + name, used), name
    assert "call ACME_fnc_registerSavedClocks;" in read("postInit")


# ---------------------------------------------------------------- what the others see

def wake():
    code = between(read("registerPoseFreeRuntime"), 'ACME_wakeShowEH = ["ACME_wakeShow", {', "}] call CBA_fnc_addEventHandler;")
    return swap(code, [
        ('params [["_unit", objNull, [objNull]], ["_move", "", [""]], ["_serial", -1, [0]]];', 'params ["_unit", "_move", "_serial"];'),
        ("isNull _unit", "false"), ("local _unit", "_local"), ("alive _unit", "true"), ("isNull objectParent _unit", "true"), ("isNull attachedTo _unit", "true"),
        ('isNull (_unit getVariable ["acme_sked_litter", objNull])', "true"), ("toLowerANSI", "toLower"), ("animationState _unit", "_shows"),
        ("_unit switchMove [_move, 0, 0.25, false]", "_did pushBack _move")])


@pytest.mark.parametrize("shows,local,out,serial,wanted", [
    ("ACM_LyingState", "false", "false", 3, 1),
    ("ace_medical_engine_uncon_anim_2", "false", "false", 3, 1),
    ("AmovPpneMstpSnonWnonDnon", "false", "false", 3, 0),    # up already
    ("ACM_LyingState", "true", "false", 3, 0),               # his own machine plays it by itself
    ("ACM_LyingState", "false", "true", 3, 0),               # out again
    ("ACM_LyingState", "false", "false", 4, 0),              # an old message
])
def test_the_others_see_him_come_round(shows, local, out, serial, wanted):
    execute(f"""
        private _unit = missionNamespace; private _did = []; private _shows = "{shows}"; private _local = {local};
        _unit setVariable ["ACE_isUnconscious", {out}]; _unit setVariable ["ACME_wakeVisualSerial", {serial}]; _unit setVariable ["ACME_hpmk_state", ""];
        [_unit, "ACME_WakeHeadC", 3] call {{ {wake()} }};
        [count _did == {wanted}, str _did] call _check;
        [_unit, "AmovPercMstpSnonWnonDnon", 3] call {{ {wake()} }};
        [count _did == {wanted}, "only waking moves"] call _check;
    """)
    tick = read("wakeAnimationTick")
    assert tick.index("_patient switchMove [_move,0,0.25,false];") < tick.index('["ACME_wakeShow",[_patient,_move,_serial]] call CBA_fnc_remoteEvent;')


def test_no_pose_names_another_move_for_the_others():
    """Two of the game's old bandaging moves name medic0_old as their equal: every other machine showed that one instead."""
    config = source("acm_extended/config.cpp")
    for name in ("ACME_ResponseCheckWork", "ACME_AirwayCheckWork"):
        body = between(config, f"class {name}: ", "\n        };")
        assert 'equivalentTo = "";' in body and "variantsPlayer[] = {};" in body and "variantsAI[] = {};" in body, name
    for match in re.finditer(r"class (ACME_\w+): AinvPknlMstpSnonWrflDr_\w+ \{(.*?)\n        \};", config, re.S):
        assert "equivalentTo" in match[2], match[1]
