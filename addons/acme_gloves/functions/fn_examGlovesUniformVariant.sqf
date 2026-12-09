// The variant of a unit's uniform without its gloves, by ACE Arsenal Extended (ACE AX) gear info, or "" when the
// uniform has no gloves option, is already without gloves, or ACE AX is not loaded.
// ACE AX describes a uniform by a model and a value for each of the model's options (CfgWeapons >> X >> XtdGearInfo or
// XtdGearInfos >> CfgWeapons >> X); the gloves option is the one whose name says so ("gloves" in most packs), and
// "without" is the value named or labeled none/off/no/bare/without.
params ["_unit"];
private _uniform = uniform _unit;
if (_uniform isEqualTo "" || {isNil "aceax_gearinfo_fnc_getConfigOptions"} || {isNil "aceax_gearinfo_fnc_getConfigModel"}) exitWith {""};
private _cache = missionNamespace getVariable "ACME_examGloves_variantCache";
if (isNil "_cache") then {_cache = createHashMap; ACME_examGloves_variantCache = _cache;};
if (_uniform in _cache) exitWith {_cache get _uniform};
private _found = "";
private _model = ["CfgWeapons", _uniform] call aceax_gearinfo_fnc_getConfigModel;
if (_model isNotEqualTo "") then {
    private _modelCfg = configFile >> "XtdGearModels" >> "CfgWeapons" >> _model;
    private _names = getArray (_modelCfg >> "options");
    private _g = _names findIf {(toLowerANSI _x) find "glove" > -1};
    if (_g < 0) exitWith {};
    private _values = ["CfgWeapons", _uniform, _model, _names] call aceax_gearinfo_fnc_getConfigOptions;
    private _option = _modelCfg >> (_names select _g);
    private _bare = ["none", "off", "no", "nogloves", "bare", "without", "false", "0"];
    private _isBare = {
        params ["_value"];
        private _label = toLowerANSI getText (_option >> _value >> "label");
        (toLowerANSI _value) in _bare || {_label in _bare} || {_label find "no glove" > -1} || {_label find "without" > -1}
            || {(toLowerANSI getText (_option >> _value >> "actionlabel")) find "remove" > -1}
    };
    if ([_values select _g] call _isBare) exitWith {};
    {
        if ([_x] call _isBare) exitWith {
            private _wanted = +_values;
            _wanted set [_g, _x];
            // searched here, not by aceax_gearinfo_fnc_findConfig: that reads aceax_arsenal_hiddenOptions for the
            // model and throws "_hiddenOption undefined" for a model without hidden options (in-game test, 2026-12-06)
            private _classes = ("true" configClasses (configFile >> "XtdGearInfos" >> "CfgWeapons")) apply {configName _x};
            _classes append (("isClass (_x >> 'XtdGearInfo')" configClasses (configFile >> "CfgWeapons")) apply {configName _x});
            {
                if (_x != _uniform
                    && {(["CfgWeapons", _x] call aceax_gearinfo_fnc_getConfigModel) isEqualTo _model}
                    && {(["CfgWeapons", _x, _model, _names] call aceax_gearinfo_fnc_getConfigOptions) isEqualTo _wanted}
                    && {getNumber (configFile >> "CfgWeapons" >> _x >> "scope") > 0}) exitWith {_found = _x;};
            } forEach _classes;
        };
    } forEach getArray (_option >> "values");
};
_cache set [_uniform, _found];
_found
