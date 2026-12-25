"""v1.4.1.2: the second reading of what no in-game mission had touched (devices, procedures, Zeus and gas), 2026-12-24.

The mod's own code runs here in SQF-VM; units are namespaces and engine commands are plain variables.
"""
import re
from pathlib import Path

import pytest

from test_second_search_20261224 import between, source, swap
from test_menu_death_lifecycle import adapt, execute, read

ROOT = Path(__file__).resolve().parents[3]
ADDONS = ROOT / "addons"


# ---------------------------------------------------------------- devices

@pytest.mark.parametrize("server,sender,owner,runs", [
    ("false", 7, 0, "true"),     # a player's own machine: owner is 0 there
    ("true", 7, 7, "true"),
    ("true", 9, 7, "false"),     # the server can tell: somebody else sent it
])
def test_a_player_can_be_shocked_and_paced(server, sender, owner, runs):
    for path, check in (("fn_tempusLsShock.sqf", r"if \(isServer && \{isRemoteExecuted\}.*?\{\};"), ("fn_tempusLsPace.sqf", r"if \(isRemoteExecuted && \{isNull _actor.*?\{\};")):
        line = re.search(check, source("acme_tempusls/functions/" + path))[0]
        line = swap(line, [("isServer", server), ("isRemoteExecuted", "true"), ("remoteExecutedOwner", str(sender))])
        line = re.sub(r"owner _(medic|actor)", str(owner), line).replace("isNull _actor", "false")
        execute(f"private _ran = [] call {{ {line} true }}; if (isNil '_ran') then {{_ran = false}}; [_ran isEqualTo {runs}, 'ran ' + str _ran] call _check;")


def test_no_other_sender_check_asks_owner_on_a_client():
    """`owner` is 0 on a client. Whoever compares it with the sender runs on the server, or says so itself."""
    calls = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in ADDONS.rglob("*.sqf"))
    for path in ADDONS.rglob("fn_*.sqf"):
        text = path.read_text(encoding="utf-8", errors="replace")
        if not re.search(r"remoteExecutedOwner\s*!=\s*owner|owner _\w+ != remoteExecutedOwner", text) or "isServer" in text:
            continue
        name = path.stem[3:]
        targets = re.findall(rf'remoteExec(?:Call)?\s*\["ACME_fnc_{name}",\s*([^\]]+)\]', calls)
        assert all(t.strip() == "2" for t in targets), (path.name, targets)


def test_pacing_goes_on_with_the_next_owner():
    feed = source("acme_tempusls/functions/fn_tempusLsFeed.sqf")
    code = between(feed, "from here it would still count as sent by another machine)\n[{", "}, [_o, _u]] call CBA_fnc_execNextFrame;")
    code = adapt(code).replace("local _u", "_isLocal")
    execute(f"""
        private _paced = []; private _isLocal = true; private _u = _patient; private _o = _medic;
        ACME_fnc_tempusLsPace = {{_paced pushBack _this;}};
        _o setVariable ["acme_tempusls_pat", _u];
        private _go = {{[_o, _u] call {{ {code} }}}};
        call _go; [_paced isEqualTo [], "not paced"] call _check;
        _o setVariable ["acme_tempusls_pace", [true, 80, 90, false]]; call _go;
        [count _paced == 1 && {{((_paced select 0) select [2, 4]) isEqualTo [true, 80, 90, false]}} && {{((_paced select 0) param [6, false])}}, "same settings: " + str count _paced] call _check;
        _isLocal = false; call _go; [count _paced == 1, "not on the old machine"] call _check;
        _isLocal = true; _o setVariable ["acme_tempusls_pat", objNull]; call _go; [count _paced == 1, "not after the pads came off"] call _check;
    """)
    pace = source("acme_tempusls/functions/fn_tempusLsPace.sqf")
    assert 'else {_u setVariable ["acme_tempusls_paceSet", []];};' in pace


@pytest.mark.parametrize("connected,on_him,taken_off,charge,offered", [
    ("true", "true", "false", 50, "true"), ("true", "true", "false", 95, "false"),
    ("false", "true", "false", 0, "true"),      # empty: it has stopped, and that is when he needs one
    ("false", "false", "false", 0, "false"), ("false", "true", "true", 0, "false"),
])
def test_a_fresh_battery_is_offered_when_the_old_one_is_empty(connected, on_him, taken_off, charge, offered):
    execute(f"""
        _patient setVariable ["ACME_vent_connected", {connected}]; _patient setVariable ["ACME_vent_onPatient", {on_him}];
        _patient setVariable ["ACME_vent_recovering", {taken_off}]; _patient setVariable ["ACME_vent_battery", {charge}];
        private _said = [_patient] call {{ {adapt(read("canSwapVentBattery"))} }};
        [_said isEqualTo {offered}, "offered " + str _said] call _check;
    """)


def test_a_battery_is_used_up_and_the_old_one_comes_out():
    config = source("acm_extended/config.cpp")
    action = between(config, "class ACME_SwapVentBattery: CheckPulse {", "\n    };")
    assert "consumeItem = 1;" in action
    assert "itemConsumed" not in config, "nobody reads that name"
    code = adapt(read("swapVentBattery")).replace('playSound "ACME_VentClick";', "").replace("if (local _patient)", "if (true)")
    charge = adapt(read("ventBatteryCharge")).replace("!finite _value", "false")
    execute(f"""
        private _back = []; ace_common_fnc_addToInventory = {{_back pushBack (_this select 1);}}; ACME_fnc_ventBatteryCharge = {{ {charge} }};
        _patient setVariable ["ACME_vent_battery", 12.7];
        [_medic, _patient] call {{ {code} }};
        [(_patient getVariable "ACME_vent_battery") == 100, "full"] call _check;
        [_back isEqualTo ["ACME_VentBattery_12"], "the old one: " + str _back] call _check;
    """)


def test_both_open_monitors_show_the_devices_own_sync():
    text = read("syncFlagsTick")
    code = "private _device =" + between(text, "private _device =", "\n\nprivate _fnc_hideAll")
    code = code.replace("uiNamespace", "_screen").replace("_display", "_dlg")
    execute(f"""
        private _screen = _medic; private _dlg = missionNamespace; private _tgt = _patient;
        _dlg setVariable ["ACME_sync_seen", false]; _screen setVariable ["ACME_sync_localArmed", false]; _tgt setVariable ["ACME_sync_armed", false];
        private _shows = {{ {adapt(code)} _armed }};
        [!(call _shows), "off"] call _check;
        _tgt setVariable ["ACME_sync_armed", true]; [call _shows, "the other medic armed it"] call _check;
        _screen setVariable ["ACME_sync_localArmed", false]; [!(call _shows), "his own press shows at once"] call _check;
        _tgt setVariable ["ACME_sync_armed", false]; [!(call _shows), "and stays"] call _check;
        _screen setVariable ["ACME_sync_localArmed", true]; [call _shows, "armed here"] call _check;
        _tgt setVariable ["ACME_sync_armed", true]; [call _shows, "the device follows"] call _check;
        _tgt setVariable ["ACME_sync_armed", false]; [!(call _shows), "the other medic disarmed it"] call _check;
    """)
    setup = read("aedSyncSetup")
    assert setup.index('_display setVariable ["ACME_sync_seen", _initialArmed];') > setup.index("private _initialArmed")


def test_the_finger_probe_reads_on_after_his_machine_left():
    text = read("ownerRegister")
    code = text[text.index('if ((_patient getVariable ["ACM_breathing_PulseOximeter_Placement"'):]
    code = code[:code.index("};") + 2]
    execute(f"""
        private _reads = 0; ACM_breathing_fnc_handlePulseOximeter = {{_reads = _reads + 1;}};
        {adapt(code)} [_reads == 0, "no probe"] call _check;
        _patient setVariable ["ACM_breathing_PulseOximeter_Placement", [false, true]]; {adapt(code)} [_reads == 1, "goes on"] call _check;
    """)
    assert text.index("ACM_breathing_fnc_handlePulseOximeter") < text.index("if (!alive _patient) exitWith {"), "a dead man's probe reads nothing, it does not freeze"
    assert '["ACM_breathing_PulseOximeter_PFH"] call _missing' in read("ownerRegisterNeedsRecovery")
    probe = source("breathing/functions/fnc_handlePulseOximeter.sqf")
    assert "if (!local _patient) exitWith {" in probe[:probe.index("_pulseOxStatusArray")]


@pytest.mark.parametrize("minutes,restock,says", [
    (1440, "true", "every 24 h 0 min"), (-1, "true", "every 6 h 30 min"), (0, "true", "No restock"), (90, "false", "No restock"), (90, "true", "every 1 h 30 min"),
])
def test_the_blood_fridge_names_the_interval_it_uses(minutes, restock, says):
    text = read("bloodFridgeContentsFill")
    code = "private _mins =" + between(text, "private _mins =", "private _sub =") + 'private _foot = "";\nif (_restock' + between(text, "if (_restock", "(_dlg displayCtrl 87623)")
    execute(f"""
        ACME_bf_regenHours = 6; ACME_bf_regenMinutes = 30; private _fridge = _patient; private _restock = {restock};
        _fridge setVariable ["ACME_bf_regenMins", {minutes}];
        {adapt(code)}
        [(_foot find "{says}") >= 0, _foot] call _check;
    """)


@pytest.mark.parametrize("have,left", [(1, "[2]"), (2, "[1, 2]"), (3, "[0, 1, 2]")])
def test_one_capnograph_reads_one_casualty(have, left):
    code = between(read("emmaAttachIGel"), "private _uid = getPlayerUID _medic;\n", "// move the device off the medic BVM route")
    code = code.replace("allUnits", "_units").replace("[_fitted, [], {_x getVariable [\"ACME_emma_igelAttachedTime\", 0]}, \"ASCEND\"] call BIS_fnc_sortBy", "_fitted")
    execute(f"""
        private _uid = "7"; private _a = missionNamespace; private _b = parsingNamespace; private _units = [_a, _b, _patient];
        {{_x setVariable ["ACME_emma_igelAttached", true]; _x setVariable ["ACME_emma_igelAttachedByUID", "7"]; _x setVariable ["ACME_emma_igelAttachedTime", _forEachIndex];}} forEach [_a, _b];
        ACME_fnc_treatmentSupplyCount = {{{have}}}; ACME_fnc_emmaIGelStateCommit = {{(_this select 0) setVariable ["ACME_emma_igelAttached", _this select 1];}};
        {adapt(code)}
        _patient setVariable ["ACME_emma_igelAttached", true];
        private _on = [0, 1, 2] select {{(_units select _x) getVariable ["ACME_emma_igelAttached", false]}};
        [_on isEqualTo {left}, "still reading: " + str _on] call _check;
    """)


# ---------------------------------------------------------------- procedures

@pytest.mark.parametrize("passed,cuff,ejecting,inserted,back", [
    ("true", "false", "false", "false", 1),    # through the cords, cuff still flat
    ("true", "true", "true", "false", 1),      # on its way out when the window closed
    ("true", "true", "false", "false", 0),     # cuffed: the owner is about to say it is in
    ("true", "true", "false", "true", 0), ("true", "false", "false", "true", 0), ("false", "false", "false", "false", 0),
])
def test_a_tube_without_its_cuff_up_goes_back_to_the_medic(passed, cuff, ejecting, inserted, back):
    text = read("laryngoClose")
    code = "if (!_suctionRebuild && {uiNamespace getVariable [\"ACME_laryngo_tubePassed\"" + between(text, 'if (!_suctionRebuild && {uiNamespace getVariable ["ACME_laryngo_tubePassed"', "\n    };\n") + "\n    };"
    execute(f"""
        private _suctionRebuild = false; private _pat = _patient; private _back = 0;
        CBA_fnc_targetEvent = {{if ((_this select 0) == "ACME_ettReturnTube") then {{_back = _back + 1;}};}};
        uiNamespace setVariable ["ACME_laryngo_tubePassed", {passed}]; uiNamespace setVariable ["ACME_laryngo_cuffDone", {cuff}];
        uiNamespace setVariable ["ACME_laryngo_ejecting", {ejecting}]; uiNamespace setVariable ["ACME_laryngo_medic", _medic];
        _pat setVariable ["ACME_ETT_Inserted", {inserted}];
        {adapt(code)}
        [_back == {back}, "tubes back " + str _back] call _check;
    """)
    assert text.index("ACME_ettReturnTube") < text.index('uiNamespace setVariable ["ACME_laryngo_cuffDone", false]') < text.index('uiNamespace setVariable ["ACME_laryngo_tubePassed", false]')


@pytest.mark.parametrize("kind,item", [("OPA", "ACME_OPA"), ("NPA", "ACME_NPA"), ("SGA", "ACME_IGel")])
def test_an_adjunct_refused_in_a_seizure_goes_back(kind, item):
    """An AI medic gets it back only where the server makes AI medics use up items."""
    text = source("airway/functions/fnc_insertAirwayItem.sqf")
    code = swap(text[text.index("params ["):text.index("private _item = LLSTRING(OPA);")], [("_medic == ACE_player", "false")])
    execute(f"""
        private _back = []; ace_common_fnc_addToInventory = {{_back pushBack (_this select 1);}};
        private _isPlayer = true; ace_common_fnc_isPlayer = {{_isPlayer}}; ace_medical_ai_requireItems = 0;
        _patient setVariable ["ACME_lido_seizureState", "active"];
        private _go = {{[_medic, _patient, "{kind}"] call {{ {adapt(code, "airway")} _back pushBack "went on"; }}}};
        call _go; [_back isEqualTo ["{item}"], str _back] call _check;
        _isPlayer = false; _back = []; call _go; [_back isEqualTo [], "an AI medic who used none"] call _check;
        ace_medical_ai_requireItems = 1; call _go; [_back isEqualTo ["{item}"], "an AI medic who used one"] call _check;
    """)


@pytest.mark.parametrize("sutures,back", [(1, 0), (2, 1)])
def test_one_suture_closes_one_wound(sutures, back):
    """Two wounds: with one suture the bar ends after the first and nothing comes back; with a spare the medic breaks off and has it."""
    progress = source("damage/functions/fnc_surgicalKitProgress.sqf")
    code = progress[progress.index("params ["):]
    code = swap(code, [("GET_BANDAGED_WOUNDS(_patient)", "_wounds"), ("GET_WRAPPED_WOUNDS(_patient)", "_wounds"), ("GET_CLOTTED_WOUNDS(_patient)", "_wounds"),
                       ("FUNC(getStitchTime)", "{[5, 10] select (count _this < 5)}"), ("FUNC(stitchWound)", "{(_wounds get 'body') deleteAt 0; true}")])
    code = re.sub(r"ERROR_1\([^;]*;", "", code)
    cancel = source("damage/functions/fnc_surgicalKitCancel.sqf")
    execute(f"""
        private _wounds = createHashMapFromArray [["body", [1, 2]]]; private _pocket = {sutures} - 1;
        ace_medical_treatment_consumeSurgicalKit = 0;
        ace_medical_treatment_fnc_useItem = {{if (_pocket > 0) then {{_pocket = _pocket - 1; [_medic]}} else {{[objNull]}}}};
        private _went = [[_medic, _patient, "body"], 5, 10, 0, true] call {{ {adapt(code, "damage")} }};
        [_went isEqualTo ({sutures} > 1), "goes on " + str _went] call _check;
        private _back = 0; ace_common_fnc_addToInventory = {{_back = _back + 1;}};
        private _end = {{[_medic, _patient, true] call {{ {adapt(cancel[cancel.index("params ["):], "damage")} }}}};
        call _end; [_back == {back}, "sutures back " + str _back] call _check;
        if ({back} == 0) then {{call _end; [_back == 1, "the next time counts for itself"] call _check;}};
    """)
    actions = source("core/ACE_Medical_Treatment_Actions.hpp")
    kit = between(actions, "class SurgicalKit: FieldDressing {", "};")
    assert "callbackProgress = QUOTE([ARR_4(_args,_elapsedTime,_totalTime,0)] call EFUNC(damage,surgicalKitProgress));" in kit


def cric():
    return source("airway/functions/fnc_establishSurgicalAirway.sqf")


@pytest.mark.parametrize("failed,cuts,done,wounds,kit", [
    ("true", 2, "false", 2, 0), ("false", 1, "false", 1, 0), ("false", 0, "false", 0, 1), ("false", 1, "true", 0, 0),
])
def test_a_cric_that_ends_early_leaves_wounds_that_can_be_treated(failed, cuts, done, wounds, kit):
    text = cric()
    code = "private _incisionCount =" + between(text, "private _incisionCount =", "        [_patient, LLSTRING(SurgicalAirway)] call") + "};"
    code = re.sub(r'\[_patient, "activity".*?addToLog\);', "", code)
    code = re.sub(r"\[LLSTRING\(\w+\), 1\.5, _medic\] call ACEFUNC\(common,displayTextStructured\);", "", code)
    code = adapt(code, "airway").replace("QACEGVAR(medical,woundReceived)", '"ace_medical_woundReceived"')
    execute(f"""
        private _events = []; private _kits = 0;
        CBA_fnc_targetEvent = {{_events pushBack _this;}}; ace_common_fnc_addToInventory = {{_kits = _kits + 1;}};
        ACM_airway_SurgicalAirway_Failed = {failed};
        {{_patient setVariable ["ACM_airway_SurgicalAirway_" + (_x select 0), _x select 1];}} forEach [["IncisionCount", {cuts}], ["IncisionSeverity", 0.6], ["State", {done}], ["Incision", true]];
        [] call {{ {code} }};
        [count _events == {wounds} && {{_kits == {kit}}}, str [count _events, _kits]] call _check;
        {{
            [(_x select 0) == "ace_medical_woundReceived" && {{((_x select 1) select 1) isEqualTo [[0.11, "Head", 0.11]]}} && {{((_x select 1) select 3) == "incision"}} && {{(_x select 2) isEqualTo _patient}}, "on his own machine, a small cut"] call _check;
        }} forEach _events;
        private _bleeds = (_patient getVariable "ACM_airway_SurgicalAirway_IncisionCount") * (_patient getVariable "ACM_airway_SurgicalAirway_IncisionSeverity");
        [(_bleeds > 0) isEqualTo {done}, "the procedure's own bleeding: " + str _bleeds] call _check;
    """)
    wound = between(source("damage/ACE_Medical_Injuries.hpp"), "class incision {", "class Cut {")
    assert "thresholds[] = {{0.1, 1}, {0.1, 0}};" in wound and "selectionSpecific = 1;" in wound


def test_a_cut_neck_is_no_blow_to_the_head():
    line = next(l for l in source("core/overrides/fnc_woundsHandlerBase.sqf").splitlines() if "call ACME_fnc_injuryEvent;" in l)
    for kind, delta in (("bullet", 0.5), ("incision", 0)):
        execute(f"""
            private _unit = _patient; private _acmeNewWounds = 0; private _bodyPartDamage = [0.7]; private _acmeHeadBefore = 0.2; private _typeOfDamage = "{kind}"; private _got = -1;
            ACME_fnc_injuryEvent = {{_got = _this select 2;}};
            {line}
            [abs (_got - {delta}) < 0.001, "head damage of the blow " + str _got] call _check;
        """)


@pytest.mark.parametrize("strapped,moved,loose", [("false", "carried", "true"), ("false", "dragged", "true"), ("false", "", "false"), ("true", "carried", "false")])
def test_a_cric_tube_without_its_strap_works_loose_when_he_is_moved(strapped, moved, loose):
    assert "FUNC(surgicalAirwayStrapWatch)" in cric()
    text = source("airway/functions/fnc_surgicalAirwayStrapWatch.sqf")
    code = adapt(text[text.index("if (_patient getVariable [QGVAR(SurgicalAirway_Strap_PFH)"):], "airway").replace("random 1", "0.1")
    execute(f"""
        ace_common_fnc_isBeingCarried = {{"{moved}" == "carried"}}; ace_common_fnc_isBeingDragged = {{"{moved}" == "dragged"}};
        {{_patient setVariable ["ACM_airway_SurgicalAirway_" + (_x select 0), _x select 1];}} forEach [["StrapSecure", {strapped}], ["State", true], ["Incision", true], ["TubeUnSecure", false], ["Strap_PFH", -1]];
        {code}
        {{if (_x select 2) then {{[_x select 1, _forEachIndex] call (_x select 0)}}}} forEach _handlers;
        [(_patient getVariable "ACM_airway_SurgicalAirway_TubeUnSecure") isEqualTo {loose}, "loose"] call _check;
        _patient setVariable ["ACM_airway_SurgicalAirway_StrapSecure", true];
        {{if (_x select 2) then {{[_x select 1, _forEachIndex] call (_x select 0)}}}} forEach _handlers;
        [({{_x select 2}} count _handlers) == 0, "strapped: nothing runs on"] call _check;
    """)
    assert "GUI_SurgicalAirway_TubeLoose" in source("gui/overrides/fnc_updateInjuryList.sqf")
    assert "STR_ACM_Airway_GUI_SurgicalAirway_TubeLoose" in source("airway/stringtable.xml")


@pytest.mark.parametrize("case,before,after", [
    ("junctionalPackDone", "open", "packed"), ("junctionalPackDone", "xstat", "xstat"), ("junctionalPackDone", "", ""),
    ("junctionalWrapDone", "packed", "wrapped"), ("junctionalWrapDone", "xstat", "xstat"), ("junctionalWrapDone", "", ""),
])
def test_a_finished_pack_does_not_undo_what_came_meanwhile(case, before, after):
    code = between(read("ownerDispatch"), f'case "{case}": {{', "\n    };")
    execute(f"""
        private _args = [_medic, "leftLeg"]; ace_common_fnc_isAwake = {{false}};
        _patient setVariable ["ACME_Junc_leftleg", "{before}"]; _patient setVariable ["ACME_Junc_Packing_leftleg", true];
        {adapt(code).replace("toLowerANSI", "toLower")}
        [(_patient getVariable "ACME_Junc_leftleg") == "{after}", _patient getVariable "ACME_Junc_leftleg"] call _check;
        if ("{case}" == "junctionalPackDone") then {{[!(_patient getVariable "ACME_Junc_Packing_leftleg"), "nobody packs any more"] call _check;}};
    """)


@pytest.mark.parametrize("left,right,clotted", [("false", "false", 0), ("true", "false", 1), ("true", "true", 2)])
def test_a_chest_cut_without_antiseptic_is_a_dirty_wound(left, right, clotted):
    text = source("infection/functions/fnc_getWoundCount.sqf")
    code = re.sub(r"GET_\w+_WOUNDS\(_patient\)", "createHashMap", text[text.index("params ["):]).replace("ALL_BODY_PARTS", '["head", "body"]')
    execute(f"""
        _patient setVariable ["ACME_thora_infection_left", {left}]; _patient setVariable ["ACME_thora_infection_right", {right}];
        private _said = [_patient] call {{ {adapt(code, "infection")} }};
        [_said isEqualTo [{clotted}, 0, 0, 0], str _said] call _check;
    """)
    stage = source("infection/functions/fnc_applyInfectionStage.sqf")
    cured = between(stage, "case 0: {", "case 1: {")
    assert '[_patient, _x, "infection", false] call ACME_fnc_thoraSideStateCommit;' in cured, "cured, it does not come back"
    assert 'if (_part == "body") then {' in stage, "and it shows on the chest"


# ---------------------------------------------------------------- Zeus

ZEUS = ("zeusInflictEdema", "zeusClearEdema", "zeusInflictBlastLung", "zeusInflictJunctional", "zeusInduceObtundation", "zeusInduceConfusion",
        "zeusInflictTBI", "zeusInsertIV", "zeusClearTBI", "bloodFridgeModuleInit")


def test_a_zeus_module_works_on_the_machine_of_the_zeus():
    """With isGlobal 0 the game starts a module on the server only: no dialog and no message for a Zeus on a dedicated server."""
    config = source("acm_extended/config.cpp")
    for match in re.finditer(r"class (ACME_Module\w+): Module_F \{(.*?)\n    \};", config, re.S):
        function = re.search(r'function = "ACME_fnc_(\w+)"', match[2])[1]
        is_global = int(re.search(r"isGlobal = (\d);", match[2])[1])
        if function in ZEUS:
            assert is_global == 1, match[1]
    for name in ZEUS:
        code = read(name)
        first = code[code.index("params ["):].splitlines()[1]
        assert first == "if (isNull _logic || {!local _logic}) exitWith {};", (name, first)


def test_the_heal_facility_skips_the_converted_casualty_only():
    text = source("mission/functions/fnc_initFullHealFacility.sqf")
    code = text[text.index("    {\n        if !(_x getVariable"):]
    code = code[:code.index("} forEach _targetUnits;") + len("} forEach _targetUnits;")]
    execute(f"""
        private _healed = 0; CBA_fnc_targetEvent = {{_healed = _healed + 1;}};
        private _targetUnits = [_medic, _patient, missionNamespace]; _medic setVariable ["ACM_evacuation_casualtyTicketClaimed", true];
        {adapt(code, "mission").replace("QACEGVAR(medical_treatment,fullHealLocal)", '"heal"')}
        [_healed == 2, "healed " + str _healed] call _check;
    """)
    assign = source("zeus/functions/fnc_assignFullHealFacility.sqf")
    assert "CBA_fnc_globalEventJIP;" in assign and "[_jipID, _object] call CBA_fnc_removeGlobalEventJIP;" in assign


def test_plot_armor_taken_off_gives_the_missions_own_setting_back():
    text = source("zeus/functions/fnc_togglePlotArmor.sqf")
    assert "_unit setVariable [QACEGVAR(medical_statemachine,AIUnconsciousness), nil, true];" in text
    assert "AIUnconsciousness), _immune" not in text


# ---------------------------------------------------------------- gas

def test_one_gas_zone_and_the_server_minds_the_device():
    for name in ("HazardZone", "ChemicalDevice"):
        code = source(f"cbrn/functions/fnc_moduleCreate{name}_Eden.sqf")
        assert "if (!isServer || {!_activated} || {!(GVAR(enable))}) exitWith {};" in code, name
    assert "call CBA_fnc_serverEvent;" in source("cbrn/functions/fnc_moduleCreateChemicalDevice.sqf")
    init = source("cbrn/XEH_postInit.sqf")
    arm = between(init, "[QGVAR(armChemicalDevice), {", "}] call CBA_fnc_addEventHandler;")
    assert "}, _this] call CBA_fnc_waitUntilAndExecute;" in arm, "no time limit"
    wait = adapt(arm, "CBRN").replace("isNull _attachedObject", "_gone").replace("alive _attachedObject", "_stands").replace("isNull (_this select 0)", "_gone")
    execute(f"""
        private _gone = false; private _stands = true; private _blown = [];
        ACM_CBRN_fnc_detonateChemicalDevice = {{_blown pushBack _this;}};
        [_patient, "chemical_sarin", 12, 30, true, 1] call {{ {wait} }};
        private _w = _waits select 0;
        [!((_w select 1) call (_w select 2)), "it stands"] call _check;
        _stands = false; [(_w select 1) call (_w select 2), "destroyed"] call _check;
        (_w select 1) call (_w select 0); [count _blown == 1 && {{((_blown select 0) select 2) == 12}}, "gas"] call _check;
        _gone = true; (_w select 1) call (_w select 0); [count _blown == 1, "an object that was deleted releases nothing"] call _check;
    """)


def test_a_late_joiner_knows_how_large_the_zone_is():
    code = source("cbrn/functions/fnc_initHazardZone.sqf")
    assert "[QGVAR(updateHazardZoneSize), [_hazardRadius, _radiusDimensions]] call CBA_fnc_globalEventJIP;" in code
    assert "[_sizeJipID, _originObject] call CBA_fnc_removeGlobalEventJIP;" in code


@pytest.mark.parametrize("by_medic,his,medics,from_him,refit", [
    ("true", 1, 1, "true", "true"),     # his own spare first
    ("true", 0, 1, "false", "true"),
    ("true", 0, 0, "false", "false"),
    ("false", 1, 0, "true", "true"),    # his own mask, by himself
])
def test_a_fresh_filter_goes_into_the_casualtys_mask(by_medic, his, medics, from_him, refit):
    text = source("cbrn/functions/fnc_replaceFilter.sqf")
    code = text[text.index("params ["):].replace('_supplier removeItem "ACME_GasMaskFilter";', '_supplier setVariable ["filters", (_supplier getVariable "filters") - 1];')
    code = re.sub(r"\[LLSTRING\(GasMask_ReplaceFilter_Complete\)[^;]*;", "", code).replace("LLSTRING(GasMask_ReplaceFilter_Progress)", '""')
    code = code.replace("[_unit, _target] select (isNull _unit)", "[_unit, _target] select (_unit isEqualTo objNull)")
    code = adapt(code, "CBRN").replace("DEFAULT_FILTER_CONDITION", "600").replace('["_unit", objNull]', '"_unit"')
    execute(f"""
        _patient setVariable ["filters", {his}]; _medic setVariable ["filters", {medics}];
        {{_x setVariable ["ACM_CBRN_Filter_State", 3];}} forEach [_medic, _patient];
        ACM_CBRN_fnc_hasFilter = {{((_this select 0) getVariable "filters") > 0}}; ace_common_fnc_goKneeling = {{}};
        ace_common_fnc_progressBar = {{[_this select 1] call (_this select 2);}};
        [_patient, if ({by_medic}) then {{_medic}} else {{objNull}}] call {{ {code} }};
        [((_patient getVariable "ACM_CBRN_Filter_State") == 600) isEqualTo {refit}, "his mask"] call _check;
        [(_medic getVariable "ACM_CBRN_Filter_State") == 3, "the medic's own is not touched"] call _check;
        [(_patient getVariable "filters") == (if ({from_him}) then {{{his} - 1}} else {{{his}}}), "his spare"] call _check;
        [(_medic getVariable "filters") == (if ({from_him} || {{!{refit}}}) then {{{medics}}} else {{{medics} - 1}}), "the medic's spare"] call _check;
    """)
    actions = between(source("cbrn/CfgVehicles.hpp"), "class ACM_Action_ReplaceGasMaskFilter_Other: ACM_Action_PutOnGasMask_Other {", "};")
    assert "[ARR_2(_target,_player)] call FUNC(replaceFilter)" in actions


def test_the_detector_starts_again_with_a_new_body():
    text = source("core/functions/fnc_handleRespawn.sqf")
    code = text[text.index("if (!isNull _dead) then {"):]
    code = "\n".join(code.splitlines()[:3])
    execute(f"""
        private _dead = _patient; private _unit = _medic;
        {{_x setVariable ["ACM_CBRN_Detector_PFH", 4]; _x setVariable ["ACM_CBRN_DetectorUI_PFH", 5]; _x setVariable ["ACM_CBRN_Detector_State", true];}} forEach [_dead, _unit];
        {adapt(code, "core")}
        [!(_dead getVariable "ACM_CBRN_Detector_State") && {{(_dead getVariable "ACM_CBRN_Detector_PFH") == 4}}, "the old body's handlers end by themselves"] call _check;
        [(_unit getVariable "ACM_CBRN_Detector_PFH") == -1 && {{(_unit getVariable "ACM_CBRN_DetectorUI_PFH") == -1}}, "his own can start"] call _check;
    """)
    assert "if (_deltaT < 1 && {!_forceSync}) exitWith {};" in source("cbrn/functions/fnc_updateExposureEffects.sqf")


# ---------------------------------------------------------------- found by reading these fixes again

@pytest.mark.parametrize("hr,rr,resist,breathes,demo,let_go", [
    (110, -1, 0, "false", "false", 1), (-1, -1, 0, "true", "false", 1), (-1, -1, 0, "true", "true", 0), (-1, -1, 0, "false", "false", 0), (-1, -1, 3, "false", "false", 1),
])
def test_the_brain_injury_switched_off_lets_go_of_the_breathing_too(hr, rr, resist, breathes, demo, let_go):
    text = read("tbiHandle")
    code = 'if !(missionNamespace getVariable ["ACME_sys_tbi", true]) exitWith {' + between(text, 'if !(missionNamespace getVariable ["ACME_sys_tbi", true]) exitWith {', "\n};") + "\n};"
    code = adapt(swap(code, [("!isNull _x && {local _x} && {alive _x}", "true")]))
    execute(f"""
        private _gone = 0; ACME_fnc_tbiReleaseVitals = {{_gone = _gone + 1;}}; ACME_fnc_tbiStateRead = {{createHashMap}};
        ACME_sys_tbi = false; ACME_tbi_activePatients = [_patient]; CBA_missionTime = 50;
        {{_patient setVariable _x;}} forEach [["ACME_hrTarget_tbi", {hr}], ["ACME_rrDrive_tbi", {rr}], ["ACME_tbi_resistAdd", {resist}], ["ACME_cs_active", {breathes}]];
        if ({demo}) then {{_patient setVariable ["ACME_cs_savedRR", 14];}};
        private _tick = {{ {code} }};
        call _tick; call _tick;
        [_gone == {let_go}, "let go " + str _gone] call _check;
        CBA_missionTime = 52; call _tick;
        [_gone == {let_go} * 2, "looked at once a second"] call _check;
    """)


def test_an_ai_medic_puts_nothing_in_during_a_seizure():
    line = next(l for l in source("core/overrides/fnc_healingLogic.sqf").splitlines() if "_hasAirwayAdjunct &&" in l)
    for state, kind in (("", 1), ("active", 0), ("postictal", 1)):
        execute(f"""
            private _target = _patient; private _hasAirwayAdjunct = true; private _performAirwayType = -1;
            _target setVariable ["ACME_lido_seizureState", "{state}"];
            {line}
            [_performAirwayType == {kind}, str _performAirwayType] call _check;
        """)


@pytest.mark.parametrize("take_over,remote,beside,started", [
    ("false", "false", "true", 1), ("false", "false", "false", 0), ("true", "false", "false", 1), ("true", "true", "false", 0),
])
def test_the_next_owner_paces_without_the_medic_at_the_device(take_over, remote, beside, started):
    text = source("acme_tempusls/functions/fn_tempusLsPace.sqf")
    code = text[text.index("_takeOver = _takeOver"):text.index("if (!finite _rate")]
    code = swap(code, [("isRemoteExecuted", remote), ("_actor distance _o > 3", f"!{beside}"), ("_o distance _u > 6", "false"), ("!alive _actor", "false")])
    execute(f"""
        private _o = _medic; private _u = _patient; private _actor = _medic; private _takeOver = {take_over}; private _started = 0;
        _o setVariable ["acme_tempusls_pat", _u]; _o setVariable ["acme_tempusls_pw", [true]];
        call {{ {adapt(code)} _started = 1; }};
        [_started == {started}, "started " + str _started] call _check;
    """)
    # what the take-over does not ask, the pacing handler asks each time, and it stops the device then
    handler = text[text.index("private _id = [{"):]
    for asked in ("acme_tempusls_pads", "acme_tempusls_pat", "acme_tempusls_pw", "_device distance _u > 6", "'\"message\":\"STOPPED\"'"):
        assert asked in handler, asked


def test_a_new_lifepak_starts_without_the_marks_of_the_last_one():
    text = source("circulation/functions/fnc_handleAED.sqf")
    code = adapt(between(text, "_patient setVariable [QGVAR(AED_InUse), false, true];\n    // what a LifePak", "    _patient setVariable [QGVAR(AED_EKGRhythm), -2, true];").split("\n", 1)[1], "circulation").replace('["ACME_aed_operator", nil]', '["ACME_aed_operator", ""]')
    assert '["ACME_aed_operator", ""];' in code
    execute(f"""
        {{_patient setVariable ["ACM_circulation_AED_" + _x, true];}} forEach ["Charged", "Analyze_Busy", "MotionDetected_Active", "AnalyzeRhythm_State"];
        _patient setVariable ["ACME_aed_operator", "76561"];
        {code}
        {{[(_patient getVariable ("ACM_circulation_AED_" + _x)) isEqualTo false, _x] call _check;}} forEach ["Charged", "Analyze_Busy", "MotionDetected_Active", "AnalyzeRhythm_State"];
        [(_patient getVariable ["ACME_aed_operator", ""]) == "", "operator"] call _check;
    """)
    assert text.index("if (_takeOver) then {") < text.index("// what a LifePak that was here before") < text.index("private _PFH = [{")


def test_the_weapons_of_a_kept_kit_go_with_the_casualtys():
    text = source("evacuation/XEH_postInit.sqf")
    code = between(text, "// the weapons and magazines of the kit that is kept for him go too, or they would come back with it\n", '["acme_sked_gearKeep", [_originalUnit, _kept]] call CBA_fnc_serverEvent;').replace("_kept, true];", "_kept];")
    execute(f"""
        private _full = {{[["rifle", "", "", "", ["mag", 30], [], ""], ["at"], ["pistol"], ["u", [["bandage", 5], ["mag", 2, 30]]], ["v", [["mag", 6, 30], [["smg", "", "", "", [], [], ""], 1], ["bag", true]]], [], "h", "g", ["binoc"], ["map", "", "", "", "", ""]]}};
        private _originalUnit = _patient;
        _originalUnit setVariable ["acme_sked_gear", [call _full, [call _full, [["a", 1]]], "name", []]];
        private _bare = [[], [], [], ["u", [["bandage", 5]]], ["v", [["bag", true]]], [], "h", "g", [], ["map", "", "", "", "", ""]];
        if (true) then {{ {code} }}; }};
        private _now = _originalUnit getVariable "acme_sked_gear";
        [(_now select 0) isEqualTo _bare, str (_now select 0)] call _check;
        [((_now select 1) select 0) isEqualTo _bare && {{((_now select 1) select 1) isEqualTo [["a", 1]]}}, "CBA's copy"] call _check;
        _originalUnit setVariable ["acme_sked_gear", [call _full, [], "name", []]];
        if (true) then {{ {code} }}; }};
        [((_originalUnit getVariable "acme_sked_gear") select 0) isEqualTo _bare, "without CBA's"] call _check;
    """)


def test_a_chemical_module_with_nothing_synchronized_waits_for_nothing():
    text = source("cbrn/functions/fnc_moduleCreateChemicalDevice_Eden.sqf")
    assert "_syncedObjects param [0, objNull]" in text and "_syncedObjects select 0" not in text


# ---------------------------------------------------------------- found by the game runs

def test_the_sweep_leaves_a_litter_time_to_be_lowered():
    """Every 2 s the server clears away drag carriers. One let go this moment still lowers the litter for half a second."""
    text = source("acme_sked_ace/XEH_postInit.sqf")
    code = between(text, "acme_drag_carriers = acme_drag_carriers select {", "\n        };\n        acme_drag_active = acme_drag_active select {")
    code = swap(code, [("if (isNull _carrier) then {false} else {", "call {"), ("serverTime", "_clock"), ("attachedObjects _carrier", "_rides"),
                       ("!isNull _by && {alive _by} && {!isNull (_by getVariable [\"acme_drag_target\", objNull])}", "_dragged"), ("if (!isNull _carrier) then {deleteVehicle _carrier;};", "_gone = _gone + 1;")])
    execute(f"""
        private _freed = 0; private _gone = 0; acme_sked_fnc_dragFree = {{_freed = _freed + 1;}};
        private _clock = 100; private _dragged = true; private _rides = [_patient]; private _list = [[_medic, 100]];
        private _sweep = {{_clock = _this; _list = _list select {{ {code} }};}};
        {{_x call _sweep;}} forEach [102, 108, 112, 130];
        [_freed == 0 && {{count _list == 1}}, "kept while he drags"] call _check;
        _dragged = false; 130.2 call _sweep; [_freed == 0, "let go this moment: left alone"] call _check;
        132.2 call _sweep; [_freed == 0, "still"] call _check;
        134.2 call _sweep; [_freed == 1 && {{_gone == 1}} && {{_list isEqualTo []}}, "a leftover goes"] call _check;
        _freed = 0; _list = [[_medic, 200]]; _dragged = true; 220 call _sweep; _dragged = false; 222 call _sweep; _dragged = true; 224 call _sweep;
        _dragged = false; 226 call _sweep; 228 call _sweep; [_freed == 0, "the time starts again after each drag"] call _check;
    """)


def test_a_talon_whose_rescuer_is_gone_is_laid_down():
    free = source("acme_sked_ace/functions/fn_dragFree.sqf")
    code = free[free.index("if (typeOf _thing in ["):free.index("    // (a wheeled carrier is held up at its handles")]
    assert free.index("detach _thing;") < free.index("deleteVehicle _holder") < free.index("if (typeOf _thing in [")
    for kind, down in (("ACME_Talon_Occupied", 1), ("ACME_Talon_Open", 1), ("ACME_WheeledLitterCarrier", 0), ("ACME_SKED_Wrapped", 0)):
        body = swap(code, [("typeOf _thing", f'"{kind}"'), ("isNull objectParent _thing", "true"), ("getMass _thing", "14")]).replace("_mass, true]", "_mass]")
        execute(f"""
            private _thing = _patient; private _down = []; acme_sked_fnc_srvSetDown = {{_down pushBack (_this select 1);}};
            {body}
            [count _down == {down} && {{(_down findIf {{!_x}}) < 0}}, "{kind} " + str _down] call _check;
        """)
    assert '|| {!(_litter getVariable ["acme_sked_lifted", false])}) exitWith {};' in source("acme_sked_ace/functions/fn_srvSetDown.sqf")


def test_the_old_owner_sends_his_last_numbers():
    """Vital signs go out every 10 to 20 s only: a new owner went on from old ones (heart rate 110 to 78 in 0.2 s)."""
    text = source("core/functions/fnc_sendVitals.sqf")
    init = source("acm_extended/functions/fn_ownerInit.sqf")
    gained = init.index("if (_isLocal) then {"); lost = init.index("[_unit] call ACM_core_fnc_sendVitals;")
    assert gained < init.index("} else {", gained) < lost < init.index('[_unit, "retire"] call ACME_fnc_aiProtectionSync;')
    assert "PREP(sendVitals);" in source("core/XEH_PREP.hpp")
    # every volume that adds up over time and is sent only now and then is in the list
    change = source("circulation/functions/fnc_getBloodVolumeChange.sqf"); sync = source("core/functions/fnc_syncVitals.sqf")
    # (since B451 most of them are kept on his machine there, and sent by fnc_syncVitals when they changed)
    volumes = re.findall(r"_unit setVariable \[QEGVAR\((\w+),(\w+)\), [^\n]*_syncValues\];", change)
    volumes += re.findall(r"QEGVAR\((\w+),(\w+)\)", sync[sync.index("} forEach ["):])
    for part, name in re.findall(r"_unit setVariable \[QEGVAR\((circulation),(\w+_(?:Volume|Count))\), \w+\];", change):
        assert f"QEGVAR({part},{name})" in sync, name
    assert len(volumes) >= 10
    for part, name in volumes:
        assert f"QEGVAR({part},{name})" in text, name
    for name in ("ACME_hypo_temp", "ACME_circulatingVolume", "VAR_HEART_RATE", "VAR_BLOOD_VOL", "VAR_BLOOD_PRESS", "VAR_SPO2"):
        assert name in text, name
    code = adapt(text[text.index("if (CBA_missionTime"):], "core")
    names = {"VAR_BLOOD_VOL": "bloodVolume", "VAR_HEART_RATE": "heartRate", "VAR_BLOOD_PRESS": "bloodPressure", "VAR_SPO2": "spo2", "VAR_PERIPH_RES": "peripheralResistance",
             "VAR_PAIN_SUPP": "painSuppress", "VAR_PAIN": "pain", "VAR_MEDICATIONS": "medications"}
    for macro, name in names.items():
        code = re.sub(rf"\b{macro}\b", f'"ace_medical_{name}"', code)
    code = swap(code, [("IS_UNCONSCIOUS(_patient)", '(_patient getVariable ["ACE_isUnconscious", false])'), ("IN_CRDC_ARRST(_patient)", "false"),
                       ("GET_BLOOD_VOLUME(_patient)", '(_patient getVariable ["ace_medical_bloodVolume", 6])'), ("GET_OXYGEN(_patient)", '(_patient getVariable ["ace_medical_spo2", 99])'),
                       ("count (_patient getVariable [\"ACM_circulation_IV_Bags\", createHashMap]) > 0", "false")])
    code = re.sub(r"_patient setVariable \[_x, _value(, true)?\];", '_patient setVariable [_x + "_sent", _value];', code)
    def run(setup, sent):
        execute(f"""
            CBA_missionTime = 1000;
            _patient setVariable ["ace_medical_vitals_lastTimeUpdated", 999.5]; _patient setVariable ["ace_medical_heartRate", 110];
            _patient setVariable ["ACM_circulation_Saline_Volume", 0.42]; {setup}
            private _did = _patient call {{ {code} }};
            [_did isEqualTo {sent}, str _did] call _check;
            [(_patient getVariable ["ace_medical_heartRate_sent", -1]) == ([-1, 110] select {sent}), "heart rate"] call _check;
            [(_patient getVariable ["ACM_circulation_Saline_Volume_sent", -1]) == ([-1, 0.42] select {sent}), "saline"] call _check;
            [isNil {{_patient getVariable "ACM_circulation_Plasma_Volume_sent"}}, "nothing there: nothing sent"] call _check;
        """)
    run("", "false")                                                             # well: no traffic
    run('_patient setVariable ["ace_medical_bloodVolume", 4.2];', "true")
    run('_patient setVariable ["ace_medical_spo2", 88];', "true")
    run('_patient setVariable ["ace_medical_pain", 0.6];', "true")                # (awake, a broken leg: pulse 115)
    run('_patient setVariable ["ACE_isUnconscious", true];', "true")
    run('_patient setVariable ["ACE_isUnconscious", true]; _patient setVariable ["ace_medical_vitals_lastTimeUpdated", 980];', "false")


def test_marks_of_an_earlier_time_as_owner_are_gone():
    """A 'since when it looks wrong' mark kept by a machine until the casualty came back took a new helper off at once."""
    init = source("acm_extended/functions/fn_ownerInit.sqf")
    loop = init[init.index("if ((_x find \"acme_clock_\") == 0"):init.index("    } forEach allVariables _unit;")]
    keys = set(re.findall(r'"(ACME_reconcile\w+?)(?:_%1)?", _\w+, \d\] call _debouncedInvalid|format \["(ACME_reconcile\w+?)_%1"', source("acm_extended/functions/fn_transientStateReconcile.sqf")))
    keys = {a or b for a, b in keys}
    assert len(keys) >= 6, keys
    for key in keys:
        execute(f"""
            private _unit = _patient; _unit setVariable ["{key}", 5]; _unit setVariable ["ACME_clock_x", 5]; _unit setVariable ["ACME_reconcileOther", 5];
            {{ {loop} }} forEach ["{key.lower()}", "acme_clock_x", "acme_reconcileother", "ace_medical_pain"];
            [isNil {{_unit getVariable "{key}"}} && {{isNil {{_unit getVariable "ACME_clock_x"}}}}, "{key}"] call _check;
            [(_unit getVariable ["ACME_reconcileOther", 0]) == 5, "only those"] call _check;
        """.replace("setVariable [_x, nil, false]", "setVariable [_x, nil]"))
    assert init.count('_unit setVariable ["ACME_chestAccess_requestToken", "", true];') == 1


def test_cpr_is_not_shown_paused_while_the_start_is_on_its_way():
    """The casualty's owner says who compresses: until that came back, he saw "CPR paused" and the resting pose."""
    text = source("circulation/functions/fnc_beginCPR.sqf")
    code = adapt(between(text, "private _cprNow = [_patient] call EFUNC(core,cprActive);", "    private _bvmNow = "), "circulation")
    execute(f"""
        private _epoch = 7; private _grant = [1]; private _args = [0, 0, 0, 0, 50]; private _on = false;
        _medic setVariable ["ACM_circulation_CPR_StartedEpoch", 6];
        private _tick = {{CBA_missionTime = _this; private _cprNow = _on; {code} _cprNow}};
        [!(50 call _tick), "not started yet"] call _check;
        _medic setVariable ["ACM_circulation_CPR_StartedEpoch", 7];
        [50.05 call _tick && {{50.4 call _tick}}, "the start is on its way"] call _check;
        [!(52.1 call _tick), "no answer in 2 s: paused"] call _check;
        _on = true; [50.5 call _tick, "the answer"] call _check;
        _on = false; [!(50.6 call _tick), "he pauses right after: shown at once"] call _check;
        _epoch = 8; _medic setVariable ["ACM_circulation_CPR_StartedEpoch", 8]; [50.7 call _tick, "the next time"] call _check;
        _grant = []; [!(50.8 call _tick), "alone in the game the answer is there at once"] call _check;
    """)


def test_the_bag_comes_down_on_a_ladder():
    text = source("acm_extended/functions/fn_hangBagTick.sqf")
    code = "if (!_stop && {\"ladder\" in " + between(text, "if (!_stop && {\"ladder\" in ", "if (_stop) exitWith {")
    for move, down in (("LadderCivilStatic", "true"), ("LadderRifleUpLoop", "true"), ("AmovPercMstpSrasWrflDnon", "false")):
        body = swap(code, [('"ladder" in (toLowerANSI animationState _medic)', f'((toLower "{move}") find "ladder") >= 0')])
        execute(f"""
            private _stop = false; private _why = ""; {body}
            [_stop isEqualTo {down}, "{move}"] call _check;
        """)
    assert text.index('{"ladder" in ') < text.index("if (_stop) exitWith {")


def test_the_late_release_leaves_a_litter_taken_again_alone():
    """About 1.8 s after a Talon was let go the server frees it: from the carrier of that drag only, not from the next one."""
    end = source("acme_sked_ace/functions/fn_dragSrvEnd.sqf")
    assert end.count("[_target, _unit, _from]") == 2 and end.index("private _from = attachedTo _target;") < end.index("[_target, _unit, _from]")
    free = source("acme_sked_ace/functions/fn_dragFree.sqf")
    code = free[free.index('params ["_thing"'):free.index("    private _at = getPosWorld _thing;")] + "_done = true; };"
    code = swap(code, [("isNull _thing", "false"), ("attachedTo _thing", "_hangs"), ("isNull _holder", "(_holder isEqualTo objNull)"),
                       ("_holder getVariable [\"acme_drag_carrier\", false]", "true"), ("!isNull _unit", "false")])
    for hangs, args, done in (("_medic", "[_patient, _patient, _medic]", "true"), ("_patient", "[_patient, _patient, _medic]", "false"),
                              ("_patient", "[_patient, _patient]", "true"), ("objNull", "[_patient, _patient, _medic]", "false")):
        execute(f"""
            private _done = false; private _hangs = {hangs}; {args} call {{ {code} }};
            [_done isEqualTo {done}, "{hangs} {args}"] call _check;
        """.replace("_holder isNotEqualTo _from", "!((_holder getVariable [\"who\", 0]) == (_from getVariable [\"who\", 0]))")
           .replace("private _done", "_medic setVariable [\"who\", 1]; _patient setVariable [\"who\", 2]; private _done", 1))


# ---------------------------------------------------------------- the medic is knocked out with a window open

def windows(body):
    """What is on the screen is a list of numbers; closing the parent of ACE's blocking window does nothing, as in the game."""
    code = swap(re.sub(r"/\*.*?\*/", "", read("windowsDown"), count=1, flags=re.S), [
        ('uiNamespace getVariable ["ace_common_dlgDisableMouse", displayNull]', "call _blocker"), ("displayParent _block", "call _parent"),
        ("isNull _block", "(_block < 0)"), ("isNull _under", "(_under < 0)"), ("ctrlIDD _under", "_under"), ("if (dialog) then {closeDialog 0;};", "call _closeTop;")])
    code = code.replace('missionNamespace getVariable ["ACE_player", player]', "_medic").replace("alive _unit", "_alive")
    execute(f"""
        private _screen = []; private _queue = []; private _seen = []; private _alive = true;
        private _blocker = {{if (-1 in _screen) then {{1}} else {{-1}}}};
        private _parent = {{private _i = _screen find -1; if (_i > 0) then {{_screen select (_i - 1)}} else {{[-1, 46] select (_i == 0)}}}};
        private _closeTop = {{if (_screen isNotEqualTo []) then {{_screen deleteAt (count _screen - 1);}};}};
        ace_common_fnc_disableUserInput = {{if (_this select 0) then {{if !(-1 in _screen) then {{_screen pushBack -1;}};}} else {{_screen = _screen - [-1];}};}};
        CBA_fnc_execNextFrame = {{_queue pushBack [_this select 0, _this param [1, []]];}};
        ACME_fnc_windowsDown = {{ {adapt(code)} }};
        private _frame = {{private _now = _queue; _queue = []; {{(_x select 1) call (_x select 0);}} forEach _now; _seen pushBack +_screen;}};
        ace_common_DISABLE_USER_INPUT_COLLECTION = ["unconscious"]; _medic setVariable ["ACE_isUnconscious", true];
        {body}
    """)


def test_a_window_under_aces_blocking_window_closes_and_the_blocking_window_comes_back():
    windows("""
        _screen = [38580, 86400, -1]; [_medic] call ACME_fnc_windowsDown;
        for "_i" from 1 to 4 do {call _frame;};
        [_screen isEqualTo [-1], "left open: " + str _screen] call _check;
        [_queue isEqualTo [], "still busy"] call _check;
    """)


def test_with_no_window_open_nothing_is_touched():
    windows("""
        _screen = [-1]; [_medic] call ACME_fnc_windowsDown;
        for "_i" from 1 to 30 do {call _frame;};
        [(_seen findIf {!(_x isEqualTo [-1])}) < 0, "the blocking window went: " + str _seen] call _check;
        [_queue isEqualTo [], "it looks for ever"] call _check;
    """)


def test_aces_window_may_come_a_little_later():
    windows("""
        _screen = [86500]; [_medic] call ACME_fnc_windowsDown;
        call _frame; _screen pushBack -1;
        for "_i" from 1 to 4 do {call _frame;};
        [_screen isEqualTo [-1], "left open: " + str _screen] call _check;
    """)


def test_awake_again_he_keeps_his_screen():
    windows("""
        _screen = [86500, -1]; [_medic] call ACME_fnc_windowsDown;
        ace_common_DISABLE_USER_INPUT_COLLECTION = []; _medic setVariable ["ACE_isUnconscious", false];
        for "_i" from 1 to 4 do {call _frame;};
        [_screen isEqualTo [], "blocked although awake: " + str _screen] call _check;
        _screen = [86500, -1]; [_medic] call ACME_fnc_windowsDown;
        [_screen isEqualTo [86500, -1] && {_queue isEqualTo []}, "touched while awake"] call _check;
    """)
    knocked = source("core/functions/fnc_onUnconscious.sqf")
    assert "call ACME_fnc_windowsDown" in knocked.split("} else {", 1)[1]


# ---------------------------------------------------------------- everybody sees the medic at the same speed

def speeds(body):
    """_mine: the speed on the medic's machine; _theirs: what every other machine shows."""
    code = adapt(read("animSpeedRelease").replace("local _medic", "_isLocal").replace("getAnimSpeedCoef _medic", "_mine").replace("_medic setAnimSpeedCoef 1", "_mine = 1"))
    execute(f"""
        private _isLocal = true; private _mine = 1.5; private _theirs = 1.5; private _owned = false;
        ACME_fnc_providerAnimSpeedOwned = {{_owned}};
        CBA_fnc_remoteEvent = {{params ["_event", "_args"]; if (_event == "ace_common_setAnimSpeedCoef") then {{_theirs = _args select 1;}};}};
        ACME_fnc_animSpeedRelease = {{ {code} }};
        {body}
    """)


def test_the_others_are_told_even_when_aces_fatigue_was_quicker_here():
    speeds("""
        _mine = 1; [_medic, 1.5] call ACME_fnc_animSpeedRelease;
        [_mine == 1 && {_theirs == 1}, format ["here %1, on the others %2", _mine, _theirs]] call _check;
        _mine = 1.5; _theirs = 1.5; [_medic, 1.5] call ACME_fnc_animSpeedRelease;
        [_mine == 1 && {_theirs == 1}, format ["here %1, on the others %2", _mine, _theirs]] call _check;
    """)


def test_a_bearers_pace_stays_and_a_new_owner_of_the_speed_is_left_alone():
    speeds("""
        _mine = 0.7; [_medic, 1.5] call ACME_fnc_animSpeedRelease;
        [_mine == 0.7 && {_theirs == 1}, format ["the pace of a bearer was taken: %1, others %2", _mine, _theirs]] call _check;
        _mine = 0; _theirs = 0; _owned = true; [_medic, 1.5] call ACME_fnc_animSpeedRelease;
        [_mine == 0 && {_theirs == 0}, "a frozen hold was let run"] call _check;
        _mine = 1.5; _theirs = 1.5; _owned = false; _isLocal = false; [_medic, 1.5] call ACME_fnc_animSpeedRelease;
        [_mine == 1.5 && {_theirs == 1.5}, "a machine that does not own him changed him"] call _check;
    """)


def test_the_higher_speed_ends_with_the_way_into_a_hold_and_not_with_the_hold():
    begin = source("core/functions/fnc_beginContinuousAction.sqf")
    raised = between(begin, "if (!_suppressProviderAnim) then {", "private _notInVehicle")
    code = adapt(raised.replace("_medic setAnimSpeedCoef _choreographyRate;", ""), "core")
    execute(f"""
        private _waits = []; private _over = 0;
        CBA_fnc_globalEvent = {{}}; CBA_fnc_waitAndExecute = {{_waits pushBack _this;}}; ACME_fnc_animSpeedRelease = {{_over = _over + 1;}};
        private _suppressProviderAnim = false; private _choreographyRate = 1.5; private _localityEpoch = 0;
        private _begin = {{private _epoch = _this; ACM_core_ContinuousAction_Epoch = _epoch; ACM_core_ContinuousAction_Active = true;
            if (!_suppressProviderAnim) then {{ {code} }};
        private _run = {{private _w = _waits select _this; (_w select 1) call (_w select 0);}};
        1 call _begin; [count _waits == 1 && {{((_waits select 0) select 2) < 1}}, "not ended within a second"] call _check;
        0 call _run; [_over == 1, "the hold keeps the speed of its entry"] call _check;
        2 call _begin; 0 call _run; [_over == 1, "an earlier hold ended the entry of a later one"] call _check;
        ACM_core_ContinuousAction_Active = false; 1 call _run; [_over == 1, "ended by a hold that is already over"] call _check;
    """)


def test_a_menu_handed_over_to_a_held_bag_gives_the_speed_back():
    stop = adapt(read("menuPoseStop").replace("local _medic", "true"))
    execute(f"""
        private _waits = []; private _over = []; private _owned = true;
        CBA_fnc_waitAndExecute = {{_waits pushBack _this;}}; CBA_fnc_globalEvent = {{}}; ACME_fnc_choreographyRate = {{1.5}};
        ACME_fnc_providerStanceOwned = {{_owned}}; ACME_fnc_animSpeedRelease = {{_over pushBack (_this select 1);}};
        ACME_fnc_menuPoseStop = {{ {stop} }};
        private _open = {{params ["_e", "_generic"]; _medic setVariable ["ACME_menuPose", [_e, 0, 0]]; _medic setVariable ["ACME_menuPoseEpoch", _e]; _medic setVariable ["ACME_menuPoseGenericEpoch", [-1, _e] select _generic];}};
        private _run = {{private _w = _waits select (count _waits - 1); (_w select 1) call (_w select 0);}};
        [1, true] call _open; [_medic, true] call ACME_fnc_menuPoseStop;
        [count _waits == 1, "a silent handover forgets the speed"] call _check; call _run; [_over isEqualTo [1.5], "not given back"] call _check;
        [_medic, false, 1] call ACME_fnc_menuPoseStop; [count _waits == 1, "asked for twice"] call _check;
        [2, true] call _open; [_medic, false, 2] call ACME_fnc_menuPoseStop;
        [count _waits == 2, "closing under another hold forgets the speed"] call _check;
        [3, true] call _open; call _run; [count _over == 1, "a menu opened since then lost its entry"] call _check;
        [4, false] call _open; call _run; [count _over == 2, "a first look opened meanwhile kept the speed up"] call _check;
        [_medic, true] call ACME_fnc_menuPoseStop; [count _waits == 2, "a first look at a casualty never raised the speed"] call _check;
    """)


# ---------------------------------------------------------------- a running arrest, the monitor and litters let go

def macros(code):
    """The rhythm numbers and the state macros of main/script_macros.hpp, as the build writes them out."""
    for name, number in {"Sinus": 0, "Asystole": 1, "VF": 2, "PVT": 3, "VT": 4, "PEA": 5}.items():
        code = re.sub(rf"\bACM_Rhythm_{name}\b", str(number), code)
    for macro, value in {"IN_CRITICAL_STATE": "ACM_core_CriticalVitals_State", "IN_CRDC_ARRST": "ace_medical_inCardiacArrest", "GET_CIRCULATIONSTATE": "test_circulation", "IS_OVERDOSED": "test_overdose"}.items():
        code = re.sub(rf"{macro}\((_\w+)\)", rf'(\1 getVariable ["{value}", false])', code)
    return re.sub(r"GET_BLOOD_VOLUME\(_\w+\)", "6", code)


@pytest.mark.parametrize("rhythm,target,since,reversible,resumed", [
    (2, 0, 100, None, True), (3, 0, 100, None, True), (5, 0, None, 90, True),   # he came from another machine
    (2, 2, 100, None, True), (5, 5, None, 90, True),                              # the rhythm once asked for is the one there
    (2, 2, None, None, False), (2, 3, 100, None, False),                          # a new one
    (0, 0, None, None, False), (0, 0, 100, None, False), (2, 0, None, None, False),
])
def test_a_running_arrest_goes_on_with_the_next_owner(rhythm, target, since, reversible, resumed):
    """ACE announces it once more on the new machine: a fibrillating heart got its pulse back there, untreated."""
    text = source("core/functions/fnc_onCardiacArrest.sqf")
    code = macros(adapt(text[text.index("[_patient, _active] call ACME_fnc_seizureArrestTrack;"):]))
    code = code.replace("ACM_REVERSIBLE_CA_BLOODVOLUME", "4.2").replace("random 1 <", "1 <").replace("ACM_circulation_cardiacArrestChance", "0.1")
    marks = "".join(f'_patient setVariable ["ACM_circulation_{n}", {v}];' for n, v in (("CardiacArrest_Time", since), ("ReversibleCardiacArrest_Time", reversible)) if v is not None)
    execute(f"""
        CBA_missionTime = 200; private _active = true; private _resumed = []; private _new = [];
        ACME_fnc_seizureArrestTrack = {{}}; ACM_circulation_fnc_updateCirculationState = {{}}; ACM_core_fnc_handleKnockOut = {{}};
        ACM_circulation_fnc_handleCardiacArrest = {{_resumed pushBack (_this param [1, false]);}};
        CBA_fnc_localEvent = {{_new pushBack (_this select 0);}}; CBA_fnc_targetEvent = CBA_fnc_localEvent;
        _patient setVariable ["test_circulation", true]; _patient setVariable ["ace_medical_inCardiacArrest", true];
        _patient setVariable ["ACM_circulation_Cardiac_RhythmState", {rhythm}]; _patient setVariable ["ACM_circulation_CardiacArrest_TargetRhythm", {target}]; {marks}
        [] call {{ {code} }};
        [(_resumed isEqualTo [true]) isEqualTo {str(resumed).lower()} && {{(_new isEqualTo []) isEqualTo {str(resumed).lower()}}}, str [_resumed, _new]] call _check;
    """)


@pytest.mark.parametrize("active,compressed,before,after", [
    ("true", True, 106, 112), ("true", False, 88, 0), ("true", True, 42, 112), ("true", True, 0, 112), ("false", True, 106, 100), ("false", False, 0, 100),
])
def test_the_pulse_of_compressions_goes_on_with_the_next_owner(active, compressed, before, after):
    """The arrest is announced once more on the new machine: every monitor showed 0 there under running compressions.

    It must still be sent: the others may have the pulse from before the compressions, or none at all."""
    text = source("core/overrides/fnc_setCardiacArrestState.sqf")
    code = text[text.index("// No heart rate in cardiac arrest"):text.index("// Cardiac arrest is an extension")]
    for name, value in (("VAR_CRDC_ARRST", '"ace_medical_inCardiacArrest"'), ("VAR_HEART_RATE", '"ace_medical_heartRate"'),
                        ("GET_HEART_RATE(_unit)", '(_unit getVariable ["ace_medical_heartRate", 80])'), ("random [100, 110, 120]", "112"),
                        ("alive (_unit getVariable [QACEGVAR(medical,CPR_provider), objNull])", "_compressed")):
        assert name in code
        code = code.replace(name, value)
    assert code.count('"ace_medical_heartRate", _pulse, true]') == 1 and "random [100, 110, 120]" in source("core/overrides/fnc_updateHeartRate.sqf")
    execute(f"""
        _patient setVariable ["ace_medical_heartRate", {before}]; private _compressed = {str(compressed).lower()};
        [_patient, {active}] call {{ params ["_unit", "_active"]; {macros(adapt(code))} }};
        private _hr = _patient getVariable ["ace_medical_heartRate", -1];
        [_hr == {after}, str _hr] call _check;
        [(_patient getVariable ["ace_medical_inCardiacArrest", 0]) isEqualTo {active}, "the arrest itself"] call _check;
    """)


def test_the_start_of_an_arrest_goes_with_it():
    code = between(source("circulation/XEH_postInit.sqf"), "[QACEGVAR(medical,CPRSucceeded), {", "}] call CBA_fnc_addEventHandler;")
    assert code.index("QGVAR(CardiacArrest_Time), nil, true]") < code.index("exitWith {}")
    reset = source("circulation/functions/fnc_resetVariables.sqf")
    assert "QGVAR(CardiacArrest_Time), nil, true]" in reset and "QGVAR(ReversibleCardiacArrest_Time), nil, true]" in reset
    assert "QGVAR(CardiacArrest_TargetRhythm), nil, true]" in source("circulation/functions/fnc_handleCardiacArrest.sqf")


@pytest.mark.parametrize("critical,arrest,local_,cleared", [
    ("false", "false", "true", True), ("true", "false", "true", False), ("false", "true", "true", False), ("false", "false", "false", False),
])
def test_the_mark_of_a_passed_critical_phase_comes_off_with_any_owner(critical, arrest, local_, cleared):
    text = source("core/functions/fnc_clearCriticalPassed.sqf")
    code = macros(adapt(text[text.index('params ["_patient"];'):].replace("local _patient", "_isLocal")))
    execute(f"""
        CBA_missionTime = 100; private _job = []; private _isLocal = {local_}; CBA_fnc_waitUntilAndExecute = {{_job = _this;}};
        _patient setVariable ["ACM_core_CriticalVitals_Passed", true]; _patient setVariable ["ACM_core_CriticalVitals_State", {critical}]; _patient setVariable ["ace_medical_inCardiacArrest", {arrest}];
        private _jobs = 0; private _ask = {{private _was = _job; _job = []; [_patient] call {{ {code} }}; if (_job isEqualTo []) then {{_job = _was}} else {{_jobs = _jobs + 1}};}};
        call _ask; call _ask; call _ask; [_jobs == 1, "one wait only"] call _check;
        private _go = {{if ((_job select 2) call (_job select 0)) then {{(_job select 2) call (_job select 1);}};}};
        CBA_missionTime = 110; call _go; [_patient getVariable ["ACM_core_CriticalVitals_Passed", false], "not before 15 s"] call _check;
        CBA_missionTime = 131; call _go; [(_patient getVariable ["ACM_core_CriticalVitals_Passed", false]) isEqualTo {str(not cleared).lower()}, "after 30 s"] call _check;
        if ({str(cleared).lower()} || {{!_isLocal}}) then {{call _ask; [_jobs == 2, "the next time it waits again"] call _check;}};
    """)
    assert "[_patient] call FUNC(clearCriticalPassed);" in source("core/functions/fnc_handleCriticalVitals.sqf")
    assert 'if (_patient getVariable ["ACM_core_CriticalVitals_Passed", false]) then {[_patient] call ACM_core_fnc_clearCriticalPassed;};' in source("acm_extended/functions/fn_ownerRegister.sqf")
    assert "PREP(clearCriticalPassed);" in source("core/XEH_PREP.hpp")


def test_the_capnograph_sends_every_four_seconds_and_not_every_frame():
    code = adapt(between(source("circulation/functions/fnc_handleAED.sqf"), "    if (_capnographStatus) then {", "\n}, 0, [_patient, _medic]] call CBA_fnc_addPerFrameHandler;"), "circulation")
    code = "if (_capnographStatus) then {" + code.replace("GET_RESPIRATION_RATE(_patient)", "call _rate").replace("if (_capnographStatus) then {", "", 1)
    execute(f"""
        ACME_fnc_setVarNet = {{params ["_p", "_n", "_v"]; _p setVariable [_n, _v];}};
        private _capnographStatus = true; private _sent = 0; private _rate = {{_sent = _sent + 1; 14}}; ACM_breathing_fnc_getEtCO2 = {{38}};
        for "_f" from 0 to 1000 do {{CBA_missionTime = 100 + _f * 0.02; {code}}};
        [_sent >= 4 && {{_sent <= 6}}, "sent in 20 s: " + str _sent] call _check;
        [(_patient getVariable ["ACM_circulation_AED_CO2_Display", 0]) == 38, "the value"] call _check;
    """)


def test_every_value_a_monitor_sends_now_and_then_writes_down_when():
    """`if (_lastSync + n < now)` around a public setVariable, without writing the time, sends in every frame."""
    seen = 0
    for path in ADDONS.rglob("*.sqf"):
        if "tools" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for hit in re.finditer(r"private (_last\w*) = _\w+ getVariable \[([^,\]]+(?:\([^)]*\))?), [^\]]+\];\s*(?://[^\n]*\s*)*if \(\1 \+ [\d.]+ < \w+\) then \{", text):
            key = hit[2]; seen += 1
            assert re.search(r"setVariable \[" + re.escape(key) + r", (?:CBA_missionTime|time|serverTime|diag_tickTime)", text[hit.end():hit.end() + 400]), (path.name, key)
    assert seen >= 2, seen


@pytest.mark.parametrize("kind,rescuer,player,level", [
    ("ACME_WheeledLitterCarrier", "objNull", "false", True), ("ACME_WheeledLitterCarrier", "_medic", "false", True),
    ("ACME_WheeledLitterCarrier", "_medic", "true", False),                       # he parked it himself, just before
    ("ACME_SKED_Wrapped", "objNull", "false", False),
])
def test_a_wheeled_carrier_whose_rescuer_is_gone_stands_on_its_legs(kind, rescuer, player, level):
    free = source("acme_sked_ace/functions/fn_dragFree.sqf")
    code = free[free.index('if (typeOf _thing == "ACME_WheeledLitterCarrier"'):free.index("    // a casualty who still lies in the drag's own pose")]
    code = swap(code, [("typeOf _thing", f'"{kind}"'), ("isNull objectParent _thing", "true"), ("isNull _unit", "(_unit isEqualTo objNull)"), ("isPlayer _unit", player),
                       ("_thing setPosWorld", "_put ="), ("_thing setVectorDirAndUp", "_turn =")])
    execute(f"""
        private _thing = _patient; private _unit = {rescuer}; private _put = []; private _turn = [];
        private _at = [10, 20, 5.09]; private _dir = [0, 0.97, 0.24]; acme_sked_fnc_dragSupport = {{[5, [0, 0, 1]]}};
        {code}
        [(_put isNotEqualTo []) isEqualTo {str(level).lower()}, str _put] call _check;
        if (_put isNotEqualTo []) then {{
            [_put isEqualTo [10, 20, 5], "on the ground " + str _put] call _check;
            [abs ((_turn select 0) select 2) < 0.001 && {{((_turn select 0) select 1) > 0.999}} && {{(_turn select 1) isEqualTo [0, 0, 1]}}, "level " + str _turn] call _check;
        }};
    """)
    assert free.index("detach _thing;") < free.index('if (typeOf _thing == "ACME_WheeledLitterCarrier"')


def test_unstrapping_goes_on_while_the_talon_just_let_go_of_is_lowered():
    text = source("acme_sked_ace/functions/fn_unstrapLitter.sqf")
    code = text[text.index('private _dragged = '):]
    code = code.replace("isNull (_litter getVariable [\"acme_sked_patient\", objNull])", "((_litter getVariable [\"acme_sked_patient\", objNull]) isEqualTo objNull)").replace("isNull _by", "(_by isEqualTo objNull)")
    execute(f"""
        private _player = _medic; private _litter = _patient; private _bar = []; private _let = 0; private _can = false;
        acme_sked_fnc_dragStop = {{_let = _let + 1;}}; acme_sked_fnc_unstrapTime = {{8}}; acme_sked_fnc_canUnstrapLitter = {{_can}}; ace_common_fnc_progressBar = {{_bar = _this;}};
        _litter setVariable ["acme_sked_patient", missionNamespace];
        private _begin = {{[_player, _litter] call {{params ["_player", "_litter"]; {code}}};}};
        private _ask = {{[_bar select 1, _this, 8, 0] call (_bar select 5)}};
        _litter setVariable ["acme_drag_by", _player]; call _begin;
        [_let == 1 && {{0.02 call _ask}} && {{0.7 call _ask}}, "he let go of it: the bar stays"] call _check;
        _litter setVariable ["acme_drag_by", objNull]; [0.4 call _ask, "the server freed it, it still hangs"] call _check;
        [!(2.1 call _ask), "2 s later it has to be down"] call _check; _can = true; [2.1 call _ask, "it is"] call _check; _can = false;
        _litter setVariable ["acme_drag_by", missionNamespace]; [!(0.5 call _ask), "somebody else took it"] call _check;
        _litter setVariable ["acme_drag_by", objNull]; _litter setVariable ["acme_sked_patient", objNull]; [!(0.5 call _ask), "no casualty"] call _check;
        _litter setVariable ["acme_sked_patient", missionNamespace]; call _begin; [_let == 1 && {{!(0.1 call _ask)}}, "not dragged: nothing is waited for"] call _check;
    """)
