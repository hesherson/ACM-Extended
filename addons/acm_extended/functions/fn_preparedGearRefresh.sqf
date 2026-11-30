// Repaint only presentation fields. Gear owns row order, counts, drag/drop and selection.
disableSerialization;
private _display = findDisplay 602;
if (isNull _display) exitWith {};
private _unit = ACE_player;
private _sources = uiNamespace getVariable ["ACME_gearSources",[]];
private _primary = _sources param [0,objNull];
private _ground = _sources param [1,objNull];
if (isNull _ground) then {_ground = _primary;};
{
    _x params ["_idc","_container","_holder"];
    private _list = _display displayCtrl _idc;
    if (isNull _list || {!ctrlShown _list}) then {continue;};
    private _groups = createHashMap;
    // Inspect only classes on screen. A row's lbValue is not its magazine ammo.
    for "_row" from 0 to ((lbSize _list) - 1) do {
        private _class = _list lbData _row;
        if ((getText (configFile >> "CfgMagazines" >> _class >> "ACME_inventoryKind")) == "prepared") then {
            private _key = toLowerANSI _class;
            private _rows = _groups getOrDefault [_key,[]];
            _rows pushBack _row;
            _groups set [_key,_rows];
        };
    };
    if (count _groups == 0) then {continue;};
    private _containers = if (_container isKindOf "CAManBase") then {
        [uniformContainer _container,vestContainer _container,backpackContainer _container]
    } else {[_container]};
    private _contents = createHashMap;
    {
        if (isNull _x) then {continue;};
        {
            _x params ["_class","_token"];
            private _key = toLowerANSI _class;
            if (_key in _groups) then {
                private _labels = _contents getOrDefault [_key,[]];
                _labels pushBack ([_holder,_class,_token] call ACME_fnc_preparedGearLabel);
                _contents set [_key,_labels];
            };
        } forEach magazinesAmmoCargo _x;
    } forEach _containers;
    {
        private _class = _x;
        private _rows = _y;
        private _cfg = configFile >> "CfgMagazines" >> _class;
        private _fallback = getText (_cfg >> "displayName");
        private _labels = (_contents getOrDefault [_class,[]]) apply {if (_x == "") then {_fallback} else {_x}};
        private _names = _labels arrayIntersect _labels;
        private _text = _names param [0,_fallback];
        private _tip = if (_text == _fallback) then {getText (_cfg >> "descriptionShort")} else {_text};
        if (count _names > 1) then {
            _text = format ["%1 (mixed contents)",_fallback];
            _tip = _labels joinString (toString [10]);
        };
        {
            if ((_list lbText _x) != _text) then {_list lbSetText [_x,_text];};
            if ((_list lbTooltip _x) != _tip) then {_list lbSetTooltip [_x,_tip];};
        } forEach _rows;
    } forEach _groups;
} forEach [
    [633,uniformContainer _unit,_unit], [638,vestContainer _unit,_unit], [619,backpackContainer _unit,_unit],
    [632,_ground,_ground], [640,_primary,_primary]
];
