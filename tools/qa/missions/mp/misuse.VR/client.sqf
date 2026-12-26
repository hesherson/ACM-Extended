// Every client. The actor leads the blocks, the others take their share when he asks.
call compile preprocessFileLineNumbers "lib.sqf";
call compile preprocessFileLineNumbers "holds.sqf";
call compile preprocessFileLineNumbers "ints.sqf";
call compile preprocessFileLineNumbers "cells.sqf";
call compile preprocessFileLineNumbers "together.sqf";
call compile preprocessFileLineNumbers "hands.sqf";
waitUntil {sleep 0.1; time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"} && {!isNil "ACME_fnc_hangBagStart"} && {!isNil "ACM_circulation_fnc_beginCPR"}};
diag_log text ("MIS|join " + MIS_role);
disableUserInput true;
player allowDamage false;
player setVariable ["ace_medical_medicClass", 2, true];
player setVariable ["MIS_owner", clientOwner, true];
missionNamespace setVariable ["MIS_own_" + MIS_role, clientOwner, true];
[[3940, 4000, 4060] select ((["actor", "helper", "watch"] find MIS_role) max 0), 3965, 0] params ["_px", "_py"];
player setPosATL [_px, _py, 0];
// (a player who respawns is a new object: marked again in MIS_reborn)
call MIS_kit;
MIS_idleSigns = [player] call MIS_unitSigns;
["INFO", MIS_role + ".idle", format ["marks on a player who holds nothing: %1", MIS_idleSigns]] call MIS_say;
if (MIS_noItem isNotEqualTo []) then {["INFO", MIS_role + ".kit", format ["did not fit or do not exist: %1", MIS_noItem]] call MIS_say};
if (MIS_role == "helper") then {MIS_helperIn = [clientOwner, serverTime]; publicVariable "MIS_helperIn"};
if (MIS_role == "watch") then {MIS_watchIn = [clientOwner, serverTime]; publicVariable "MIS_watchIn"};
if (MIS_role != "actor") exitWith {diag_log text "MISR|ready"};

// ---- the actor ----
[{!isNil "MIS_blocks"}, 60] call MIS_wait;
private _t = time;
waitUntil {sleep 0.5; (!isNil "MIS_helperIn" && {!isNil "MIS_watchIn"}) || {time - _t > 700}};
["INFO", "players", format ["helper %1, observer %2, waited %3 s; blocks %4", !isNil "MIS_helperIn", !isNil "MIS_watchIn", (time - _t) toFixed 0, MIS_blocks]] call MIS_say;
[{!isNil "MIS_plan"}, 30] call MIS_wait;
// (the casualties need 12 s on the ground, and the pond has to be dug)
sleep 8;
private _known = MIS_plan apply {_x select 0};
{if !(_x in _known) then {["SKIP", _x, "there is no such block"] call MIS_say}} forEach MIS_blocks;
private _todo = MIS_plan select {(_x select 0) in MIS_blocks};
// whatever happens, the last line comes: the sum of the blocks' own limits and a margin
private _limit = 120; {_limit = _limit + (_x select 2) + 170} forEach _todo;
MIS_end = {
    if (MIS_closed) exitWith {};
    MIS_closed = true;
    diag_log text format ["MIS|INFO|summary|%1 passed, %2 failed, %3 skipped", MIS_tally select 0, MIS_tally select 1, MIS_tally select 2];
    diag_log text format ["MIS|DONE|%1|%2", MIS_tally select 0, MIS_tally select 1];
};
[_limit] spawn {
    params ["_limit"];
    sleep _limit;
    if (!MIS_closed) then {["SKIP", "time", format ["the whole run took longer than %1 s and was ended", _limit]] call MIS_say; sleep 1; call MIS_end};
};
{
    _x params ["_letter", "_kind", "_sec", "_needHelper", "_cells"];
    private _t0 = time;
    ["INFO", _letter + ".begin", format ["%1, %2 cells, client %3 fps", _kind, count _cells, diag_fps toFixed 0]] call MIS_say;
    if (_needHelper && {isNil "MIS_helperIn"}) then {
        {["SKIP", format ["%1.%2", _letter, _x], "needs the helper client (run_mp.ps1 -Helper)"] call MIS_say} forEach _cells;
    } else {
        switch (_kind) do {
            case "lanes"; case "two": {
                private _others = ["helper", "watch"] select {([_x] call MIS_ownerOf) > 0};
                private _asks = _others apply {[[_x] call MIS_ownerOf, "MIS_lane", [_letter]] call MIS_send};
                private _n = [_letter] call MIS_lane;
                private _ns = _asks apply {[_x, 150] call MIS_get};
                ["INFO", _letter + ".shares", format ["cells: actor %1, %2", _n, [_others, _ns]]] call MIS_say;
            };
            case "pair": {[_letter, _cells, time + _sec] call MIS_pairs};
            case "race": {[_letter, _cells, time + _sec] call MIS_races};
            case "hands": {[_letter, _cells, time + _sec] call MIS_hands};
            case "leave": {[_letter, _cells, time + _sec] call MIS_leave};
        };
    };
    ["INFO", _letter + ".end", format ["%1 s, client %2 fps", (time - _t0) toFixed 0, diag_fps toFixed 0]] call MIS_say;
} forEach _todo;
sleep 3;
call MIS_end;
