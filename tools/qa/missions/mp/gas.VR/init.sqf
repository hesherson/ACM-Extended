// Gas on a dedicated server (B451): people in vehicles, a sealed vehicle, washing the eyes, what is left behind afterwards, detectors
// when somebody joins, and the load of forty people in gas.
//   run_mp.ps1 -Part gas -Mission missions\mp\gas.VR -Helper -Rejoin -NoWatch -LimitMin 9 -JoinPattern "GAS\|join" -DonePattern "GAS\|DONE"
// Two players: "actor" is the one in the gas, "helper" is the other machine and joins again near the end. AI belong to the server.
GAS_log = {diag_log text ("GAS|" + _this)};
GAS_case = {params ["_id", "_ok", "_txt"]; (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _id, _txt]) call GAS_log};
GAS_wait = {params ["_cond", "_max"]; private _t = time; waitUntil {sleep 0.1; (call _cond) || {time - _t > _max}}; call _cond};
GAS_n = 0;
// run code on the server and get its answer
GAS_srv = {
    params ["_code", ["_args", []]];
    GAS_n = GAS_n + 1;
    private _r = format ["GAS_r_%1_%2", profileName, GAS_n];
    GAS_do = [_code, _args, _r]; publicVariableServer "GAS_do";
    [compile format ["!isNil '%1'", _r], 10] call GAS_wait;
    missionNamespace getVariable [_r, objNull]
};
if (isServer) then {
    "GAS_do" addPublicVariableEventHandler {
        params ["", "_v"];
        _v params ["_code", "_args", "_reply"];
        private _r = _args call compile _code;
        missionNamespace setVariable [_reply, if (isNil "_r") then {true} else {_r}, true];
    };
    // a zone of CS that takes AI too: [place, radius] -> the object it hangs on (its zone goes when that is deleted)
    GAS_zone = {
        params ["_at", "_radius"];
        private _here = "Land_HelipadEmpty_F" createVehicle [0, 0, 0]; _here setPosATL _at;
        private _was = allMissionObjects "ACM_HazardObject";
        [_here, false, "Chemical_CS", [_radius, _radius, 0, false, 5], -1, true, true, true, objNull] call ACM_CBRN_fnc_initHazardZone;
        ((allMissionObjects "ACM_HazardObject") - _was) param [0, objNull]
    };
    GAS_man = {
        params ["_at"];
        private _u = (createGroup [west, true]) createUnit ["B_Soldier_F", _at, [], 0, "CAN_COLLIDE"];
        _u setPosATL _at; _u disableAI "MOVE"; _u disableAI "FSM"; _u allowDamage false; _u setSkill 0.7;
        _u
    };
    [] spawn {
        while {true} do {
            sleep 2;
            (format ["SRV|%1|fps %2|handlers %3", missionNamespace getVariable ["GAS_phase", ""], diag_fps toFixed 1, count CBA_common_perFrameHandlerArray]) call GAS_log;
        };
    };
};
if (hasInterface) then {[] execVM (["helper.sqf", "actor.sqf"] select (profileName == "actor"))};
