#include "..\script_component.hpp"
/*
 * Author: mavis
 * Owner-local natural clearance of eye irritation (dust, rotor wash and blast debris).
 * Tears wash light irritation out within a minute or two; a heavy foreign body clears slowly and
 * eyewash still clears everything at once. Called once a second by the ocular worker in XEH_postInit.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Public: No
 */
params ["_patient"];
if (isNull _patient || {!local _patient} || {!alive _patient}) exitWith {};

private _light = _patient getVariable [QGVAR(dustInjuryLight), 0];
private _heavy = _patient getVariable [QGVAR(dustInjuryHeavy), 0];
if (_light <= 0 && {_heavy <= 0}) exitWith {_patient setVariable [QGVAR(dustLastTick), nil];};

private _now = CBA_missionTime;
private _last = _patient getVariable [QGVAR(dustLastTick), _now - 1];
private _dt = ((_now - _last) max 0) min 5;
_patient setVariable [QGVAR(dustLastTick), _now];

// dustClearMinutes is the time for the worst light irritation (5) to clear. Heavy takes five times as long.
private _lightRate = 5 / (((missionNamespace getVariable [QGVAR(dustClearMinutes), 2]) max 0.1) * 60);
private _heavyRate = _lightRate / 5;

{
    _x params ["_name", "_value", "_rate"];
    if (_value > 0) then {
        private _next = (_value - (_rate * _dt)) max 0;
        if (_next <= 0.01) then {
            // The end value is always sent exactly so every machine sees the eye as clear.
            _patient setVariable [_name, 0, true];
        } else {
            [_patient, _name, _next, 0.25, 5] call ACME_fnc_setVarNetApprox;
        };
    };
} forEach [
    [QGVAR(dustInjuryLight), _light, _lightRate],
    [QGVAR(dustInjuryHeavy), _heavy, _heavyRate]
];
