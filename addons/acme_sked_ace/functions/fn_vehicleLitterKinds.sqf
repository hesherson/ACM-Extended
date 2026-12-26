/*
 * The kinds of vehicle that take a litter on the cabin floor, from the server's setting (XEH_preInit.sqf), and the
 * "Unload Litter" entry on each of them. Runs on every machine, at the start and when the setting is changed.
 * A mission that sets acme_sked_vehicleLitterKinds by script, early or late, keeps its list as long as the setting is left
 * alone. acme_sked_vehicleLitterSet is what the setting wrote last: a list that differs from it is the mission's.
 * Arguments: 0: class names, separated by commas <STRING> (none: only the menu entries are added, for the list as it is).
 */
params ["_value"];
if (!isNil "_value") then {
    private _kinds = _value splitString ",; ""'[]";
    if (_kinds isEqualTo ["vtx_H60_base"] && {!isNil "acme_sked_vehicleLitterKinds"}
        && {isNil "acme_sked_vehicleLitterSet" || {acme_sked_vehicleLitterKinds isNotEqualTo acme_sked_vehicleLitterSet}}) exitWith {};
    acme_sked_vehicleLitterSet = +_kinds;
    acme_sked_vehicleLitterKinds = _kinds;
    if (!isServer) exitWith {};
    {
        // (the H-60 is the default: a server without that mod is not told about it at every start)
        private _cfg = configFile >> "CfgVehicles" >> _x;
        if (_x != "vtx_H60_base" && {!isClass _cfg || {count getArray (_cfg >> "VehicleTransport" >> "Carrier" >> "cargoBayDimensions") < 2}}) then {
            diag_log text format ["[ACME] Vehicles that take litters on the floor: %1 %2, no litter can go on its floor.", _x,
                ["is not a vehicle of this game", "has no cargo bay"] select isClass _cfg];
        };
    } forEach _kinds;
};
// The menu is there from postInit on; a class that is added later gets its entry then, and none gets two: a vehicle that
// two of the classes fit shows the entry of the first.
if (!hasInterface || {isNil "acme_sked_vehicleLitterMenus"}) exitWith {};
{
    if (isClass (configFile >> "CfgVehicles" >> _x) && {!(_x in acme_sked_vehicleLitterMenus)}) then {
        acme_sked_vehicleLitterMenus pushBack _x;
        private _out = ["acme_sked_litterOut", "Unload Litter", "\acm_extended\ui\actions\vehicle_unload_ca.paa", {
            params ["_target", "_player"];
            private _litter = ((_target getVariable ["acme_sked_litters", []]) select {!isNull _x}) param [0, objNull];
            if (!isNull _litter) then {[_player, _litter, _target] call acme_sked_fnc_vehicleLitter;};
        }, {
            params ["_target", "_player", "_kind"];
            ((_target getVariable ["acme_sked_litters", []]) findIf {!isNull _x}) >= 0 && {isNull objectParent _player}
                && {(acme_sked_vehicleLitterMenus select {_target isKindOf _x}) param [0, ""] == _kind}
                && {[_target] call acme_sked_fnc_vehicleStands}
        }, {
            params ["_target", "_player"];
            [_target, _player] call acme_sked_fnc_vehicleLitterActions
        }, _x, {[0, 0, 0]}, 2, [false, false, false, false, false], {
            // with several litters the entry itself takes the first: it says whose that is
            params ["_target", "", "", "_action"];
            private _litters = (_target getVariable ["acme_sked_litters", []]) select {!isNull _x};
            private _patient = (_litters param [0, objNull]) getVariable ["acme_sked_patient", objNull];
            if (count _litters > 1 && {!isNull _patient}) then {
                _action set [1, format ["Unload Litter (%1)", [_patient, false, true] call ace_common_fnc_getName]];
            };
        }] call ace_interact_menu_fnc_createAction;
        [_x, 0, ["ACE_MainActions"], _out, true] call ace_interact_menu_fnc_addActionToClass;
    };
} forEach (missionNamespace getVariable ["acme_sked_vehicleLitterKinds", ["vtx_H60_base"]]);
