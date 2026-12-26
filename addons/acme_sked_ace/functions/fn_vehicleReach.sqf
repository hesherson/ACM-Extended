/*
 * Whether somebody stands near enough to a vehicle to put a casualty into it: within 10 m of its middle, or at most 3 m
 * from its hull and 10 m from its long axis. (The middle of a V-44 or a transport plane is more than 10 m from its own
 * ramp; under the tip of a wing nobody gets in.)
 * Arguments: 0: unit or litter, 1: vehicle. Returns: BOOL.
 */
params ["_unit", "_vehicle"];
if (isNull _unit || {isNull _vehicle}) exitWith {false};
if (_unit distance _vehicle <= 10) exitWith {true};
private _at = _vehicle worldToModel (ASLToAGL (getPosASL _unit));
abs (_at select 0) <= 10 && {([_unit, _vehicle] call acme_sked_fnc_vehicleGap) <= 3}
