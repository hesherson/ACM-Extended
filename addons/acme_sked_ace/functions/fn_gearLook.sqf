/*
 * How a unit's clothing looks, beyond what its loadout says: the texture and material on every hidden selection
 * of the uniform (the unit itself) and of the pack, and the unit insignia.
 * A loadout names only classes. Whatever a script put on the clothes afterwards is not in it, and taking the
 * uniform off throws it away: ACE Arsenal Extended texture options (boots, gloves, pants, sleeves and the like
 * are often switched this way, on one uniform class, by setObjectTextureGlobal), insignia, mission textures.
 * fn_gearHide.sqf keeps this with the loadout and fn_gearLookApply.sqf puts it back once the same uniform and
 * pack are worn again.
 * Arguments: 0: unit. Returns: [uniform, textures, materials, pack, pack textures, pack materials, insignia].
 */
params [["_unit", objNull, [objNull]]];
if (isNull _unit) exitWith {[]};
private _pack = unitBackpack _unit;
private _insignia = if (isNil "BIS_fnc_getUnitInsignia") then {""} else {[_unit] call BIS_fnc_getUnitInsignia};
if (isNil "_insignia" || {!(_insignia isEqualType "")}) then {_insignia = "";};
[
    uniform _unit,
    getObjectTextures _unit,
    getObjectMaterials _unit,
    backpack _unit,
    if (isNull _pack) then {[]} else {getObjectTextures _pack},
    if (isNull _pack) then {[]} else {getObjectMaterials _pack},
    _insignia
]
