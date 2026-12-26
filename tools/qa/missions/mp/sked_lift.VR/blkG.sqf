// ======== G: a player as the casualty: he gets up, he dies strapped in and respawns, he leaves the game ========
LFT_G0 = 0 call LFT_pat;
if (!LFT_hasHelper) exitWith {{[_x, "no helper"] call LFT_no} forEach ["a strapped player gets up by himself", "a player who dies strapped in and respawns is free", "a partner who leaves the game", "a strapped player who leaves the game"]};
LFT_G_h = {(missionNamespace getVariable ["LFT_in_helper", [objNull]]) select 0};
// knock the helper out, wait until he lies still, and strap him on
LFT_G_strap = {
    params ["_cls", "_at"];
    private _h = call LFT_G_h;
    ["helper", {params ["_a"]; [_a, 90] call LFT_put; [player, true, 1e6, true] call ace_medical_fnc_setUnconscious; true}, [_at]] call LFT_on;
    sleep 12;
    private _o = [_cls, _h] call LFT_beside; sleep 1.5;
    [_h, _o] call LFT_quick
};
["a strapped player", {
    private _h = call LFT_G_h;
    LFT_Go = ["ACME_SKED_Open", LFT_station vectorAdd [0, 14, 0]] call LFT_G_strap;
    ["a player is strapped in", !isNull LFT_Go && {(attachedTo _h) isEqualTo LFT_Go}, LFT_Go call LFT_name] call LFT_ok; sleep 1.5;
    ["player strapped in", LFT_Go, _h] call LFT_look;
    // his own menu while he is out cold, then awake
    ["helper", {[false] call LFT_wake}] call LFT_on;
    private _awake = [{!(_h getVariable ["ACE_isUnconscious", false])}, 8] call LFT_wait; sleep 3;
    if !(["the strapped player wakes up and stays strapped", _awake && {[_h, LFT_Go] call LFT_strapped} && {(attachedTo _h) isEqualTo LFT_Go}, format ["awake %1, on '%2'", _awake, typeOf attachedTo _h]] call LFT_ok) exitWith {};
    ["awake and strapped", LFT_Go, _h] call LFT_snap;
    private _r = ["helper", {
        private _has = [player, "ACM_Action_GetUp", true] call LFT_has;
        private _own = getText (configFile >> "CfgVehicles" >> "CAManBase" >> "ACE_SelfActions" >> "ACM_Equipment" >> "ACME_Cat_General" >> "ACM_Action_GetUp" >> "statement");
        private _did = [player, "ACM_Action_GetUp", true] call LFT_act;
        [_has, _did, _own]
    }] call LFT_on;
    ["the strapped player's Get Up entry", str _r] call LFT_info;
    ["a strapped player gets up by himself", (_r param [1, false]) isEqualTo true && {[{isNull ([_h] call LFT_litter) && {isNull attachedTo _h}}, 8] call LFT_wait}, format ["offered %1, still on %2, attached to '%3'", _r param [0, ""], ([_h] call LFT_litter) call LFT_name, typeOf attachedTo _h]] call LFT_ok; sleep 3;
    if (!isNull ([_h] call LFT_litter)) then {
        [LFT_Go, 0.9, 0] call LFT_at; sleep 0.4; [player, "unstrap", LFT_Go] call acme_sked_fnc_request; sleep 3;
        ["someone else can unstrap him", isNull ([_h] call LFT_litter) && {isNull attachedTo _h}, ""] call LFT_ok;
    };
    ["player free again", objNull, _h] call LFT_snap;
}, 75] call LFT_step;
["dies strapped in, respawns", {
    private _h = call LFT_G_h;
    LFT_newBody = nil;
    LFT_Go = ["ACME_SKED_Open", LFT_station vectorAdd [0, 24, 0]] call LFT_G_strap;
    ["strapped in for the respawn check", !isNull LFT_Go, LFT_Go call LFT_name] call LFT_ok; sleep 1;
    ["helper", {player allowDamage true; player setDamage 1; true}, [], 6] call LFT_on;
    if !(["he respawns", [{!isNil "LFT_newBody"}, 20] call LFT_wait, ""] call LFT_ok) exitWith {};
    LFT_newBody params ["_new", "_old"]; sleep 4;
    LFT_in_helper = [_new, false, 0]; publicVariable "LFT_in_helper";
    private _vars = ["acme_sked_litter", "acme_sked_stowed", "acme_sked_bearing", "acme_drag_target", "acme_sked_placing", "ACM_core_Lying_State", "ACME_hpmk_state"];
    private _look = {params ["_u", "_v"]; _v apply {private _w = _u getVariable _x; if (isNil "_w") then {"nil"} else {if (_w isEqualType objNull) then {["-", typeOf _w] select !isNull _w} else {_w}}}};
    private _here = [_new, _vars] call _look;
    private _his = ["helper", {params ["_v"]; _v apply {private _w = player getVariable _x; if (isNil "_w") then {"nil"} else {if (_w isEqualType objNull) then {["-", typeOf _w] select !isNull _w} else {_w}}}}, [_vars]] call LFT_on;
    ["a player who dies strapped in and respawns is free", isNull (_new getVariable ["acme_sked_litter", objNull]) && {!(_new getVariable ["acme_sked_stowed", false])} && {isNull attachedTo _new} && {!((_new getVariable ["ACM_core_Lying_State", false]) isEqualTo true)},
        format ["%1: here %2, his machine %3", _vars, _here, _his]] call LFT_ok;
    ["his old body stays strapped in", !isNull _old && {!alive _old} && {(attachedTo _old) isEqualTo LFT_Go}, format ["body %1, on '%2'", _old call LFT_name, typeOf attachedTo _old]] call LFT_ok;
    ["the new body is not pulled away", [_new]] call LFT_calm;
    // knocked out later, he can be strapped in like anyone
    ["helper", {params ["_c"]; [player, true, 1e6, true] call ace_medical_fnc_setUnconscious; true}] call LFT_on; sleep 11;
    ["he can be strapped in again in his new body", [_new] call acme_sked_fnc_validCasualty, ""] call LFT_ok;
    ["helper", {[] call LFT_wake}] call LFT_on; sleep 2;
    // into a car and out again: no SKED may appear
    private _c = ["C_Offroad_01_F", (getPosATL _new) vectorAdd [5, 0, 0], 0] call LFT_mk; sleep 1;
    ["helper", {params ["_c"]; player moveInCargo _c; sleep 2.5; moveOut player; sleep 4; true}, [_c], 12] call LFT_on;
    ["he gets into a car and out as a free man", isNull ([_new] call LFT_litter) && {isNull attachedTo _new} && {!(_new getVariable ["acme_sked_stowed", false])}, format ["on %1, stowed %2, his old SKED exists %3", ([_new] call LFT_litter) call LFT_name, _new getVariable ["acme_sked_stowed", false], !isNull LFT_Go]] call LFT_ok;
    [_c] call LFT_del;
}, 85] call LFT_step;
// the helper leaves the game. The runner kills him at this line and starts him again (only with -Rejoin).
LFT_G_leave = {
    LFT_in_helper = nil; private _h = _this;
    diag_log text "MPS|JIPGO";
    private _gone = [{isNull _h || {!isPlayer _h}}, 25] call LFT_wait;
    LFT_machines = LFT_machines - ["helper"];
    _gone
};
LFT_G_return = {
    private _back = [{!isNil "LFT_in_helper"}, 2400] call LFT_wait;
    if (_back) then {LFT_machines pushBackUnique "helper"; sleep 3};
    _back
};
["the partner leaves the game", {
    private _o = ["ACME_SKED_Open", LFT_G0] call LFT_beside; sleep 1.5; LFT_Go0 = [LFT_G0, _o] call LFT_quick; sleep 1;
    [LFT_Go0, "side0", 0.5] call LFT_atNode; sleep 0.4; [LFT_Go0, "acme_sked_side0"] call LFT_act; sleep 0.8;
    ["helper", {params ["_o"]; [_o, "side1", 0.5] call LFT_atNode; sleep 0.4; [_o, "acme_sked_side1"] call LFT_act}, [LFT_Go0], 8] call LFT_on;
    ["lifted by two", [{LFT_Go0 getVariable ["acme_sked_lifted", false]}, 6] call LFT_wait, ""] call LFT_ok; sleep 1.5;
    LFT_G_can = (call LFT_G_h) call LFT_G_leave;
    if (!LFT_G_can) exitWith {
        {[_x, "nobody ended the helper: run this block with -Rejoin"] call LFT_no} forEach ["a partner who leaves the game", "joined again, same view", "a strapped player who leaves the game"];
        LFT_machines pushBackUnique "helper"; call LFT_rmb;
    };
    // (the one who is left stays at his side until his next right click, as after every set down)
    ["a partner who leaves the game: it is set down, only the other still holds it", [{!(LFT_Go0 getVariable ["acme_sked_lifted", false])}, 8] call LFT_wait && {sleep 2; ((LFT_Go0 getVariable ["acme_sked_bearers", []]) findIf {!isNull _x && {_x isNotEqualTo player}}) < 0} && {((getPosATL LFT_Go0) select 2) < 0.35} && {[LFT_G0, LFT_Go0] call LFT_strapped},
        format ["height %1, bearers %2", ((getPosATL LFT_Go0) select 2) toFixed 2, (LFT_Go0 getVariable ["acme_sked_bearers", []]) apply {!isNull _x}]] call LFT_ok;
    if (!([] call LFT_free)) then {call LFT_rmb};
    ["and he can let go", [{[] call LFT_free && {((LFT_Go0 getVariable ["acme_sked_bearers", []]) findIf {!isNull _x}) < 0}}, 4] call LFT_wait, format ["bearers %1", (LFT_Go0 getVariable ["acme_sked_bearers", []]) apply {!isNull _x}]] call LFT_ok;
    ["partner gone", LFT_Go0, LFT_G0] call LFT_snap;
    if !(["the helper is back", call LFT_G_return, ""] call LFT_ok) exitWith {};
    ["helper", {params ["_a"]; [_a vectorAdd [2, -3, 0], 0] call LFT_put; true}, [getPosATL LFT_G0]] call LFT_on; sleep 2;
    ["joined again, same view", LFT_Go0, LFT_G0] call LFT_snap;
}, 160] call LFT_step;
["a strapped player leaves the game", {
    if (isNil "LFT_G_can" || {!LFT_G_can} || {isNil "LFT_in_helper"}) exitWith {["a strapped player who leaves the game", "the helper is not here again"] call LFT_no};
    private _o = ["ACME_SKED_Open", LFT_station vectorAdd [0, 34, 0]] call LFT_G_strap;
    ["strapped in before he leaves", !isNull _o, _o call LFT_name] call LFT_ok;
    private _h = call LFT_G_h; private _at = getPosATL _o;
    _h call LFT_G_leave; sleep 5;
    private _near = nearestObjects [_at, ["ACME_SKED_Base"], 6];
    private _wrap = _near select {typeOf _x == "ACME_SKED_Wrapped"};
    // his body may stay as an AI (then it stays strapped) or be deleted (then an empty SKED must lie there, once)
    ["a strapped player who leaves the game: nothing half done is left", count _near == 1 && {if (isNull _h) then {_wrap isEqualTo [] && {isNull ((_near select 0) getVariable ["acme_sked_patient", objNull])}} else {[_h, _near select 0] call LFT_strapped}},
        format ["his body exists %1, alive %2, litters there %3", !isNull _h, alive _h, _near apply {[typeOf _x, (_x getVariable ["acme_sked_patient", objNull]) call LFT_name]}]] call LFT_ok;
    if (_near isNotEqualTo []) then {["after he left", _near select 0, objNull] call LFT_snap};
}, 65] call LFT_step;
