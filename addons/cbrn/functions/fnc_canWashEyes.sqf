#include "..\script_component.hpp"
/*
 * Author: Blue
 * Check if eyes can be washed on patient.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_CBRN_fnc_canWashEyes;
 *
 * Public: No
 */

params ["_patient"];

// (washed once is enough until the gas gets into his eyes again: initHazardUnit)
private _unwashed = !(_patient getVariable [QGVAR(EyesWashed), false]);
if (_unwashed && {_patient getVariable [QGVAR(Chemical_CS_WasExposed), false]}) exitWith {true};
// (blind for good is only who has it set: nobody has before his first full heal)
if (_unwashed && {_patient getVariable [QGVAR(Chemical_Chlorine_WasExposed), false]} && {!(_patient getVariable [QGVAR(Chemical_Chlorine_Blindness), false])}) exitWith {true};
if (_unwashed && {_patient getVariable [QGVAR(Chemical_Lewisite_WasExposed), false]} && {!(_patient getVariable [QGVAR(Chemical_Lewisite_Blindness), false])}) exitWith {true};
if !(missionNamespace getVariable ["ACM_ophthalmology_enable", false]) exitWith {false};
if ((_patient getVariable ["ACM_ophthalmology_dustInjuryLight", 0]) > 0) exitWith {true};
if ((_patient getVariable ["ACM_ophthalmology_dustInjuryHeavy", 0]) > 0) exitWith {true};

false;
