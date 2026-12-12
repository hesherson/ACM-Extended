// ACME torso zones (dev only): stethoscope lung findings per side for ACM's updateLungState.
//   [patient] call ACME_fnc_tzLungState -> [right, left], 0 clear, 1 reduced, 2 absent
// Same thresholds as ACM's single-side rule, applied to each side's own air and blood. Tension silences the side
// holding most of the air.
params [["_p", objNull, [objNull]]];
if (isNull _p) exitWith {[]};
private _r = if (local _p) then {
    [_p] call ACME_fnc_tzPleuraCommit;
    [_p] call ACME_fnc_tzPleuraRead
} else {[_p] call ACME_fnc_tzPleuraRead};
private _tension = _p getVariable ["ACM_breathing_TensionPneumothorax_State", false];
private _tensionIdx = [1, 0] select ((_r select 0) >= (_r select 1));
private _out = [];
for "_i" from 0 to 1 do {
    private _a = _r select _i;
    private _b = _r select (2 + _i);
    private _st = 0;
    if (_a > 0.05 || {_b > 0.3}) then {_st = 1;};
    if (_b > 1.1 || {_tension && {_i == _tensionIdx}}) then {_st = 2;};
    _out pushBack _st;
};
_out
