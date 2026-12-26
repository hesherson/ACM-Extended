// The interruptions. MISI: name -> code that does it to this player (or asks the server) and gives back [done, what happened].
// Every code gets the cell's hash map. MIS_mustEnd: after these the hold has to be over by itself.
MISI = createHashMap;
MIS_mustEnd = ["car", "hel", "boa", "tur", "pul", "unc", "die", "lad", "cuf", "wat"];

// a vehicle beside him, its left side toward him; the game's own get-in action; by script only if that did nothing
MIS_getIn = {
    params ["_c", "_cls", "_act", "_script"];
    private _dir = getDir player;
    private _at = player getPos [3.6, _dir + 90];
    private _v = ["MISS_make", [_cls, [_at select 0, _at select 1, 0], _dir], 8] call MIS_srv;
    if (!(_v isEqualType objNull) || {isNull _v}) exitWith {[false, "no vehicle"]};
    _c set ["veh", _v];
    sleep 1;
    player action [_act, _v];
    private _in = [{!isNull objectParent player}, 5] call MIS_wait;
    private _how = "by the get-in action";
    if (!_in) then {
        [_v] call _script;
        _in = [{!isNull objectParent player}, 4] call MIS_wait;
        _how = "by script (the get-in action did nothing within 5 s)";
    };
    if (_in) then {sleep 1.5};
    [_in, format ["in %1 as %2 %3", _cls, (assignedVehicleRole player) param [0, "?"], _how]]
};
MISI set ["car", {params ["_c"]; [_c, "C_Offroad_01_F", "GetInDriver", {player moveInDriver (_this select 0)}] call MIS_getIn}];
MISI set ["hel", {params ["_c"]; [_c, "B_Heli_Light_01_F", "GetInCargo", {player moveInCargo (_this select 0)}] call MIS_getIn}];
MISI set ["boa", {params ["_c"]; [_c, "B_Boat_Transport_01_F", "GetInDriver", {player moveInDriver (_this select 0)}] call MIS_getIn}];
MISI set ["tur", {params ["_c"]; [_c, "B_G_Offroad_01_armed_F", "GetInGunner", {player moveInGunner (_this select 0)}] call MIS_getIn}];
MISI set ["pul", {
    params ["_c"];
    private _at = player getPos [4, (getDir player) + 90];
    private _v = ["MISS_make", ["C_Offroad_01_F", [_at select 0, _at select 1, 0], getDir player], 8] call MIS_srv;
    if (!(_v isEqualType objNull) || {isNull _v}) exitWith {[false, "no vehicle"]};
    _c set ["veh", _v];
    sleep 0.5;
    player moveInCargo _v;
    private _in = [{!isNull objectParent player}, 4] call MIS_wait;
    if (_in) then {sleep 1.5};
    [_in, "moveInCargo without any animation"]
}];
MISI set ["unc", {
    params ["_c"];
    // what happens to him, every change of it, for 9 s
    [_c getOrDefault ["id", "?"]] spawn {
        params ["_id"]; private _t0 = diag_tickTime; private _last = "";
        while {diag_tickTime - _t0 < 9} do {
            private _s = format ["unconscious %1, state %2, window %3 (%4), %5, %6", player getVariable ["ACE_isUnconscious", false],
                if (isNil "ace_medical_STATE_MACHINE") then {"?"} else {[player, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState},
                dialog, allDisplays apply {ctrlIDD _x}, lifeState player, animationState player];
            if (_s != _last) then {diag_log text format ["MIS|TRACE|%1|+%2 s: %3", _id, (diag_tickTime - _t0) toFixed 2, _s]; _last = _s};
            sleep 0.02;
        };
    };
    // (all in one frame, as damage and vital signs do it: from a script that may be paused, ACE's own loop that closes
    // his windows runs over several frames)
    isNil {[player, true, 5, true] call ace_medical_fnc_setUnconscious};
    private _d = [{player getVariable ["ACE_isUnconscious", false]}, 5] call MIS_wait;
    if (_d) then {sleep 3};
    [_d, if (_d) then {"knocked out"} else {format ["knocked out: ACE's state machine has him in '%1', life state %2", if (isNil "ace_medical_STATE_MACHINE") then {"?"} else {[player, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState}, lifeState player]}]
}];
MISI set ["die", {
    params ["_c"];
    private _u = player;
    [_u, "MIS test"] call ace_medical_status_fnc_setDead;
    private _d = [{!alive (_this select 0)}, 6, [_u]] call MIS_wait;
    if (_d) then {sleep 1.5};
    [_d, "died"]
}];
MISI set ["wat", {
    params ["_c"];
    // the pond the server dug lies south of this spot: moved in 0.35 m at a time, as fast as a man runs
    private _t = time; private _to = (_c get "spot") select 1; _to = _to - 27;
    waitUntil {
        private _p = getPosASL player;
        private _n = [_p select 0, (_p select 1) - 0.35, 0];
        _n set [2, (getTerrainHeightASL _n) max -1.4];
        player setPosASL _n;
        sleep 0.1;
        ((getPosASL player) select 1) <= _to || {time - _t > 13}
    };
    sleep 3;
    private _p = getPosASL player;
    _c set ["wet", true];
    private _a = toLowerANSI animationState player;
    [surfaceIsWater _p && {getTerrainHeightASL _p < -2}, format ["in water, ground at %1 m, animation %2", (getTerrainHeightASL _p) toFixed 1, _a]]
}];
MISI set ["lad", {
    params ["_c"];
    private _at = player getPos [1.1, (getDir player) + 90];
    private _l = ["MISS_ladder", [_at, (getDir player) + 90], 10] call MIS_srv;
    if !(_l isEqualType []) exitWith {[false, "no ladder: " + str _l]};
    _l params ["_b", "_n"];
    _c set ["ladder", _b];
    sleep 0.8;
    player action ["ladderUp", _b, 0, 0];
    private _on = [{"ladder" in toLowerANSI animationState player}, 4] call MIS_wait;
    if (_on) then {sleep 1.5};
    [_on, format ["on the ladder of %1 (%2 ladder classes in the game), animation %3", typeOf _b, _n, animationState player]]
}];
MISI set ["fal", {
    private _p = getPosASL player;
    player setPosASL (_p vectorAdd [0, 0, 4.5]);
    [{(getPosATL player) select 2 < 0.3}, 5] call MIS_wait;
    sleep 2;
    [true, "thrown up 4.5 m and fell"]
}];
MISI set ["wep", {
    player selectWeapon (handgunWeapon player);
    private _g = [{currentWeapon player == handgunWeapon player}, 2.5] call MIS_wait;
    sleep 0.7;
    player selectWeapon (primaryWeapon player);
    [{currentWeapon player == primaryWeapon player}, 2.5] call MIS_wait;
    sleep 0.5;
    [true, ["the change to the pistol was refused", "pistol and back to the rifle"] select _g]
}];
MISI set ["inv", {
    player action ["Gear", objNull];
    private _o = [{!isNull findDisplay 602}, 3] call MIS_wait;
    sleep 1;
    if (_o) then {(findDisplay 602) closeDisplay 2; sleep 0.5};
    [_o, "opened and closed his inventory"]
}];
MISI set ["cuf", {
    // the event ACE sends to the arrested player once the cable tie is on (fnc_doApplyHandcuffs)
    ["ace_captives_setHandcuffed", [player, true, player], [player]] call CBA_fnc_targetEvent;
    private _d = [{player getVariable ["ace_captives_isHandcuffed", false]}, 4] call MIS_wait;
    if (_d) then {sleep 2.5};
    [_d, "handcuffed"]
}];
MISI set ["wal", {
    // away from the casualty, further than any reach
    params ["_c"];
    private _p = getPosATL player;
    for "_i" from 1 to 30 do {_p = _p getPos [0.4, 0]; player setPosATL [_p select 0, _p select 1, 0]; sleep 0.1};
    sleep 2;
    [true, "12 m away"]
}];
// ---- things that happen to the casualty or the litter: done on the server ----
{
    MISI set [_x, compile format ["params ['_c']; private _r = ['MISS_int', ['%1', _c get 'cas', _c get 'thing', _c get 'cart', _c get 'by', _c get 'spot'], 14] call MIS_srv; if (_r isEqualType []) then {if (count _r > 2) then {_c set ['veh', _r select 2]}; [_r select 0, _r select 1]} else {[false, str _r]}", _x]];
} forEach ["pdi", "pwa", "pde", "plo", "lde", "ltd", "lve", "lin"];
MISI set ["rel", {sleep 1.5; [true, "nothing done to him"]}];
// for the pairs: what the other machine runs on its own player
MIS_intHere = {
    params ["_what", "_spot"];
    private _c = createHashMapFromArray [["spot", _spot], ["unit", player]];
    MIS_pairCtx = _c;
    [_c] call (MISI get _what)
};
MIS_normalHere = {
    params ["_spot"];
    [_spot] call MIS_normal;
    if (!isNil "MIS_pairCtx") then {
        {if (!isNull (MIS_pairCtx getOrDefault [_x, objNull])) then {["MISS_del", [MIS_pairCtx get _x], 5] call MIS_srv}} forEach ["veh", "ladder"];
        MIS_pairCtx = nil;
    };
    true
};
