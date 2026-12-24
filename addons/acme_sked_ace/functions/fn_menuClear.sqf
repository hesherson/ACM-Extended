// Only change ACE drawing positions. Do not move the actual medical actions,
// memory points, drag pickup, or the rescuer. Test camera rays in visual space
// so different FOVs, side approaches and carrier height use the same clearance.
params ["_litter","_point","_kind"];
private _patient = _litter getVariable ["acme_sked_patient",objNull];
if (isNull _patient || {!hasInterface}) exitWith {_point};
private _eye = positionCameraToWorld [0,0,0];
private _cache = _litter getVariable ["acme_menuRays",[]];
if ((_cache param [0,-1]) != diag_frameNo) then {
    private _rays = ["pelvis","spine3","pilot","LeftForeArm","RightForeArm","LKnee","RKnee","neck"] apply {
        _eye vectorFromTo (_patient modelToWorldVisual (_patient selectionPosition _x))
    };
    _cache = [diag_frameNo,_rays];
    _litter setVariable ["acme_menuRays",_cache];
};
private _rays = _cache#1;
private _side = if (_point#0 < 0) then {-1} else {1};
private _along = if (_point#1 < 0) then {-1} else {1};
// A small dead band prevents the marker from flickering between adjacent
// candidates with breathing and head sway.
private _key = "acme_menuOffset_" + _kind;
private _previous = _litter getVariable [_key,[0,0,0]];
private _best = _point;
private _score = -1;
// Prefer the actual point. Use the smallest clear offset, otherwise the
// widest gap. 0.09 between unit vectors is about five degrees.
{
    private _candidate = _point vectorAdd _x;
    private _ray = _eye vectorFromTo (_litter modelToWorldVisual _candidate);
    private _gap = 2;
    {_gap = _gap min (_ray distance _x)} forEach _rays;
    if (_gap > _score) then {_score = _gap; _best = _candidate};
    if (_gap >= .095 || {_gap >= .08 && {_x distance _previous < .001}}) exitWith {};
} forEach (switch (_kind) do {
    case "mid": {[[0,0,0],[0,-.12,.06],[0,.13,.06],[0,0,.16],[-.18,0,.08],[.18,0,.08]]};
    case "head";
    case "foot": {[[0,0,0],[0,.12*_along,0],[.16,0,0],[-.16,0,0],[0,.18*_along,.1],[.24,0,.10],[-.24,0,.10],[0,.06*_along,.27],[.21,0,.21],[-.21,0,.21]]};
    default {[[0,0,0],[.09*_side,0,0],[.16*_side,0,.04],[.08*_side,.13*_along,.05],[.08*_side,-.13*_along,.05],[0,0,.21]]};
});
private _offset = _best vectorDiff _point;
if (_offset distance _previous > .001) then {_litter setVariable [_key,_offset]};
_best
