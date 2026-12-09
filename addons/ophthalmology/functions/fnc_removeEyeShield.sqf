#include "..\script_component.hpp"
/*
 * Author: mavis
 * Remove Eye Shield action callback. The HMD slot is changed only where the patient is local.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Public: No
 */
params ["_medic", "_patient"];
if (isNull _patient) exitWith {};

[QGVAR(removeEyeShield), [_patient], _patient] call CBA_fnc_targetEvent;

[_patient, "activity", "%1 removed the eye shield", [[_medic] call ACEFUNC(common,getName)]] call ACEFUNC(medical_treatment,addToLog);
