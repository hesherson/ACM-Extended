// The second player: pulls a wheeled carrier back and forth, or takes the foot end of the actor's Talon, as the actor asks (MPH_cmd).
call compile preprocessFileLineNumbers "log.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join helper" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [4024, 3988, 0]; player setDir 300;
if (isNil "MPH_cmd") then {MPH_cmd = ["", objNull]};
MPH_walkTo = {
    // face _dir and walk (true) or stand
    params ["_dir", "_go"];
    player setDir _dir;
    if (_go) then {if (time > (missionNamespace getVariable ["MPH_act", 0])) then {player playActionNow "WalkF"; MPH_act = time + 0.4}} else {
        if ((missionNamespace getVariable ["MPH_act", 0]) > 0) then {player playActionNow "Stop"; MPH_act = 0}};
};
while {true} do {
    waitUntil {sleep 0.1; (MPH_cmd select 0) != ""};
    (+MPH_cmd) params ["_c", "_o"];
    (format ["helper cmd %1", _c]) call MPS_log;
    switch (_c) do {
        case "cart": {
            private _at = _o modelToWorldVisualWorld [0, -1.07, 0];
            private _back = getDir _o + 180;
            private _p = _at vectorAdd [0.6 * sin _back + 0.15, 0.6 * cos _back, 0]; _p set [2, getTerrainHeightASL _p];
            player setPosASL _p; player setDir (_back + 12);
            sleep 1;
            [player, "cartPull", _o] call acme_sked_fnc_request;
            sleep 3;
            (format ["helper cart %1", !isNil {player getVariable "acme_drag_state"}]) call MPS_log;
            private _hd = getDir player;
            while {(MPH_cmd select 0) == "cart"} do {
                private _t = time; while {time - _t < 3 && {(MPH_cmd select 0) == "cart"}} do {[_hd, true] call MPH_walkTo; sleep 0.05};
                [_hd, false] call MPH_walkTo;
                private _from = _hd; _t = time;
                while {time - _t < 2 && {(MPH_cmd select 0) == "cart"}} do {_hd = _from + 180 * ((time - _t) / 2); player setDir _hd; sleep 0.02};
                _hd = _from + 180;
            };
            [getDir player, false] call MPH_walkTo;
            if !(isNil {player getVariable "acme_drag_state"}) then {[player, true] call acme_sked_fnc_dragStop};
        };
        case "side": {
            // the far (right) side of the actor's SKED: take it, then keep beside it while the actor leads
            private _hs = (getArray (configOf _o >> "acmeLitterHandles")) apply {_o selectionPosition [_x, "Memory"]};
            private _mid = ((_hs select 1) vectorAdd (_hs select 3)) vectorMultiply 0.5;
            private _out = [-1, 1] select ((_mid select 0) > 0);
            private _p = _o modelToWorldWorld [(_mid select 0) + 0.6 * _out, _mid select 1, 0]; _p set [2, getTerrainHeightASL _p];
            player setPosASL _p; player setDir getDir _o;
            sleep 1;
            (format ["helper can side %1", [player, _o, 1] call acme_sked_fnc_canSideLift]) call MPS_log;
            [player, "takeSideR", _o] call acme_sked_fnc_request;
            sleep 1.5;
            (format ["helper side %1 lifted %2", (player getVariable ["acme_sked_bearing", objNull]) isEqualTo _o, _o getVariable ["acme_sked_lifted", false]]) call MPS_log;
            while {(MPH_cmd select 0) == "side"} do {
                private _want = _o modelToWorldVisual [(_mid select 0) + 0.42 * _out, _mid select 1, 0];
                if (player distance2D _want > 0.35) then {[player getDir _want, true] call MPH_walkTo} else {[getDir _o, false] call MPH_walkTo};
                sleep 0.02;
            };
            [getDir player, false] call MPH_walkTo;
            (format ["helper side end bearing %1", !isNull (player getVariable ["acme_sked_bearing", objNull])]) call MPS_log;
            if (!isNull (player getVariable ["acme_sked_bearing", objNull])) then {[player] call acme_sked_fnc_letGo};
        };
        case "rear": {
            waitUntil {sleep 0.1; !isNull (_o getVariable ["acme_drag_by", objNull])};
            private _lead = _o getVariable ["acme_drag_by", objNull];
            private _span = _o getVariable ["acme_carry_span", 3];
            private _away = vectorNormalized (((getPosASL _o) vectorDiff (getPosASL _lead)) vectorMultiply 1);
            _away set [2, 0]; _away = vectorNormalized _away;
            private _p = (getPosASL _lead) vectorAdd (_away vectorMultiply _span); _p set [2, getTerrainHeightASL _p];
            player setPosASL _p; player setDir (player getDir _lead);
            sleep 1;
            (format ["helper can rear %1 span %2 dist %3", [player, _o] call acme_sked_fnc_carryCan, _span, player distance2D _lead]) call MPS_log;
            [player, "carryRear", _o] call acme_sked_fnc_request;
            sleep 1.5;
            (format ["helper rear %1", (player getVariable ["acme_carry_litter", objNull]) isEqualTo _o]) call MPS_log;
            while {(MPH_cmd select 0) == "rear"} do {
                [player getDir _lead, (player distance2D _lead) > _span + 0.05] call MPH_walkTo;
                sleep 0.02;
            };
            [getDir player, false] call MPH_walkTo;
            if !(isNull (player getVariable ["acme_carry_litter", objNull])) then {[player, "carryRearEnd"] call acme_sked_fnc_request};
        };
    };
    waitUntil {sleep 0.1; (MPH_cmd select 0) != _c};
};
