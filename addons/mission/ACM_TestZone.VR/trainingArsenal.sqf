// The editor can load any kit. Only save the worn kit when all three slots fit
// at their configured capacity on another server, including mixed training gear.
ACME_testZoneOverloadedSlots = {
    params ["_unit"];
    private _excess = [];
    {
        _x params ["_label", "_container", "_class"];
        if (!isNull _container) then {
            private _capacity = getNumber (configFile >> "CfgVehicles" >> _class >> "maximumLoad");
            if (loadAbs _container > _capacity) then {_excess pushBack _label;};
        };
    } forEach [
        ["uniform", uniformContainer _unit, getText (configFile >> "CfgWeapons" >> uniform _unit >> "ItemInfo" >> "containerClass")],
        ["vest", vestContainer _unit, getText (configFile >> "CfgWeapons" >> vest _unit >> "ItemInfo" >> "containerClass")],
        ["backpack", backpackContainer _unit, backpack _unit]
    ];
    _excess
};

["ace_arsenal_loadoutsTabChanged", {
    params ["_display", "_tab"];
    private _save = _display displayCtrl 304;
    private _normalText = _save getVariable ["ACME_saveLabel", ctrlText _save];
    _save setVariable ["ACME_saveLabel", _normalText];
    _save ctrlSetText _normalText;
    // In the Testing Zone only My Loadouts saves the gear currently being worn.
    // Other tabs let players copy an existing loadout, independent of worn gear.
    if (ctrlIDC _tab != 402) exitWith {};
    private _excess = [ace_arsenal_center] call ACME_testZoneOverloadedSlots;
    if (_excess isNotEqualTo []) then {
        _save ctrlEnable false;
        _save ctrlSetText "Over capacity";
        _save ctrlSetTooltip format ["Remove items from your %1 before saving this kit.", _excess joinString ", "];
    };
}] call CBA_fnc_addEventHandler;
