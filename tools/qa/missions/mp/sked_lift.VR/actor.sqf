// ======== SKED, Talon litter and wheeled carrier: every way to load, strap, lift, carry, tow, hoist and unload ========
// The letters after "lft" in -Part choose the blocks (-Part lfta: block A). Otherwise block.sqf names them. Result lines: LFT|PASS / FAIL / SKIP|<block> <check>|<detail>, LFT|INFO|..., and
// at the end LFT|DONE|passes|fails. "START <step> at <clock>" and "END <step> at <clock>" lines go with perf.csv of the
// run folder: python net.py <run folder> gives the server's network packets for each step.
waitUntil {!isNil "LFT_blocks" && {time > 1} && {!isNull player} && {!isNil "acme_sked_fnc_request"} && {!isNil "ace_interact_menu_fnc_compileMenu"}};
("join actor, blocks " + str LFT_blocks) call LFT_log;
disableUserInput true;
player allowDamage false;
player addBackpack "B_Carryall_khk";
LFT_actor = player; publicVariable "LFT_actor";
private _t = diag_tickTime;
waitUntil {sleep 0.5; (!isNil "LFT_ready" && {!isNil "LFT_in_watch"} && {!isNil "LFT_in_helper"}) || {diag_tickTime - _t > 200}};
LFT_hasWatch = !isNil "LFT_in_watch"; LFT_hasHelper = !isNil "LFT_in_helper";
LFT_machines = ["server"]; if (LFT_hasHelper) then {LFT_machines pushBack "helper"}; if (LFT_hasWatch) then {LFT_machines pushBack "watch"};
["machines", format ["%1; server ready %2", LFT_machines, !isNil "LFT_ready"]] call LFT_info;
["second rescuer is here", LFT_hasHelper, "run with -Helper"] call LFT_ok;
["medic is here", LFT_hasWatch, "the watch machine, run without -NoWatch"] call LFT_ok;
// the way orders reach the other machines, tried once on each
{[format ["%1 answers orders", _x], ([_x, {params ["_a"]; _a + LFT_me}, ["from "]] call LFT_on) isEqualTo ("from " + _x), ""] call LFT_ok} forEach LFT_machines;
private _limits = createHashMapFromArray [["A", 420], ["B", 400], ["L", 230], ["C", 420], ["D", 400], ["E", 440], ["V", 380], ["F", 380], ["G", 440], ["H", 560], ["K", 380]];
{
    LFT_block = _x;
    LFT_station = (LFT_table getOrDefault [_x, [[4000, 4000, 0], 0]]) select 0; publicVariable "LFT_station";
    [LFT_station vectorAdd [0, -5, 0], 0] call LFT_put;
    {if (_x in LFT_machines) then {
        [_x, {params ["_at"]; if (!isNull objectParent player) then {moveOut player}; [_at, 0] call LFT_put; true}, [LFT_station vectorAdd ([[-4, -5, 0], [4, -5, 0]] select (_x == "helper"))]] call LFT_on;
    }} forEach ["helper", "watch"];
    // a casualty who has just fallen still moves: nothing is done to him for 12 s
    private _need = (LFT_table getOrDefault [_x, [[], 0]]) select 1;
    if (_need > 0) then {
        private _last = missionNamespace getVariable [format ["LFT_p_%1_%2", _x, _need - 1], objNull];
        waitUntil {sleep 0.2; isNull _last || {serverTime - (_last getVariable ["LFT_downAt", 0]) > 12}};
        private _all = []; for "_i" from 0 to (_need - 1) do {_all pushBack (_i call LFT_pat)};
        ["casualties lie there out cold", (_all findIf {isNull _x || {!alive _x} || {!(_x getVariable ["ACE_isUnconscious", false])} || {!isNull ([_x] call LFT_litter)}}) < 0, str (_all apply {[alive _x, lifeState _x]})] call LFT_ok;
    };
    sleep 1;
    LFT_blockEnd = "";
    private _began = diag_tickTime;
    private _h = [_x] spawn {params ["_b"]; call compile preprocessFileLineNumbers format ["blk%1.sqf", _b]; LFT_blockEnd = _b;};
    private _limit = _limits getOrDefault [_x, 400];
    waitUntil {sleep 0.2; scriptDone _h || {diag_tickTime - _began > _limit}};
    if (!scriptDone _h) then {terminate _h};
    [format ["block %1 ran to its end", _x], LFT_blockEnd == _x, format ["%1 s (limit %2)", (diag_tickTime - _began) toFixed 0, _limit]] call LFT_ok;
    LFT_stepNow = _x + " between"; publicVariable "LFT_stepNow";
    call LFT_clean;
    if ("helper" in LFT_machines) then {["helper", {call LFT_clean; true}, [], 12] call LFT_on};
} forEach LFT_blocks;
LFT_block = "-";
["skipped", str (LFT_n select 2)] call LFT_info;
sleep 1;
(format ["DONE|%1|%2", LFT_n select 0, LFT_n select 1]) call LFT_log;
