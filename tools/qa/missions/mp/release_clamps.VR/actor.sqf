// ======== Release clamps check (v1.4.1.2 C1 fix): casualty 1 wrapped on a Talon docked on a wheeled carrier. Where the
// "Release clamps and lift Talon" node floats, on the actor and on the observer (MEAS lines, meas.sqf); what the
// handles offer parked and while wheeling. ========
call compile preprocessFileLineNumbers "log.sqf";
call compile preprocessFileLineNumbers "lib.sqf";
call compile preprocessFileLineNumbers "meas.sqf";
waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_request"}};
"join actor" call MPS_log;
disableUserInput true;
player allowDamage false;
player setPosATL [3996, 3996, 0];
call compile preprocessFileLineNumbers "look.sqf";
MPX_actor = player; publicVariable "MPX_actor";
waitUntil {sleep 0.5; !isNil "MPX_pat3"};
private _t = time;
waitUntil {sleep 0.5; !isNil "MPX_watchIn" || {time - _t > 180}};
(format ["players in: watch %1", !isNil "MPX_watchIn"]) call MPS_log;
sleep 5;
"start" call MPS_log;
player addWeapon "ACME_TalonCarryBag";
player addBackpack "B_Carryall_khk";
{player addItem _x} forEach ["ACME_HPMK", "ACME_HPMK"];
private _pat = MPX_pat;
private _side = [1.6, -1.2, 1.3];
MPS_litterOf = {params ["_p", "_d"]; _p getVariable ["acme_sked_litter", _d]};
MPS_measN = 0;
MPS_measBoth = {
    params ["_o", "_tag"];
    MPS_measN = MPS_measN + 1;
    MPS_measReq = [MPS_measN, _o, _tag]; publicVariable "MPS_measReq";
    [_o, _tag] call MPS_meas;
    sleep 2;
};
// ---- setup: one Talon, casualty 1 strapped and wrapped ----
[_pat] call MPS_side; sleep 0.5;
private _o1 = ["ACME_Talon_Open", (getPosATL _pat) vectorAdd [0, 1.4, -((getPosATL _pat) select 2)], 0] call MPS_mk;
sleep 2;
[_pat] call MPS_side; sleep 0.5;
[player, _o1, _pat] call acme_sked_fnc_strapNearest;
[{typeOf (MPX_pat getVariable ["acme_sked_litter", objNull]) == "ACME_Talon_Occupied"}, 25] call MPS_wait;
sleep 4;
_o1 = [_pat, objNull] call MPS_litterOf;
[_pat] call MPS_side; sleep 0.5;
[player, _pat] call ACME_fnc_hpmkPrep;
[{(MPX_pat getVariable ["ACME_hpmk_state", ""]) == "prepped"}, 12] call MPS_wait; sleep 1;
[player, _pat] call ACME_fnc_hpmkWrap;
private _w = [{(MPX_pat getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, 12] call MPS_wait;
sleep 3;
_o1 = [_pat, _o1] call MPS_litterOf;
(format ["setup Talon %1 wrapped %2", typeOf _o1, _w]) call MPS_log;
private _c1 = ["ACME_WheeledLitterCarrier", (getPosATL _o1) vectorAdd [2.4, 0, -((getPosATL _o1) select 2)], getDir _o1] call MPS_mk;
MPX_cart = _c1; publicVariable "MPX_cart";
sleep 3;
[_c1, [-4, -4, 2.4]] call MPS_camNear;

// ======== dock ========
["RCdock", [_c1, _o1, _pat]] call MPS_set;
[(getPosATL _o1) vectorAdd [0.9, -1.4, 0], 45] call MPS_place; sleep 0.5;
MPS_dockC = _c1;
private _ok1 = [{[player, "cartMount", MPS_dockC] call acme_sked_fnc_carrierCan}, 30] call MPS_wait;
[player, "cartMount", _c1] call acme_sked_fnc_request;
[{typeOf ([MPX_pat getVariable ["acme_sked_litter", objNull]] call acme_sked_fnc_holder) == "ACME_WheeledLitterCarrier"}, 15] call MPS_wait;
sleep 4;
_o1 = [_pat, _o1] call MPS_litterOf;
sleep 2;
["RC dock", _ok1 && {([_o1] call acme_sked_fnc_holder) isEqualTo _c1} && {_w}, format ["can mount %1, Talon on %2, wrapped %3", _ok1, typeOf attachedTo _o1, _w]] call MPS_case;

// ======== where the release node is, parked; what the handles offer ========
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
[_o1, "parked"] call MPS_measBoth;
(["RC parked"] call MPS_menuCheck) params ["_grip", "_lift", "_ends"];
["RC handles parked", _grip isEqualTo ["acme_talon_cartPull"] && {_ends isEqualTo []}, format ["handle node offers %1, end nodes %2", _grip, _ends apply {_x select 1}]] call MPS_case;
["RC release offered", count _lift == 1, format ["%1", _lift apply {_x select [0, 2]}]] call MPS_case;
[_o1, _side, [0, 0, 0.2], "RC: wrapped casualty on the docked Talon", [_pat]] call MPS_lookAt;

// ======== wheel a few metres; handles while wheeling; park; measure again ========
private _at = _c1 modelToWorldVisualWorld [0, -1.07, 0];
private _back = getDir _c1 + 180;
[_at vectorAdd [0.6 * sin _back, 0.6 * cos _back, 0], _back] call MPS_place; sleep 1;
["RCwheel", [_c1, _o1, _pat]] call MPS_set;
[player, "cartPull", _c1] call acme_sked_fnc_request;
private _pull = [{!isNil {player getVariable "acme_drag_state"}}, 6] call MPS_wait;
sleep 2;
(["RC wheeling"] call MPS_menuCheck) params ["_gripW"];
["RC handles wheeling", _pull && {_gripW isEqualTo []} && {(_c1 animationSourcePhase "released") > 0.99}, format ["pulling %1, handle node offers %2 while wheeling", _pull, _gripW]] call MPS_case;
["RCwalk", [["walk", 6], ["turn", 45, 40], ["walk", 4], ["hold", 1]], [_c1, _o1, _pat]] call MPS_walk;
["RCpark", [_c1, _o1, _pat]] call MPS_set;
[player, true] call acme_sked_fnc_dragStop;
sleep 5;
private _parked = isNil {player getVariable "acme_drag_state"} && {isNull (player getVariable ["acme_cartInHand", objNull])}
    && {[_o1] call acme_sked_fnc_carrierParked} && {(_c1 animationSourcePhase "released") < 0.01};
["RC park", _parked && {([_o1] call acme_sked_fnc_holder) isEqualTo _c1}, format ["parked %1, Talon on %2", _parked, typeOf attachedTo _o1]] call MPS_case;
[_c1, [-4, -4, 2.4]] call MPS_camNear; sleep 3;
[_o1, "after wheeling"] call MPS_measBoth;
sleep 3;
["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
