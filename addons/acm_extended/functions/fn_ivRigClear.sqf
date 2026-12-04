// Reject spans crossing a wall, and reserve the width and drop of a full litre bag at every hook.
params ["_nodes","_dir",["_actor",objNull]];
private _clear = true;
private _right = vectorNormalized (_dir vectorCrossProduct [0,0,1]);
if (count _nodes > 1) then {
    for "_i" from 1 to (count _nodes - 1) do {
        private _a = _nodes select (_i - 1);
        private _b = _nodes select _i;
        if (lineIntersects [_a,_b,_actor,objNull] || {terrainIntersectASL [_a,_b]}) exitWith {_clear = false;};
        private _mid = (_a vectorAdd _b) vectorMultiply 0.5;
        private _low = _mid vectorDiff [0,0,0.13];
        if (lineIntersects [_a,_low,_actor,objNull] || {lineIntersects [_low,_b,_actor,objNull]} || {terrainIntersectASL [_a,_low]} || {terrainIntersectASL [_low,_b]}) exitWith {_clear = false;};
    };
};
if (!_clear) exitWith {false};
private _hooks = if (count _nodes == 1) then {_nodes} else {_nodes select [1,count _nodes - 2]};
{
    private _p = _x;
    {
        private _edge = _p vectorAdd (_right vectorMultiply _x);
        private _base = _edge vectorDiff [0,0,0.49];
        if (lineIntersects [_p,_edge,_actor,objNull] || {lineIntersects [_edge,_base,_actor,objNull]} || {terrainIntersectASL [_edge,_base]}) exitWith {_clear = false;};
    } forEach [-0.10,0,0.10];
    if (!_clear) exitWith {};
} forEach _hooks;
_clear
