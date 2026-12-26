#include "..\script_component.hpp"
/*
 * The critical phase before an arrest has been passed (CriticalVitals_Passed): once he has a pulse again, and is out of
 * that phase, for 15 to 30 s, the mark comes off, and the next failure of his heart has its critical phase again.
 * Waited for on the casualty's own machine; a machine that takes him over waits anew (ACME_fnc_ownerRegister): when the
 * old one had left the game, the mark stayed on for good and he arrested without any warning.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_core_fnc_clearCriticalPassed;
 *
 * Public: No
 */

params ["_patient"];

// (a machine that takes him over asks several times)
if (_patient getVariable [QGVAR(CriticalVitals_PassedWait), false]) exitWith {};
_patient setVariable [QGVAR(CriticalVitals_PassedWait), true];

[{
    params ["_patient", "_time"];

    isNull _patient || {!local _patient} || {!(IN_CRITICAL_STATE(_patient)) && {!(IN_CRDC_ARRST(_patient))} && {_time < CBA_missionTime}};
}, {
    params ["_patient"];

    if (isNull _patient) exitWith {};
    _patient setVariable [QGVAR(CriticalVitals_PassedWait), false];
    if (local _patient && {alive _patient} && {_patient getVariable [QGVAR(CriticalVitals_Passed), false]}) then {
        _patient setVariable [QGVAR(CriticalVitals_Passed), false, true];
    };
}, [_patient, (CBA_missionTime + (15 + (random 15)))], 3600, {
    params ["_patient"];

    if (!isNull _patient) then {_patient setVariable [QGVAR(CriticalVitals_PassedWait), false];};
}] call CBA_fnc_waitUntilAndExecute;
