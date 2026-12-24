// What players do by accident or on purpose while they hold, carry or treat something. Tag: MIS.
// Three clients (run_mp.ps1 -Helper) and the dedicated server. Results are in the actor's log, lines "MIS|".
// Blocks and cells: plan.sqf. Which blocks: the -Part name (misa, misbc) or block.sqf.
call compile preprocessFileLineNumbers "common.sqf";
if (isServer) then {
    createMarker ["respawn_west", [3990, 3950, 0]];
    // the runner names the mission "mp" + Part + time: the letters after "mis" are the blocks
    // (any other name, as in the editor: block.sqf)
    private _n = toLowerANSI missionName; private _b = [];
    if ((_n find "mpmis") == 0) then {
        {if (_x in "0123456789._") exitWith {}; _b pushBackUnique toUpperANSI _x} forEach ((_n select [5]) splitString "");
    };
    MIS_plan = call compile preprocessFileLineNumbers "plan.sqf";
    if (_b isEqualTo []) then {_b = call compile preprocessFileLineNumbers "block.sqf"};
    MIS_blocks = _b;
    diag_log text format ["MISR|server mission %1 blocks %2", missionName, MIS_blocks];
    publicVariable "MIS_plan"; publicVariable "MIS_blocks";
    call compile preprocessFileLineNumbers "server.sqf";
    // the server's load every 10 s: rate, objects, scripts
    [] spawn {
        while {true} do {
            sleep 10;
            diag_log text format ["MISR|SRV|%1|fps %2|units %3|scripts %4|drag carriers %5|glides %6|simple objects %7", serverTime toFixed 0, diag_fps toFixed 0, count allUnits, diag_activeScripts,
                count (entities "ACME_DragCarrier"), count (allMissionObjects "ACME_GlideCarrier"), count (allSimpleObjects [])];
        };
    };
};
if (hasInterface) then {[] execVM "client.sqf"};
