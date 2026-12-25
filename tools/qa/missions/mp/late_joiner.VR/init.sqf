call compile preprocessFileLineNumbers "state.sqf";
acme_debug_glide = true;
// B436 probe. Clients log what they draw every frame (log.sqf); the server logs only once a second (its load and
// counts) and measures its ACME handlers at each check point, so its own logging does not load it.
if (hasInterface) then {call compile preprocessFileLineNumbers "log.sqf";} else {
    MPS_log = {diag_log text ("MPS|" + _this)};
    if (isNil "MPS_phase") then {MPS_phase = ["", 0]};
    // (B439: when the move-start event reaches the server, and the HPMK state it then has)
    ["acme_patient_moving", {
        params ["_p", "_k"];
        (format ["MOVE|%1|%2|%3|%4|%5", diag_frameNo, diag_tickTime toFixed 4, MPS_phase select 0, _k, _p getVariable ["ACME_hpmk_state", ""]]) call MPS_log;
    }] call CBA_fnc_addEventHandler;
};
if (isServer) then {
    "acmepw" serverCommand "#monitords 1";
    [] spawn {
        sleep 3;
        private _g = createGroup [west, true];
        private _all = [];
        for "_i" from 0 to 11 do {
            private _u = _g createUnit ["B_Soldier_F", [3996 + 6 * _i, 4001.8, 0], [], 0, "CAN_COLLIDE"];
            _u setDir 90; _u allowDamage false; _u disableAI "ALL"; _all pushBack _u;
        };
        sleep 3;
        {[_x, true, 1e6, true] call ace_medical_fnc_setUnconscious;} forEach _all;
        sleep 6;
        MPX_ps = _all; publicVariable "MPX_ps";
    };
    // every second: the server's frame rate and lowest frame rate, objects and handlers
    [] spawn {
        while {true} do {
            private _pfh = if (isNil "cba_common_perFrameHandlerArray") then {-1} else {count (cba_common_perFrameHandlerArray select {!isNil "_x"})};
            (format ["SRV|%1|%2|%3|pfh %4|all %5", serverTime toFixed 2, diag_fps toFixed 1, diag_fpsMin toFixed 1, _pfh, count (allMissionObjects "All")]) call MPS_log;
            sleep 1;
        };
    };
};
if (hasInterface) then {[] execVM (switch (profileName) do {case "actor": {"actor.sqf"}; case "helper": {"helper.sqf"}; default {"watch.sqf"}})};
