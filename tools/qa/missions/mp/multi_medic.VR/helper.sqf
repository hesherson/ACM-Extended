// The second player: second bearer (Talon foot end, SKED far side), wheels a carrier or drags a litter in loops (block F),
// and leaves / joins again when the actor logs JIPGO (run_mpv2 -Rejoin): the rejoined copy is the late joiner (C5).
call compile preprocessFileLineNumbers "log.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join helper" call MPS_log;
disableUserInput true;
player allowDamage false;
player addWeapon "ACME_TalonCarryBag";
player setPosATL [4024, 3988, 0]; player setDir 300;
call compile preprocessFileLineNumbers "look.sqf";
call compile preprocessFileLineNumbers "lib.sqf";
MPX_helperIn = [player, diag_tickTime]; publicVariable "MPX_helperIn";
if (isNil "MPH_cmd") then {MPH_cmd = ["", objNull]};
MPH_state = {
    params ["_tag", "_o"];
    (format ["HST|%1|%2|att %3|anim %4|bearing %5|rear %6|atl %7|dist %8|lifted %9", diag_tickTime toFixed 3, _tag, typeOf attachedTo player,
        toLowerANSI animationState player, typeOf (player getVariable ["acme_sked_bearing", objNull]), typeOf (_o getVariable ["acme_carry_rear", objNull]),
        ((getPosATLVisual player) select 2) toFixed 3, (player distance _o) toFixed 2, _o getVariable ["acme_sked_lifted", false]]) call MPS_log;
};
MPH_walkTo = {
    params ["_dir", "_go"];
    player setDir _dir;
    if (_go) then {if (time > (missionNamespace getVariable ["MPH_act", 0])) then {player playActionNow "WalkF"; MPH_act = time + 0.4}} else {
        if ((missionNamespace getVariable ["MPH_act", 0]) > 0) then {player playActionNow "Stop"; MPH_act = 0}};
};
// a treatment as the medical menu runs it, then its progress bar to the end
MPH_treat = {
    params ["_p", "_part", "_cls"];
    private _ok = [player, _p, _part, _cls] call ace_medical_treatment_fnc_treatment;
    private _t = time; sleep 0.3;
    waitUntil {sleep 0.1; isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull]) || {time - _t > 25}};
    (format ["HTREAT|%1|%2|started %3|took %4 s|anim %5", _cls, _part, _ok, (time - _t) toFixed 1, toLowerANSI animationState player]) call MPS_log;
    _ok
};
MPH_rmbDo = {
    params ["_tag"];
    if (missionNamespace getVariable ["MPH_rmb", false]) then {
        MPH_rmb = false;
        (format ["helper rmb %1: handler %2 took %3", _tag, !isNil "acme_sked_cancelClick",
            if (isNil "acme_sked_cancelClick") then {"none"} else {[findDisplay 46, 1] call acme_sked_cancelClick}]) call MPS_log;
    };
};
// a loop back and forth: walk 3 s, turn round in 2 s (drag or wheel)
MPH_loop = {
    params ["_c"];
    private _hd = getDir player;
    while {(MPH_cmd select 0) == _c} do {
        private _t = time; while {time - _t < 4 && {(MPH_cmd select 0) == _c}} do {[_hd, true] call MPH_walkTo; sleep 0.05};
        [_hd, false] call MPH_walkTo;
        private _from = _hd; _t = time;
        while {time - _t < 3 && {(MPH_cmd select 0) == _c}} do {_hd = _from + 180 * ((time - _t) / 3); player setDir _hd; [_hd, true] call MPH_walkTo; sleep 0.02};
        _hd = _from + 180;
    };
    [getDir player, false] call MPH_walkTo;
};
while {true} do {
    waitUntil {sleep 0.1; (MPH_cmd select 0) != ""};
    (+MPH_cmd) params ["_c", "_o", ["_code", ""]];
    (format ["helper cmd %1 %2", _c, typeOf _o]) call MPS_log;
    switch (_c) do {
        case "rear": {
            waitUntil {sleep 0.1; !isNull (_o getVariable ["acme_drag_by", objNull])};
            private _lead = _o getVariable ["acme_drag_by", objNull];
            private _span = _o getVariable ["acme_carry_span", 3];
            private _away = (getPosASL _o) vectorDiff (getPosASL _lead); _away set [2, 0]; _away = vectorNormalized _away;
            private _p = (getPosASL _lead) vectorAdd (_away vectorMultiply _span); _p set [2, getTerrainHeightASL _p];
            player setPosASL _p; player setDir (player getDir _lead);
            sleep 1;
            (format ["helper can rear %1 span %2", [player, _o] call acme_sked_fnc_carryCan, _span]) call MPS_log;
            [player, "carryRear", _o] call acme_sked_fnc_request;
            while {(MPH_cmd select 0) == "rear"} do {["rear", _o] call MPH_state; "rear" call MPH_rmbDo; sleep 0.25};
        };
        case "side": {
            private _hs = (getArray (configOf _o >> "acmeLitterHandles")) apply {_o selectionPosition [_x, "Memory"]};
            private _mid = ((_hs select 1) vectorAdd (_hs select 3)) vectorMultiply 0.5;
            private _out = [-1, 1] select ((_mid select 0) > 0);
            private _p = _o modelToWorldWorld [(_mid select 0) + 0.6 * _out, _mid select 1, 0]; _p set [2, getTerrainHeightASL _p];
            player setPosASL _p; player setDir getDir _o;
            sleep 1;
            (format ["helper can side %1", [player, _o, 1] call acme_sked_fnc_canSideLift]) call MPS_log;
            [player, "takeSideR", _o] call acme_sked_fnc_request;
            while {(MPH_cmd select 0) == "side"} do {["side", _o] call MPH_state; "side" call MPH_rmbDo; sleep 0.25};
        };
        case "run": {
            private _r = [_o] call compile _code;
            (format ["helper run done %1", if (isNil "_r") then {"-"} else {_r}]) call MPS_log;
        };
        case "cart": {
            private _at = _o modelToWorldVisualWorld [0, -1.07, 0];
            private _back = getDir _o + 180;
            private _p = _at vectorAdd [0.6 * sin _back + 0.15, 0.6 * cos _back, 0]; _p set [2, getTerrainHeightASL _p];
            player setPosASL _p; player setDir (_back + 12);
            sleep 1;
            [player, "cartPull", _o] call acme_sked_fnc_request;
            sleep 3;
            (format ["helper cart %1", !isNil {player getVariable "acme_drag_state"}]) call MPS_log;
            "cart" call MPH_loop;
            if !(isNil {player getVariable "acme_drag_state"}) then {[player, true] call acme_sked_fnc_dragStop};
        };
        case "drag": {
            private _hp = [_o, "head"] call acme_sked_fnc_menuPos;
            private _sg = [-1, 1] select ((_hp select 1) > 0);
            private _p = _o modelToWorldVisual [_hp select 0, (_hp select 1) + 0.6 * _sg, 0];
            [player, _p] call {params ["_u", "_q"]; _q set [2, 0]; _u setPosATL _q};
            player setDir (getDir _o + ([180, 0] select (_sg > 0)) + 180);
            sleep 1;
            (format ["helper can drag %1", [player, _o] call acme_sked_fnc_dragCan]) call MPS_log;
            [player, "talonPickup", _o] call acme_sked_fnc_request;
            sleep 3;
            (format ["helper drag %1", !isNil {player getVariable "acme_drag_state"}]) call MPS_log;
            player setDir (getDir player + 180);
            "drag" call MPH_loop;
            if !(isNil {player getVariable "acme_drag_state"}) then {[player, true] call acme_sked_fnc_dragStop};
        };
    };
    ["end", _o] call MPH_state;
    waitUntil {sleep 0.1; (MPH_cmd select 0) != _c};
};
