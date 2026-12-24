/*
 * Server: a litter that was in a vehicle is no longer attached to it, and nobody unloaded it. Its place in the vehicle
 * is free again, and its straps, pole and casualty go back onto the litter, wherever that is now.
 * Arguments: 0: litter, 1: vehicle.
 */
params ["_litter", "_vehicle"];
if (!isServer || {isNull _litter}) exitWith {};
private _held = (_vehicle getVariable ["acme_sked_litters", []]) apply {if (_x isEqualTo _litter) then {objNull} else {_x}};
_vehicle setVariable ["acme_sked_litters", _held, true];
_litter setVariable ["acme_sked_inVehicle", nil, true];
_litter setVariable ["acme_sked_vehicleFrame", nil, true];
acme_sked_vehicleLitters = acme_sked_vehicleLitters - [_litter];
{
    if (!isNull _x) then {[_x, _litter, [0, 0, 0]] call acme_sked_fnc_attachInLitterFrame;};
} forEach (_litter getVariable ["acme_strap_arcs", []]);
if (!isNull (_litter getVariable ["acme_talon_pole", objNull])) then {[_litter, "transport"] call acme_sked_fnc_talonPole;};
private _patient = _litter getVariable ["acme_sked_patient", objNull];
if (!isNull _patient) then {[_patient, "reattach", [_patient, _litter]] call acme_sked_fnc_sendLocal;};
["vehicle lost", _litter, objNull, [typeOf _vehicle]] call acme_sked_fnc_traceTransport;
