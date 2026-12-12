// ACME torso zones (dev only): drain pleural blood only from the sides that have a chest tube or finger tract.
//   [patient, liters wanted (-1 = all there is)] call ACME_fnc_tzTubeDrain -> liters that may leave (patient owner)
// The ledger is committed and those sides are debited proportionally. Without any per-side tract state (ACM's own
// side-less thoracostomy action) every side counts as drained, the native behavior.
params [["_p", objNull, [objNull]], ["_want", -1, [0]]];
if (isNull _p || {!local _p}) exitWith {0};
private _L = [_p] call ACME_fnc_tzPleuraCommit;
if (count _L != 8) exitWith {0};
private _tube = ([_p] call ACME_fnc_tzVents) select 1;
if !(_tube select 0 || {_tube select 1}) then {_tube = [true, true];};
private _avail = 0;
{ if (_x) then {_avail = _avail + (_L select (2 + _forEachIndex));}; } forEach _tube;
private _take = if (_want < 0) then {_avail} else {_want min _avail};
_take = _take max 0;
if (_take <= 0) exitWith {0};
_L = +_L;
{
    if (_x && {_avail > 0}) then {
        private _b = _L select (2 + _forEachIndex);
        _L set [2 + _forEachIndex, (_b - _take * _b / _avail) max 0];
    };
} forEach _tube;
_p setVariable ["ACME_tz_pleura", _L apply {(round (_x * 10000)) / 10000}, true];
_take
