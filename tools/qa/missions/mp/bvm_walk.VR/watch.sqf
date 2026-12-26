// The third machine: its camera goes along with the litter, and its player is the second bearer when one is needed.
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join watch" call BWK_log;
disableUserInput true; player allowDamage false;
player setPosATL [3984, 3990, 0];
setViewDistance 400; setObjectViewDistance [300, 50];
BWK_watchIn = player; publicVariable "BWK_watchIn";
BWW_cam = "camera" camCreate [3990, 3996, 3]; BWW_cam cameraEffect ["internal", "back"]; showCinemaBorder false;
BWW_off = [2.4, 1.6, 0.9];
addMissionEventHandler ["EachFrame", {
    (missionNamespace getVariable ["BWK_pair", []]) params [["_m", objNull], ["_p", objNull]];
    if (isNull _p) exitWith {};
    private _l = _p call BWK_litter;
    private _face = _p modelToWorldVisual (_p selectionPosition "head");
    private _f = if (isNull _l) then {vectorDirVisual _p} else {vectorDirVisual _l}; _f set [2, 0]; _f = vectorNormalized _f;
    private _r = [_f select 1, -(_f select 0), 0];
    private _from = _face vectorAdd (_r vectorMultiply (BWW_off select 0)) vectorAdd (_f vectorMultiply (BWW_off select 1)) vectorAdd [0, 0, BWW_off select 2];
    BWW_cam setPosATL _from;
    BWW_cam camSetTarget _face; BWW_cam camSetFov 0.75; BWW_cam camCommit 0;
}];
// a still: BWK_shot = [number, name, offset right/ahead/up of the face]
[] spawn {
    private _last = 0;
    while {true} do {
        waitUntil {sleep 0.02; !isNil "BWK_shot" && {(BWK_shot select 0) != _last}};
        BWK_shot params ["_n", "_name", "_off"];
        _last = _n;
        BWW_off = _off;
        sleep 0.35;
        screenshot format ["w%1_%2.png", _n, _name];
        (format ["shot|%1|%2|%3", _n, _name, toLowerANSI animationState ((missionNamespace getVariable ["BWK_pair", [objNull]]) select 0)]) call BWK_log;
    };
};
[] spawn {while {true} do {(format ["FPS|%1|%2|min %3|poses %4", BWK_phase, diag_fps toFixed 1, diag_fpsMin toFixed 1, BWK_poseEvents]) call BWK_log; sleep 1}};
// second bearer: BWK_second = [number, "rear" or "side", litter]
private _last = 0;
while {true} do {
    waitUntil {sleep 0.05; !isNil "BWK_second" && {(BWK_second select 0) != _last}};
    BWK_second params ["_n", "_role", "_o"];
    _last = _n;
    switch (_role) do {
        case "rear": {
            private _lead = _o getVariable ["acme_drag_by", objNull];
            private _away = (getPosASL _o) vectorDiff (getPosASL _lead); _away set [2, 0]; _away = vectorNormalized _away;
            [(getPosASL _lead) vectorAdd (_away vectorMultiply (_o getVariable ["acme_carry_span", 3])), 0] call BWK_to;
            player setDir (player getDir _lead); sleep 0.8;
            [player, "carryRear", _o] call acme_sked_fnc_request;
        };
        case "side": {[_o, 1] call BWK_sideAt; sleep 0.8; [player, "takeSideR", _o] call acme_sked_fnc_request};
    };
    sleep 2;
    (format ["second %1 bearing %2 lifted %3", _role, typeOf (player getVariable ["acme_sked_bearing", objNull]), _o getVariable ["acme_sked_lifted", false]]) call BWK_log;
};
