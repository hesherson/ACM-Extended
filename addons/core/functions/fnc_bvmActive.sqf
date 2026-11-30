#include "..\script_component.hpp"
/*
 * Author: Blue
 * Return if patient has active BVM
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * 1: Include mechanical ventilation <BOOL> (default true)
 *
 * Return Value:
 * Is BVM being used on unit <BOOL>
 *
 * Example:
 * [player] call ACM_core_fnc_bvmActive;
 *
 * Public: No
 */

params ["_patient", ["_includeMechanical", true]];

private _provider = _patient getVariable [QEGVAR(breathing,BVM_provider),objNull];
// Mechanical ventilation uses the unconscious patient as its native provider sentinel.
if (_provider isEqualTo _patient) exitWith {_includeMechanical && {alive _provider}};
alive _provider && {!(_provider getVariable ["ACE_isUnconscious",false])}
