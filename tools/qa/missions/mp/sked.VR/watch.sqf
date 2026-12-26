// The observer: another player's view of the actor. Its camera stands where the actor asks (MPS_camAt) and turns on him.
// While the actor records (MPS_recState), every frame is saved as a picture and its time logged (CAP lines).
call compile preprocessFileLineNumbers "log.sqf";
waitUntil {time > 1 && {!isNull player}};
"join watch" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [3980, 3988, 0];
setViewDistance 400; setObjectViewDistance [300, 50]; setTerrainGrid 25;
call compile preprocessFileLineNumbers "look.sqf";
MPX_watchIn = player; publicVariable "MPX_watchIn";
// (the observer as a third medic: code the actor sends, run here)
"MPX_wdo" addPublicVariableEventHandler {params ["", "_v"]; _v params ["_c", "_a"]; _a spawn compile _c};
waitUntil {sleep 0.5; !isNil "MPX_actor"};
MPW_cam = "camera" camCreate [4000, 3988, 8];
MPW_cam cameraEffect ["internal", "back"];
MPW_cam camSetFov 0.6;
showCinemaBorder false;
MPW_camLast = [];
MPW_n = 0; MPW_rec = false;
addMissionEventHandler ["EachFrame", {
    private _at = missionNamespace getVariable ["MPS_camAt", []];
    if (_at isNotEqualTo MPW_camLast) then {
        MPW_camLast = _at;
        _at params ["_from", ["_to", objNull]];
        MPW_cam setPosASL _from;
        if (_to isEqualType []) then {MPW_cam camSetTarget (ASLToAGL _to)} else {MPW_cam camSetTarget ([_to, MPX_actor] select (isNull _to))};
        MPW_cam camCommit 0;
        player setPosATL [(_from select 0) + 1.5, (_from select 1) + 1.5, 0];
    };
    (missionNamespace getVariable ["MPS_recState", [false, ""]]) params ["_on", "_cap"];
    if (_on) then {
        MPW_n = MPW_n + 1;
        private _f = format ["v%1.png", MPW_n];
        screenshot _f;
        (format ["CAP|%1|%2|%3|%4", MPW_n, diag_tickTime toFixed 4, serverTime toFixed 4, _cap]) call MPS_log;
    };
}];
[] spawn {while {true} do {(format ["fps|%1|%2", diag_fps toFixed 1, MPS_phase select 0]) call MPS_log; sleep 2}};
waitUntil {sleep 1; (MPS_phase select 0) == "DONE"};
"watch DONE" call MPS_log;
