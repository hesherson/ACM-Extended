call compile preprocessFileLineNumbers "log.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join actor" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [3996, 3996, 0];
MPS_named = {params ["_n"]; (allPlayers select {name _x == _n}) param [0, objNull]};
waitUntil {sleep 0.5; !isNull ("helper" call MPS_named) && {!isNil "MPX_pat"}};
sleep 12;
"start" call MPS_log;
MPH_cmd = ["", objNull]; publicVariable "MPH_cmd";
MPS_cmd = {MPH_cmd = _this; publicVariable "MPH_cmd"};
MPS_ang = {params ["_a","_b"]; ((_a - _b + 540) mod 360) - 180};
MPS_place = {
    params ["_pos","_dir"];
    _pos = +_pos; _pos set [2, getTerrainHeightASL _pos];
    player setPosASL _pos; player setDir _dir; player setVelocity [0,0,0];
};
MPS_set = {
    // phase name and tracked things: actor, target, drag carrier, wheeled carrier, docked Talon
    params ["_name", "_objs"];
    MPS_objs = [player] + _objs; publicVariable "MPS_objs";
    MPS_phase = [_name, serverTime]; publicVariable "MPS_phase";
    ("phase|" + _name) call MPS_log;
};
// walk with the game's own walking animation (as a player does: smooth for the other machines), turn with setDir at a rate:
// ["walk", m] ["walkturn", m, 0, deg] ["turn", deg, deg/s] ["hold", s]; the phase name changes per segment
MPS_walk = {
    params ["_base", "_segs", "_objs"];
    MPS_W = createHashMapFromArray [["segs",_segs],["i",-1],["prog",0],["hd",getDir player],["from",getPosASL player],["done",false],["base",_base],["objs",_objs],["act",0],["t0",time]];
    MPS_weh = addMissionEventHandler ["EachFrame", {
        if (MPS_W get "done") exitWith {};
        private _segs = MPS_W get "segs"; private _i = MPS_W get "i";
        if (_i < 0) then {_i = 0; MPS_W set ["i", 0]; MPS_W set ["from", getPosASL player]; MPS_W set ["t0", time]; [format ["%1-%2-%3", MPS_W get "base", 0, (_segs#0)#0], MPS_W get "objs"] call MPS_set};
        if (_i >= count _segs) exitWith {MPS_W set ["done", true]; player playActionNow "Stop"};
        private _dt = diag_deltaTime min 0.1;
        (_segs select _i) params ["_kind","_amount",["_rate",1],["_extra",0]];
        private _sign = [1, -1] select (_amount < 0); private _total = abs _amount;
        private _hd = MPS_W get "hd"; private _fin = false;
        switch (_kind) do {
            case "hold": {if (time - (MPS_W get "t0") >= _total) then {_fin = true}};
            case "turn": {
                private _prog = ((MPS_W get "prog") + _rate * _dt) min _total;
                _hd = _hd + (_prog - (MPS_W get "prog")) * _sign; MPS_W set ["prog", _prog];
                player setDir _hd; if (_prog >= _total) then {_fin = true};
            };
            default {
                if (time > (MPS_W get "act")) then {player playActionNow "WalkF"; MPS_W set ["act", time + 0.4]};
                private _gone = (getPosASL player) distance2D (MPS_W get "from");
                if (_kind == "walkturn") then {
                    private _want = (MPS_W get "hd0") + _extra * ((_gone / _total) min 1);
                    private _e = ((_want - _hd + 540) mod 360) - 180;
                    _hd = _hd + ((_e max (-90 * _dt)) min (90 * _dt)); player setDir _hd;
                };
                if (_gone >= _total) then {_fin = true};
            };
        };
        MPS_W set ["hd", _hd];
        if (_fin) then {
            if (_kind in ["walk","walkturn"] && {_i + 1 < count _segs} && {!((((_segs#(_i+1))#0)) in ["walk","walkturn"])}) then {player playActionNow "Stop"; MPS_W set ["act", 0]};
            MPS_W set ["i", _i + 1]; MPS_W set ["prog", 0]; MPS_W set ["from", getPosASL player]; MPS_W set ["t0", time]; MPS_W set ["hd0", getDir player]; MPS_W set ["hd", getDir player];
            if (_i + 1 < count _segs) then {[format ["%1-%2-%3", MPS_W get "base", _i + 1, (_segs#(_i+1))#0], MPS_W get "objs"] call MPS_set};
        };
    }];
    MPS_W set ["hd0", getDir player];
    private _t = time;
    waitUntil {sleep 0.05; MPS_W get "done" || {time - _t > 60}};
    removeMissionEventHandler ["EachFrame", MPS_weh];
    player playActionNow "Stop";
    ["idle", []] call MPS_set;
};
MPS_free = {
    if !(isNil {player getVariable "acme_drag_state"}) then {[player,true] call acme_sked_fnc_dragStop; sleep 1.5;};
    private _f = player getVariable ["acme_frontObject", objNull];
    if (!isNull _f) then {[player, "frontPlace", _f] call acme_sked_fnc_request; sleep 1.5;};
    if (player getVariable ["ace_dragging_isCarrying", false]) then {[player, player getVariable ["ace_dragging_carriedObject", objNull]] call ace_dragging_fnc_dropObject_carry; sleep 1.5;};
};
MPS_dragCarrier = {(player getVariable ["acme_drag_state", []]) param [4, objNull]};

// ======== B436 multiplayer probe: every litter move, filmed from the observer, with server load and leak counts ========
MPX_actor = player; publicVariable "MPX_actor";
private _pat = MPX_pat;
MPS_rec = {params ["_on", ["_cap", ""]]; MPS_recState = [_on, _cap]; publicVariable "MPS_recState"; (format ["rec|%1|%2", _on, _cap]) call MPS_log;};
// the observer's camera: at _pos (ASL), turned on the actor
MPS_cam = {params ["_pos"]; MPS_camAt = _pos; publicVariable "MPS_camAt";};
MPS_camAbs = {params ["_p"]; [AGLToASL _p] call MPS_cam;};
MPS_camNear = {params ["_dx", "_dy", "_dz"]; [(getPosASL player) vectorAdd [_dx, _dy, _dz]] call MPS_cam;};
MPS_check = {params ["_n"]; MPS_leak = _n; publicVariable "MPS_leak"; sleep 1.5;};
MPS_wait = {params ["_cond", "_max"]; private _t = time; waitUntil {sleep 0.1; (call _cond) || {time - _t > _max}}; call _cond};
private _s1 = createVehicle ["ACME_SKED_Open", [3996, 4004, 0], [], 0, "CAN_COLLIDE"]; _s1 setDir 0; _s1 setPosATL [3996, 4004, 0];
private _t2 = createVehicle ["ACME_Talon_Open", [3984, 4004, 0], [], 0, "CAN_COLLIDE"]; _t2 setDir 0; _t2 setPosATL [3984, 4004, 0];
sleep 3;
// ---- I0: nobody moves (the baseline) ----
[[3996, 3994, 0], 0] call MPS_place;
["I0idle", []] call MPS_set; "I0" call MPS_check; sleep 8;
// ---- strap the casualty to the SKED ----
[[3998, 4002.6, 0], 300] call MPS_place; sleep 0.5;
[player, "strap", _pat, _s1] call acme_sked_fnc_request;
sleep 5;
(format ["strap: on %1", typeOf (_pat getVariable ["acme_sked_litter", objNull])]) call MPS_log;
private _sk = _pat getVariable ["acme_sked_litter", objNull];
MPS_sideSpot = {
    params ["_o", "_side"];
    private _hs = (getArray (configOf _o >> "acmeLitterHandles")) apply {_o selectionPosition [_x, "Memory"]};
    private _mid = ((_hs select _side) vectorAdd (_hs select (_side + 2))) vectorMultiply 0.5;
    _o modelToWorldWorld [(_mid select 0) + 0.7 * ([-1, 1] select ((_mid select 0) > 0)), _mid select 1, 0]
};
// (all its straps done, the SKED's tow handle is stowed at its waist: let it out, as B436 did before its side lift)
[[_sk, 0] call MPS_sideSpot, getDir _sk] call MPS_place; sleep 0.5;
[player, "releaseWaist", _sk] call acme_sked_fnc_request; sleep 2;
// ---- C: Lift in Front ----
[[_sk, 0] call MPS_sideSpot, (getDir _sk) + 90] call MPS_place; sleep 1;
[-4.5, 5, 2.5] call MPS_camNear;
[true, "Lift in Front"] call MPS_rec; sleep 1;
["C0", [_sk, _pat]] call MPS_set;
[player, "frontLift", _sk] call acme_sked_fnc_request; sleep 3;
(format ["C front %1", !isNull (player getVariable ["acme_frontObject", objNull])]) call MPS_log;
["C", [["walk", 3, 1.3], ["turn", 90, 45], ["walk", 2, 1.3], ["hold", 1]], [_sk, _pat]] call MPS_walk;
["Crel", [_sk, _pat]] call MPS_set;
[player, "frontPlace", _sk] call acme_sked_fnc_request; sleep 3;
[false] call MPS_rec;
"C" call MPS_check;
// ---- a carrier and a Talon beside the SKED: move the casualty to the Talon, then mount it ----
private _skAt = getPosATL _sk;
private _p1 = _skAt vectorAdd [2.4, 0, 0]; _p1 set [2, 0];
private _p2 = _skAt vectorAdd [4.2, 0, 0]; _p2 set [2, 0];
private _t1 = createVehicle ["ACME_Talon_Open", _p1, [], 0, "CAN_COLLIDE"]; _t1 setDir 0; _t1 setPosATL _p1;
private _c1 = createVehicle ["ACME_WheeledLitterCarrier", _p2, [], 0, "CAN_COLLIDE"]; _c1 setDir 0; _c1 setPosATL _p2;
MPX_cart = _c1; publicVariable "MPX_cart";
sleep 3;
[_skAt vectorAdd [1.2, -1.6, 0], 60] call MPS_place; sleep 0.5;
[player, "transfer_litter", _sk, _t1, _pat] call acme_sked_fnc_request; sleep 5;
private _occ = _pat getVariable ["acme_sked_litter", objNull];
(format ["transfer: on %1", typeOf _occ]) call MPS_log;
// (the open Talon is replaced by an occupied one when the casualty goes onto it: stand by that one)
if (isNull _occ) then {_occ = _t1};
[(getPosATL _occ) vectorAdd [0.9, -1.4, 0], 45] call MPS_place; sleep 0.5;
(format ["E at %1, cart %2, Talon %3", getPosATL player, getPosATL _c1, getPosATL _occ]) call MPS_log;
[-4.5, -6.5, 2.6] call MPS_camNear;
[true, "Mount the Talon II on the wheeled carrier"] call MPS_rec; sleep 1;
["E0", [_c1, objNull, _occ, _pat]] call MPS_set;
private _ok = [{[player, "cartMount", MPX_cart] call acme_sked_fnc_carrierCan}, 40] call MPS_wait;
(format ["E can mount %1", _ok]) call MPS_log;
(format ["E seat before mount %1 (made when the carrier was: InitPost)", !isNull (_c1 getVariable ["acme_cart_seat", objNull])]) call MPS_log;
[player, "cartMount", _c1] call acme_sked_fnc_request; sleep 4;
(format ["E mounted %1 on %2", typeOf (_c1 getVariable ["acme_cartLitter", objNull]), typeOf attachedTo _occ]) call MPS_log;
_occ = _pat getVariable ["acme_sked_litter", _occ];
// ---- F: pull the married carrier: straight, tight turn, stop and let go, parked ----
MPS_pull = {
    private _at = _c1 modelToWorldVisualWorld [0, -1.07, 0];
    private _back = getDir _c1 + 180;
    [_at vectorAdd [0.6 * sin _back + 0.15, 0.6 * cos _back, 0], _back + 12] call MPS_place;
    sleep 1;
    [player, "cartPull", _c1] call acme_sked_fnc_request;
    sleep 3;
};
[true, "Wheeled carrier with the Talon II: pull, tight turn, stop and let go"] call MPS_rec;
call MPS_pull;
(format ["F pulling %1", !isNil {player getVariable "acme_drag_state"}]) call MPS_log;
["F", [["walk", 5, 1.3], ["hold", 0.5], ["turn", 180, 60], ["hold", 0.5], ["walk", 3, 1.3], ["hold", 1]], [_c1, call MPS_dragCarrier, _occ, _pat]] call MPS_walk;
["Frel", [_c1, objNull, _occ, _pat]] call MPS_set;
(format ["F release at %1", serverTime]) call MPS_log;
[player, true] call acme_sked_fnc_dragStop; sleep 4;
["Fpark", [_c1, objNull, _occ, _pat]] call MPS_set; sleep 3;
[false] call MPS_rec;
"F" call MPS_check;
// ---- G: take the Talon off the carrier from its foot end, walk it in over the carrier (lined up) and lower it from ACE carry ----
[_c1 modelToWorldVisualWorld [0, 2.2, 0], (getDir _c1) + 180] call MPS_place; sleep 1;
[_c1 modelToWorldVisual [-4.6, 0.4, 2.1]] call MPS_camAbs;
[true, "Take the Talon II off the carrier, walk it in over it and lower it into the clamps"] call MPS_rec; sleep 1;
MPS_carryLog = {
    params ["_tag"];
    private _bb = (boundingBoxReal _occ) select 0;
    private _rel = _c1 worldToModel (ASLToAGL getPosWorld _occ);
    (format ["%1: carrying %2 attached %3 Talon bottom over his feet %4 m, Talon middle in the carrier frame x %5 y %6, heading vs carrier seat %7 deg", _tag,
        player getVariable ["ace_dragging_isCarrying", false], typeOf attachedTo _occ, (((getPosWorld _occ) select 2) + (_bb select 2) - ((getPosASL player) select 2)) toFixed 3,
        (_rel select 0) toFixed 3, (_rel select 1) toFixed 3, ([getDir _occ, (getDir _c1) + 180] call MPS_ang) toFixed 1]) call MPS_log;
};
["Goff", [_c1, objNull, _occ, _pat]] call MPS_set;
[player, "cartLift", _c1] call acme_sked_fnc_request; sleep 3;
_occ = _pat getVariable ["acme_sked_litter", _occ];
"G lifted" call MPS_carryLog;
private _need = (getPosWorld _occ) distance2D (getPosWorld _c1);
["G", [["walk", _need - 0.05, 1.3], ["hold", 1.5]], [_c1, objNull, _occ, _pat]] call MPS_walk;
"G lined up" call MPS_carryLog;
(format ["G can dock %1", [player, "cartDock", _c1] call acme_sked_fnc_carrierCan]) call MPS_log;
["Gon", [_c1, objNull, _occ, _pat]] call MPS_set;
[player, "cartDock", _c1] call acme_sked_fnc_request; sleep 4;
(format ["G on: cart litter %1 carrying %2 Talon on %3", typeOf (_c1 getVariable ["acme_cartLitter", objNull]), player getVariable ["ace_dragging_isCarrying", false], typeOf attachedTo _occ]) call MPS_log;
private _docked = !isNull (_c1 getVariable ["acme_cartLitter", objNull]);
(format ["G DOCKED FROM CARRY %1", _docked]) call MPS_log;
if (!_docked) then {call MPS_free; sleep 1; [player, "cartMount", _c1] call acme_sked_fnc_request; sleep 4; "G remounted with cartMount" call MPS_log;};
[false] call MPS_rec;
_occ = _pat getVariable ["acme_sked_litter", _occ];
(format ["G Talon %1 on %2", typeOf _occ, typeOf attachedTo _occ]) call MPS_log;
"G" call MPS_check;
// ======== B439 seat points: more of what sits on a seat ========
// ---- H: pull the carrier again, the Talon docked from carry (on the carrier's seat point), stop and let go ----
[-4.5, -6.5, 2.6] call MPS_camNear;
[true, "Pull the carrier with the Talon II docked from carry, let go"] call MPS_rec;
call MPS_pull;
(format ["H pulling %1", !isNil {player getVariable "acme_drag_state"}]) call MPS_log;
["H", [["walk", 3, 1.3], ["hold", 0.5], ["turn", 90, 60], ["hold", 0.5]], [_c1, call MPS_dragCarrier, _occ, _pat]] call MPS_walk;
["Hrel", [_c1, objNull, _occ, _pat]] call MPS_set;
[player, true] call acme_sked_fnc_dragStop; sleep 4;
["Hpark", [_c1, objNull, _occ, _pat]] call MPS_set; sleep 3;
[false] call MPS_rec;
"H" call MPS_check;
// ======== B439 treatment at the carrier (mavis 2026-12-12): standing CPR and bagging at the Talon II on the carrier,
// both ended when the helper starts pulling the carrier; an HPMK laid out under the casualty wrapped when he does ========
{player addItem _x} forEach ["ACME_PocketBVM", "ACME_HPMK"];
(format ["L items bvm %1 hpmk %2", "ACME_PocketBVM" in items player, "ACME_HPMK" in items player]) call MPS_log;
MPS_atChest = {
    private _hd = _pat modelToWorldVisualWorld (_pat selectionPosition "head");
    private _pv = _pat modelToWorldVisualWorld (_pat selectionPosition "pelvis");
    private _ax = _hd vectorDiff _pv; _ax set [2, 0]; _ax = vectorNormalized _ax;
    private _side = [_ax select 1, -(_ax select 0), 0];
    private _mid = (_hd vectorAdd _pv) vectorMultiply 0.5;
    [_mid vectorAdd (_side vectorMultiply 1.3), ((_side select 0) atan2 (_side select 1)) + 180] call MPS_place;
};
MPS_atHead = {
    private _hd = _pat modelToWorldVisualWorld (_pat selectionPosition "head");
    private _pv = _pat modelToWorldVisualWorld (_pat selectionPosition "pelvis");
    private _ax = _hd vectorDiff _pv; _ax set [2, 0]; _ax = vectorNormalized _ax;
    [_hd vectorAdd (_ax vectorMultiply 1.1), ((_ax select 0) atan2 (_ax select 1)) + 180] call MPS_place;
};
MPS_pullStop = {["", objNull] call MPS_cmd; sleep 5; _occ = _pat getVariable ["acme_sked_litter", _occ];};
MPS_anim = {toLowerANSI animationState player};
// ---- L1/L2: standing CPR, then the helper pulls the carrier ----
call MPS_atChest; sleep 1;
[-3.2, -3.2, 1.6] call MPS_camNear;
[true, "Standing CPR at the Talon II on the carrier, then the carrier is pulled away"] call MPS_rec;
["L1", [_c1, objNull, _occ, _pat]] call MPS_set;
[player, _pat] call ACM_circulation_fnc_beginCPR;
private _in = [{((call MPS_anim) select [0, 10]) == "acme_cpr_s"}, 15] call MPS_wait;
sleep 3;
(format ["L1 standing CPR %1 anim %2 feet %3 on %4", _in, call MPS_anim, ((getPosATL player) select 2) toFixed 3, typeOf attachedTo player]) call MPS_log;
sleep 3;
["L2", [_c1, objNull, _occ, _pat]] call MPS_set;
["cart", _c1] call MPS_cmd;
private _off = [{!((call MPS_anim) in ["acme_cpr_s", "acme_cpr_s_l", "acme_cpr_s_hold"])}, 12] call MPS_wait;
(format ["L2 CPR ended %1 anim %2 performing %3", _off, call MPS_anim, player getVariable ["ACM_circulation_isPerformingCPR", false]]) call MPS_log;
sleep 3;
call MPS_pullStop;
[false] call MPS_rec;
"L2" call MPS_check;
// ---- L3/L4: standing bagging at the head, then the helper pulls the carrier ----
call MPS_atHead; sleep 1;
[-3.2, 3.2, 1.6] call MPS_camNear;
[true, "Standing BVM at the head of the Talon II on the carrier, then the carrier is pulled away"] call MPS_rec;
["L3", [_c1, objNull, _occ, _pat]] call MPS_set;
[player, _pat, false, false] call ACM_breathing_fnc_useBVM;
_in = [{((call MPS_anim) select [0, 16]) == "acme_bvm_head_st"}, 15] call MPS_wait;
sleep 3;
(format ["L3 standing BVM %1 anim %2 feet %3 active %4", _in, call MPS_anim, ((getPosATL player) select 2) toFixed 3, missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]]) call MPS_log;
sleep 3;
["L4", [_c1, objNull, _occ, _pat]] call MPS_set;
["cart", _c1] call MPS_cmd;
_off = [{!("acme_bvm" in (call MPS_anim)) || {"_out" in (call MPS_anim)}}, 12] call MPS_wait;
(format ["L4 BVM ended %1 anim %2 active %3", _off, call MPS_anim, missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]]) call MPS_log;
sleep 3;
call MPS_pullStop;
[false] call MPS_rec;
"L4" call MPS_check;
// ---- L5/L6: HPMK laid out under the casualty on the carrier, then the helper pulls the carrier ----
call MPS_atChest; sleep 1;
[-3.2, -3.2, 1.6] call MPS_camNear;
[true, "HPMK laid out under the casualty, then the carrier is pulled away"] call MPS_rec;
["L5", [_c1, objNull, _occ, _pat]] call MPS_set;
(format ["L5 prep %1", [player, _pat] call ACME_fnc_hpmkPrep]) call MPS_log;
private _prepped = [{(_pat getVariable ["ACME_hpmk_state", ""]) == "prepped"}, 10] call MPS_wait;
(format ["L5 prepped %1 state %2", _prepped, _pat getVariable ["ACME_hpmk_state", ""]]) call MPS_log;
sleep 3;
["L6", [_c1, objNull, _occ, _pat]] call MPS_set;
private _c1at = getPosASL _c1;
["cart", _c1] call MPS_cmd;
private _wrapped = [{(_pat getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, 12] call MPS_wait;
(format ["L6 wrapped %1 state %2, the carrier had moved %3 m", _wrapped, _pat getVariable ["ACME_hpmk_state", ""], ((getPosASL _c1) distance2D _c1at) toFixed 3]) call MPS_log;
sleep 3;
call MPS_pullStop;
[false] call MPS_rec;
"L6" call MPS_check;
// ---- K: Lift in Front again, the empty SKED left by the transfer: lift, walk, turn, set down ----
private _sk2 = (nearestObjects [player, ["ACME_SKED_Open"], 40]) param [0, objNull];
(format ["K SKED %1", typeOf _sk2]) call MPS_log;
if (!isNull _sk2) then {
    [[_sk2, 0] call MPS_sideSpot, (getDir _sk2) + 90] call MPS_place; sleep 1;
    [-4.5, 5, 2.5] call MPS_camNear;
    [true, "Lift in Front, the empty SKED"] call MPS_rec; sleep 1;
    ["K0", [_sk2, objNull]] call MPS_set;
    [player, "frontLift", _sk2] call acme_sked_fnc_request; sleep 3;
    (format ["K front %1 on %2", !isNull (player getVariable ["acme_frontObject", objNull]), typeOf attachedTo _sk2]) call MPS_log;
    ["K", [["walk", 2, 1.3], ["turn", 90, 45], ["hold", 1]], [_sk2, objNull]] call MPS_walk;
    ["Krel", [_sk2, objNull]] call MPS_set;
    [player, "frontPlace", _sk2] call acme_sked_fnc_request; sleep 3;
    [false] call MPS_rec;
};
"K" call MPS_check;
// ---- J: the second player leaves and joins again while the Talon is docked (a player who joins later) ----
[(getPosATL _occ) vectorAdd [0.9, -1.4, 0], 45] call MPS_place;
private _h0 = "helper" call MPS_named;
["J", [_c1, objNull, _occ, _pat]] call MPS_set;
"JIPGO" call MPS_log;
private _back = [{private _h = "helper" call MPS_named; !isNull _h && {_h isNotEqualTo _h0}}, 240] call MPS_wait;
(format ["J helper back %1", _back]) call MPS_log;
sleep 25;
"J" call MPS_check;
["idle", []] call MPS_set; sleep 10;
"END" call MPS_check;
["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
