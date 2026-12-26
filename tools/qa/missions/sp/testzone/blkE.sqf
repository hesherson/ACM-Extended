// Block E: SKED tow handle after strapping (files-b448). Laid-out SKED, casualty loaded, all 5 straps; waist state,
// dragCan, ACE "Grab Tow Handle"; drag 5 m with a still from 3/4; empty SKED quick check.
private _base = [5045, 5000, 0];
(format ["E clear spot: %1 objects within 12 m", [_base] call TQ_clear]) call TQ_log;
[_base vectorAdd [-1.5, 0, 0], 90] call TQ_place;
private _sked = createVehicle ["ACME_SKED_Open", _base, [], 0, "CAN_COLLIDE"];
_sked setDir 0; _sked setPosATL _base;
sleep 2;
private _cas = (createGroup [west, true]) createUnit ["B_Soldier_F", _base vectorAdd [1.2, 0, 0], [], 0, "CAN_COLLIDE"];
_cas allowDamage false; _cas disableAI "ALL";
[_cas, true, 1e6, true] call ace_medical_fnc_setUnconscious;
sleep 11;
[_base vectorAdd [-1, 0, 0], 90] call TQ_place;
private _w = [player, _cas, _sked] call acme_sked_fnc_srvLoad;
sleep 6;
if (isNull _w) then {_w = (nearestObjects [_base, ["ACME_SKED_Wrapped"], 6]) param [0, objNull];};
(format ["E wrapped %1 patient %2 arcsFor %3 arcs %4 waistStowed %5 hoistRigged %6", typeOf _w, _w getVariable ["acme_sked_patient", objNull],
    _w getVariable ["acme_strap_arcsFor", []], count (_w getVariable ["acme_strap_arcs", []]), _w getVariable ["acme_waistStowed", "nil"], _w getVariable ["acme_hoistRigged", "nil"]]) call TQ_log;
// all five straps, as strapping does (fn_strapArcs, bare)
if (!isNull _w) then {
    [_w, false, 5] call acme_sked_fnc_strapArcs;
    sleep 1;
};
private _arcsFor = _w getVariable ["acme_strap_arcsFor", []];
private _stowed = _w getVariable ["acme_waistStowed", false];
private _rest = _w modelToWorld ([_w] call acme_sked_fnc_towRest);
player setPosATL (_rest vectorAdd [1.2, 0, 0]); player setDir (player getDir _rest);
sleep 1;
private _can = [player, _w] call acme_sked_fnc_dragCan;
// ACE: the tow handle node on the wrapped SKED, condition evaluated
private _ns = ace_interact_menu_ActNamespace;
private _tree = if (_ns isEqualType createHashMap) then {_ns getOrDefault [typeOf _w, []]} else {_ns getVariable [typeOf _w, []]};
private _rows = []; [_tree, _w, player, [], _rows] call TQ_aceWalk;
private _tow = _rows select {(_x select 1) == "Grab Tow Handle"};
(format ["E ACE rows named 'Grab Tow Handle': %1", _tow apply {[(_x select 0) joinString ">", _x select 2]}]) call TQ_log;
["E_tow_strapped", !_stowed && {_can} && {(_tow findIf {(_x select 2) == "true"}) > -1},
    format ["arcsFor %1 waistStowed %2 dragCan %3 towRows %4 waistParts %5", _arcsFor, _stowed, _can, count _tow, count (_w getVariable ["acme_waistParts", []])]] call TQ_check;
// grab and drag 5 m
[player, _w] call acme_sked_fnc_dragStart;
private _ok = [{!isNil {player getVariable "acme_drag_state"}}, 6] call TQ_wait;
sleep 2;
(format ["E drag started %1 target %2 waistStowed now %3", _ok, player getVariable ["acme_drag_target", objNull], _w getVariable ["acme_waistStowed", "nil"]]) call TQ_log;
[player modelToWorldVisual [-1.6, 1.6, 1.5], player modelToWorldVisual [0, -0.3, 0.8], 0.75, "e1_tow_handle_34_front"] call TQ_at;
[player modelToWorldVisual [1.4, -1.0, 1.3], player modelToWorldVisual [0, -0.6, 0.7], 0.7, "e2_tow_handle_34_back"] call TQ_at;
[player modelToWorldVisual [-0.9, 0.5, 1.2], player modelToWorldVisual [0, -0.15, 0.85], 0.4, "e3_tow_handle_hand_close"] call TQ_at;
private _t0 = time; private _p0 = getPosASL player; private _s0 = getPosASL _w; private _next = 0;
waitUntil {
    if (time > _next) then {player playActionNow "WalkF"; _next = time + 0.4};
    sleep 0.02; ((getPosASL player) distance2D _p0) >= 5 || {time - _t0 > 40}
};
player playActionNow "Stop";
sleep 1;
(format ["E walked %1 m in %2 s, SKED moved %3 m", ((getPosASL player) distance2D _p0) toFixed 2, (time - _t0) toFixed 1, ((getPosASL _w) distance2D _s0) toFixed 2]) call TQ_log;
[player modelToWorldVisual [-1.6, 1.6, 1.5], player modelToWorldVisual [0, -0.3, 0.8], 0.75, "e4_tow_after_5m"] call TQ_at;
private _held = !isNil {player getVariable "acme_drag_state"};
[player, true] call acme_sked_fnc_dragStop;
sleep 3;
["E_drag_5m", ((getPosASL _w) distance2D _s0) >= 3 && {_held} && {isNil {player getVariable "acme_drag_state"}}, format ["SKED moved %1 m (it swings round behind him first), still in his hand after the walk %2, released %3", ((getPosASL _w) distance2D _s0) toFixed 2, _held, isNil {player getVariable "acme_drag_state"}]] call TQ_check;
// empty SKED quick check
private _e = createVehicle ["ACME_SKED_Open", _base vectorAdd [0, 8, 0], [], 0, "CAN_COLLIDE"];
_e setDir 0; sleep 2;
private _er = _e modelToWorld ([_e] call acme_sked_fnc_towRest);
player setPosATL (_er vectorAdd [1.2, 0, 0]); player setDir (player getDir _er); sleep 1;
_tree = if (_ns isEqualType createHashMap) then {_ns getOrDefault [typeOf _e, []]} else {_ns getVariable [typeOf _e, []]};
_rows = []; [_tree, _e, player, [], _rows] call TQ_aceWalk;
private _ecan = [player, _e] call acme_sked_fnc_dragCan;
["E_tow_empty", _ecan && {(_rows findIf {(_x select 1) == "Grab Tow Handle" && {(_x select 2) == "true"}}) > -1}, format ["dragCan %1 rows %2", _ecan, (_rows select {(_x select 1) == "Grab Tow Handle"}) apply {_x select 2}]] call TQ_check;
{deleteVehicle _x} forEach [_e];
