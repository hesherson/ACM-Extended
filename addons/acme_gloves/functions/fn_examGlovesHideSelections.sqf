// Hide the gloves of a unit's uniform where its maker gave them a selection of their own that can be painted (a hidden
// selection named for gloves, as "glove" on the TFL cold weather jackets): painted with no texture they are not drawn,
// and the nitrile gloves take the place of the hands. Returns what was hidden, [[index, texture], ...] ([] when the
// uniform has no such selection), which ACME_fnc_examGlovesOff paints back. Where the unit is local.
params ["_unit"];
private _vehicle = configFile >> "CfgVehicles" >> getText (configFile >> "CfgWeapons" >> uniform _unit >> "ItemInfo" >> "uniformClass");
private _textures = getObjectTextures _unit;
private _hidden = [];
{
    if (((toLowerANSI _x) find "glove") > -1 && {_forEachIndex < count _textures}) then {
        private _texture = _textures select _forEachIndex;
        if (_texture isNotEqualTo "") then {
            _hidden pushBack [_forEachIndex, _texture];
            _unit setObjectTextureGlobal [_forEachIndex, ""];
        };
    };
} forEach getArray (_vehicle >> "hiddenSelections");
_hidden
