/*
 * The vehicles near a litter that have a free place for it on their cabin floor (fn_vehicleLitterSpot.sqf), and
 * stand still on the ground or on a deck (fn_vehicleStands.sqf).
 * Arguments: 0: litter. Returns: array of vehicles.
 */
params ["_litter"];
// (a litter clamped on the wheeled carrier is lifted off first: fn_srvVehicleLitter.sqf refuses an attached one)
if (isNull _litter || {!isNull attachedTo _litter} || {getNumber (configOf _litter >> "acmeLitterExtraCrew") <= 0}) exitWith {[]};
private _kinds = missionNamespace getVariable ["acme_sked_vehicleLitterKinds", ["vtx_H60_base"]];
(nearestObjects [_litter, _kinds select {isClass (configFile >> "CfgVehicles" >> _x)}, 12]) select {
    alive _x && {[_x] call acme_sked_fnc_vehicleStands} && {([_x, _litter] call acme_sked_fnc_vehicleLitterSpot) isNotEqualTo []}
}
