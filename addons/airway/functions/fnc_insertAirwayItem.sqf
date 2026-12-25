#include "..\script_component.hpp"
/*
 * Author: Blue
 * Attempt to insert airway item
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 * 2: Airway type <STRING>
 * 3: Second look after a colleague's turn <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorTarget, "OPA"] call ACM_airway_fnc_insertAirwayItem;
 *
 * Public: No
 */

params ["_medic", "_patient", "_type", ["_secondLook", false, [false]]];

if ((_patient getVariable ["ACME_lido_seizureState", ""]) == "active") exitWith {
    if (_medic == ACE_player) then {
        ["Cannot place an airway adjunct: the patient is actively seizing. Control the seizure first.", 2, ACE_player, 13] call ACEFUNC(common,displayTextStructured);
    };
    // (an AI medic uses one up only where the server makes AI medics need their items)
    if (!(_medic call ACEFUNC(common,isPlayer)) && {(missionNamespace getVariable [QACEGVAR(medical_ai,requireItems), 0]) == 0}) exitWith {};
    [_medic, ["ACME_OPA", "ACME_NPA", "ACME_IGel"] select ((["OPA", "NPA", "SGA"] find _type) max 0)] call ACEFUNC(common,addToInventory);
};

private _item = LLSTRING(OPA);
private _classname = "ACME_OPA";
private _airwayItem = _patient getVariable [QGVAR(AirwayItem_Oral), ""];

switch (_type) do {
    case "NPA": {
        _item = LLSTRING(NPA);
        _classname = "ACME_NPA";
        _airwayItem = _patient getVariable [QGVAR(AirwayItem_Nasal), ""];
    };
    case "SGA": {
        _item = LLSTRING(IGel);
        _classname = "ACME_IGel";
    };
    default {};
};

// NRB can coexist with OPA/NPA only. An i-gel needs a BVM or ventilator interface, so require the mask to be
// removed before the SGA is inserted. The treatment consumed the item before this callback, so return it here.
if (_type == "SGA" && {_patient getVariable ["ACME_nrb_on", false]}) exitWith {
    ["Remove the NRB before inserting an i-gel. Use BVM or ventilator support after placement.", 2.5, _medic] call ACEFUNC(common,displayTextStructured);
    [_medic, _classname] call ACEFUNC(common,addToInventory);
};

if (!(IS_UNCONSCIOUS(_patient)) && alive _patient) exitWith {
    private _hint = format [LLSTRING(Adjunct_Failed), _item];
    [format ["%1<br />%2", _hint, LLSTRING(Adjunct_Failed_Awake)], 2, _medic] call ACEFUNC(common,displayTextStructured);
    [_medic, _classname] call ACEFUNC(common,addToInventory);
};

if (_airwayItem != "") exitWith {
    [LSTRING(Adjunct_Already), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
    [_medic, _classname] call ACEFUNC(common,addToInventory);
};

if ((_patient getVariable [QGVAR(AirwayObstructionVomit_State), 0]) + (_patient getVariable [QGVAR(AirwayObstructionBlood_State), 0]) > 0) exitWith {
    private _hint = format [LLSTRING(Adjunct_Failed), _item];
    [format ["%1<br />%2", _hint, LLSTRING(CheckAirway_Obstruction)], 2, _medic] call ACEFUNC(common,displayTextStructured);
    [_medic, _classname] call ACEFUNC(common,addToInventory);
};

private _effectiveInflammation = (
    GET_AIRWAY_INFLAMMATION(_patient) +
    (_patient getVariable ["ACM_burns_AirwayInflammation",0])
) min 100;
if (_type == "SGA" && {_effectiveInflammation > AIRWAY_INFLAMMATION_THRESHOLD_SERIOUS}) exitWith {

    private _hint = format [LLSTRING(Adjunct_Failed), _item];
    [format ["%1<br />%2", _hint, LLSTRING(Adjunct_Failed_Inflammation)], 2, _medic] call ACEFUNC(common,displayTextStructured);
    [_medic, _classname] call ACEFUNC(common,addToInventory);
};

// One airway procedure at a time (ACME_fnc_airwayConflict), except when two medics start within the same moment: then
// both get here with a slot that still looks empty. By now each sees the other's work mark, so both machines agree on
// who goes first. The other one looks again when that medic is done, and gets his item back if the slot is taken.
(_patient getVariable ["ACME_airwayWork", []]) params [["_other", objNull, [objNull]], ["_work", "", [""]], ["_until", -1, [0]]];
private _otherFirst = !_secondLook && {!isNull _other} && {_other isNotEqualTo _medic} && {serverTime < _until} && {
    private _order = [netId _medic, netId _other];
    _order sort true;
    (_order select 0) == netId _other
};
if (_otherFirst) exitWith {
    [{
        if (!isNull (_this select 1)) then {_this call FUNC(insertAirwayItem);};
    }, [_medic, _patient, _type, true], (_until - serverTime) min 5] call CBA_fnc_waitAndExecute;
};

[format [LLSTRING(Adjunct_%1_Inserted), _item], 1.5, _medic] call ACEFUNC(common,displayTextStructured);
[_patient, _item] call ACEFUNC(medical_treatment,addToTriageCard);
[_patient, "activity", LSTRING(Adjunct_ActionLog), [[_medic, false, true] call ACEFUNC(common,getName), _item]] call ACEFUNC(medical_treatment,addToLog);

if (_type == "NPA") then {
    _patient setVariable [QGVAR(AirwayItem_Nasal), _type, true];
} else {
    _patient setVariable [QGVAR(AirwayItem_Oral), _type, true];
};
