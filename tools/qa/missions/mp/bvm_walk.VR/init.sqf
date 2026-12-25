// Breaths on the move (B451): a medic bags a casualty while another player wheels, drags or lifts his litter.
//   run_mp.ps1 -Part bvmw -Mission missions\mp\bvm_walk.VR -Helper -LimitMin 14 -JoinPattern "BWK\|join" -DonePattern "BWK\|DONE"
// Three players: "actor" bags, "helper" moves the litter, "watch" films it, is the second bearer, and is the third machine on which his
// place beside the face is measured. walk.py reads the logs. The server makes the props and the casualties.
BWK_log = {diag_log text ("BWK|" + _this)};
call compile preprocessFileLineNumbers "lib.sqf";
if (isServer) then {
    "BWK_do" addPublicVariableEventHandler {
        params ["", "_v"];
        _v params ["_code", "_args", "_reply"];
        private _r = _args call compile _code;
        missionNamespace setVariable [_reply, if (isNil "_r") then {true} else {_r}, true];
    };
    [] spawn {
        sleep 3;
        private _all = [];
        {
            private _u = (createGroup [west, true]) createUnit ["B_Soldier_F", _x, [], 0, "CAN_COLLIDE"];
            _u setDir 90; _u allowDamage false; _u disableAI "ALL";
            [_u, true, 1e6, true] call ace_medical_fnc_setUnconscious;
            _all pushBack _u;
            sleep 1.5;
        } forEach [[3996, 4004, 0], [4016, 4004, 0], [4036, 4004, 0]];
        BWK_pats = _all; publicVariable "BWK_pats";
        while {true} do {
            (format ["SRV|%1|%2|fps %3|min %4|all %5", BWK_phase, serverTime toFixed 1, diag_fps toFixed 1, diag_fpsMin toFixed 1, count allMissionObjects "All"]) call BWK_log;
            sleep 2;
        };
    };
};
if (hasInterface) then {[] execVM (switch (profileName) do {case "actor": {"actor.sqf"}; case "helper": {"helper.sqf"}; default {"watch.sqf"}})};
