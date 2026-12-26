// ======== F: hoist slings: when they are offered, what is refused meanwhile, helicopters without the Hatchet hoist ========
// The mod clips only to the Hatchet UH-60's own hoist (vtx_hook). There is no hoisting on ACE fast ropes in it: with a vanilla
// helicopter the test shows that the entry stays away. The clip and lift part needs the Hatchet pack (-ExtraMods).
LFT_F0 = 0 call LFT_pat; LFT_F1 = 1 call LFT_pat;
LFT_F_hatchet = isClass (configFile >> "CfgVehicles" >> "vtx_MH60M") && {!isNil "vtx_uh60_hoist_fnc_deployHook"};
if (LFT_F_hatchet) then {
    ["server", {
        params ["_p"];
        LFT_heli = createVehicle ["vtx_MH60M", _p, [], 0, "NONE"]; LFT_heli setDir 0; LFT_heli setPosATL (_p vectorAdd [0, 0, 14]);
        // (held up by a fixed point: with its simulation off the hook stayed at the winch on the players' machines and lay on the ground only for the server)
        private _peg = createVehicle ["Land_HelipadEmpty_F", _p, [], 0, "CAN_COLLIDE"]; _peg setPosATL _p; LFT_heli attachTo [_peg, [0, 0, 14]]; publicVariable "LFT_heli";
        [] spawn {
            sleep 3; LFT_heli animateSource ["hoist_hide", 0, true]; LFT_heli animateSource ["hoist_hook_hide", 0, true]; sleep 1;
            private _can = [LFT_heli] call vtx_uh60_hoist_fnc_canDeployHook;
            if (_can isEqualTo true) then {[LFT_heli] call vtx_uh60_hoist_fnc_deployHook; sleep 2; [LFT_heli] call vtx_uh60_hoist_fnc_lowerHookToGround};
            LFT_hoistAt = [serverTime, _can]; publicVariable "LFT_hoistAt";
        }; true
    }, [LFT_station vectorAdd [35, 45, 0]]] call LFT_on;
};
LFT_F_parts = {["server", {params ["_o"]; LFT_S_parts = +(_o getVariable ["acme_hoistParts", []]); {!isNull _x} count LFT_S_parts}, [_this]] call LFT_on};
LFT_F_left = {["server", {{!isNull _x} count LFT_S_parts}] call LFT_on};
["slings on and off", {
    private _o = ["ACME_SKED_Open", LFT_F0] call LFT_beside; private _o1 = ["ACME_SKED_Open", LFT_F1] call LFT_beside; sleep 1.5;
    LFT_Fo = [LFT_F0, _o] call LFT_quick; LFT_Fo1 = [LFT_F1, _o1] call LFT_quick; sleep 2.5;
    [LFT_Fo, 0.9, 0] call LFT_at; sleep 0.4;
    ["straps on the SKED before the slings", format ["%1 straps", {!isNull _x} count (LFT_Fo getVariable ["acme_strap_arcs", []])]] call LFT_info;
    ["before the slings", LFT_Fo, ["acme_rigHorizontal"], ["acme_hoistSlings", "acme_hookHorizontal", "acme_unrigHorizontal", "acme_unhookHorizontal"]] call LFT_must;
    [LFT_Fo, "acme_rigHorizontal"] call LFT_act;
    ["attach the slings", [{LFT_Fo getVariable ["acme_hoistRigged", false]}, 5] call LFT_wait, format ["state '%1'", LFT_Fo getVariable ["acme_hoistVisual", ""]]] call LFT_ok; sleep 2;
    private _n = LFT_Fo call LFT_F_parts;
    ["slings attached", LFT_Fo, ["acme_hoistSlings", "acme_unrigHorizontal", "acme_sked_unstrapObj"], ["acme_rigHorizontal", "acme_hookHorizontal", "acme_unhookHorizontal", "acme_drag_strap", "acme_sked_towHandle", "acme_sked_side0", "acme_sked_side1", "acme_sked_takeHandle"]] call LFT_must;
    ["slings attached", LFT_Fo, LFT_F0] call LFT_look;
    [LFT_Fo] call LFT_atTow; sleep 0.4;
    {[player, _x, LFT_Fo] call acme_sked_fnc_request} forEach ["dragBegin", "takeSideL", "takeSideR", "takeHandle", "unhookSlings", "rigSlings"]; sleep 1.5;
    ["tow, sides and handles are refused with the slings on", [] call LFT_free && {isNull (LFT_Fo getVariable ["acme_drag_by", objNull])} && {LFT_Fo getVariable ["acme_hoistRigged", false]}, ""] call LFT_ok;
    [LFT_Fo, 0.9, 0] call LFT_at; sleep 0.4;
    [LFT_Fo, "acme_unrigHorizontal"] call LFT_act;
    ["put the slings away", [{!(LFT_Fo getVariable ["acme_hoistRigged", false])}, 5] call LFT_wait && {sleep 1; (call LFT_F_left) isEqualTo 0}, format ["%1 parts before, %2 left", _n, call LFT_F_left]] call LFT_ok;
    ["after the slings", LFT_Fo, ["acme_rigHorizontal", "acme_sked_side0"], ["acme_hoistSlings"]] call LFT_must;
}, 65] call LFT_step;
["a vanilla helicopter and ACE fast ropes", {
    [LFT_Fo, "acme_rigHorizontal"] call LFT_act; [{LFT_Fo getVariable ["acme_hoistRigged", false]}, 5] call LFT_wait;
    private _a = getPosATL LFT_Fo;
    private _r = ["server", {
        params ["_a"];
        private _out = [];
        LFT_fly = createVehicle ["B_Heli_Transport_01_F", [_a select 0, (_a select 1) + 12, 0], [], 0, "CAN_COLLIDE"]; LFT_fly allowDamage false; LFT_fly setDir 0;
        _out pushBack typeOf LFT_fly;
        if (!isNil "ace_fastroping_fnc_equipFRIES") then {[LFT_fly] call ace_fastroping_fnc_equipFRIES; _out pushBack "FRIES fitted"};
        LFT_S_ropes = [];
        // the things a deployed ACE fast rope ends in, laid beside the SKED's carabiner
        {if (isClass (configFile >> "CfgVehicles" >> _x)) then {private _h = createVehicle [_x, [_a select 0, (_a select 1) + 0.5, 1], [], 0, "CAN_COLLIDE"]; _h enableSimulationGlobal false; LFT_S_ropes pushBack _h; _out pushBack _x}} forEach ["ace_fastroping_helper"];
        LFT_ropeEnds = LFT_S_ropes; publicVariable "LFT_ropeEnds"; publicVariable "LFT_fly";
        _out
    }, [_a]] call LFT_on;
    sleep 2.5; [LFT_Fo, 0.9, 0] call LFT_at; sleep 0.4;
    ["near a vanilla helicopter and ACE rope ends", LFT_Fo, ["acme_unrigHorizontal"], ["acme_hookHorizontal", "acme_unhookHorizontal"]] call LFT_must;
    ["what stood there", str _r] call LFT_info;
    {[player, "hookSlings", LFT_Fo, _x] call acme_sked_fnc_request} forEach ((missionNamespace getVariable ["LFT_ropeEnds", []]) + [LFT_fly]); sleep 1.5;
    ["clipping to them by request is refused", isNull (LFT_Fo getVariable ["acme_hoistHook", objNull]) && {(LFT_Fo getVariable ["acme_slingWork", []]) isEqualTo []}, ""] call LFT_ok;
    private _sling = ["server", {params ["_o"]; [LFT_fly canSlingLoad _o, LFT_fly setSlingLoad _o]}, [LFT_Fo]] call LFT_on; sleep 1.5;
    ["the game's own sling load does not take a SKED", (_sling param [0, true]) isEqualTo false && {isNull attachedTo LFT_Fo} && {[LFT_F0, LFT_Fo] call LFT_strapped}, str _sling] call LFT_ok;
    // seated with the slings on: nothing of them may stay behind
    private _n = LFT_Fo call LFT_F_parts;
    ["server", {params ["_a"]; {deleteVehicle _x} forEach LFT_S_ropes; LFT_fly setPosATL [(_a select 0) + 4.5, _a select 1, 0]; true}, [_a]] call LFT_on; sleep 2;
    ["seated with the slings on", LFT_Fo, LFT_fly, "seat", false] call LFT_transfer;
    ["seated with the slings on: he sits in the helicopter", [{(objectParent LFT_F0) isEqualTo LFT_fly}, 6] call LFT_wait, typeOf objectParent LFT_F0] call LFT_ok; sleep 2;
    ["no sling is left on the ground", (call LFT_F_left) isEqualTo 0, format ["%1 parts before, %2 left", _n, call LFT_F_left]] call LFT_ok;
    ["seated", objNull, LFT_F0, 0.3] call LFT_snap;
    [player, LFT_F0] call ace_medical_treatment_fnc_unloadUnit;
    [{!isNull ([LFT_F0] call LFT_litter)}, 10] call LFT_wait; sleep 2;
    LFT_Fo = [LFT_F0] call LFT_litter;
    ["unloaded again: no slings on the SKED", !isNull LFT_Fo && {!(LFT_Fo getVariable ["acme_hoistRigged", false])}, LFT_Fo call LFT_name] call LFT_ok;
    ["server", {deleteVehicle LFT_fly; true}] call LFT_on;
}, 60] call LFT_step;
["unstrapped with the slings on", {
    [LFT_Fo1, 0.9, 0] call LFT_at; sleep 0.4;
    [LFT_Fo1, "acme_rigHorizontal"] call LFT_act; [{LFT_Fo1 getVariable ["acme_hoistRigged", false]}, 5] call LFT_wait; sleep 1.5;
    private _n = LFT_Fo1 call LFT_F_parts;
    [LFT_Fo1, "acme_sked_unstrapObj"] call LFT_act; [14] call LFT_bar; [{isNull ([LFT_F1] call LFT_litter)}, 5] call LFT_wait; sleep 2;
    private _o = (nearestObjects [LFT_F1, ["ACME_SKED_Open"], 5]) param [0, objNull];
    ["unstrapping takes the slings with it", isNull ([LFT_F1] call LFT_litter) && {(call LFT_F_left) isEqualTo 0} && {!(_o getVariable ["acme_hoistRigged", false])}, format ["%1 parts before, %2 left", _n, call LFT_F_left]] call LFT_ok;
    ["unstrapped from the slings", _o, LFT_F1] call LFT_snap;
}, 35] call LFT_step;
if (!LFT_F_hatchet) exitWith {
    {[_x, "the Hatchet H-60 pack is not loaded: run block F with -ExtraMods (see the run commands)"] call LFT_no} forEach ["clip offered only near the lowered hook", "walking away stops the clipping", "clip and unclip on the ground",
        "nothing can be undone on the hook", "hanging on the hoist", "care on the hook", "wrong orders while it hangs", "helicopter destroyed with the SKED on the hook"];
};
["the hoist: clip, break off, unclip", {
    if !([{!isNil "LFT_hoistAt"}, 40] call LFT_wait) exitWith {["the hook comes down", false, "no answer from the server"] call LFT_ok};
    [{serverTime - (LFT_hoistAt select 0) > 15}, 16] call LFT_wait;
    private _vars = LFT_heli getVariable ["vtx_uh60_hoist_vars", []];
    if !(["the hook comes down", count _vars == 3 && {!isNull (_vars select 2)}, str (_vars apply {typeOf _x})] call LFT_ok) exitWith {};
    LFT_Fhook = _vars select 2;
    private _out = (getPosATL LFT_Fhook) vectorDiff (getPosATL LFT_heli); _out set [2, 0]; _out = vectorNormalized _out;
    private _p = (getPosATL LFT_Fhook) vectorAdd (_out vectorMultiply 2.6); _p set [2, 0];
    {if (_x in LFT_machines) then {[_x, {params ["_a"]; [_a, 0] call LFT_put; true}, [_p vectorAdd ([[-6, -5, 0], [-6, -7, 0]] select (_x == "helper"))]] call LFT_on}} forEach ["helper", "watch"];
    // the strapped SKED is set down there
    [LFT_Fo, _p, (_out select 0) atan2 (_out select 1)] call LFT_moveTo; sleep 1;
    [LFT_Fo, 0.95, -0.6] call LFT_at; sleep 1.5;
    ["by the lowered hook, no slings", LFT_Fo, ["acme_rigHorizontal"], ["acme_hookHorizontal"]] call LFT_must;
    [LFT_Fo, "acme_rigHorizontal"] call LFT_act; [{LFT_Fo getVariable ["acme_hoistRigged", false]}, 5] call LFT_wait; sleep 1.5;
    private _pin = LFT_Fo modelToWorld (getArray (configFile >> "ACME_HoistPaths" >> "restPin")); private _rig = LFT_heli getVariable ["vtx_uh60_hoist_vars", []];
    ["the hook", format ["%1 m from the clip's place (allowed %2), at %3, SKED at %4; found by the mod: %5; heli of the hook %6, rope %7, kept for %8, somebody on it %9, crew %10, all hooks around %11", (_pin distance LFT_Fhook) toFixed 2, missionNamespace getVariable ["acme_sked_hoistHookRadius", 3],
        getPosATL LFT_Fhook, getPosATL LFT_Fo, ([LFT_Fo] call acme_sked_fnc_hoistNear) call LFT_name, (LFT_Fhook getVariable ["vtx_uh60_hoist_heli", objNull]) call LFT_name, _rig param [0, objNull], (LFT_Fhook getVariable ["acme_slingReserved", objNull]) call LFT_name,
        LFT_Fhook getVariable ["vtx_attachedUnit", objNull], crew LFT_Fhook, (nearestObjects [_pin, [], 6] select {"hook" in toLowerANSI typeOf _x}) apply {[typeOf _x, (_x distance _pin) toFixed 2]}]] call LFT_info;
    ["clip offered only near the lowered hook", LFT_Fo, ["acme_hookHorizontal", "acme_unrigHorizontal"], ["acme_unhookHorizontal"]] call LFT_must;
    [LFT_Fo, 0, -1.1] call LFT_at; sleep 0.4;
    [LFT_Fo, "acme_hookHorizontal"] call LFT_act; sleep 1.8;
    private _was = (LFT_Fo getVariable ["acme_slingWork", []]) isNotEqualTo [];
    [(getPosASL player) vectorAdd (_out vectorMultiply 7), 0] call LFT_put; sleep 3;
    ["walking away stops the clipping", _was && {(LFT_Fo getVariable ["acme_slingWork", []]) isEqualTo []} && {isNull (LFT_Fo getVariable ["acme_hoistHook", objNull])} && {(LFT_Fo getVariable ["acme_hoistVisual", ""]) == "staged"} && {isNull (LFT_Fhook getVariable ["acme_slingReserved", objNull])},
        format ["it was under way %1, state '%2', hook kept for %3", _was, LFT_Fo getVariable ["acme_hoistVisual", ""], (LFT_Fhook getVariable ["acme_slingReserved", objNull]) call LFT_name]] call LFT_ok;
    [LFT_Fo, 0, -1.1] call LFT_at; sleep 0.4;
    [LFT_Fo, "acme_hookHorizontal"] call LFT_act;
    ["clip and unclip on the ground: clipped", [{(LFT_Fo getVariable ["acme_hoistHook", objNull]) isEqualTo LFT_Fhook}, 14] call LFT_wait, ""] call LFT_ok; sleep 1.5;
    ["on the hook, still on the ground", LFT_Fo, ["acme_unhookHorizontal"], ["acme_unrigHorizontal", "acme_hookHorizontal", "acme_sked_unstrapObj", "acme_sked_transfer", "acme_sked_side0", "acme_drag_strap", "acme_sked_takeHandle"]] call LFT_must;
    {[player, _x, LFT_Fo] call acme_sked_fnc_request} forEach ["unrigSlings", "unstrap", "dragBegin", "takeSideL", "takeHandle"]; sleep 1.2;
    ["nothing can be undone on the hook", [LFT_F0, LFT_Fo] call LFT_strapped && {LFT_Fo getVariable ["acme_hoistRigged", false]} && {[] call LFT_free}, ""] call LFT_ok;
    ["on the hook", LFT_Fo, LFT_F0, 0.25] call LFT_look;
    [LFT_Fo, "acme_unhookHorizontal"] call LFT_act;
    ["clip and unclip on the ground: unclipped", [{isNull (LFT_Fo getVariable ["acme_hoistHook", objNull])}, 5] call LFT_wait && {isNull attachedTo LFT_Fo}, ""] call LFT_ok; sleep 1.5;
    [LFT_Fo, 0, -1.1] call LFT_at; sleep 0.4;
    [LFT_Fo, "acme_hookHorizontal"] call LFT_act;
    ["clipped again", [{(LFT_Fo getVariable ["acme_hoistHook", objNull]) isEqualTo LFT_Fhook}, 14] call LFT_wait, ""] call LFT_ok;
}, 100] call LFT_step;
["the hoist: up, and the helicopter is destroyed", {
    if (isNil "LFT_Fhook" || {(LFT_Fo getVariable ["acme_hoistHook", objNull]) isNotEqualTo LFT_Fhook}) exitWith {{[_x, "it was not clipped"] call LFT_no} forEach ["hanging on the hoist", "wrong orders while it hangs", "helicopter destroyed with the SKED on the hook"]};
    ["server", {private _v = LFT_heli getVariable ["vtx_uh60_hoist_vars", []]; ropeUnwind [_v select 0, 1.0, 6]; (_v select 1) awake true; true}] call LFT_on;
    private _up = [{((getPosATL LFT_Fo) select 2) > 2}, 25] call LFT_wait;
    ["hanging on the hoist", _up && {[LFT_F0, LFT_Fo] call LFT_strapped}, format ["height %1, on '%2', the casualty on '%3'", ((getPosATL LFT_Fo) select 2) toFixed 1, typeOf attachedTo LFT_Fo, typeOf attachedTo LFT_F0]] call LFT_ok;
    // compared once the winch has stopped: a rope that still runs is up to half a metre further on another machine
    LFT_FwasAt = -9; private _still = [{private _z = (getPosATL LFT_Fo) select 2; sleep 0.5; private _s = abs (((getPosATL LFT_Fo) select 2) - _z) < 0.02; if (_s) then {if (LFT_FwasAt < 0) then {LFT_FwasAt = time}} else {LFT_FwasAt = -9}; _s && {time - LFT_FwasAt > 1.5}}, 25] call LFT_wait;
    ["the winch has stopped", format ["%1, height %2", _still, ((getPosATL LFT_Fo) select 2) toFixed 2]] call LFT_info;
    ["hanging on the hoist", LFT_Fo, LFT_F0, 0.6] call LFT_snap;
    if (LFT_hasWatch) then {["care on the hook", format ["the medic on the ground below: %1", ["watch", {params ["_o", "_p"]; private _a = getPosASL _o; [_a vectorAdd [1, 0, 0], 270] call LFT_put; sleep 0.5; [_p, false] call LFT_M_care}, [LFT_Fo, LFT_F0], 25] call LFT_on]] call LFT_info};
    private _under = getPosASL LFT_Fo; [_under vectorAdd [-1.2, 0, 0], 90] call LFT_put; sleep 0.4;
    ["hanging, from below", LFT_Fo, [], ["acme_unhookHorizontal", "acme_unrigHorizontal", "acme_sked_unstrapObj", "acme_sked_side0", "acme_sked_transfer"]] call LFT_must;
    {[player, _x, LFT_Fo] call acme_sked_fnc_request} forEach ["unhookSlings", "unrigSlings", "unstrap", "dragBegin"]; sleep 1.5;
    ["wrong orders while it hangs", [LFT_F0, LFT_Fo] call LFT_strapped && {((getPosATL LFT_Fo) select 2) > 1.2} && {!isNull (LFT_Fo getVariable ["acme_hoistHook", objNull])}, format ["height %1", ((getPosATL LFT_Fo) select 2) toFixed 1]] call LFT_ok;
    [_under vectorAdd [-14, -10, 0], 45] call LFT_put;
    if (LFT_hasWatch) then {["watch", {params ["_a"]; [_a vectorAdd [-14, -14, 0], 45] call LFT_put; true}, [_under]] call LFT_on};
    ["server", {LFT_heli allowDamage true; LFT_heli setDamage 1; true}] call LFT_on;
    private _free = [{isNull (LFT_Fo getVariable ["acme_hoistHook", objNull]) && {isNull attachedTo LFT_Fo} && {((getPosATL LFT_Fo) select 2) < 0.6}}, 15] call LFT_wait; sleep 2;
    ["helicopter destroyed with the SKED on the hook", _free && {[LFT_F0, LFT_Fo] call LFT_strapped} && {(attachedTo LFT_F0) isEqualTo LFT_Fo}, format ["hook %1, on '%2', height %3", (LFT_Fo getVariable ["acme_hoistHook", objNull]) call LFT_name, typeOf attachedTo LFT_Fo, ((getPosATL LFT_Fo) select 2) toFixed 2]] call LFT_ok;
    ["fallen from the hook", LFT_Fo, LFT_F0, 0.3] call LFT_snap;
    [LFT_Fo, 0.9, 0] call LFT_at; sleep 0.5;
    ["after the fall", LFT_Fo, ["acme_sked_unstrapObj"], ["acme_unhookHorizontal"]] call LFT_must;
}, 95] call LFT_step;
