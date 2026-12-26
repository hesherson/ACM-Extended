// Code shared by the actor, the helper, the watch and the server. Only the actor counts results.
LFT_me = if (hasInterface) then {if (profileName in ["actor", "helper"]) then {profileName} else {"watch"}} else {"server"};
LFT_log = {diag_log text ("LFT|" + _this)};
if (isNil "LFT_n") then {LFT_n = [0, 0, 0]};
// one result line. Other machines send theirs to the actor.
LFT_tell = {
    params ["_kind", "_id", ["_txt", ""]];
    _txt = _txt select [0, 880];
    if (LFT_me != "actor") exitWith {["LFT_told", [_kind, _id, _txt]] call CBA_fnc_globalEvent;};
    private _i = ["PASS", "FAIL", "SKIP"] find _kind;
    if (_i >= 0) then {LFT_n set [_i, (LFT_n select _i) + 1]};
    (format ["%1|%2 %3|%4", _kind, LFT_block, _id, _txt]) call LFT_log;
};
if (LFT_me == "actor" && {isNil "LFT_toldEh"}) then {LFT_toldEh = ["LFT_told", {_this call LFT_tell}] call CBA_fnc_addEventHandler;};
LFT_ok = {
    params ["_id", ["_good", false], ["_txt", ""]];
    if (isNil "_good") then {_good = false};
    private _yes = _good isEqualTo true;
    [["FAIL", "PASS"] select _yes, _id, _txt] call LFT_tell;
    _yes
};
LFT_no = {params ["_id", "_why"]; ["SKIP", _id, _why] call LFT_tell;};
LFT_info = {
    params ["_id", "_txt"];
    if !(_txt isEqualType "") then {_txt = str _txt};
    while {count _txt > 0} do {["INFO", _id, _txt select [0, 850]] call LFT_tell; _txt = _txt select [850, 100000];};
};
// wait until the code gives true, at most so many seconds. Gives its last value.
LFT_wait = {
    params ["_lftCond", "_lftMax"];
    private _lftT = diag_tickTime;
    waitUntil {sleep 0.05; (call _lftCond) isEqualTo true || {diag_tickTime - _lftT > _lftMax}};
    (call _lftCond) isEqualTo true
};
LFT_wall = {private _s = systemTime; format ["%1:%2:%3.%4", _s select 3, _s select 4, _s select 5, _s select 6]};
LFT_name = {if (isNull _this) then {"-"} else {if (_this isKindOf "CAManBase") then {format ["%1(%2)", name _this, netId _this]} else {format ["%1(%2)", typeOf _this, netId _this]}}};

// ---- asking another machine to do something: ["server" / "helper" / "watch", code, arguments, seconds to wait].
// 0 seconds: the name of the reply is given back, for LFT_got. The server runs it at once, a client in a script.
LFT_askN = 0;
LFT_on = {
    params ["_who", "_code", ["_args", []], ["_max", 12]];
    LFT_askN = LFT_askN + 1;
    private _r = format ["LFT_r_%1_%2_%3", LFT_me, LFT_askN, round (random 1e6)];
    private _s = str _code; _s = _s select [1, (count _s) - 2];
    LFT_ask = [_who, _r, _s, _args]; publicVariable "LFT_ask";
    if (_max <= 0) exitWith {_r};
    [_r, _max] call LFT_got
};
LFT_got = {
    params ["_r", "_max"];
    [{!isNil {missionNamespace getVariable _r}}, _max] call LFT_wait;
    private _v = missionNamespace getVariable [_r, "LFT_none"];
    if (_v isEqualTo "LFT_none") then {["no answer", _r + " in step " + LFT_stepNow] call LFT_info};
    _v
};
LFT_answer = {
    params ["_who", "_r", "_s", "_args"];
    if (_who != LFT_me) exitWith {};
    if (LFT_me == "server") exitWith {
        private _v = _args call compile _s;
        missionNamespace setVariable [_r, if (isNil "_v") then {true} else {_v}, true];
    };
    [_r, _s, _args] spawn {
        params ["_r", "_s", "_args"];
        private _v = _args call compile _s;
        missionNamespace setVariable [_r, if (isNil "_v") then {true} else {_v}, true];
    };
};
LFT_mk = {["server", {_this call LFT_S_mk}, _this] call LFT_on};
LFT_del = {["server", {{deleteVehicle _x} forEach _this; true}, _this select {!isNull _x}] call LFT_on};
// (a thing at rest that the server's script puts elsewhere reaches the other machines up to ten seconds later: wait for it)
LFT_moveTo = {
    params ["_lftO", "_lftP"];
    ["server", {params ["_o", "_p", ["_d", 0]]; _o setDir _d; _o setPosATL _p; _o setVelocity [0, 0, 0]; true}, _this] call LFT_on;
    [{(_lftO distance2D _lftP) < 0.3}, 15] call LFT_wait
};

// ---- where the player stands
LFT_put = {
    params ["_pos", "_dir", ["_u", player]];
    _pos = +_pos; _pos set [2, getTerrainHeightASL _pos];
    _u setPosASL _pos; _u setDir _dir; _u setVelocity [0, 0, 0];
};
// beside a thing at a place in its own axes, looking at its middle line
LFT_at = {
    params ["_o", "_x", "_y", ["_u", player]];
    private _w = _o modelToWorldWorld [_x, _y, 0];
    private _m = _o modelToWorldWorld [0, [_y, _y * 0.6] select (abs _x < 0.3), 0];
    [_w, _w getDir _m, _u] call LFT_put;
};
// at one of the litter's own menu points ("side0", "side1", "head", "foot"), a step outside it
LFT_atNode = {
    params ["_o", "_which", ["_out", 0.6], ["_u", player]];
    private _q = [_o, _which] call acme_sked_fnc_menuPos;
    if (_which in ["side0", "side1"]) exitWith {[_o, (_q select 0) + _out * ([-1, 1] select ((_q select 0) > 0)), _q select 1, _u] call LFT_at};
    [_o, _q select 0, (_q select 1) + _out * ([-1, 1] select ((_q select 1) > 0)), _u] call LFT_at;
};
// between the SKED's head end and its tow handle, facing along the board
LFT_atTow = {
    params ["_o", ["_u", player]];
    private _q = [_o] call acme_sked_fnc_towRest;
    [_o modelToWorldWorld [_q select 0, (_q select 1) - 0.8, 0], getDir _o, _u] call LFT_put;
};
// beside a casualty who lies on the ground, at his hips. _side: 1 or -1
LFT_by = {
    params ["_p", ["_d", 1.1], ["_side", 1], ["_u", player]];
    private _hd = _p modelToWorldVisualWorld (_p selectionPosition "head");
    private _pv = _p modelToWorldVisualWorld (_p selectionPosition "pelvis");
    private _ax = _hd vectorDiff _pv; _ax set [2, 0];
    _ax = if (vectorMagnitude _ax < 0.1) then {vectorDir _p} else {vectorNormalized _ax};
    private _mid = (_hd vectorAdd _pv) vectorMultiply 0.5;
    private _w = _mid vectorAdd ([(_ax select 1) * _side, -(_ax select 0) * _side, 0] vectorMultiply _d);
    [_w, _w getDir _mid, _u] call LFT_put;
};
// walk with the game's own walk, and turn in place while stepping
LFT_walk = {
    params ["_m", ["_act", "WalkF"]];
    private _from = getPosASL player; private _t = diag_tickTime; private _next = 0;
    waitUntil {
        if (diag_tickTime > _next) then {player playActionNow _act; _next = diag_tickTime + 0.4};
        sleep 0.02; ((getPosASL player) distance2D _from) >= _m || {diag_tickTime - _t > (6 max (_m * 2.5))}
    };
    player playActionNow "Stop";
    (getPosASL player) distance2D _from
};
LFT_turn = {
    params ["_deg", ["_rate", 60]];
    private _h = getDir player; private _t = diag_tickTime; private _next = 0; private _s = [1, -1] select (_deg < 0);
    waitUntil {
        private _w = (_rate * (diag_tickTime - _t)) min (abs _deg);
        player setDir (_h + _s * _w);
        if (diag_tickTime > _next) then {player playActionNow "WalkF"; _next = diag_tickTime + 0.4};
        sleep 0.02; _w >= abs _deg
    };
    player playActionNow "Stop";
};
LFT_free = {
    params [["_u", player]];
    isNull (_u getVariable ["acme_drag_target", objNull]) && {isNull (_u getVariable ["acme_frontObject", objNull])}
        && {isNull (_u getVariable ["acme_carry_litter", objNull])} && {isNull (_u getVariable ["acme_sked_bearing", objNull])}
        && {isNull (_u getVariable ["acme_cartInHand", objNull])} && {!(_u getVariable ["ace_dragging_isCarrying", false])}
        && {!(_u getVariable ["ace_dragging_isDragging", false])}
};
// wake this machine's own player: first with the event that a stimulus raises, as the mod does it. ACM's own conditions
// (pulse, pressure, oxygen) can say no to that. Then the state is set by hand, and a line says so. _up: he gets up too.
LFT_wake = {
    params [["_up", true]];
    if (player getVariable ["ACE_isUnconscious", false]) then {
        [player, false, 0, true] call ace_medical_fnc_setUnconscious;
        if !([{!(player getVariable ["ACE_isUnconscious", false])}, 3] call LFT_wait) then {
            ["woken by hand", format ["%1: the wake-up event was not enough", LFT_me]] call LFT_info;
            {if (([_x, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState) == "Unconscious") then {[_x, ace_medical_STATE_MACHINE, "Unconscious", "Injured", {[_this, false] call ace_medical_status_fnc_setUnconsciousState}, "test"] call CBA_statemachine_fnc_manualTransition} else {[_x, false] call ace_medical_status_fnc_setUnconsciousState}} forEach [player];
            [{!(player getVariable ["ACE_isUnconscious", false])}, 2] call LFT_wait;
        };
    };
    if (_up && {player getVariable ["ACM_core_Lying_State", false]}) then {[player] call ACM_core_fnc_getUp; sleep 1};
    !(player getVariable ["ACE_isUnconscious", false])
};
// the mod's own right click
LFT_rmb = {if (isNil "acme_sked_cancelClick") then {false} else {[findDisplay 46, 1] call acme_sked_cancelClick}};
// end whatever this player still holds, so that the next step starts clean
LFT_clean = {
    if (!isNull (call LFT_dlg)) then {closeDialog 0; sleep 0.5};
    if (!isNull objectParent player) then {moveOut player; sleep 1};
    for "_i" from 1 to 3 do {
        if (!([] call LFT_free)) then {
            if (player getVariable ["ace_dragging_isCarrying", false]) then {[player, player getVariable ["ace_dragging_carriedObject", objNull]] call ace_dragging_fnc_dropObject_carry};
            call LFT_rmb; sleep 1.5;
        };
    };
};

// ---- the ACE menu of a thing as this player has it now. Each entry: [id, path, label, target, statement, parameters, far]
LFT_nodes = {
    params ["_lftObj", ["_lftSelf", false]];
    private _out = [];
    if (isNull _lftObj) exitWith {_out};
    if (_lftSelf) then {[_lftObj] call ace_interact_menu_fnc_compileMenuSelfAction} else {[_lftObj] call ace_interact_menu_fnc_compileMenu};
    private _top = ([ace_interact_menu_ActNamespace, ace_interact_menu_ActSelfNamespace] select _lftSelf) getOrDefault [typeOf _lftObj, []];
    private _own = _lftObj getVariable [["ace_interact_menu_actions", "ace_interact_menu_selfActions"] select _lftSelf, []];
    private _eye = player modelToWorldVisual (player selectionPosition "pilot");
    private _walk = {
        params ["_node", "_on", "_path", "_far"];
        _node params ["_act", ["_kids", []]];
        _act params ["_id", "_label", "", "_st", "_cond", ["_ins", {}], ["_par", []], ["_posCode", {[0, 0, 0]}], ["_reach", 0]];
        private _target = _on; private _player = player; private _actionParams = _par; private _object = _on;
        private _lftYes = [_target, _player, _actionParams] call _cond;
        if (isNil "_lftYes" || {!(_lftYes isEqualTo true)}) exitWith {};
        private _p = _path + [_id];
        if (_path isEqualTo [] && {!_lftSelf}) then {
            private _mp = call _posCode;
            if (!isNil "_mp" && {_mp isEqualType []} && {count _mp == 3}) then {_far = [_eye distance (_on modelToWorldVisual _mp), _reach]};
        };
        _out pushBack [_id, _p, _label, _on, _st, _par, _far];
        if (_ins isNotEqualTo {}) then {
            private _more = [_target, _player, _actionParams] call _ins;
            if (!isNil "_more" && {_more isEqualType []}) then {{[_x, _x param [2, _on], _p, _far] call _walk} forEach _more};
        };
        {[_x, _on, _p, _far] call _walk} forEach _kids;
        {if ((_x select 1) isEqualTo _p) then {[[_x select 0, []], _on, _p, _far] call _walk}} forEach _own;
    };
    {[_x, _lftObj, [], [0, 0]] call _walk} forEach _top;
    {if ((_x select 1) isEqualTo []) then {[[_x select 0, []], _lftObj, [], [0, 0]] call _walk}} forEach _own;
    _out
};
LFT_ids = {(_this call LFT_nodes) apply {_x select 0}};
LFT_has = {params ["_o", "_id", ["_self", false]]; _id in ([_o, _self] call LFT_ids)};
// choose an entry: its own condition decides, then its own statement runs, as ACE does it
LFT_act = {
    params ["_o", "_id", ["_self", false]];
    private _n = ([_o, _self] call LFT_nodes) select {(_x select 0) isEqualTo _id};
    if (_n isEqualTo []) exitWith {[format ["choose %1", _id], format ["not offered on %1, distance %2", _o call LFT_name, (player distance _o) toFixed 2]] call LFT_info; false};
    (_n select 0) params ["", "_path", "_label", "_target", "_st", "_actionParams", "_far"];
    private _player = player;
    [format ["choose %1", _id], format ["'%1' at %2, point %3 m away (reach %4 m)", _label, _path joinString "/", (_far select 0) toFixed 2, _far select 1]] call LFT_info;
    isNil {[_target, _player, _actionParams] call _st};
    true
};
// what must be offered and what must not
LFT_must = {
    params ["_id", "_o", "_yes", "_not", ["_self", false]];
    private _have = [_o, _self] call LFT_ids;
    private _gone = _yes select {!(_x in _have)};
    private _extra = _not select {_x in _have};
    [_id + " menu", _gone isEqualTo [] && {_extra isEqualTo []}, format ["missing %1, should not be there %2, all offered: %3", _gone, _extra, _have]] call LFT_ok
};
// the ACE progress bar
LFT_dlg = {uiNamespace getVariable ["ace_common_dlgProgress", displayNull]};
LFT_bar = {
    params [["_most", 25]];
    private _seen = [{!isNull (call LFT_dlg)}, 2] call LFT_wait;
    [{isNull (call LFT_dlg)}, _most] call LFT_wait;
    _seen
};
// break the bar off after some seconds, as Escape does
LFT_barStop = {
    params [["_after", 3]];
    private _seen = [{!isNull (call LFT_dlg)}, 2] call LFT_wait;
    sleep _after;
    private _still = !isNull (call LFT_dlg);
    if (_still) then {closeDialog 0};
    sleep 1;
    _seen && _still && {isNull (call LFT_dlg)}
};
LFT_litter = {params ["_p"]; _p getVariable ["acme_sked_litter", objNull]};
// put a casualty on a litter with the request a finished strap bar sends (the bar itself is tested in blocks A, C and D)
LFT_quick = {
    params ["_p", "_o"];
    [_p, 1.1] call LFT_by; sleep 0.3;
    [player, "strap", _p, _o] call acme_sked_fnc_request;
    [{!isNull ([_p] call LFT_litter)}, 6] call LFT_wait;
    sleep 1.5;
    [_p] call LFT_litter
};
// a laid out litter beside a casualty
LFT_beside = {params ["_cls", "_p", ["_off", [0, 1.4]]]; private _a = getPosATL _p; [_cls, [(_a select 0) + (_off select 0), (_a select 1) + (_off select 1), 0], 0] call LFT_mk};

// ---- one state on all machines
LFT_state = {
    params ["_o", "_p"];
    private _nid = {params [["_q", objNull]]; if (isNull _q) then {"-"} else {netId _q}};
    private _lay = [_o, _p] apply {
        if (isNull _x) then {[]} else {
            if (hasInterface) then {[getPosWorldVisual _x, vectorDirVisual _x, vectorUpVisual _x]} else {[getPosWorld _x, vectorDir _x, vectorUp _x]}
        }
    };
    private _facts = [];
    if (!isNull _o) then {
        _facts append [
            ["litter", typeOf _o], ["litter on", [[_o] call acme_sked_fnc_holder] call _nid], ["his casualty", [_o getVariable ["acme_sked_patient", objNull]] call _nid],
            ["straps", {!isNull _x} count (_o getVariable ["acme_strap_arcs", []])], ["bearers", (_o getVariable ["acme_sked_bearers", []]) apply {[_x] call _nid}],
            ["lifted", _o getVariable ["acme_sked_lifted", false]], ["dragged by", [_o getVariable ["acme_drag_by", objNull]] call _nid], ["foot end", [_o getVariable ["acme_carry_rear", objNull]] call _nid],
            ["in front of", [_o getVariable ["acme_frontHolder", objNull]] call _nid], ["claimed", [_o getVariable ["ace_common_owner", objNull]] call _nid], ["slings", _o getVariable ["acme_hoistRigged", false]], ["sling state", _o getVariable ["acme_hoistVisual", ""]],
            ["hook", [_o getVariable ["acme_hoistHook", objNull]] call _nid], ["vehicle", [_o getVariable ["acme_sked_inVehicle", objNull]] call _nid], 
            // (a carrier that is wheeled is hidden on every machine with a screen, which draws a copy of its own: fn_cartShown.sqf)
            ["hidden", isObjectHidden _o && {isNull (_o getVariable ["acme_cart_shown", objNull])}]
        ];
    };
    if (!isNull _p) then {
        _facts append [
            ["casualty on", [attachedTo _p] call _nid], ["his litter", [_p getVariable ["acme_sked_litter", objNull]] call _nid], ["stowed", _p getVariable ["acme_sked_stowed", false]],
            ["seat in", [objectParent _p] call _nid], ["alive", alive _p], ["out cold", _p getVariable ["ACE_isUnconscious", false]], ["casualty hidden", isObjectHidden _p]
        ];
    };
    [_lay, _facts, if (isNull _p) then {""} else {toLowerANSI animationState _p}]
};
LFT_snapAnswer = {
    params ["_n", "_o", "_p"];
    missionNamespace setVariable [format ["LFT_s_%1_%2", _n, LFT_me], [_o, _p] call LFT_state, true];
};
LFT_snapN = 0;
LFT_snapLast = [];
// compare this moment on all machines. _tol: metres between two clients; the server may be 0.5 m apart
LFT_snap = {
    params ["_id", "_o", "_p", ["_tol", 0.15]];
    LFT_snapN = LFT_snapN + 1;
    LFT_snapReq = [LFT_snapN, _o, _p]; publicVariable "LFT_snapReq";
    private _mine = [_o, _p] call LFT_state;
    private _n = LFT_snapN;
    [{LFT_machines findIf {isNil {missionNamespace getVariable (format ["LFT_s_%1_%2", _n, _x])}} < 0}, 5] call LFT_wait;
    private _bad = []; private _far = [];
    {
        private _m = _x; private _v = format ["LFT_s_%1_%2", _n, _m];
        private _his = missionNamespace getVariable _v;
        if (isNil "_his") then {_bad pushBack (_m + " gave no answer")} else {
            missionNamespace setVariable [_v, nil];
            {
                private _a = _x; private _b = (_his select 0) select _forEachIndex; private _what = ["litter", "casualty"] select _forEachIndex;
                if (count _a != count _b) then {_bad pushBack format ["%1 has no %2", _m, _what]} else {
                    if (count _a == 3) then {
                        private _d = (_a select 0) distance (_b select 0);
                        private _t = acos ((((_a select 1) vectorDotProduct (_b select 1)) min 1) max -1);
                        private _tilt = acos ((((_a select 2) vectorDotProduct (_b select 2)) min 1) max -1);
                        _far pushBack format ["%1 %2 %3 m %4 deg tilt %5", _m, _what, _d toFixed 3, _t toFixed 1, _tilt toFixed 1];
                        // (a dedicated server draws nobody in his seat: only the players' machines count for a casualty in a vehicle)
                        private _seated = _m == "server" && {_forEachIndex == 1} && {!isNull objectParent _p};
                        if (!_seated && {_d > ([_tol, 0.5 max _tol] select (_m == "server")) || {_t > ([8, 15] select (_m == "server"))} || {_tilt > ([8, 15] select (_m == "server"))}}) then {_bad pushBack format ["%1 draws the %2 %3 m and %4 deg off", _m, _what, _d toFixed 2, _t toFixed 0]};
                    };
                };
            } forEach (_mine select 0);
            {
                private _hisOne = ((_his select 1) param [_forEachIndex, ["", ""]]) select 1;
                if !((_x select 1) isEqualTo _hisOne) then {_bad pushBack format ["%1: %2 says %3, here %4", _x select 0, _m, _hisOne, _x select 1]};
            } forEach (_mine select 1);
            if ((_his select 2) != (_mine select 2)) then {
                if (_m == "server") then {_far pushBack format ["server pose %1", _his select 2]} else {_bad pushBack format ["pose: %1 has %2, here %3", _m, _his select 2, _mine select 2]};
            };
        };
    } forEach LFT_machines;
    LFT_snapLast = _mine;
    [_id + " same on all machines", _bad isEqualTo [], format ["%1 ;; %2 ;; pose %3", _bad joinString "; ", _far joinString ", ", _mine select 2]] call LFT_ok
};
// does it lie still? The largest move of each thing in the time given.
LFT_calm = {
    params ["_id", "_objs", ["_secs", 1.2], ["_tol", 0.08]];
    _objs = _objs select {!isNull _x};
    private _from = _objs apply {getPosWorldVisual _x}; private _most = _objs apply {0}; private _t = diag_tickTime;
    waitUntil {
        {_most set [_forEachIndex, (_most select _forEachIndex) max ((getPosWorldVisual _x) distance (_from select _forEachIndex))]} forEach _objs;
        sleep 0.03; diag_tickTime - _t > _secs
    };
    private _way = []; {_way pushBack (((getPosWorldVisual _x) vectorDiff (_from select _forEachIndex)) apply {_x toFixed 2})} forEach _objs;
    [_id + " lies still", _most findIf {_x > _tol} < 0, format ["largest move in %1 s: %2 %3, from start to end %4", _secs, _objs apply {typeOf _x}, _most apply {_x toFixed 3}, _way]] call LFT_ok
};
// a full look at one step: all machines, still, and treatment by the medic (the watch) meanwhile
LFT_look = {
    params ["_id", "_o", "_p", ["_tol", 0.15], ["_care", true], ["_still", true]];
    private _r = if (_care && {LFT_hasWatch}) then {["watch", {_this call LFT_M_care}, [_p], 0] call LFT_on} else {""};
    [_id, _o, _p, _tol] call LFT_snap;
    if (_still) then {[_id, [_o, _p]] call LFT_calm};
    if (_care) then {[_id, _r, !isNull _p && {(_p getVariable ["ACME_hpmk_state", ""]) == "wrapped"}] call LFT_cared};
};
// (wrapped in the HPMK his limbs are covered: no IV may be offered then, and the pulse is felt at the head)
LFT_cared = {
    params ["_id", "_r", ["_wrapped", false]];
    if (_r isEqualTo "") exitWith {[_id + " pulse", "no medic machine"] call LFT_no; [_id + " IV", "no medic machine"] call LFT_no;};
    private _v = [_r, 25] call LFT_got;
    if !(_v isEqualType []) exitWith {[_id + " pulse", false, "the medic's machine gave no answer"] call LFT_ok; [_id + " IV", false, "the medic's machine gave no answer"] call LFT_ok;};
    _v params ["_pulse", "_iv", "_txt"];
    [_id + " pulse", _pulse, _txt] call LFT_ok;
    if (_wrapped) then {[_id + " no IV through the HPMK", !_iv, _txt] call LFT_ok} else {[_id + " IV", _iv, _txt] call LFT_ok};
};
// ---- the medic: feels the pulse and places an IV on this machine, through the ACE treatment entries. The needle work
// needs a mouse, so the catheter is set with the function the screen itself ends in (ACME_fnc_ivMinigameRegister).
LFT_M_care = {
    params ["_p", ["_move", true]];
    if (isNull _p) exitWith {[false, false, "no casualty"]};
    private _txt = []; private _pulse = false; private _iv = false;
    private _shut = {for "_i" from 1 to 4 do {if (dialog) then {closeDialog 0; sleep 0.2}}};
    call _shut;
    private _veh = objectParent _p;
    if (_move) then {
        if (isNull _veh) then {
            if (!isNull objectParent player) then {moveOut player; sleep 0.8};
            // the side with fewer people on it (1.5 m off: set down at 1.15 m he pushed a casualty on the ground 0.2 m aside)
            private _busy = [1, -1] apply {[_p, 1.5, _x] call LFT_by; {_x != player && {_x != _p}} count (nearestObjects [player, ["CAManBase"], 0.9])};
            [_p, 1.5, [1, -1] select ((_busy select 0) > (_busy select 1))] call LFT_by;
        } else {
            if (objectParent player != _veh) then {if (!isNull objectParent player) then {moveOut player; sleep 0.8}; player moveInAny _veh; sleep 1.2};
        };
        sleep 0.4;
    };
    _txt pushBack format ["medic %1 m away", (player distance _p) toFixed 2];
    private _key = "ace_medical_log_activity";
    private _was = str (_p getVariable [_key, []]);
    private _arm = ["leftarm", "rightarm", "head"] findIf {[player, _p, _x, "CheckPulse"] call ace_medical_treatment_fnc_canTreatCached};
    if (_arm < 0) then {_txt pushBack "Feel pulse is not offered"} else {
        private _part = ["leftarm", "rightarm", "head"] select _arm;
        [player, _p, _part, "CheckPulse"] call ace_medical_treatment_fnc_treatment;
        _pulse = [{private _now = str (_p getVariable [_key, []]); _now != _was && {"felt for a" in _now}}, 5] call LFT_wait;
        _txt pushBack format ["pulse at %1: %2", _part, _pulse];
        sleep 0.3;
        uiNamespace setVariable ["ACME_PulseCheckCancel", true];
        [{!(uiNamespace getVariable ["ACME_PulseCheckActive", false])}, 4] call LFT_wait;
    };
    private _place = [];
    {
        private _part = _x;
        {
            if (_place isEqualTo [] && {[_p, _part, 0, _x] call ACM_circulation_fnc_canInsertIV} && {[player, _p, _part, "ACME_IVMinigameStart"] call ace_medical_treatment_fnc_canTreatCached}) then {_place = [_part, _x]};
        } forEach [2, 1, 0];
    } forEach ["rightarm", "leftarm", "rightleg", "leftleg"];
    if (_place isEqualTo []) then {_txt pushBack "Establish IV is not offered on any limb"} else {
        _place params ["_part", "_site"];
        [player, _p, _part, "ACME_IVMinigameStart"] call ace_medical_treatment_fnc_treatment;
        private _open = [{!isNull (uiNamespace getVariable ["ACME_IV_DLG", displayNull])}, 6] call LFT_wait;
        if (!_open) then {_txt pushBack format ["the IV screen did not open for %1", _part]} else {
            sleep 0.3;
            uiNamespace setVariable ["ACME_IV_InsSite", ["upper", "middle", "lower"] select _site];
            uiNamespace setVariable ["ACME_IV_InsGauge", 16];
            uiNamespace setVariable ["ACME_IV_InsFunded", false];
            isNil {[] call ACME_fnc_ivMinigameRegister};
            private _reg = uiNamespace getVariable ["ACME_IV_RegOK", false];
            _iv = [{[_p, _part, 0, _site] call ACM_circulation_fnc_hasIV}, 5] call LFT_wait;
            _txt pushBack format ["IV %1 site %2: taken by the screen %3, on the casualty %4 (needle work replaced by the screen's own end)", _part, _site, _reg, _iv];
            private _d = uiNamespace getVariable ["ACME_IV_DLG", displayNull];
            [_d, [], false] call ACME_fnc_ivMinigameClose;
            if (!isNull _d) then {_d closeDisplay 2};
            sleep 0.3;
        };
    };
    call _shut;
    [_pulse, _iv, _txt joinString "; "]
};

// ---- steps: each runs in its own script with a time limit, so an error or a hang costs one step only
LFT_step = {
    params ["_name", "_code", ["_max", 60]];
    _max = _max * 1.4;
    LFT_stepNow = LFT_block + " " + _name; publicVariable "LFT_stepNow";
    LFT_stepEnd = "";
    ["step", format ["START %1 at %2, server time %3", _name, call LFT_wall, serverTime toFixed 1]] call LFT_info;
    private _t = diag_tickTime;
    private _h = [_code, LFT_stepNow] spawn {call (_this select 0); LFT_stepEnd = _this select 1;};
    waitUntil {sleep 0.05; scriptDone _h || {diag_tickTime - _t > _max}};
    private _over = !scriptDone _h;
    if (_over) then {terminate _h; sleep 0.1};
    if (LFT_stepEnd != LFT_stepNow) then {
        [_name + " step ran to its end", false, ["the script stopped with an error (see the RPT above)", format ["still running after %1 s", _max]] select _over] call LFT_ok;
    };
    ["step", format ["END %1 at %2, took %3 s", _name, call LFT_wall, (diag_tickTime - _t) toFixed 1]] call LFT_info;
};
LFT_pat = {missionNamespace getVariable [format ["LFT_p_%1_%2", LFT_block, _this], objNull]};
// ---- places and handovers used by several blocks
// at the free end of a litter that someone else pulls by the other end
LFT_rearSpot = {
    params ["_o", ["_u", player]];
    private _lead = _o getVariable ["acme_drag_by", objNull];
    if (isNull _lead) exitWith {false};
    private _d = _lead getDir _o;
    private _far = _o getVariable ["acme_carry_span", 3];
    private _a = getPosASL _lead;
    [[(_a select 0) + _far * sin _d, (_a select 1) + _far * cos _d, 0], _d + 180, _u] call LFT_put;
    true
};
// choose another place for a casualty: the menu entry opens the selector, the player looks at the place, and then the
// request goes out that the left click sends. (A mouse click cannot be made in a hidden run. What the selector showed
// for the place under the crosshair is written down.)
LFT_transfer = {
    params ["_id", "_from", "_to", "_kind", ["_menu", true]];
    private _p = _from getVariable ["acme_sked_patient", objNull];
    private _seen = "menu not used";
    if (_menu) then {
        player setDir (player getDir _to); sleep 0.3;
        // (from a cot the entry is on the casualty himself)
        private _act = if ([_from] call acme_sked_fnc_isFieldCot) then {[_p, "acme_sked_transferPatient"] call LFT_act} else {[_from, "acme_sked_transfer"] call LFT_act};
        private _open = [{!isNil {(findDisplay 46) getVariable "acme_transferSelection"}}, 2] call LFT_wait;
        sleep 0.6;
        private _sel = (findDisplay 46) getVariable ["acme_transferSelection", []];
        private _look = _sel param [5, []];
        _seen = format ["menu %1, selector open %2, under the crosshair '%3' for '%4'", _act, _open, _look param [1, ""], typeOf (_look param [0, objNull])];
        [_id + " selector opens", _act && _open, _seen] call LFT_ok;
    };
    private _is = [player, _from, _to, _kind] call acme_sked_fnc_transferKind;
    [player, "transfer_" + _kind, _from, _to, _p] call acme_sked_fnc_request;
    sleep 0.3;
    if (_menu) then {
        // (the selector closes by itself when the casualty has left the place he was chosen from)
        private _shut = [{isNil {(findDisplay 46) getVariable "acme_transferSelection"}}, 3] call LFT_wait;
        if (!_shut) then {private _sel = (findDisplay 46) getVariable ["acme_transferSelection", []]; if (count _sel > 2) then {_sel set [2, true]}};
        [_id + " selector closes", _shut, "by itself, after the casualty was moved"] call LFT_ok;
    };
    [_id + " transfer", format ["the mod says '%1', asked for '%2'; %3", _is, _kind, _seen]] call LFT_info;
    _is
};
LFT_strapped = {params ["_p", "_o"]; !isNull _o && {(_p getVariable ["acme_sked_litter", objNull]) isEqualTo _o} && {(_o getVariable ["acme_sked_patient", objNull]) isEqualTo _p}};
