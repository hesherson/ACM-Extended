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
        private _u2 = _g createUnit ["B_Soldier_F", [4010, 4001.8, 0], [], 0, "CAN_COLLIDE"];
        _u2 setDir 90; _u2 allowDamage false; _u2 disableAI "ALL";
        [_u2, true, 1e6, true] call ace_medical_fnc_setUnconscious;
        private _u3 = _g createUnit ["B_Soldier_F", [4024, 4001.8, 0], [], 0, "CAN_COLLIDE"];
        _u3 setDir 90; _u3 allowDamage false; _u3 disableAI "ALL";
        [_u3, true, 1e6, true] call ace_medical_fnc_setUnconscious;
        sleep 6;
        MPX_pat2 = _u2; publicVariable "MPX_pat2";
        MPX_pat3 = _u3; publicVariable "MPX_pat3";
        diag_log text format ["MPS|server patient %1 %2 %3", _u, lifeState _u, animationState _u];
    };
    [] spawn {
        waitUntil {sleep 0.5; !isNil "MPX_pat"};
        MPS_srvAtt = "";
        addMissionEventHandler ["EachFrame", {
            private _k = typeOf attachedTo MPX_pat;
            if (_k != MPS_srvAtt) then {MPS_srvAtt = _k; (format ["SATT|%1|%2", serverTime toFixed 3, _k]) call MPS_log;};
        }];
        addMissionEventHandler ["PlayerConnected", {(format ["SCONN|%1|%2", serverTime toFixed 2, _this])  call MPS_log;}];
    };
    // B443c: three ways of drawing a docked casualty anew for a player who joined in progress (actor asks: MPX_fix)
    MPX_fixDo = {
        params ["_how", "_p"];
        private _lit = _p getVariable ["acme_sked_litter", objNull];
        (format ["FIX|%1|%2|%3|on %4|lit on %5|lit local %6|pat local %7", serverTime toFixed 2, _how, name _p, typeOf attachedTo _p, typeOf attachedTo _lit, owner _lit, owner _p]) call MPS_log;
        switch (_how) do {
            // V1: he hangs for a second on what the litter hangs on (the carrier), same place and turn, then on the litter again
            case "v1": {
                [[_p, _lit], {
                    params ["_p", "_lit"];
                    private _top = attachedTo _lit;
                    private _off = _top worldToModelVisual (ASLToAGL getPosWorldVisual _p);
                    private _d = _top vectorWorldToModelVisual vectorDirVisual _p; private _u = _top vectorWorldToModelVisual vectorUpVisual _p;
                    _p attachTo [_top, _off]; _p setVectorDirAndUp [_d, _u];
                    [{params ["_p", "_lit"]; [_p, _lit] call acme_sked_fnc_reattach;}, [_p, _lit], 1] call CBA_fnc_waitAndExecute;
                }] remoteExecCall ["call", owner _p];
            };
            // V2: the litter is attached anew to what it hangs on, same place and turn, where the litter is local
            case "v2": {
                [[_lit], {
                    params ["_lit"];
                    private _top = attachedTo _lit;
                    private _off = _top worldToModelVisual (ASLToAGL getPosWorldVisual _lit);
                    private _d = _top vectorWorldToModelVisual vectorDirVisual _lit; private _u = _top vectorWorldToModelVisual vectorUpVisual _lit;
                    _lit attachTo [_top, _off]; _lit setVectorDirAndUp [_d, _u];
                }] remoteExecCall ["call", owner _lit];
            };
            // V3: hidden and shown again for everyone
            case "v3": {
                _p hideObjectGlobal true;
                [{_this hideObjectGlobal false}, _p, 0.5] call CBA_fnc_waitAndExecute;
            };
        };
    };
    "MPX_fix" addPublicVariableEventHandler {(_this select 1) call MPX_fixDo};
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
            {
                if (!isNil "_x" && {!isNull _x}) then {
                    (format ["PAT|%1|%2|%3|%4|tries %5|miss %6|forced %7|hpmk %8|on %9", serverTime toFixed 2, _forEachIndex, animationState _x, typeOf attachedTo _x,
                        _x getVariable ["acme_sked_poseTries", 0], _x getVariable ["acme_sked_poseMiss", 0], missionNamespace getVariable ["ACME_hpmk_poseForced", 0],
                        _x getVariable ["ACME_hpmk_state", ""], typeOf (_x getVariable ["acme_sked_litter", objNull])]) call MPS_log;
                };
            } forEach [missionNamespace getVariable ["MPX_pat", objNull], missionNamespace getVariable ["MPX_pat2", objNull]];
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
