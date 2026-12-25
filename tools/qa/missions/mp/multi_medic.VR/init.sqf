// v1.4.1.2 MP smoke test (blocks B, C, F; A and D in their own missions). Built on mp-smooth mpx18.VR.
// Server: three casualties (downed long before any litter move), test props made HERE (never on a client), and once a
// second its frame rate, counts and the animation changes per second of every casualty (SRATE). Every entity a client
// creates is logged (ECRE); the test itself creates none on a client.
acme_debug_glide = true;
if (hasInterface) then {call compile preprocessFileLineNumbers "log.sqf";} else {
    MPS_log = {diag_log text ("MPS|" + _this)};
    if (isNil "MPS_phase") then {MPS_phase = ["", 0]};
    ["acme_patient_moving", {
        params ["_p", "_k"];
        (format ["MOVE|%1|%2|%3|%4|%5", diag_frameNo, diag_tickTime toFixed 4, MPS_phase select 0, _k, _p getVariable ["ACME_hpmk_state", ""]]) call MPS_log;
    }] call CBA_fnc_addEventHandler;
};
if (isServer) then {
    MPS_ecre = 0;
    addMissionEventHandler ["EntityCreated", {
        params ["_e"];
        private _o = owner _e;
        if (_o > 2 && {!(_e in allPlayers)} && {!(_e isKindOf "CAManBase" && {isPlayer _e})}) then {
            MPS_ecre = MPS_ecre + 1;
            (format ["ECRE|%1|%2|%3|owner %4|%5", serverTime toFixed 2, MPS_phase select 0, typeOf _e, _o, (getModelInfo _e) select 0]) call MPS_log;
        };
    }];
    [] spawn {
        sleep 3;
        private _g = createGroup [west, true];
        {
            private _u = _g createUnit ["B_Soldier_F", _x, [], 0, "CAN_COLLIDE"];
            _u setDir 90; _u allowDamage false; _u disableAI "ALL";
            [_u, true, 1e6, true] call ace_medical_fnc_setUnconscious;
            [_u, 0.35, "leftleg", "stab"] call ace_medical_fnc_addDamageToUnit;
            _u setVariable ["MPS_downAt", serverTime, true];
            missionNamespace setVariable [["MPX_pat", "MPX_pat2", "MPX_pat3", "MPX_pat4"] select _forEachIndex, _u, true];
            sleep 2;
        } forEach [[3996, 4001.8, 0], [4010, 4001.8, 0], [4024, 4001.8, 0], [4040, 4001.8, 0]];
        // An unconscious casualty without an airway dies after some 7 minutes, as he should; this mission runs longer than that
        // and is about litters and monitors. (The blanket's triage tape and the loading "failed" on one who had died.)
        [{{if (!isNull _x && {local _x} && {alive _x}) then {_x setVariable ["ace_medical_spo2", 97, true]}} forEach [MPX_pat, MPX_pat2, MPX_pat3, MPX_pat4]}, 15] call CBA_fnc_addPerFrameHandler;
        diag_log text format ["MPS|server patients %1", [MPX_pat, MPX_pat2, MPX_pat3] apply {[lifeState _x, animationState _x]}];
    };
    // the actor asks the server to run code: [code, args, reply variable]
    "MPX_do" addPublicVariableEventHandler {params ["", "_v"]; _v params ["_c", "_u", ["_r", ""]];
        (format ["SDO|%1|%2", serverTime toFixed 1, _c select [0, 120]]) call MPS_log;
        private _res = _u call compile _c;
        if (_r != "") then {missionNamespace setVariable [_r, if (isNil "_res") then {true} else {_res}, true]};
    };
    [] spawn {
        waitUntil {sleep 0.5; !isNil "MPX_pat4"};
        MPS_ac = [0, 0, 0, 0];
        {
            _x setVariable ["MPS_i", _forEachIndex];
            _x addEventHandler ["AnimStateChanged", {
                params ["_u", "_a"];
                private _i = _u getVariable "MPS_i"; MPS_ac set [_i, (MPS_ac select _i) + 1];
                (format ["SANIM|%1|%2|%3|%4|on %5|hpmk %6|elev %7", serverTime toFixed 3, MPS_phase select 0, _i, toLowerANSI _a,
                    typeOf attachedTo _u, _u getVariable ["ACME_hpmk_state", ""], _u getVariable ["ACME_headElevated", false]]) call MPS_log;
            }];
        } forEach [MPX_pat, MPX_pat2, MPX_pat3, MPX_pat4];
        while {true} do {(format ["SRATE|%1|%2|%3", serverTime toFixed 1, MPS_phase select 0, MPS_ac]) call MPS_log; MPS_ac = [0, 0, 0, 0]; sleep 1;};
    };
    MPS_counts = {
        format ["pfh %1|logic %2|dragc %3|groups %4|all %5|scripts %6|litters %7|seats %8|glides %9|carts %10|ecre %11",
            if (isNil "cba_common_perFrameHandlerArray") then {-1} else {count (cba_common_perFrameHandlerArray select {!isNil "_x"})},
            count (allMissionObjects "Logic"), count (entities "ACME_DragCarrier"), count allGroups, count (allMissionObjects "All"), diag_activeScripts,
            count (entities [["ACME_Talon_Occupied","ACME_SKED_Wrapped","ACME_Talon_Open","ACME_SKED_Open"], [], false, false]),
            count (allMissionObjects "ACME_SeatPoint"), count (allMissionObjects "ACME_GlideCarrier"), count (allMissionObjects "ACME_WheeledLitterCarrier"), MPS_ecre]
    };
    [] spawn {
        while {true} do {
            (format ["SRV|%1|%2|%3|%4|%5", serverTime toFixed 2, diag_fps toFixed 1, diag_fpsMin toFixed 1, call MPS_counts, MPS_phase select 0]) call MPS_log;
            sleep 1;
        };
    };
};
if (hasInterface) then {[] execVM (switch (profileName) do {case "actor": {"actor.sqf"}; case "helper": {"helper.sqf"}; default {"watch.sqf"}})};
