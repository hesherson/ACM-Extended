#include "..\script_component.hpp"
/*
 * Author: Blue
 * Without its strap the tube of a surgical airway works loose when the casualty is carried or dragged, until somebody
 * straps it (Secure ...). Runs on the machine that has the casualty.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_airway_fnc_surgicalAirwayStrapWatch;
 *
 * Public: No
 */

params ["_patient"];

if (!local _patient) exitWith {
    [QGVAR(surgicalAirwayStrapWatch), [_patient], _patient] call CBA_fnc_targetEvent;
};
if (_patient getVariable [QGVAR(SurgicalAirway_Strap_PFH), -1] != -1) exitWith {};

private _PFH = [{
    params ["_args", "_idPFH"];
    _args params ["_patient"];

    // (on another machine now: it goes on there, ACME_fnc_ownerResumeWorkers)
    if (!local _patient || !(alive _patient) || _patient getVariable [QGVAR(SurgicalAirway_StrapSecure), false] || !(_patient getVariable [QGVAR(SurgicalAirway_State), false])) exitWith {
        _patient setVariable [QGVAR(SurgicalAirway_Strap_PFH), -1];
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    if (_patient getVariable [QGVAR(SurgicalAirway_TubeUnSecure), false]) exitWith {};

    if (([_patient] call ACEFUNC(common,isBeingCarried) && {random 1 < 0.7})
        || {[_patient] call ACEFUNC(common,isBeingDragged) && {random 1 < 0.5}}) then {
        _patient setVariable [QGVAR(SurgicalAirway_TubeUnSecure), true, true];
    };
}, 1, [_patient]] call CBA_fnc_addPerFrameHandler;

_patient setVariable [QGVAR(SurgicalAirway_Strap_PFH), _PFH];
