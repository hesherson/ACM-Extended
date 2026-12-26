"""B451: the interaction menu asks "can this be done?" some 1200 times a second for each casualty in reach.

The real check runs in SQF-VM; only config reading is adapted (a treatment's config is a HashMap here).
"""
import re

import pytest

from test_second_search_20261224 import source
from test_menu_death_lifecycle import execute


def can_treat():
    text = source("core/overrides/fnc_canTreat.sqf")
    text = text.replace('configFile >> "ace_medical_treatment_actions" >> _classname', "_classname call _entryOf")
    text = text.replace("isClass _entry", "(count _entry > 0)")
    text = re.sub(r'getText \(_entry >> ("\w+")\)', r'(_entry getOrDefault [\1, ""])', text)
    text = re.sub(r'getArray \(_entry >> ("\w+")\)', r"(_entry getOrDefault [\1, []])", text)
    text = re.sub(r'getNumber \(_entry >> ("\w+")\)', r"(_entry getOrDefault [\1, 0])", text)
    text = re.sub(r'\(_entry >> ("\w+")\) call _fnc_number', r"_entry getOrDefault [\1, 0]", text)
    text = text.replace("_items findAny (_memo select 9) != -1", "((_items findIf {_x in (_memo select 9)}) != -1)")
    text = text.replace("objectParent _x", "(_x getVariable ['vehicle', objNull])")
    text = re.sub(r"(item|magazine)Cargo _x", r"(_x getVariable ['\1s', []])", text)
    text = text.replace("_supplies arrayIntersect _supplies", "+_supplies")
    assert ">>" not in text.split("*/", 1)[1]
    return text


def memo():
    text = source("core/functions/fnc_treatmentMemo.sqf").split('hpp"', 1)[1]
    text = text.replace('_patient isKindOf "CAManBase"', "_isMan").replace("_medic isEqualTo player && {!isNull findDisplay 312}", "_zeus")
    text = text.replace("ACEFUNC(medical_treatment,isMedic)", "ace_medical_treatment_fnc_isMedic").replace("ACEFUNC(common,isSwimming)", "ace_common_fnc_isSwimming")
    text = text.replace("QGVAR(treatmentMemo)", '"ACM_core_treatmentMemo"').replace("GVAR(treatmentMemo)", "ACM_core_treatmentMemo")
    return text.replace("diag_frameNo", "_frameNo")


def run(entry, code):
    execute(f"""
        ACM_core_treatmentRecords = createHashMap; ACM_core_treatmentMemo = [-1];
        private _me = uiNamespace; private _him = profileNamespace;
        private _frameNo = 1; private _next = {{_frameNo = _frameNo + 1}};
        private _isMan = true; private _zeus = false; private _reads = 0; private _weaponChecks = 0;
        private _level = 1; private _holster = true; private _swims = false; private _lists = 0;
        private _inVehicle = false; private _inFacility = false; private _mine = []; private _his = ["kit"];
        ace_medical_treatment_allowSharedEquipment = 0;
        ace_medical_treatment_fnc_isMedic = {{params ["_u", ["_n", 1]]; _level >= _n}};
        ace_medical_treatment_fnc_canTreat_holsterCheck = {{_weaponChecks = _weaponChecks + 1; _holster}};
        ace_common_fnc_uniqueItems = {{_lists = _lists + 1; +([_his, _mine] select ((_this select 0) isEqualTo _me))}};
        ACME_fnc_carrierInventoryGet = {{objNull}};
        ace_medical_treatment_fnc_isInMedicalVehicle = {{_inVehicle}};
        ace_medical_treatment_fnc_isInMedicalFacility = {{_inFacility}};
        ace_common_fnc_isSwimming = {{_swims}};
        TST_setting = 0; TST_condition = {{true}};
        private _entryOf = {{_reads = _reads + 1; if (_this == "Nothing") exitWith {{createHashMap}}; createHashMapFromArray {entry}}};
        ACM_core_fnc_treatmentMemo = {{{memo()}}};
        private _can = {{{can_treat()}}};
        // each question in a frame of its own, as when a player opens the menu again
        private _ask = {{call _next; [_me, _him, "head", "Thing"] call _can}};
        {code}
    """)


PLAIN = '[["allowedSelections", ["Head", "Body"]], ["medicRequired", 1]]'


def test_the_config_is_read_once():
    run(PLAIN, """
        [call _ask, "allowed"] call _check;
        for "_i" from 1 to 20 do {call _ask};
        [_reads == 1, "read again"] call _check;
        [!([_me, _him, "head", "Nothing"] call _can), "a treatment that is not there"] call _check;
    """)


def test_no_answer_is_older_than_the_frame():
    run('[["allowedSelections", ["All"]], ["medicRequired", "TST_setting"], ["items", ["kit"]], ["condition", "_medic isEqualTo _me && {_open}"]]', """
        private _open = true;
        [call _ask, "allowed"] call _check;
        _open = false; [!(call _ask), "the condition"] call _check; _open = true;
        TST_setting = 2; [!(call _ask), "the training setting"] call _check; TST_setting = 0;
        _his = []; [!(call _ask), "the items"] call _check;
        _mine = ["other", "kit"]; [call _ask, "the medic's own"] call _check; _mine = []; _his = ["kit"];
        ace_medical_treatment_allowSharedEquipment = 2; [!(call _ask), "the casualty's things are not shared"] call _check; ace_medical_treatment_allowSharedEquipment = 0;
        _holster = false; [!(call _ask), "the weapon"] call _check; _holster = true;
        _swims = true; [!(call _ask), "in water"] call _check; _swims = false;
        _isMan = false; [!(call _ask), "not a person"] call _check; _isMan = true;
        [call _ask, "allowed again"] call _check;
    """)


def test_all_parts_of_one_frame_share_what_does_not_depend_on_the_part():
    run('[["allowedSelections", ["All"]], ["items", ["kit"]], ["condition", "_asked = _asked + 1; _bodyPart != ""body"""]]', """
        private _asked = 0;
        private _parts = ["head", "body", "leftarm", "rightarm", "leftleg", "rightleg"];
        [(_parts apply {[_me, _him, _x, "Thing"] call _can}) isEqualTo [true, false, true, true, true, true], "the condition is asked for each part"] call _check;
        [_asked == 6 && {_weaponChecks == 1} && {_lists == 2}, str [_asked, _weaponChecks, _lists]] call _check;
        [[_me, _him, "head", "Other"] call _can, "another treatment"] call _check;
        [_lists == 2 && {_weaponChecks == 1}, "the same supplies and weapon check"] call _check;
        // someone else in the same frame is looked at on his own
        [!([_me, _me, "head", "Thing"] call _can), "himself is not allowed here"] call _check;
        _his = []; call _next; _asked = 0;
        [(_parts findIf {[_me, _him, _x, "Thing"] call _can}) == -1 && {_asked == 0}, "without the item no condition is asked"] call _check;
    """)


def test_a_condition_can_be_the_name_of_a_function_or_a_setting():
    run('[["allowedSelections", ["All"]], ["condition", "TST_condition"]]', """
        [call _ask, "function"] call _check;
        TST_condition = {(_this select 2) == "body"};
        [!(call _ask), "a function looked up live, with the four arguments"] call _check;
        TST_condition = false; [!(call _ask), "setting off"] call _check;
        TST_condition = true; [call _ask, "setting on"] call _check;
        TST_condition = {}; [call _ask, "an empty function asks for nothing"] call _check;
    """)
    run('[["allowedSelections", ["All"]], ["condition", "true"]]', '[call _ask, "the word true"] call _check;')
    run('[["allowedSelections", ["All"]], ["condition", "false"]]', '[!(call _ask), "the word false"] call _check;')


def test_only_the_named_body_parts():
    run(PLAIN, """
        [[_me, _him, "body", "Thing"] call _can, "body"] call _check;
        [!([_me, _him, "leftarm", "Thing"] call _can), "arm"] call _check;
    """)


@pytest.mark.parametrize("value,level,allowed", [(0, 2, False), (1, 0, True), (2, 1, False), (2, 2, True)])
def test_treating_oneself(value, level, allowed):
    run(f'[["allowedSelections", ["All"]], ["allowSelfTreatment", {value}]]', f"""
        _level = {level};
        call _next; [([_me, _me, "head", "Thing"] call _can) isEqualTo {str(allowed).lower()}, "self"] call _check;
        [call _ask, "another"] call _check;
    """)


@pytest.mark.parametrize("place,vehicle,facility,allowed", [
    (0, False, False, True), (1, True, False, True), (1, False, True, False), (2, False, True, True),
    (2, True, False, False), (3, True, False, True), (3, False, True, True), (3, False, False, False), (4, True, True, False)])
def test_places(place, vehicle, facility, allowed):
    run(f'[["allowedSelections", ["All"]], ["treatmentLocations", {place}]]', f"""
        _inVehicle = {str(vehicle).lower()}; _inFacility = {str(facility).lower()};
        [(call _ask) isEqualTo {str(allowed).lower()}, "place"] call _check;
    """)


def test_zeus_needs_no_training_or_items():
    run('[["allowedSelections", ["All"]], ["medicRequired", 2], ["items", ["kit"]]]', """
        _his = []; [!(call _ask), "a medic"] call _check;
        _zeus = true; [call _ask, "zeus"] call _check;
    """)


def test_procedure_rules_come_from_one_table():
    text = source("acm_extended/functions/fn_procedureActionAllowed.sqf")
    execute(f"""
        missionNamespace setVariable ["ACME_procedureActionPolicies", nil];
        private _asked = [];
        ACME_fnc_procedureAllowed = {{_asked pushBack [_this select 1, _this select 2]; false}};
        private _rule = {{{text}}};
        [["m", "FieldDressing"] call _rule, "an ordinary treatment"] call _check;
        [_asked isEqualTo [], "asked for nothing"] call _check;
        {{["m", _x] call _rule}} forEach ["ACME_IntubateStart", "acme_extubate", "ACME_InsertChestTube", "ACME_CloseIncision",
            "ACME_VentOpenPatient", "ACME_ConnectETVent", "ACME_PerformNARSPEAR", "ACME_PushDoseEpi", "ACME_OsmoBolus_Mannitol",
            "ACME_SyringeKit_DrawPatient", "ACME_PerformThoracostomy"];
        [_asked isEqualTo [["intubation", false], ["intubation", true], ["chestTube", false], ["thoracostomy", true], ["ventilator", true],
            ["ventilator", false], ["ncd", false], ["pushDoseEpi", false], ["htsBolus", false], ["medicationPreparation", false],
            ["thoracostomy", false]], str _asked] call _check;
    """)
