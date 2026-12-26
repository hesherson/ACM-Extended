#include "..\script_component.hpp"
/*
 * Author: Blue
 * Goes on with what was running for a casualty on the machine that had them before (ACME_fnc_ownerResumeWorkers):
 * a surgical airway without its strap, and the recovery position.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_airway_fnc_resumeWorkers;
 *
 * Public: No
 */

params ["_patient"];

if (!local _patient || {!alive _patient}) exitWith {};

if (_patient getVariable [QGVAR(SurgicalAirway_State), false] && {!(_patient getVariable [QGVAR(SurgicalAirway_StrapSecure), false])}) then {
    [_patient] call FUNC(surgicalAirwayStrapWatch);
};

// Rolling him was under way on the other machine: called off, he can be rolled again. (One begun here has its watcher.)
private _pending = (_patient getVariable [QGVAR(RecoveryPosition_Pending), []]) param [0, ""];
private _watch = _patient getVariable ["ACME_recoveryWatch", ["", -1]];
if (_pending != "" && {(_watch select 0) != _pending || {CBA_missionTime - (_watch select 1) > 1}}) then {
    [objNull, _patient, false, true, "cancel", _pending] call FUNC(setRecoveryPosition);
};

// He lies in it: somebody has to notice when he no longer does.
if (_patient getVariable [QGVAR(RecoveryPosition_State), false]) then {
    [objNull, _patient] call FUNC(handleRecoveryPosition);
};
