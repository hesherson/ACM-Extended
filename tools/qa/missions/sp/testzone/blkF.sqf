// Block F: Talon r8 (files-tr8). Folded Talon: knuckle pairs, pins, straps; unfold + fold again, one knuckle re-shot.
// Wheeled carrier with an occupied Talon docked: each clamp from the side and from below, 3/4 of the rig, clamp-to-pole
// distances. Folded Talon in the carry bag on the back: one 3/4 still. Helpers from TR8.VR.
TR_m = {params ["_o", "_p"]; _o modelToWorldVisual ([_p select 0, _p select 2, _p select 1] vectorDiff (boundingCenter _o))};
TR_p3d = {params ["_o", "_agl"]; private _m = (_o worldToModelVisual _agl) vectorAdd (boundingCenter _o); [_m select 0, _m select 2, _m select 1]};
TR_near = {params ["_pos", "_class"]; private _l = nearestObjects [_pos, [_class], 3]; if (_l isEqualTo []) then {objNull} else {_l select 0}};
TR_rest = {
    params ["_tag", "_o"];
    if (isNull _o) exitWith {(format ["F REST %1 <null>", _tag]) call TQ_log;};
    (format ["F REST %1 %2 ATL %3 up %4 lowest above ground %5 attached %6", _tag, typeOf _o, (getPosATL _o) call TQ_f3, (vectorUp _o) call TQ_f3, ([_o] call TQ_bottom) toFixed 3, typeOf attachedTo _o]) call TQ_log;
};
TR_foldWait = {
    params ["_here"];
    [{!isNull ([_this, "ACME_Talon_Folded"] call TR_near) && {!(([_this, "ACME_Talon_Folded"] call TR_near) getVariable ["acme_talon_busy", false])}}, 25] call {
        params ["_c", "_max"]; private _t = time; waitUntil {sleep 0.1; (_here call _c) || {time - _t > _max}}; _here call _c
    };
};
F_folded = {
    params ["_f", "_pre"];
    [[_f, [0.9, 0.75, -0.9]] call TR_m, [_f, [0, 0.26, 0]] call TR_m, 0.7, _pre + "1_folded_overall"] call TQ_at;
    [[_f, [0.36, 0.80, 0.30]] call TR_m, [_f, [0.06, 0.50, 0]] call TR_m, 0.32, _pre + "2_top_knuckles_right"] call TQ_at;
    [[_f, [0.62, 0.53, 0.04]] call TR_m, [_f, [0.08, 0.505, 0]] call TR_m, 0.26, _pre + "3_top_pins_end_on_right"] call TQ_at;
    [[_f, [-0.36, 0.80, -0.30]] call TR_m, [_f, [-0.06, 0.50, 0]] call TR_m, 0.32, _pre + "4_top_knuckles_left"] call TQ_at;
    [[_f, [-0.62, 0.53, -0.04]] call TR_m, [_f, [-0.08, 0.505, 0]] call TR_m, 0.26, _pre + "5_top_pins_end_on_left"] call TQ_at;
    [[_f, [0.0, 1.30, 0.02]] call TR_m, [_f, [0, 0.45, 0]] call TR_m, 0.45, _pre + "6_top_down"] call TQ_at;
    [[_f, [0.85, 0.30, 0.35]] call TR_m, [_f, [0, 0.23, 0]] call TR_m, 0.42, _pre + "7_side_straps"] call TQ_at;
    [[_f, [-0.30, 0.32, 0.85]] call TR_m, [_f, [0, 0.23, 0]] call TR_m, 0.42, _pre + "8_side_straps_other"] call TQ_at;
    [[_f, [0.45, 0.16, 0.32]] call TR_m, [_f, [0.07, 0.03, 0]] call TR_m, 0.32, _pre + "9_bottom_knuckle_right"] call TQ_at;
    [[_f, [-0.45, 0.16, -0.32]] call TR_m, [_f, [-0.07, 0.03, 0]] call TR_m, 0.32, _pre + "10_bottom_knuckle_left"] call TQ_at;
};

private _base = [5060, 5000, 0];
(format ["F clear spot: %1 objects within 12 m", [_base] call TQ_clear]) call TQ_log;
removeAllWeapons player;
[_base vectorAdd [-1, -5, 0], 0] call TQ_place;
private _t = createVehicle ["ACME_Talon_Open", _base, [], 0, "CAN_COLLIDE"];
_t setDir 0; _t setPosATL _base;
sleep 4;
[_base vectorAdd [-1.2, 0, 0], 90] call TQ_place; sleep 0.5;
private _here = getPosATL _t;
[player, "foldTalon", _t] call acme_sked_fnc_request;
private _ok = [_here] call TR_foldWait;
sleep 3;
private _f = [_here, "ACME_Talon_Folded"] call TR_near;
(format ["F fold ok %1 %2 fold parts left %3", _ok, typeOf _f, count (nearestObjects [_here, ["ACME_Talon_FoldPart_1", "ACME_Talon_FoldPart_2", "ACME_Talon_FoldPart_3", "ACME_Talon_FoldPart_4"], 5])]) call TQ_log;
["folded", _f] call TR_rest;
[_base vectorAdd [-4, -4, 0], 0] call TQ_place; sleep 0.5;
[_f, "f"] call F_folded;
// unfold, fold again, re-shoot one knuckle
[_base vectorAdd [-1.2, 0, 0], 90] call TQ_place; sleep 0.5;
[player, "deployTalon", _f] call acme_sked_fnc_request;
_ok = [{!isNull ([_this, "ACME_Talon_Open"] call TR_near) && {!(([_this, "ACME_Talon_Open"] call TR_near) getVariable ["acme_talon_busy", false])}}, 25] call {params ["_c", "_max"]; private _t = time; waitUntil {sleep 0.1; (_here call _c) || {time - _t > _max}}; _here call _c};
sleep 4;
private _t2 = [_here, "ACME_Talon_Open"] call TR_near;
(format ["F unfold ok %1 %2", _ok, typeOf _t2]) call TQ_log;
[player, "foldTalon", _t2] call acme_sked_fnc_request;
_ok = [_here] call TR_foldWait;
sleep 3;
_f = [_here, "ACME_Talon_Folded"] call TR_near;
(format ["F fold again ok %1 %2 (open busy %3, medic %4 m away)", _ok, typeOf _f, _t2 getVariable ["acme_talon_busy", "nil"], (player distance _here) toFixed 2]) call TQ_log;
if (isNull _f) then {
    "F fold again gave no folded Talon: a new ACME_Talon_Folded is placed for the re-shot and the bag" call TQ_log;
    {deleteVehicle _x} forEach (nearestObjects [_here, ["ACME_Talon_Open"], 3]);
    _f = createVehicle ["ACME_Talon_Folded", _here, [], 0, "CAN_COLLIDE"]; _f setDir 0; _f setPosATL _here;
    sleep 3;
};
["folded again", _f] call TR_rest;
[_base vectorAdd [-4, -4, 0], 0] call TQ_place; sleep 0.5;
[[_f, [0.36, 0.80, 0.30]] call TR_m, [_f, [0.06, 0.50, 0]] call TR_m, 0.32, "f11_refold_top_knuckles_right"] call TQ_at;
[[_f, [0.62, 0.53, 0.04]] call TR_m, [_f, [0.08, 0.505, 0]] call TR_m, 0.26, "f12_refold_top_pins_end_on_right"] call TQ_at;

// the folded Talon into the carry bag on the back (launcher slot)
[_base vectorAdd [-1.0, 0, 0], 90] call TQ_place; sleep 0.5;
(format ["F bag canGround %1 launcher before '%2'", ["canGround", player, _f] call acme_sked_fnc_talonBag, secondaryWeapon player]) call TQ_log;
["ground", player, _f] call acme_sked_fnc_talonBag;
_ok = [{["has", player] call acme_sked_fnc_talonBag}, 12] call TQ_wait;
sleep 2;
(format ["F bag packed %1 launcher '%2' backpack '%3'", _ok, secondaryWeapon player, backpack player]) call TQ_log;
player switchMove "AmovPercMstpSnonWnonDnon"; sleep 1;
[player modelToWorldVisual [0.45, -1.5, 1.3], player modelToWorldVisual [0, 0, 1.1], 0.7, "f13_bag_worn_34_back"] call TQ_at;
[player modelToWorldVisual [-0.9, -0.9, 1.6], player modelToWorldVisual [-0.1, -0.1, 1.35], 0.45, "f14_bag_strap_left_shoulder"] call TQ_at;
[player modelToWorldVisual [0.9, -0.9, 1.6], player modelToWorldVisual [0.1, -0.1, 1.35], 0.45, "f15_bag_strap_right_shoulder"] call TQ_at;
["unpack", player] call acme_sked_fnc_talonBag;
sleep 3;

// occupied Talon into the wheeled carrier's clamps
private _cb = [5080, 5000, 0];
(format ["F carrier spot: %1 objects within 12 m", [_cb] call TQ_clear]) call TQ_log;
private _pat = (createGroup [west, true]) createUnit ["B_Soldier_F", _cb vectorAdd [1.7, 0, 0], [], 0, "CAN_COLLIDE"];
_pat setDir 0; _pat allowDamage false; _pat disableAI "ALL";
TR_pat = _pat;
private _t3 = createVehicle ["ACME_Talon_Open", _cb, [], 0, "CAN_COLLIDE"];
_t3 setDir 0; _t3 setPosATL _cb;
sleep 2;
[_pat, true, 1e6, true] call ace_medical_fnc_setUnconscious;
sleep 10;
[_cb vectorAdd [-1.4, 0, 0], 90] call TQ_place; sleep 0.5;
[player, "strap", _pat, _t3] call acme_sked_fnc_request;
_ok = [{!isNull (TR_pat getVariable ["acme_sked_litter", objNull])}, 15] call TQ_wait;
sleep 5;
private _occ = _pat getVariable ["acme_sked_litter", objNull];
(format ["F strap ok %1 on %2", _ok, typeOf _occ]) call TQ_log;
private _c1 = createVehicle ["ACME_WheeledLitterCarrier", (getPosATL _occ) vectorAdd [2.4, 0, -((getPosATL _occ) select 2)], [], 0, "CAN_COLLIDE"];
_c1 setDir (getDir _occ); _c1 setPosATL ((getPosATL _occ) vectorAdd [2.4, 0, -((getPosATL _occ) select 2)]);
TR_cart = _c1;
sleep 3;
[(getPosATL _occ) vectorAdd [0.9, -1.4, 0], 45] call TQ_place; sleep 0.5;
private _can = [{[player, "cartMount", TR_cart] call acme_sked_fnc_carrierCan}, 30] call TQ_wait;
[player, "cartMount", _c1] call acme_sked_fnc_request;
_ok = [{private _l = TR_pat getVariable ["acme_sked_litter", objNull]; (TR_cart getVariable ["acme_cartLitter", objNull]) isEqualTo _l && {!isNull attachedTo _l} && {!(_l getVariable ["acme_talon_busy", false])}}, 15] call TQ_wait;
sleep 4;
_occ = _pat getVariable ["acme_sked_litter", _occ];
(format ["F dock can %1 docked %2 Talon %3 on %4", _can, _ok, typeOf _occ, typeOf attachedTo _occ]) call TQ_log;
["F_docked", _ok, format ["cartLitter %1", typeOf (_c1 getVariable ["acme_cartLitter", objNull])]] call TQ_check;
private _cl = [];
{
    private _p = _c1 selectionPosition [_x, "Memory"];
    private _q = [_occ, _c1 modelToWorldVisual _p] call TR_p3d;
    private _dp = (vectorMagnitude [(abs (_q select 0)) - 0.2565, (_q select 1) - 0.119, 0]);
    _cl pushBack _dp;
    (format ["F CLAMP %1 in Talon p3d %2 pivot-to-pole-axis %3 m (pole r 0.0125 + cheek: expect ~0.0265)", _x, _q call TQ_f3, _dp toFixed 4]) call TQ_log;
} forEach ["pivot_lf0", "pivot_lf1", "pivot_rf0", "pivot_rf1", "pivot_lb0", "pivot_lb1", "pivot_rb0", "pivot_rb1"];
["docked", _occ] call TR_rest;
[player modelToWorldVisual [0, -6, 0], 0] call TQ_place;
private _ctr = _c1 modelToWorldVisual [0, 0, 0.6];
[_ctr vectorAdd [2.6, -2.6, 1.6], _ctr, 0.75, "f20_carrier_rig_34"] call TQ_at;
{
    _x params ["_tag", "_sx", "_z"];
    [[_occ, [0.62 * _sx, 0.13, _z]] call TR_m, [_occ, [0.2565 * _sx, 0.10, _z]] call TR_m, 0.22, format ["f2%1_clamp_%2_side", _forEachIndex + 1, _tag]] call TQ_at;
    [[_occ, [0.50 * _sx, -0.40, _z - 0.05]] call TR_m, [_occ, [0.2565 * _sx, 0.10, _z]] call TR_m, 0.30, format ["f3%1_clamp_%2_below", _forEachIndex + 1, _tag]] call TQ_at;
} forEach [["front_right", 1, -0.125], ["front_left", -1, -0.125], ["rear_right", 1, 0.775], ["rear_left", -1, 0.775]];
[[_occ, [0.62, 0.36, 0.525]] call TR_m, [_occ, [0.2565, 0.10, 0.775]] call TR_m, 0.3, "f25_clamp_rear_right_vs_head_knuckle"] call TQ_at;
{deleteVehicle _x} forEach [_c1, _pat, _occ];
