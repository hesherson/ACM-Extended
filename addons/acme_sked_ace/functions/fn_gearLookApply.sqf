/*
 * Where the unit is local: put back how its clothing looked when it was undressed (fn_gearLook.sqf), on the
 * uniform and on the pack, each only while the unit wears that same class again.
 * It is done at once, again the next frame and again a second later. A uniform that has just gone on is not
 * always on the model in the same frame, and on other machines the change of uniform can arrive after the
 * textures and reset them to the class defaults. A uniform whose boots or gloves are texture options then shows
 * its defaults, which on some uniforms leave the boots selection empty: the casualty came back without feet.
 * Arguments: 0: unit, 1: what fn_gearLook.sqf gave, 2: pass (internal, default 0).
 */
params [["_unit", objNull, [objNull]], ["_look", [], [[]]], ["_pass", 0]];
if (isNull _unit || {!local _unit} || {_look isEqualTo []}) exitWith {};
_look params [["_uni", ""], ["_tex", []], ["_mat", []], ["_bag", ""], ["_bagTex", []], ["_bagMat", []], ["_insignia", ""]];
private _put = {
    params ["_target", "_textures", "_materials"];
    {if (_x isEqualType "" && {_x != ""}) then {_target setObjectMaterialGlobal [_forEachIndex, _x];};} forEach _materials;
    {if (_x isEqualType "") then {_target setObjectTextureGlobal [_forEachIndex, _x];};} forEach _textures;
};
if (_uni != "" && {(uniform _unit) == _uni}) then {
    [_unit, _tex, _mat] call _put;
    // (the insignia function skips a unit it believes already wears that patch: forget it first)
    // (only on a uniform that has an insignia selection: on others the engine logs "Invalid selection")
    private _uniClass = getText (configFile >> "CfgWeapons" >> _uni >> "ItemInfo" >> "uniformClass");
    private _hasPatch = "insignia" in ((getArray (configFile >> "CfgVehicles" >> _uniClass >> "hiddenSelections")) apply {toLowerANSI _x});
    if (_pass > 0 && {_hasPatch} && {_insignia != ""} && {!isNil "BIS_fnc_setUnitInsignia"}) then {
        [_unit, ""] call BIS_fnc_setUnitInsignia;
        [_unit, _insignia] call BIS_fnc_setUnitInsignia;
    };
};
private _pack = unitBackpack _unit;
if (_bag != "" && {!isNull _pack} && {(backpack _unit) == _bag}) then {[_pack, _bagTex, _bagMat] call _put;};
if (_pass == 0) then {
    [{_this call acme_sked_fnc_gearLookApply}, [_unit, _look, 1]] call CBA_fnc_execNextFrame;
    [{_this call acme_sked_fnc_gearLookApply}, [_unit, _look, 2], 1] call CBA_fnc_waitAndExecute;
};
