// ======== v1.4.1.2 smoke, block C (wheeled carrier) and F (load). Casualty 1 wrapped on a Talon docked on carrier 1
// (C1-C5); casualty 2 on a Talon docked on carrier 2 (parked, F); casualty 3 on a Talon the helper drags in F. ========
call compile preprocessFileLineNumbers "log.sqf";
call compile preprocessFileLineNumbers "lib.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join actor" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [3996, 3996, 0];
call compile preprocessFileLineNumbers "look.sqf";
MPX_actor = player; publicVariable "MPX_actor";
waitUntil {sleep 0.5; !isNil "MPX_pat3"};
private _t = time;
waitUntil {sleep 0.5; (!isNil "MPX_watchIn" && {!isNil "MPX_helperIn"}) || {time - _t > 700}};
(format ["players in: watch %1 helper %2", !isNil "MPX_watchIn", !isNil "MPX_helperIn"]) call MPS_log;
sleep 5;
"start" call MPS_log;
player addWeapon "ACME_TalonCarryBag";
player addBackpack "B_Carryall_khk";
{player addItemToBackpack _x} forEach ["ACME_PocketBVM"];
{player addItem _x} forEach ["ACME_HPMK", "ACME_HPMK", "ACME_HPMK"];
private _pat = MPX_pat; private _pat2 = MPX_pat2; private _pat3 = MPX_pat3;
private _side = [1.6, -1.2, 1.3];
MPS_litterOf = {params ["_p", "_d"]; _p getVariable ["acme_sked_litter", _d]};
MPS_load = {
    params ["_p", "_lit"];
    [_p] call MPS_side; sleep 0.5;
    [player, _lit, _p] call acme_sked_fnc_strapNearest;
    [{typeOf (_p getVariable ["acme_sked_litter", objNull]) == "ACME_Talon_Occupied"}, 25] call MPS_wait;
    sleep 4;
    [_p, objNull] call MPS_litterOf
};
MPS_dock = {
    params ["_p", "_occ", "_c"];
    [(getPosATL _occ) vectorAdd [0.9, -1.4, 0], 45] call MPS_place; sleep 0.5;
    MPS_dockC = _c;
    private _ok = [{[player, "cartMount", MPS_dockC] call acme_sked_fnc_carrierCan}, 30] call MPS_wait;
    [player, "cartMount", _c] call acme_sked_fnc_request;
    [{typeOf ([[_p, objNull] call MPS_litterOf] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"}, 15] call MPS_wait;
    sleep 4;
    [_ok, [_p, _occ] call MPS_litterOf]
};
MPS_behind = {
    params ["_c"];
    private _at = _c modelToWorldVisualWorld [0, -1.07, 0];
    private _back = getDir _c + 180;
    [_at vectorAdd [0.6 * sin _back, 0.6 * cos _back, 0], _back] call MPS_place;
};
// ---- setup: three Talons, two carriers ----
private _tl = [];
{
    private _p = _x;
    private _tt = ["ACME_Talon_Open", (getPosATL _p) vectorAdd [0, 1.4, -((getPosATL _p) select 2)], 0] call MPS_mk;
    sleep 2;
    _tl pushBack ([_p, _tt] call MPS_load);
} forEach [_pat, _pat2, _pat3];
(format ["setup Talons %1", _tl apply {typeOf _x}]) call MPS_log;
private _o1 = _tl select 0; private _o2 = _tl select 1; private _o3 = _tl select 2;
// casualty 1 wrapped
[_pat] call MPS_side; sleep 0.5;
[player, _pat] call ACME_fnc_hpmkPrep;
[{(MPX_pat getVariable ["ACME_hpmk_state", ""]) == "prepped"}, 12] call MPS_wait; sleep 1;
[player, _pat] call ACME_fnc_hpmkWrap;
private _w = [{(MPX_pat getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, 12] call MPS_wait;
sleep 3;
private _c1 = ["ACME_WheeledLitterCarrier", (getPosATL _o1) vectorAdd [2.4, 0, -((getPosATL _o1) select 2)], getDir _o1] call MPS_mk;
private _c2 = ["ACME_WheeledLitterCarrier", (getPosATL _o2) vectorAdd [2.4, 0, -((getPosATL _o2) select 2)], getDir _o2] call MPS_mk;
MPX_cart = _c1; publicVariable "MPX_cart";
sleep 3;
([_pat2, _o2, _c2] call MPS_dock) params ["_ok2", "_d2"];
_o2 = _d2;
(format ["setup casualty 2 docked %1 on %2", _ok2, typeOf ([_o2] call acme_sked_fnc_holder)]) call MPS_log;

// ======== C1: dock casualty 1's Talon (wrapped); what the menus offer ========
[_c1, [-4, -4, 2.4]] call MPS_camNear;
["C1dock", [_c1, _o1, _pat]] call MPS_set;
([_pat, _o1, _c1] call MPS_dock) params ["_ok1", "_d1"];
_o1 = _d1;
sleep 2;
["C1 dock", _ok1 && {([_o1] call acme_sked_fnc_holder) isEqualTo _c1} && {_w}, format ["can mount %1, Talon on %2, wrapped %3", _ok1, typeOf ([_o1] call acme_sked_fnc_holder), _w]] call MPS_case;
private _hg = _o1 modelToWorldVisual ([_o1, "headGrip"] call acme_sked_fnc_menuPos);
MPS_menuCheck = {
    params ["_tag"];
    private _m = [_o1] call MPS_menu;
    (format ["MENU|%1|%2", _tag, _m]) call MPS_log;
    private _grip = (_m select {"acme_talon_carrier/" in (_x select 0)}) apply {(_x select 0) select [((_x select 0) find "acme_talon_carrier/") + 19]};
    private _lift = _m select {"acme_talon_cartLift" in (_x select 0)};
    private _ends = _m select {(_x select 0) in ["/acme_talon_head", "/acme_talon_foot"]};
    [_grip, _lift, _ends, _m]
};
[_hg vectorAdd [0, 0, -(_hg select 2)], getDir player] call MPS_place;
[_o1] call MPS_head; sleep 1;
(["C1 parked"] call MPS_menuCheck) params ["_grip", "_lift", "_ends"];
["C1 handles parked", _grip isEqualTo ["acme_talon_cartPull"] && {_ends isEqualTo []}, format ["handle node offers %1, end nodes %2", _grip, _ends apply {_x select 1}]] call MPS_case;
// (inside the litter's own menu, which stands at its middle, and nowhere else)
["C1 release in middle", count _lift == 1 && {((_lift select 0) select 0) == "/ACE_MainActions/acme_talon_cartLift"}, format ["%1", _lift]] call MPS_case;
(format ["C1 carrier own menu %1", [_c1] call MPS_menu]) call MPS_log;
[_o1, _side, [0, 0, 0.2], "C1: wrapped casualty on the docked Talon", [_pat]] call MPS_lookAt;

// ======== C2: wheel 50 m with turns ========
[_c1] call MPS_behind; sleep 1;
["C2start", [_c1, _o1, _pat]] call MPS_set;
[player, "cartPull", _c1] call acme_sked_fnc_request;
private _pull = [{!isNil {player getVariable "acme_drag_state"}}, 6] call MPS_wait;
sleep 2;
(["C1 wheeling"] call MPS_menuCheck) params ["_gripW"];
["C1 handles wheeling", _pull && {_gripW isEqualTo []} && {(_c1 animationSourcePhase "released") > 0.99}, format ["handle node offers %1 while wheeling", _gripW]] call MPS_case;
[_c1, [-5, -6, 3]] call MPS_camNear;
acme_cart_debug = true; publicVariable "acme_cart_debug";
private _from = getPosATL _c1;
["C2", [["walk", 15], ["turn", 90, 40], ["walk", 12], ["turn", -90, 40], ["walk", 10], ["turn", 45, 40], ["walk", 10], ["hold", 1]], [_c1, _o1, _pat]] call MPS_walk;
["C2 wheel 50 m", _pull && {([_o1] call acme_sked_fnc_holder) isEqualTo _c1} && {(_c1 distance2D _from) > 15}, format ["pulling %1, Talon on %2, moved %3 m", _pull, typeOf ([_o1] call acme_sked_fnc_holder), (_c1 distance2D _from) toFixed 1]] call MPS_case;

// ======== C3: park (let go), stand, take up again, park ========
["C3park", [_c1, _o1, _pat]] call MPS_set;
[player, true] call acme_sked_fnc_dragStop;
sleep 4;
private _parked = isNil {player getVariable "acme_drag_state"} && {isNull (player getVariable ["acme_cartInHand", objNull])}
    && {[_o1] call acme_sked_fnc_carrierParked} && {(_c1 animationSourcePhase "released") < 0.01};
[_c1] call MPS_behind; sleep 1;
["C3takeup", [_c1, _o1, _pat]] call MPS_set;
[player, "cartPull", _c1] call acme_sked_fnc_request;
private _pull2 = [{!isNil {player getVariable "acme_drag_state"}}, 6] call MPS_wait;
sleep 1;
["C3", [["walk", 5], ["hold", 1]], [_c1, _o1, _pat]] call MPS_walk;
["C3park2", [_c1, _o1, _pat]] call MPS_set;
[player, true] call acme_sked_fnc_dragStop;
sleep 4;
["C3 park/take up", _parked && _pull2 && {([_o1] call acme_sked_fnc_holder) isEqualTo _c1}, format ["parked %1, taken up %2, Talon on %3", _parked, _pull2, typeOf ([_o1] call acme_sked_fnc_holder)]] call MPS_case;

// ======== C4: standing CPR and BVM at the carrier; moving the litter ends CPR, bagging goes along ========
MPS_atChest = {
    ([_pat] call MPS_axis) params ["_ax", "_hd", "_pv"];
    private _sd = [_ax select 1, -(_ax select 0), 0];
    [((_hd vectorAdd _pv) vectorMultiply 0.5) vectorAdd (_sd vectorMultiply 1.3), ((_sd select 0) atan2 (_sd select 1)) + 180] call MPS_place;
};
MPS_bvmN = 0; MPS_bvmIn = 0;
[_c1, [-3.2, -3.2, 1.8]] call MPS_camNear;
for "_k" from 1 to 5 do {
    [_pat] call MPS_head; sleep 1;
    [format ["C4bvm%1", _k], [_c1, _o1, _pat]] call MPS_set;
    [player, _pat, false, false] call ACM_breathing_fnc_useBVM;
    private _in = [{"acme_bvm" in (call MPS_anim) && {!("_in" in (call MPS_anim))}}, 15] call MPS_wait;
    MPS_bvmN = MPS_bvmN + 1; if (_in) then {MPS_bvmIn = MPS_bvmIn + 1};
    // bag 8 s, a breath every 4 s; count any return to the start-in pose (a restart)
    private _re = 0; private _last = call MPS_anim; private _t0 = time;
    while {time - _t0 < 8} do {
        if (time - _t0 > 4 && {time - _t0 < 4.2}) then {missionNamespace setVariable ["ACM_breathing_BVM_BreathRequest", true]};
        private _a = call MPS_anim;
        if (_a != _last) then {(format ["C4 BVM %1 anim %2", _k, _a]) call MPS_log; if ("_in" in _a && {"acme_bvm" in _a}) then {_re = _re + 1}; _last = _a};
        sleep 0.05;
    };
    (format ["C4 BVM %1 started %2 restarts %3 anim %4", _k, _in, _re, call MPS_anim]) call MPS_log;
    if (_re > 0) then {MPS_bvmIn = MPS_bvmIn - 100};
    missionNamespace setVariable ["ACM_core_ContinuousAction_Active", false];
    [{!("acme_bvm" in (call MPS_anim)) || {"_out" in (call MPS_anim)}}, 10] call MPS_wait;
    sleep 3;
};
["C4 BVM 5/5", MPS_bvmIn == 5, format ["started %1 of %2 (a restart takes 100)", MPS_bvmIn, MPS_bvmN]] call MPS_case;
// CPR, then the helper wheels the carrier
// (a wrapped casualty: the chest of the HPMK is opened first, CPR through the closed one is refused)
call MPS_atChest; sleep 1;
[player, _pat] call ACME_fnc_hpmkExposeChest;
[{(MPX_pat getVariable ["ACME_hpmk_state", ""]) == "exposed"}, 10] call MPS_wait; sleep 1;
["C4cpr", [_c1, _o1, _pat]] call MPS_set;
[player, _pat] call ACM_circulation_fnc_beginCPR;
private _cin = [{((call MPS_anim) select [0, 10]) == "acme_cpr_s"}, 15] call MPS_wait;
sleep 4;
["C4cprmove", [_c1, _o1, _pat]] call MPS_set;
["cart", _c1] call MPS_cmd;
private _coff = [{!((call MPS_anim) in ["acme_cpr_s", "acme_cpr_s_l", "acme_cpr_s_hold"])}, 15] call MPS_wait;
(format ["C4 CPR ended %1 anim %2 performing %3", _coff, call MPS_anim, player getVariable ["ACM_circulation_isPerformingCPR", false]]) call MPS_log;
["", objNull] call MPS_cmd; sleep 6;
["C4 CPR cancelled by moving", _cin && _coff && {!(player getVariable ["ACM_circulation_isPerformingCPR", false])}, format ["standing CPR %1, ended on move %2, anim %3", _cin, _coff, call MPS_anim]] call MPS_case;
// BVM, then the helper wheels the carrier
_o1 = [_pat, _o1] call MPS_litterOf;
[_pat] call MPS_head; sleep 1;
["C4bvmmove0", [_c1, _o1, _pat]] call MPS_set;
[player, _pat, false, false] call ACM_breathing_fnc_useBVM;
private _bin = [{"acme_bvm" in (call MPS_anim) && {!("_in" in (call MPS_anim))}}, 15] call MPS_wait;
sleep 4;
["C4bvmmove", [_c1, _o1, _pat]] call MPS_set;
["cart", _c1] call MPS_cmd;
// (B451: he walks along beside the head end and goes on bagging; bvm_walk.VR looks at that closely)
private _bwalk = [{"acme_bvm_walk" in (call MPS_anim)}, 15] call MPS_wait;
sleep 6;
private _bon = missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false];
["", objNull] call MPS_cmd; sleep 6;
["C4 BVM goes along when moved", _bin && _bwalk && _bon, format ["bagging %1, walks %2, still bagging %3, anim %4 active %5", _bin, _bwalk, _bon, call MPS_anim, missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]]] call MPS_case;
missionNamespace setVariable ["ACM_core_ContinuousAction_Active", false];
sleep 2;

// ======== C5: a player joins while the Talon is docked and the casualty wrapped ========
_o1 = [_pat, _o1] call MPS_litterOf;
[_c1, [-4, 4, 2.4]] call MPS_camNear;
private _was = MPX_helperIn;
["C5", [_c1, _o1, _pat]] call MPS_set;
"JIPGO" call MPS_log;
_t = time;
waitUntil {sleep 0.5; !(MPX_helperIn isEqualTo _was) || {time - _t > 2400}};   // (Steam may refuse him many times)
(format ["helper back: %1", !(MPX_helperIn isEqualTo _was)]) call MPS_log;
sleep 15;
[_o1, _side, [0, 0, 0.2], "C5: docked, wrapped, after a player joined", [_pat]] call MPS_lookAt;
sleep 5;

// ======== F: load, 5 min: actor wheels carrier 1 in loops, helper drags casualty 3's Talon in loops, carrier 2 parked ========
_o3 = [_pat3, _o3] call MPS_litterOf;
["drag", _o3] call MPS_cmd;
[_c1] call MPS_behind; sleep 1;
[player, "cartPull", _c1] call acme_sked_fnc_request;
sleep 3;
["F", [_c1, _o1, _pat, _o3, _pat3]] call MPS_set;
private _hd = getDir player; private _tF = time;
while {time - _tF < 300} do {
    private _t1 = time; private _nx = 0;
    while {time - _t1 < 5} do {if (time > _nx) then {player playActionNow "WalkF"; _nx = time + 0.4}; sleep 0.05};
    player playActionNow "Stop";
    private _from = _hd; _t1 = time; _nx = 0;
    while {time - _t1 < 4} do {_hd = _from + 180 * ((time - _t1) / 4); player setDir _hd; if (time > _nx) then {player playActionNow "WalkF"; _nx = time + 0.4}; sleep 0.02};
    _hd = _from + 180;
};
player playActionNow "Stop";
["Fend", [_c1, _o1, _pat]] call MPS_set;
[player, true] call acme_sked_fnc_dragStop;
["", objNull] call MPS_cmd;
sleep 6;
["F load 5 min", "INFO", format ["carrier 1 Talon on %1, casualty 3 on %2, casualty 2 on %3", typeOf ([_o1] call acme_sked_fnc_holder), typeOf attachedTo _pat3, typeOf attachedTo _pat2]] call MPS_case;
["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
