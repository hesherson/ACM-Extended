/*
 * Server: take the casualty out of the SKED. The casualty stays where they lie; the SKED, laid out and
 * empty, goes beside them (pulled out from under them).
 * Arguments: 0: SKED.
 */
params ["_litter", ["_getUp",false]];
if (!isServer || {isNull _litter}) exitWith {};
if ([_litter] call acme_sked_fnc_isFieldCot) exitWith {[_litter,false,_getUp] call acme_sked_fnc_srvRelease;};
private _pos = _litter modelToWorld [1.1, 0, 0];
private _dir = getDir _litter;
private _open = [getText (configOf _litter >> "acmeLitterOpen"), _pos, _dir] call acme_sked_fnc_place;
if (isNull _open) exitWith {};
if ([_litter] call acme_sked_fnc_carrierParked) then {
    private _cart = attachedTo _litter;
    _open attachTo [_cart,[0,0,-.1226],"rail_seat"];
    _open setDir (_dir-getDir _cart);
    _cart setVariable ["acme_cartLitter",_open,true];
};
[_litter, false, _getUp] call acme_sked_fnc_srvRelease;
deleteVehicle _litter;
