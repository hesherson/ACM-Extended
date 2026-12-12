// ACME torso zones (dev only): move one hit's pleural injury to the other side (patient owner).
params [["_p", objNull, [objNull]], ["_air", 0, [0]], ["_bleed", 0, [0]], ["_from", 0, [0]], ["_to", 1, [0]]];
if (isNull _p || {!local _p} || {_from == _to}) exitWith {};
private _L = [_p] call ACME_fnc_tzPleuraCommit;
if (count _L != 8) exitWith {};
_L = +_L;
if (_air > 0) then {
    private _m = _air min (_L select _from);
    _L set [_from, (_L select _from) - _m];
    _L set [_to, (_L select _to) + _m];
    _L set [4 + _from, ((_L select (4 + _from)) - 1) max 0];
    _L set [4 + _to, (_L select (4 + _to)) + 1];
};
if (_bleed > 0) then {
    private _m = _bleed min (_L select (6 + _from));
    _L set [6 + _from, (_L select (6 + _from)) - _m];
    _L set [6 + _to, (_L select (6 + _to)) + _m];
    // Blood already collected moves with its source only while it is still that hit's own.
    private _b = _L select (2 + _from);
    if ((_L select (6 + _from)) <= 0) then {
        _L set [2 + _from, 0];
        _L set [2 + _to, (_L select (2 + _to)) + _b];
    };
};
_p setVariable ["ACME_tz_pleura", _L apply {(round (_x * 10000)) / 10000}, true];
