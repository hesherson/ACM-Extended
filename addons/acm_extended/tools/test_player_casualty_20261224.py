"""What a player who is the casualty runs into, values sent although nothing changed, and early exits that left only their
own block (fifth review of 2026-12-24).

The mod's own code runs here in SQF-VM. Medics, casualties, stands and vehicles are namespaces; what the engine answers is
given by name.
"""
import re

import pytest

import test_b291_ocular_integration as ocular
from test_second_search_20261224 import between, source, swap
from test_menu_death_lifecycle import ROOT, adapt, execute, namespace_public_arguments, read

ADDONS = ROOT / "addons"


def config(path):
    return (ADDONS / path).read_text(encoding="utf-8")


# ---------------------------------------------------------------- values sent although nothing changed

def setter(path, component):
    code = source(path).split("*/", 1)[1]
    # every public write is counted: the stand-ins cannot be written with the public flag
    code = re.sub(r"_patient setVariable \[_var, _value, _public\];", "if (_public) then {_sent pushBack [_var, _value]}; _patient setVariable [_var, _value];", code)
    code = re.sub(r"(_patient setVariable \[_(?:cache|owner)Key, _\w+), false\];", r"\1];", code)
    return adapt(swap(code, [("owner _patient", "_owner")]), component)


SETTERS = [
    ("core/functions/fnc_setTargetVitalsState.sqf", "core", "oxygenSaturation", "95", "96"),
    ("breathing/functions/fnc_setRuntimeState.sqf", "breathing", "bvmConnectedOxygen", "true", "false"),
]


@pytest.mark.parametrize("path,component,field,value,other", SETTERS)
def test_a_value_is_sent_once_until_it_changes_or_he_changes_machines(path, component, field, value, other):
    execute(f"""
        private _sent = []; private _owner = 5;
        ACME_fnc_setVarNetApprox = {{}};
        private _set = {{ {setter(path, component)} }};
        [_patient, [["{field}", {value}]], true] call _set;
        [count _sent == 1, "the first time it is not sent"] call _check;
        for "_i" from 1 to 8 do {{ [_patient, [["{field}", {value}]], true] call _set; }};
        [count _sent == 1, "sent again although nothing changed"] call _check;
        [_patient, [["{field}", {other}]], true] call _set;
        [count _sent == 2, "a changed value is not sent"] call _check;
        _owner = 6;
        [_patient, [["{field}", {other}]], true] call _set;
        [count _sent == 3, "his new machine does not send it"] call _check;
    """)


def test_what_redraws_the_monitors_is_still_sent_every_time():
    code = source("circulation/functions/fnc_setRuntimeState.sqf")
    assert "_known" not in code
    assert '[_u, [["aedPadsLastSync", -1]], true]' in read("rhythmSet")


# ---------------------------------------------------------------- names that got lost in their block

@pytest.mark.parametrize("volume,name", [(1000, "PlasmaLyteIV_1000"), (500, "PlasmaLyteIV_500"), (333, "fallback")])
def test_the_data_name_of_a_plasmalyte_bag(volume, name):
    code = source("circulation/functions/fnc_formatFluidBagName.sqf").split("*/", 1)[1]
    code = adapt(code, "circulation")
    execute(f"""
        ACM_circulation_fnc_getFluidBagConfigName = {{ "fallback" }};
        private _name = {{ {code} }};
        [((["PlasmaLyte", {volume}, -1, true] call _name)) == "{name}", "wrong data name"] call _check;
    """)


def test_a_moved_bag_with_a_drug_in_it_is_named_by_its_size():
    code = read("clinicalBagMove")
    named = code[code.index('(_source0 select _sourceIndex) params ["_type"'):code.index("private _name = ")]
    execute(f"""
        private _sourceIndex = 0;
        private _source0 = [["Saline", 200, 1, -1, true, -1, 260, -1, "uid", 250]];
        {named}
        [_volume == 250, "named by its raised volume"] call _check;
        _source0 = [["Saline", 200, 1, -1, true, -1, 500]];
        {named}
        [_volume == 500, "a bag without a noted size lost its volume"] call _check;
    """)


def test_an_alarm_that_comes_and_goes_is_logged_once_and_again_after_a_quiet_minute():
    code = swap(read("ventLogbookAdd"), [("if (!hasInterface) exitWith {};", ""), ("daytime", "13.5")])
    code = code.replace("ACE_player", "_medic")
    execute(f"""
        private _add = {{ {adapt(namespace_public_arguments(code))} }};
        private _texts = {{ (_medic getVariable ["ACME_vent_logbook", []]) apply {{_x select 2}} }};
        CBA_missionTime = 100; ["ALARM", "HIGH RATE"] call _add;
        {{ CBA_missionTime = CBA_missionTime + _x; ["ALARM", "HIGH RATE"] call _add; }} forEach [2, 50, 50, 59];
        [(call _texts) isEqualTo ["HIGH RATE"], "an alarm at its limit is logged again and again"] call _check;
        CBA_missionTime = CBA_missionTime + 61; ["ALARM", "HIGH RATE"] call _add;
        [(call _texts) isEqualTo ["HIGH RATE", "HIGH RATE"], "the same alarm later on is not logged"] call _check;
        ["USER", "Mode: SIMV"] call _add; ["ALARM", "HIGH RATE"] call _add;
        [(call _texts) isEqualTo ["HIGH RATE", "Mode: SIMV", "HIGH RATE", "HIGH RATE"], "the same alarm after another event is not logged"] call _check;
        CBA_missionTime = CBA_missionTime + 70; ["USER", "Ventilation stopped"] call _add;
        CBA_missionTime = CBA_missionTime + 1; ["USER", "Ventilation stopped"] call _add;
        CBA_missionTime = CBA_missionTime + 20; ["USER", "Ventilation stopped"] call _add;
        [({{_x == "Ventilation stopped"}} count (call _texts)) == 2, "what the medic did is not written each time"] call _check;
    """)


@pytest.mark.parametrize("running,preset,far,allowed,screens", [
    ("true", "false", "false", "true", ["live"]),      # stopped
    ("false", "false", "false", "true", ["live"]),     # started
    ("false", "false", "true", "true", ["menu"]),      # out of reach
    ("false", "true", "false", "true", ["menu"]),      # set up with no casualty
    ("false", "false", "false", "false", []),          # not allowed to
])
def test_a_refused_start_stays_on_the_menu(running, preset, far, allowed, screens):
    case = between(read("ventPanelNavClick"), "case 0: {  // the STOP and START VENT toggle.", "case 1: {  // NEW PATIENT.")
    case = case[:case.rindex("}")]
    execute(f"""
        private _vTgt = _patient; private _viewer = _medic; private _screens = [];
        ACME_fnc_ventLogbookAdd = {{}}; ace_common_fnc_displayTextStructured = {{}};
        ACME_fnc_procedureAllowed = {{ {allowed} }}; ACME_fnc_sameCabin = {{ true }};
        ACME_fnc_patientInteractionDistance = {{ if ({far}) then {{9}} else {{1}} }};
        ACME_fnc_ventPanelShowScreen = {{ _screens pushBack (_this select 0) }};
        uiNamespace setVariable ["ACME_vent_presetMode", {preset}];
        _vTgt setVariable ["ACME_vent_connected", {running}];
        call {{ {adapt(namespace_public_arguments(case))} }};
        [_screens isEqualTo {str(screens).replace("'", '"')}, format ["screens %1", _screens]] call _check;
    """)


# ---------------------------------------------------------------- the hold of a medic who left

@pytest.mark.parametrize("running,active", [("_medic", "false"), ("missionNamespace", "true"), ("objNull", "true")])
def test_only_his_own_hold_ends_with_him(running, active):
    code = swap(read("headElevHoldStop"), [("if (!local _medic) exitWith {[_medic, \"headElevHoldStop\", _this] call ACME_fnc_ownerDispatch;};", "")])
    execute(f"""
        private _stop = {{ {adapt(code)} }};
        ACM_core_ContinuousAction_Active = true;
        ACM_core_ContinuousAction_Controller = [{running}, _patient, 1];
        _medic setVariable ["ACME_headElev_holding", [_patient, "token"]];
        [_medic, _patient, "token"] call _stop;
        [ACM_core_ContinuousAction_Active isEqualTo {active}, "wrong action ended"] call _check;
    """)


# ---------------------------------------------------------------- the eye shield of a player

@pytest.mark.parametrize("server,owner,period,placed", [
    ("false", 0, "[7,0]", True),         # on the casualty's own machine: nobody's owner is known there
    ("false", 0, "[9,0]", False),        # and the medic has changed machines
    ("true", 7, "[7,0]", True), ("true", 9, "[7,0]", False),
])
def test_an_eye_shield_goes_onto_a_casualty_of_any_machine(server, owner, period, placed):
    commit = ocular.source("shieldCommit")
    assert commit.count("!true || {_ownerNum == _source}") == 1
    # the medic is somebody else's here, so his published owner period is what counts
    commit = commit.replace("!true || {_ownerNum == _source}", f"!{server} || {{_ownerNum == _source}}").replace("if (_medicLocal) then", "if (false) then")
    linked = '["ACME_EyeCover_Right"]' if placed else "[]"
    execute(ocular.funded_shield() + f"""
        ACM_ophthalmology_fnc_shieldCommit = {{ {commit} }};
        _ownerNum = {owner};
        _patient setVariable ["ACM_ophthalmology_eyeInjuries", [0, 1]];
        _medic setVariable ["ACME_vent_batterySwapOwnerPeriod", {period}];
        call _start; call _finish; call _dispatch;
        [_linked isEqualTo {linked}, format ["shield: %1", _linked]] call _check;
    """)


# ---------------------------------------------------------------- the IV pole beside a helicopter

@pytest.mark.parametrize("seat,vehicle,pole,refused", [
    ("objNull", "objNull", "objNull", "false"),                  # on the ground
    ("objNull", "_heli", "objNull", "true"),                     # on the cabin floor, a pole outside
    ("objNull", "_heli", "_stand", "false"),                     # the pole of his own litter
    ("_heli", "_heli", "_stand", "true"),                        # in a seat
])
def test_a_pole_takes_no_bag_of_a_casualty_aboard(seat, vehicle, pole, refused):
    code = read("ivStandCandidates")
    rule = "private _aboard = {" + between(code, "private _aboard = {", "private _free = ")
    rule = swap(rule, [("!isNull objectParent _patient", "!(_seat isEqualTo objNull)"),
                       ("isNull ([_patient] call ACME_fnc_patientVehicle)", "(_vehicle isEqualTo objNull)")])
    execute(f"""
        private _heli = missionNamespace; private _stand = parsingNamespace; private _litter = uiNamespace;
        private _seat = {seat}; private _vehicle = {vehicle};
        _patient setVariable ["acme_sked_litter", _litter]; _litter setVariable ["acme_talon_pole", {pole}];
        {rule}
        [([_patient] call _aboard) isEqualTo {refused}, "wrong answer"] call _check;
    """.replace("isNotEqualTo _stand", "isNotEqualTo _stand"))
    assert code.count("[_patient] call _aboard") == 2


def test_the_server_refuses_it_with_a_message_and_still_takes_bags_down():
    request = between(source("acm_extended/functions/fn_ivStandServer.sqf"), "if (!_attach) exitWith {", "private _holder = _patient getVariable")
    rule = "if (!isNull ([_patient] call ACME_fnc_patientVehicle) && {!(call _onBoard)}) exitWith {"
    assert request.count(rule) == 1
    assert request.index('["ACME_ivStandCut"') < request.index(rule) < request.index('if (_part == "") then {')


# ---------------------------------------------------------------- the player on somebody's shoulder

@pytest.mark.parametrize("dialog,out,carried,ended,dropped", [
    ("false", "false", "true", "false", "false"),    # carried on
    ("true", "false", "true", "true", "true"),       # he opens a window: he wants down
    ("true", "true", "true", "true", "false"),       # he passes out, ACE opens its own window
    ("false", "true", "true", "true", "false"),
    ("false", "false", "false", "true", "false"),    # put down
])
def test_passing_out_again_does_not_throw_him_off_the_shoulder(dialog, out, carried, ended, dropped):
    code = source("core/functions/fnc_cancelCarryingPrompt.sqf")
    wait = code[code.index("[{\n    params [\"_carrier\", \"_unit\"];"):]
    until, rest = wait[2:].split("}, {", 1)
    after = rest.split("}, [_carrier, _unit]", 1)[0]
    for text in (until, after):
        assert text.count("IS_UNCONSCIOUS(_unit)") == 1
    fix = lambda text: adapt(text.replace("IS_UNCONSCIOUS(_unit)", out), "core").replace("_dialog", "_window")
    execute(f"""
        private _window = {dialog}; private _events = [];
        private _carrier = _medic; private _unit = _patient;
        ACM_core_Carrier = objNull;
        ace_interaction_fnc_hideMouseHint = {{}}; CBA_fnc_removeKeyHandler = {{}};
        CBA_fnc_targetEvent = {{ _events pushBack (_this select 0) }};
        _carrier setVariable ["ace_dragging_carriedObject", if ({carried}) then {{_patient}} else {{objNull}}];
        [([_carrier, _unit] call {{ {fix(until)} }}) isEqualTo {ended}, "the prompt ends at the wrong moment"] call _check;
        if ({ended}) then {{ [_carrier, _unit] call {{ {fix(after)} }}; }};
        [((count _events) > 0) isEqualTo {dropped}, format ["events %1", _events]] call _check;
    """)


def test_only_waking_up_there_opens_the_prompt():
    code = source("core/overrides/fnc_handleUnconscious.sqf")
    assert 'params ["_unit", ["_active", false]];' in code
    assert "if (!_active) then {[QGVAR(cancelCarryingPrompt), [_carriedObject, _player], _carriedObject]" in code


# ---------------------------------------------------------------- a medic who is out cold, and hearing

def test_the_capnograph_goes_off_the_screen_of_a_medic_who_is_out():
    code = read("emmaTick")
    rule = 'if (isNull _patient || {!alive _player} || {_player getVariable ["ACE_isUnconscious", false]}) exitWith {'
    assert code.count(rule) == 1
    assert code.index(rule) < code.index("cutRsc")


def test_muffled_hearing_goes_through_aces_own_list():
    code = read("obtundedTick")
    assert not re.search(r"\bfadeSound\b(?! of our own)", code)
    assert code.count("call ace_common_fnc_setHearingCapability;") == 3
    assert '["ACME_obtunded", 1, false,' in code        # taken off the list at the end


# ---------------------------------------------------------------- what he owns, when he respawns

KIT = '["rifle_a"],["launcher_a"],["pistol_a"],["uniform_a",[]],["vest_a",[["mag",2,30]]],["pack_a",[]],"helmet_a","glasses_a",[],["map","","","","watch","nvg_a"]'
BARE = '[],[],[],[],[],[],"","",[],["","","","","",""]'


def owns(setup, checks):
    code = source("acme_sked_ace/functions/fn_ownLoadout.sqf")
    code = code.split("*/", 1)[1]
    code = swap(code, [('getNumber (configFile >> "CfgGlasses" >> (_own select 7) >> "ACME_examGloves") == 1', '((_own select 7) find "gloves") == 0'),
                       ("if (isNull _unit) exitWith {_loadout};", ""), ("!isNull _cargo && ", "!(_cargo isEqualTo objNull) && "),
                       ("if (isNull _cargo) then", "if (_cargo isEqualTo objNull) then")])
    execute(f"""
        CBA_fnc_getLoadout = {{ _wears }};
        private _wears = [[{KIT}], [["x", 1]]]; private _inIt = [];
        ACME_fnc_carrierCargoSnapshot = {{ _inIt }}; ACME_fnc_equipmentCargoSnapshot = {{ ["read now"] }};
        private _own = {{ {code} }};
        {setup}
        private _got = [_patient, _wears] call _own;
        [count _got == 2, "not an extended loadout"] call _check;
        private _l = _got select 0;
        {checks}
    """)


def test_an_ordinary_kit_stays_as_it_is():
    owns("private _before = str _wears;", '[(str _got) isEqualTo _before && {(str _wears) isEqualTo _before}, "changed"] call _check;')


def test_undressed_on_a_litter_he_still_owns_his_kit():
    owns(f'_wears = [[{BARE}], []]; _patient setVariable ["acme_sked_gear", [[{KIT}], [[{KIT}], [["kept", 1]]], "name", []]];', f"""
        [_l isEqualTo [{KIT}], format ["kit %1", _l]] call _check;
        [(_got select 1) isEqualTo [["kept", 1]], "CBA's part"] call _check;
        _l set [0, []];
        [((_patient getVariable "acme_sked_gear") select 0 select 0) isEqualTo ["rifle_a"], "the kept copy was changed"] call _check;
    """)


def test_the_blanket_and_the_eye_shield_stay_with_the_body():
    owns("""
        (_wears select 0) set [4, ["ACME_HPMK_Worn_T2", [["mag", 2, 30]]]]; (_wears select 0) set [6, ""];
        ((_wears select 0) select 9) set [5, "ACME_EyeCover_Left"];
        _patient setVariable ["ACME_hpmk_stowed", ["vest_b", "helmet_b", "nvg_b"]];
    """, """
        [(_l select 4) isEqualTo ["vest_b", [["mag", 2, 30]]], "vest"] call _check;
        [(_l select 6) == "helmet_b" && {((_l select 9) select 5) == "nvg_b"}, "helmet and night vision"] call _check;
    """)


def test_wrapped_with_no_vest_of_his_own_he_owns_none():
    owns("""
        (_wears select 0) set [4, ["ACME_HPMK_Worn", [["mag", 2, 30]]]]; _patient setVariable ["ACME_hpmk_stowed", ["", "", ""]];
    """, """
        [(_l select 4) isEqualTo [], "the shell came along"] call _check;
        [(_l select 6) == "helmet_a" && {((_l select 9) select 5) == "nvg_a"}, "helmet and night vision"] call _check;
    """)


def json_list(names):
    return "[" + ", ".join(f'"{name}"' for name in names) + "]"


RECORDS = ["ACME_chestAccess_vestLoadout", "ACME_CS_vestLoadout", "ACME_headElev_vestLoadout"]
PARKED = '''(_wears select 0) set [4, []];
    _patient setVariable ["%s", ["vest_c", [["mag", 3, 30]]]]; _patient setVariable ["%sLive", true];
    _patient setVariable ["ACME_carrierCargo", missionNamespace];
    missionNamespace setVariable ["ACME_carrierSavedVar", "%s"]; missionNamespace setVariable ["ACME_carrierPatient", _patient];
    private _inIt = [["bandage"], [["mag", 12]], [], []];'''


@pytest.mark.parametrize("off", RECORDS)
def test_the_vest_beside_him_comes_with_what_is_in_it_now(off):
    parked = PARKED % (off, off, off)
    # the extended part has it already, and its own restore puts it on when the slot is empty
    owns(parked + f'_wears set [1, createHashMapFromArray [["ACME_equipment_v1", [1, [], [], [], ["{off}", "vest_c", ["now"]], []]]]];',
         '[(_l select 4) isEqualTo [], "in the plain part as well: refused, with all that is in the extended part"] call _check;'
         f'[((((_got select 1) get "ACME_equipment_v1") select 4) select 2) isEqualTo ["now"], "changed"] call _check;')
    # it could not be made in that moment: worn, with what is in it
    owns(parked + '_wears set [1, createHashMapFromArray [["ACME_equipment_v1", []]]];',
         '[(_l select 4) isEqualTo ["vest_c", [["bandage", 1], ["mag", 1, 12]]], format ["vest %1", _l select 4]] call _check;')
    # the one beside an earlier body of his is not his
    owns(parked + 'missionNamespace setVariable ["ACME_carrierPatient", _medic];', '[(_l select 4) isEqualTo ["vest_c", []], format ["vest %1", _l select 4]] call _check;')
    # its cargo is gone: an empty one
    owns(parked + '_patient setVariable ["ACME_carrierCargo", objNull];', '[(_l select 4) isEqualTo ["vest_c", []], format ["vest %1", _l select 4]] call _check;')


def test_strapped_in_with_the_vest_beside_him_its_contents_are_read_again():
    off = RECORDS[0]
    kept = f'[[{BARE.replace("[],[],[],[],[],[]", "[],[],[],[^uniform_a^,[]],[],[]", 1)}], [[], [["ACME_equipment_v1", [1, ["vial"], [], [], ["{off}", "vest_c", ["then"]], []]], ["other", 7]]], "name", []]'.replace("^", '"')
    owns(PARKED % (off, off, off) + f'private _k = {kept}; (_k select 1) set [0, _k select 0]; _patient setVariable ["acme_sked_gear", _k];', f"""
        private _e = (_got select 1) get "ACME_equipment_v1";
        [(_l select 4) isEqualTo [], "in the plain part"] call _check;
        [(_e select 4) isEqualTo ["{off}", "vest_c", ["read now"]], format ["carrier %1", _e select 4]] call _check;
        [(_e select 1) isEqualTo ["vial"] && {{((_got select 1) get "other") == 7}}, "the rest of it"] call _check;
        [((((_patient getVariable "acme_sked_gear") select 1 select 1 select 0 select 1) select 4) select 2) isEqualTo ["then"], "the kept copy was changed"] call _check;
    """)


@pytest.mark.parametrize("off", RECORDS)
def test_a_vest_record_without_cargo(off):
    owns(f'(_wears select 0) set [4, []]; _patient setVariable ["{off}", ["vest_c", [["mag", 1, 30]]]];',
         '[(_l select 4) isEqualTo ["vest_c", [["mag", 1, 30]]], "vest"] call _check;')
    owns(f'(_wears select 0) set [4, []]; _patient setVariable ["{off}", ["vest_c", []]]; _patient setVariable ["{off}Settled", true];',
         '[(_l select 4) isEqualTo [], "a vest that was given back already"] call _check;')


def test_the_uniform_he_wears_under_the_gloves_is_changed_back():
    owns('_patient setVariable ["ACME_examGloves_state", ["glasses_a", "uniform_own", "uniform_a", "blue"]];', '[((_l select 3) select 0) == "uniform_own", "uniform"] call _check;')
    owns('_patient setVariable ["ACME_examGloves_state", ["glasses_a", "", "", "blue"]];', '[((_l select 3) select 0) == "uniform_a", "uniform"] call _check;')
    owns('_patient setVariable ["ACME_examGloves_state", ["glasses_a", "uniform_own", "uniform_x", "blue"]];', '[((_l select 3) select 0) == "uniform_a", "changed since"] call _check;')


def test_the_carrier_beside_the_old_body_is_not_the_new_ones():
    code = read("registerRhythmLifecycleRuntime")
    assert code.index("_clearCopied forEach [") < code.index('"ACME_carrierCargo",') < code.index('"acme_sked_bearing"')
    assert '"acme_manualplatecarrier"] findIf {(_name find _x) == 0}' in code


@pytest.mark.parametrize("given,resets", [(False, 1), (True, 0)])
def test_a_respawn_begins_a_new_kit_once(given, resets):
    """ACE's Save Gear runs first and begins it; a second new kit gave up on his opened vials and the carrier beside him"""
    handler = between(read("registerSyringeLifecycleRuntime"), 'player addEventHandler ["Respawn", {', "\n    }];")
    handler = swap(handler, [("if (isNull _unit || {!local _unit}) exitWith {};", ""), ("!isNull _corpse && ", "true && ")])
    execute(f"""
        private _calls = 0;
        ACM_core_fnc_equipmentKitChanged = {{ _calls = _calls + 1; }}; ACME_fnc_resetPersonalMedicationKit = {{ }};
        _medic setVariable ["ACME_equipmentKitEpoch", 4]; _patient setVariable ["ACME_equipmentKitEpoch", {5 if given else 4}];
        [_patient, _medic] call {{ {handler} }};
        [_calls == {resets}, format ["%1 new kits", _calls]] call _check;
    """)


def test_the_weapons_of_a_converted_casualty_leave_the_carrier_beside_him_too():
    block = between(config("evacuation/XEH_postInit.sqf"), "if (GVAR(clearCasualtyLoadout)) then {", 'private _kept = +(_originalUnit getVariable ["acme_sked_gear", []]);')
    assert "private _carrier = [_originalUnit] call ACME_fnc_carrierInventoryGet;" in block and "{[_carrier] call _empty;}" in block
    assert "{[_x select 1] call _empty;} forEach everyContainer _container;" in block


def test_gloves_are_not_his_glasses_and_the_rifle_of_a_medic_with_a_bag_is_his():
    owns('(_wears select 0) set [7, "gloves_blue"]; _patient setVariable ["ACME_examGloves_facewear", "glasses_a"];'
         '(_wears select 0) set [0, []]; (_wears select 0) set [1, []]; _patient setVariable ["ACME_hang_savedWeaponSlots", [["rifle_a"], []]];',
         '[(_l select 7) == "glasses_a", "glasses"] call _check;'
         '[(_l select 0) isEqualTo ["rifle_a"] && {(_l select 1) isEqualTo []} && {(_l select 2) isEqualTo ["pistol_a"]}, "weapons"] call _check;')


def test_ace_and_the_reinforcement_hand_over_what_he_owns():
    assert "class ownLoadout {};" in config("acme_sked_ace/config.cpp")
    post = config("acme_sked_ace/XEH_postInit.sqf")
    handler = between(post, '["ace_respawn_saveGear", {', "}] call CBA_fnc_addEventHandler;")
    evacuation = config("evacuation/XEH_postInit.sqf")
    assert "[_originalUnit] call acme_sked_fnc_ownLoadout" in evacuation  # (without the litter addon: test_b451_review_fixes.py)
    assert "private _goggles = (_loadout select 0) select 7;" in evacuation and 'if (_goggles != "") then {_unit addGoggles _goggles;};' in evacuation
    execute(f"""
        acme_sked_fnc_ownLoadout = {{ _owns }};
        private _on = {{ {handler} }};
        _patient setVariable ["ace_respawn_unitGear", [[{BARE}], []]]; _patient setVariable ["ace_respawn_activeWeaponAndMuzzle", ["", "", ""]];
        private _owns = [[{KIT}], [["x", 1]]];
        [_patient] call _on;
        [(_patient getVariable "ace_respawn_unitGear") isEqualTo _owns, "ACE keeps the bare man"] call _check;
        [isNil {{_patient getVariable "ace_respawn_activeWeaponAndMuzzle"}}, "ACE selects no weapon"] call _check;
        _patient setVariable ["ace_respawn_activeWeaponAndMuzzle", ["rifle_a", "", ""]];
        [_patient] call _on;
        [!isNil {{_patient getVariable "ace_respawn_activeWeaponAndMuzzle"}}, "the weapon in his hands is forgotten"] call _check;
        [_medic] call _on;
        [isNil {{_medic getVariable "ace_respawn_unitGear"}}, "a kit was noted although ACE saves none"] call _check;
    """)


def test_the_first_kit_of_a_new_body_does_not_retire_a_record_of_the_old_one():
    """and while the cargo lies beside the old body nothing is cleared: EntityRespawned clears all of it at once"""
    code = "//" + between(source("core/functions/fnc_carrierKitChanged.sqf"), "// The first kit of a new body", "private _propVars")
    code = swap(code, [("isNull (_patient getVariable", "objNull isEqualTo (_patient getVariable"), ("nil, true]", '"gone"]'), ('["ACME_carrierRecordOf", nil]', '["ACME_carrierRecordOf", _patient]')])
    execute(f"""
        private _contexts = {json_list(RECORDS)};
        _patient setVariable ["ACME_chestAccess_vestLoadout", ["vest_c", []]];
        private _cleared = {{ (_patient getVariable ["ACME_chestAccess_vestLoadout", "gone"]) isEqualTo "gone" }};
        private _change = {{ {code} }};
        [] call _change; [!(call _cleared), "a kit changed in life lost the carrier record"] call _check;
        _patient setVariable ["ACME_carrierRecordOf", _patient];
        [] call _change; [!(call _cleared), "the same body lost the carrier record"] call _check;
        _patient setVariable ["ACME_carrierRecordOf", _medic]; _patient setVariable ["ACME_carrierCargo", _medic];
        [] call _change; [!(call _cleared), "cleared before EntityRespawned"] call _check;
        _patient setVariable ["ACME_carrierRecordOf", _medic]; _patient setVariable ["ACME_carrierCargo", objNull];
        [] call _change; [call _cleared, "a record without cargo is laid at the feet of the new body"] call _check;
    """)
    assert '_patient setVariable ["ACME_carrierRecordOf", _patient];' in between(read("registerManualPlateCarrierRuntime"), '["CAManBase", "Killed", {', "}] call CBA_fnc_addClassEventHandler;")
    assert '"ACME_carrierCargo", "ACME_carrierRecordOf",' in read("registerRhythmLifecycleRuntime")


def test_a_carrier_does_not_go_back_on_an_undressed_casualty_but_after_he_is_dressed():
    restore = read("chestAccessVestRestore")
    refuse = restore.index('if ((_patient getVariable ["acme_sked_gear", []]) isNotEqualTo []) exitWith {false};')
    assert restore.index("// Nothing is in custody.") < refuse < restore.index("// Never run two reverse lifts")
    lift = between(restore, "// (strapped and undressed during the lift: later, as above)", "exitWith {")
    assert 'acme_sked_gear' in lift and "carrierInventoryRestore" in lift
    head = read("headElevVestRestore")
    assert head.index('if ((_patient getVariable ["acme_sked_gear", []]) isNotEqualTo []) exitWith {false};') < head.index("ACME_fnc_carrierInventoryRestore")
    show = source("acme_sked_ace/functions/fn_gearShow.sqf")
    after = show[show.index('_patient setVariable ["acme_sked_gear", nil, true];'):]
    code = adapt(after[after.index("// A carrier that came off him"):])
    execute(f"""
        private _done = true; private _calls = []; private _maneuver = false;
        ACME_fnc_headElevVestRestore = {{ _calls pushBack "head"; }}; ACME_fnc_chestAccessManeuverActive = {{ _maneuver }};
        ACME_fnc_chestAccessVestRestore = {{ _calls pushBack [_this select 1, _this select 3]; }};
        private _dressed = {{ _calls = []; {code} }};
        [] call _dressed; [_calls isEqualTo ["head"], format ["nothing was off him: %1", _calls]] call _check;
        _patient setVariable ["ACME_chestAccess_vestLoadout", ["vest_c", []]];
        [] call _dressed; [_calls isEqualTo ["head", [true, "access"]], format ["at once: %1", _calls]] call _check;
        _maneuver = true;
        [] call _dressed; [_calls isEqualTo ["head", [false, "access"]], format ["not under CPR: %1", _calls]] call _check;
        _maneuver = false; _patient setVariable ["ACME_chestAccess_vestLoadoutSettled", true]; _patient setVariable ["ACME_CS_vestLoadout", ["vest_c", []]];
        [] call _dressed; [_calls isEqualTo ["head", [true, "chestseal"]], format ["the other record: %1", _calls]] call _check;
        _done = false; [] call _dressed; [_calls isEqualTo [], "his kit lies on the ground"] call _check;
    """)


@pytest.mark.parametrize("vest,parked,off,worn", [("", False, True, "vest_c"), ("vest_new", False, True, "vest_new"), ("", True, True, ""), ("", False, False, "")])
def test_a_kit_that_never_settles_still_gives_the_carrier(vest, parked, off, worn):
    code = between(read("persistenceRestoreExtended"), "private _off = ", "[_pfh] call CBA_fnc_removePerFrameHandler;")
    code = code[:code.rindex("};")]
    code = swap(code, [("isNull _cargo", "_cargo isEqualTo objNull"), ("_unit addVest (_off select 1);", "_worn = _off select 1;"), ("vestContainer _unit", '"in it"')]).replace("vest _unit", "_worn")
    entry = '[1, [], [], [], ["ACME_chestAccess_vestLoadout", "vest_c", [["native"], [], [], []]], []]' if off else "[1, [], [], [], [], []]"
    execute(f"""
        private _unit = _patient; private _worn = "{vest}"; private _parked = {str(parked).lower()}; private _filled = [];
        ACME_fnc_carrierCargoPopulate = {{ _filled = _this; }};
        private _pending = ["key", createHashMapFromArray [["ACME_equipment_v1", {entry}]]];
        private _off = {code}
        [_worn == "{worn}", format ["wears %1", _worn]] call _check;
        [(_filled isEqualTo ["in it", ["native"]]) isEqualTo {str(worn == "vest_c").lower()}, format ["filled %1", _filled]] call _check;
    """)


@pytest.mark.parametrize("own,returned", [(True, 1), (False, 0)])
def test_a_syringe_the_server_never_answered_for_does_not_keep_the_carrier(own, returned):
    code = swap(between(read("persistenceRestoreExtended"), '{vest _unit == ""}) then {\n                private _cargo = _unit getVariable [', "[_pfh] call"), [("isNull _cargo", "_cargo isEqualTo objNull")])
    code = namespace_public_arguments(code[:code.rindex("};", 0, code.rindex("};"))])
    execute(f"""
        private _unit = _patient; private _calls = []; private _off = ["ACME_CS_vestLoadout", "vest_c", []];
        ACME_fnc_carrierInventoryRestore = {{ _calls pushBack _this; true }};
        _patient setVariable ["ACME_CS_vestLoadout", ["vest_c", []]]; _patient setVariable ["ACME_carrierCargo", missionNamespace];
        missionNamespace setVariable ["ACME_carrierPatient", {"_patient" if own else "_medic"}]; missionNamespace setVariable ["ACME_carrierClosing", true];
        private _cargo = _unit getVariable [{code}
        [count _calls == {returned}, format ["%1 returns", count _calls]] call _check;
        [(missionNamespace getVariable "ACME_carrierClosing") isEqualTo {str(not own).lower()}, "nobody can reach what is in it"] call _check;
        [((_patient getVariable "ACME_CS_vestLoadout") isEqualTo []) isEqualTo {str(own).lower()}, "record"] call _check;
    """)
