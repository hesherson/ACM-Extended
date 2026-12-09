// Commit on the inventory owner so a recently acquired pack is immediately available.
params ["_player", "_item"];
if !([_player, _item] call acme_sked_fnc_canLayOutItem) exitWith {};
private _talon = _item == "ACME_TestZone_Talon";
private _xy = _player getRelPos [[1.7, 1.2] select _talon, 0];
private _feet = getPosASL _player;
([_xy, (_feet select 2) + 0.4, _player, objNull] call acme_sked_fnc_dragSupport) params ["_z", "_normal"];
private _at = [_xy select 0, _xy select 1, _z];
if (abs (_z - (_feet select 2)) > 1 || {lineIntersects [_feet vectorAdd [0,0,0.45], _at vectorAdd [0,0,0.45], _player]}) exitWith {
    ["Find a clear spot to place the litter."] call ace_common_fnc_displayTextStructured;
};
private _class = ["ACME_SKED_Open", "ACME_Talon_Folded"] select _talon;
private _litter = [_class, ASLToATL _at, getDir _player, _normal] call acme_sked_fnc_place;
if (isNull _litter) exitWith {["Litter placement failed."] call ace_common_fnc_displayTextStructured;};
// a folded Talon II comes out of the carry bag when there is none loose in the inventory (fn_talonBag.sqf)
private _bag = if (_item in items _player) then {""} else {secondaryWeapon _player};
private _before = {_x == _item} count items _player;
if (_bag != "") then {_player removeWeapon _bag} else {_player removeItem _item};
if ([({_x == _item} count items _player) != _before - 1, secondaryWeapon _player == _bag] select (_bag != "")) exitWith {
    deleteVehicle _litter;
    ["Litter placement failed."] call ace_common_fnc_displayTextStructured;
};
if (!isServer) then {[_player, "adoptPlacedLitter", _litter] call acme_sked_fnc_request;};
