#include "..\script_component.hpp"
/*
 * Author: Blue
 * Remove medication from medication array.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 * 1: Target Medication <STRING>
 * 2: Remove Amount <NUMBER>
 * 3: Match the medication type instead of the classname <BOOL> (default: false)
 *
 * Return Value:
 * Medication Adjustment Array <ARRAY<ARRAY>>
 *
 * Example:
 * [player, "Overdose_Opioid", 1] call ACM_circulation_fnc_removeMedicationAdjustment;
 *
 * Public: No
 */

params ["_patient", "_targetMedication", ["_amount", 0], ["_matchType", false]];

private _medicationArray = _patient getVariable [VAR_MEDICATIONS, []];
private _returnedMedication = [];
private _found = 0;

{
    private _key = _x select 0;
    if (_matchType) then {
        _key = if (count _x > 13) then {_x select 13} else {
            getText (configFile >> "ACM_Medication" >> "Medications" >> _key >> "medicationType")
        };
    };
    if (_key == _targetMedication) then {
        _returnedMedication pushBack (_medicationArray deleteAt _forEachIndex);
        _found = _found + 1;
        if (_amount != 0 && _found >= _amount) then {
            break;
        };
    };
} forEachReversed _medicationArray;

_patient setVariable [VAR_MEDICATIONS, _medicationArray, true];

_returnedMedication;
