// ACE can trim newly equipped containers before their server capacity replicates.
// Its container-selection event retains the requested contents, including magazine charges.
["ace_arsenal_displayOpened", {
    params ["_display"];
    uiNamespace setVariable ["ACME_testZoneArsenal", _display];
    _display setVariable ["ACME_wornGear", [uniform player, vest player, backpack player]];
    // The plus button is enabled from container capacity when ACE paints its list.
    // Refresh once when replacement gear receives the server's expanded capacity.
    [{
        params ["_args", "_handle"];
        _args params ["_display", "_previous"];
        if (isNull _display) exitWith {[_handle] call CBA_fnc_removePerFrameHandler;};
        private _gear = [uniformContainer player, vestContainer player, backpackContainer player] select {!isNull _x};
        private _ready = _gear findIf {maxLoad _x < 1000000} == -1;
        private _state = [_gear, _ready];
        if (_state isNotEqualTo _previous) then {
            _args set [1, _state];
            if (_ready) then {[false] call ace_arsenal_fnc_refresh;};
        };
    }, 0.25, [_display, []]] call CBA_fnc_addPerFrameHandler;
}] call CBA_fnc_addEventHandler;

["ace_arsenal_itemsChanged", {
    params ["_display", "_panel"];
    if (ace_arsenal_center isNotEqualTo player) exitWith {};
    private _worn = [uniform player, vest player, backpack player];
    private _previous = _display getVariable ["ACME_wornGear", _worn];
    _display setVariable ["ACME_wornGear", _worn];
    // ACE uniform, vest and backpack tab IDs and their corresponding currentItems slots.
    private _slot = [2010, 2012, 2014] find _panel;
    if (_slot < 0 || {_worn select _slot == ""} || {_previous select _slot == _worn select _slot}) exitWith {};
    private _loadout = getUnitLoadout player;
    private _gear = _loadout select (3 + _slot);
    private _wanted = ace_arsenal_currentItems select (15 + _slot);
    if ((_gear select 1) isNotEqualTo _wanted) then {
        _gear set [1, _wanted];
        player setUnitLoadout _loadout;
    };
    if (isServer) then {[player] call ACME_testZoneExpandGear;};
}] call CBA_fnc_addEventHandler;

["CBA_loadoutSet", {
    params ["_unit"];
    private _display = uiNamespace getVariable ["ACME_testZoneArsenal", displayNull];
    if (isNull _display || {_unit isNotEqualTo player}) exitWith {};
    // A saved kit is applied before ACE runs its overfill pass. Restore only the
    // cargo of the same three worn containers if ACE subsequently trimmed it.
    private _wanted = (getUnitLoadout _unit) select [3, 3];
    [{
        params ["_unit", "_wanted", "_display"];
        if (_unit isNotEqualTo player || {isNull _display}) exitWith {};
        private _current = getUnitLoadout _unit;
        private _changed = false;
        {
            private _gear = _current select (3 + _forEachIndex);
            if (_x isNotEqualTo [] && {_gear isNotEqualTo []} && {_gear select 0 == _x select 0} && {_gear isNotEqualTo _x}) then {
                _current set [3 + _forEachIndex, _x];
                _changed = true;
            };
        } forEach _wanted;
        if (_changed) then {
            _unit setUnitLoadout _current;
            [true] call ace_arsenal_fnc_refresh;
        };
        if (isServer) then {[_unit] call ACME_testZoneExpandGear;};
    }, [_unit, _wanted, _display]] call CBA_fnc_execNextFrame;
}] call CBA_fnc_addEventHandler;
