// Block E: does every machine show the same pose? Each pose the mod puts on a medic or a casualty is begun, looked at on
// all four machines, ended, and looked at again. A move that has no way out leaves the others with the old pose for good
// (2026-12-24: a medic who had got up went on lying there for everybody else).
["SYN_poseAsk", {
    params ["_id", "_units", "_who"];
    ["SYN_poseSay", [_id, SYN_me, _units apply {[toLowerANSI animationState _x, "gone"] select (isNull _x)}], _who] call CBA_fnc_targetEvent;
}] call CBA_fnc_addEventHandler;
// every machine writes down each move of the players as it plays there
[] spawn {
    private _seen = [];
    while {true} do {
        {
            if !(_x in _seen) then {
                _seen pushBack _x;
                _x addEventHandler ["AnimStateChanged", {params ["_u", "_a"]; (format ["MOVE|%1|%2|%3", (call SYN_clock) toFixed 2, name _u, _a]) call SYN_log}];
            };
        } forEach allPlayers;
        sleep 1;
    };
};
if (!SYN_isActor) exitWith {};
SYN_poseAll = createHashMap;
["SYN_poseSay", {params ["_id", "_m", "_a"]; (SYN_poseAll getOrDefault [_id, [], true]) pushBack [_m, _a]}] call CBA_fnc_addEventHandler;
SYN_poseKind = {
    // the game's own standing, kneeling and prone moves count by stance (each machine picks its idle move itself), and so
    // do the lying poses of an unconscious casualty; everything else counts by name
    params ["_a"];
    if (_a in ["unconscious", "deadstate", "acm_lyingstate"] || {(_a find "ace_medical_engine_uncon_anim") == 0}) exitWith {"lying"};
    if ((_a find "amovperc") == 0 || {(_a find "aidlperc") == 0}) exitWith {"standing"};
    if ((_a find "amovpknl") == 0 || {(_a find "aidlpknl") == 0}) exitWith {"kneeling"};
    if ((_a find "amovppne") == 0 || {(_a find "aidlppne") == 0}) exitWith {"prone"};
    _a
};
SYN_poseSame = {
    // [units, longest wait] -> per unit [same, seconds until it was, text]; asked again every half second
    params ["_units", "_max"];
    private _t = diag_tickTime; private _r = _units apply {[false, _max, ""]}; private _first = _units apply {""};
    while {true} do {
        private _id = call SYN_newId;
        ["SYN_poseAsk", [_id, _units, player]] call CBA_fnc_globalEvent;
        [{count (SYN_poseAll getOrDefault [_this select 0, []]) >= 4}, 2, [_id]] call SYN_wait;
        private _all = SYN_poseAll getOrDefault [_id, []]; SYN_poseAll deleteAt _id;
        {
            private _i = _forEachIndex;
            if !(_x select 0) then {
                private _kinds = _all apply {[(_x select 1) select _i] call SYN_poseKind};
                private _ok = count _all >= 4 && {count (_kinds arrayIntersect _kinds) == 1};
                private _txt = if (_ok) then {(_all select 0) select 1 select _i} else {(_all apply {format ["%1 %2", _x select 0, (_x select 1) select _i]}) joinString ", "};
                if ((_first select _i) == "") then {_first set [_i, _txt]};
                if ((_first select _i) != _txt) then {_txt = format ["%1|at first: %2", _txt, _first select _i]};
                _r set [_i, [_ok, diag_tickTime - _t, _txt]];
            };
        } forEach _r;
        if ((_r findIf {!(_x select 0)}) < 0 || {diag_tickTime - _t > _max}) exitWith {};
        sleep 0.5;
    };
    _r
};
SYN_poseStep = {
    // [name, casualty, begin, seconds until the pose is looked at, end]
    params ["_name", "_l", "_begin", "_wait", ["_end", {}]];
    private _units = [player, [_l] call SYN_cas_];
    private _h = [_l, _begin] spawn {params ["_l", "_begin"]; private _r = [_l] call _begin; SYN_poseBegan = if (isNil "_r") then {true} else {_r}};
    SYN_poseBegan = "did not return";
    sleep _wait;
    private _d = [_units, 4] call SYN_poseSame;
    private _t = diag_tickTime;
    waitUntil {sleep 0.1; scriptDone _h || {diag_tickTime - _t > 30}};
    if (!scriptDone _h) then {terminate _h};
    [_l] call _end;
    sleep 3;
    private _a = [_units, 6] call SYN_poseSame;
    {
        _x params ["_when", "_r"];
        {
            _x params ["_ok", "_s", "_txt"];
            [format ["%1.%2.%3.%4", SYN_at, _name, _when, ["medic", "casualty"] select _forEachIndex], _ok, format ["%1 on every machine%2|%3", ["not the same", "the same"] select _ok, if (_ok) then {format [", %1 s after the look began", _s toFixed 1]} else {""}, _txt]] call SYN_case;
        } forEach _r;
    } forEach [["during", _d], ["after", _a]];
    (format ["POSE|%1|began: %2", _name, SYN_poseBegan]) call SYN_info;
};
SYN_blockF = {
    // the work poses alone, each from standing, from the crouch, out of the menu, and out of the held pulse pose
    ["F", [["f_main"]]] call SYN_begin;
    {
        _x params ["_cls", "_part"];
        {
            _x params ["_from", "_ready"];
            ["f_main"] call SYN_fNear;
            [] call _ready;
            [format ["%1.%2", _cls, _from], "f_main", compile format ["params ['_l']; [_l, '%1', '%2', false] call SYN_fTreat", _part, _cls], 1.6, {[] call SYN_fClose; player switchMove ""; [] call SYN_fClose}] call SYN_poseStep;
        } forEach [
            ["standing", {player playActionNow "PlayerStand"; sleep 1.5}],
            ["crouched", {player playActionNow "PlayerCrouch"; sleep 1.5}],
            ["menu", {[["f_main"] call SYN_cas_] call ace_medical_gui_fnc_openMenu; sleep 2.5}],
            ["pulse", {["f_main", "leftarm", "CheckPulse", false] call SYN_fTreat; sleep 1.5}]
        ];
    } forEach [["CheckResponse", "head"], ["CheckAirway", "head"], ["ACME_InspectChest", "body"], ["CheckBloodPressure", "leftarm"]];
    ["SYN_sDrop", [["f_main"]]] call SYN_srv;
    sleep 1;
    (format ["BLOCK|F ends|%1 s", (call SYN_clock) toFixed 1]) call SYN_info;
};
SYN_blockE = {
    private _ls = ["E", [["e_main"], ["e_wake"], ["e_lying"]]] call SYN_begin;
    ["E.poses"] call SYN_ph;
    private _treat = {
        // (some are offered only when the last pose is over: up to 12 s for that)
        params ["_name", "_part", "_cls", ["_wait", 1.5], ["_end", {[] call SYN_fClose}]];
        ["e_main"] call SYN_fNear;
        [{[player, ["e_main"] call SYN_cas_, _this select 0, _this select 1] call ace_medical_treatment_fnc_canTreat}, 12, [_part, _cls]] call SYN_wait;
        [_name, "e_main", compile format ["params ['_l']; [_l, '%1', '%2'] call SYN_fTreat", _part, _cls], _wait + 0.4, _end] call SYN_poseStep;
    };
    ["menu", "e_main", {params ["_l"]; [_l] call SYN_fNear; [[_l] call SYN_cas_] call ace_medical_gui_fnc_openMenu; sleep 5; true}, 3, {[] call SYN_fClose}] call SYN_poseStep;
    ["laptop", "e_main", {
        [player, "Acts_Kore_TalkingOverRadio_in"] call ACME_fnc_doAnim; sleep 1.6;
        [player, "Acts_Kore_TalkingOverRadio_loop"] call ACME_fnc_doAnim; sleep 3; true
    }, 2.5, {uiNamespace setVariable ["ACME_MC_operator", player]; [displayNull] call ACME_fnc_megacodeClosePanel; uiNamespace setVariable ["ACME_MC_operator", objNull]}] call SYN_poseStep;
    ["pulse", "leftarm", "CheckPulse"] call _treat;
    ["response", "head", "CheckResponse"] call _treat;
    ["airway", "head", "CheckAirway"] call _treat;
    ["pupils", "head", "ACME_AssessPupils"] call _treat;
    ["breaths", "body", "ACME_MeasureRespirations"] call _treat;
    ["steth", "body", "UseStethoscope", 3] call _treat;
    ["chest", "body", "ACME_InspectChest"] call _treat;
    ["skin", "body", "ACME_FeelSkin", 3] call _treat;
    ["refill", "leftarm", "CheckBloodPressure"] call _treat;
    ["bandage", "leftleg", "BasicBandage"] call _treat;
    ["SYN_sBreak", ["e_main"]] call SYN_srv; sleep 1;
    ["splint", "rightleg", "Splint"] call _treat;
    ["press", "leftleg", "ACME_DirectPressure", 3, {params ["_l"]; [_l, "leftleg", "ACME_StopDirectPressure", false] call SYN_fTreat}] call _treat;
    ["side", "body", "RecoveryPosition", 6.5] call _treat;
    ["sideoff", "body", "CancelRecoveryPosition", 3] call _treat;
    ["headup", "head", "ACME_ElevateHead", 7] call _treat;
    ["headdown", "head", "ACME_LowerHead", 5] call _treat;
    ["prep", "body", "ACME_PrepHPMK"] call _treat;
    ["wrap", "body", "ACME_WrapHPMK", 4] call _treat;
    ["unwrap", "body", "ACME_UnwrapHPMK", 4] call _treat;
    ["cpr", "e_main", {params ["_l"]; [_l] call SYN_fCPR}, 5, {[] call SYN_fStop; sleep 1; [] call SYN_fClose}] call SYN_poseStep;
    ["bvm", "e_main", {params ["_l"]; [_l] call SYN_fBVM}, 5, {[] call SYN_fStop; sleep 1; [] call SYN_fClose}] call SYN_poseStep;
    // somebody who wakes by himself, untreated: he rolls over and gets up; and one who was treated: he stays down until he is told
    ["wake", "e_wake", {params ["_l"]; ["SYN_sWake", [_l, false]] call SYN_srv}, 4] call SYN_poseStep;
    ["again", "e_wake", {params ["_l"]; ["SYN_sSleep", [_l]] call SYN_srv}, 4] call SYN_poseStep;
    ["lying", "e_lying", {params ["_l"]; ["SYN_sWake", [_l, true]] call SYN_srv}, 4] call SYN_poseStep;
    ["getup", "e_lying", {params ["_l"]; [[_l] call SYN_cas_, true] call ACM_core_fnc_getUp; true}, 3] call SYN_poseStep;
    // the same with a player
    ["SYN_sAdd", ["e_player", MPX_helperUnit]] call SYN_srv;
    [{!isNull (["e_player"] call SYN_cas_)}, 5] call SYN_wait;
    ["playerdown", "e_player", {[["SYN_fDown", ["e_player"]] call SYN_other, 15] call SYN_answer}, 5] call SYN_poseStep;
    ["playerup", "e_player", {[["SYN_fUp", []] call SYN_other, 25] call SYN_answer}, 9] call SYN_poseStep;
    ["SYN_sDrop", [_ls + ["e_player"]]] call SYN_srv;
    sleep 1;
    (format ["BLOCK|E ends|%1 s", (call SYN_clock) toFixed 1]) call SYN_info;
};
