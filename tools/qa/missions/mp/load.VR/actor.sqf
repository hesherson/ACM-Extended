// The leader: makes the steps, opens and closes the holds on every machine, collects the results, writes the checks.
LOD_reps = createHashMap;       // "machine|hold" -> [casualties, numbers]
LOD_gotRep = {
    params ["_who", "_win", "_n", "_sum"];
    LOD_reps set [_who + "|" + _win, [_n, _sum]];
};
"LOD_rep" addPublicVariableEventHandler {(_this select 1) call LOD_gotRep};
LOD_tell = {
    LOD_cmd = _this;
    publicVariable "LOD_cmd";
    // in one go: the handler lists must not change while the stopwatches are put on
    isNil {LOD_cmd call LOD_exec};
};

waitUntil {time > 1 && {!isNull player} && {!isNil "LOD_meterReady"}};
"join actor" call LOD_log;
disableUserInput true;
player allowDamage false;
player setPosATL [4000, 3994, 0];
player setDir 0;
setViewDistance 400; setObjectViewDistance [300, 50]; setTerrainGrid 25;
call compile preprocessFileLineNumbers "medic.sqf";
call LOD_ready;
[0] call LOD_toMiddle;
[{!isNil "LOD_watchIn" && {!isNil "LOD_helperIn"} && {!isNil "LOD_blocks"}}, 700, []] call LOD_wait;
LOD_machines = ["server", "actor"];
if (!isNil "LOD_helperIn") then {LOD_machines pushBack "helper"};
if (!isNil "LOD_watchIn") then {LOD_machines pushBack "watch"};
["all players are in", count LOD_machines == 4, format ["%1", LOD_machines]] call LOD_check;
if (isNil "LOD_blocks") then {LOD_blocks = ["A"]};
["start", "plan", format ["blocks %1, hold %2 s and %3 s with timed handlers, build %4", LOD_blocks, LOD_tClean, LOD_tTimed, missionNamespace getVariable ["ACME_buildBatch", "unknown"]]] call LOD_info;
["start", "short cuts", "treatments run ACE's own finished-treatment code without the progress bar, animation and item use; IVs are placed by the event of a successful stick; the ventilator is started by the variables its CONNECT screen sets; one treatment in block B goes the whole way"] call LOD_info;
["start", "not counted", "variables are seen only by the observer's reading (lower bound); EachFrame and Draw3D handlers are counted, not timed; sizes are text lengths, real bytes of the server are in perf.csv"] call LOD_info;

LOD_finish = {
    if (missionNamespace getVariable ["LOD_isDone", false]) exitWith {};
    LOD_ended = true;
    publicVariable "LOD_ended";
    sleep 1;
    isNil {
        LOD_isDone = true;
        (format ["DONE|%1|%2", LOD_pass, LOD_fail]) call LOD_log;
    };
};
// however it goes, the last line comes
LOD_guard = [] spawn {
    scriptName "lod_guard";
    sleep (120 + 540 * count LOD_blocks);
    ["the run ended in time", false, format ["still in hold %1 after the time limit", LOD_win]] call LOD_check;
    call LOD_finish;
};

LOD_wins = [];                  // [hold, casualties, block, first hold of the block]
LOD_hold = {
    params ["_win", "_n", "_tClean", "_tTimed"];
    ["open", _win, _n] call LOD_tell;
    if (_win == LOD_ctlWin) then {
        // the meter's own test: ten events, ten calls, and none of a third kind
        for "_k" from 1 to 10 do {
            ["LOD_ping", [_k, "test"]] call CBA_fnc_globalEvent;
            ["test"] remoteExecCall ["LOD_fnc_echo", -clientOwner];
            sleep 0.3;
        };
        _tClean = _tClean - 3;
    };
    sleep _tClean;
    if (_tTimed > 0) then {
        ["timed", _win, _n] call LOD_tell;
        sleep _tTimed;
    };
    ["close", _win, _n] call LOD_tell;
    LOD_wins pushBack [_win, _n, _block, _base];
    sleep 0.3;
};
LOD_stateText = {
    private _h = _this;
    ((["units", "alive", "unconscious", "arrest", "bleeding", "here", "bags", "dry", "infusion", "stand", "monitor", "screen", "sensors", "lifepak", "vent", "driving", "ventO2", "mask", "hpmk", "sked", "talon", "carrier"]
        apply {format ["%1 %2", _x, _h getOrDefault [_x, "?"]]}) joinString ", ") + format [", mean blood %1 l", [_h getOrDefault ["blood", 0], 2] call LOD_num]
};
// is the load what the step says? _when is only text
LOD_loadCheck = {
    params ["_win", "_n", "_mode", "_when"];
    private _s = ["call LOD_state", []] call LOD_srv;
    if (isNil "_s") exitWith {[format ["load %1 %2", _win, _when], "skip", "no answer from the server"] call LOD_check};
    [_win, "casualties " + _when, _s call LOD_stateText] call LOD_info;
    if (_n == 0) exitWith {[format ["load %1 %2", _win, _when], (_s get "units") == 0, format ["%1 casualties, wanted none", _s get "units"]] call LOD_check};
    private _want = [["units", _n], ["alive", _n], ["unconscious", _n]];
    if (_mode == "full") then {
        private _k = _n / 5;
        _want append [["bags", _n], ["infusion", _n], ["stand", _n], ["monitor", _n], ["screen", _n], ["sensors", _n], ["lifepak", 2], ["vent", 3 * _k], ["driving", 3 * _k],
            ["ventO2", 3 * _k], ["mask", _k], ["hpmk", 4 * _k], ["sked", 2 * _k], ["talon", 2 * _k], ["carrier", _k]];
    };
    private _bad = (_want select {(_s getOrDefault [_x select 0, -1]) != (_x select 1)}) apply {format ["%1 %2, wanted %3", _x select 0, _s getOrDefault [_x select 0, -1], _x select 1]};
    [format ["load %1 %2", _win, _when], _bad isEqualTo [], format ["%1 casualties, %2: %3", _n, ["wounded only", "full treatment"] select (_mode == "full"), if (_bad isEqualTo []) then {"as planned"} else {_bad joinString "; "}]] call LOD_check;
};

// Why the tow straps of SKEDs lying still are drawn again (fn_towWebbingLocal.sqf: only when the SKED or what the handle lies on
// has moved, and every half minute on bare ground): both watched for six seconds.
LOD_towWhy = {
    params ["_win"];
    private _rows = [];
    {
        private _l = _x getVariable ["acme_sked_litter", objNull];
        if (typeOf _l == "ACME_SKED_Wrapped") then {_rows pushBack [_l, [], 0, 0, 0, [], 0, 0, 0, []]};
    } forEach (LOD_pats select {!isNull _x});
    private _t = diag_tickTime; private _next = 0; private _fr = diag_frameNo;
    while {diag_tickTime - _t < 6} do {
        waitUntil {diag_frameNo > _fr}; _fr = diag_frameNo;
        isNil {
            private _probe = diag_tickTime >= _next;
            if (_probe) then {_next = diag_tickTime + 0.2};
            {
                private _l = _x select 0; private _was = _x select 1;
                private _pose = [getPosWorldVisual _l, vectorDirVisual _l, vectorUpVisual _l];
                if (_was isNotEqualTo []) then {
                    _x set [2, (_x select 2) + 1];
                    if (_was isNotEqualTo _pose) then {_x set [3, (_x select 3) + 1]; _x set [4, (_x select 4) max (1000 * ((_was select 0) vectorDistance (_pose select 0)))]};
                };
                _x set [1, _pose];
                if (_probe) then {
                    private _at = _l modelToWorldVisualWorld ((_l getVariable ["acme_sked_towDrop", []]) param [0, getArray (configOf _l >> "acmeTowRest")]);
                    private _s = [_at, (_at select 2) + 0.4, _l, objNull] call acme_sked_fnc_dragSupport;
                    if ((_x select 5) isNotEqualTo []) then {
                        _x set [6, (_x select 6) + 1];
                        private _dz = abs ((_s select 0) - ((_x select 5) select 0));
                        if (_dz > 0.002) then {_x set [7, (_x select 7) + 1]; _x set [8, (_x select 8) max (1000 * _dz)]};
                    };
                    _x set [5, _s];
                    private _on = _s select 2;
                    (_x select 9) pushBackUnique (if (isNull _on) then {"ground"} else {if (typeOf _on == "") then {(getModelInfo _on) select 0} else {typeOf _on}});
                };
            } forEach _rows;
        };
    };
    {
        _x params ["_l", "", "_n", "_moved", "_mm", "", "_np", "_nz", "_dz", "_on"];
        [_win, "tow strap " + str (_forEachIndex + 1), format ["the SKED moved in %1 of %2 frames (at most %3 mm); what the handle lies on changed in %4 of %5 looks (at most %6 mm): %7; stowed %8, slings %9",
            _moved, _n, [_mm, 3] call LOD_num, _nz, _np, [_dz, 1] call LOD_num, _on joinString ", ", _l getVariable ["acme_waistStowed", false], _l getVariable ["acme_hoistRigged", false]]] call LOD_info;
    } forEach _rows;
};

LOD_serial = 0;
{
    private _block = _x;
    private _steps = LOD_steps get _block;
    private _base = (_steps select 0) select 0;
    private _tBlock = diag_tickTime;
    if (_forEachIndex == 0) then {["ctl", _base] call LOD_tell};
    private _have = 0;
    private _who = "server";
    sleep 4;
    {
        _x params ["_win", "_n", "_mode", "_owner"];
        private _tStep = diag_tickTime;
        if (_n > _have) then {
            ["_this spawn LOD_make; true", [_have, _n, _mode]] call LOD_srv;
            private _made = [{LOD_made >= (_this select 0) && {count LOD_pats >= (_this select 0)}}, 30, [_n]] call LOD_wait;
            [format ["casualties made for %1", _win], _made && {(LOD_pats findIf {isNull _x}) < 0}, format ["%1 of %2 are here on the client", {!isNull _x} count LOD_pats, _n]] call LOD_check;
            if (_mode == "full" && _made) then {
                sleep 6;
                private _helper = "helper" in LOD_machines;
                LOD_serial = LOD_serial + 1;
                if (_helper) then {LOD_hcmd = [LOD_serial, _have, _n]; publicVariable "LOD_hcmd"};
                [0, _have, _n] call LOD_treatAll;
                if (_helper) then {
                    private _in = [{(missionNamespace getVariable ["LOD_hdone", -1]) == LOD_serial}, 120, []] call LOD_wait;
                    if (!_in) then {[_win, "setup", "the helper was not ready in 120 s"] call LOD_info};
                } else {
                    [1, _have, _n] call LOD_treatAll;
                    [0] call LOD_toMiddle;
                };
                // the monitors take 10.8 s to start
                sleep 3;
            };
            _have = _n;
        };
        if (_owner != _who) then {
            // the same casualties, owned by this player from now on, as when a player brings them himself
            ["params ['_to']; {_x setGroupOwner _to} forEach ((LOD_pats apply {group _x}) arrayIntersect (LOD_pats apply {group _x})); true", [clientOwner]] call LOD_srv;
            private _moved = [{LOD_pats isNotEqualTo [] && {(LOD_pats findIf {!local _x}) < 0}}, 15, []] call LOD_wait;
            [format ["casualties belong to the player for %1", _win], _moved, format ["%1 of %2 are local to the actor", {local _x} count LOD_pats, count LOD_pats]] call LOD_check;
            _who = _owner;
        };
        // after the treatment the first of them have been down for long already
        if (_n > 0) then {sleep ([LOD_tSettle, 4] select (_mode == "full"))};
        [_win, _n, _mode, "before"] call LOD_loadCheck;
        [_win, _n, LOD_tClean, LOD_tTimed] call LOD_hold;
        if (_block == "B" && {_n >= 15}) then {[_win] call LOD_towWhy};
        if (_n > 0) then {
            private _after = ["call LOD_state", []] call LOD_srv;
            if (isNil "_after") then {[format ["load %1 after", _win], "skip", "no answer from the server"] call LOD_check} else {[_win, "casualties after", _after call LOD_stateText] call LOD_info};
        };
        [_win, "step", format ["took %1 s", [diag_tickTime - _tStep, 0] call LOD_num]] call LOD_info;
    } forEach _steps;

    // what grows faster than the number of casualties
    private _counts = _steps apply {_x select 1};
    if (count (_counts arrayIntersect _counts) > 2) then {
        ["growth", _block, _steps apply {[_x select 0, _x select 1]}] call LOD_tell;
    };

    // ---- a third healed, a third killed, a third deleted ----
    private _full = (_steps select (count _steps - 1)) select 0;
    private _n = _have;
    private _fate = ["_this call LOD_fate", [_n]] call LOD_srv;
    if (isNil "_fate") then {_fate = [0, 0, 0]};
    [{count LOD_dead > 0}, 5, []] call LOD_wait;
    sleep 9;
    private _is = ["call LOD_fateState", []] call LOD_srv;
    if (isNil "_is") then {_is = [-1, -1, -1]};
    [format ["%1: healed casualties are awake and do not bleed", _block], (_is select 0) == (_fate select 0), format ["%1 of %2", _is select 0, _fate select 0]] call LOD_check;
    [format ["%1: killed casualties are dead", _block], (_is select 1) == (_fate select 1), format ["%1 of %2", _is select 1, _fate select 1]] call LOD_check;
    [format ["%1: deleted casualties are gone", _block], (_is select 2) >= (_fate select 2), format ["%1 of %2", _is select 2, _fate select 2]] call LOD_check;
    ["call LOD_leftOn; true", []] call LOD_srv;
    [_block + "H", _n, 10, 0] call LOD_hold;
    ["after", _block + "H", _full] call LOD_tell;
    // (that works with the lists of healed and dead casualties: wait until it is done)
    [{(LOD_machines findIf {!((_x + "|" + (_this select 0)) in LOD_reps)}) < 0}, 12, [_block + "H"]] call LOD_wait;
    sleep 1.5;

    // ---- everything away ----
    private _litters = ["call LOD_wipe", []] call LOD_srv;
    if (isNil "_litters") then {_litters = "no answer from the server:"};
    [_block + "F", "wipe", format ["casualties, %1 litters and the things of this test are deleted", _litters]] call LOD_info;
    [{LOD_pats isEqualTo []}, 5, []] call LOD_wait;
    sleep 10;
    if (_block == "B") then {
        private _led = ["call LOD_ledgers", []] call LOD_srv;
        // (a ventilator of a casualty who is gone waits a minute for the medic it belongs to, when they are more than 5 m
        // away, and is then laid down where he was: fn_ventCustodyTick)
        private _tLed = diag_tickTime;
        while {!isNil "_led" && {(_led findIf {(_x select 1) != 0}) >= 0} && {diag_tickTime - _tLed < 75}} do {
            sleep 5;
            _led = ["call LOD_ledgers", []] call LOD_srv;
        };
        ["B", "ledgers", format ["empty after %1 s more", [diag_tickTime - _tLed, 0] call LOD_num]] call LOD_info;
        if (isNil "_led") then {["B: the server's ledgers are empty", "skip", "no answer from the server"] call LOD_check} else {
            ["B: the server's ledgers are empty", (_led findIf {(_x select 1) != 0}) < 0, format ["%1", _led]] call LOD_check;
        };
    };
    [_block + "F", 0, 12, 6] call LOD_hold;
    ["compare", _base, _block + "F"] call LOD_tell;
    [_block, "block", format ["took %1 s", [diag_tickTime - _tBlock, 0] call LOD_num]] call LOD_info;
} forEach LOD_blocks;

// ---- the results of all machines ----
[{(LOD_wins findIf {private _w = _x select 0; (LOD_machines findIf {!((_x + "|" + _w) in LOD_reps)}) >= 0}) < 0}, 20, []] call LOD_wait;
sleep 6;
{
    _x params ["_win", "_n", "_block", "_base"];
    {
        private _who = _x;
        private _r = LOD_reps getOrDefault [_who + "|" + _win, []];
        if (_r isEqualTo []) then {[format ["result of %1 for %2", _who, _win], "skip", "it did not arrive"] call LOD_check; continue};
        private _s = _r select 1;
        private _get = {_s getOrDefault [_this, 0]};
        [_win, "step on " + _who, format ["%1 casualties: %2 fps, longest frame %3 ms, handlers %4 with %5 ms/s, loops %6, waits %7, objects %8 (%9 only there), in: %10 events/s %11 characters/s, variables %12/s %13 characters/s, asked %14/s, held back %15/s",
            _n, ["fps" call _get, 1] call LOD_num, ["worst" call _get, 0] call LOD_num, "handlers" call _get, ["handlerMs" call _get, 1] call LOD_num, "loops" call _get, "waits" call _get,
            "objects" call _get, "onlyHere" call _get, ["events" call _get, 1] call LOD_num, round ("eventSize" call _get), ["vars" call _get, 1] call LOD_num, round ("varSize" call _get),
            ["asked" call _get, 1] call LOD_num, ["held" call _get, 1] call LOD_num]] call LOD_info;
        // the hold after heal, kill and delete has fewer casualties: no cost per casualty there
        private _b = LOD_reps getOrDefault [_who + "|" + _base, []];
        if (_n > 0 && {_b isNotEqualTo []} && {_win != _block + "H"}) then {
            private _z = _b select 1;
            [_win, "per casualty on " + _who, ((["handlerMs", "handlers", "waits", "objects", "onlyHere", "events", "eventSize", "vars", "varSize", "asked"]
                apply {format ["%1 %2", _x, [((_s getOrDefault [_x, 0]) - (_z getOrDefault [_x, 0])) / _n, 2] call LOD_num]}) joinString ", ")] call LOD_info;
        };
        private _goal = [LOD_goalClient, LOD_goalServer] select (_who == "server");
        [format ["frame rate %1 on %2", _win, _who], ("fps" call _get) >= _goal && {("worst" call _get) <= LOD_goalWorst},
            format ["%1 casualties: average %2 fps (goal %3), longest frame %4 ms (goal %5)", _n, ["fps" call _get, 1] call LOD_num, _goal, ["worst" call _get, 0] call LOD_num, LOD_goalWorst]] call LOD_check;
    } forEach LOD_machines;
} forEach LOD_wins;
["end", "treatments", ((keys LOD_acts) apply {format ["%1 %2", _x, LOD_acts get _x]}) joinString ", "] call LOD_info;
terminate LOD_guard;
call LOD_finish;
