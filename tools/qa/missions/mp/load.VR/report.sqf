// What each machine works out and writes after a hold, and the comparisons between holds. Loaded after measure.sqf.
// All of this runs between the holds, so it does not count in them.

LOD_marks = createHashMap;      // hold -> [events about dead, healed, gone casualties, seconds, changes per object]
LOD_regs = createHashMap;       // hold -> the mod's lists
LOD_num = {(_this select 0) toFixed (_this select 1)};

// the 20 biggest by rate and by size: [title, [[per second, size of one, name], ...]]
LOD_topLists = {
    params ["_win", "_title", "_rows"];
    private _byRate = _rows apply {[_x select 0, _x select 1, _x select 2]};
    _byRate sort false;
    {
        [_win, format ["top %1 by rate %2", _title, _forEachIndex + 1],
            format ["%1/s, about %2 characters each, %3", [_x select 0, 2] call LOD_num, round (_x select 1), _x select 2]] call LOD_info;
    } forEach (_byRate select [0, 20]);
    private _bySize = _rows apply {[(_x select 0) * (_x select 1), _x select 0, _x select 2]};
    _bySize sort false;
    {
        [_win, format ["top %1 by size %2", _title, _forEachIndex + 1],
            format ["%1 characters/s (%2/s), %3", round (_x select 0), [_x select 1, 2] call LOD_num, _x select 2]] call LOD_info;
    } forEach (_bySize select [0, 20]);
    [_win, format ["top %1", _title], format ["%1 names seen", count _rows]] call LOD_info;
};

LOD_report = {
    scriptName "lod_report";
    params ["_win", "_n", "_secs", "_secsT", "_fr", "_ev", "_net", "_rows", "_inner", "_marks", "_pol", "_burnId", "_there"];
    _there params ["_pfhs", "_scripts", "_waits", "_objects", "_regs"];
    _secs = _secs max 0.1;
    private _m = createHashMap;     // what -> value, kept for the comparisons
    private _sum = createHashMap;   // the few numbers that go to the actor

    // ---- frames ----
    private _nf = count _fr;
    private _all = 0; private _slow50 = 0; private _slow100 = 0;
    {_all = _all + _x; if (_x > 50) then {_slow50 = _slow50 + 1}; if (_x > 100) then {_slow100 = _slow100 + 1}} forEach _fr;
    private _sorted = +_fr;
    _sorted sort true;
    private _worst = if (_nf == 0) then {0} else {_sorted select (_nf - 1)};
    private _p99 = if (_nf == 0) then {0} else {_sorted select ((floor (_nf * 0.99)) min (_nf - 1))};
    private _fps = if (_all > 0) then {_nf * 1000 / _all} else {0};
    _sum set ["fps", _fps]; _sum set ["worst", _worst]; _sum set ["p99", _p99];
    _m set ["total frame ms", if (_nf == 0) then {0} else {_all / _nf}];
    // for the growth check: how long was counted, and how many changes one seen change stands for
    _m set ["(clean seconds)", _secs]; _m set ["(timed seconds)", _secsT max 0.1]; _m set ["(scale)", (_pol param [7, 1]) max 1];
    [_win, "frames", format ["%1 casualties, %2 s, %3 frames, average %4 fps, longest frame %5 ms (%6 fps), 99 of 100 under %7 ms, over 50 ms: %8, over 100 ms: %9, diag_fps %10, diag_fpsMin %11",
        _n, [_secs, 1] call LOD_num, _nf, [_fps, 1] call LOD_num, [_worst, 1] call LOD_num, [1000 / (_worst max 0.1), 1] call LOD_num,
        [_p99, 1] call LOD_num, _slow50, _slow100, [diag_fps, 1] call LOD_num, [diag_fpsMin, 1] call LOD_num]] call LOD_info;

    // ---- handlers: how many, and their time ----
    _pfhs params ["_pfh", "_pfhN"];
    {_m set ["handlers of " + _x, _y]} forEach _pfh;
    _m set ["total handlers", _pfhN];
    _sum set ["handlers", _pfhN];
    if (_secsT > 0) then {
        private _byName = createHashMap;
        private _total = 0;
        {
            _x params ["_label", "_s", "_calls", "_max"];
            private _r = _byName getOrDefault [_label, [0, 0, 0]];
            _byName set [_label, [(_r select 0) + _s, (_r select 1) + _calls, (_r select 2) max _max]];
            _total = _total + _s;
        } forEach _rows;
        private _list = [];
        {
            _y params ["_s", "_calls", "_max"];
            private _ms = _s * 1000 / _secsT;
            _m set ["handler " + _x, _ms];
            _list pushBack [_ms, _calls / _secsT, _s * 1000 / (_calls max 1), _max * 1000, _x];
        } forEach _byName;
        _list sort false;
        private _perS = _total * 1000 / _secsT;
        _m set ["total handler ms per s", _perS];
        _sum set ["handlerMs", _perS];
        [_win, "handler time", format ["%1 handlers of %2 names timed for %3 s: %4 ms of work per second, %5 ms per frame at %6 fps",
            count _rows, count _byName, [_secsT, 1] call LOD_num, [_perS, 1] call LOD_num, [_perS / (_fps max 1), 3] call LOD_num, [_fps, 0] call LOD_num]] call LOD_info;
        {
            _x params ["_ms", "_cps", "_each", "_max", "_label"];
            [_win, format ["handler %1", _forEachIndex + 1], format ["%1 ms/s, %2 calls/s, %3 ms each, longest %4 ms, %5",
                [_ms, 2] call LOD_num, [_cps, 1] call LOD_num, [_each, 3] call LOD_num, [_max, 2] call LOD_num, _label]] call LOD_info;
        } forEach (_list select [0, 40]);
        // the mod's own clocks inside those handlers (ACME_fnc_performanceDiagnostics)
        private _in = createHashMap;
        {
            {
                _x params ["_name", "_calls", "_ms", "_max"];
                private _r = _in getOrDefault [_name, [0, 0, 0]];
                _in set [_name, [(_r select 0) + _calls, (_r select 1) + _ms, (_r select 2) max _max]];
            } forEach (_x param [4, []]);
        } forEach _inner;
        {
            _y params ["_calls", "_ms", "_max"];
            _m set ["inside " + _x, _ms / _secsT];
            [_win, "inside", format ["%1: %2 ms/s, %3 calls/s, longest %4 ms", _x, [_ms / _secsT, 2] call LOD_num, [_calls / _secsT, 1] call LOD_num, [_max, 2] call LOD_num]] call LOD_info;
        } forEach _in;
        if (count _in == 0) then {[_win, "inside", "the mod's own clocks gave no rows"] call LOD_info};
    };

    // ---- scheduled loops and waits ----
    _scripts params ["_loops", "_loopsN"];
    {_m set ["loop " + _x, _y]} forEach _loops;
    _sum set ["loops", _loopsN];
    _waits params ["_waitT", "_waitC", "_waitH"];
    {_m set [_x, _y]} forEach _waitH;
    _m set ["total timed waits", _waitT]; _m set ["total condition waits", _waitC];
    _sum set ["waits", _waitT + _waitC];
    private _eh = getEventHandlerInfo ["EachFrame", 0];
    private _dr = getEventHandlerInfo ["Draw3D", 0];
    [_win, "loops", format ["scheduled scripts not of the test %1, diag_activeScripts %2, waiting: %3 timed, %4 conditions, mission handlers: EachFrame %5, Draw3D %6 (not timed), handlers %7",
        _loopsN, diag_activeScripts, _waitT, _waitC, _eh param [2, "?"], _dr param [2, "?"], _pfhN]] call LOD_info;
    {[_win, "loop", format ["%1 x %2", _y, _x]] call LOD_info} forEach _loops;
    {if (_y > 1) then {[_win, "wait", format ["%1 x %2", _y, _x]] call LOD_info}} forEach _waitH;

    // ---- objects ----
    _objects params ["_objs", "_here", "_objN", "_hereN", "_simpleN"];
    {_m set ["objects of " + _x, _y]} forEach _objs;
    {_m set ["only here " + _x, _y]} forEach _here;
    _m set ["total objects", _objN]; _m set ["total objects only here", _hereN]; _m set ["total simple objects", _simpleN];
    _sum set ["objects", _objN]; _sum set ["onlyHere", _hereN];
    [_win, "objects", format ["%1 objects, %2 of them only on this machine, %3 simple objects", _objN, _hereN, _simpleN]] call LOD_info;
    {
        _x params ["_what", "_hash"];
        private _list = [];
        {_list pushBack [_y, _x]} forEach _hash;
        _list sort false;
        [_win, _what, ((_list select [0, 40]) apply {format ["%1 %2", _x select 1, _x select 0]}) joinString ", "] call LOD_info;
    } forEach [["objects by class", _objs], ["only here by class", _here]];

    // ---- network: events and calls that arrived ----
    private _rowsN = [];
    private _evRate = 0; private _evSize = 0;
    {
        _y params ["_c", "_b", "_s"];
        private _rate = _c / _secs; private _each = _b / (_s max 1);
        _m set [_x, _rate];
        _m set ["size of " + _x, _rate * _each];
        _rowsN pushBack [_rate, _each, _x];
        _evRate = _evRate + _rate; _evSize = _evSize + _rate * _each;
    } forEach _ev;
    _m set ["total events in", _evRate]; _m set ["total event size in", _evSize];
    _sum set ["events", _evRate]; _sum set ["eventSize", _evSize];

    // ---- network: variables (the observer) ----
    private _varRate = 0; private _varSize = 0;
    private _perObject = [];
    if (LOD_who == "watch") then {
        _pol params ["_read", "_changes", "_vars", "_example", "_polSec", "_polFrames", "_sweeps", "_scale"];
        // variables that only this machine has are its own notes, not traffic: the server says which it knows
        private _names = keys _vars;
        private _byCount = _names apply {[(_vars get _x) select 0, _x]};
        _byCount sort false;
        private _ask = (_byCount select [0, 150]) apply {_x select 1};
        LOD_ans = nil;
        LOD_ask = [clientOwner, _win, _ask apply {[_example get _x, _x]}];
        publicVariableServer "LOD_ask";
        private _answered = [{!isNil "LOD_ans" && {(LOD_ans select 0) == (_this select 0)}}, 6, [_win]] call LOD_wait;
        private _own = [];
        if (_answered) then {
            {if (!_x) then {_own pushBack (_ask select _forEachIndex)}} forEach (LOD_ans select 1);
        } else {[_win, "variables", "the server did not say which variables it knows: local ones are in the list"] call LOD_info};
        {
            _y params ["_c", "_b", "_s"];
            if (_x in _own) then {continue};
            private _rate = _c * _scale / _secs; private _each = _b / (_s max 1);
            _m set ["var " + _x, _rate];
            _m set ["size of var " + _x, _rate * _each];
            _rowsN pushBack [_rate, _each, "var " + _x];
            _varRate = _varRate + _rate; _varSize = _varSize + _rate * _each;
        } forEach _vars;
        {
            private _i = _forEachIndex; private _c = 0;
            {if !(_x in _own) then {_c = _c + _y}} forEach (_changes select _i);
            _perObject pushBack [_x, _c / _secs, _changes select _i, _own];
        } forEach _read;
        [_win, "variables", format ["%1 changes/s, about %2 characters/s, %3 objects read, each %4 times in %5 s, scaled by %8 to all casualties, reading cost %6 ms per frame, left out as local to this machine: %7",
            [_varRate, 1] call LOD_num, round _varSize, count _read, _sweeps, [_secs, 1] call LOD_num, [_polSec * 1000 / (_polFrames max 1), 2] call LOD_num, _own select [0, 25], [_scale, 2] call LOD_num]] call LOD_info;
        _m set ["total var changes", _varRate]; _m set ["total var size", _varSize];
    };
    _sum set ["vars", _varRate]; _sum set ["varSize", _varSize];
    [_win, "network in", format ["%1 events and calls per second, about %2 characters/s", [_evRate, 1] call LOD_num, round _evSize]] call LOD_info;
    [_win, "network in", _rowsN] call LOD_topLists;

    // ---- network: what the mod asked to broadcast on this machine, and what it held back ----
    _net params ["_sent", "_saved"];
    private _asked = 0; private _held = 0; private _list = [];
    {_asked = _asked + _y; _m set ["asked " + _x, _y / _secs]; _list pushBack [_y / _secs, _x]} forEach _sent;
    {_held = _held + _y} forEach _saved;
    _list sort false;
    _m set ["total asked", _asked / _secs];
    _sum set ["asked", _asked / _secs]; _sum set ["held", _held / _secs];
    [_win, "broadcasts asked by the mod's gate", format ["%1/s sent, %2/s held back as unchanged; most: %3", [_asked / _secs, 1] call LOD_num, [_held / _secs, 1] call LOD_num,
        ((_list select [0, 20]) apply {format ["%1 %2/s", _x select 1, [_x select 0, 2] call LOD_num]}) joinString ", "]] call LOD_info;

    // ---- the mod's lists ----
    LOD_regs set [_win, _regs];
    [_win, "lists", (((_regs select {(_x select 1) > 0}) apply {format ["%1 %2 (ours %3, gone %4)", _x select 0, _x select 1, _x select 3, _x select 2]}) joinString ", ")
        + format [" - %1 lists found", count _regs]] call LOD_info;

    if (isServer) then {
        {
            private _u = getUserInfo (getPlayerID _x);
            [_win, "player line", format ["%1: ping, bandwidth, desync %2", name _x, _u param [9, []]]] call LOD_info;
        } forEach allPlayers;
    };

    // ---- the meter itself, in its own hold ----
    if (_win == LOD_ctlWin) then {
        private _ping = (_ev getOrDefault ["event lod_ping", [0]]) select 0;
        private _never = (_ev getOrDefault ["event lod_neversent", [0]]) select 0;
        private _echo = (_ev getOrDefault ["call lod_fnc_echo", [0]]) select 0;
        private _want = [10, 0] select (LOD_who == "actor");
        [format ["meter %1 counts events", LOD_who], _ping == _want, format ["10 test events were sent by the actor, counted %1, expected %2 (his own do not travel)", _ping, _want]] call LOD_check;
        [format ["meter %1 leaves the mod's events alone", LOD_who], LOD_pings == 10, format ["CBA delivered %1 of the 10 test events to its own handlers here (0: the meter cut the mod off, 20: everything twice); the mod's handshake with the server: %2",
            LOD_pings, missionNamespace getVariable ["ACME_networkCompatStatus", "?"]]] call LOD_check;
        [format ["meter %1 control: an event nobody sent", LOD_who], _never == 0, format ["counted %1", _never]] call LOD_check;
        [format ["meter %1 counts network calls", LOD_who], if (LOD_rxOk < 5) then {"skip"} else {_echo == _want},
            format ["10 test calls were sent by the actor, counted %1, expected %2, counters on %3 functions", _echo, _want, LOD_rxOk]] call LOD_check;
        private _row = _rows select {(_x select 4) == _burnId};
        if (_row isEqualTo []) then {[format ["meter %1 times handlers", LOD_who], false, "the test handler was not timed"] call LOD_check} else {
            (_row select 0) params ["", "_s", "_c"];
            private _each = _s * 1000 / (_c max 1);
            [format ["meter %1 times handlers", LOD_who], _each > 0.8 && {_each < 3}, format ["a handler with 1 ms of work was read as %1 ms (%2 calls)", [_each, 2] call LOD_num, _c]] call LOD_check;
        };
        if (LOD_who == "watch") then {
            private _c = 0;
            {if ((_x select 0) isEqualTo LOD_ctlU) then {_c = (_x select 2) getOrDefault ["lod_ctlvar", 0]}} forEach _perObject;
            ["meter watch sees variables", _c >= _secs * 0.7 && {_c <= _secs * 1.3}, format ["a test variable was broadcast once a second for %1 s, seen %2 times", [_secs, 1] call LOD_num, _c]] call LOD_check;
        };
    };
    if (_win select [1] == "0") then {
        [format ["control: no casualties, no casualty traffic (%1, %2)", LOD_who, _win], ({(_x find "event ace_medical") == 0 || {(_x find "event acm_") == 0}} count (keys _ev)) == 0,
            format ["medical events with nobody hurt: %1", (keys _ev) select {(_x find "event ace_medical") == 0 || {(_x find "event acm_") == 0}}]] call LOD_check;
    };

    LOD_marks set [_win, [_marks, _secs, _perObject]];
    LOD_hist set [_win, _m];
    private _pack = [LOD_who, _win, _n, _sum];
    if (LOD_who == "actor") then {_pack call LOD_gotRep} else {LOD_rep = _pack; publicVariable "LOD_rep"};
};

// wait until this machine has worked out these holds
LOD_haveHolds = {
    private _names = _this;
    [{(_this findIf {!(_x in LOD_hist)}) < 0}, 25, _names] call LOD_wait
};

// what a change has to be at least, so that noise is not called growth
LOD_floors = [["handler ", 1], ["inside ", 1], ["handlers of ", 2], ["event ", 1], ["event (jip) ", 1], ["call ", 1], ["var ", 1], ["asked ", 1],
    ["size of ", 300], ["objects of ", 3], ["only here ", 3], ["loop ", 2], ["waits for ", 2]];
LOD_floorOf = {
    private _name = _this;
    private _i = LOD_floors findIf {(_name find (_x select 0)) == 0};
    if (_i < 0) exitWith {-1};
    (LOD_floors select _i) select 1
};

// How far a value can be off by chance, in its own unit: [hold's values, name] -> one standard deviation.
// The clock steps by 1 ms, so the time of a short handler is a count of single milliseconds; events and changes are
// counts too. A count of k is off by about the root of k. Numbers of handlers, objects and loops are exact.
LOD_noise = {
    params ["_h", "_name"];
    private _v = (_h getOrDefault [_name, 0]) max 0;
    private _starts = {(_name find _this) == 0};
    if ("handler " call _starts || {"inside " call _starts}) exitWith {
        private _t = _h getOrDefault ["(timed seconds)", 9];
        sqrt ((_v max (1 / _t)) / _t)
    };
    if ("size of " call _starts) exitWith {
        private _of = _name select [8];
        private _c = _h getOrDefault [_of, 0];
        if (_c <= 0) then {0} else {_v * ([_h, _of] call LOD_noise) / _c}
    };
    if ("event " call _starts || {"event (jip) " call _starts} || {"call " call _starts} || {"asked " call _starts} || {"var " call _starts}) exitWith {
        private _t = _h getOrDefault ["(clean seconds)", 20];
        private _one = if ("var " call _starts) then {_h getOrDefault ["(scale)", 1]} else {1};
        sqrt ((_v max (_one / _t)) * _one / _t)
    };
    0
};
// ["growth", block, [[hold, casualties], ...]]: the first hold is the one without casualties
LOD_growth = {
    scriptName "lod_growth";
    params ["", "_block", "_steps"];
    private _check = format ["growth %1 on %2", _block, LOD_who];
    if !((_steps apply {_x select 0}) call LOD_haveHolds) exitWith {[_check, "skip", "a hold is missing on this machine"] call LOD_check};
    private _base = LOD_hist get ((_steps select 0) select 0);
    private _with = _steps select [1, count _steps - 1];
    private _last = _with select (count _with - 1);
    private _lastM = LOD_hist get (_last select 0);
    private _rows = [];     // [extra at the last step, name, cost per casualty at each step, ratio, surely too fast]
    {
        private _floor = _x call LOD_floorOf;
        if (_floor < 0) then {continue};
        private _name = _x;
        private _v0 = _base getOrDefault [_name, 0];
        private _per = _with apply {(((LOD_hist get (_x select 0)) getOrDefault [_name, 0]) - _v0) / (_x select 1)};
        private _extra = _y - _v0;
        if (_extra < _floor) then {continue};
        private _first = _per select 0;
        private _end = _per select (count _per - 1);
        private _ratio = if (_first <= 0) then {-1} else {_end / _first};
        // sure only if it is still too much with both ends moved by two standard deviations towards each other
        private _firstM = LOD_hist get ((_with select 0) select 0);
        private _s0 = [_base, _name] call LOD_noise;
        private _s1 = [_firstM, _name] call LOD_noise;
        private _s2 = [_lastM, _name] call LOD_noise;
        private _high = ((_first max 0) * ((_with select 0) select 1) + 2 * sqrt (_s0 * _s0 + _s1 * _s1)) / ((_with select 0) select 1);
        private _low = (_extra - 2 * sqrt (_s0 * _s0 + _s2 * _s2)) / (_last select 1);
        // (nothing at the first step and an exact number: only listed; measured values have their noise as a floor)
        private _sure = _high > 0 && {_low > LOD_goalGrow * _high};
        _rows pushBack [_extra, _name, _per, _ratio, _sure];
    } forEach _lastM;
    _rows sort false;
    private _fast = []; private _late = []; private _maybe = [];
    private _shown = createHashMap;
    {
        _x params ["_extra", "_name", "_per", "_ratio", "_sure"];
        private _kind = (LOD_floors select (LOD_floors findIf {(_name find (_x select 0)) == 0})) select 0;
        private _c = _shown getOrDefault [_kind, 0];
        if (_c < 15) then {
            _shown set [_kind, _c + 1];
            [_block, "cost per casualty", format ["%1: at %2 casualties %3, grows by %4 (1 = as the number of casualties), %5 more than with none",
                _name, _with apply {_x select 1}, _per apply {[_x, 3] call LOD_num}, if (_ratio < 0) then {"nothing at the first step"} else {[_ratio, 2] call LOD_num}, [_extra, 2] call LOD_num]] call LOD_info;
        };
        private _line = format ["%1 (%2, now %3)", _name, if (_ratio < 0) then {"nothing at the first step"} else {"x" + ([_ratio, 2] call LOD_num)}, [_extra, 1] call LOD_num];
        if (_sure) then {_fast pushBack _line} else {if (_ratio > LOD_goalGrow) then {_maybe pushBack _line}};
        if (_ratio < 0) then {_late pushBack format ["%1 (now %2)", _name, [_extra, 1] call LOD_num]};
    } forEach _rows;
    {[_block, "faster than the casualties", _x] call LOD_info} forEach _fast;
    {[_block, "faster, but within what the measuring can be off", _x] call LOD_info} forEach _maybe;
    {[_block, "starts only with more casualties", _x] call LOD_info} forEach _late;
    [_check, _fast isEqualTo [], format ["%1 of %2 costs grow more than x%3 per casualty from %4 to %5 casualties: %6", count _fast, count _rows, LOD_goalGrow,
        (_with select 0) select 1, _last select 1, (_fast select [0, 8]) joinString "; "]] call LOD_check;
};

// ["after", hold after heal, kill and delete, the full hold before it]
LOD_after = {
    scriptName "lod_after";
    params ["", "_win", "_ref"];
    // (the lists are emptied when everything is taken away: keep them as they are now)
    private _patsNow = LOD_pats select {!isNull _x};
    private _deadNow = LOD_dead select {!isNull _x};
    private _healedNow = LOD_healed select {!isNull _x};
    if !([_win, _ref] call LOD_haveHolds) exitWith {[format ["after heal, kill, delete %1 on %2", _win, LOD_who], "skip", "a hold is missing on this machine"] call LOD_check};
    (LOD_marks get _win) params ["_marks", "_secs", "_perObject"];
    _marks params ["_dead", "_healed", "_gone"];
    {
        _x params ["_what", "_hash", "_isCheck"];
        private _sum = 0; private _names = [];
        {_sum = _sum + _y; _names pushBack format ["%1 %2/s", _x, [_y / _secs, 2] call LOD_num]} forEach _hash;
        private _text = format ["%1 events or calls in %2 s: %3", _sum, [_secs, 1] call LOD_num, (_names select [0, 15]) joinString ", "];
        if (_isCheck) then {[format ["%1 on %2: no events about %3 casualties", _win, LOD_who, _what], _sum / _secs < 0.5, _text] call LOD_check} else {[_win, "events about " + _what, _text] call LOD_info};
    } forEach [["dead", _dead, true], ["deleted", _gone, true], ["healed", _healed, false]];
    // (the list of all units a machine owns is gone through every 30 s, fn_ownerInit.sqf; whoever reads it skips the empty ones)
    private _nulls = (LOD_regs get _win) select {(_x select 2) > 0 && {(_x select 0) != "acme_clinical_ownedunits"}};
    [format ["%1 on %2: no deleted casualty in the mod's lists", _win, LOD_who], _nulls isEqualTo [], format ["lists with empty entries: %1", _nulls apply {format ["%1 %2", _x select 0, _x select 2]}]] call LOD_check;
    if (LOD_who == "watch") then {
        private _rateOf = {
            params ["_rows", "_units"];
            private _r = _rows select {(_x select 0) in _units};
            private _s = 0; private _names = createHashMap;
            {
                _x params ["", "_rate", "_changes", "_own"];
                _s = _s + _rate;
                {if !(_x in _own) then {_names set [_x, (_names getOrDefault [_x, 0]) + _y]}} forEach _changes;
            } forEach _r;
            private _l = [];
            {_l pushBack [_y, _x]} forEach _names;
            _l sort false;
            [_s / ((count _r) max 1), count _r, ((_l select [0, 12]) apply {format ["%1 %2", _x select 1, _x select 0]}) joinString ", "]
        };
        private _before = [(LOD_marks get _ref) select 2, _patsNow] call _rateOf;
        {
            // (a healed one still sends his pulse, pressure and saturation as they come back to normal: a change every few seconds)
            _x params ["_what", "_units", "_part", "_floor"];
            private _now = [_perObject, _units] call _rateOf;
            [format ["%1: %2 casualties stop sending variables", _win, _what],
                if ((_now select 1) == 0) then {"skip"} else {(_now select 0) <= (((_before select 0) * _part) max _floor)},
                format ["%1 changes/s for each of %2, before it was %3 for each casualty; most (count): %4", [_now select 0, 2] call LOD_num, _now select 1, [_before select 0, 2] call LOD_num, _now select 2]] call LOD_check;
        } forEach [["dead", _deadNow, 0.1, 0.3], ["healed", _healedNow, 0.25, 0.5]];
    };
};

// ["compare", hold before anybody was hurt, hold after everything is gone]
LOD_compare = {
    scriptName "lod_compare";
    params ["", "_from", "_to"];
    if !([_from, _to] call LOD_haveHolds) exitWith {[format ["cleanup %1 on %2", _to, LOD_who], "skip", "a hold is missing on this machine"] call LOD_check};
    private _a = LOD_hist get _from;
    private _b = LOD_hist get _to;
    private _more = {
        params ["_prefix", "_margin"];
        private _out = []; private _n = 0;
        {
            if ((_x find _prefix) == 0) then {
                _n = _n + 1;
                private _was = _a getOrDefault [_x, 0];
                if (_y - _was > _margin) then {_out pushBack format ["%1: %2, was %3", _x select [count _prefix], [_y, 1] call LOD_num, [_was, 1] call LOD_num]};
            };
        } forEach _b;
        [_out, _n]
    };
    {
        _x params ["_what", "_prefixes", "_margin", "_ignore"];
        private _left = []; private _seen = 0;
        {
            ([_x, _margin] call _more) params ["_l", "_n"];
            _left append _l; _seen = _seen + _n;
        } forEach _prefixes;
        // ACE's own blood drops on the ground stay for a while by design
        private _known = _left select {private _t = toLowerANSI _x; (_ignore findIf {(_t find _x) >= 0}) >= 0};
        _left = _left - _known;
        if (_known isNotEqualTo []) then {[_to, "left on purpose", _known joinString "; "] call LOD_info};
        [format ["cleanup %1 on %2: %3 back to the start", _to, LOD_who, _what], _left isEqualTo [], format ["%1 names compared with %2, more than then: %3 %4", _seen, _from, count _left, (_left select [0, 12]) joinString "; "]] call LOD_check;
    } forEach [
        ["handlers", ["handlers of "], 0, []],
        ["scheduled loops", ["loop "], 0, []],
        ["waiting conditions", ["waits for "], 0, []],
        ["objects", ["objects of "], 0, ["blooddrop", "bloodsplat", "blood_", "ace_drop_"]],
        ["objects only here", ["only here "], 0, ["blooddrop", "bloodsplat", "blood_", "ace_drop_"]],
        ["events and calls", ["event ", "event (jip) ", "call "], 0.3, []],
        ["broadcasts by the mod's gate", ["asked "], 0.3, []]
    ];
    private _ours = (LOD_regs get _to) select {(_x select 2) > 0 || {(_x select 3) > 0}};
    [format ["cleanup %1 on %2: the mod's lists hold no casualty", _to, LOD_who], _ours isEqualTo [], format ["%1 lists looked at, still holding: %2", count (LOD_regs get _to), _ours apply {format ["%1 (%2 gone)", _x select 0, _x select 2]}]] call LOD_check;
    if (LOD_who == "watch") then {
        private _row = ((LOD_marks get _to) select 2) select {(_x select 0) isEqualTo LOD_ctlU};
        if (_row isEqualTo []) then {[format ["control: untouched unit is quiet (%1)", _to], "skip", "the untouched unit was not read"] call LOD_check} else {
            (_row select 0) params ["", "_rate", "_changes"];
            [format ["control: untouched unit is quiet (%1)", _to], _rate <= 0.2, format ["%1 changes/s: %2", [_rate, 2] call LOD_num, keys _changes]] call LOD_check;
        };
    };
};
