// Sample the rendered patient on the provider's machine. A new animation name can
// arrive before its bones finish blending. Model space also works on moving litters.
params ["_patient", "_sample"];
private _now = CBA_missionTime;
if (_sample isEqualTo []) then {_sample append [_now, -1, _now, []];};
_sample params ["_start", "_next", "_stillSince", "_previous"];
// Keep a continually moving patient from blocking treatment indefinitely.
if (_now - _start >= 4) exitWith {true};
if (_now < _next) exitWith {false};
_sample set [1, _now + 0.06];
private _points = ["head", "pelvis", "spine3", "pilot"] apply {_patient selectionPosition _x};
private _rolling = (toLowerANSI animationState _patient find "rollto") >= 0
    || {_now < (_patient getVariable ["ACME_CS_rollUntil", -1])};
if (_rolling || {_previous isEqualTo []} || {([0,1,2,3] findIf {(_previous select _x) distance (_points select _x) > 0.009}) >= 0}) exitWith {
    _sample set [2, _now];
    _sample set [3, _points];
    false
};
_now - _stillSince >= 0.18
