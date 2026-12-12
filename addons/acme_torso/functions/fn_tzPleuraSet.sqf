// ACME torso zones (dev only): set one ledger entry (patient owner). Index: 0 airR, 1 airL, 2 bloodR, 3 bloodL.
params [["_p", objNull, [objNull]], ["_i", 0, [0]], ["_v", 0, [0]]];
if (isNull _p || {!local _p} || {_i < 0} || {_i > 7} || {!finite _v}) exitWith {};
private _L = +(_p getVariable ["ACME_tz_pleura", []]);
if !(_L isEqualType [] && {count _L == 8}) then {_L = [0, 0, 0, 0, 0, 0, 0, 0];};
_L set [_i, (round ((_v max 0) * 10000)) / 10000];
_p setVariable ["ACME_tz_pleura", _L, true];
