// Lift, carry and load test (TAG LFT). Server: makes the casualties of the chosen blocks and answers the actor.
// Actor: does everything as a player and counts the results. Helper: second rescuer. Watch: the medic who treats
// at each step, and a second view of everything.
LFT_block = "-"; LFT_stepNow = "-";
call compile preprocessFileLineNumbers "lib.sqf";
// Which blocks: the letters after "lft" in the runner's -Part (it is in the folder name, "mplftab2026..." means A and B).
// With no letters there, block.sqf decides. Only the server knows the folder name, so it tells the others.
if (isServer) then {
    private _all = ["A", "B", "L", "C", "D", "E", "V", "F", "G", "H", "K"];
    private _name = toLowerANSI missionName; private _pick = [];
    private _i = _name find "lft";
    if (_i >= 0) then {
        _name = _name select [_i + 3];
        {private _b = toUpperANSI _x; if !(_b in _all) exitWith {}; _pick pushBackUnique _b} forEach (_name splitString "" );
    };
    LFT_blocks = if (_pick isEqualTo []) then {call compile preprocessFileLineNumbers "block.sqf"} else {_pick};
    publicVariable "LFT_blocks";
};
// where each block works, and how many casualties it needs lying there from the start
LFT_table = createHashMapFromArray [
    ["A", [[3900, 3900, 0], 3]], ["B", [[3900, 3980, 0], 2]], ["L", [[3880, 4060, 0], 11]], ["C", [[3990, 3900, 0], 3]],
    ["D", [[3990, 3980, 0], 2]], ["E", [[3990, 4060, 0], 6]], ["V", [[4300, 3900, 0], 0]], ["F", [[4080, 3900, 0], 2]],
    ["G", [[4080, 3980, 0], 1]], ["H", [[4080, 4040, 0], 1]], ["K", [[4080, 4120, 0], 1]]
];
"LFT_ask" addPublicVariableEventHandler {(_this select 1) call LFT_answer};
"LFT_snapReq" addPublicVariableEventHandler {(_this select 1) call LFT_snapAnswer};
if (isServer) then {
    call compile preprocessFileLineNumbers "srv.sqf";
    createMarker ["respawn_west", [4080, 3960, 0]];
    [] spawn {
        sleep 3;
        {
            private _b = _x;
            (LFT_table getOrDefault [_b, [[4000, 4000, 0], 0]]) params ["_at", "_n"];
            for "_i" from 0 to (_n - 1) do {
                private _u = [_at vectorAdd [_i * 9, 0, 0]] call LFT_S_pat;
                missionNamespace setVariable [format ["LFT_p_%1_%2", _b, _i], _u, true];
                sleep 0.3;
            };
        } forEach LFT_blocks;
        LFT_ready = serverTime; publicVariable "LFT_ready";
        "INFO|server|casualties made" call LFT_log;
    };
    [] spawn {
        while {true} do {
            (format ["SRV|%1|%2|fps %3 min %4|units %5|litters %6|logics %7|simple %8", serverTime toFixed 1, LFT_stepNow, diag_fps toFixed 1, diag_fpsMin toFixed 1,
                count allUnits, count (entities [["ACME_SKED_Base"], [], false, false]), count (entities "Logic"), count (allSimpleObjects [])]) call LFT_log;
            sleep 2;
        };
    };
};
if (hasInterface) then {[] execVM (["other.sqf", "actor.sqf"] select (LFT_me == "actor"))};
