enableSaving [false, false];
// This is local to the packaged testing mission, never a global mod loadout override.
ACME_testZoneExpandGear = {
    params ["_unit"];
    {
        if (!isNull _x && {maxLoad _x < 1000000}) then {_x setMaxLoad 1000000;};
    } forEach [uniformContainer _unit, vestContainer _unit, backpackContainer _unit];
};

if (isServer) then {
    ACME_testZoneTreatStation = compile preprocessFileLineNumbers "treatStation.sqf";
    // Covers respawns, JIP and containers replaced by inventory or the arsenal.
    [{ {[_x] call ACME_testZoneExpandGear;} forEach allPlayers; }, 0.5] call CBA_fnc_addPerFrameHandler;
};

if (hasInterface) then {
    call compile preprocessFileLineNumbers "trainingArsenal.sqf";

    ACME_testZoneEquip = {
        params ["_unit"];
        if (!local _unit || {_unit getVariable ["ACME_testZoneKitApplied", false]}) exitWith {};
        private _kit = call compile preprocessFileLineNumbers "defaultLoadout.sqf";
        [_unit, _kit, false] call CBA_fnc_setLoadout;
        _unit setVariable ["ace_movement_loadCoef", 0, true];
        _unit setUnitTrait ["loadCoef", 0];
        if (isServer) then {[_unit] call ACME_testZoneExpandGear;};
        _unit setVariable ["ACME_testZoneKitApplied", true, false];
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

    private _placeTalon = ["ACME_testZonePlaceTalon", "Place folded Talon II", "", {
        if (alive _player && {isNull objectParent _player} && {"ACME_TestZone_Talon" in items _player}) then {
            private _litter = ["ACME_Talon_Folded", _player getPos [1.5, getDir _player], getDir _player] call acme_sked_fnc_place;
            if (!isNull _litter) then {_player removeItem "ACME_TestZone_Talon";};
        };
    }, {alive _player && {isNull objectParent _player} && {"ACME_TestZone_Talon" in items _player}}] call ace_interact_menu_fnc_createAction;
    ["CAManBase", 1, ["ACE_SelfActions", "ACE_Equipment"], _placeTalon, true] call ace_interact_menu_fnc_addActionToClass;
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
