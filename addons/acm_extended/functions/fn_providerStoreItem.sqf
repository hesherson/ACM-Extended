/* Put one item on a provider. A soldier past the game's carry limit (any heavy kit, and the Testing Zone starting
 * kit) used to be refused even with room in his bags, so only real container room counts here: the normal add with
 * the soldier's max load ignored, then straight into the first worn uniform, vest or backpack that has room.
 * With _allowGround the item is left at the provider's feet when nothing worn has room.
 * Returns "carried", "ground" or "" when it could not be placed. Proven by readback, never by a cached count. */
params [["_unit",objNull,[objNull]],["_class","",[""]],["_allowGround",false,[false]]];
if (isNull _unit || {!local _unit} || {_class == ""}) exitWith {""};
private _count = {
    params ["_unit","_class"];
    {_x == _class} count ((uniformItems _unit) + (vestItems _unit) + (backpackItems _unit))
};
private _before = [_unit,_class] call _count;
// As in the inventory ledger: ignore the soldier's own max load, never a container's real capacity.
if (_unit canAdd [_class,1,true]) then {_unit addItem _class;};
if (([_unit,_class] call _count) > _before) exitWith {"carried"};
{
    if (!isNull _x && {_x canAdd _class}) exitWith {_x addItemCargoGlobal [_class,1];};
} forEach [uniformContainer _unit, vestContainer _unit, backpackContainer _unit];
if (([_unit,_class] call _count) > _before) exitWith {"carried"};
if (!_allowGround) exitWith {""};
// One pile per spot: parts returned together land in the same ground holder.
private _holder = _unit getVariable ["ACME_storeGroundHolder",objNull];
if (isNull _holder || {_holder distance _unit > 1.5}) then {
    _holder = createVehicle ["GroundWeaponHolder", getPosATL _unit, [], 0, "CAN_COLLIDE"];
    _unit setVariable ["ACME_storeGroundHolder",_holder];
};
if (isNull _holder) exitWith {""};
_holder addItemCargoGlobal [_class,1];
"ground"
