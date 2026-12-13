// The game lets a soldier take nothing more by hand once what he carries passes its limit (1000), and the issued
// starting kit weighs about twice that. While that kit is worn, a thing the game refuses is moved by script
// instead: on a double click on it in a crate, chest or ground list of the Gear screen, and when it is dragged from
// such a list over to the soldier's side. With any other kit the game's own behavior is left alone.

// One of a class from a crate, chest or ground pile into a bag of the issued kit. Returns true when it was moved.
ACME_testZoneTake = {
    params ["_unit", "_container", "_class", ["_bag", objNull]];
    if (isNull _container || {_class isEqualTo ""} || {!(_unit getVariable ["ACME_testZoneInfinite", false])}
        || {_unit canAdd _class}) exitWith {false};
    private _worn = [backpackContainer _unit, vestContainer _unit, uniformContainer _unit] select {!isNull _x};
    if (_container in _worn || {_worn isEqualTo []}) exitWith {false};
    if !(_bag in _worn) then {_bag = _worn select 0;};
    private _lower = toLowerANSI _class;
    private _done = false;
    private _magazines = (magazinesAmmoCargo _container) select {toLowerANSI (_x select 0) == _lower};
    if (_magazines isNotEqualTo []) then {
        // (the mod follows prepared syringes and cooled blood from the game's own take: those stay with the game)
        if ((getText (configFile >> "CfgMagazines" >> _class >> "ACME_inventoryKind")) in ["prepared", "syringe", "cooler"]) exitWith {};
        (_magazines select 0) params ["_name", "_rounds"];
        if ([_container, _name, 1, _rounds] call CBA_fnc_removeMagazineCargo) then {
            _bag addMagazineAmmoCargo [_name, 1, _rounds];
            _done = true;
        };
    } else {
        // (a uniform or vest that lies in the crate with things in it would lose them: left to the game, as are
        // weapons and backpacks)
        if (((everyContainer _container) findIf {toLowerANSI (_x select 0) == _lower}) >= 0) exitWith {};
        private _items = (getItemCargo _container) select 0;
        private _at = _items findIf {toLowerANSI _x == _lower};
        if (_at >= 0 && {[_container, _items select _at, 1] call CBA_fnc_removeItemCargo}) then {
            _bag addItemCargoGlobal [_items select _at, 1];
            _done = true;
        };
    };
    _done
};

// The bag whose contents the Gear screen shows.
ACME_testZoneTakeBag = {
    params ["_unit", "_display"];
    private _bag = objNull;
    {
        _x params ["_idc", "_worn"];
        if (isNull _bag && {!isNull _worn} && {ctrlShown (_display displayCtrl _idc)}) then {_bag = _worn;};
    } forEach [[619, backpackContainer _unit], [638, vestContainer _unit], [633, uniformContainer _unit]];
    _bag
};

// A row of the crate or ground list.
ACME_testZoneTakeRow = {
    params ["_list", "_row"];
    private _unit = call CBA_fnc_currentUnit;
    if (_row < 0 || {!(_unit getVariable ["ACME_testZoneInfinite", false])} || {isNil "cba_ui_fnc_getInventoryItemData"}) exitWith {false};
    ([_list, _row] call cba_ui_fnc_getInventoryItemData) params [["_class", ""], ["_container", objNull]];
    [_unit, _container, _class, [_unit, ctrlParent _list] call ACME_testZoneTakeBag] call ACME_testZoneTake
};

// A drag out of the crate or ground list has begun. When the button comes up with the pointer on the soldier's side
// of the Gear screen, the thing is taken.
ACME_testZoneDragStart = {
    params ["_list", "_info"];
    private _unit = call CBA_fnc_currentUnit;
    if !(_unit getVariable ["ACME_testZoneInfinite", false]) exitWith {};
    private _class = (_info param [0, []]) param [2, ""];
    if !(_class isEqualType "") then {_class = "";};
    if (_class isEqualTo "" && {lbCurSel _list >= 0}) then {_class = _list lbData (lbCurSel _list);};
    if (_class isEqualTo "" || {_unit canAdd _class}) exitWith {};
    private _watching = !isNil "ACME_testZoneDrag";
    ACME_testZoneDrag = [_list, _class, diag_tickTime];
    if (_watching) exitWith {};
    [{
        ACME_testZoneDrag params ["_list", "", "_since"];
        private _held = call compile "inputMouse 0";
        isNull _list || {(diag_tickTime - _since > 0.1) && {isNil "_held" || {_held isEqualTo 0}}}
    }, {
        ACME_testZoneDrag params ["_list", "_class"];
        ACME_testZoneDrag = nil;
        if (isNull _list) exitWith {};
        (ctrlPosition _list) params ["_left", "", "_width"];
        if ((getMousePosition select 0) <= _left + _width) exitWith {};
        private _row = -1;
        for "_i" from 0 to ((lbSize _list) - 1) do {
            if ((_list lbData _i) == _class) exitWith {_row = _i;};
        };
        [_list, _row] call ACME_testZoneTakeRow;
    }, [], 30, {ACME_testZoneDrag = nil;}] call CBA_fnc_waitUntilAndExecute;
};

[{
    private _display = findDisplay 602;
    if (isNull _display || {_display getVariable ["ACME_testZoneTakeHooks", false]}) exitWith {};
    _display setVariable ["ACME_testZoneTakeHooks", true];
    {
        private _list = _display displayCtrl _x;
        _list ctrlAddEventHandler ["LBDblClick", {
            params ["_list", "_row"];
            [_list, _row] call ACME_testZoneTakeRow;
        }];
        _list ctrlAddEventHandler ["LBDrag", {
            params ["_list", "_info"];
            [_list, _info] call ACME_testZoneDragStart;
        }];
    } forEach [632, 640];
}, 0.2] call CBA_fnc_addPerFrameHandler;
