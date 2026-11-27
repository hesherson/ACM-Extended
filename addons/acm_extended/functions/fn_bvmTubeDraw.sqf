/* The oxygen tubing from the D cylinder's barb to the Pocket BVM's inlet (B398), drawn on this machine as a chain of
 * short straight pieces, hanging as the IV lines do: it leaves the barb, sags onto the ground and rises to the bag.
 * [old pieces, from (ASL), to (ASL), ignore objects] -> new pieces. (ACME_fnc_bvmVisualTick)
 * The piece model (tools/build_pocket_bvm.py tube_model, 7 mm across, a little thicker than an IV line) is a straight
 * tube 0.036 m long along its own +y, its model "up": each piece is turned so that +y runs along the line ("the O2
 * line is sideways", 2026-11-24: the pieces had their +z along it, so they lay across it).
 */
params ["_old", "_from", "_to", ["_ignore", []]];
{deleteVehicle _x} forEach _old;
private _seg = missionNamespace getVariable ["ACME_o2TubeSegment", 0.036];
private _model = missionNamespace getVariable ["ACME_o2TubeModel", "acm_extended\models\acme_o2_tube_segment.p3d"];

private _ground = {
    params ["_p"];
    private _hits = lineIntersectsSurfaces [_p vectorAdd [0, 0, 0.5], _p vectorAdd [0, 0, -2], _ignore param [0, objNull], _ignore param [1, objNull], true, 1, "GEOM", "NONE"];
    if (_hits isNotEqualTo []) then {((_hits select 0) select 0) select 2} else {getTerrainHeightASL _p}
};
private _flat = _to vectorDiff _from;
_flat set [2, 0];
private _len = (vectorMagnitude _flat) max 0.05;
private _dir = if ((vectorMagnitude _flat) < 0.01) then {[1, 0, 0]} else {vectorNormalized _flat};
private _side = _dir vectorCrossProduct [0, 0, 1];
// control points: down off the barb onto the ground, a loop of slack lying out to one side, up under the bag's inlet
private _slack = missionNamespace getVariable ["ACME_o2LineSlack", 0.22];
private _p0 = _from;
private _p1 = _from vectorAdd (_dir vectorMultiply (_len * 0.15)) vectorAdd (_side vectorMultiply _slack);
_p1 set [2, ([_p1] call _ground) + 0.004];
private _p2 = _to vectorDiff (_dir vectorMultiply (_len * 0.15)) vectorAdd (_side vectorMultiply (_slack * 0.8));
_p2 set [2, ([_p2] call _ground) + 0.004];
private _p3 = _to;
private _pts = [];
for "_i" from 0 to 60 do {
    private _t = _i / 60;
    private _u = 1 - _t;
    private _p = (_p0 vectorMultiply (_u * _u * _u)) vectorAdd (_p1 vectorMultiply (3 * _u * _u * _t))
        vectorAdd (_p2 vectorMultiply (3 * _u * _t * _t)) vectorAdd (_p3 vectorMultiply (_t * _t * _t));
    private _g = ([_p] call _ground) + 0.004;
    if ((_p select 2) < _g) then {_p set [2, _g];};
    _pts pushBack _p;
};
private _piece = {
    params ["_at", "_end"];
    private _o = createSimpleObject [_model, _at, true];
    private _d = vectorNormalized (_end vectorDiff _at);
    private _across = _d vectorCrossProduct [0, 0, 1];
    if ((vectorMagnitude _across) < 0.01) then {_across = _d vectorCrossProduct [1, 0, 0];};
    // the piece's +y (up) along the line, its +z (dir) across it
    _o setVectorDirAndUp [vectorNormalized _across, _d];
    _o setPosASL _at;
    _o
};
// pieces of equal length along the curve
private _out = [];
private _at = _pts select 0;
private _i = 1;
while {_i < count _pts} do {
    private _next = _pts select _i;
    if ((_at distance _next) >= _seg) then {
        private _end = _at vectorAdd ((vectorNormalized (_next vectorDiff _at)) vectorMultiply _seg);
        _out pushBack ([_at, _end] call _piece);
        _at = _end;
    } else {
        _i = _i + 1;
    };
};
// the last bit to the inlet
if ((_at distance (_pts select (count _pts - 1))) > 0.005) then {
    _out pushBack ([_at, _pts select (count _pts - 1)] call _piece);
};
_out
