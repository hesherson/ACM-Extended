/*
 * Litter action: take the litter, casualty and all, out of a vehicle's cabin (a timer, then the server does it).
 * It goes in with "Transfer" (fn_transferSelect.sqf).
 * Arguments: 0: player, 1: litter, 2: vehicle.
 */
params ["_player", "_litter", "_vehicle"];
[4, [_player, _litter, _vehicle], {
    (_this select 0) params ["_player", "_litter", "_vehicle"];
    [_player, "vehicleLitterOut", _litter, _vehicle] call acme_sked_fnc_request;
}, {}, "Unloading litter...", {
    (_this select 0) params ["_player", "_litter", "_vehicle"];
    !isNull _litter && {alive _vehicle} && {([_player, _vehicle] call acme_sked_fnc_vehicleGap) < 6}
        && {(_litter getVariable ["acme_sked_inVehicle", objNull]) isEqualTo _vehicle}
        && {[_vehicle] call acme_sked_fnc_vehicleStands}
}] call ace_common_fnc_progressBar;
