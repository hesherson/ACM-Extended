/*
 * v1.4.1.2: whether a vehicle stands still on something: the ground, a ship's deck, a pier, a roof. (Its height was
 * measured from the terrain or the sea bed, so on a deck or a roof a litter went neither in nor out, without a word.)
 * Arguments: 0: vehicle. Returns: bool.
 */
params ["_vehicle"];
if (isNull _vehicle || {abs (speed _vehicle) >= 4}) exitWith {false};
if (((getPosATL _vehicle) select 2) < 3) exitWith {true};
private _pos = getPosASL _vehicle;
private _floor = ([_pos, (_pos select 2) + 0.5, _vehicle, objNull] call acme_sked_fnc_dragSupport) select 0;
// (-0.6 is what is returned over open water)
_floor > -0.5 && {(_pos select 2) - _floor < 3}
