#include "..\script_component.hpp"
// Sample actual wash at the eyes. ACE's effect event contains a cause, but no aircraft.
params ["_unit", ["_radius", 15]];
private _strength = 0;
if (alive _unit && {goggles _unit == ""} && {isNull objectParent _unit || {isTurnedOut _unit}}
    && {getNumber (configFile >> "CfgWeapons" >> headgear _unit >> "ACE_Protection") < 1}) then {
    {
        if (isEngineOn _x && {!unitIsUAV _x}) then {
            _strength = _strength max (1 - (_unit distance _x) / _radius);
        };
    } forEach (_unit nearEntities [["Helicopter"], _radius]);
};
if (_strength <= 0) exitWith {
    _unit setVariable [QGVAR(rotorExposure), nil];
    [false, 0]
};
private _now = CBA_missionTime;
(_unit getVariable [QGVAR(rotorExposure), [_now, _now]]) params ["_start", "_last"];
// ACE samples once per second. A gap also breaks exposure on a vehicle/controlled-unit switch.
if (_now - _last > 2 || {_now < _last}) then {_start = _now;};
_unit setVariable [QGVAR(rotorExposure), [_start, _now]];
if (_now - _start < 6) exitWith {[false, 0]};
[true, _strength]
