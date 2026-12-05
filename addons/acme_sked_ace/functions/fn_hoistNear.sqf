// Only a deployed, unoccupied rescue hook can accept this carabiner.
params ["_litter"];
if (!isClass (configFile >> "CfgVehicles" >> "vtx_hook")) exitWith {objNull};
private _pos = _litter modelToWorld (getArray (configFile >> "ACME_HoistPaths" >> "restPin"));
private _hooks = nearestObjects [_pos,["vtx_hook"],1.5];
private _i = _hooks findIf {
    private _heli = _x getVariable ["vtx_uh60_hoist_heli",objNull];
    private _rig = _heli getVariable ["vtx_uh60_hoist_vars",[]];
    alive _heli && {(_rig param [2,objNull]) isEqualTo _x} && {!isNull (_rig param [0,objNull])}
    && {isNull (_x getVariable ["acme_slingReserved",objNull]) || {(_x getVariable ["acme_slingReserved",objNull]) == _litter}}
    && {isNull (_x getVariable ["vtx_attachedUnit",objNull])} && {crew _x isEqualTo []}
};
if (_i < 0) exitWith {objNull};
_hooks#_i
