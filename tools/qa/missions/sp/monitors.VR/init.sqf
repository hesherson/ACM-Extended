// Monitors test (single player). It presses every key of the Tempus Pro and the Tempus LS on their real screens and reads
// what the page shows after each press. Every line in the RPT starts with "MON|". The last line is "MON|DONE|passes|fails".
MON_log = {diag_log text ("MON|" + _this)};
MON_pass = 0; MON_fail = 0; MON_over = false;
MON_case = {
    params ["_name", "_ok", "_text"];
    if (_ok) then {MON_pass = MON_pass + 1} else {MON_fail = MON_fail + 1};
    (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _name, _text]) call MON_log;
};
MON_done = {if (!MON_over) then {MON_over = true; (format ["DONE|%1|%2", MON_pass, MON_fail]) call MON_log}};
MON_wait = {
    params ["_code", "_limit", ["_args", []]];
    private _t = diag_tickTime;
    waitUntil {sleep 0.05; (_args call _code) || {diag_tickTime - _t > _limit}};
    _args call _code
};
// Only the handler that was added last is called, so this one does what the mod's own does and keeps the test's lines for itself.
MON_hook = {
    params ["_b", "_kind"];
    MON_kind = _kind;
    _b ctrlAddEventHandler ["JSDialog", {
        private _m = _this param [2, ""];
        if ((_m select [0, 3]) == "QA|") exitWith {
            private _p = _m splitString "|";
            MON_parts set [parseNumber (_p param [1, "0"]), _p param [3, ""]];
            MON_count = parseNumber (_p param [2, "1"]);
            true
        };
        if (MON_kind == "pro") then {
            if ((_m select [0, 8]) in ["TP|state", "TP|hist|"]) then {_this call ACME_fnc_tempusUiMessage} else {[{_this call ACME_fnc_tempusUiMessage}, _this] call CBA_fnc_execNextFrame};
        } else {[{_this call ACME_fnc_tempusLsUiMessage}, _this] call CBA_fnc_execNextFrame};
        true
    }];
};
// The words on the page. (Inside the game's window the page is a frame: only what it posts to its parent is heard, an alert is not.)
MON_read = {
    disableSerialization;
    params ["_b"];
    MON_parts = []; MON_count = -1;
    _b ctrlWebBrowserAction ["ExecJS", "(()=>{const say=m=>window.parent!==window?window.parent.postMessage({alert:m},'*'):window.alert(m),t=(document.body.innerText||'').replace(/[|\s]+/g,' ').replace(/[^\x20-\x7e]/g,'?').slice(0,3600),n=Math.max(1,Math.ceil(t.length/450));for(let i=0;i<n;i++)say('QA|'+i+'|'+n+'|'+t.slice(i*450,i*450+450))})()"];
    [{MON_count > 0 && {count MON_parts == MON_count}}, 3] call MON_wait;
    MON_parts joinString ""
};
// The same words without the numbers, which change by themselves.
MON_words = {((_this splitString "0123456789-:./") joinString "#")};
// In a hidden game no script can click a button (ctrlActivate runs no handler). So this looks whether the key can be clicked and
// has its handler (a new one gets the next number), and then runs the line that handler runs.
MON_key = {
    disableSerialization;
    params ["_d", "_kind", "_name"];
    private _keys = _d getVariable [["acme_tempusls_keys", "acme_tempus_keys"] select (_kind == "pro"), []];
    private _var = ["acme_tempusls_key", "acme_tempus_key"] select (_kind == "pro");
    private _i = _keys findIf {((_x select 0) getVariable [_var, ""]) == _name};
    if (_i < 0) exitWith {false};
    private _k = (_keys select _i) select 0;
    if (!ctrlEnabled _k || {!ctrlShown _k} || {(_k ctrlAddEventHandler ["ButtonClick", {}]) < 1}) exitWith {false};
    if (_kind == "pro") then {
        (_d displayCtrl 100) ctrlWebBrowserAction ["ExecJS", format ["tp.key('%1')", _name]];
    } else {[_k] call ACME_fnc_tempusLsKey};
    true
};
MON_shot = {
    MON_shotName = _this;
    private _id = addMissionEventHandler ["EachFrame", {if (MON_shotName != "") then {screenshot MON_shotName; MON_shotName = ""}}];
    [{MON_shotName == ""}, 2] call MON_wait; sleep 0.6;
    removeMissionEventHandler ["EachFrame", _id];
};
// Look at the screen of a device that stands in the world.
MON_look = {
    params ["_o", "_name"];
    (["scr_bl", "scr_br", "scr_tl"] apply {_o modelToWorldWorld (_o selectionPosition [_x, "Memory"])}) params ["_bl", "_br", "_tl"];
    private _mid = (_br vectorAdd _tl) vectorMultiply 0.5;
    private _n = vectorNormalized ((_br vectorDiff _bl) vectorCrossProduct (_tl vectorDiff _bl));
    if ((_n vectorDotProduct ((getPosASL _o) vectorDiff _mid)) > 0) then {_n = _n vectorMultiply -1};
    private _cam = "camera" camCreate (ASLToAGL _mid);
    _cam cameraEffect ["internal", "back"]; showCinemaBorder false;
    _cam camSetFov 0.5; _cam camCommit 0;
    _cam setPosASL (_mid vectorAdd (_n vectorMultiply 0.42));
    _cam setVectorDirAndUp [_n vectorMultiply -1, vectorNormalized (_tl vectorDiff _bl)];
    sleep 3;
    _name call MON_shot;
    _cam cameraEffect ["terminate", "back"]; camDestroy _cam;
};
// Mean time of a frame over some seconds, in ms.
MON_frame = {
    params ["_s"];
    private _f = diag_frameNo; private _t = diag_tickTime;
    sleep _s;
    1000 * (diag_tickTime - _t) / ((diag_frameNo - _f) max 1)
};
[] spawn {
    disableSerialization;
    waitUntil {sleep 0.1; !isNull player && {time > 3}};
    player allowDamage false;
    player setVariable ["ace_medical_medicClass", 2, true];
    [] spawn {sleep 460; ["whole test ends in time", false, ""] call MON_case; call MON_done};
    [] spawn {while {!MON_over} do {sleep 20; (format ["alive at %1 s, %2 fps", round diag_tickTime, round diag_fps]) call MON_log}};
    private _pos = getPosATL player;
    private _pat = createAgent ["B_Soldier_F", _pos vectorAdd [0, 1.6, 0], [], 0, "CAN_COLLIDE"];
    _pat disableAI "ALL";
    [_pat, true, 600, true] call ace_medical_fnc_setUnconscious;
    sleep 3;
    call compile preprocessFileLineNumbers "pro.sqf";
    call compile preprocessFileLineNumbers "ls.sqf";
    call compile preprocessFileLineNumbers "cost.sqf";
    call MON_done;
};
