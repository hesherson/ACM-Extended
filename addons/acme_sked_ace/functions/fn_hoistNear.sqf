// Only a deployed, unoccupied rescue hook can accept this carabiner.
params ["_litter"];
if (!isClass (configFile >> "CfgVehicles" >> "vtx_hook")) exitWith {objNull};
private _pos = _litter modelToWorld (getArray (configFile >> "ACME_HoistPaths" >> "restPin"));
// B445: within 3 m of the staged carabiner, not 1.5 m ("the hoist hook and sked straps should have a much more lenient
// window allowing for it to have a larger radius for when it gets hooked", mavis 2026-12-13). A hook clipped off to one
// side pulls the board in under the cable as it lifts (fn_hoistLink.sqf).
private _hooks = nearestObjects [_pos,["vtx_hook"],missionNamespace getVariable ["acme_sked_hoistHookRadius",3]];
private _i = _hooks findIf {
    private _heli = _x getVariable ["vtx_uh60_hoist_heli",objNull];
    private _rig = _heli getVariable ["vtx_uh60_hoist_vars",[]];
    alive _heli && {(_rig param [2,objNull]) isEqualTo _x} && {!isNull (_rig param [0,objNull])}
    && {isNull (_x getVariable ["acme_slingReserved",objNull]) || {(_x getVariable ["acme_slingReserved",objNull]) == _litter}}
    && {isNull (_x getVariable ["vtx_attachedUnit",objNull])} && {crew _x isEqualTo []}
};
if (_i < 0) exitWith {objNull};
_hooks#_i
