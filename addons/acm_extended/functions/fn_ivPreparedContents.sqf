// Presentation data only. Preserve capacity when a partially used physical set returns to a hook.
params ["_set"];
private _contents = [];
private _packed = if ((_set param [8,""]) == "poleRecovered") then {(_set param [13,[]]) param [0,[]]} else {[]};
{
    _x params ["_classIndex","_actionIndex"];
    private _class = _set param [_classIndex,""];
    if (_class == "") then {continue};
    private _saved = _packed param [_forEachIndex,[]];
    private _action = _set param [_actionIndex,""];
    private _config = configFile >> "ace_medical_treatment" >> "IV" >> _action;
    private _name = toLowerANSI ([_class,_action,getText (_config >> "type"),_saved param [0,""]] joinString " ");
    private _fluid = switch (true) do {
        case ("propofol" in _name): {"propofol"};
        case ("blood" in _name): {"blood"};
        case ("plasmalyte" in _name): {"plasmalyte"};
        case ("plasma" in _name): {"plasma"};
        default {"fluid"};
    };
    private _volume = _saved param [4,getNumber (_config >> "volume")];
    if (_volume <= 0) then {
        _volume = switch (true) do {
            case ("1000" in _name): {1000};
            case ("250" in _name): {250};
            default {500};
        };
    };
    private _item = configFile >> "CfgWeapons" >> _class;
    private _picture = getText (_item >> "picture");
    if (_picture == "") then {_picture = getText (configFile >> "CfgMagazines" >> _class >> "picture")};
    if (_picture == "") then {
        private _fallback = switch (_fluid) do {case "blood": {"ACE_bloodIV"}; case "plasma": {"ACE_plasmaIV"}; default {"ACE_salineIV"}};
        _picture = getText (configFile >> "CfgWeapons" >> _fallback >> "picture");
    };
    _contents pushBack [_fluid,_volume,_picture];
} forEach [[1,2],[3,4]];
_contents

