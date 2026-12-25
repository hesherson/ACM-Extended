// The medic who bags. Stages: cart (wheeled carrier), room (compressions beside him once it is parked), late (bagging begun on a litter that already moves), drag (one man
// with a Talon), pair (two men with a Talon), side (SKED lifted by its sides).
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join actor" call BWK_log;
disableUserInput true; player allowDamage false;
player setPosATL [3996, 3996, 0];
player addBackpack "B_Carryall_khk";
player addItemToBackpack "ACME_PocketBVM";
private _t = time;
waitUntil {sleep 0.5; (!isNil "BWK_pats" && {!isNil "BWK_helperIn"} && {!isNil "BWK_watchIn"}) || {time - _t > 700}};
sleep 11;
"start" call BWK_log;
BWK_pats params ["_pa", "_pb", "_pc"];
BWK_on = {params ["_p", "_o"]; [player, _o, _p] call acme_sked_fnc_strapNearest;
    BWK_p = _p; [{private _l = BWK_p call BWK_litter; !isNull _l && {!("Open" in typeOf _l)}}, 25] call BWK_wait; sleep 4; _p call BWK_litter};
private _lit = [];
{
    _x params ["_p", "_cls"];
    private _o = [_cls, (getPosATL _p) vectorAdd [0, 1.4, -((getPosATL _p) select 2)], 0] call BWK_mk; sleep 1.5;
    _p call BWK_atSide; sleep 0.5;
    _lit pushBack ([_p, _o] call BWK_on);
} forEach [[_pa, "ACME_Talon_Open"], [_pb, "ACME_Talon_Open"], [_pc, "ACME_SKED_Open"]];
(format ["litters %1", _lit apply {typeOf _x}]) call BWK_log;
private _cart = ["ACME_WheeledLitterCarrier", (getPosATL (_lit select 0)) vectorAdd [2.4, 0, -((getPosATL (_lit select 0)) select 2)], getDir (_lit select 0)] call BWK_mk;
sleep 2;
[(getPosASL (_lit select 0)) vectorAdd [0.9, -1.4, 0], 45] call BWK_to; sleep 0.5;
[player, "cartMount", _cart] call acme_sked_fnc_request;
BWK_c = _cart; [{typeOf ([BWK_pats select 0 call BWK_litter] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"}, 15] call BWK_wait; sleep 4;

BWK_active = {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]};
BWK_breaths = {missionNamespace getVariable ["ACM_breathing_BVM_BreathCount", 0]};
BWK_mark = {player getVariable ["ACME_bvmWalkMark", ""]};
BWK_startBag = {
    params ["_p"];
    ACME_bvmWalkWhy = [];
    BWK_pair = [player, _p]; publicVariable "BWK_pair";
    [player, _p, false, false] call ACM_breathing_fnc_useBVM;
    private _ok = [{[player, (BWK_pair select 1), "ready"] call ACME_fnc_bvmPose}, 15] call BWK_wait;
    sleep 1; _ok
};
BWK_shotN = 0; BWK_orderN = 0; BWK_secondN = 0;
BWK_shoot = {BWK_shotN = BWK_shotN + 1; BWK_shot = [BWK_shotN] + _this; publicVariable "BWK_shot"};
// give the order, keep bagging a breath every 5 s, take the stills [seconds, name, offset], until it is done
BWK_run = {
    params ["_role", "_o", "_plan", ["_shots", []], ["_extra", {}]];
    BWK_orderN = BWK_orderN + 1;
    BWK_order = [BWK_orderN, _role, _o, _plan]; publicVariable "BWK_order";
    private _t = time; private _next = 0; private _b0 = call BWK_breaths; private _marks = []; private _lost = -1; private _fps = [];
    private _k = 0; private _seen = 0;
    while {((missionNamespace getVariable ["BWK_done", 0]) != BWK_orderN) && {time - _t < 90}} do {
        if (time > _next) then {missionNamespace setVariable ["ACM_breathing_BVM_BreathRequest", true]; _next = time + 5};
        if (_k < count _shots && {time - _t > ((_shots select _k) select 0)}) then {[(_shots select _k) select 1, (_shots select _k) select 2] call BWK_shoot; _k = _k + 1};
        private _m = call BWK_mark;
        if (_m != (_marks param [count _marks - 1, "?"])) then {_marks pushBack _m; (format ["mark '%1' at %2", _m, (time - _t) toFixed 1]) call BWK_log};
        if (_lost < 0 && {!(call BWK_active)} && {_seen > 0}) then {_lost = time - _t; (format ["bagging ended at %1: %2", _lost toFixed 1, missionNamespace getVariable ["ACME_bvmWalkWhy", []]]) call BWK_log};
        if (call BWK_active) then {_seen = 1};
        call _extra;
        sleep 0.05;
    };
    [time - _t, (call BWK_breaths) - _b0, _marks, _lost]
};
BWK_stop = {
    missionNamespace setVariable ["ACM_core_ContinuousAction_Active", false];
    sleep 3;
    private _a = toLowerANSI animationState player;
    [_a, isNull attachedTo player && {(call BWK_mark) == ""} && {!("acme_bvm" in _a)} && {(player getVariable ["ACME_bvmPose", []]) isEqualTo []}]
};
private _right = [2.3, 1.5, 0.8]; private _front = [1.0, 3.0, 0.6]; private _leftS = [-2.3, 1.2, 0.8]; private _back = [1.8, -2.2, 0.9];

// ======== a public variable with colons in its name reaches a client (the item numbers, fn_inventoryLedgerBroker.sqf) ========
["{missionNamespace setVariable [_x, 7, true]} forEach ['ACME_inventoryId_syringe:ACME_SYR_3_12_1', 'ACME_inventoryId_cooler:cooler:box:2:345:77', 'BWK_plainName']; 1"] call BWK_srv;
[{!isNil "BWK_plainName"}, 10] call BWK_wait; sleep 1;
private _names = ["ACME_inventoryId_syringe:ACME_SYR_3_12_1", "ACME_inventoryId_cooler:cooler:box:2:345:77", "BWK_plainName"] apply {missionNamespace getVariable [_x, -1]};
["names with colons arrive", _names isEqualTo [7, 7, 7], str _names] call BWK_case;

// ======== cart ========
_pa call BWK_atHead; sleep 1;
"cartStill" call BWK_say;
private _in = [_pa] call BWK_startBag;
["still", _right] call BWK_shoot; sleep 2;
"cart" call BWK_say;
([  "cart", _cart, [["take"], ["stand", 1.5], ["go", "WalkF", 8], ["turn", 90, 3], ["go", "WalkF", 5], ["stand", 3], ["go", "WalkB", 5], ["stand", 2], ["go", "SlowF", 7], ["turn", -120, 4], ["stand", 1.5], ["drop"], ["stand", 4]],
    [[8, "walk_right", _right], [10, "walk_front", _front], [12, "walk_left", _leftS], [14.5, "turn", _back], [23, "stands", _right], [27, "backwards", _right], [33, "jog_right", _right], [35, "jog_left", _leftS], [45, "parked", _right]]] call BWK_run)
    params ["_s", "_b", "_marks", "_lost"];
["cart: goes along and goes on bagging", _in && {_lost < 0} && {"held" in _marks} && {call BWK_active}, format ["began %1, %2 s, marks %3, ended at %4, why %5", _in, _s toFixed 0, _marks, _lost, missionNamespace getVariable ["ACME_bvmWalkWhy", []]]] call BWK_case;
["cart: breaths on the way", _b >= floor (_s / 7), format ["%1 breaths in %2 s", _b, _s toFixed 0]] call BWK_case;
["cart: stays beside the parked carrier", (call BWK_mark) == "parked" && {call BWK_active}, format ["mark '%1', anim %2", call BWK_mark, animationState player]] call BWK_case;
// somebody begins compressions from his side of the parked carrier: he makes room, behind the head
"room" call BWK_say;
BWK_gap = 9; BWK_gapT = time;
(["cart", _cart, [["cpr"], ["stand", 9], ["cprStop"], ["stand", 3]], [[1.5, "room_before", _right], [8, "room_right", _right], [9, "room_left", _leftS]], {
    if (time - BWK_gapT > 6 && {time - BWK_gapT < 10}) then {BWK_gap = BWK_gap min (player distance2D BWK_helperIn)};
}] call BWK_run) params ["_s", "_b", "_marks", "_lost"];
["room: makes room for compressions and goes on bagging", _lost < 0 && {call BWK_active} && {BWK_gap > 0.75}, format ["nearest %1 m, marks %2, ended at %3, anim %4, why %5", BWK_gap toFixed 2, _marks, _lost, animationState player, missionNamespace getVariable ["ACME_bvmWalkWhy", []]]] call BWK_case;
"cartAgain" call BWK_say;
(["cart", _cart, [["take"], ["stand", 1], ["go", "WalkF", 6]], [[7, "again", _front]], {
    // what one frame of it costs
    if (isNil "BWK_cost" && {!isNil {player getVariable "ACME_bvmWalk"}} && {(call BWK_mark) == "held"}) then {
        BWK_cost = diag_codePerformance [{[player, BWK_pair select 1, "frame", player getVariable "ACME_bvmWalk"] call ACME_fnc_bvmWalk}, 0, 200];
        (format ["COST|%1 ms a frame (%2 runs)", BWK_cost select 0, BWK_cost select 1]) call BWK_log;
    };
}] call BWK_run) params ["_s", "_b", "_marks", "_lost"];
["cart: taken up again", _lost < 0 && {(call BWK_mark) == "held"}, format ["marks %1, ended at %2", _marks, _lost]] call BWK_case;
"cartStop" call BWK_say;
(call BWK_stop) params ["_a", "_free"];
["cart: stops while it is held, and is free", _free, format ["anim %1, attached %2, stance %3", _a, attachedTo player, stance player]] call BWK_case;

// ======== late: begun on a litter that already moves ========
"late" call BWK_say;
BWK_lateAt = time + 4; BWK_began = false;
(["cart", _cart, [["go", "WalkF", 5], ["turn", 60, 3], ["go", "WalkF", 10], ["drop"], ["stand", 1]], [[12, "late", _right]], {
    if (!BWK_began && {time > BWK_lateAt}) then {
        BWK_began = true; (BWK_pats select 0) call BWK_atHead;
        [player, BWK_pats select 0, false, false] call ACM_breathing_fnc_useBVM;
    };
}] call BWK_run) params ["_s", "_b", "_marks", "_lost"];
["late: begins beside a litter on its way", "held" in _marks && {_lost < 0} && {call BWK_active}, format ["marks %1, ended at %2, %3 breaths, anim %4, why %5", _marks, _lost, _b, animationState player, missionNamespace getVariable ["ACME_bvmWalkWhy", []]]] call BWK_case;
call BWK_stop;

// ======== drag: one man takes the head end of a Talon ========
private _o = _lit select 1;
_pb call BWK_atHead; sleep 1;
"dragStill" call BWK_say;
_in = [_pb] call BWK_startBag;
"drag" call BWK_say;
(["drag", _o, [["take"], ["go", "WalkF", 8], ["turn", 90, 4], ["go", "WalkF", 4], ["drop"], ["stand", 3], ["aside"], ["stand", 5]], [[8, "drag_right", _right], [10, "drag_left", _leftS], [12, "drag_front", _front], [25, "drag_down", _right]]] call BWK_run)
    params ["_s", "_b", "_marks", "_lost"];
["drag: goes along and goes on bagging", _in && {_lost < 0} && {"held" in _marks}, format ["marks %1, ended at %2, %3 breaths in %4 s, why %5", _marks, _lost, _b, _s toFixed 0, missionNamespace getVariable ["ACME_bvmWalkWhy", []]]] call BWK_case;
["drag: kneels at the head once it is down", call BWK_active && {(call BWK_mark) == ""} && {"acme_bvm" in toLowerANSI animationState player}, format ["active %1, mark '%2', anim %3", call BWK_active, call BWK_mark, animationState player]] call BWK_case;
["kneels_after", _right] call BWK_shoot; sleep 1.5;
// ======== pair: a second bearer at the foot ========
if !(call BWK_active) then {(BWK_pair select 1) call BWK_atHead; sleep 1; [BWK_pair select 1] call BWK_startBag;};
"pair" call BWK_say;
(["drag", _o, [["take"], ["stand", 6], ["go", "WalkF", 8], ["turn", -90, 4], ["go", "WalkF", 4], ["stand", 2]], [[14, "pair_right", _right], [16, "pair_left", _leftS], [18, "pair_front", _front]], {
    if (BWK_secondN == 0 && {!isNull ((BWK_pair select 1 call BWK_litter) getVariable ["acme_drag_by", objNull])}) then {BWK_secondN = 1; BWK_second = [1, "rear", BWK_pair select 1 call BWK_litter]; publicVariable "BWK_second"};
}] call BWK_run) params ["_s", "_b", "_marks", "_lost"];
["pair: goes along and goes on bagging", _lost < 0 && {"held" in _marks} && {call BWK_active}, format ["marks %1, ended at %2, %3 breaths in %4 s, rear %5, why %6", _marks, _lost, _b, _s toFixed 0, _o getVariable ["acme_carry_rear", objNull], missionNamespace getVariable ["ACME_bvmWalkWhy", []]]] call BWK_case;
call BWK_stop;
["drag", _o, [["drop"], ["stand", 2]]] call BWK_run;

// ======== side: a SKED lifted by its sides ========
_o = _lit select 2;
_pc call BWK_atHead; sleep 1;
"sideStill" call BWK_say;
_in = [_pc] call BWK_startBag;
"side" call BWK_say;
(["side", _o, [["take"], ["stand", 6], ["go", "WalkF", 8], ["turn", 60, 4], ["go", "WalkF", 4], ["stand", 2], ["drop"], ["stand", 6]], [[14, "side_right", _right], [16, "side_left", _leftS], [18, "side_front", _front], [38, "side_down", _right]], {
    if (BWK_secondN == 1 && {({!isNull _x} count ((BWK_pair select 1 call BWK_litter) getVariable ["acme_sked_bearers", []])) == 1}) then {BWK_secondN = 2; BWK_second = [2, "side", BWK_pair select 1 call BWK_litter]; publicVariable "BWK_second"};
}] call BWK_run) params ["_s", "_b", "_marks", "_lost"];
["side: goes along and goes on bagging", _in && {_lost < 0} && {"held" in _marks}, format ["marks %1, ended at %2, %3 breaths in %4 s, why %5", _marks, _lost, _b, _s toFixed 0, missionNamespace getVariable ["ACME_bvmWalkWhy", []]]] call BWK_case;
["side: kneels at the head once it is down", call BWK_active && {(call BWK_mark) == ""} && {"acme_bvm" in toLowerANSI animationState player}, format ["active %1, mark '%2', anim %3", call BWK_active, call BWK_mark, animationState player]] call BWK_case;
(call BWK_stop) params ["_a", "_free"];
["end: free again", _free, format ["anim %1", _a]] call BWK_case;
"" call BWK_say;
"DONE" call BWK_log;
