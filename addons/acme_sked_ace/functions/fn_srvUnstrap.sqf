/*
 * Server: take the casualty out of the SKED. The casualty stays where they lie; the SKED, laid out and
 * empty, goes beside them (pulled out from under them).
 * Arguments: 0: SKED.
 */
params ["_litter", ["_getUp",false]];
if (!isServer || {isNull _litter}) exitWith {};
if ([_litter] call acme_sked_fnc_isFieldCot) exitWith {[_litter,false,_getUp] call acme_sked_fnc_srvRelease;};
// v1.4.1.2: in a vehicle or hanging on a rescue hoist (its casualty was deleted or left the game: nobody can unstrap him
// there) the empty litter was laid out 1.1 m beside it, in the air, and fell. It goes into that vehicle, packed.
// (acme_hoistRoot: it hangs, fn_hoistFrame.sqf; only linked to the hook, it still lies on the ground)
private _vehicle = _litter getVariable ["acme_sked_inVehicle", objNull];
if (isNull _vehicle && {!isNull (_litter getVariable ["acme_hoistRoot", objNull])}) then {
    _vehicle = (_litter getVariable ["acme_hoistHook", objNull]) getVariable ["vtx_uh60_hoist_heli", objNull];
};
if (alive _vehicle) exitWith {
    _vehicle addItemCargoGlobal [["ACME_SKED_Item", "ACME_TestZone_Talon"] select (_litter isKindOf "ACME_Talon_Occupied"), 1];
    [_litter, false, _getUp] call acme_sked_fnc_srvRelease;
    deleteVehicle _litter;
};
private _pos = _litter modelToWorld [1.1, 0, 0];
private _dir = getDir _litter;
private _open = [getText (configOf _litter >> "acmeLitterOpen"), _pos, _dir] call acme_sked_fnc_place;
if (isNull _open) exitWith {};
if ([_litter] call acme_sked_fnc_carrierParked) then {
    private _cart = [_litter] call acme_sked_fnc_holder;
    [_cart,_open] call acme_sked_fnc_carrierMount;
};
[_litter,"swap",objNull,_open] call acme_sked_fnc_talonPole;
[_litter, false, _getUp] call acme_sked_fnc_srvRelease;
deleteVehicle _litter;
