#include "..\script_component.hpp"
/*
 * Author: INFERNO
 * Clears infection state on full heal.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_infection_fnc_fullHealLocal;
 *
 * Public: No
 */

params ["_patient"];

[_patient] call FUNC(resetVariables);
// A full heal is a clean slate, so an antibiotic course does not carry over. Natural healing keeps it.
if (local _patient) then {_patient setVariable [QGVAR(Antibiotic_CourseUntil), -1, true];};
