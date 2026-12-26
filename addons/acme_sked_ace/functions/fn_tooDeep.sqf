/*
 * Has he walked into water too deep to go on with what he drags, carries, pushes or bears? He lets go at the edge then,
 * where it can still be reached on foot; before, he swam on with it and could leave it, and the casualty on it, on the
 * sea bed. Asked by the loops that watch him already: fn_dragLocal.sqf, fn_carryRearLocal.sqf, fn_bearerLocal.sqf,
 * fn_frontCarry.sqf, and the watch over ACE's own drag and carry of a litter in XEH_postInit.sqf.
 * Wading goes on until his feet are 0.9 m under the surface (acme_sked_wadeDepth): what he carries in front hangs 0.99 m
 * over them. On a pier, a deck or a floor over the water they are not under it, and in a boat he holds nothing.
 * What he took hold of further out he can bring in: then only deeper than there is too deep, and every step toward the
 * shore brings the limit along (acme_sked_wading: when he was asked last, the limit now). Not asked for a second, he has
 * taken hold anew. One who took it with ACE's own drag while he swam goes on until he has stood.
 * He is told when it is so. Arguments: 0: rescuer. Returns: <BOOL>.
 */
params [["_unit", objNull]];
if (isNull _unit || {!isNull objectParent _unit}) exitWith {false};
private _feet = getPosASL _unit;
private _depth = -(_feet select 2);
if (_depth <= 0 || {!surfaceIsWater _feet}) exitWith {false};
(_unit getVariable ["acme_sked_wading", [-1e9, 1e9]]) params ["_asked", "_limit"];
if (diag_tickTime - _asked > 1) then {_limit = 1e9;};
private _swims = [_unit] call ace_common_fnc_isSwimming;
if (!_swims) then {_limit = _limit min ((_depth + 0.15) max (missionNamespace getVariable ["acme_sked_wadeDepth", 0.9]));};
_unit setVariable ["acme_sked_wading", [diag_tickTime, _limit]];
// (Only ACE's own drag can begin while he swims, fn_handsFree.sqf: with anything else in his hands he got in deep, and was
// not asked while he still stood, as after a teleport.)
private _deep = if (_swims) then {_limit < 1e9 || {!(_unit getVariable ["ace_dragging_isDragging", false])}} else {_depth > _limit};
if (_deep) then {
    ["ace_common_displayTextStructured", ["The water is too deep. You let go.", 2, _unit], _unit] call CBA_fnc_targetEvent;
};
_deep
