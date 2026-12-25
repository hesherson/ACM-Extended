// Server: casualties, owner changes, and the comparison of all copies.
call compile preprocessFileLineNumbers "see.sqf";
// Which blocks: block.sqf, or the letters in the run's name (-Part synb runs block B, -Part synad blocks A and D).
// The server reads them: a client knows every mission by the name "__cur_mp".
call {
    private _blocks = call compile preprocessFileLineNumbers "block.sqf";
    if (isNil "_blocks" || {!(_blocks isEqualType [])}) then {_blocks = ["A", "B", "C", "D"]};
    private _letters = ((toLowerANSI missionName) regexFind ["mpsyn([a-h]+)[0-9]", 0]) param [0, []];
    if (count _letters > 1) then {_blocks = ((toUpperANSI ((_letters select 1) select 0)) splitString "")};
    SYN_blocks = _blocks;
    publicVariable "SYN_blocks";
};
SYN_t0 = systemTimeUTC;
SYN_base = (SYN_t0 select 3) * 3600 + (SYN_t0 select 4) * 60 + (SYN_t0 select 5);
publicVariable "SYN_base";
publicVariable "SYN_cas";
SYN_machines = ["server", "actor", "helper", "watch"];
SYN_limit = 4.2;            // the task's 3 s, and one sampling step on each side
SYN_phase = ["start", 0];
SYN_extra = 0;              // more time in the phase in which the server itself stands still
SYN_D = createHashMap;      // "label|machine" -> name -> [value, text, clock time of its last change]
SYN_H = createHashMap;      // "label|machine" -> [clock time of the last sample, is the owner]
SYN_first = createHashMap;  // "label|machine" -> clock time of the first sample
SYN_own = createHashMap;    // label -> [owner machine, clock time he took over, values that must not jump]
SYN_dirty = createHashMap;  // label -> names that changed since the last comparison
SYN_open = createHashMap;   // "label|machine" -> name -> [unequal since, longest, owner value, other value, phase, clock time of the owner]
SYN_bad = createHashMap;    // "label|machine" -> [[name, seconds, open]], since the last verdict
SYN_long = createHashMap;   // "label|machine" -> [longest tolerated difference, name]
SYN_seenN = createHashMap;  // "label|machine" -> number of comparisons since the last verdict
SYN_names = createHashMap;  // "label|machine" -> local names while owner
SYN_unknown = createHashMap; // names that are not in the source table
SYN_lostAll = createHashMap; // local names a new owner did not have
SYN_jumps = [];             // [label, from, to, texts, ok]

// Values a new owner must go on from: [name, largest change that is still normal within two samples, what it is].
SYN_watchVals = [
    ["ace_medical_bloodvolume", 0.06, "blood volume (L)"],
    ["ace_medical_heartrate", 12, "heart rate"],
    ["ace_medical_spo2", 3, "SpO2"],
    ["acme_hypo_temp", 0.2, "temperature"],
    ["acm_breathing_respirationrate", 4, "breathing rate"],
    ["acme_hypo_cumloss", 0.05, "blood loss counted for cooling (L)"],
    ["#bags", 25, "fluid left in the bags (ml)"]
];
SYN_watchOf = {
    // [values by name] -> the watched values, "#nil" where there is none
    params ["_d"];
    SYN_watchVals apply {
        private _n = _x select 0;
        if (_n == "#bags") then {
            private _sum = 0;
            private _map = (_d getOrDefault ["acm_circulation_iv_bags", ["#nil"]]) select 0;
            if (_map isEqualType []) then {
                {{if (_x isEqualType [] && {count _x > 1}) then {_sum = _sum + (_x select 1)}} forEach (_x select 1)} forEach _map;
            };
            _sum
        } else {(_d getOrDefault [_n, ["#nil"]]) select 0}
    }
};

["SYN_smp", {
    params ["_m", "_l", "_t", "_isOwner", "_changes", "_full"];
    private _k = _l + "|" + _m;
    private _dirty = SYN_dirty getOrDefault [_l, createHashMap];
    SYN_dirty set [_l, _dirty];
    if (_full || {!(_k in SYN_D)}) then {
        // the first sample of this machine, or of a player who joined again: whatever it does not have counts from now on
        SYN_D set [_k, createHashMap]; SYN_open deleteAt _k; SYN_first set [_k, _t];
        {{_dirty set [_x, true]} forEach (keys (SYN_D getOrDefault [_l + "|" + _x, createHashMap]))} forEach SYN_machines;
    };
    private _d = SYN_D get _k;
    {
        _x params ["_n", "_v"];
        _d set [_n, [_v, str _v, _t]];
        _dirty set [_n, true];
    } forEach _changes;
    SYN_H set [_k, [_t, _isOwner]];
    if (_isOwner) then {
        private _now = [_d] call SYN_watchOf;
        private _was = SYN_own getOrDefault [_l, ["", 0, [], 0]];
        _was params ["_from", "_since", "_vals", "_lastT"];
        if (_from != _m && {_t < _lastT}) exitWith {};       // (a late packet of the owner before)
        // (the owner before sends his last numbers when he loses him: they take a moment, and the new one first counts
        // after a second)
        if (_from != "" && {_from != _m} && {_t < _lastT + 0.4}) exitWith {};
        if (_from != _m) then {
            _since = _t;
            if (_from != "") then {[_l, _from, _m, _vals, _now, _t - _lastT] call SYN_handover};
        };
        SYN_own set [_l, [_m, _since, _now, _t]];
    };
}] call CBA_fnc_addEventHandler;
["SYN_kept", {params ["_l", "_m", "_names"]; SYN_names set [_l + "|" + _m, _names]}] call CBA_fnc_addEventHandler;

// Somebody else owns the casualty now: did a value jump, and what did the new owner not get?
SYN_handover = {
    params ["_l", "_from", "_to", "_before", "_after", "_gap"];
    private _txt = []; private _jump = [];
    {
        _x params ["_n", "_max", "_what"];
        private _a = _before select _forEachIndex; private _b = _after select _forEachIndex;
        if (_a isEqualType 0 && {_b isEqualType 0}) then {
            private _dif = _b - _a;
            // (more time between the two samples: more change is normal)
            // (under compressions the breathing rate is drawn anew each second, 20 to 30: fnc_updateRespirationRate.sqf)
            private _drawn = _n == "acm_breathing_respirationrate" && {(_l find "_cpr") > 0};
            if (!_drawn && {abs _dif > _max * (1 max (_gap / 2))}) then {_jump pushBack format ["%1 %2 to %3", _what, _a toFixed 3, _b toFixed 3]};
            _txt pushBack format ["%1 %2", _n, _dif toFixed 3];
        } else {
            if (_a isEqualType 0 && {_a != 0}) then {_jump pushBack format ["%1 %2 to nothing", _what, _a toFixed 3]};
        };
    } forEach SYN_watchVals;
    SYN_jumps pushBack [_l, _from, _to, _jump, SYN_phase select 0];
    (format ["HAND|%1|%2|%3 to %4|%5 s between the samples|jumps %6|changes %7", SYN_phase select 0, _l, _from, _to, _gap toFixed 2, _jump, _txt]) call SYN_info;
    [_l, _from, _to, SYN_phase select 0] spawn {
        params ["_l", "_from", "_to", "_ph"];
        sleep 7;
        if (((SYN_own getOrDefault [_l, [""]]) select 0) != _to) exitWith {};
        private _had = SYN_names getOrDefault [_l + "|" + _from, []];
        private _has = SYN_names getOrDefault [_l + "|" + _to, []];
        private _lost = _had - _has;
        {SYN_lostAll set [_x, (SYN_lostAll getOrDefault [_x, []]) + [_l + " " + _from + ">" + _to]]} forEach _lost;
    };
};

SYN_empty = [false, 0, "", [], "#none"];
SYN_soft = createHashMap;    // names where one machine had nothing and another an empty value
SYN_same = {
    // equal, with room for rounding in numbers
    params ["_a", "_b", ["_tol", 0.002]];
    if (_a isEqualTo _b) exitWith {true};
    if (_a isEqualType 0 && {_b isEqualType 0}) exitWith {abs (_a - _b) <= (_tol max (0.0005 * ((abs _a) max (abs _b))))};
    if !(_a isEqualType [] && {_b isEqualType []}) exitWith {false};
    if (count _a != count _b) exitWith {false};
    private _ok = true;
    {if !([_x, _b select _forEachIndex, _tol] call SYN_same) exitWith {_ok = false}} forEach _a;
    _ok
};
// What a new casualty is given on his own machine as he is made. The others may not have it yet, and every reader takes
// the same value when it is missing.
SYN_start = createHashMapFromArray [
    ["acm_infection_metabolic_demand", 1], ["acm_infection_coag_mult", 1], ["acm_infection_infection_eligibletime", -1],
    ["acm_infection_infection_nextstagetime", -1], ["acm_infection_sepsis_onset", -1], ["acm_burns_airwayburnonset", -1],
    ["acm_burns_infectionriskmult", 1], ["acm_burns_lastburnat", -1], ["acm_burns_burnsurface", [0,0,0,0,0,0]],
    ["acm_burns_burnprotected", [false,false,false,false,false,false]], ["acm_ophthalmology_eyeinjuries", [1,1]],
    ["acm_ophthalmology_eyeshieldindex", -1], ["acm_ophthalmology_eyeshieldappliedat", -1],
    // (a new body takes over from the old one what was sent last, so "nothing" is not sent again)
    ["acme_hrtarget_circ", -1], ["acme_ca_coagbasemult", 1]
];
// Sent only once it has moved by more than a hair: nobody can see these differences.
SYN_coarse = ["acme_coag_extramult", "acme_ca_coagmult", "acme_ca_coagbasemult", "acme_aspiration_rrdrive", "acme_aspiration_spo2penalty"];
SYN_equal = {
    // [name, reference value, other value]
    params ["_n", "_a", "_b"];
    // nothing on one machine and an empty value on the other: every reader takes both as "no"
    if (_a isEqualTo "#nil" && {_b in SYN_empty}) exitWith {SYN_soft set [_n, true]; true};
    if (_b isEqualTo "#nil" && {_a in SYN_empty}) exitWith {SYN_soft set [_n, true]; true};
    if (_n in SYN_start && {"#nil" in [_a, _b]} && {(SYN_start get _n) in [_a, _b]}) exitWith {SYN_soft set [_n, true]; true};
    // (the other machine still plays the way into the pose he has on his own: a new body that puts its weapon away)
    if (_n == "#anim" && {_a isEqualType ""} && {_b isEqualType ""} && {_a != ""}
        && {(_b find ("_" + _a)) >= 0 || {(_a find ("_" + _b)) >= 0 && {_b != ""}}}) exitWith {true};
    if (_n == "#place") exitWith {
        if !(_a isEqualType [] && {_b isEqualType []}) exitWith {false};
        private _dx = (_a select 0) - (_b select 0); private _dy = (_a select 1) - (_b select 1); private _dz = (_a select 2) - (_b select 2);
        private _turn = abs ((_a select 3) - (_b select 3)); _turn = _turn min (360 - _turn);
        sqrt (_dx * _dx + _dy * _dy) <= 0.3 && {abs _dz <= 0.3} && {_turn <= 15}
    };
    [_a, _b, [0.002, 0.05] select (_n == "#speed" || {_n in SYN_coarse})] call SYN_same
};
SYN_short = {
    // the first different part of two values, for the log
    params ["_a", "_b", ["_path", ""]];
    // (a place is compared with more room than its numbers: no single one of them has to be "different")
    if (_path == "" && {_a isEqualType []} && {_b isEqualType []} && {count _a == 4} && {count _b == 4} && {(_a + _b) findIf {!(_x isEqualType 0)} < 0}) exitWith {["", str _a, str _b]};
    if (_a isEqualType [] && {_b isEqualType []} && {count _a == count _b} && {count _a > 0}) exitWith {
        private _r = [_path, "?", "?"];
        {
            private _o = _b select _forEachIndex;
            if !([_x, _o] call SYN_same) exitWith {
                private _step = if (_x isEqualType [] && {count _x == 2} && {(_x select 0) isEqualType ""} && {_o isEqualType []} && {(_o param [0, ""]) isEqualTo (_x select 0)}) then {_x select 0} else {str _forEachIndex};
                _r = [_x, _o, _path + "/" + _step] call SYN_short;
            };
        } forEach _a;
        _r
    };
    [_path, (str _a) select [0, 160], (str _b) select [0, 160]]
};
SYN_report = {
    // one line for one difference that lasted too long
    params ["_l", "_m", "_n", "_row", "_isOpen"];
    _row params ["_since", "_len", "_ov", "_cv", "_ph", "_owner"];
    private _k = _l + "|" + _m;
    private _bad = SYN_bad getOrDefault [_k, []];
    _bad pushBack [_n, _len, _isOpen];
    SYN_bad set [_k, _bad];
    if (count _bad > 25) exitWith {};       // (the names of the rest are in the verdict line)
    ([_ov, _cv] call SYN_short) params ["_path", "_a", "_b"];
    private _c = [_n] call SYN_classOf;
    (format ["DIFF|%1|%2|%3|%4%5|%6 s%7|%8 has %9|%3 has %10|%11|%12", _ph, _l, _m, _n, _path, _len toFixed 1, ["", " and still different"] select _isOpen,
        _owner, _a, _b, if (_c isEqualTo 0) then {"sent at every change"} else {if (_c isEqualTo -1) then {"not in the source table"} else {format ["sent every %1 s", _c]}},
        [_n] call SYN_seeText]) call SYN_info;
};
SYN_limitOf = {
    params ["_n"];
    private _c = [_n] call SYN_classOf;
    SYN_limit + SYN_extra + (if (_c isEqualType 0) then {_c max 0} else {0})
};
SYN_close = {
    // [label, machine, name, still different]: ends an open difference, reports it if it lasted too long
    params ["_l", "_m", "_n", "_isOpen"];
    private _k = _l + "|" + _m;
    private _open = SYN_open getOrDefault [_k, createHashMap];
    private _row = _open getOrDefault [_n, []];
    if (_row isEqualTo []) exitWith {};
    if (!_isOpen) then {_open deleteAt _n};
    if ((_row select 1) > ([_n] call SYN_limitOf)) then {[_l, _m, _n, _row, _isOpen] call SYN_report} else {
        private _lg = SYN_long getOrDefault [_k, [0, ""]];
        if ((_row select 1) > (_lg select 0)) then {SYN_long set [_k, [_row select 1, _n]]};
    };
};
SYN_pair = {
    // compares these names of one casualty between the reference machine and another one
    params ["_l", "_ref", "_refSince", "_m", "_names"];
    private _k = _l + "|" + _m;
    private _rd = SYN_D get (_l + "|" + _ref); private _cd = SYN_D get _k;
    private _refFirst = SYN_first getOrDefault [_l + "|" + _ref, 0]; private _curFirst = SYN_first getOrDefault [_k, 0];
    private _now = ((SYN_H get (_l + "|" + _ref)) select 0) min ((SYN_H get _k) select 0);
    private _open = SYN_open getOrDefault [_k, createHashMap];
    SYN_open set [_k, _open];
    // a dead body comes to rest by itself on every machine: its pose is not sent by the game, its place only roughly
    private _dead = ((_rd getOrDefault ["#alive", [true]]) select 0) isEqualTo false;
    // (the loops of a dead body stand still: what is sent only now and then keeps its last sent value on the others)
    if (_dead) then {_names = (_names - ["#anim", "#place"]) select {private _k = [_x] call SYN_classOf; !(_k isEqualType 0 && {_k > 0})}};
    {
        private _n = _x;
        private _r = _rd getOrDefault [_n, ["#nil", """#nil""", _refFirst]]; private _c = _cd getOrDefault [_n, ["#nil", """#nil""", _curFirst]];
        if ((_r select 1) isEqualTo (_c select 1) || {[_n, _r select 0, _c select 0] call SYN_equal}) then {
            if (_n in _open) then {[_l, _m, _n, false] call SYN_close};
        } else {
            private _row = _open getOrDefault [_n, []];
            if (_row isEqualTo []) then {
                _row = [((_r select 2) max (_c select 2)) max _refSince, 0, "", "", SYN_phase select 0, _ref];
                _open set [_n, _row];
                if (([_n] call SYN_classOf) isEqualTo -1) then {SYN_unknown set [_n, true]};
            };
            // Both copies still moving: only late. One of them standing still while they differ: wrong.
            private _len = (_now - (_row select 0)) min ((_now - (_r select 2)) max (_now - (_c select 2)));
            if (_len >= (_row select 1)) then {_row set [1, _len]; _row set [2, _r select 0]; _row set [3, _c select 0]};
        };
    } forEach _names;
};
SYN_compare = {
    params ["_l"];
    private _own = SYN_own getOrDefault [_l, ["", 0]];
    _own params ["_o", "_since"];
    private _ok = _l + "|" + _o;
    if (_o == "" || {!(_ok in SYN_H)}) exitWith {};
    private _newest = 0;
    private _here = SYN_machines select {(_l + "|" + _x) in SYN_H};
    {_newest = _newest max ((SYN_H get (_l + "|" + _x)) select 0)} forEach _here;
    // a machine that is loading, gone or standing still is left out until it speaks again
    private _live = _here select {((SYN_H get (_l + "|" + _x)) select 0) > _newest - 2.5};
    if !(_o in _live) exitWith {};
    private _dirty = SYN_dirty getOrDefault [_l, createHashMap];
    private _last = SYN_lastOwner getOrDefault [_l, ""];
    if (_last != _o) then {
        // measured against the new owner from now on
        {
            private _m = _x; private _k = _l + "|" + _m;
            {[_l, _m, _x, false] call SYN_close} forEach (keys (SYN_open getOrDefault [_k, createHashMap]));
        } forEach SYN_machines;
        SYN_lastOwner set [_l, _o];
        {{_dirty set [_x, true]} forEach (keys (SYN_D get (_l + "|" + _x)))} forEach _here;
    };
    {
        private _m = _x; private _k = _l + "|" + _m;
        private _names = (keys _dirty) select {!(_x in SYN_drawn) && {!(([_x] call SYN_classOf) isEqualType "")}};
        {if !(_x in SYN_drawn) then {_names pushBackUnique _x}} forEach (keys (SYN_open getOrDefault [_k, createHashMap]));
        [_l, _o, _since, _m, _names] call SYN_pair;
        SYN_seenN set [_k, (SYN_seenN getOrDefault [_k, 0]) + 1];
    } forEach (_live - [_o]);
    if ("actor" in _live) then {
        {[_l, "actor", 0, _x, SYN_drawn] call SYN_pair} forEach (_live - ["actor", "server"]);
    };
    // a silent machine must still see these names when it speaks again
    if (count _live == count _here) then {SYN_dirty set [_l, createHashMap]};
};
SYN_lastOwner = createHashMap;
[] spawn {
    while {true} do {
        {
            private _l = _x select 0;
            isNil {[_l] call SYN_compare};
            sleep 0.03;
        } forEach (+SYN_cas);
        sleep 0.5;
    };
};

// ---- the server's part of the steps: called by name through SYN_do ----
SYN_objOf = {params ["_l"]; private _i = SYN_cas findIf {(_x select 0) == _l}; if (_i < 0) then {objNull} else {(SYN_cas select _i) select 1}};
SYN_idOf = {
    params ["_m"];
    if (_m == "server") exitWith {2};
    owner (missionNamespace getVariable [["MPX_actor", "MPX_helperUnit"] select (_m == "helper"), objNull])
};
SYN_sPhase = {params ["_name", ["_extra", 0]]; SYN_phase = [_name, serverTime]; SYN_extra = _extra; ("PHASE|" + _name) call SYN_log; true};
SYN_sMake = {
    // [[label, kind], ...]: a downed soldier each, in his own group, 5 m apart in two rows
    params ["_rows"];
    {
        _x params ["_l", ["_kind", ""]];
        private _i = _forEachIndex;
        private _g = createGroup [west, true];
        private _u = _g createUnit ["B_Soldier_F", [3990 + 5 * (_i % 6), 4001.8 + 7 * floor (_i / 6), 0], [], 0, "CAN_COLLIDE"];
        _u setDir 90; _u allowDamage false; _u disableAI "ALL";
        removeAllWeapons _u; removeVest _u; removeBackpack _u;
        [_u, true, 1e6, true] call ace_medical_fnc_setUnconscious;
        [_u, _kind, _l] spawn {
            params ["_u", "_kind", "_l"];
            sleep 6;
            // (a small wound: an AI without any injury has no running vital signs)
            [_u, 0.35, "leftleg", "stab"] call ace_medical_fnc_addDamageToUnit;
            // (a hit this small makes a graze, which is no hole: the two holes are written down as the mod does for a deep one)
            if (_kind == "holes") then {{[_u, 0.4, "body", "bullet"] call ace_medical_fnc_addDamageToUnit; [_u, 61, _x] call ACME_fnc_chestSealTrackWound} forEach [0.5, 0.6]};
            if (_kind == "bleeds") then {{[_u, 0.6, _x, "bullet"] call ace_medical_fnc_addDamageToUnit} forEach ["rightarm", "rightleg"]};
            if (_kind == "arrest") then {sleep 3; [_u, 1] call ACME_fnc_arrestLocal};
            _u setVariable ["syn_probe_same", _l, true];
        };
        SYN_cas pushBack [_l, _u];
    } forEach _rows;
    publicVariable "SYN_cas";
    count SYN_cas
};
SYN_sAdd = {params ["_l", "_u"]; SYN_cas pushBack [_l, _u]; publicVariable "SYN_cas"; true};
SYN_sGroupOwner = {
    // [labels, machine]: the whole group goes to another machine
    params ["_ls", "_m"];
    private _id = [_m] call SYN_idOf;
    _ls apply {(group ([_x] call SYN_objOf)) setGroupOwner _id}
};
SYN_sVest = {params ["_l"]; private _u = [_l] call SYN_objOf; ["SYN_vest", [_u], _u] call CBA_fnc_targetEvent; true};
SYN_sArrest = {params ["_l", "_rhythm"]; [[_l] call SYN_objOf, _rhythm] call ACME_fnc_arrestLocal; true};
SYN_sHeart = {
    // [label]: [in arrest, rhythm, when his pulse came back last, since when the arrest] as the server has it
    params ["_l"]; private _u = [_l] call SYN_objOf;
    [_u getVariable ["ace_medical_inCardiacArrest", false], _u getVariable ["ACM_circulation_Cardiac_RhythmState", -9], _u getVariable ["ACM_circulation_ROSC_Time", 0], _u getVariable ["ACM_circulation_CardiacArrest_Time", -1]]
};
SYN_sSetOwner = {
    // [labels, machine]: setOwner on the soldier himself (the engine may refuse this for a soldier in a group)
    params ["_ls", "_m"];
    private _id = [_m] call SYN_idOf;
    _ls apply {([_x] call SYN_objOf) setOwner _id}
};
SYN_sJoin = {
    // [labels, machine]: they join that player's group
    params ["_ls", "_m"];
    private _pl = missionNamespace getVariable [["MPX_actor", "MPX_helperUnit"] select (_m == "helper"), objNull];
    (_ls apply {[_x] call SYN_objOf}) joinSilent (group _pl);
    true
};
SYN_sPlayersOneGroup = {[MPX_actor] joinSilent (group MPX_helperUnit); true};
SYN_sLeader = {
    params ["_m"];
    private _pl = missionNamespace getVariable [["MPX_actor", "MPX_helperUnit"] select (_m == "helper"), objNull];
    [group _pl, _pl] remoteExecCall ["selectLeader", groupOwner (group _pl)];
    true
};
SYN_sApart = {
    // [labels]: each back into a group of his own, which the server makes and owns
    params ["_ls"];
    {[[_x] call SYN_objOf] joinSilent (createGroup [west, true])} forEach _ls;
    [MPX_actor] joinSilent (createGroup [west, true]);
    // (a new group stays with the machine its first soldier was on)
    [{{(group ([_x] call SYN_objOf)) setGroupOwner 2} forEach _this}, _ls, 0.5] call CBA_fnc_waitAndExecute;
    true
};
SYN_sFlip = {
    // [labels, machine]: away and back within a third of a second
    params ["_ls", "_m"];
    private _id = [_m] call SYN_idOf;
    {(group ([_x] call SYN_objOf)) setGroupOwner _id} forEach _ls;
    [{params ["_ls"]; {(group ([_x] call SYN_objOf)) setGroupOwner 2} forEach _ls}, [_ls], 0.3] call CBA_fnc_waitAndExecute;
    true
};
SYN_sLitterOwner = {
    params ["_l", "_m"];
    private _lit = ([_l] call SYN_objOf) getVariable ["acme_sked_litter", objNull];
    if (isNull _lit) exitWith {"no litter"};
    [_lit setOwner ([_m] call SYN_idOf), typeOf _lit]
};
SYN_sProp = {
    // [class, place, direction]
    params ["_cls", "_pos", "_dir"];
    private _o = createVehicle [_cls, _pos, [], 0, "CAN_COLLIDE"];
    _o setDir _dir; _o setPosATL _pos;
    _o
};
SYN_sStall = {
    // the server does nothing else for this long: one frame that lasts _s seconds
    params ["_s"];
    [{
        params ["_s"];
        private _t = diag_tickTime;
        for "_i" from 0 to 1e8 do {if (diag_tickTime - _t > _s) exitWith {}};
        (format ["STALL|the server stood still for %1 s", (diag_tickTime - _t) toFixed 2]) call SYN_info;
    }, [_s], 0.2] call CBA_fnc_waitAndExecute;
    true
};
SYN_sOwners = {params ["_ls"]; _ls apply {(SYN_own getOrDefault [_x, [""]]) select 0}};
SYN_sValue = {
    // [label, name] -> [[machine, value], ...] as each machine last sent it ("#nil" where it has none)
    params ["_l", "_n"];
    private _r = [];
    {
        private _k = _l + "|" + _x;
        if (_k in SYN_H) then {_r pushBack [_x, ((SYN_D get _k) getOrDefault [_n, ["#nil"]]) select 0, (call SYN_clock) - ((SYN_H get _k) select 0)]};
    } forEach SYN_machines;
    _r
};
SYN_sWorkers = {
    // [label]: what runs for him on the server: [local here, bleeding, worker that clots, tourniquet on, worker below a tourniquet,
    //  on his side, seconds since that was looked at, CS in him, its worker]
    params ["_l"];
    private _u = [_l] call SYN_objOf;
    [
        local _u,
        _u getVariable ["ace_medical_woundBleeding", 0], (_u getVariable ["ACM_damage_Coagulation_PFH", -1]) != -1,
        (_u getVariable ["ace_medical_tourniquets", [0,0,0,0,0,0]]) isNotEqualTo [0,0,0,0,0,0], (_u getVariable ["ACM_disability_TourniquetEffects_PFH", -1]) != -1,
        _u getVariable ["ACM_airway_RecoveryPosition_State", false], CBA_missionTime - ((_u getVariable ["ACME_recoveryWatch", ["", -1000]]) select 1),
        _u getVariable ["ACM_CBRN_chemical_cs_Buildup", 0], (_u getVariable ["ACM_CBRN_chemical_cs_PFH", -1]) in (_u getVariable ["ACM_CBRN_LocalHandlers", []])
    ]
};
SYN_sRecover = {
    // [labels] -> labels whose owner still has work to take over
    params ["_ls"];
    _ls select {
        private _o = (SYN_own getOrDefault [_x, [""]]) select 0;
        private _k = _x + "|" + _o;
        (_k in SYN_D) && {(((SYN_D get _k) getOrDefault ["#recover", [false]]) select 0) isEqualTo true}
    }
};
SYN_sVerdict = {
    // [block, labels]: one line for each casualty and machine; the counters start again
    params ["_b", "_ls", ["_only", []]];
    private _n = 0;
    {
        private _l = _x;
        private _owner = (SYN_own getOrDefault [_l, ["nobody"]]) select 0;
        {
            private _m = _x; private _k = _l + "|" + _m;
            private _id = format ["%1.agree.%2.%3", _b, _l, _m];
            private _samples = SYN_seenN getOrDefault [_k, 0];
            {[_l, _m, _x, true] call SYN_close} forEach (keys (SYN_open getOrDefault [_k, createHashMap]));
            private _bad = SYN_bad getOrDefault [_k, []];
            private _probe = _bad select {(_x select 0) == "syn_probe_differs"};
            _bad = _bad - _probe;
            private _drawn = _bad select {(_x select 0) in SYN_drawn};
            _bad = _bad - _drawn;
            private _text = {if (_this isEqualTo []) then {"none"} else {
                (_this apply {format ["%1 %2 s%3", _x select 0, (_x select 1) toFixed 1, ["", "+"] select (_x select 2)]}) joinString ", "}};
            (SYN_long getOrDefault [_k, [0, ""]]) params ["_lg", "_lgName"];
            private _names = count (SYN_D getOrDefault [_k, createHashMap]);
            private _seen = {
                if (_m in ["actor", "server"]) exitWith {};
                [format ["%1.seen.%2.%3", _b, _l, _m], _drawn isEqualTo [], format ["attached things, hidden body and animation speed against the actor's game|too long: %1", _drawn call _text]] call SYN_case;
            };
            switch (true) do {
                // (the owner is what the others are compared with. What he sees himself is still held against the actor's game)
                case (_m == _owner && {_samples == 0}): {if (_names >= 20) then {[] call _seen}};
                case (_samples < 5 || {_names < 20}): {
                    [_id, format ["only %1 comparisons with %2 names from this machine", _samples, _names]] call SYN_skipped;
                };
                default {
                    [_id, _bad isEqualTo [], format ["%1 names, %2 comparisons, owner now %3|too long: %4|longest within the limit %5 s %6",
                        _names, _samples, _owner, _bad call _text, _lg toFixed 1, _lgName]] call SYN_case;
                    [] call _seen;
                };
            };
            if (_probe isNotEqualTo []) then {SYN_probeFound pushBackUnique _m};
            SYN_bad deleteAt _k; SYN_long deleteAt _k; SYN_seenN deleteAt _k; SYN_open deleteAt _k;
            private _dirty = SYN_dirty getOrDefault [_l, createHashMap];
            {_dirty set [_x, true]} forEach (keys (SYN_D getOrDefault [_k, createHashMap]));
            SYN_dirty set [_l, _dirty];
            _n = _n + 1;
        } forEach (if (_only isEqualTo []) then {SYN_machines} else {_only});
    } forEach _ls;
    _n
};
SYN_probeFound = [];
SYN_sProbe = {SYN_probeFound};
SYN_sJumps = {
    // the owner changes so far, and forget them
    private _r = +SYN_jumps; SYN_jumps = []; _r
};
SYN_list = {
    // [what, names]: a long list in several lines (a log line holds about 1000 characters)
    params ["_what", "_names"];
    _names sort true;
    for "_i" from 0 to (count _names - 1) step 20 do {
        (format ["%1|%2 names|%3", _what, count _names, (_names select [_i, 20]) joinString ", "]) call SYN_info;
    };
};
SYN_sMeant = {
    // what is different on purpose: names that are kept on one machine, by reason, that these casualties really had
    params ["_ls"];
    private _by = createHashMap;
    {
        private _u = [_x] call SYN_objOf;
        {
            private _n = toLowerANSI _x;
            if ((_n select [0, 3]) in ["acm", "ace"]) then {
                private _c = [_n] call SYN_classOf;
                if (_c isEqualType "") then {(_by getOrDefault [_c, [], true]) pushBackUnique _n};
            };
        } forEach (allVariables _u);
    } forEach _ls;
    private _why = createHashMapFromArray [
        ["handle", "numbers of handlers that run on one machine"], ["cache", "what this machine sent last, to save traffic"],
        ["screen", "drawn or heard by each player's own game"], ["token", "marks of work this machine is doing"],
        ["clock", "times this machine measures for its own next step"], ["owner", "steps of the calculation, done only where the casualty is owned"],
        ["server", "kept by the server alone"]
    ];
    {
        [format ["MEANT|%1|%2", _x, _why getOrDefault [_x, ""]], _by get _x] call SYN_list;
    } forEach (keys _by);
    ["UNKNOWN|differed and are not in the source table", keys SYN_unknown] call SYN_list;
    ["EMPTY|one machine has nothing, another has false, 0 or an empty list (not counted as different)", keys SYN_soft] call SYN_list;
    private _lost = keys SYN_lostAll; _lost sort true;
    {(format ["LOST|%1|the owner before had this local value, the new owner had none after 7 s|%2", _x, ((SYN_lostAll get _x) select [0, 4]) joinString ", "]) call SYN_info} forEach (_lost select [0, 80]);
    if (count _lost > 80) then {["LOST|and more", _lost select [80, 400]] call SYN_list};
    SYN_lostAll = createHashMap;
    count _by
};
SYN_sWake = {
    // [label, was he treated]: wakes him on the server
    params ["_l", "_treated"];
    private _u = [_l] call SYN_objOf;
    _u setVariable ["ACM_core_WasTreated", _treated, true];
    // (by hand: the usual way asks for stable vital signs, which a casualty without an airway adjunct does not have)
    {if (([_x, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState) == "Unconscious") then {[_x, ace_medical_STATE_MACHINE, "Unconscious", "Injured", {[_this, false] call ace_medical_status_fnc_setUnconsciousState}, "test"] call CBA_statemachine_fnc_manualTransition} else {[_x, false] call ace_medical_status_fnc_setUnconsciousState}} forEach [_u];
    true
};
SYN_sBreak = {params ["_l"]; private _u = [_l] call SYN_objOf; _u setVariable ["ace_medical_fractures", [0, 0, 0, 0, 0, 1], true]; true};       // (the right leg)
SYN_sSleep = {params ["_l"]; private _u = [_l] call SYN_objOf; [_u, true, 1e6, true] call ace_medical_fnc_setUnconscious; true};
SYN_sDrop = {
    // [labels]: the block is over
    params ["_ls"];
    private _gone = SYN_cas select {(_x select 0) in _ls};
    SYN_cas = SYN_cas - _gone; publicVariable "SYN_cas";
    {if (!isPlayer (_x select 1)) then {deleteVehicle (_x select 1)}} forEach _gone;
    true
};
["SYN_do", {
    params ["_fn", "_args", "_id", "_who"];
    (format ["DO|%1|%2|%3", serverTime toFixed 1, _fn, (str _args) select [0, 150]]) call SYN_log;
    private _r = _args call (missionNamespace getVariable [_fn, {"no such function"}]);
    ["SYN_re", [_id, if (isNil "_r") then {true} else {_r}], _who] call CBA_fnc_targetEvent;
}] call CBA_fnc_addEventHandler;
