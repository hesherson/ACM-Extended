// Helpers for every block: log lines, waits, casualties, treatments, and the "nothing left behind" check.
MNU_pass = 0; MNU_fail = 0; MNU_skips = 0;
MNU_ctx = "start";
MNU_errs = [];                 // [what the test was doing, error text]
MNU_errSeen = createHashMap;   // error text -> how often
MNU_errOk = false;             // set by the self test: does the ScriptError event work here
MNU_act = false;               // set by the self test: does ctrlActivate press a button here
MNU_todo = [];                 // the parts of the running block that are not done yet
MNU_blockEnd = 1e9;            // when the running block is stopped (diag_tickTime)
MNU_casN = 0;
MNU_grp = createGroup [west, false];

MNU_log = {diag_log text ("MNU|" + _this)};
MNU_info = {("INFO|" + _this) call MNU_log};
// One line per value: no line breaks and no "|" inside it, and not longer than the RPT allows.
MNU_flat = {
    private _s = if (_this isEqualType "") then {_this} else {str _this};
    _s = (_s splitString (toString [9, 10, 13] + "|")) joinString " ";
    if (count _s > 850) then {_s = (_s select [0, 850]) + "..."};
    _s
};
MNU_check = {
    params ["_name", "_ok", ["_detail", ""]];
    if (isNil "_ok") then {_ok = false; _detail = "the check gave no answer. " + _detail};
    if (_ok) then {MNU_pass = MNU_pass + 1} else {MNU_fail = MNU_fail + 1};
    ((["FAIL", "PASS"] select _ok) + "|" + (_name call MNU_flat) + "|" + (_detail call MNU_flat)) call MNU_log;
};
MNU_skip = {
    params ["_name", ["_why", ""]];
    MNU_skips = MNU_skips + 1;
    ("SKIP|" + (_name call MNU_flat) + "|" + (_why call MNU_flat)) call MNU_log;
};
// A long list goes out as several INFO lines, so nothing is cut off.
MNU_list = {
    params ["_label", "_items"];
    if (_items isEqualTo []) exitWith {(_label + " (0)") call MNU_info};
    private _line = ""; private _n = 1;
    {
        private _s = (_x call MNU_flat);
        if (count _line + count _s > 780) then {
            (format ["%1 (%2) part %3: ", _label, count _items, _n] + _line) call MNU_info;
            _line = ""; _n = _n + 1;
        };
        _line = _line + _s + "; ";
    } forEach _items;
    (format ["%1 (%2) part %3: ", _label, count _items, _n] + _line) call MNU_info;
};
MNU_done = {
    if (MNU_doneSent) exitWith {};
    MNU_doneSent = true; MNU_over = true;
    ["all script errors seen", (keys MNU_errSeen) apply {format ["%1x %2", MNU_errSeen get _x, _x]}] call MNU_list;
    (format ["skipped checks: %1", MNU_skips]) call MNU_info;
    (format ["DONE|%1|%2", MNU_pass, MNU_fail]) call MNU_log;
};

// Wait with a time limit in real seconds. Gives back whether the condition came true.
MNU_wait = {
    params ["_cond", "_max"];
    private _t0 = diag_tickTime; private _ok = false;
    waitUntil {
        sleep 0.05;
        private _r = call _cond;
        _ok = !isNil "_r" && {_r isEqualTo true};
        _ok || {diag_tickTime - _t0 > _max}
    };
    _ok
};
// Run code in one piece, the way a button or a menu entry runs it.
MNU_un = {
    params ["_code", ["_args", []]];
    // (code that gives nothing at all back is a script error wherever a value is expected: see MNU_get)
    isNil {_args call _code; true};
};
// The same for code that does give a value back.
MNU_get = {
    params ["_code", ["_args", []]];
    private _r = [];
    isNil {_r = [_args call _code]};
    if (_r isEqualTo [] || {isNil {_r select 0}}) then {nil} else {_r select 0}
};

// Script errors. The game calls this for every error it writes to the RPT.
MNU_errEH = addMissionEventHandler ["ScriptError", {
    params [["_text", ""], ["_file", ""], ["_line", 0]];
    private _key = format ["%1 @%2:%3", _text, _file, _line];
    MNU_errs pushBack [MNU_ctx, _key];
    private _n = MNU_errSeen getOrDefault [_key, 0];
    MNU_errSeen set [_key, _n + 1];
    if (_n == 0 && {count MNU_errSeen < 200}) then {(format ["script error during '%1': %2", MNU_ctx, _key call MNU_flat]) call MNU_info};
}];
// The errors since a mark, as one short text.
MNU_errText = {
    params ["_from"];
    private _new = (MNU_errs select [_from, count MNU_errs]) apply {_x select 1};
    _new = _new arrayIntersect _new;
    format ["%1 errors, %2 different: %3", count MNU_errs - _from, count _new, (_new select [0, 4]) joinString " ## "]
};

// The first checks prove that the test can see a problem.
MNU_selfTest = {
    MNU_ctx = "self test (the next error is on purpose)";
    private _n = count MNU_errs;
    "the next script error in this file is on purpose: it proves that errors are counted" call MNU_info;
    isNil {call compile "private _mnuA = [1, 2]; _mnuA = _mnuA * 'on purpose';"};
    sleep 0.5;
    MNU_errOk = MNU_errEH >= 0 && {count MNU_errs > _n};
    ["control: a script error is noticed", MNU_errOk, format ["handler %1, errors %2", MNU_errEH, count MNU_errs - _n]] call MNU_check;
    MNU_errs = []; MNU_errSeen = createHashMap;

    // Does ctrlActivate press a button on this hidden screen? If not, the buttons' own code is called instead.
    disableSerialization;
    MNU_pressed = false;
    if (createDialog "RscDisplayEmpty") then {
        private _d = (allDisplays select {!(_x in [findDisplay 46, findDisplay 0])}) param [0, displayNull];
        private _last = allDisplays param [count allDisplays - 1, displayNull];
        if (!isNull _last) then {_d = _last};
        private _b = _d ctrlCreate ["RscButton", 4711];
        _b ctrlSetPosition [0.4, 0.4, 0.2, 0.1]; _b ctrlSetText "test"; _b ctrlCommit 0;
        _b ctrlAddEventHandler ["ButtonClick", {MNU_pressed = true}];
        sleep 0.2;
        ctrlActivate _b;
        sleep 0.3;
        closeDialog 0;
        [{!dialog}, 3] call MNU_wait;
    };
    MNU_act = MNU_pressed;
    (format ["ctrlActivate presses a button here: %1. If false, the test calls each button's own code", MNU_act]) call MNU_info;
    ["control: no dialog open before the test", !dialog, format ["displays %1", allDisplays apply {ctrlIDD _x}]] call MNU_check;
};

MNU_runBlock = {
    params ["_letter", "_code", "_max"];
    (format ["block %1 starts at %2 s", _letter, round diag_tickTime]) call MNU_info;
    private _t0 = diag_tickTime;
    MNU_todo = [];
    MNU_blockEnd = _t0 + _max;
    private _h = [] spawn _code;
    waitUntil {sleep 0.5; scriptDone _h || {diag_tickTime - _t0 > _max}};
    private _ok = scriptDone _h;
    if (!_ok) then {terminate _h};
    // What was cut off is written down too. The first one was running, the others never began.
    private _cut = +MNU_todo;
    {[_x, ["never began, because the block was cut off", "was running when the block was cut off"] select (_forEachIndex == 0)] call MNU_skip} forEach _cut;
    call MNU_closeAll;
    [format ["block %1 ran to its end", _letter], _ok && {_cut isEqualTo []}, format ["%1 s, last step '%2', parts cut off: %3", round (diag_tickTime - _t0), MNU_ctx, count _cut]] call MNU_check;
    // Clean up for the next block.
    {if (!isPlayer _x) then {deleteVehicle _x}} forEach units MNU_grp;
    MNU_casN = 0;
    if (player getVariable ["ACE_isUnconscious", false]) then {call MNU_wake};
    sleep 1;
};

// Run the parts of a block one after the other: [[name, code], ...]. The code gets [name].
// The last 60 s of a block are kept free, so the part that runs then can end. A part that can not start any more is
// written down as left out.
MNU_each = {
    private _parts = _this;
    MNU_todo = _parts apply {_x select 0};
    {
        _x params ["_partName", "_partCode"];
        if (diag_tickTime > MNU_blockEnd - 60) then {[_partName, "no time left in this block"] call MNU_skip} else {[_partName] call _partCode};
        MNU_todo deleteAt 0;
    } forEach _parts;
};

// ---------- player and casualties ----------
MNU_stance = {player switchMove "AmovPknlMstpSlowWrflDnon"};
// Wake a unit: first through ACE's own wake-up event, so ACE's state machine follows; then by force.
MNU_rouse = {
    params ["_unit"];
    MNU_rouseU = _unit;
    [_unit, false, 0, true] call ace_medical_fnc_setUnconscious;
    if ([{!(MNU_rouseU getVariable ["ACE_isUnconscious", false])}, 2] call MNU_wait) exitWith {};
    {if (([_x, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState) == "Unconscious") then {[_x, ace_medical_STATE_MACHINE, "Unconscious", "Injured", {[_this, false] call ace_medical_status_fnc_setUnconsciousState}, "test"] call CBA_statemachine_fnc_manualTransition} else {[_x, false] call ace_medical_status_fnc_setUnconsciousState}} forEach [_unit];
    [{!(MNU_rouseU getVariable ["ACE_isUnconscious", false])}, 2] call MNU_wait;
};
MNU_wake = {
    [player] call MNU_rouse;
    // A woken player lies down first. This is what the Get Up entry does at its end.
    [player] call ACM_core_fnc_getUp;
    sleep 0.3;
    player setVariable ["ACM_core_Lying_State", false, true];
    call MNU_stance;
};
// Stand beside something, looking at it.
MNU_side = {
    params ["_who", ["_dist", 1.1]];
    private _p = getPosATL _who;
    player setPosATL [(_p select 0) + _dist, _p select 1, 0];
    player setDir 270;
    call MNU_stance;
};
// A casualty on the test field. "down" = unconscious, "awake" = wounded and awake, "up" = healthy.
MNU_mk = {
    params [["_state", "down"], ["_vest", false]];
    private _n = MNU_casN; MNU_casN = _n + 1;
    private _pos = [4010 + 7 * (_n mod 9), 3950 - 7 * floor (_n / 9), 0];
    private _u = MNU_grp createUnit ["B_Soldier_F", _pos, [], 0, "CAN_COLLIDE"];
    _u disableAI "ALL";
    _u setPosATL _pos;
    removeAllWeapons _u; removeBackpack _u; removeHeadgear _u;
    if (!_vest) then {removeVest _u};
    if (_state != "up") then {[_u, 0.35, "leftleg", "stab"] call ace_medical_fnc_addDamageToUnit};
    if (_state == "down") then {[_u, true, 1e6, true] call ace_medical_fnc_setUnconscious};
    _u
};
// Put items straight into the backpack's container. That has no size limit.
MNU_give = {
    if (backpack player != "B_Carryall_khk") then {removeBackpack player; player addBackpack "B_Carryall_khk"};
    private _box = backpackContainer player; private _gone = [];
    {
        _x params ["_cls", ["_n", 1]];
        private _have = {_x == _cls} count items player;
        if (_have < _n) then {
            switch (true) do {
                case (isClass (configFile >> "CfgWeapons" >> _cls)): {_box addItemCargoGlobal [_cls, _n - _have]};
                case (isClass (configFile >> "CfgMagazines" >> _cls)): {_box addMagazineCargoGlobal [_cls, _n - _have]};
                default {_gone pushBack _cls};
            };
        };
    } forEach _this;
    if (_gone isNotEqualTo []) then {["item classes that do not exist", _gone] call MNU_list};
};
// Why a treatment is not offered: each part of ace_medical_treatment_fnc_canTreat on its own.
MNU_whyNot = {
    params ["_medic", "_patient", "_bodyPart", "_classname"];
    private _cfg = configFile >> "ace_medical_treatment_actions" >> _classname;
    private _val = {
        private _e = _cfg >> _this;
        if (isNumber _e) then {getNumber _e} else {private _t = getText _e; if (_t == "") then {0} else {missionNamespace getVariable [_t, _t]}}
    };
    private _text = getText (_cfg >> "condition");
    private _cond = "unknown";
    isNil {private _c = missionNamespace getVariable [_text, compile _text]; _cond = if (_c isEqualType {}) then {[_medic, _patient, _bodyPart, _classname] call _c} else {_c}};
    private _items = getArray (_cfg >> "items");
    private _need = "medicRequired" call _val;
    format ["condition %1; training needed %2, has %3: %4; items %5: %6, counted %7; holster %8; place %9; distance %10 m; held action %11; windows %12; pose %13",
        _cond, _need, _medic getVariable ["ace_medical_medicClass", "none set"], [_medic, _need] call ace_medical_treatment_fnc_isMedic,
        _items, _items isEqualTo [] || {[_medic, _patient, _items] call ace_medical_treatment_fnc_hasItem}, _items apply {[_medic, _x] call ACME_fnc_itemCount},
        [_medic, _patient, _cfg] call ace_medical_treatment_fnc_canTreat_holsterCheck, "treatmentLocations" call _val, (_medic distance _patient) toFixed 1,
        missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false], allDisplays apply {ctrlIDD _x}, animationState _medic]
};
// Start a treatment the way the medical menu does. Gives "" when it started, or the reason why not.
MNU_treat = {
    params ["_pat", "_bp", "_cls", ["_wait", 3]];
    if !(isClass (configFile >> "ace_medical_treatment_actions" >> _cls)) exitWith {"no treatment class " + _cls};
    MNU_tArgs = [player, _pat, _bp, _cls];
    private _can = [{[{_this call ace_medical_treatment_fnc_canTreatCached}, MNU_tArgs] call MNU_get}, _wait] call MNU_wait;
    if (!_can) exitWith {format ["%1 on %2 is not offered: %3", _cls, _bp, MNU_tArgs call MNU_whyNot]};
    // A double click: the second one falls into the same frame. In a later one the medical menu is gone and nobody can click it.
    private _ok = [{
        private _r = _this call ace_medical_treatment_fnc_treatment;
        if (missionNamespace getVariable ["MNU_twice", false]) then {MNU_twice = false; _this call ace_medical_treatment_fnc_treatment};
        _r
    }, MNU_tArgs] call MNU_get;
    if (isNil "_ok" || {_ok isEqualTo false}) exitWith {format ["%1 on %2 was refused by the treatment entry", _cls, _bp]};
    ""
};
// Wait for the progress bar to end.
MNU_bar = {
    params [["_max", 15]];
    sleep 0.3;
    [{isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}, _max] call MNU_wait
};
// Start a treatment and wait for its end. Used to prepare a casualty.
MNU_treatDone = {
    params ["_pat", "_bp", "_cls", ["_max", 15]];
    private _why = [_pat, _bp, _cls] call MNU_treat;
    if (_why == "") then {[_max] call MNU_bar; sleep 0.4};
    _why
};

// ---------- what is open and what is left behind ----------
// Per-frame handlers that are running: number -> code.
MNU_pfhs = {
    private _h = createHashMap;
    {
        {
            if (_x isEqualType [] && {count _x > 5} && {(_x select 0) isNotEqualTo {}}) then {_h set [_x select 5, _x select 0]};
        } forEach _x;
    } forEach [
        missionNamespace getVariable ["cba_common_perFrameHandlerArray", []],
        missionNamespace getVariable ["cba_common_eachFrameHandlerArray", []]
    ];
    _h
};
// Handlers of the first round that still run although the second round added another one with the same code.
// Gives [left from the first round, new in the second round, code texts that are there twice].
MNU_leaks = {
    params ["_first", "_p1"];
    private _now = call MNU_pfhs;
    private _codes = ((keys _p1) select {!(_x in _first) && {_x in _now}}) apply {str (_p1 get _x)};
    private _new = (keys _now) select {!(_x in _p1) && {!(_x in _first)}};
    [count _codes, count _new, (_new select {str (_now get _x) in _codes}) apply {(str (_now get _x)) select [0, 160]}]
};
MNU_snap = {
    [+allDisplays, userInputDisabled, cameraOn, cameraView, weapons player,
        +(missionNamespace getVariable ["ace_common_SHOW_BLUR_SCREEN_COLLECTION", []]), keys (call MNU_pfhs)]
};
// What differs from the state before. Handlers are compared in another place, over two rounds.
MNU_left = {
    params ["_was"];
    _was params ["_disp", "_input", "_cam", "_view", "_wpn", "_blur"];
    private _out = [];
    private _more = allDisplays select {!(_x in _disp)};
    if (_more isNotEqualTo []) then {_out pushBack format ["windows still open %1", _more apply {ctrlIDD _x}]};
    if (userInputDisabled isNotEqualTo _input) then {_out pushBack format ["player input disabled %1", userInputDisabled]};
    if (cameraOn isNotEqualTo _cam) then {_out pushBack format ["camera on %1", cameraOn]};
    if (cameraView != _view) then {_out pushBack format ["view %1, was %2", cameraView, _view]};
    // The mod puts the weapon away for work with both hands and leaves it there, on purpose. So only a lost one counts.
    private _lost = _wpn select {!(_x in weapons player)};
    if (_lost isNotEqualTo []) then {_out pushBack format ["weapon lost %1", _lost]};
    if ((missionNamespace getVariable ["ace_common_SHOW_BLUR_SCREEN_COLLECTION", []]) isNotEqualTo _blur) then {_out pushBack "screen blur left on"};
    _out
};
// Give the mod time to put everything back. The medical menu may come back by design: it is noted and closed.
MNU_settle = {
    params ["_was", ["_max", 5]];
    private _t0 = diag_tickTime; private _left = []; MNU_menuBack = false;
    sleep 0.6;
    waitUntil {
        sleep 0.1;
        if (!isNull (findDisplay 38580)) then {MNU_menuBack = true; (findDisplay 38580) closeDisplay 0; sleep 0.2};
        _left = [_was] call MNU_left;
        _left isEqualTo [] || {diag_tickTime - _t0 > _max}
    };
    _left
};
// Close everything the test may have left open, and end a held action the way its Escape key does.
MNU_closeAll = {
    if (missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]) then {ACM_core_ContinuousAction_Active = false; sleep 0.3};
    for "_i" from 1 to 12 do {
        if (!dialog) exitWith {};
        closeDialog 0; sleep 0.05;
    };
};

// Is a config class made by this mod, and not only changed by it?
MNU_ours = {
    private _from = configSourceAddonList _this;
    _from isNotEqualTo [] && {(_from findIf {private _a = toLowerANSI _x; !("acm" in _a) && {!("dd1380" in _a)}}) < 0}
};

// ---------- litters ----------
MNU_litter = {_this getVariable ["acme_sked_litter", objNull]};
// Load a casualty the way "Load Casualty" on the litter does it.
MNU_loadLitter = {
    params ["_pat", "_open", "_full"];
    [_pat, 1.2] call MNU_side; sleep 0.5;
    MNU_ctx = "load into " + typeOf _open;
    [player, _open, _pat] call acme_sked_fnc_strapNearest;
    private _ok = [{typeOf (_pat call MNU_litter) == _full}, 30] call MNU_wait;
    sleep 4;
    _ok
};
// Put a loaded litter on the floor of a vehicle that takes one, which is made at a place. Gives the vehicle, or null.
MNU_cabin = {
    params ["_pat", "_pos"];
    private _lit = _pat call MNU_litter; private _floor = objNull;
    "the litter goes into the vehicle by the server's own step; a player picks the place with the mouse, which a test can not do" call MNU_info;
    MNU_ctx = "litter into a vehicle";
    {
        if (!isNull _floor || {!isClass (configFile >> "CfgVehicles" >> _x)}) then {continue};
        private _v = createVehicle [_x, _pos, [], 0, "NONE"];
        _v allowDamage false;
        sleep 2.5;
        private _place = [_v, _lit] call acme_sked_fnc_vehicleLitterSpot;
        (format ["place for a litter in %1: %2", _x, _place]) call MNU_info;
        if (_place isEqualTo []) then {deleteVehicle _v; sleep 0.2} else {_floor = _v};
    } forEach ["vtx_MH60M", "B_T_VTOL_01_vehicle_F", "B_Truck_01_flatbed_F"];
    if (!isNull _floor) then {[player, _lit, _floor, true] call acme_sked_fnc_srvVehicleLitter};
    _floor
};
