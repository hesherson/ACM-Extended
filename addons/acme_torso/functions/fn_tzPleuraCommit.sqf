// ACME torso zones (dev only): freeze the current side split into the synced ledger (patient owner only).
// Called before anything changes a pool, so that change can be put on its own side. Broadcasts only real changes.
//   [patient] call ACME_fnc_tzPleuraCommit -> the ledger (8 numbers)
params [["_p", objNull, [objNull]]];
if (isNull _p || {!local _p}) exitWith {[]};
private _r = [_p] call ACME_fnc_tzPleuraRead;
_r params ["_aR", "_aL", "_bR", "_bL", "_lkR", "_lkL", "_blR", "_blL", "_air", "_fluid"];
private _s = _p getVariable ["ACME_ptx_state", []];
private _leak = if (_s isEqualType [] && {count _s == 9}) then {_s select 2} else {0};
if !(_leak isEqualType 0 && {finite _leak}) then {_leak = 0;};
// A healed episode forgets its source weights, so the next injury starts clean.
if (_air <= 0.0001 && {_leak <= 0.000001}) then {_lkR = 0; _lkL = 0;};
if (_fluid <= 0.0001 && {(_p getVariable ["ACM_breathing_Hemothorax_State", 0]) <= 0}) then {_blR = 0; _blL = 0;};
private _new = [_aR, _aL, _bR, _bL, _lkR, _lkL, _blR, _blL] apply {(round (_x * 10000)) / 10000};
private _old = _p getVariable ["ACME_tz_pleura", []];
private _changed = !(_old isEqualType [] && {count _old == 8});
if (!_changed) then {
    {
        if (!(_x isEqualType 0) || {(abs (_x - (_new select _forEachIndex))) > 0.005}) exitWith {_changed = true;};
    } forEach _old;
};
if (_changed) then {_p setVariable ["ACME_tz_pleura", _new, true];};
_new
