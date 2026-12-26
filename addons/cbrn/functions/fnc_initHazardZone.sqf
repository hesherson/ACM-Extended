#include "..\script_component.hpp"
/*
 * Author: Blue
 * Initialize hazard zone radius. (SERVER)
 *
 * Arguments:
 * 0: Placement Reference Object <OBJECT>
 * 1: Attached <BOOL>
 * 2: Hazard Type <STRING>
 * 3: Radius Dimensions <ARRAY[NUMBER,NUMBER,NUMBER,BOOL,NUMBER]>
 * 4: Effect Time <NUMBER>
 * 5: Affect AI <BOOL>
 * 6: Manual Placement <BOOL>
 * 7: Show Mist <BOOL>
 * 8: Spawner (Player) <OBJECT>
 *
 * Return Value:
 * Hazard Origin Object <OBJECT>
 *
 * Example:
 * [cursorTarget, false, "Chemical_CS", [2.5,2.5,0,false,2.5], -1, false, false, true, player] call ACM_CBRN_fnc_initHazardZone;
 *
 * Public: No
 */

params ["_target", ["_attached", false], ["_hazardType",""], ["_radiusDimensions", []], ["_effectTime", -1], ["_affectAI", false], ["_manualPlaced", false], ["_showMist", true], ["_spawner", objNull]];

if (_hazardType == "") exitWith {};

private _originObject = createVehicle ["ACM_HazardObject", [((position _target) select 0), ((position _target) select 1), 0], [], 0, "CAN_COLLIDE"];

if (_radiusDimensions isEqualTo []) then {
    _radiusDimensions = [5,5,0,false,2.5];
};
// B452: a zone without a height is as high as it is wide; it reached to any height (ACME_fnc_gasZoneSize).
// Here, before the trigger, the cloud and the size for joining players are made from it.
// The middle of a zone that is not fixed to its thing lies on the ground (the zone object above is made at height 0):
// made on a roof, an upper floor or a deck, the zone is that much higher, or it would end below the place it was made at.
private _lift = [(((getPosASL _target) select 2) - ((getPosASL _originObject) select 2)) max 0, 0] select _attached;
_radiusDimensions = [_radiusDimensions, _lift] call ACME_fnc_gasZoneSize;

private _initEffects = !(_hazardType in ["chemical_placebo"]) && GVAR(enable);

if !(GVAR(chemicalAffectAI)) then {
    _affectAI = false;
};

private _zoneID = -1;

// [a (X), b (Y), angle, isRectangle, c (height)]
private _hazardRadius = [_originObject, "AREA:", _radiusDimensions, "ACT:", ["NONE", "PRESENT", false], "STATE:", ["false", "", ""]] call CBA_fnc_createTrigger;

_hazardRadius = _hazardRadius select 0;

// the size of a trigger is each machine's own: whoever joins later needs it too
private _sizeJipID = [QGVAR(updateHazardZoneSize), [_hazardRadius, _radiusDimensions]] call CBA_fnc_globalEventJIP;
[_sizeJipID, _originObject] call CBA_fnc_removeGlobalEventJIP;

private _zoneList = missionNamespace getVariable [(format ["ACM_CBRN_%1_HazardZones", toLower _hazardType]), createHashMap];

_zoneID = ([1, ((count _zoneList) + 1)] select (count _zoneList > 0));

if ((_zoneList getOrDefault [_zoneID, []]) isEqualTo []) then {
    while {(_zoneList getOrDefault [_zoneID, []]) isNotEqualTo []} do {
        _zoneID = _zoneID + 1;
    };
};

_zoneList set [_zoneID, [_originObject, _hazardRadius, _affectAI]];

missionNamespace setVariable [(format ["ACM_CBRN_%1_HazardZones", toLower _hazardType]), _zoneList, true];

// (the others read only the agent: spawnChemicalMist)
_originObject setVariable [QGVAR(zoneID), _zoneID];
_originObject setVariable [QGVAR(hazardType), _hazardType, true];
_originObject setVariable [QGVAR(affectAI), _affectAI];

private _effectTimeOutTime = -1;

if (_effectTime > -1) then {
    _effectTimeOutTime = CBA_missionTime + _effectTime;
};

_originObject setVariable [QGVAR(effectTimeout), _effectTimeOutTime];

if (_attached) then {
    _hazardRadius attachTo [_target, [0,0,0]];
};

private _PFH = [{
    params ["_args", "_idPFH"];
    // (the agent comes along: a zone object that Zeus deleted cannot name it any more, and its zone stayed in the list)
    _args params ["_originObject", "_zoneID", "_hazardRadius", "_initEffects", "_attached", "_radiusDimensions", "_hazardType"];

    private _effectDone = isNull _originObject || {
        private _effectTimeout = _originObject getVariable [QGVAR(effectTimeout), -1];
        _effectTimeout > -1 && {_effectTimeout < CBA_missionTime}
    };

    if (_effectDone) exitWith {
        deleteVehicle _hazardRadius;

        private _allZones = missionNamespace getVariable [(format ["ACM_CBRN_%1_HazardZones", toLower _hazardType]), createHashMap];

        if (_zoneID > -1 && {(_allZones getOrDefault [_zoneID, []]) isNotEqualTo []}) then {
            _allZones deleteAt _zoneID;
            missionNamespace setVariable [(format ["ACM_CBRN_%1_HazardZones", toLower _hazardType]), _allZones, true];
        };

        if !(isNull _originObject) then {
            deleteVehicle _originObject;
        };

        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    private _affectAI = _originObject getVariable [QGVAR(affectAI), false];

    if (_initEffects) then {
        private _unitsInZone = [];

        if (_affectAI) then {
            // B204: do not enumerate every mission unit for every active hazard zone once per second. Query only
            // nearby human entities inside a conservative bounding sphere, then apply the exact trigger geometry.
            private _a = abs (_radiusDimensions param [0, 5]);
            private _b = abs (_radiusDimensions param [1, 5]);
            private _h = abs (_radiusDimensions param [4, 2.5]);
            private _isRect = _radiusDimensions param [3, false];
            private _scanRadius = if (_isRect) then {sqrt ((_a * _a) + (_b * _b))} else {_a max _b};
            _scanRadius = (_scanRadius max _h) + 2;
            private _nearHumans = (nearestObjects [getPosATL _hazardRadius, ["CAManBase"], _scanRadius]) select {alive _x};

            // The engine leaves out whoever sits in a vehicle. The crews count from the same distance, measured to the person and not
            // to the vehicle's middle. What their vehicle keeps out, initHazardUnit decides.
            {
                {
                    if (alive _x && {!unitIsUAV _x} && {(_x distance _hazardRadius) <= _scanRadius}) then {
                        _nearHumans pushBackUnique _x;
                    };
                } forEach (crew _x);
            } forEach (_hazardRadius nearEntities [["LandVehicle", "Air", "Ship"], _scanRadius + 20]);

            _unitsInZone = _nearHumans inAreaArray _hazardRadius;
        } else {
            // (allPlayers has the dead too, who started and ended their handlers every second until they respawned)
            _unitsInZone = (allPlayers select {alive _x}) inAreaArray _hazardRadius;
        };

        {
            if (_x getVariable [(format ["ACM_CBRN_%1_PFH", toLower _hazardType]), -1] == -1) then {
                [QGVAR(initHazardUnit), [_x, _hazardType], _x] call CBA_fnc_targetEvent;
            };
            // B452: a contaminated vehicle that somebody rides through the gas is not airing out. The look at such vehicles
            // comes only every 30 s (vehicleAirOut) and missed a zone that was crossed in between. (The count is the server's own.)
            private _ride = objectParent _x;
            if (!isNull _ride && {(_ride getVariable [QGVAR(Vehicle_CleanAirSince), -1]) >= 0}) then {
                _ride setVariable [QGVAR(Vehicle_CleanAirSince), -1];
            };
        } forEach _unitsInZone;
    };

    if (_attached) then {
        (getPosATL _hazardRadius) params ["_radiusPosX", "_radiusPosY", "_radiusPosZ"];
        _originObject setPos [_radiusPosX, _radiusPosY, 0];
    };
}, 1, [_originObject, _zoneID, _hazardRadius, _initEffects, _attached, +_radiusDimensions, _hazardType]] call CBA_fnc_addPerFrameHandler;

_originObject setVariable [QGVAR(HazardEmitter_PFH), _PFH];

if (_showMist) then {
    if (_hazardType == "chemical_sarin" && GVAR(sarinIsColorless) || _hazardType == "chemical_lewisite" && GVAR(lewisiteIsColorless)) exitWith {};
    private _jipID = [QGVAR(spawnChemicalMist), [_originObject, _radiusDimensions, _hazardType]] call CBA_fnc_globalEventJIP;
    [_jipID, _originObject] call CBA_fnc_removeGlobalEventJIP;
};

if (_manualPlaced) then {
    if (!isNull _spawner) then {
        private _curator = getAssignedCuratorLogic _spawner;
        if (!isNull _curator) then {
            [{
                params ["_curator", "_originObject"];

                _curator addCuratorEditableObjects [[_originObject], false]; // Make placed zone visible in Zeus.
            }, [_curator, _originObject], 0.1] call CBA_fnc_waitAndExecute;
        };
    };

    if (isNull _spawner) exitWith {};
    //[QGVAR(showRadius), [_spawner, _originObject, _radiusDimensions], _spawner] call CBA_fnc_targetEvent;
};

_originObject;
