// Change a unit's uniform to another class keeping what is in it and how it is painted (the ACE AX variant without
// gloves, and back). Where the unit is local.
params ["_unit", "_class"];
if (!local _unit || {_class isEqualTo ""} || {uniform _unit isEqualTo _class}) exitWith {false};
private _container = uniformContainer _unit;
private _weapons = weaponsItemsCargo _container;
private _magazines = magazinesAmmoCargo _container;
private _items = itemCargo _container;
private _backpacks = backpackCargo _container;
private _textures = getObjectTextures _unit;
private _insignia = _unit getVariable ["BIS_fnc_setUnitInsignia_class", ""];
_unit forceAddUniform _class;
if (uniform _unit isNotEqualTo _class) exitWith {false};
_container = uniformContainer _unit;
{_container addWeaponWithAttachmentsCargoGlobal [_x, 1]} forEach _weapons;
{_container addMagazineAmmoCargo [_x select 0, 1, _x select 1]} forEach _magazines;
{_container addItemCargoGlobal [_x, 1]} forEach _items;
{_container addBackpackCargoGlobal [_x, 1]} forEach _backpacks;
// the uniform's painted selections (ACE AX texture options, a mission's retexture), where the variant has them too.
// Painted at once, next frame and a second later: on a fresh uniform model the first may not stick (found for the
// casualty undress and redress, acme_sked_fnc_gearLookApply).
private _paint = {
    params ["_unit", "_class", "_textures"];
    if (uniform _unit isNotEqualTo _class) exitWith {};
    private _now = getObjectTextures _unit;
    if (count _now != count _textures) exitWith {};
    {
        if (_x isNotEqualTo (_now select _forEachIndex) && {_x isNotEqualTo ""}) then {_unit setObjectTextureGlobal [_forEachIndex, _x];};
    } forEach _textures;
};
[_unit, _class, _textures] call _paint;
[_paint, [_unit, _class, _textures]] call CBA_fnc_execNextFrame;
[_paint, [_unit, _class, _textures], 1] call CBA_fnc_waitAndExecute;
if (_insignia isNotEqualTo "") then {[_unit, ""] call BIS_fnc_setUnitInsignia; [_unit, _insignia] call BIS_fnc_setUnitInsignia;};
true
