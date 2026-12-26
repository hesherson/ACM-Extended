#include "..\script_component.hpp"
/*
 * Author: Blue
 * Goes on with the chemical exposure of a casualty who was on another machine (ACME_fnc_ownerResumeWorkers). The numbers of
 * that machine's handlers are public, so here they read as "runs already": the agent then stayed in him for good.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_CBRN_fnc_resumeHazards;
 *
 * Public: No
 */

params ["_patient"];

if (!local _patient || {!alive _patient}) exitWith {};

// (what is started here signs in with its own number: nothing to do when that is still running)
private _own = _patient getVariable [QGVAR(LocalHandlers), []];
private _cough = _patient getVariable [QGVAR(CoughPFH), -1];
if (_cough != -1 && {!(_cough in _own)}) then {_patient setVariable [QGVAR(CoughPFH), -1, true];};

{
    private _key = format ["ACM_CBRN_%1_PFH", toLower _x];
    private _number = _patient getVariable [_key, -1];
    if (_number != -1 && {!(_number in _own)}) then {
        _patient setVariable [_key, -1, true];
        [_patient, _x] call FUNC(initHazardUnit);
    };
    if (_number == -1) then {
        // He has been here before, and it ended on another machine: what this one still holds of it is over too.
        private _agent = toLower _x;
        {_patient setVariable [format ["ACM_CBRN_%1_%2", _agent, _x], false];} forEach ["Contaminated_State", "Exposed_State", "Exposed_External_State"];
    };
} forEach GVAR(HazardType_Array);
