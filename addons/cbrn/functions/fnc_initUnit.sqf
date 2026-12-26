#include "..\script_component.hpp"
/*
 * Author: Blue
 * Init unit. (LOCAL)
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_CBRN_fnc_initUnit;
 *
 * Public: No
 */

params ["_patient"];

// Runs on every machine, and again on each one that joins later: nothing public here. It switched every detector off, and every
// muted alarm on again, whenever somebody joined. (Off is what everybody assumes; the alarm is on until he mutes it.)
if (isNil {_patient getVariable QGVAR(Detector_Alarm_State)}) then {
    _patient setVariable [QGVAR(Detector_Alarm_State), true];
};
