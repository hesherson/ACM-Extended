/*
 * Where a litter that is put down can lie: not through a wall, a post, a crate or anything else that is solid.
 * (A SKED that is carried or dragged passes through walls: it hangs on the rescuer and collides with nothing. Measured
 * 2026-12-09 in Mehland, in a barn with stalls: set down while it reached through a stall wall, it was thrown by the
 * wall and came to rest on its side on top of it, 2 times of 3.)
 * Its outline (its bounding box without its drag strap) is tried against solid shapes at 0.12 and 0.30 m over the
 * floor under it. If something stands in it, the nearest clear place on the same floor is looked for: first by
 * sliding it up to 1.2 m, toward whoever puts it down first; then by turning it 30, 60 and 90 degrees where it is
 * (it fits along a stall that it does not fit across) and sliding it again; and if there is still none, up to 1.8 m.
 * A place where the floor under it is even is looked for first: no step of more than 0.15 m under its length and
 * none of more than 0.1 m under its width (a slope or a ramp is even: what counts is how far a place is off the line
 * between its neighbours). Only if there is none within 1.2 m does it go where the floor is no more uneven than
 * where it was.
 * (Measured 2026-12-10 at the ramp of a barn's side door: moved clear of the wall, it was put half on the ramp 2
 * times of 5 and came to rest leaning, 16 and 23 degrees; and set down across the ramp's corner with no wall in it,
 * it leaned 17 degrees.)
 * A litter that is set down from a carry (argument 4) is not put across a step or the side of a ramp either: with
 * nothing solid in it, it is slid to an even place within 1.2 m if the floor under it is not even (not turned), and
 * stays if there is none. One that is let go from a drag lies where it was pulled to, steps and all.
 * A place whose nearest point to him lies beyond a wall is taken only if there is no other.
 * A new place has 0.1 m to spare beyond each of its ends: put on an uneven floor it settles, and it is not to
 * settle against the wall (its sides have that to spare already: its outline is 8 cm wider than what is solid of it).
 * (Measured 2026-12-10: put on a heap of bedding with its head end at a wall, it rocked 0.12 m along itself.)
 * It is not put where somebody stands or lies, the rescuer himself included: nobody who stands is left more than
 * 5 cm inside its outline (he holds it at his side, 2 cm inside it), and it keeps 0.5 m from somebody who lies.
 * (Measured 2026-12-10 in the same stall: slid toward the rescuer, it was put under his feet 2 times of 5; he stood
 * on its foot end, pressed that through the floor, and two seconds later it was thrown onto the stall wall.)
 * What hangs on something (straps, the casualty on it, another carried litter) and the ground itself are not in its
 * way.
 * Arguments: 0: litter, 1: where its middle would lie <ARRAY: position ASL, at or over the floor>,
 *   2: its heading <NUMBER>, 3: who puts it down <OBJECT> (default: nobody), 4: it is set down from a carry <BOOL>
 *   (default: false).
 * Returns: [] if it can lie there, or if no clear place was found near; else [east, north, turn]: its middle goes
 *   that far (metres) and it turns that far (degrees, about its middle).
 */
params ["_litter", "_at", "_heading", ["_who", objNull], ["_carried", false]];
if (isNull _litter) exitWith {[]};
(0 boundingBoxReal _litter) params ["_low", "_top"];
private _x0 = _low select 0;
private _x1 = _top select 0;
private _y0 = _low select 1;
private _y1 = _top select 1;
private _root = getArray (configOf _litter >> "acmeTowRoot");
if (count _root == 3 && {getNumber (configOf _litter >> "acmeDragStrap") > 0}) then {_y1 = _y1 min ((_root select 1) + 0.05);};
if (_x1 - _x0 < 0.1 || {_y1 - _y0 < 0.1}) exitWith {[]};
// lines over its outline, in its own axes: across it, along it and from corner to corner (argument: how much longer
// than it is at each end)
private _drawn = {
    private _ya = _y0 - _this;
    private _yb = _y1 + _this;
    private _all = [];
    for "_i" from 0 to 8 do {
        private _y = _ya + (_yb - _ya) * _i / 8;
        _all pushBack [_x0, _y, _x1, _y];
    };
    {_all pushBack [_x, _ya, _x, _yb];} forEach [_x0, (_x0 + _x1) / 2, _x1];
    _all pushBack [_x0, _ya, _x1, _yb];
    _all pushBack [_x1, _ya, _x0, _yb];
    _all
};
private _lines = 0 call _drawn;
private _roomy = 0.1 call _drawn;
private _z = _at select 2;
private _mx = _at select 0;
private _my = _at select 1;
// what one of these lines has met: is it in the way
private _solid = {
    private _thing = _this select 3;
    if (isNull _thing) then {_thing = _this select 2;};
    !isNull _thing && {!(_thing isKindOf "CAManBase")} && {isNull attachedTo _thing} && {abs ((_this select 1) select 2) < 0.7}
};
// the floor under it at a place: [highest under its middle line, highest and lowest under all of it, is it even]
private _floor = {
    params ["_cx", "_cy", "_sin", "_cos"];
    private _high = -1e9;
    private _over = -1e9;
    private _under = 1e9;
    private _rows = [];
    {
        private _px = _x;
        private _middle = _forEachIndex == 0;
        private _row = [];
        {
            private _py = _y0 + (_y1 - _y0) * _x;
            private _from = [_cx + _px * _cos + _py * _sin, _cy - _px * _sin + _py * _cos, _z];
            private _here = getTerrainHeightASL _from;
            private _hits = (lineIntersectsSurfaces [_from vectorAdd [0, 0, 0.3], _from vectorAdd [0, 0, -3], _litter, _who, true, -1, "ROADWAY", "NONE"]) select {
                !isNull (_x select 2) && {isNull attachedTo (_x select 2)}
            };
            if (_hits isNotEqualTo [] && {(((_hits select 0) select 0) select 2) > _here}) then {_here = ((_hits select 0) select 0) select 2;};
            if (_middle) then {_high = _high max _here;};
            _over = _over max _here;
            _under = _under min _here;
            _row pushBack _here;
        } forEach [0, 0.25, 0.5, 0.75, 1];
        _rows pushBack _row;
    } forEach [(_x0 + _x1) / 2, _x0, _x1];
    // even: no place more than 0.15 m off the line between its neighbours along it, or 0.1 m across it
    _rows params ["_mid", "_left", "_right"];
    private _even = true;
    {
        private _i = _forEachIndex;
        if (abs ((_left select _i) - 2 * _x + (_right select _i)) > 0.1) then {_even = false;};
        if (_i > 0 && {_i < 4}) then {
            {
                if (abs ((_x select (_i - 1)) - 2 * (_x select _i) + (_x select (_i + 1))) > 0.15) then {_even = false;};
            } forEach _rows;
        };
    } forEach _mid;
    [_high, _over, _under, _even]
};
// does something solid stand in its outline at a place (last argument: the lines to try)
private _walled = {
    params ["_cx", "_cy", "_sin", "_cos", "_ground", "_tried"];
    (_tried findIf {
        _x params ["_ax", "_ay", "_bx", "_by"];
        private _a = [_cx + _ax * _cos + _ay * _sin, _cy - _ax * _sin + _ay * _cos, 0];
        private _b = [_cx + _bx * _cos + _by * _sin, _cy - _bx * _sin + _by * _cos, 0];
        ([0.12, 0.3] findIf {
            _a set [2, _ground + _x];
            _b set [2, _ground + _x];
            ((lineIntersectsSurfaces [_a, _b, _litter, _who, true, -1, "GEOM", "NONE"]) findIf {_x call _solid}) >= 0
            || {((lineIntersectsSurfaces [_b, _a, _litter, _who, true, -1, "GEOM", "NONE"]) findIf {_x call _solid}) >= 0}
        }) >= 0
    }) >= 0
};
private _sin0 = sin _heading;
private _cos0 = cos _heading;
private _feet = if (isNull _who) then {[]} else {getPosASL _who};
if (_feet isNotEqualTo [] && {(_feet distance2D _at) > 4}) then {_feet = [];};
([_mx, _my, _sin0, _cos0] call _floor) params ["_high0", "_over0", "_under0", "_even0"];
private _walled0 = [_mx, _my, _sin0, _cos0, _high0, _lines] call _walled;
// A carried litter's floor is the one he stands on, where there is a step under it: reaching through a wall it may
// have another floor under its far end. (Measured 2026-12-10 outside a barn whose floor is 0.6 m over the ground:
// its end reached in through the wall, the ground it was carried over did not count as its floor, and it stayed.)
private _spread0 = _over0 - _under0;
if (_carried && {!_even0} && {_feet isNotEqualTo []} && {abs ((_feet select 2) - _high0) > 0.3}) then {
    _high0 = _feet select 2;
    // (and the step that was under it there is no measure of how it may lie)
    _spread0 = 0;
    if (!_walled0) then {_walled0 = [_mx, _my, _sin0, _cos0, _high0, _lines] call _walled;};
};
if (!_walled0 && {!_carried || {_even0}}) exitWith {[]};

// who stands or lies near: [x, y, how far its outline keeps from him (less than nothing: how far he may be in it)]
private _men = ((ASLToAGL _at) nearEntities ["CAManBase", 5]) select {isNull attachedTo _x && {isNull objectParent _x}};
_men = _men apply {
    private _p = getPosASL _x;
    [_p select 0, _p select 1, [-0.05, 0.5] select (stance _x == "PRONE" || {lifeState _x == "INCAPACITATED"})]
};
// a place: 0 it cannot lie there, 1 it can but beyond a wall from him, 2 it can (last argument: only where the
// floor is even)
private _fits = {
    params ["_cx", "_cy", "_dir", "_onlyEven"];
    private _sin = sin _dir;
    private _cos = cos _dir;
    if ((_men findIf {
        private _rx = (_x select 0) - _cx;
        private _ry = (_x select 1) - _cy;
        private _lx = _rx * _cos - _ry * _sin;
        private _ly = _rx * _sin + _ry * _cos;
        private _dx = (_x0 - _lx) max (_lx - _x1);
        private _dy = (_y0 - _ly) max (_ly - _y1);
        // (how far he is from its outline: less than nothing if he is in it)
        private _off = if (_dx > 0 || {_dy > 0}) then {sqrt (((_dx max 0) ^ 2) + ((_dy max 0) ^ 2))} else {_dx max _dy};
        _off < (_x select 2)
    }) >= 0) exitWith {0};
    ([_cx, _cy, _sin, _cos] call _floor) params ["_high", "_over", "_under", "_even"];
    // (the same floor, and not further over its edge or a step than it was)
    if (abs (_high - _high0) > 0.3 || {_over - _under > _spread0 + 0.25} || {_onlyEven && {!_even}}) exitWith {0};
    if ([_cx, _cy, _sin, _cos, _high, _roomy] call _walled) exitWith {0};
    if (_feet isEqualTo []) exitWith {2};
    private _rx = (_feet select 0) - _cx;
    private _ry = (_feet select 1) - _cy;
    private _nx = ((_rx * _cos - _ry * _sin) max _x0) min _x1;
    private _ny = ((_rx * _sin + _ry * _cos) max _y0) min _y1;
    private _near = [_cx + _nx * _cos + _ny * _sin, _cy - _nx * _sin + _ny * _cos, _high + 0.3];
    private _eye = [_feet select 0, _feet select 1, (_feet select 2) + 0.5];
    [2, 1] select (((lineIntersectsSurfaces [_eye, _near, _litter, _who, true, -1, "GEOM", "NONE"]) findIf {_x call _solid}) >= 0)
};
private _found = [];
private _spare = [];
private _toward = if (_feet isEqualTo []) then {_heading + 90} else {((_feet select 0) - _mx) atan2 ((_feet select 1) - _my)};
{
    _x params ["_slides", "_onlyEven"];
    {
        private _turn = _x;
        {
            private _far = _x;
            {
                private _east = _far * sin (_toward + _x);
                private _north = _far * cos (_toward + _x);
                private _fit = [_mx + _east, _my + _north, _heading + _turn, _onlyEven] call _fits;
                if (_fit == 2) exitWith {_found = [_east, _north, _turn];};
                if (_fit == 1 && {_spare isEqualTo []}) then {_spare = [_east, _north, _turn];};
            } forEach ([[0, 45, -45, 90, -90, 135, -135, 180], [0]] select (_far == 0));
            if (_found isNotEqualTo []) exitWith {};
        } forEach (_slides select {_x > 0 || {_turn != 0}});
        if (_found isNotEqualTo []) exitWith {};
    } forEach ([[0], [0, 30, -30, 60, -60, 90]] select _walled0);
    // (a place beyond a wall from him: only when there is none on his side, even or not)
    if (_found isNotEqualTo [] || {!_onlyEven && {_spare isNotEqualTo []}}) exitWith {};
} forEach ([[[0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.05, 1.2], true], [[0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.05, 1.2], false], [[1.5, 1.8], false]] select [0, [1, 3] select _walled0]);
// (with nothing solid in it it only goes to an even place on his side, or stays)
if (_found isEqualTo [] && {_walled0}) then {_found = _spare;};
_found
