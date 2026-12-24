// Load test on a dedicated server: frame rate, script time, objects and network with 0, 5, 15 and 30 casualties.
// Tag LOD. The actor leads, the helper is the second medic, the observer (watch) only looks and reads variables.
// Every machine measures itself and writes to its own log; the checks and the last line are in the actor's log.
// analyse_load.py makes one table of a finished run.
call compile preprocessFileLineNumbers "plan.sqf";
call compile preprocessFileLineNumbers "log.sqf";
call compile preprocessFileLineNumbers "measure.sqf";
call compile preprocessFileLineNumbers "report.sqf";
[] spawn {
    scriptName "lod_wrap";
    // the mod's functions are there after its preInit; the counters go on once
    waitUntil {sleep 0.2; time > 0 && {!isNil "acme_sked_fnc_request"}};
    // (CBA puts its own network handlers on in a script that starts with the mission: ours come after them)
    sleep 1;
    call LOD_tapCBA;
    isNil {call LOD_rxSetup};
    LOD_meterReady = true;
};
if (isServer) then {
    call compile preprocessFileLineNumbers "server.sqf";
    // the part of run_mp.ps1 is in the server's name of the mission: mp<part><date and time>
    private _blocks = [];
    private _m = missionName regexFind ["mplod([abc]+)[0-9]/i", 0];
    if (_m isNotEqualTo []) then {
        _blocks = ((toUpperANSI (((_m select 0) select 1) select 0)) splitString "") select {_x in LOD_steps};
    };
    if (_blocks isEqualTo []) then {_blocks = call compile preprocessFileLineNumbers "block.sqf"};
    LOD_blocks = _blocks;
    publicVariable "LOD_blocks";
    ["start", "blocks", format ["%1, mission %2", _blocks, missionName]] call LOD_info;
};
if (hasInterface) then {[] execVM (switch (profileName) do {case "actor": {"actor.sqf"}; case "helper": {"helper.sqf"}; default {"watch.sqf"}})};
