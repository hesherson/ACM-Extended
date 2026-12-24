// Every option of the mod in the addon options (Esc, Options, Addon Options):
//  1. as the game starts: the value in use is the option's own, its default lies on the slider, it has a title, a
//     tooltip and a heading of ours, and no two options under one heading have the same title;
//  2. moved to every end and every choice: the value in use follows at once, and follows back;
//  3. all sliders at their lowest, all at their highest, every box turned over, every list on its last choice, with
//     four casualties and the medical menu open: no script error.
// Lines: SET|CASE|name|PASS or FAIL|details, SET|FAULT|option|what, SET|ERR|..., and SET|DONE.
disableUserInput true;
SET_log = {diag_log text ("SET|" + _this)};
SET_errs = [];
SET_part = "start";
addMissionEventHandler ["ScriptError", {
    params ["_text", "_file", "_line"];
    private _key = format ["%1|%2|%3", _text, _file, _line];
    if (_key in SET_errs) exitWith {};
    SET_errs pushBack _key;
    (format ["ERR|%1|%2", SET_part, _key]) call SET_log;
}];
[] spawn {
    waitUntil {sleep 0.5; !isNull player && {time > 6}};
    private _case = {params ["_n", "_ok", "_d"]; (format ["CASE|%1|%2|%3", _n, ["FAIL", "PASS"] select _ok, _d]) call SET_log;};
    private _fault = {(format ["FAULT|%1|%2", _this#0, _this#1]) call SET_log;};
    private _same = {
        params ["_a", "_b"];
        if (_a isEqualType 0 && {_b isEqualType 0}) exitWith {abs (_a - _b) < 1e-4 * (1 max abs _a)};
        _a isEqualTo _b
    };
    private _all = CBA_settings_allSettings select {private _l = toLowerANSI _x; (_l find "acm_") == 0 || {(_l find "acme_") == 0}};
    _all sort true;
    // 1. at the start
    private _bad = 0; private _titles = createHashMap; private _heads = createHashMap;
    {
        private _s = _x;
        (CBA_settings_default getVariable _s) params ["_def", "", "_type", "_data", "_cat", "_title", "_tip", "_glob", "", "_sub"];
        private _f = [];
        if !([missionNamespace getVariable [_s, "<none>"], _s call CBA_settings_fnc_get] call _same) then {
            _f pushBack format ["in use %1, option %2", missionNamespace getVariable [_s, "<none>"], _s call CBA_settings_fnc_get];
        };
        if (_type == "SLIDER") then {
            _data params ["_min", "_max", "_dec"];
            if (_min >= _max || {_def < _min} || {_def > _max}) then {_f pushBack format ["default %1 outside %2 to %3", _def, _min, _max];};
        };
        if (_type == "LIST" && {(_data#0) findIf {_x isEqualTo _def} < 0}) then {_f pushBack format ["default %1 is no choice of %2", _def, _data#0];};
        if (_title == "" || {_title == _s} || {"STR_" in toUpperANSI _title}) then {_f pushBack format ["title '%1'", _title];};
        if (_tip == "" || {"STR_" in toUpperANSI _tip}) then {_f pushBack format ["tooltip '%1'", _tip];};
        if ((_cat find "ACM") != 0) then {_f pushBack format ["heading '%1'", _cat];};
        private _key = toLowerANSI format ["%1/%2/%3", _cat, _sub, _title];
        if (_key in _titles) then {_f pushBack format ["same title as %1: %2", _titles get _key, _key];} else {_titles set [_key, _s];};
        _heads set [_cat + " / " + _sub, (_heads getOrDefault [_cat + " / " + _sub, 0]) + 1];
        {_bad = _bad + 1; [_s, _x] call _fault;} forEach _f;
    } forEach _all;
    ["1 options at the start", _bad == 0, format ["%1 options, %2 faults", count _all, _bad]] call _case;
    private _hk = keys _heads; _hk sort true;
    {(format ["HEAD|%1|%2", _x, _heads get _x]) call SET_log;} forEach _hk;

    // 2. each one moved
    SET_part = "moved"; _bad = 0; private _moves = 0;
    private _choices = {
        (CBA_settings_default getVariable _this) params ["_def", "", "_type", "_data"];
        switch (_type) do {
            case "CHECKBOX": {[!_def]};
            case "SLIDER": {[_data#0, _data#1]};
            case "TIME": {[_data#0, _data#1]};
            case "LIST": {(_data#0) - [_def]};
            case "EDITBOX": {["acme test"]};
            default {[]};
        }
    };
    private _set = {                                            // [option, value], for this session only
        params ["_s", "_v"];
        [_s, _v, 0, ["client", "server"] select (((CBA_settings_default getVariable _s)#7) == 1)] call CBA_settings_fnc_set
    };
    {
        private _s = _x; private _was = _s call CBA_settings_fnc_get;
        {
            [_s, _x] call _set; _moves = _moves + 1;
            if !([missionNamespace getVariable [_s, "<none>"], _x] call _same) then {
                _bad = _bad + 1; [_s, format ["set to %1, in use %2", _x, missionNamespace getVariable [_s, "<none>"]]] call _fault;
            };
        } forEach (_s call _choices);
        [_s, _was] call _set;
        if !([missionNamespace getVariable [_s, "<none>"], _was] call _same) then {
            _bad = _bad + 1; [_s, format ["put back to %1, in use %2", _was, missionNamespace getVariable [_s, "<none>"]]] call _fault;
        };
        sleep 0.01;
    } forEach _all;
    ["2 options follow", _bad == 0 && {SET_errs isEqualTo []}, format ["%1 moves, %2 faults, %3 script errors", _moves, _bad, count SET_errs]] call _case;

    // 3. the whole menu at its ends, with casualties
    private _g = createGroup [west, true]; private _us = [];
    {
        _x params ["_at", "_hits", "_arrest"];
        private _u = _g createUnit ["B_Soldier_F", player modelToWorld _at, [], 0, "CAN_COLLIDE"];
        _u disableAI "ALL"; _us pushBack _u;
        {[_u, _x#0, _x#1, _x#2] call ace_medical_fnc_addDamageToUnit;} forEach _hits;
        if (_arrest) then {[_u, true] call ace_medical_status_fnc_setCardiacArrestState;};
    } forEach [
        [[0, 1.4, 0], [[0.7, "leftleg", "bullet"], [0.5, "body", "bullet"]], false],
        [[2.5, 1.4, 0], [[0.6, "head", "explosive"], [0.4, "body", "explosive"]], false],
        [[-2.5, 1.4, 0], [[0.9, "body", "stab"], [0.6, "rightarm", "burn"]], true],
        [[5, 1.4, 0], [[0.3, "leftarm", "falling"]], false]
    ];
    sleep 4;
    [_us#0] call ace_medical_gui_fnc_openMenu;
    private _kinds = createHashMap;
    {private _t = (CBA_settings_default getVariable _x)#2; (_kinds getOrDefault [_t, [], true]) pushBack _x;} forEach _all;
    {
        _x params ["_n", "_pick"];
        SET_part = _n; private _e0 = count SET_errs; private _f0 = diag_frameNo; private _t0 = diag_tickTime; private _undo = [];
        {
            private _s = _x; private _d = CBA_settings_default getVariable _s;
            private _v = [_d#0, _d#2, _d#3] call _pick;
            if (!isNil "_v") then {_undo pushBack [_s, _s call CBA_settings_fnc_get]; [_s, _v] call _set;};
        } forEach _all;
        sleep 14;
        private _fps = (diag_frameNo - _f0) / (diag_tickTime - _t0);
        {_x call _set;} forEach _undo;
        sleep 2;
        ["3 " + _n, count SET_errs == _e0, format ["%1 options moved, %2 new script errors, %3 fps, casualties %4", count _undo, count SET_errs - _e0, _fps toFixed 0,
            _us apply {[lifeState _x, round (_x getVariable ["ace_medical_heartRate", -1])]}]] call _case;
    } forEach [
        ["all sliders lowest", {params ["", "_t", "_d"]; if (_t in ["SLIDER", "TIME"]) then {_d#0} else {nil}}],
        ["all sliders highest", {params ["", "_t", "_d"]; if (_t in ["SLIDER", "TIME"]) then {_d#1} else {nil}}],
        ["every box turned over", {params ["_v", "_t"]; if (_t == "CHECKBOX") then {!_v} else {nil}}],
        ["every list on its last choice", {params ["", "_t", "_d"]; if (_t == "LIST") then {_d#0 select -1} else {nil}}]
    ];
    closeDialog 0;
    "DONE" call SET_log;
    sleep 1;
    endMission "END1";
};
