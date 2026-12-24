/*
 * B445: a SKED hoisted up to a helicopter's rescue hoist goes inside the aircraft before it reaches the fuselage
 * ("the SKED when hoisted up needs to be able to go inside of the helicopter. currently when fully hoisted up, it
 * glitches the helicopter out and flings it", mavis 2026-12-13).
 *
 * Why it flung the aircraft: the loaded SKED hangs from the cable end, a PhysX body tied to the aircraft by the rope
 * (fn_hoistLink.sqf). Taken up the last two metres, the 2.4 m board with the casualty on it is pulled into the
 * fuselage, and PhysX pushes the two apart with all the rope's strength. A litter fixed on the aircraft itself (on its
 * cabin floor, fn_srvVehicleLitter.sqf) never collides with it.
 *
 * So the server takes it off the hook while it still hangs clear under the aircraft (fn_hoistLink.sqf calls this
 * once the hook is within acme_sked_hoistCabinReach of the hoist boom), and puts it, in this order:
 *  1. on the cabin floor, in the first free place with room for it (fn_vehicleLitterSpot.sqf), as "Load into
 *     vehicle" does with a Talon II; "Unload litter" takes it out again once the aircraft is down;
 *  2. with no room on the floor: the casualty into a free seat, the SKED stowed with him, as "Load into vehicle" does
 *     with a SKED;
 *  3. with neither: fixed at the door where it hangs, on the aircraft, so it cannot strike it; "Unload litter" sets it
 *     down beside the aircraft once it has landed.
 * Nothing is made on a player's machine (BattlEye), and nothing runs per frame after this.
 * Arguments: 0: SKED, 1: hook, 2: helicopter. Returns: true if it was taken off the hook.
 */
params ["_litter", "_hook", "_heli"];
if (!isServer || {isNull _litter} || {isNull _heli} || {!alive _heli}) exitWith {false};
private _patient = _litter getVariable ["acme_sked_patient", objNull];
private _tell = {
    params ["_text"];
    private _who = (crew _heli) select {isPlayer _x};
    if (_who isNotEqualTo []) then {["ace_common_displayText", [_text, 3], _who] call CBA_fnc_targetEvent;};
};
// 1. the cabin floor (the free place is looked for before it leaves the hook: off the hook, it is fixed in the same
// frame, so it never falls)
private _spot = [_heli, _litter, true] call acme_sked_fnc_vehicleLitterSpot;
if (_spot isNotEqualTo []) exitWith {
    [_litter, objNull] call acme_sked_fnc_hoistLink;
    [objNull, _litter, _heli, true, true] call acme_sked_fnc_srvVehicleLitter;
    ["hoist into cabin", _litter, objNull, [typeOf _heli, _spot]] call acme_sked_fnc_traceTransport;
    ["SKED taken into the cabin"] call _tell;
    true
};
// 2. and 3.: off the hook, fixed on the aircraft where it hangs now
private _offset = _heli worldToModel (ASLToAGL getPosWorld _litter);
private _dir = _heli vectorWorldToModel vectorDir _litter;
private _up = _heli vectorWorldToModel vectorUp _litter;
[_litter, objNull] call acme_sked_fnc_hoistLink;
_litter attachTo [_heli, _offset];
["acme_sked_turnAttached", [_litter, _dir, _up], _litter] call CBA_fnc_targetEvent;
_litter setVariable ["acme_sked_inVehicle", _heli, true];
acme_sked_vehicleLitters pushBackUnique _litter;
if (!isNull _patient) then {
    [{[_this select 0, "reattach", _this] call acme_sked_fnc_sendLocal}, [_patient, _litter], 0.2] call CBA_fnc_waitAndExecute;
};
if (!isNull _patient && {alive _patient} && {_heli in ([_patient, 15] call ace_common_fnc_nearestVehiclesFreeSeat)}) exitWith {
    private _caller = effectiveCommander _heli;
    if (isNull _caller) then {_caller = _patient;};
    [_patient, "vehicle"] call acme_sked_fnc_moveStart;
    // (in the seat, the SKED is stowed with him: XEH_postInit.sqf GetInMan, fn_srvStow.sqf; no seat after all:
    // fn_loadLocal.sqf puts him back on the SKED, which stays fixed at the door, as in 3.)
    [_patient, "loadLocal", [_patient, _heli, _caller, _litter]] call acme_sked_fnc_sendLocal;
    ["hoist into seat", _litter, objNull, [typeOf _heli]] call acme_sked_fnc_traceTransport;
    ["Casualty taken into the cabin"] call _tell;
    true
};
["hoist held at door", _litter, objNull, [typeOf _heli, _offset]] call acme_sked_fnc_traceTransport;
["No room in the cabin: the SKED is held at the door. Land to unload it."] call _tell;
true
