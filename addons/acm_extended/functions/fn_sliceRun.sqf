/*
 * B407: runs one sliced worker and measures what a patient costs it, for ACME_fnc_sliceDue's budget.
 * The clock has millisecond steps at best, so the time is summed over many patients before it is used.
 *
 * [_key, _code] call ACME_fnc_sliceRun
 */
params ["_key", "_code"];
private _t = diag_tickTime;
[] call _code;
_t = diag_tickTime - _t;
if (isNil "ACME_slice_state") exitWith {};
private _st = ACME_slice_state get _key;
if (isNil "_st") exitWith {};
private _n = _st select 6;
if (_n <= 0) exitWith {};
_st set [6, 0];
_st set [3, (_st select 3) + _t];
_st set [4, (_st select 4) + _n];
if ((_st select 4) >= 40) then {
    private _measured = ((_st select 3) / (_st select 4)) max 0.00001 min 0.02;
    _st set [5, 0.5 * (_st select 5) + 0.5 * _measured];
    _st set [3, 0];
    _st set [4, 0];
};
