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
        private _u = _g createUnit ["B_Soldier_F", [3996, 4001.8, 0], [], 0, "CAN_COLLIDE"];
        _u setDir 90; _u allowDamage false; _u disableAI "ALL";
        sleep 3;
        [_u, true, 1e6, true] call ace_medical_fnc_setUnconscious;
        sleep 6;
        MPX_pat = _u; publicVariable "MPX_pat";
        diag_log text format ["MPS|server patient %1 %2 %3", _u, lifeState _u, animationState _u];
    };
    MPS_counts = {
        private _pfh = if (isNil "cba_common_perFrameHandlerArray") then {-1} else {count (cba_common_perFrameHandlerArray select {!isNil "_x"})};
        // (B439: then seat points and glide logics, and wheeled carriers)
        format ["%1|%2|%3|%4|%5|%6|%7|seats %8|glides %9|carts %10", _pfh, count (allMissionObjects "Logic"), count (entities "ACME_DragCarrier"),
            count allGroups, count (allMissionObjects "All"), diag_activeScripts, count (entities [["ACME_Talon_Occupied","ACME_SKED_Wrapped","ACME_Talon_Open","ACME_SKED_Open","ACME_WheeledLitterCarrier"], [], false, false]),
            count (allMissionObjects "ACME_SeatPoint"), count (allMissionObjects "ACME_GlideCarrier"), count (allMissionObjects "ACME_WheeledLitterCarrier")]
    };
    // every second: server frame rate, lowest frame rate, handler and object counts, phase
    [] spawn {
        while {true} do {
            (format ["SRV|%1|%2|%3|%4|%5", serverTime toFixed 2, diag_fps toFixed 1, diag_fpsMin toFixed 1, call MPS_counts, MPS_phase select 0]) call MPS_log;
            sleep 1;
        };
    };
    // at each check point: the same counts, and what ACME's always-running server handlers cost (ms per call)
    "MPS_leak" addPublicVariableEventHandler {
        params ["", "_n"];
        [_n] spawn {
            params ["_n"];
            private _cost = [
                ["orientLocal", {call acme_sked_fnc_orientLocal}],
                ["freeHold", {call acme_sked_fnc_freeHold}],
                ["slideLocal", {call acme_sked_fnc_slideLocal}]
            ] apply {[_x select 0, ((diag_codePerformance [_x select 1, 0, 200]) select 0) toFixed 4]};
            (format ["LEAK|%1|%2|%3", _n, call MPS_counts, _cost]) call MPS_log;
            if (_n in ["I0", "A", "H", "END"]) then {
                (format ["PFHS|%1|%2", _n, (cba_common_perFrameHandlerArray select {!isNil "_x"}) apply {[(_x select 1), (str (_x select 0)) select [0, 90]]}]) call MPS_log;
            };
        };
    };
};
if (hasInterface) then {[] execVM (switch (profileName) do {case "actor": {"actor.sqf"}; case "helper": {"helper.sqf"}; default {"watch.sqf"}})};
