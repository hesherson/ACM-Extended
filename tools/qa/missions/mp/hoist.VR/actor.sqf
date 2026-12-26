// ======== v1.4.1.2 smoke, block E (Hatchet hoist) and A4 (drag over a 1 m wall with Enhanced Movement), run with the
// Hatchet H-60 pack and Enhanced Movement loaded. The aircraft stands on the ground (no AI pilot hovers it in a hidden
// run): the loaded SKED is winched up from beside its door into the cabin; a fling shows as the aircraft moving. ========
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
waitUntil {sleep 0.5; !isNil "MPX_watchIn" || {time - _t > 180}};
sleep 5;
"start" call MPS_log;
private _pat = MPX_pat; private _pat2 = MPX_pat2;
private _side = [1.6, -1.2, 1.3];
MPS_litterOf = {params ["_p", "_d"]; _p getVariable ["acme_sked_litter", _d]};
(format ["mods: hatchet %1 hoist fns %2, EM %3", isClass (configFile >> "CfgVehicles" >> "vtx_MH60M"), !isNil "vtx_uh60_hoist_fnc_deployHook", isClass (configFile >> "CfgPatches" >> "babe_em")]) call MPS_log;

// ======== A4a: tow drag of a loaded SKED over a 1 m wall (Enhanced Movement's climb): the SKED stays behind ========
private _emAnims = ("(configName _x) find 'babe_climb' == 0 || {(configName _x) find 'Babe_climb' == 0}" configClasses (configFile >> "CfgMovesMaleSdr" >> "States")) apply {configName _x};
(format ["EM climb states %1: %2", count _emAnims, _emAnims select [0, 8]]) call MPS_log;
private _s1 = ["ACME_SKED_Open", (getPosATL _pat2) vectorAdd [0, 2.4, -(getPosATL _pat2 select 2)], 0] call MPS_mk;
sleep 2;
[_pat2] call MPS_side; sleep 0.5;
[player, _s1, _pat2] call acme_sked_fnc_strapNearest;
[{typeOf (MPX_pat2 getVariable ["acme_sked_litter", objNull]) == "ACME_SKED_Wrapped"}, 25] call MPS_wait;
sleep 12;
_s1 = [_pat2, _s1] call MPS_litterOf;
if (_s1 getVariable ["acme_waistStowed", false]) then {[player, "releaseWaist", _s1] call acme_sked_fnc_request; sleep 2;};
private _rw = _s1 modelToWorld ([_s1] call acme_sked_fnc_towRest);
[[_rw select 0, (_rw select 1) - 0.8, 0], 180] call MPS_place; sleep 0.5;
[player, _s1] call acme_sked_fnc_dragStart;
private _dr = [{!isNil {player getVariable "acme_drag_state"}}, 10] call MPS_wait;
sleep 2;
["A4walk", [["walk", 3], ["hold", 1]], [_s1, _pat2]] call MPS_walk;
// a 1 m wall 1 m ahead of him, made on the server
private _wp = player modelToWorld [0, 1.3, 0]; _wp set [2, 0];
private _wall = ["Land_CncBarrier_F", _wp, getDir player] call MPS_mk;
sleep 2;
private _skAt = getPosATL _s1;
["A4wall", [_s1, _pat2]] call MPS_set;
private _clim = if (_emAnims isEqualTo []) then {"AovrPercMrunSrasWrflDf"} else {_emAnims select 0};
player switchMove _clim;
private _rel = [{isNil {player getVariable "acme_drag_state"}}, 4] call MPS_wait;
private _seen = call MPS_anim;
sleep 1; player setPosATL (player modelToWorld [0, 2.2, 0]); player switchMove "";
sleep 4;
["A4 drag over a wall (EM)", _dr && _rel && {isNull attachedTo _s1} && {((getPosATL _s1) select 2) < 0.3} && {(_skAt distance2D (getPosATL _s1)) < 1} && {(attachedTo _pat2) isEqualTo _s1},
    format ["dragging %1, climb anim %2 (EM %3), drag ended %4, SKED on '%5' ATL %6, moved %7 m, casualty on %8", _dr, _seen, _emAnims isNotEqualTo [], _rel, typeOf attachedTo _s1, ((getPosATL _s1) select 2) toFixed 2, (_skAt distance2D (getPosATL _s1)) toFixed 2, typeOf attachedTo _pat2]] call MPS_case;
["deleteVehicle (_this select 0)", [_wall]] call MPS_srv;
if !(isNil {player getVariable "acme_drag_state"}) then {[player, true] call acme_sked_fnc_dragStop; sleep 2;};

// ======== E: the hoist ========
if (!isClass (configFile >> "CfgVehicles" >> "vtx_MH60M") || {isNil "vtx_uh60_hoist_fnc_deployHook"}) exitWith {
    ["E hoist", "INFO", "Hatchet H-60 not loaded: skipped"] call MPS_case; ["DONE", []] call MPS_set; sleep 3; "DONE" call MPS_log;
};
["params ['_p']; private _h = createVehicle ['vtx_MH60M', _p, [], 0, 'NONE']; _h setDir 0; _h setPosATL (_p vectorAdd [0, 0, 14]); private _peg = createVehicle ['Land_HelipadEmpty_F', _p, [], 0, 'CAN_COLLIDE']; _peg setPosATL _p; _h attachTo [_peg, [0, 0, 14]]; MPX_heli = _h; publicVariable 'MPX_heli';
  [_h] spawn {params ['_h']; sleep 3; _h animateSource ['hoist_hide', 0, true]; _h animateSource ['hoist_hook_hide', 0, true]; sleep 1;
   MPX_hoistOk = [_h] call vtx_uh60_hoist_fnc_canDeployHook; if (MPX_hoistOk) then {[_h] call vtx_uh60_hoist_fnc_deployHook; sleep 2; [_h] call vtx_uh60_hoist_fnc_lowerHookToGround;};
   publicVariable 'MPX_hoistOk'}; true", [[4060, 4040, 0]]] call MPS_srv;
[{!isNil "MPX_hoistOk"}, 40] call MPS_wait;
sleep 15;
private _heli = MPX_heli;
private _vars = _heli getVariable ["vtx_uh60_hoist_vars", []];
(format ["E hoist ok %1 vars %2", missionNamespace getVariable ["MPX_hoistOk", "?"], _vars apply {typeOf _x}]) call MPS_log;
if (count _vars != 3) exitWith {["E hoist", "FAIL", format ["no hook out: vars %1", _vars]] call MPS_case; ["DONE", []] call MPS_set; sleep 3; "DONE" call MPS_log;};
_vars params ["_rope", "_helper", "_hook"];
private _hp = getPosATL _hook;
(format ["E hook at %1 (heli %2)", _hp, getPosATL _heli]) call MPS_log;
// casualty 1 onto a SKED that lies 2.6 m from the hook, out from the door
private _outV = (getPosATL _hook) vectorDiff (getPosATL _heli); _outV set [2, 0]; _outV = vectorNormalized _outV;
private _skP = _hp vectorAdd (_outV vectorMultiply 2.6); _skP set [2, 0];
["params ['_u', '_p']; _u setPosATL (_p vectorAdd [1.2, 0, 0]); true", [_pat, _skP]] call MPS_srv;
sleep 3;
private _sk = ["ACME_SKED_Open", _skP, (_outV select 0) atan2 (_outV select 1)] call MPS_mk;
sleep 2;
[_pat] call MPS_side; sleep 0.5;
[player, _sk, _pat] call acme_sked_fnc_strapNearest;
[{typeOf (MPX_pat getVariable ["acme_sked_litter", objNull]) == "ACME_SKED_Wrapped"}, 25] call MPS_wait;
sleep 6;
private _b = [_pat, objNull] call MPS_litterOf;
[_b, [-4, -4, 3]] call MPS_camNear;
["E1rig", [_b, _pat, _hook, _heli]] call MPS_set;
player setPosATL (_b modelToWorld [0, -1.1, 0]);
[player, "rigSlings", _b] call acme_sked_fnc_request; sleep 2;
private _near = [_b] call acme_sked_fnc_hoistNear;
(format ["E rigged %1, hook distance %2, offered %3", _b getVariable ["acme_hoistRigged", false], (_b distance _hook) toFixed 2, _near isEqualTo _hook]) call MPS_log;
[player, "hookSlings", _b, _hook] call acme_sked_fnc_request;
private _tH = time;
private _linked = [{(_b getVariable ["acme_hoistHook", objNull]) isEqualTo _hook}, 14] call MPS_wait;
(format ["E1 clip took %1 s (reach, brace, grip, latch)", (time - _tH) toFixed 1]) call MPS_log;
sleep 2;
["E1 hook clips from ~3 m", _linked, format ["hook %1 m from the SKED, offered %2, clipped %3, pose %4", (_b distance _hook) toFixed 2, _near isEqualTo _hook, _linked, _b getVariable ["acme_hoistVisual", ""]]] call MPS_case;
[_b, _side, [0, 0, 0.2], "E1: SKED on the hook", [_pat]] call MPS_lookAt;
// winch up (on the server, where the aircraft and its rope are)
private _h0 = getPosWorld _heli;
MPS_hmax = 0; MPS_hv = 0; MPS_hOn = true;
[_heli, _h0] spawn {params ["_h", "_p0"]; while {MPS_hOn} do {MPS_hmax = MPS_hmax max ((getPosWorld _h) distance _p0); MPS_hv = MPS_hv max (vectorMagnitude velocity _h); sleep 0.05}};
["E2winch", [_b, _pat, _hook, _heli]] call MPS_set;
["params ['_r', '_hl']; ropeUnwind [_r, 1.5, 1.0]; _hl awake true; true", [_rope, _helper]] call MPS_srv;
private _inC = [{(attachedTo (MPX_pat getVariable ["acme_sked_litter", objNull])) isEqualTo MPX_heli || {!isNull objectParent MPX_pat}}, 40] call MPS_wait;
sleep 8;
MPS_hOn = false;
_b = [_pat, _b] call MPS_litterOf;
["E2 winched into the aircraft", _inC && {MPS_hmax < 0.3} && {MPS_hv < 1},
    format ["in %1 (SKED on %2, casualty in %3), aircraft moved %4 m, top speed %5 m/s, rope %6", _inC, typeOf attachedTo _b, typeOf objectParent _pat, MPS_hmax toFixed 2, MPS_hv toFixed 2, ropeLength _rope]] call MPS_case;
[_heli, [6, 6, 3], [0, 0, 1], "E2: SKED taken in", [_pat]] call MPS_lookAt;
// unload: the aircraft set down first (it hung at 14 m with its simulation off, a hover the hoist can work from)
["params ['_h']; detach _h; _h setPosATL [(getPosATL _h) select 0, (getPosATL _h) select 1, 0]; true", [_heli]] call MPS_srv;
sleep 5;
["E3unload", [_b, _pat, _heli]] call MPS_set;
player setPosATL (_heli modelToWorld [2.5, 0.5, 0]);
sleep 1;
(format ["E3 before: casualty in %1, SKED %2 on %3, stowed %4", typeOf objectParent _pat, _b, typeOf attachedTo _b, _pat getVariable ["acme_sked_stowed", false]]) call MPS_log;
// (in a seat with his SKED stowed, hoist cabin case 2: ACE's Unload patient; on the floor or at the door: Unload litter)
if (!isNull objectParent _pat) then {[player, _pat] call ace_medical_treatment_fnc_unloadUnit} else {[player, _b, _heli, false] call acme_sked_fnc_vehicleLitter};
private _outOk = [{isNull attachedTo (MPX_pat getVariable ["acme_sked_litter", objNull]) && {isNull objectParent MPX_pat}}, 15] call MPS_wait;
sleep 5;
_b = [_pat, _b] call MPS_litterOf;
["E3 unload", _outOk && {((getPosATL _b) select 2) < 0.4} && {(attachedTo _pat) isEqualTo _b}, format ["out %1, SKED ATL %2 on '%3', casualty on %4", _outOk, ((getPosATL _b) select 2) toFixed 2, typeOf attachedTo _b, typeOf attachedTo _pat]] call MPS_case;
[_b, _side, [0, 0, 0.2], "E3: unloaded", [_pat]] call MPS_lookAt;
["DONE", []] call MPS_set;
sleep 3;
"DONE" call MPS_log;
