// The meter. Runs on every machine. The actor opens and closes the holds (LOD_cmd), each machine measures itself.
//
// What is counted, and how:
//  event    CBA global, target, owner, server and JIP events that ARRIVE here over the network, by name. CBA sends them
//           all in the public variables CBAs and CBAu; a second listener on those two counts them. An event sent by
//           this machine is not counted here but on the machines that get it.
//  call     functions called here with remoteExec / remoteExecCall, by name. A counter is put around the functions
//           (needs allowFunctionsRecompile in description.ext).
//  var      object variables of casualties, monitors and litters that changed here, by name. The engine has no hook for
//           them, so the observer reads up to 10 casualties with their things four times a second and scales the
//           rate to all of them (10 are two of each kind; the same ones in every hold with as many casualties). It is a
//           lower bound: a value that changes twice between two looks counts once, the same value sent again not at all.
//  asked    how often the mod asked for a broadcast (ACME_fnc_setVarNet and its own counters, ACME_net_count).
//  handler  time of every CBA per-frame handler, by name. For the timed part each handler's code in CBA's two lists is
//           replaced by a stopwatch that calls it. Afterwards the original code is put back.
//  Sizes are the length of the value as text: good for comparing, not the real bytes. The real bytes of the server
//  process are in perf.csv of the run (analyse_load.py puts them beside the holds).

LOD_mode = 0;               // 0 closed, 1 clean part, 2 timed part
LOD_win = "";
LOD_n = 0;
LOD_hist = createHashMap;   // hold -> (what -> value)
LOD_pats = [];
LOD_healed = [];
LOD_dead = [];
LOD_ev = createHashMap;
LOD_evDead = createHashMap;
LOD_evHealed = createHashMap;
LOD_evNull = createHashMap;
LOD_fr = [];
LOD_frSkip = 0;
LOD_ctlWin = "";            // the hold in which the meter itself is checked
LOD_part1 = [0, 0];
LOD_part2 = [0, 0];
LOD_net = [createHashMap, createHashMap];

// ---------- events that arrive ----------
LOD_count = {
    params ["_key", "_data"];
    private _row = LOD_ev getOrDefault [_key, [0, 0, 0]];
    _row set [0, (_row select 0) + 1];
    // the size is taken from the first five and then from every 20th
    if ((_row select 2) < 5 || {(_row select 0) % 20 == 0}) then {
        _row set [1, (_row select 1) + (if (isNil "_data") then {3} else {count str _data})];
        _row set [2, (_row select 2) + 1];
    };
    LOD_ev set [_key, _row];
    // an event about a casualty who is dead, healed or gone
    if (LOD_dead isNotEqualTo [] && {!isNil "_data"}) then {
        private _list = if (_data isEqualType []) then {_data} else {[_data]};
        private _bump = {
            params ["_hash"];
            _hash set [_key, (_hash getOrDefault [_key, 0]) + 1];
        };
        private _isDead = false; private _isHealed = false; private _isNull = false;
        private _look = {
            if (_this isEqualType objNull) then {
                if (isNull _this) then {_isNull = true} else {
                    if (_this in LOD_dead) then {_isDead = true};
                    if (_this in LOD_healed) then {_isHealed = true};
                };
            };
        };
        {
            if (!isNil "_x") then {
                if (_x isEqualType []) then {{if (!isNil "_x") then {_x call _look}} forEach _x} else {_x call _look};
            };
        } forEach _list;
        if (_isDead) then {[LOD_evDead] call _bump};
        if (_isHealed) then {[LOD_evHealed] call _bump};
        if (_isNull) then {[LOD_evNull] call _bump};
    };
};
LOD_onEvent = {
    params ["_value"];
    if (LOD_mode == 1 && {!isNil "_value"} && {_value isEqualType []} && {count _value > 0}) then {
        private _name = _value select 0;
        private _data = _value param [1];
        if (_name isEqualType "") then {
            _name = toLowerANSI _name;
            private _kind = "event ";
            // a JIP event travels inside another event
            if (_name == "cba_events_eventjip" && {!isNil "_data"} && {_data isEqualType []}) then {
                _name = toLowerANSI (_data param [0, "?"]);
                _data = _data param [1];
                _kind = "event (jip) ";
            };
            if (isNil "_data") then {[_kind + _name] call LOD_count} else {[_kind + _name, _data] call LOD_count};
        };
    };
};
// A public variable has ONE handler: a second one takes the place of the first. (In the first run ours replaced CBA's on
// every client: no event of the mod arrived there any more, "No handshake within 45 seconds". On the server CBA's came
// later and replaced ours, so nothing was counted there.) So this one counts and then does CBA's own work, as in CBA's
// events\XEH_preInit.sqf. It goes on after CBA's own (init.sqf calls this), or it would be replaced again.
LOD_tapCBA = {
    "CBAs" addPublicVariableEventHandler {[_this select 1] call LOD_onEvent; (_this select 1) call CBA_fnc_localEvent};
    if (isServer) then {"CBAu" addPublicVariableEventHandler {[_this select 1] call LOD_onEvent; (_this select 1) call CBA_fnc_targetEvent}};
};
// how many of the ten test events CBA itself delivered here: 10 on every machine, or the meter disturbs the mod
LOD_pings = 0;
["LOD_ping", {LOD_pings = LOD_pings + 1}] call CBA_fnc_addEventHandler;

// ---------- functions called over the network ----------
LOD_rxO = createHashMap;    // name -> the function itself
LOD_rxHit = {
    params ["_name", "_data"];
    if (LOD_mode == 1) then {
        if (isNil "_data") then {["call " + toLowerANSI _name] call LOD_count} else {["call " + toLowerANSI _name, _data] call LOD_count};
    };
};
LOD_rxWrap = {
    params ["_name"];
    private _old = missionNamespace getVariable _name;
    if (isNil "_old" || {!(_old isEqualType {})}) exitWith {-1};
    LOD_rxO set [_name, _old];
    // _lodIn keeps a function that such a function calls itself from counting as a second network call
    private _new = compile format ["
        if (isRemoteExecuted && {isNil '_lodIn'}) then {if (isNil '_this') then {['%1'] call LOD_rxHit} else {['%1', _this] call LOD_rxHit}};
        private _lodIn = true;
        if (isNil '_this') then {call (LOD_rxO get '%1')} else {_this call (LOD_rxO get '%1')}
    ", _name];
    missionNamespace setVariable [_name, _new];
    parseNumber ((missionNamespace getVariable _name) isEqualTo _new)
};
LOD_fnc_echo = {true};
LOD_rxSetup = {
    // the lists of the mod's own config, and names found in its source that are in no list
    private _names = ("true" configClasses (configFile >> "CfgRemoteExec" >> "Functions")) apply {configName _x};
    private _listed = count _names;
    {_names pushBackUnique _x} forEach [
        "ACME_fnc_tempusLsPace", "ACME_fnc_tempusLsFeed", "ACME_fnc_tempusFeed", "ACME_fnc_equipmentRequest",
        "ACME_fnc_equipmentInventory", "ACME_fnc_equipmentMonitorAction", "ACME_fnc_equipmentAck",
        "ace_medical_status_fnc_setUnconsciousState", "acme_sked_fnc_request", "acme_sked_fnc_applyLocal",
        "ace_common_fnc_displayTextStructured", "ACME_fnc_forceWalkLocal", "ACME_fnc_clinicalTimingSync",
        "ACME_fnc_edemaSet", "ACME_fnc_ccApply", "ACM_airway_fnc_remoteSay3D", "ACME_fnc_remoteDeleteVehicle",
        "LOD_fnc_echo"
    ];
    private _ok = 0; private _refused = []; private _absent = [];
    {
        switch ([_x] call LOD_rxWrap) do {
            case 1: {_ok = _ok + 1};
            case 0: {_refused pushBack _x};
            default {_absent pushBack _x};
        };
    } forEach _names;
    LOD_rxOk = _ok;
    ["start", "network calls", format ["%1 names (%2 from CfgRemoteExec), counter on %3, refused %4 %5, not a function here %6 %7",
        count _names, _listed, _ok, count _refused, _refused, count _absent, _absent]] call LOD_info;
};

// ---------- per-frame handlers ----------
LOD_lists = ["cba_common_perFrameHandlerArray", "cba_common_eachFrameHandlerArray"];
LOD_labels = createHashMap; // handle -> label
LOD_tm = [];                // [code, seconds, calls, longest, label, handle]
LOD_tmW = [];               // the stopwatch of each row
LOD_tmH = createHashMap;    // handle -> its row
LOD_nameOf = {
    // a name for a piece of code: the function's own name, or the first function it calls, and its length
    params ["_code"];
    private _s = str _code;
    private _cut = _s select [0, 4000];
    private _name = "";
    private _m = _cut regexFind ["_fnc_scriptName\s*=\s*['""]([^'""]+)['""]/i", 0];
    if (_m isNotEqualTo []) then {_name = ((_m select 0) select 1) select 0};
    if (_name == "") then {
        {
            private _f = toLowerANSI ((_x select 0) select 0);
            if (_name == "" && {_f select [0, 4] != "cba_"}) then {_name = "in " + _f};
        } forEach (_cut regexFind ["(acme?|ace|cba)_[a-z0-9_]*fnc_[a-z0-9_]+/gi", 0]);
    };
    if (_name == "") then {_name = ((_cut select [0, 90]) splitString (toString [9, 10, 13, 32, 124])) joinString " "};
    format ["%1 ~%2", _name, count _s]
};
LOD_labelOf = {
    params ["_code", "_delay", "_handle"];
    private _l = LOD_labels getOrDefault [_handle, ""];
    if (_l == "") then {
        _l = format ["%1 every %2 s", [_code] call LOD_nameOf, _delay];
        LOD_labels set [_handle, _l];
    };
    _l
};
// how many handlers of each name there are: [name -> count, total]
LOD_pfhCount = {
    private _h = createHashMap; private _n = 0;
    {
        {
            if (!isNil "_x" && {_x isEqualType []} && {count _x >= 6}) then {
                private _f = _x select 0;
                private _w = LOD_tmH getOrDefault [_x select 5, -1];
                if (_w >= 0 && {_f isEqualTo (LOD_tmW select _w)}) then {_f = (LOD_tm select _w) select 0};
                if (_f isNotEqualTo {}) then {
                    private _l = [_f, _x select 1, _x select 5] call LOD_labelOf;
                    _h set [_l, (_h getOrDefault [_l, 0]) + 1];
                    _n = _n + 1;
                };
            };
        } forEach (missionNamespace getVariable [_x, []]);
    } forEach LOD_lists;
    [_h, _n]
};
LOD_wrapAll = {
    {
        {
            if (!isNil "_x" && {_x isEqualType []} && {count _x >= 6}) then {
                private _f = _x select 0;
                private _i = LOD_tmH getOrDefault [_x select 5, -1];
                if (_f isEqualTo {} || {_i >= 0 && {_f isEqualTo (LOD_tmW select _i)}}) then {continue};
                if (_i >= 0 && {_f isEqualTo ((LOD_tm select _i) select 0)}) then {
                    // known from an earlier hold: the same stopwatch again
                    _x set [0, LOD_tmW select _i];
                } else {
                    _i = count LOD_tm;
                    private _w = compile format ["
                        private _lodT = diag_tickTime;
                        if (isNil '_this') then {call ((LOD_tm select %1) select 0)} else {_this call ((LOD_tm select %1) select 0)};
                        private _lodD = diag_tickTime - _lodT;
                        private _lodR = LOD_tm select %1;
                        _lodR set [1, (_lodR select 1) + _lodD];
                        _lodR set [2, (_lodR select 2) + 1];
                        if (_lodD > (_lodR select 3)) then {_lodR set [3, _lodD]};
                    ", _i];
                    LOD_tm pushBack [_f, 0, 0, 0, [_f, _x select 1, _x select 5] call LOD_labelOf, _x select 5];
                    LOD_tmW pushBack _w;
                    LOD_tmH set [_x select 5, _i];
                    _x set [0, _w];
                };
            };
        } forEach (missionNamespace getVariable [_x, []]);
    } forEach LOD_lists;
};
LOD_unwrapAll = {
    private _left = 0;
    {
        {
            if (!isNil "_x" && {_x isEqualType []} && {count _x >= 6}) then {
                // a handler that ended meanwhile holds {} now: leave it
                private _w = LOD_tmH getOrDefault [_x select 5, -1];
                if (_w >= 0 && {(_x select 0) isEqualTo (LOD_tmW select _w)}) then {_x set [0, (LOD_tm select _w) select 0]; _left = _left + 1};
            };
        } forEach (missionNamespace getVariable [_x, []]);
    } forEach LOD_lists;
    _left
};
// a known load: 1 ms of work every 0.1 s, to see that the stopwatches read right
LOD_burn = {
    private _lodBurn = diag_tickTime;
    while {diag_tickTime - _lodBurn < 0.001} do {};
};
LOD_burnId = -1;

// ---------- objects, loops, lists ----------
LOD_isLocalOnly = {(netId _this) in ["", "0:0"]};
LOD_objects = {
    // [class -> count, class -> count of those only this machine has, total, only here, simple objects]
    private _all = allMissionObjects "";
    {_all append (allMissionObjects _x)} forEach ["All", "#particlesource", "#lightpoint", "#soundonvehicle", "Rope"];
    private _simple = allSimpleObjects [];
    _all append _simple;
    _all = (_all arrayIntersect _all) select {!isNull _x};
    private _h = createHashMap; private _l = createHashMap; private _here = 0;
    {
        private _c = typeOf _x;
        if (_c == "") then {_c = "model " + ((getModelInfo _x) param [0, "?"])};
        _h set [_c, (_h getOrDefault [_c, 0]) + 1];
        if (_x call LOD_isLocalOnly) then {
            _l set [_c, (_l getOrDefault [_c, 0]) + 1];
            _here = _here + 1;
        };
    } forEach _all;
    [_h, _l, count _all, _here, count _simple]
};
LOD_scripts = {
    // running scheduled scripts by name: name -> count (the test's own are left out)
    private _h = createHashMap; private _n = 0;
    {
        _x params [["_name", ""], ["_file", ""], "", ["_line", 0]];
        private _k = format ["%1 %2", _name, _file select [(count _file - 60) max 0]];
        if (((toLowerANSI _k) find "load.vr") < 0 && {((toLowerANSI _k) find "lod_") < 0} && {((toLowerANSI _file) find "mplod") < 0}
            && {!("__cur_mp" in (toLowerANSI _file))}      // (a client knows the mission by this name)
            && {!((toLowerANSI _file) in LOD_ownFiles)}) then {
            _h set [_k, (_h getOrDefault [_k, 0]) + 1];
            _n = _n + 1;
        };
    } forEach diag_activeSQFScripts;
    [_h, _n]
};
LOD_ownFiles = ["actor.sqf", "helper.sqf", "watch.sqf", "server.sqf", "measure.sqf", "medic.sqf", "log.sqf", "plan.sqf", "init.sqf", "report.sqf", "block.sqf"];
LOD_waits = {
    // things that CBA waits for: [timed ones, conditions, name -> count of the conditions]
    private _h = createHashMap;
    private _w = missionNamespace getVariable ["cba_common_waitUntilAndExecArray", []];
    {
        if (!isNil "_x" && {_x isEqualType []} && {(_x param [0, 0]) isEqualType {}}) then {
            private _k = "waits for " + ([_x select 0] call LOD_nameOf);
            _h set [_k, (_h getOrDefault [_k, 0]) + 1];
        };
    } forEach _w;
    [count (missionNamespace getVariable ["cba_common_waitAndExecArray", []]), count _w, _h]
};
// the mod's lists of casualties and devices, found by their names: [[name, entries, null entries, test casualties in it]]
LOD_registries = {
    private _out = [];
    {
        private _v = missionNamespace getVariable _x;
        if (!isNil "_v") then {
            if (_v isEqualType []) then {
                private _nulls = 0; private _ours = 0;
                {
                    private _row = if (isNil "_x") then {[]} else {if (_x isEqualType []) then {_x} else {[_x]}};
                    private _obj = _row select {!isNil "_x" && {_x isEqualType objNull}};
                    if (_obj isNotEqualTo [] && {(_obj findIf {!isNull _x}) < 0}) then {_nulls = _nulls + 1};
                    if ((_obj findIf {_x in LOD_pats}) >= 0) then {_ours = _ours + 1};
                } forEach _v;
                _out pushBack [_x, count _v, _nulls, _ours];
            };
            if (_v isEqualType createHashMap) then {_out pushBack [_x, count _v, 0, 0]};
        };
    } forEach ((allVariables missionNamespace) select {_x regexMatch "acme?_[a-z0-9_]*(patients|ownedunits|candidates|_hung|_custody|eqpending|eqdevices|handbottles)/i"});
    _out sort true;
    _out
};

// ---------- object variables, read by the observer ----------
LOD_polO = []; LOD_polV = []; LOD_polC = []; LOD_polI = 0; LOD_polSec = 0; LOD_polFrames = 0; LOD_polSweeps = 0; LOD_polOwe = 0; LOD_polScale = 1;
LOD_polEx = createHashMap;  // variable -> one object that had it change
LOD_varRows = createHashMap;
LOD_polOne = {
    params ["_i", "_first"];
    private _o = LOD_polO select _i;
    if (isNull _o) exitWith {};
    private _h = LOD_polV select _i;
    {
        private _v = _o getVariable _x;
        private _old = _h get _x;
        private _same = if (isNil "_v") then {isNil "_old"} else {!isNil "_old" && {_old isEqualTo _v}};
        if (!_same) then {
            if (isNil "_v") then {_h deleteAt _x} else {_h set [_x, _v]};
            if (!_first) then {
                private _k = toLowerANSI _x;
                private _row = LOD_varRows getOrDefault [_k, [0, 0, 0]];
                _row set [0, (_row select 0) + 1];
                if ((_row select 2) < 5 || {(_row select 0) % 20 == 0}) then {
                    _row set [1, (_row select 1) + (if (isNil "_v") then {3} else {count str _v})];
                    _row set [2, (_row select 2) + 1];
                };
                LOD_varRows set [_k, _row];
                LOD_polEx set [_k, _o];
                private _c = LOD_polC select _i;
                _c set [_k, (_c getOrDefault [_k, 0]) + 1];
            };
        };
    } forEach allVariables _o;
};
LOD_polOpen = {
    // up to 10 casualties, evenly from all; the deleted ones keep their place in the list
    private _n = count LOD_pats; private _k = _n min 10;
    private _units = [];
    for "_j" from 0 to (_k - 1) do {_units pushBack (LOD_pats select (floor (_j * _n / _k)))};
    _units = _units select {!isNull _x};
    LOD_polScale = ({!isNull _x} count LOD_pats) / ((count _units) max 1);
    // their monitor, ventilator, stand, litter and carrier
    private _more = [];
    private _carts = allMissionObjects "ACME_WheeledLitterCarrier";
    {
        private _litter = _x getVariable ["acme_sked_litter", objNull];
        _more pushBack (_x getVariable ["ACME_eq_pro", objNull]);
        _more pushBack (_x getVariable ["ACME_eq_vent", objNull]);
        _more pushBack _litter;
        _more append ((_x getVariable ["LOD_things", []]) select {!isNull _x});
        if (!isNull _litter) then {_more append (_carts select {(_x getVariable ["acme_cartLitter", objNull]) isEqualTo _litter})};
    } forEach _units;
    private _list = _units + [missionNamespace getVariable ["LOD_ctlU", objNull]] + _more;
    LOD_polO = (_list arrayIntersect _list) select {!isNull _x};
    LOD_polV = LOD_polO apply {createHashMap};
    LOD_polC = LOD_polO apply {createHashMap};
    LOD_varRows = createHashMap;
    LOD_polEx = createHashMap;
    LOD_polI = 0; LOD_polSec = 0; LOD_polFrames = 0; LOD_polSweeps = 0; LOD_polOwe = 0;
    {[_forEachIndex, true] call LOD_polOne} forEach LOD_polO;
};

// ---------- every frame ----------
LOD_scanAt = 0;
addMissionEventHandler ["EachFrame", {
    if (LOD_mode == 0) exitWith {};
    if (LOD_mode == 2) exitWith {
        // handlers that started meanwhile get a stopwatch too
        if (diag_tickTime > LOD_scanAt) then {LOD_scanAt = diag_tickTime + 0.5; call LOD_wrapAll};
    };
    // the first frames still hold the work of opening the hold
    if (LOD_frSkip > 0) then {LOD_frSkip = LOD_frSkip - 1} else {LOD_fr pushBack (diag_deltaTime * 1000)};
    if (LOD_who == "watch" && {LOD_polO isNotEqualTo []}) then {
        private _t = diag_tickTime;
        // as many as are due, so that each is read four times a second
        LOD_polOwe = (LOD_polOwe + (count LOD_polO) * 4 * diag_deltaTime) min (count LOD_polO);
        while {LOD_polOwe >= 1} do {
            LOD_polOwe = LOD_polOwe - 1;
            [LOD_polI, false] call LOD_polOne;
            LOD_polI = LOD_polI + 1;
            if (LOD_polI >= count LOD_polO) then {LOD_polI = 0; LOD_polSweeps = LOD_polSweeps + 1};
        };
        LOD_polSec = LOD_polSec + diag_tickTime - _t;
        LOD_polFrames = LOD_polFrames + 1;
    };
}];

// ---------- the commands of the actor ----------
LOD_exec = {
    params ["_cmd", ["_win", ""], ["_n", 0]];
    switch (_cmd) do {
        case "open": {
            if (LOD_mode == 2) then {call LOD_unwrapAll};
            LOD_mode = 0;
            LOD_win = _win; LOD_n = _n;
            LOD_ev = createHashMap; LOD_evDead = createHashMap; LOD_evHealed = createHashMap; LOD_evNull = createHashMap;
            LOD_fr = [];
            LOD_part2 = [0, 0];
            LOD_part1 = [diag_tickTime, 0];
            ACME_net_sent = createHashMap; ACME_net_saved = createHashMap; ACME_net_count = true;
            if (LOD_who == "watch") then {call LOD_polOpen};
            ["open", "hold", format ["%1 with %2 casualties", _win, _n]] call LOD_info;
            LOD_part1 set [0, diag_tickTime];
            LOD_frSkip = 3;
            LOD_mode = 1;
        };
        case "timed": {
            if (LOD_mode != 1) exitWith {};
            LOD_part1 set [1, diag_tickTime];
            LOD_net = [+ACME_net_sent, +ACME_net_saved];
            ACME_net_count = false;
            if (_win == LOD_ctlWin) then {LOD_burnId = [LOD_burn, 0.1] call CBA_fnc_addPerFrameHandler};
            {_x set [1, 0]; _x set [2, 0]; _x set [3, 0]} forEach LOD_tm;
            if (!isNil "ACME_fnc_performanceDiagnostics") then {["start", 60] call ACME_fnc_performanceDiagnostics};
            LOD_part2 = [diag_tickTime, 0];
            call LOD_wrapAll;
            LOD_scanAt = diag_tickTime + 0.5;
            LOD_mode = 2;
        };
        case "close": {
            if (LOD_mode == 0) exitWith {};
            private _timed = LOD_mode == 2;
            if (_timed) then {LOD_part2 set [1, diag_tickTime]; call LOD_unwrapAll} else {
                LOD_part1 set [1, diag_tickTime];
                LOD_net = [+ACME_net_sent, +ACME_net_saved];
                ACME_net_count = false;
            };
            LOD_mode = 0;
            private _rows = LOD_tm select {(_x select 2) > 0} apply {[_x select 4, _x select 1, _x select 2, _x select 3, _x select 5]};
            private _inner = [];
            if (_timed && {!isNil "ACME_fnc_performanceDiagnostics"}) then {
                _inner = (["stop"] call ACME_fnc_performanceDiagnostics) getOrDefault ["samples", []];
            };
            if (!_timed) then {_rows = []};
            private _burnId = LOD_burnId;
            if (LOD_burnId >= 0) then {[LOD_burnId] call CBA_fnc_removePerFrameHandler; LOD_burnId = -1};
            // count what is there now, in one go: the report runs later, when the next casualties may be here already
            private _there = [call LOD_pfhCount, call LOD_scripts, call LOD_waits, call LOD_objects, call LOD_registries];
            [LOD_win, LOD_n, (LOD_part1 select 1) - (LOD_part1 select 0), (LOD_part2 select 1) - (LOD_part2 select 0),
                LOD_fr, LOD_ev, LOD_net, _rows, _inner, [LOD_evDead, LOD_evHealed, LOD_evNull],
                [LOD_polO, LOD_polC, LOD_varRows, LOD_polEx, LOD_polSec, LOD_polFrames, LOD_polSweeps, LOD_polScale], _burnId, _there] spawn LOD_report;
        };
        case "ctl": {LOD_ctlWin = _win};
        case "growth": {_this spawn LOD_growth};
        case "after": {_this spawn LOD_after};
        case "compare": {_this spawn LOD_compare};
        case "end": {LOD_ended = true};
    };
};
"LOD_cmd" addPublicVariableEventHandler {(_this select 1) call LOD_exec};
