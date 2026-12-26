// ======== v1.4.1.2 smoke, block B (Talon). The actor does everything; the helper is the second bearer; the observer
// (watch) logs what it draws every frame (F lines) and takes the stills. CASE lines carry the verdicts. ========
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
{player addItemToBackpack _x} forEach ["ACME_ACCUVAC", "ACME_TempusPro_Item", "ACME_TempusLS_Item", "ACME_PocketBVM"];
{player addItem _x} forEach ["ACME_HPMK", "ACME_HPMK", "ACME_HPMK"];
private _pat = MPX_pat; private _pat2 = MPX_pat2; private _pat3 = MPX_pat3;
private _side = [1.6, -1.2, 1.3];
{(format ["down %1 s: %2", (serverTime - (_x getVariable ["MPS_downAt", 0])) toFixed 0, name _x]) call MPS_log} forEach [_pat, _pat2, _pat3];
MPS_litterOf = {params ["_p", "_d"]; _p getVariable ["acme_sked_litter", _d]};
MPS_load = {
    params ["_p", "_lit"];
    [_p] call MPS_side; sleep 0.5;
    [player, _lit, _p] call acme_sked_fnc_strapNearest;
    [{!isNull (_p getVariable ["acme_sked_litter", objNull]) && {typeOf (_p getVariable ["acme_sked_litter", objNull]) in ["ACME_Talon_Occupied", "ACME_SKED_Wrapped"]}}, 25] call MPS_wait;
    sleep 4;
    [_p, objNull] call MPS_litterOf
};

// ======== B1: load on a Talon, HPMK wrap (the head is not raised in it: refused), then 60 s hold ========
private _t1 = ["ACME_Talon_Open", (getPosATL _pat) vectorAdd [0, 1.4, -(getPosATL _pat select 2)], 0] call MPS_mk;
sleep 2;
[_t1, [-4, -4, 2.2]] call MPS_camNear;
["B1load", [_pat, _t1]] call MPS_set;
private _o1 = [_pat, _t1] call MPS_load;
["B1 load", typeOf _o1 == "ACME_Talon_Occupied", format ["on %1, attached %2, anim %3", typeOf _o1, typeOf attachedTo _pat, toLowerANSI animationState _pat]] call MPS_case;
["B1wrap", [_pat, _o1]] call MPS_set;
[_pat] call MPS_side; sleep 0.5;
[player, _pat] call ACME_fnc_hpmkPrep;
private _pr = [{(MPX_pat getVariable ["ACME_hpmk_state", ""]) == "prepped"}, 12] call MPS_wait;
sleep 1;
[player, _pat] call ACME_fnc_hpmkWrap;
private _w = [{(MPX_pat getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, 12] call MPS_wait;
sleep 3;
[player, _pat] call ACME_fnc_headElevateStart;
private _el = [{MPX_pat getVariable ["ACME_headElevated", false]}, 6] call MPS_wait;
sleep 6;
_o1 = [_pat, _o1] call MPS_litterOf;
["B1 wrap, no semi-Fowler in it", _pr && _w && !_el, format ["prepped %1 wrapped %2 elevated %3 anim %4 on %5", _pr, _w, _el, toLowerANSI animationState _pat, typeOf attachedTo _pat]] call MPS_case;
[_o1, _side, [0, 0, 0.2], "B1: on the Talon, wrapped"] call MPS_lookAt;
["B1hold", [_pat, _o1]] call MPS_set;
sleep 60;
[_o1, _side, [0, 0, 0.2], "B1: 60 s later"] call MPS_lookAt;

// ======== B2: Talon without HPMK, 30 s hold ========
private _t2 = ["ACME_Talon_Open", (getPosATL _pat2) vectorAdd [0, 1.4, -(getPosATL _pat2 select 2)], 0] call MPS_mk;
sleep 2;
[_t2, [-4, -4, 2.2]] call MPS_camNear;
["B2load", [_pat2, _t2]] call MPS_set;
private _o2 = [_pat2, _t2] call MPS_load;
["B2 load", typeOf _o2 == "ACME_Talon_Occupied", format ["on %1 anim %2", typeOf _o2, toLowerANSI animationState _pat2]] call MPS_case;
["B2hold", [_pat2, _o2]] call MPS_set;
sleep 30;

// ======== B3: two-person carry, head and foot ========
_o2 = [_pat2, _o2] call MPS_litterOf;
private _hp = [_o2, "head"] call acme_sked_fnc_menuPos;
private _sg = [-1, 1] select ((_hp select 1) > 0);
[_o2 modelToWorldVisual [_hp select 0, (_hp select 1) + 0.6 * _sg, 0], getDir _o2 + ([180, 0] select (_sg > 0)) + 180] call MPS_place; sleep 0.5;
["B3prep", [_o2, _pat2, MPX_helperIn select 0]] call MPS_set;
(format ["B3 can drag %1 carry %2", [player, _o2] call acme_sked_fnc_dragCan, [player, _o2] call acme_sked_fnc_carryCan]) call MPS_log;
[player, "talonPickup", _o2] call acme_sked_fnc_request; sleep 3;
["rear", _o2] call MPS_cmd;
private _r = [{!isNull (_o2 getVariable ["acme_carry_rear", objNull])}, 15] call MPS_wait;
sleep 1;
MPS_ends = {
    params ["_l"];
    private _h = _l modelToWorldVisual ([_l, "head"] call acme_sked_fnc_menuPos);
    private _f = _l modelToWorldVisual ([_l, "foot"] call acme_sked_fnc_menuPos);
    [(_h select 2) toFixed 3, (_f select 2) toFixed 3]
};
MPS_gst = {
    params ["_tag", "_l", "_p"];
    private _hl = MPX_helperIn select 0;
    (format ["GST|%1|%2|ends %3|pitch %4|pat on %5|lead %6 rear %7|helper att %8 dist %9|lifted %10", _tag, serverTime toFixed 2, [_l] call MPS_ends,
        ((vectorDirVisual _l) select 2) toFixed 3, typeOf attachedTo _p, name (_l getVariable ["acme_drag_by", objNull]),
        name (_l getVariable ["acme_carry_rear", objNull]), typeOf attachedTo _hl, (_hl distance _l) toFixed 2, _l getVariable ["acme_sked_lifted", false]]) call MPS_log;
};
["B3 start", _o2, _pat2] call MPS_gst;
private _ends0 = [_o2] call MPS_ends;
["B3 both ends", _r && {parseNumber (_ends0 select 1) > 0.45}, format ["rear joined %1, ends ATL head/foot %2", _r, _ends0]] call MPS_case;
[_o2, _side, [0, 0, 0.4], "B3: Talon by both ends"] call MPS_lookAt;
MPS_gstOn = true;
[_o2, _pat2] spawn {params ["_l", "_p"]; while {MPS_gstOn} do {["B3walk", _l, _p] call MPS_gst; sleep 0.5}};
["B3", [["turn", 180, 90], ["hold", 1], ["walk", 10], ["turn", 90, 40], ["walk", 5], ["hold", 2]], [_o2, _pat2, MPX_helperIn select 0]] call MPS_walk;
MPS_gstOn = false;
["B3 walked", _o2, _pat2] call MPS_gst;
[_o2, _side, [0, 0, 0.4], "B3: after 15 m and a turn"] call MPS_lookAt;
// set down by the leader's right click
["B3down1", [_o2, _pat2, MPX_helperIn select 0]] call MPS_set;
private _took = if (isNil "acme_sked_cancelClick") then {"none"} else {[findDisplay 46, 1] call acme_sked_cancelClick};
sleep 4;
private _down1 = isNil {player getVariable "acme_drag_state"} && {isNull (_o2 getVariable ["acme_carry_rear", objNull])} && {((getPosATL _o2) select 2) < 0.35};
["B3 rmb lead", _down1 && {(attachedTo _pat2) isEqualTo ([_pat2, _o2] call MPS_litterOf)}, format ["took %1; drag ended %2, rear %3, litter ATL %4, casualty on %5",
    _took, isNil {player getVariable "acme_drag_state"}, typeOf (_o2 getVariable ["acme_carry_rear", objNull]), ((getPosATL _o2) select 2) toFixed 2, typeOf attachedTo _pat2]] call MPS_case;
["", objNull] call MPS_cmd; sleep 2;
// again, set down by the second bearer's right click
_o2 = [_pat2, _o2] call MPS_litterOf;
_hp = [_o2, "head"] call acme_sked_fnc_menuPos; _sg = [-1, 1] select ((_hp select 1) > 0);
[_o2 modelToWorldVisual [_hp select 0, (_hp select 1) + 0.6 * _sg, 0], getDir _o2 + ([180, 0] select (_sg > 0)) + 180] call MPS_place; sleep 0.5;
["B3lift2", [_o2, _pat2, MPX_helperIn select 0]] call MPS_set;
[player, "talonPickup", _o2] call acme_sked_fnc_request; sleep 3;
["rear", _o2] call MPS_cmd;
_r = [{!isNull (_o2 getVariable ["acme_carry_rear", objNull])}, 15] call MPS_wait;
sleep 3;
["B3down2", [_o2, _pat2, MPX_helperIn select 0]] call MPS_set;
MPH_rmb = true; publicVariable "MPH_rmb";
sleep 5;
private _down2 = isNil {player getVariable "acme_drag_state"} && {isNull (_o2 getVariable ["acme_carry_rear", objNull])} && {((getPosATL _o2) select 2) < 0.35};
["B3 rmb follower", _r && _down2 && {(attachedTo _pat2) isEqualTo ([_pat2, _o2] call MPS_litterOf)}, format ["rear %1; drag ended %2, litter ATL %3, casualty on %4",
    _r, isNil {player getVariable "acme_drag_state"}, ((getPosATL _o2) select 2) toFixed 2, typeOf attachedTo _pat2]] call MPS_case;
if !(isNil {player getVariable "acme_drag_state"}) then {[player, true] call acme_sked_fnc_dragStop; sleep 3;};
["", objNull] call MPS_cmd; sleep 2;

// ======== B4: Lift in Front (occupied Talon), walk, right click sets down; then release on a climb and in a vehicle ========
_o2 = [_pat2, _o2] call MPS_litterOf;
MPS_frontSpot = {
    params ["_l"];
    private _hs = (getArray (configOf _l >> "acmeLitterHandles")) apply {_l modelToWorldWorld (_l selectionPosition [_x, "Memory"])};
    private _a = ((_hs select 0) vectorAdd (_hs select 1)) vectorMultiply 0.5;
    private _b = ((_hs select 2) vectorAdd (_hs select 3)) vectorMultiply 0.5;
    private _out = _a vectorDiff _b; _out set [2, 0]; _out = vectorNormalized _out;
    [_a vectorAdd (_out vectorMultiply 0.6), ((_out select 0) atan2 (_out select 1)) + 180] call MPS_place;
};
[_o2] call MPS_frontSpot; sleep 1;
[_o2, [-4, -4, 2.2]] call MPS_camNear;
(format ["B4 can front %1", [player, _o2] call acme_sked_fnc_frontCan]) call MPS_log;
["B4lift", [_o2, _pat2]] call MPS_set;
[player, "frontLift", _o2] call acme_sked_fnc_request;
private _fl = [{!isNull (player getVariable ["acme_frontObject", objNull])}, 10] call MPS_wait;
sleep 3;
["B4", [["walk", 5], ["turn", 90, 45], ["walk", 3], ["hold", 1]], [_o2, _pat2]] call MPS_walk;
[player, _side, [0, 0, 1.2], "B4: Lift in Front"] call MPS_lookAt;
["B4down", [_o2, _pat2]] call MPS_set;
_took = if (isNil "acme_sked_cancelClick") then {"none"} else {[findDisplay 46, 1] call acme_sked_cancelClick};
private _fd = [{isNull (player getVariable ["acme_frontObject", objNull])}, 10] call MPS_wait;
sleep 3;
_o2 = [_pat2, _o2] call MPS_litterOf;
["B4 rmb", _fl && _fd && {((getPosATL _o2) select 2) < 0.35} && {(attachedTo _pat2) isEqualTo _o2}, format ["lifted %1 took %2 set down %3, litter on %4 ATL %5, casualty on %6",
    _fl, _took, _fd, typeOf attachedTo _o2, ((getPosATL _o2) select 2) toFixed 2, typeOf attachedTo _pat2]] call MPS_case;
// release on a climb (the game's step over)
// (from standing: the step over goes through the game's own "GetOver", as V does; played by name it is not taken)
[_o2] call MPS_frontSpot;
player playMoveNow "AmovPercMstpSrasWrflDnon"; sleep 1.5;
["B4climb", [_o2, _pat2]] call MPS_set;
[player, "frontLift", _o2] call acme_sked_fnc_request;
_fl = [{!isNull (player getVariable ["acme_frontObject", objNull])}, 10] call MPS_wait;
sleep 2;
player playActionNow "GetOver";
private _over = "";
private _t0 = time;
waitUntil {sleep 0.05; private _a = call MPS_anim; if ((_a find "aovr") >= 0) then {_over = _a}; isNull (player getVariable ["acme_frontObject", objNull]) || {time - _t0 > 6}};
private _rel = isNull (player getVariable ["acme_frontObject", objNull]);
sleep 3;
_o2 = [_pat2, _o2] call MPS_litterOf;
["B4 climb release", _fl && _rel && {((getPosATL _o2) select 2) < 0.35}, format ["lifted %1, step over seen '%2', released %3 litter ATL %4 on '%5'", _fl, _over, _rel, ((getPosATL _o2) select 2) toFixed 2, typeOf attachedTo _o2]] call MPS_case;
// release when he gets into a vehicle
private _veh = ["C_Offroad_01_F", (getPosATL _o2) vectorAdd [5, -3, -((getPosATL _o2) select 2)], 0] call MPS_mk;
sleep 2;
[_o2] call MPS_frontSpot; sleep 1;
["B4veh", [_o2, _pat2]] call MPS_set;
[player, "frontLift", _o2] call acme_sked_fnc_request;
_fl = [{!isNull (player getVariable ["acme_frontObject", objNull])}, 10] call MPS_wait;
sleep 2;
player moveInCargo _veh;
_rel = [{isNull (player getVariable ["acme_frontObject", objNull])}, 6] call MPS_wait;
sleep 3;
_o2 = [_pat2, _o2] call MPS_litterOf;
["B4 vehicle release", _fl && _rel && {isNull attachedTo _o2} && {((getPosATL _o2) select 2) < 0.35}, format ["lifted %1 in %2 released %3 litter ATL %4 on %5", _fl, typeOf objectParent player, _rel, ((getPosATL _o2) select 2) toFixed 2, typeOf attachedTo _o2]] call MPS_case;
moveOut player; unassignVehicle player; sleep 2;
["deleteVehicle (_this select 0)", [_veh]] call MPS_srv;

// ======== B5: SKED -> Talon transfer (casualty 3) ========
private _sk = ["ACME_SKED_Open", (getPosATL _pat3) vectorAdd [0, 2.4, -(getPosATL _pat3 select 2)], 0] call MPS_mk;
sleep 2;
[_sk, [-4, -4, 2.2]] call MPS_camNear;
["B5sked", [_pat3, _sk]] call MPS_set;
[(getPosATL _pat3) vectorAdd [1.6, 1.2, 0], 270] call MPS_place; sleep 0.5;
[player, "strap", _pat3, _sk] call acme_sked_fnc_request;
[{typeOf (MPX_pat3 getVariable ["acme_sked_litter", objNull]) == "ACME_SKED_Wrapped"}, 20] call MPS_wait;
sleep 4;
private _s3 = [_pat3, objNull] call MPS_litterOf;
(format ["B5 on SKED %1", typeOf _s3]) call MPS_log;
private _t3 = ["ACME_Talon_Open", (getPosATL _s3) vectorAdd [2.2, 0, -((getPosATL _s3) select 2)], getDir _s3] call MPS_mk;
sleep 2;
MPS_headSign = {
    params ["_p", "_l"];
    private _hy = (_l worldToModelVisual (_p modelToWorldVisual (_p selectionPosition "head"))) select 1;
    private _ly = ([_l, "head"] call acme_sked_fnc_menuPos) select 1;
    [_hy, _ly, (_hy * _ly) > 0]
};
["B5xfer", [_pat3, _s3, _t3]] call MPS_set;
[player, "transfer_litter", _s3, _t3, _pat3] call acme_sked_fnc_request;
private _xf = [{typeOf (MPX_pat3 getVariable ["acme_sked_litter", objNull]) == "ACME_Talon_Occupied"}, 25] call MPS_wait;
sleep 5;
private _o3 = [_pat3, objNull] call MPS_litterOf;
["B5on", [_pat3, _o3]] call MPS_set;
sleep 6;
private _hs3 = [_pat3, _o3] call MPS_headSign;
private _up3 = (vectorUpVisual _pat3) vectorDotProduct (vectorUpVisual _o3);
["B5 transfer", _xf && {_hs3 select 2} && {_up3 > 0.8}, format ["on %1, head y %2 vs head end y %3, up dot %4, anim %5", typeOf _o3, (_hs3 select 0) toFixed 2, (_hs3 select 1) toFixed 2, _up3 toFixed 2, toLowerANSI animationState _pat3]] call MPS_case;
[_o3, _side, [0, 0, 0.2], "B5: after SKED -> Talon transfer", [_pat3]] call MPS_lookAt;

// ======== B6: HPMK on the Talon with Tempus Pro and ACCUVAC on top; 2 min hold ========
["B6setup", [_pat3, _o3]] call MPS_set;
[_pat3] call MPS_side; sleep 0.5;
[player, _pat3, "accu", "setup"] remoteExecCall ["ACME_fnc_equipmentRequest", 2];
[{!isNull (MPX_pat3 getVariable ["ACME_eq_accu", objNull]) && {!((MPX_pat3 getVariable ["ACME_eq_accu", objNull]) getVariable ["ACME_eq_busy", false])}}, 25] call MPS_wait;
sleep 2;
[player, _pat3, "pro", "setup", true] call ACME_fnc_equipmentMonitorAction;
[{!isNull (MPX_pat3 getVariable ["ACME_eq_pro", objNull]) && {!((MPX_pat3 getVariable ["ACME_eq_pro", objNull]) getVariable ["ACME_eq_busy", false])}}, 25] call MPS_wait;
sleep 3;
[player, _pat3] call ACME_fnc_hpmkPrep;
_pr = [{(MPX_pat3 getVariable ["ACME_hpmk_state", ""]) == "prepped"}, 12] call MPS_wait;
sleep 1;
[player, _pat3] call ACME_fnc_hpmkWrap;
_w = [{(MPX_pat3 getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, 12] call MPS_wait;
sleep 6;
_o3 = [_pat3, _o3] call MPS_litterOf;
private _devs = ["accu", "pro"] apply {_pat3 getVariable ["ACME_eq_" + _x, objNull]};
private _devTxt = _devs apply {if (isNull _x) then {"none"} else {[typeOf _x, typeOf attachedTo _x, (attachedTo _x) isEqualTo (_x getVariable ["ACME_eq_litterMount", objNull]), (_o3 worldToModelVisual (ASLToAGL getPosWorldVisual _x)) apply {_x toFixed 2}]}};
private _onTop = _devs findIf {isNull _x || {isNull attachedTo _x}} < 0;
["B6 setup", _pr && _w && _onTop, format ["prepped %1 wrapped %2 devices %3 vest %4", _pr, _w, _devTxt, vest _pat3]] call MPS_case;
MPS_devs = [_o3] + _devs; publicVariable "MPS_devs";
[_o3, [0.9, -0.4, 1.4], [0, 0.4, 0.3], "B6: HPMK on the Talon, Tempus and ACCUVAC on top, TCCC card", [_pat3]] call MPS_lookAt;
["B6hold", [_pat3, _o3] + _devs] call MPS_set;
sleep 120;
[_o3, [0.9, -0.4, 1.4], [0, 0.4, 0.3], "B6: 2 min later", [_pat3]] call MPS_lookAt;
MPS_devs = []; publicVariable "MPS_devs";
_devTxt = _devs apply {if (isNull _x) then {"none"} else {[typeOf _x, typeOf attachedTo _x, (_o3 worldToModelVisual (ASLToAGL getPosWorldVisual _x)) apply {_x toFixed 2}]}};
["B6 after 2 min", "INFO", format ["devices %1 anim %2 hpmk %3", _devTxt, toLowerANSI animationState _pat3, _pat3 getVariable ["ACME_hpmk_state", ""]]] call MPS_case;

["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
