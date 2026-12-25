/*
 * B407 worker scheduler. The registry workers (circulation, TBI, shock, coagulation) used to walk their whole
 * registry in one frame, every 0.2 to 0.5 s. With 100 casualties one pass of the circulation worker took 150 ms
 * and the server stalled four times a second. A worker now runs every frame and asks here which of its patients
 * are due, so the work is spread over the frames and one frame never carries more than a small share of it.
 *
 * Two cadences. A "hot" patient (a player, anyone a player is near, anyone on a ventilator) keeps the worker's own
 * period. A "cold" patient, an AI casualty with nobody around, gets the longer cold period. Every worker
 * integrates over its own measured elapsed time per patient, so a slower cadence changes the step, not the result.
 * A worker can name a second hot period for the AI casualties a player is near (B451, the circulation worker: it cost a
 * server with 30 of them a third of its time). A ventilated one keeps the first: his breaths are timed by the ticks.
 *
 * Bounded cost. All workers share one script budget per frame (ACME_perf_sliceBudgetMs, default 1.5 ms). The
 * number of patients handed out is the budget divided by the worker's measured cost per patient (see
 * ACME_fnc_sliceRun). When more are due than fit, the rest wait for the next frames and their period stretches;
 * a patient who has waited far too long is taken regardless, so nobody starves.
 *
 * [_key, _hotPeriod, _coldPeriod, _setCode, _costGuess] call ACME_fnc_sliceDue -> units to tick in this frame
 *   _hotPeriod is one number, or [player and ventilated, AI near a player].
 *   _setCode returns the worker's whole registry; it is called at most every 0.25 s, not every frame.
 */
params ["_key", "_hotPeriod", "_coldPeriod", "_setCode", ["_costGuess", 0.0003]];
private _nearPeriod = _hotPeriod;
if (_hotPeriod isEqualType []) then {
    _nearPeriod = (_hotPeriod select 1) min _coldPeriod;
    _hotPeriod = _hotPeriod select 0;
};
if (isNil "ACME_slice_state") then {ACME_slice_state = createHashMap;};
private _st = ACME_slice_state get _key;
if (isNil "_st") then {
    // 0 next reconcile, 1 hot queue [[due, unit],...], 2 cold queue, 3 time summed, 4 patients summed,
    // 5 cost per patient (s), 6 handed out by the last call, 7 registry size, 8 queue of AI near a player
    _st = [-1, [], [], 0, 0, _costGuess, 0, 0, []];
    ACME_slice_state set [_key, _st];
};
private _now = CBA_missionTime;
private _var = "ACME_slice_" + _key;
private _lod = missionNamespace getVariable ["ACME_perf_aiLod", true];
if (!_lod) then {_coldPeriod = _hotPeriod; _nearPeriod = _hotPeriod;};

if (_now >= (_st select 0) || {_now < (_st select 0) - 1}) then {
    _st set [0, _now + 0.25];
    private _set = call _setCode;
    private _hot = [];
    private _near = [];
    private _cold = [];
    {
        if (!isNull _x) then {
            private _isHot = !_lod || {isPlayer _x} || {(_x getVariable ["ACME_perf_hotUntil", 0]) > _now}
                || {_x getVariable ["ACME_vent_connected", false]};
            private _due = _x getVariable [_var, -1];
            if (_due < 0 || {_due > _now + _coldPeriod}) then {
                // new here: the first tick is spread over one period, so a mass enrolment does not land in one frame
                _due = _now + random ([_coldPeriod, _hotPeriod] select _isHot);
                _x setVariable [_var, _due];
            };
            if (_isHot) then {
                private _slow = _nearPeriod != _hotPeriod && {!isPlayer _x} && {!(_x getVariable ["ACME_vent_connected", false])};
                if (_due > _now + ([_hotPeriod, _nearPeriod] select _slow)) then {_due = _now; _x setVariable [_var, _due];};
                if (_slow) then {_near pushBack [_due, count _near, _x];} else {_hot pushBack [_due, count _hot, _x];};
            } else {
                _cold pushBack [_due, count _cold, _x];
            };
        };
    } forEach _set;
    _hot sort true;
    _near sort true;
    _cold sort true;
    _st set [1, _hot];
    _st set [2, _cold];
    _st set [7, count _hot + count _near + count _cold];
    _st set [8, _near];
};

private _hotQ = _st select 1;
private _coldQ = _st select 2;
private _nearQ = _st select 8;
if (count _hotQ == 0 && {count _nearQ == 0} && {count _coldQ == 0}) exitWith {_st set [6, 0]; []};
if (((_hotQ param [0, [_now + 1]]) select 0) > _now && {((_nearQ param [0, [_now + 1]]) select 0) > _now}
    && {((_coldQ param [0, [_now + 1]]) select 0) > _now}) exitWith {_st set [6, 0]; []};

// what is left of this frame's shared budget, in patients of this worker
if ((missionNamespace getVariable ["ACME_slice_frame", -1]) != diag_frameNo) then {
    ACME_slice_frame = diag_frameNo;
    ACME_slice_spent = 0;
};
private _budget = (missionNamespace getVariable ["ACME_perf_sliceBudgetMs", 1.5]) / 1000;
private _cost = (_st select 5) max 0.00001;
private _cap = 1 max floor ((_budget - ACME_slice_spent) / _cost);
private _late = 4 * (1 max floor (_budget / _cost));

private _out = [];
{
    _x params ["_queue", "_period", "_tooLate"];
    while {count _queue > 0} do {
        private _head = _queue select 0;
        private _due = _head select 0;
        if (_due > _now) exitWith {};
        if (count _out >= _cap && {count _out >= _late || {_now - _due < _tooLate}}) exitWith {};
        _queue deleteAt 0;
        private _unit = _head select 2;
        if (!isNull _unit) then {
            _out pushBack _unit;
            _unit setVariable [_var, _now + _period];
            _queue pushBack [_now + _period, 0, _unit];
        };
    };
} forEach [[_hotQ, _hotPeriod, 1], [_nearQ, _nearPeriod, 1], [_coldQ, _coldPeriod, 3]];

_st set [6, count _out];
ACME_slice_spent = ACME_slice_spent + (count _out) * _cost;
_out
