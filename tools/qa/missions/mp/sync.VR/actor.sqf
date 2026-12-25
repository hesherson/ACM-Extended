// The first medic runs the blocks and holds the log with every verdict.
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"} && {!isNil "ACME_fnc_ownerDispatch"}};
"join actor" call SYN_log;
disableUserInput true;
player allowDamage false;
player setPosATL [4000, 3996, 0]; player setDir 0;
call compile preprocessFileLineNumbers "lib.sqf";
call compile preprocessFileLineNumbers "steps.sqf";
MPX_actor = player; publicVariable "MPX_actor";
[{!isNil "MPX_helperIn" && {!isNil "MPX_watchIn"}}, 170] call SYN_wait;
(format ["players in: helper %1, observer %2", !isNil "MPX_helperIn", !isNil "MPX_watchIn"]) call SYN_info;
[] call SYN_fKit;
sleep 5;
// (the server chose the blocks from block.sqf or from the run's name: server.sqf)
[{!isNil "SYN_blocks"}, 20] call SYN_wait;
if (isNil "SYN_blocks") then {SYN_blocks = ["A", "B", "C", "D"]; ["blocks.chosen", "the server's choice did not arrive: all blocks run"] call SYN_skipped};
(format ["blocks %1|public names %2, sent now and then %3, local %4", SYN_blocks, count SYN_vPublic, count SYN_vAged,
    call {private _n = 0; {_n = _n + count (_x select 1)} forEach SYN_vLocal; _n}]) call SYN_info;
SYN_at = "";
SYN_limits = createHashMapFromArray [["A", 480], ["B", 420], ["C", 420], ["D", 480], ["E", 660], ["F", 420], ["G", 480], ["H", 420]];
if (isNil "MPX_helperIn") then {["players", "the helper is missing: start the run with -Helper"] call SYN_skipped} else {
    {
        private _b = _x;
        private _code = missionNamespace getVariable [format ["SYN_block%1", _b], 0];
        if (_code isEqualTo 0) then {["block." + _b, "no such block"] call SYN_skipped} else {
            SYN_at = _b; SYN_ended = false;
            private _t = diag_tickTime;
            private _h = [_code] spawn {params ["_code"]; [] call _code; SYN_ended = true};
            // a block that hangs is stopped: the mission always reaches DONE
            waitUntil {sleep 0.5; scriptDone _h || {diag_tickTime - _t > (SYN_limits getOrDefault [_b, 480])}};
            if (!scriptDone _h) then {terminate _h};
            ["block." + _b, SYN_ended, format ["%1 s%2", (diag_tickTime - _t) toFixed 0, ["|stopped by the time limit, or by a script error: its later checks did not run", ""] select SYN_ended]] call SYN_case;
            if (!SYN_ended) then {
                [] call SYN_fClose; [] call SYN_fStop;
                ["SYN_sDrop", [SYN_cas apply {_x select 0}]] call SYN_srv;
            };
            (format ["LOAD|block %1|frame rate %2|sampling took at most %3 ms in a second", _b, diag_fps toFixed 1, SYN_sampleMs toFixed 1]) call SYN_info; SYN_sampleMs = 0;
        };
    } forEach SYN_blocks;
};
sleep 3;
(format ["TOTAL|%1 passed, %2 failed, %3 not run", SYN_pass, SYN_fail, SYN_skip]) call SYN_info;
(format ["DONE|%1|%2", SYN_pass, SYN_fail]) call SYN_log;
