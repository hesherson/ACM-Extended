// The twin of a unit's uniform without its gloves, for a uniform that is not described to ACE Arsenal Extended, or ""
// when there is none. Many packs ship a uniform twice, with gloves and without, as two models named alike
// ("x_g.p3d" and "x.p3d", "x_gloves.p3d" and "x.p3d") and painted alike. The twin is a uniform whose model is this
// one's with the gloves word taken out of its file name, and whose textures are the same (those of a selection named
// for gloves left aside). Only a uniform whose model file is named for gloves is looked up, so the list of all
// uniforms is read once at most, the first time one is worn.
params ["_unit"];
private _uniform = uniform _unit;
if (_uniform isEqualTo "") exitWith {""};
private _cache = missionNamespace getVariable "ACME_examGloves_twinCache";
if (isNil "_cache") then {_cache = createHashMap; ACME_examGloves_twinCache = _cache;};
if (_uniform in _cache) exitWith {_cache get _uniform};

private _modelOf = {
    params ["_class"];
    private _vehicle = configFile >> "CfgVehicles" >> getText (configFile >> "CfgWeapons" >> _class >> "ItemInfo" >> "uniformClass");
    private _model = toLowerANSI getText (_vehicle >> "model");
    if (_model select [0, 1] isEqualTo "\") then {_model = _model select [1];};
    if (_model select [count _model - 4] isEqualTo ".p3d") then {_model = _model select [0, count _model - 4];};
    _model
};
// the textures of a uniform, lower case, without those of selections named for gloves
private _paintOf = {
    params ["_class"];
    private _vehicle = configFile >> "CfgVehicles" >> getText (configFile >> "CfgWeapons" >> _class >> "ItemInfo" >> "uniformClass");
    private _names = getArray (_vehicle >> "hiddenSelections");
    private _paint = [];
    {
        if (((toLowerANSI (_names param [_forEachIndex, ""])) find "glove") < 0) then {_paint pushBack toLowerANSI _x;};
    } forEach getArray (_vehicle >> "hiddenSelectionsTextures");
    _paint
};

private _found = "";
private _model = [_uniform] call _modelOf;
private _slash = count _model - 1 - ((reverse _model) find "\");
private _folder = _model select [0, _slash];
private _file = _model select [_slash];
// the file name without its gloves word, when it has one
private _bare = "";
{
    _x params ["_word", "_atEnd"];
    // a word that counts only at the end of the name is looked for there ("tfl_g3_g" has "_g" twice)
    private _at = [_file find _word, count _file - count _word] select _atEnd;
    if (_at > 0 && {(_file select [_at, count _word]) isEqualTo _word}) exitWith {
        _bare = (_file select [0, _at]) + (_file select [_at + count _word]);
    };
} forEach [["_gloves", false], ["_gloved", false], ["_glove", false], ["gloves", false], ["_g", true]];
if (_bare isNotEqualTo "") then {
    private _wanted = _folder + _bare;
    private _models = missionNamespace getVariable "ACME_examGloves_uniformModels";
    if (isNil "_models") then {
        // every uniform that can be worn, by its model
        _models = createHashMap;
        {
            private _class = configName _x;
            ((_models getOrDefault [[_class] call _modelOf, [], true])) pushBack _class;
        } forEach ("getNumber (_x >> 'scope') > 0 && {isText (_x >> 'ItemInfo' >> 'uniformClass')}" configClasses (configFile >> "CfgWeapons"));
        ACME_examGloves_uniformModels = _models;
    };
    private _paint = [_uniform] call _paintOf;
    {
        if (([_x] call _paintOf) isEqualTo _paint) exitWith {_found = _x;};
    } forEach (_models getOrDefault [_wanted, []]);
};
_cache set [_uniform, _found];
_found
