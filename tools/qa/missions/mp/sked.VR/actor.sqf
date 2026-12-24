// ======== v1.4.1.2 smoke, block A (SKED). Actor does everything, helper is the second bearer (A6), observer logs. ========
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
waitUntil {sleep 0.5; (!isNil "MPX_watchIn" && {!isNil "MPX_helperIn"}) || {time - _t > 180}};
(format ["players in: watch %1 helper %2", !isNil "MPX_watchIn", !isNil "MPX_helperIn"]) call MPS_log;
sleep 5;
"start" call MPS_log;
player addBackpack "B_Carryall_khk";
{player addItemToBackpack _x} forEach ["ACME_TempusPro_Item", "ACE_fieldDressing", "ACE_fieldDressing"];
private _pat = MPX_pat; private _pat2 = MPX_pat2; private _pat3 = MPX_pat3;
private _side = [2.2, -1.6, 1.6];
MPS_litterOf = {params ["_p", "_d"]; _p getVariable ["acme_sked_litter", _d]};
MPS_noSetDown = {
    private _self = [];
    private _walk = {params ["_n"]; {_self pushBack ((_x select 0) select 1); [_x select 1] call _walk} forEach _n};
    [ace_interact_menu_ActSelfNamespace getOrDefault [typeOf player, []]] call _walk;
    private _objs = ((nearestObjects [player, ["ACME_SKED_Open", "ACME_SKED_Wrapped", "ACME_Talon_Occupied"], 10]) apply {[_x] call MPS_menu}) apply {_x apply {_x select 1}};
    private _all = _self + (flatten _objs);
    (_all findIf {"set down here" in toLowerANSI _x}) < 0
};
MPS_freeHands = {
    isNil {player getVariable "acme_drag_state"} && {isNull (player getVariable ["acme_frontObject", objNull])}
        && {isNull (player getVariable ["acme_carry_litter", objNull])} && {isNull (player getVariable ["acme_sked_bearing", objNull])}
};
MPS_rmb = {if (isNil "acme_sked_cancelClick") then {"none"} else {[findDisplay 46, 1] call acme_sked_cancelClick}};

// ======== A1: SKED laid out from the inventory: one tow strap, one handle, on every machine ========
player addItem "ACME_SKED_Item";
[[3996, 3994, 0], 0] call MPS_place; sleep 1;
["A1", []] call MPS_set;
(format ["A1 can lay out %1", [player] call acme_sked_fnc_canLayOutItem]) call MPS_log;
[player] call acme_sked_fnc_layOutItem;
private _sk = objNull;
[{!isNull ((nearestObjects [player, ["ACME_SKED_Open"], 8]) param [0, objNull])}, 20] call MPS_wait;
sleep 8;
_sk = (nearestObjects [player, ["ACME_SKED_Open"], 8]) param [0, objNull];
[_sk, [-3, -3, 2]] call MPS_camNear; sleep 3;
MPS_towCheck = [1, _sk, "A1 laid out"]; publicVariable "MPS_towCheck";
sleep 3;
(format ["A1 laid %1 owner-local %2 tow_in_hand %3", typeOf _sk, local _sk, _sk animationPhase "tow_in_hand"]) call MPS_log;
["A1 lay out", "INFO", format ["%1 laid, tow_in_hand %2 (TOW lines per machine decide)", typeOf _sk, _sk animationPhase "tow_in_hand"]] call MPS_case;
[_sk, _side, [0, 0, 0.1], "A1: SKED laid out from the inventory", [_pat]] call MPS_lookAt;

// ======== A2: load casualty 1 and wrap (strap) him ========
// the SKED is moved next to casualty 1 by the server
["params ['_s','_p']; _s setDir 0; _s setPosATL ((getPosATL _p) vectorAdd [0, 2.4, -((getPosATL _p) select 2)]); true", [_sk, _pat]] call MPS_srv;
sleep 2;
[_pat] call MPS_side; sleep 0.5;
["A2", [_pat, _sk]] call MPS_set;
[player, _sk, _pat] call acme_sked_fnc_strapNearest;
private _on = [{typeOf (MPX_pat getVariable ["acme_sked_litter", objNull]) == "ACME_SKED_Wrapped"}, 25] call MPS_wait;
sleep 2;
private _s1 = [_pat, objNull] call MPS_litterOf;
["A2on", [_pat, _s1]] call MPS_set;
sleep 12;
["A2 load+wrap", _on && {(attachedTo _pat) isEqualTo _s1}, format ["on %1 attached %2 anim %3", typeOf _s1, typeOf attachedTo _pat, toLowerANSI animationState _pat]] call MPS_case;
MPS_towCheck = [2, _s1, "A2 wrapped"]; publicVariable "MPS_towCheck";
[_s1, _side, [0, 0, 0.1], "A2: loaded and wrapped", [_pat]] call MPS_lookAt;

// ======== A3: drag by the tow handle ========
// a fully strapped SKED: the tow handle first comes off the waist
if (_s1 getVariable ["acme_waistStowed", false]) then {[player, "releaseWaist", _s1] call acme_sked_fnc_request; sleep 2;};
private _rest = [_s1] call acme_sked_fnc_towRest;
private _m = [_s1] call MPS_menu;
(format ["A3 menu %1 rest %2", _m, _rest]) call MPS_log;
private _strapNode = _m select {(_x select 0) == "/acme_drag_strap"};
private _towMenu = _m select {"acme_sked_towHandle" in (_x select 0)};
private _above = false;
if (_strapNode isNotEqualTo []) then {
    private _q = ((_strapNode select 0) select 2) apply {parseNumber _x};
    _above = count _q == 3 && {((_q select 2) - (_rest select 2)) > 0.15} && {([_q select 0, _q select 1, 0] distance [_rest select 0, _rest select 1, 0]) < 0.05};
};
["A3 menu", _above && {count _towMenu == 1}, format ["node over the handle %1 (rest %2), 'Pick up tow handle' in the SKED menu %3", _strapNode, _rest apply {_x toFixed 2}, _towMenu apply {_x select 1}]] call MPS_case;
private _rw = _s1 modelToWorld _rest;
[[_rw select 0, (_rw select 1) - 0.8, 0], 0] call MPS_place; sleep 0.5;
["A3pick", [_s1, _pat]] call MPS_set;
[player, _s1] call acme_sked_fnc_dragStart;
private _dr = [{!isNil {player getVariable "acme_drag_state"}}, 10] call MPS_wait;
sleep 2;
[_s1, [-5, -6, 3]] call MPS_camNear;
private _y0 = getDir _s1;
["A3", [["turn", 180, 90], ["walk", 8], ["turn", 90, 40], ["walk", 6], ["hold", 1]], [_s1, _pat]] call MPS_walk;
private _y1 = getDir _s1;
private _dy = ((_y1 - _y0 + 540) mod 360) - 180;
["A3 tow drag", _dr && {(attachedTo _pat) isEqualTo _s1}, format ["dragging %1, SKED turned %2 deg (player turned 180 then +90), casualty on %3", _dr, _dy toFixed 0, typeOf attachedTo _pat]] call MPS_case;
// A5a: right click ends the tow drag
["A5tow", [_s1, _pat]] call MPS_set;
private _tk = call MPS_rmb;
sleep 3;
["A5 rmb tow", call MPS_freeHands && {call MPS_noSetDown}, format ["took %1, hands free %2, no 'Set down here' %3", _tk, call MPS_freeHands, call MPS_noSetDown]] call MPS_case;

// ======== A4b: drag into a vehicle: the SKED is dropped behind ========
private _veh = ["C_Offroad_01_F", (getPosATL _s1) vectorAdd [0, -6, -((getPosATL _s1) select 2)], 90] call MPS_mk;
sleep 2;
_rw = _s1 modelToWorld ([_s1] call acme_sked_fnc_towRest);
[[_rw select 0, (_rw select 1) - 0.8, 0], 0] call MPS_place; sleep 0.5;
[player, _s1] call acme_sked_fnc_dragStart;
_dr = [{!isNil {player getVariable "acme_drag_state"}}, 10] call MPS_wait;
sleep 2;
["A4veh", [_s1, _pat]] call MPS_set;
private _skAt = getPosATL _s1;
player moveInCargo _veh;
private _rel = [{isNil {player getVariable "acme_drag_state"}}, 6] call MPS_wait;
sleep 4;
["A4 vehicle drop", _dr && _rel && {isNull attachedTo _s1} && {((getPosATL _s1) select 2) < 0.3} && {(attachedTo _pat) isEqualTo _s1}, format ["dragging %1, in %2, drag ended %3, SKED on %4 ATL %5, moved %6 m, casualty on %7",
    _dr, typeOf objectParent player, _rel, typeOf attachedTo _s1, ((getPosATL _s1) select 2) toFixed 2, (_skAt distance2D (getPosATL _s1)) toFixed 2, typeOf attachedTo _pat]] call MPS_case;
moveOut player; unassignVehicle player; sleep 2;
["deleteVehicle (_this select 0)", [_veh]] call MPS_srv;
// A4a: drag over a 1 m wall needs Enhanced Movement (not loaded in this run): see the hoist run

// ======== A5b: right click ends a handle carry (foot end); A5c: Lift in Front ========
[_s1] call MPS_side; sleep 0.5;
["A5handle", [_s1, _pat]] call MPS_set;
(format ["A5 can take handle %1", [player, _s1] call acme_sked_fnc_canTakeHandle]) call MPS_log;
[player, _s1] call acme_sked_fnc_takeHandle;
private _hh = [{!(call MPS_freeHands)}, 8] call MPS_wait;
sleep 2;
_tk = call MPS_rmb;
sleep 3;
["A5 rmb handle", _hh && {call MPS_freeHands} && {call MPS_noSetDown} && {(attachedTo _pat) isEqualTo _s1}, format ["took handle %1, rmb %2, hands free %3, no 'Set down here' %4", _hh, _tk, call MPS_freeHands, call MPS_noSetDown]] call MPS_case;
MPS_frontSpot = {
    params ["_l"];
    private _hs = (getArray (configOf _l >> "acmeLitterHandles")) apply {_l modelToWorldWorld (_l selectionPosition [_x, "Memory"])};
    private _a = ((_hs select 0) vectorAdd (_hs select 1)) vectorMultiply 0.5;
    private _b = ((_hs select 2) vectorAdd (_hs select 3)) vectorMultiply 0.5;
    private _out = _a vectorDiff _b; _out set [2, 0]; _out = vectorNormalized _out;
    [_a vectorAdd (_out vectorMultiply 0.6), ((_out select 0) atan2 (_out select 1)) + 180] call MPS_place;
};
[_s1] call MPS_frontSpot; sleep 1;
["A5front", [_s1, _pat]] call MPS_set;
[player, "frontLift", _s1] call acme_sked_fnc_request;
private _fl = [{!isNull (player getVariable ["acme_frontObject", objNull])}, 10] call MPS_wait;
sleep 3;
_tk = call MPS_rmb;
[{isNull (player getVariable ["acme_frontObject", objNull])}, 10] call MPS_wait;
sleep 3;
["A5 rmb Lift in Front", _fl && {call MPS_freeHands} && {call MPS_noSetDown} && {((getPosATL _s1) select 2) < 0.3}, format ["lifted %1, rmb %2, hands free %3, no 'Set down here' %4, SKED ATL %5", _fl, _tk, call MPS_freeHands, call MPS_noSetDown, ((getPosATL _s1) select 2) toFixed 2]] call MPS_case;

// ======== A6: two players lift the SKED by its sides, 20 m with turns, either right click sets both down ========
_s1 = [_pat, _s1] call MPS_litterOf;
MPS_gst = {
    params ["_tag", "_l", "_p"];
    private _hl = MPX_helperIn select 0;
    (format ["GST|%1|%2|lit atl %3|pat on %4|lifted %5|lead %6|helper bearing %7 dist %8|actor bearing %9", _tag, serverTime toFixed 2, ((getPosATLVisual _l) select 2) toFixed 3,
        typeOf attachedTo _p, _l getVariable ["acme_sked_lifted", false], name (_l getVariable ["acme_sked_lead", objNull]),
        typeOf (_hl getVariable ["acme_sked_bearing", objNull]), (_hl distance _l) toFixed 2, typeOf (player getVariable ["acme_sked_bearing", objNull])]) call MPS_log;
};
private _hs = (getArray (configOf _s1 >> "acmeLitterHandles")) apply {_s1 selectionPosition [_x, "Memory"]};
private _mid = ((_hs select 0) vectorAdd (_hs select 2)) vectorMultiply 0.5;
private _out = [-1, 1] select ((_mid select 0) > 0);
[_s1 modelToWorldWorld [(_mid select 0) + 0.7 * _out, _mid select 1, 0], getDir _s1] call MPS_place; sleep 0.5;
["A6prep", [_s1, _pat, MPX_helperIn select 0]] call MPS_set;
(format ["A6 can side %1", [player, _s1, 0] call acme_sked_fnc_canSideLift]) call MPS_log;
[player, "takeSideL", _s1] call acme_sked_fnc_request; sleep 1.5;
["side", _s1] call MPS_cmd;
private _up = [{_s1 getVariable ["acme_sked_lifted", false]}, 20] call MPS_wait;
sleep 3;
["A6 lifted", _s1, _pat] call MPS_gst;
["A6 both up", _up && {(attachedTo _pat) isEqualTo _s1}, format ["lifted %1, SKED ATL %2", _up, ((getPosATL _s1) select 2) toFixed 2]] call MPS_case;
[_s1, _side, [0, 0, 0.4], "A6: SKED lifted by both sides", [_pat]] call MPS_lookAt;
MPS_gstOn = true;
[_s1, _pat] spawn {params ["_l", "_p"]; while {MPS_gstOn} do {["A6walk", _l, _p] call MPS_gst; sleep 0.5}};
["A6", [["walk", 8], ["turn", 90, 40], ["walk", 6], ["turn", -90, 40], ["walk", 6], ["hold", 2]], [_s1, _pat, MPX_helperIn select 0]] call MPS_walk;
MPS_gstOn = false;
["A6 walked", _s1, _pat] call MPS_gst;
["A6down1", [_s1, _pat, MPX_helperIn select 0]] call MPS_set;
_tk = call MPS_rmb;
sleep 5;
["A6 set down (leader)", _s1, _pat] call MPS_gst;
private _d1 = !(_s1 getVariable ["acme_sked_lifted", false]) && {((getPosATL _s1) select 2) < 0.3} && {(attachedTo _pat) isEqualTo _s1};
["A6 rmb leader", _d1, format ["took %1, lifted %2, SKED ATL %3, casualty on %4", _tk, _s1 getVariable ["acme_sked_lifted", false], ((getPosATL _s1) select 2) toFixed 2, typeOf attachedTo _pat]] call MPS_case;
private _d2 = false;
if (!isNull (player getVariable ["acme_sked_bearing", objNull])) then {
    [player, "lift", _s1] call acme_sked_fnc_request;
    [{_s1 getVariable ["acme_sked_lifted", false]}, 10] call MPS_wait;
    sleep 3;
    ["A6down2", [_s1, _pat, MPX_helperIn select 0]] call MPS_set;
    MPH_rmb = true; publicVariable "MPH_rmb";
    sleep 5;
    _d2 = !(_s1 getVariable ["acme_sked_lifted", false]) && {((getPosATL _s1) select 2) < 0.3} && {(attachedTo _pat) isEqualTo _s1};
    ["A6 set down (follower)", _s1, _pat] call MPS_gst;
    call MPS_rmb;
} else {
    "A6: the leader no longer bears it after the set down: lifted again by both" call MPS_log;
};
["A6 rmb follower", _d2, format ["lifted %1, SKED ATL %2, casualty on %3", _s1 getVariable ["acme_sked_lifted", false], ((getPosATL _s1) select 2) toFixed 2, typeOf attachedTo _pat]] call MPS_case;
["", objNull] call MPS_cmd; sleep 3;
if (!isNull (player getVariable ["acme_sked_bearing", objNull])) then {[player] call acme_sked_fnc_letGo; sleep 2};

// ======== A6b: side lift, then forward, back, sidesteps, turns on the spot and tight walking turns; a third medic
// (the observer's player) treats the casualty mid-lift; each bearer's side, jerk and wrong-way frames from F lines ========
_s1 = [_pat, _s1] call MPS_litterOf;
_hs = (getArray (configOf _s1 >> "acmeLitterHandles")) apply {_s1 selectionPosition [_x, "Memory"]};
_mid = ((_hs select 0) vectorAdd (_hs select 2)) vectorMultiply 0.5;
_out = [-1, 1] select ((_mid select 0) > 0);
[_s1 modelToWorldWorld [(_mid select 0) + 0.7 * _out, _mid select 1, 0], getDir _s1] call MPS_place; sleep 0.5;
private _hl = MPX_helperIn select 0;
["A6bprep", [_s1, _pat, _hl]] call MPS_set;
(format ["A6b before: actor bearing '%1', helper bearing '%2', bearers %3", typeOf (player getVariable ["acme_sked_bearing", objNull]), typeOf (_hl getVariable ["acme_sked_bearing", objNull]), _s1 getVariable ["acme_sked_bearers", []]]) call MPS_log;
[player, "takeSideL", _s1] call acme_sked_fnc_request; sleep 1.5;
["side", _s1] call MPS_cmd;
_up = [{_s1 getVariable ["acme_sked_lifted", false]}, 20] call MPS_wait;
sleep 3;
// (which side each is on, in the SKED's axes: + = right)
MPS_lat = {params ["_u", "_l"]; ((_l worldToModelVisual (ASLToAGL getPosASLVisual _u)) select 0)};
(format ["A6b lifted: lead %1, actor attached to '%2', helper attached to '%3'", name (_s1 getVariable ["acme_sked_lead", objNull]), typeOf attachedTo player, typeOf attachedTo _hl]) call MPS_log;
private _la0 = [player, _s1] call MPS_lat; private _lh0 = [_hl, _s1] call MPS_lat;
(format ["A6b sides at lift: actor %1 helper %2", _la0 toFixed 2, _lh0 toFixed 2]) call MPS_log;
MPS_latLog = true;
[_s1, _hl] spawn {params ["_l", "_h"]; while {MPS_latLog} do {(format ["LAT|%1|%2|%3|%4", MPS_phase select 0, ([player, _l] call MPS_lat) toFixed 3, ([_h, _l] call MPS_lat) toFixed 3, ((getPosATLVisual _l) select 2) toFixed 3]) call MPS_log; sleep 0.1}};
["A6b", [["walk", 5], ["back", 3], ["left", 2.5], ["right", 2.5], ["spin", 90, 45], ["spin", -180, 45], ["spin", 90, 60], ["turn", 120, 60], ["turn", -120, 60], ["walk", 3], ["hold", 1]], [_s1, _pat, _hl]] call MPS_walk;
private _la1 = [player, _s1] call MPS_lat; private _lh1 = [_hl, _s1] call MPS_lat;
private _still = _s1 getVariable ["acme_sked_lifted", false];
["A6b move at will", _up && _still && {(_la0 * _la1) > 0} && {(_lh0 * _lh1) > 0} && {(_la1 * _lh1) < 0} && {abs (abs _la1 - abs _la0) < 0.25} && {abs (abs _lh1 - abs _lh0) < 0.25},
    format ["lifted %1 still %2; actor side %3 -> %4, helper side %5 -> %6 (see LAT lines and the frame analysis)", _up, _still, _la0 toFixed 2, _la1 toFixed 2, _lh0 toFixed 2, _lh1 toFixed 2]] call MPS_case;
// a bearer's own ACE treatment on the casualty while he bears
private _own = [player, _pat, "leftarm", "BasicBandage"] call ace_medical_treatment_fnc_canTreatCached;
private _ownM = ((_pat call MPS_treatable) select {!("Tempus" in _x)});
(format ["A6b bearer can treat: bandage %1, actions %2", _own, count _ownM]) call MPS_log;
// the third medic: the observer's player walks up beside the casualty, opens the medical menu and bandages
["A6btreat", [_s1, _pat, _hl]] call MPS_set;
MPX_a6b = nil;
MPX_wdo = ["params ['_p']; player addItem 'ACE_fieldDressing'; player addItem 'ACE_fieldDressing'; private _q = _p modelToWorld [0, -1.0, 0]; _q set [2, 0]; player setPosATL _q; player setDir (player getDir _p); sleep 1;
    [_p] call ace_medical_gui_fnc_openMenu; sleep 2; private _menu = !isNull (uiNamespace getVariable ['ace_medical_gui_menuDisplay', displayNull]);
    private _all = ('true' configClasses (configFile >> 'ace_medical_treatment_actions')) apply {configName _x};
    private _can = []; {private _bp = _x; {if ([player, _p, _bp, _x] call ace_medical_treatment_fnc_canTreatCached) then {_can pushBack [_bp, _x]}} forEach _all} forEach ['head', 'body', 'leftarm', 'rightarm', 'leftleg', 'rightleg'];
    private _pick = _can param [_can findIf {(_x select 1) in ['CheckPulse', 'CheckBloodPressure', 'FieldDressing', 'BasicBandage']}, _can param [0, []]];
    private _ok = false; private _t0 = time;
    if (_pick isNotEqualTo []) then {_ok = [player, _p, _pick select 0, _pick select 1] call ace_medical_treatment_fnc_treatment; sleep 0.5; _t0 = time;
        waitUntil {sleep 0.1; isNull (uiNamespace getVariable ['ace_common_dlgProgress', displayNull]) || {time - _t0 > 20}}};
    private _took = time - _t0; closeDialog 0; sleep 0.5; player setPosATL [3980, 3988, 0];
    MPX_a6b = [_menu, count _can, _ok, _took, _pick, (_can apply {_x select 1}) select [0, 12]]; publicVariable 'MPX_a6b'", [_pat]]; publicVariable "MPX_wdo";
private _tr = [{!isNil "MPX_a6b"}, 40] call MPS_wait;
private _ta = missionNamespace getVariable ["MPX_a6b", [false, 0, false, -1, [], []]];
private _still2 = _s1 getVariable ["acme_sked_lifted", false];
["A6b third medic treats mid-lift", _tr && {_ta select 0} && {(_ta select 1) > 0} && {_ta select 2} && _still2,
    format ["menu opened %1, treatments offered %2 (%3), did %4 started %5 took %6 s, still lifted %7; bearer (actor) has %8 actions (bandage leftarm %9)", _ta select 0, _ta select 1, _ta select 5, _ta select 4, _ta select 2, (_ta select 3) toFixed 1, _still2, count _ownM, _own]] call MPS_case;
// a few more steps with the bandage on, then the follower (helper) sets it down by right click
["A6b2", [["walk", 2], ["spin", 45, 45], ["hold", 1]], [_s1, _pat, _hl]] call MPS_walk;
MPS_latLog = false;
["A6bdown", [_s1, _pat, _hl]] call MPS_set;
MPH_rmb = true; publicVariable "MPH_rmb";
private _dn = [{!(_s1 getVariable ["acme_sked_lifted", false]) && {((getPosATL _s1) select 2) < 0.3}}, 10] call MPS_wait;
sleep 3;
["A6b follower right click sets down", _dn && {(attachedTo _pat) isEqualTo _s1}, format ["down %1, SKED ATL %2, casualty on %3, actor bearing '%4'", _dn, ((getPosATL _s1) select 2) toFixed 2, typeOf attachedTo _pat, typeOf (player getVariable ["acme_sked_bearing", objNull])]] call MPS_case;
["", objNull] call MPS_cmd; sleep 3;
if (!isNull (player getVariable ["acme_sked_bearing", objNull])) then {[player] call acme_sked_fnc_letGo; sleep 2};

// ======== A7: Collect medical litter with a Tempus and an oxygen cylinder in use beside casualty 2 ========
[_pat2] call MPS_side; sleep 0.5;
["A7", [_pat2]] call MPS_set;
[player, _pat2, "pro", "setup", true] call ACME_fnc_equipmentMonitorAction;
[{!isNull (MPX_pat2 getVariable ["ACME_eq_pro", objNull]) && {!((MPX_pat2 getVariable ["ACME_eq_pro", objNull]) getVariable ["ACME_eq_busy", false])}}, 25] call MPS_wait;
private _pro = _pat2 getVariable ["ACME_eq_pro", objNull];
// on the server: an oxygen cylinder the casualty breathes from, and a bandage wrapper, both in ACE's litter registry
private _reg = ["params ['_p','_m']; private _at = (getPosASL _m) vectorAdd [0.3, 0.6, 0.05];
    private _cyl = createSimpleObject ['\acm_extended\models\acme_o2_dcyl.p3d', _at];
    private _gar = createSimpleObject ['\a3\props_f_orange\humanitarian\garbage\medicalgarbage_01_bandage_f.p3d', _at vectorAdd [-0.5, 0.1, 0]];
    _p setVariable ['ACME_nrb_oxygenSource', _cyl, true];
    private _r = missionNamespace getVariable ['ace_medical_treatment_litterObjects', []];
    _r pushBack [_cyl, CBA_missionTime]; _r pushBack [_gar, CBA_missionTime];
    missionNamespace setVariable ['ace_medical_treatment_litterObjects', _r];
    [_cyl, _gar, count _r]", [_pat2, player]] call MPS_srv;
(format ["A7 registry %1", _reg]) call MPS_log;
sleep 2;
_reg params [["_cyl", objNull], ["_gar", objNull]];
(format ["A7 can collect %1", [player] call ACME_fnc_medicalLitterCanCollect]) call MPS_log;
[player] call ACME_fnc_medicalLitterRequest;
sleep 12;
["A7 collect", !isNull _pro && {!isNull _cyl} && {isNull _gar}, format ["Tempus still there %1, cylinder in use still there %2, bandage wrapper gone %3", !isNull _pro, !isNull _cyl, isNull _gar]] call MPS_case;

// ======== M1-M3 (the menu thread's changes; reported, not fixed here) ========
// M1: the self menu's ACME category
private _selfCfg = configFile >> "CfgVehicles" >> typeOf player >> "ACE_SelfActions";
private _cats = ("true" configClasses _selfCfg) apply {[configName _x, getText (_x >> "displayName")]};
private _acme = _cats select {"ACM" in (_x select 0) || {"ACME" in (_x select 1)} || {"ACM" in (_x select 1)}};
["M1 self menu 'ACME Functions'", (getText (_selfCfg >> "ACM_Equipment" >> "displayName")) == "ACME Functions" && {count _acme == 1},
    format ["ACM_Equipment reads '%1'; ACM/ACME self categories %2", getText (_selfCfg >> "ACM_Equipment" >> "displayName"), _acme]] call MPS_case;
// M2: a SKED, a Talon and an HPMK dropped on the ground: their holders' ACE menus say Take, not Pick Up
private _gp = player modelToWorld [0, 1.5, 0]; _gp set [2, 0];
private _holders = ["params ['_p']; private _r = []; {private _h = createVehicle ['GroundWeaponHolder', _p vectorAdd [_forEachIndex * 0.9, 0, 0], [], 0, 'CAN_COLLIDE']; _h addItemCargoGlobal [_x, 1]; _r pushBack _h} forEach ['ACME_SKED_Item', 'ACME_TestZone_Talon', 'ACME_HPMK']; _r", [_gp]] call MPS_srv;
sleep 6;
private _labels = _holders apply {private _h = _x; [((_h getVariable ["ace_interact_menu_actions", []]) apply {(_x select 0) select 1}), (actionIDs _h) apply {(_h actionParams _x) select 0}]};
private _flat = []; {_flat append (_x select 0); _flat append (_x select 1)} forEach _labels;
private _takes = _flat select {(_x find "Take") == 0};
private _picks = _flat select {"pick up" in toLowerANSI _x};
["M2 ground items say Take", count _takes >= 3 && {_picks isEqualTo []}, format ["SKED / Talon / HPMK holder labels (ACE, scroll): %1", _labels]] call MPS_case;
["{deleteVehicle _x} forEach (_this select 0)", [_holders]] call MPS_srv;
// M3: SKED hoist slings out hides the carry/tow/side actions; put away, they are back at once
_s1 = [_pat, _s1] call MPS_litterOf;
if (!isNull _s1) then {
    [_pat] call MPS_side; sleep 1;
    private _want = ["Grab tow handle", "Grab a handle", "Lift side"];
    private _seen = {params ["_o"]; private _n = (([_o] call MPS_menu) apply {_x select 1}); _want select {_x in _n}};
    private _b0 = [_s1] call _seen;
    [player, "rigSlings", _s1] call acme_sked_fnc_request; sleep 3;
    private _rig = _s1 getVariable ["acme_hoistRigged", false];
    private _b1 = [_s1] call _seen;
    private _n1 = ([_s1] call MPS_menu) apply {_x select 1};
    [player, "unrigSlings", _s1] call acme_sked_fnc_request;
    private _t3 = time; private _b2 = [];
    waitUntil {sleep 0.1; _b2 = [_s1] call _seen; (count _b2 == count _b0) || {time - _t3 > 6}};
    private _back = time - _t3;
    ["M3 slings either/or", _rig && {_b1 isEqualTo []} && {_b2 isEqualTo _b0} && {count _b0 > 0} && {_back < 2},
        format ["before %1; slings out %2 -> %3 (menu then %4); put away -> %5 after %6 s", _b0, _rig, _b1, _n1, _b2, _back toFixed 1]] call MPS_case;
};

["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
