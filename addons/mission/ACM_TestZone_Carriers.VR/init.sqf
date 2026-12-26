enableSaving [false, false];
if (isServer) then {
    ACME_testZoneTreatStation = compile preprocessFileLineNumbers "treatStation.sqf";
    // Capture the server's container instances once the issued loadout replicates.
    // Uniform and vest cargo proxies do not need to travel in network messages.
    ["ACME_testZoneIssueCapacity", {
        params ["_unit", "_classes"];
        private _capture = {
            params ["_unit", "_classes"];
            if (!alive _unit || {!isPlayer _unit}) exitWith {};
            private _worn = [uniformContainer _unit, vestContainer _unit, backpackContainer _unit];
            {
                if (_x != (_classes select _forEachIndex)) then {_worn set [_forEachIndex, objNull];};
            } forEach [uniform _unit, vest _unit, backpack _unit];
            _unit setVariable ["ACME_capacityCandidates", _worn];
            ["ACME_testZoneConfirmGear", [_unit], _unit] call CBA_fnc_targetEvent;
        };
        [{
            params ["_unit", "_classes"];
            [uniform _unit, vest _unit, backpack _unit] isEqualTo _classes
        }, _capture, [_unit, _classes], 5, _capture] call CBA_fnc_waitUntilAndExecute;
    }] call CBA_fnc_addEventHandler;
    ["ACME_testZoneConfirmedSlots", {
        params ["_unit", "_slots"];
        private _captured = _unit getVariable ["ACME_capacityCandidates", []];
        _unit setVariable ["ACME_capacityCandidates", nil];
        private _worn = [uniformContainer _unit, vestContainer _unit, backpackContainer _unit];
        private _lifted = [];
        {
            if (_slots param [_forEachIndex, false] && {!isNull _x} && {_x isEqualTo (_worn select _forEachIndex)}) then {
                _x setMaxLoad 1000000;
                _lifted pushBack _x;
            };
        } forEach _captured;
        // A scripted re-equip can replace just one proxy. Retire the old
        // instance without taking capacity away from the other two.
        {
            if (!isNull _x && {!(_x in _lifted)}) then {_x setMaxLoad (getNumber (configOf _x >> "maximumLoad"))};
        } forEach (_unit getVariable ["ACME_testZoneLifted", []]);
        _unit setVariable ["ACME_testZoneLifted", _lifted];
    }] call CBA_fnc_addEventHandler;
    // The unlimited room belongs to the issued kit alone. Once the player wears another kit, what is left of the
    // issued one holds what its kind holds again, wherever it now is.
    ["ACME_testZoneEndCapacity", {
        params ["_unit"];
        {
            if (!isNull _x) then {_x setMaxLoad (getNumber (configOf _x >> "maximumLoad"));};
        } forEach (_unit getVariable ["ACME_testZoneLifted", []]);
        _unit setVariable ["ACME_testZoneLifted", nil];
    }] call CBA_fnc_addEventHandler;
};

if (hasInterface) then {
    call compile preprocessFileLineNumbers "trainingArsenal.sqf";
    call compile preprocessFileLineNumbers "kitTake.sqf";

    ["ACME_testZoneConfirmGear", {
        params ["_unit"];
        if (_unit isNotEqualTo player) exitWith {};
        private _worn = [uniformContainer _unit, vestContainer _unit, backpackContainer _unit];
        private _slots = [];
        {
            _slots pushBack (!isNull _x && {_x isEqualTo (_worn select _forEachIndex)});
        } forEach (_unit getVariable ["ACME_issuedContainers", []]);
        ["ACME_testZoneConfirmedSlots", [_unit, _slots]] call CBA_fnc_serverEvent;
    }] call CBA_fnc_addEventHandler;

    ACME_testZoneWatchKit = compile preprocessFileLineNumbers "\x\ACM\addons\mission\watchKit.sqf";
    ACME_testZoneEquip = {
        params ["_unit"];
        if (!local _unit || {_unit getVariable ["ACME_testZoneKitApplied", false]}) exitWith {};
        private _kit = call compile preprocessFileLineNumbers "defaultLoadout.sqf";
        [_unit, _kit, false] call CBA_fnc_setLoadout;
        private _classes = [uniform _unit, vest _unit, backpack _unit];
        private _issued = [uniformContainer _unit, vestContainer _unit, backpackContainer _unit];
        if (isServer) then {{if (!isNull _x) then {_x setMaxLoad 1000000}} forEach _issued};
        _unit setVariable ["ACME_issuedContainers", _issued];
        ["ACME_testZoneIssueCapacity", [_unit, [uniform _unit, vest _unit, backpack _unit]]] call CBA_fnc_serverEvent;
        private _normalCoef = _unit getVariable ["ace_movement_loadCoef", _unit getUnitTrait "loadCoef"];
        _unit setVariable ["ace_movement_loadCoef", 0, true];
        _unit setUnitTrait ["loadCoef", 0];
        // setUnitLoadout replaces container objects even for an unchanged kit.
        // A rebuilt slot only inherits the allowance if the old object is
        // gone, the class still matches and it still carries training stock.
        [{
            params ["_unit","_issued","_classes"];
            if (!alive _unit || {!local _unit}) exitWith {true};
            private _now = [uniformContainer _unit,vestContainer _unit,backpackContainer _unit];
            private _changed = [0,1,2] findIf {!isNull (_now#_x) && {_now#_x != _issued#_x}};
            if (_changed < 0) exitWith {false};
            private _gear = [uniform _unit,vest _unit,backpack _unit];
            if (([0,1,2] findIf {
                !isNull (_now#_x) && {_now#_x != _issued#_x} && {
                    !isNull (_issued#_x) || {_gear#_x != _classes#_x}
                    || {loadAbs (_now#_x) <= getNumber (configOf (_now#_x) >> "maximumLoad")}
                }
            }) >= 0) exitWith {true};
            {
                if (!isNull _x) then {
                    _issued set [_forEachIndex,_x];
                    if (isServer) then {_x setMaxLoad 1000000};
                };
            } forEach _now;
            _unit setVariable ["ACME_issuedContainers",_issued];
            ["ACME_testZoneIssueCapacity",[_unit,_gear]] call CBA_fnc_serverEvent;
            false
        }, {
            params ["_unit", "", "", "_normalCoef"];
            if (!isNull _unit) then {
                _unit setVariable ["ace_movement_loadCoef", _normalCoef, true];
                _unit setUnitTrait ["loadCoef", _normalCoef];
                _unit setVariable ["ACME_testZoneInfinite", false];
                ["ACME_testZoneEndCapacity", [_unit]] call CBA_fnc_serverEvent;
            };
        }, [_unit, _issued, _classes, _normalCoef]] call CBA_fnc_waitUntilAndExecute;
        // (kitTake.sqf: while this kit is worn, what the game refuses to take over its carry limit is moved by script)
        _unit setVariable ["ACME_testZoneInfinite", true];
        _unit setVariable ["ACME_testZoneKitApplied", true, false];
        [_unit] call ACME_testZoneWatchKit;
    };
    [{!isNull player && {local player}}, {
        [player] call ACME_testZoneEquip;
    }] call CBA_fnc_waitUntilAndExecute;
    addMissionEventHandler ["EntityRespawned", {
        params ["_unit"];
        if (local _unit && {isPlayer _unit}) then {
            [{
                params ["_unit"];
                if (_unit isEqualTo player) then {
                    _unit setVariable ["ACME_testZoneKitApplied", false];
                    [_unit] call ACME_testZoneEquip;
                };
            }, [_unit]] call CBA_fnc_execNextFrame;
        };
    }];


};


// Eden stored the inventory laptop's origin. Seat the fixed prop on the actual
// desktop once, after all editor objects and desk animations have initialized.
if (isServer) then {
    private _laptop = ACME_trainingLaptop;
    private _desk = ACME_trainingDesk;
    private _base = _laptop modelToWorldWorld ((0 boundingBoxReal _laptop) select 0);
    private _center = getPosWorld _laptop;
    private _above = [_center select 0, _center select 1, (_center select 2) + 1];
    private _hits = lineIntersectsSurfaces [_above, _above vectorAdd [0,0,-2], _laptop, objNull, true, -1, "GEOM", "NONE"];
    private _top = _hits findIf {((_x select 2) isEqualTo _desk || {(_x select 3) isEqualTo _desk}) && {((_x select 1) select 2) > 0.9}};
    // The mousepad also marks the work surface if the desk has no tabletop collision.
    private _surface = if (_top >= 0) then {(_hits select _top) select 0} else {
        ACME_trainingMousepad modelToWorldWorld ((0 boundingBoxReal ACME_trainingMousepad) select 0)
    };
    _laptop setPosWorld (_center vectorAdd [0,0,(_surface select 2) - (_base select 2)]);
};

if (isServer) then {[] execVM "stageRescueHoist.sqf"};
// The ward medics face their litters, and a 550 cord hangs over every bed.
if (isServer) then {[] execVM "hospitalWard.sqf"};

// Start each hospital bay and the patient-spawn mat with one removable Talon.
if (isServer) then {
    {
        if (isNull (_x getVariable ["acme_cartLitter",objNull])) then {
            private _talon = createVehicle ["ACME_Talon_Open", getPosATL _x, [], 0, "CAN_COLLIDE"];
            [_x,_talon] call acme_sked_fnc_carrierMount;
        };
    } forEach [ACME_hospitalCarrier1,ACME_hospitalCarrier2,ACME_hospitalCarrier3,
               ACME_hospitalCarrier4,ACME_hospitalCarrier5,ACME_hospitalCarrier6,ACME_spawnMatCarrier];
};
