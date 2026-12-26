#include "..\script_component.hpp"
/*
 * Author: Blue
 * Check if player can use BVM on patient.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 * 2: In Progress Check? <BOOL>
 *
 * Return Value:
 * Can use BVM? <BOOL>
 *
 * Example:
 * [player, cursorTarget] call ACM_breathing_fnc_canUseBVM;
 *
 * Public: No
 */

params ["_medic", "_patient", ["_inProgress", false]];
// Mechanical ventilation owns this native channel; disconnect it before switching to a hand bag.
if ((_patient getVariable [QGVAR(BVM_provider),objNull]) isEqualTo _patient) exitWith {false};

// B443c: his own reservation, where he is not bagging (his session here has ended), does not hold him back: a stop
// whose release did not reach the casualty's machine left him unable to start the BVM again ("sometimes i cannot
// initiate the BVM", 2026-12-13). The casualty's machine retires it when he asks again (ACME_fnc_resusCommit).
private _reservedBy = _patient getVariable [QGVAR(BVM_Medic), objNull];
private _ownStale = _reservedBy isEqualTo _medic && {local _medic}
    && {(missionNamespace getVariable [QGVAR(BVM_LocalSession), []]) isEqualTo []}
    && {!(missionNamespace getVariable [QEGVAR(core,ContinuousAction_Active), false])};
if (!_inProgress && {!_ownStale} && {[_reservedBy, _patient] call FUNC(bvmSessionValid)}) exitWith {
    false;
};

!(_patient call ACEFUNC(common,isAwake)) || (_patient call ACEFUNC(common,isAwake) && (_patient getVariable [QEGVAR(core,Lying_State), false]))
