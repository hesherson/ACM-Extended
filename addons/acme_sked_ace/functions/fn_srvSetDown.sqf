/*
 * Server: set the SKED down where it is, flat on the ground (ACE fixPosition) or on the floor, mass back; the
 * rescuers stay on their handles at the SKED; the casualty goes back onto it. The follow-up waits 0.4 s for the SKED
 * to settle, and does nothing if it has been lifted or dragged again in between.
 * It is set down on what is under it: a floor, a deck, a pier or steps (the highest walk surface under all of it:
 * under its length between its handles, and from end to end under its middle and under both its sides, as far out as
 * it is solid), or the terrain.
 * (Measured 2026-12-09 in Mehland, a barn whose floor stands 0.3 m over the terrain: put on the terrain, it lay
 * inside the floor, 0.2 to 0.3 m under its surface, and shook there. Put on the step under its middle only, at the
 * side door of another barn, its ends lay inside the higher steps and it was thrown onto its back. 2026-12-10, a
 * stall with heaps of bedding on its floor: put on the highest place between its handles, its head end beyond them
 * lay 0.11 m inside a heap, and it shook. With the floor looked for under the edges of its outline, 8 cm outside what
 * is solid of it, a SKED beside a door step whose edge was 2 cm over the step was put on the step's height, fell
 * 0.35 m and came to rest leaning on the step.)
 * It is not set down through a wall or anything else that is solid: if it reaches into one (carried, it passes
 * through walls), it is set down at the nearest clear place on the same floor (fn_clearSpot.sqf), and lies still.
 * Nor across a step or the side of a ramp, if the floor is even within 1.2 m.
 * On a floor it is laid as the floor lies: the plane that fits the floor under it best, lifted until nothing under
 * it stands through it, nor anything that is solid there (fn_liftClear.sqf). ACE fixPosition is not used there: it turns a thing to the one surface it meets under its
 * middle (view geometry, or the terrain under the building), not to the floor under all of it.
 * (Measured 2026-12-10, the stalls of a barn with lumpy bedding on a floor 0.3 to 0.45 m over a hillside: 0.7 s
 * after a set down the SKED leaned 25 degrees with one side through the floor, and was thrown from there, in 1 of
 * 5 set downs onto its back.)
 * Arguments: 0: SKED, 1: at once, no glide (B437) <BOOL> (default: false).
 */
params ["_litter", ["_instant", false]];
if (!isServer || {isNull _litter} || {!(_litter getVariable ["acme_sked_lifted", false])}) exitWith {};
private _pos = getPosATL _litter;
private _dir = getDir _litter;
private _mid = getPosASL _litter;
private _spot = [_litter, _mid, _dir, _litter getVariable ["acme_sked_lead", objNull], true] call acme_sked_fnc_clearSpot;
_spot params [["_east", 0], ["_north", 0], ["_turn", 0]];
// Its length: between its head handles and its foot handles, else its head end and as far the other way. (Not its
// bounding box: the SKED's reaches 2.6 m past its middle on the side of its drag strap.)
private _handles = (getArray (configOf _litter >> "acmeLitterHandles")) apply {_litter selectionPosition [_x, "Memory"]};
private _ends = if (count _handles == 4 && {(_handles findIf {_x isEqualTo [0, 0, 0]}) < 0}) then {
    [((_handles select 0) vectorAdd (_handles select 1)) vectorMultiply 0.5, ((_handles select 2) vectorAdd (_handles select 3)) vectorMultiply 0.5]
} else {
    private _head = getArray (configOf _litter >> "acmeTowRoot");
    if (count _head == 3) then {[_head, _head vectorMultiply -1]} else {[[0, 0, 0], [0, 0, 0]]}
};
private _base = (getPosASL _litter) vectorDiff (getPosWorld _litter);
private _points = [0, 0.25, 0.5, 0.75, 1] apply {((_ends select 0) vectorMultiply (1 - _x)) vectorAdd ((_ends select 1) vectorMultiply _x)};
// (its length: its bounding box without its drag strap, as in fn_clearSpot.sqf; its sides: 0.7 of that box's width,
// the SKED's solid shape is 0.33 m to each side, its box 0.41 m wrapped and 0.47 m open)
(0 boundingBoxReal _litter) params ["_low", "_top"];
private _y0 = _low select 1;
private _y1 = _top select 1;
private _root = getArray (configOf _litter >> "acmeTowRoot");
if (count _root == 3 && {getNumber (configOf _litter >> "acmeDragStrap") > 0}) then {_y1 = _y1 min ((_root select 1) + 0.05);};
if ((_top select 0) - (_low select 0) > 0.1 && {_y1 - _y0 > 0.1}) then {
    {
        private _px = _x;
        {_points pushBack [_px, _y0 + (_y1 - _y0) * _x, 0];} forEach [0, 0.25, 0.5, 0.75, 1];
    } forEach [((_low select 0) + (_top select 0)) / 2, (_low select 0) * 0.7, (_top select 0) * 0.7];
};
private _high = -1e9;
private _onObject = false;
private _under = [];
{
    private _point = +_x;
    _point set [2, 0];
    private _from = (_litter modelToWorldWorld _point) vectorAdd _base;
    if (_spot isNotEqualTo []) then {
        private _rx = (_from select 0) - (_mid select 0);
        private _ry = (_from select 1) - (_mid select 1);
        _from = [(_mid select 0) + _east + _rx * cos _turn + _ry * sin _turn, (_mid select 1) + _north - _rx * sin _turn + _ry * cos _turn, _from select 2];
    };
    private _here = getTerrainHeightASL _from;
    private _floor = (lineIntersectsSurfaces [_from vectorAdd [0, 0, 0.3], _from vectorAdd [0, 0, -3], _litter, objNull, true, -1, "ROADWAY", "NONE"]) select {
        private _object = _x select 2;
        !isNull _object && {attachedTo _object isNotEqualTo _litter}
    };
    if (_floor isNotEqualTo [] && {(((_floor select 0) select 0) select 2) > _here}) then {
        _here = ((_floor select 0) select 0) select 2;
        _onObject = true;
    };
    _high = _high max _here;
    _under pushBack [_from select 0, _from select 1, _here];
} forEach _points;
// B437: it is lowered there over 0.45 s on every machine (fn_glide.sqf, run on the lead's machine; until B436 it was
// there in one frame, 0.55 m down: measured on a dedicated server), the casualty on it. At once when the server sets it
// down for another reason (into a carrier's clamps, fn_carrierCommand.sqf), or nobody leads it.
private _lead = _litter getVariable ["acme_sked_lead", objNull];
private _holder = attachedTo _litter;
private _glide = !_instant && {!isNull _lead} && {alive _lead} && {isNull objectParent _lead}
    && {_holder isEqualTo _lead || {typeOf _holder == "ACME_GlideCarrier"}}
    && {missionNamespace getVariable ["acme_sked_glide", true]};
private _time = missionNamespace getVariable ["acme_sked_liftTime", 0.45];
private _goTo = {
    params ["_at", "_ahead", "_up"];
    private _patient = _litter getVariable ["acme_sked_patient", objNull];
    _litter setVariable ["acme_glideUntil", serverTime + _time + 2.5, true];
    // (he goes onto the litter first, where it hangs now: fn_patientRoot.sqf gives the litter while it glides)
    if (!isNull _patient) then {[_patient, "reattach", [_patient, _litter]] call acme_sked_fnc_sendLocal;};
    // (B442: on the server, fn_glideServer.sqf)
    [_lead, _litter, ["world", _at, _ahead, _up], _time, _patient] call acme_sked_fnc_glideServer;
};
// (A lift that has just begun has not taken it yet: that glide ends too, fn_glide.sqf. It hung on nobody's hands after.)
if (!_glide) then {detach _litter; _litter setVariable ["acme_glideStop", diag_tickTime];};
if (_onObject) then {
    private _cx = (_pos select 0) + _east;
    private _cy = (_pos select 1) + _north;
    if (!_glide) then {_litter setPosASL [_cx, _cy, _high];};
    // the plane that fits what is under it best (least squares; steeper than 30 degrees, or all in one line: level)
    private _n = count _under;
    private _mx = 0; private _my = 0; private _mz = 0;
    {_mx = _mx + (_x select 0) / _n; _my = _my + (_x select 1) / _n; _mz = _mz + (_x select 2) / _n;} forEach _under;
    private _sxx = 0; private _sxy = 0; private _syy = 0; private _sxz = 0; private _syz = 0;
    {
        private _dx = (_x select 0) - _mx;
        private _dy = (_x select 1) - _my;
        private _dz = (_x select 2) - _mz;
        _sxx = _sxx + _dx * _dx; _sxy = _sxy + _dx * _dy; _syy = _syy + _dy * _dy;
        _sxz = _sxz + _dx * _dz; _syz = _syz + _dy * _dz;
    } forEach _under;
    private _gx = 0;
    private _gy = 0;
    private _det = _sxx * _syy - _sxy * _sxy;
    if (_det > 0.01) then {
        _gx = (_sxz * _syy - _syz * _sxy) / _det;
        _gy = (_syz * _sxx - _sxz * _sxy) / _det;
    };
    if (_gx * _gx + _gy * _gy > 0.333) then {_gx = 0; _gy = 0;};
    // lifted until nothing under it stands through it
    private _z0 = -1e9;
    {_z0 = _z0 max ((_x select 2) - _gx * ((_x select 0) - _cx) - _gy * ((_x select 1) - _cy));} forEach _under;
    private _up = vectorNormalized [-_gx, -_gy, 1];
    private _flat = [sin (_dir + _turn), cos (_dir + _turn), 0];
    private _ahead = vectorNormalized (_flat vectorDiff (_up vectorMultiply (_flat vectorDotProduct _up)));
    // (its middle is that far over its underside)
    private _at = [_cx, _cy, _z0] vectorAdd (_up vectorMultiply (vectorMagnitude _base));
    // (what is solid there can stand higher than the walk surface: fn_liftClear.sqf)
    _at = _at vectorAdd [0, 0, 0.02 + ([_litter, _at, _ahead, _up, vectorMagnitude _base] call acme_sked_fnc_liftClear)];
    // (a thing can only be turned where it is local; it lies still there: XEH_postInit.sqf)
    if (_glide) then {[_at, _ahead, _up] call _goTo;} else {
        ["acme_drag_setDown", [_litter, _at, _ahead, _up], _litter] call CBA_fnc_targetEvent;
    };
} else {
    if (_glide) then {
        // (on the terrain as ACE's fixPosition lays it: its underside on the ground there, turned to the ground's slope)
        private _cx = (_pos select 0) + _east;
        private _cy = (_pos select 1) + _north;
        private _up = surfaceNormal [_cx, _cy];
        private _flat = [sin (_dir + _turn), cos (_dir + _turn), 0];
        private _ahead = vectorNormalized (_flat vectorDiff (_up vectorMultiply (_flat vectorDotProduct _up)));
        private _at = [_cx, _cy, getTerrainHeightASL [_cx, _cy]] vectorAdd (_up vectorMultiply (vectorMagnitude _base)) vectorAdd [0, 0, 0.01];
        [_at, _ahead, _up] call _goTo;
    } else {
        _litter setPosATL [(_pos select 0) + _east, (_pos select 1) + _north, 0];
        ["ace_common_setDir", [_litter, _dir + _turn], _litter] call CBA_fnc_targetEvent;
        ["ace_common_fixPosition", _litter, _litter] call CBA_fnc_targetEvent;
        ["acme_sked_still", [_litter], _litter] call CBA_fnc_targetEvent;
    };
};
["ace_common_setMass", [_litter, _litter getVariable ["acme_sked_mass", 7]]] call CBA_fnc_globalEvent;
_litter setVariable ["acme_sked_lifted", false, true];
_litter setVariable ["acme_sked_lead", nil, true];
["set down", _litter, objNull, [getPosATL _litter, _spot]] call acme_sked_fnc_traceTransport;
[{
    params ["_litter"];
    if (isNull _litter || {_litter getVariable ["acme_sked_lifted", false]} || {!isNull attachedTo _litter}) exitWith {};
    {
        if (!isNull _x) then {
            [_x, "bearerLocal", [_x, _litter, "hold"]] call acme_sked_fnc_sendLocal;
        };
    } forEach (_litter getVariable ["acme_sked_bearers", []]);
    private _patient = _litter getVariable ["acme_sked_patient", objNull];
    if (!isNull _patient) then {
        [_patient, "reattach", [_patient, _litter]] call acme_sked_fnc_sendLocal;
    };
}, [_litter], [0.4, _time + 0.9] select _glide] call CBA_fnc_waitAndExecute;
