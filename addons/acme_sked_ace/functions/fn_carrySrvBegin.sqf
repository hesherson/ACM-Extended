/*
 * Server: a second rescuer takes the foot end of a litter that is being dragged by its head end.
 * Arguments: 0: rescuer, 1: litter.
 */
params ["_unit", "_litter"];
if (!isServer || {!([_unit, _litter] call acme_sked_fnc_carryCan)}) exitWith {};
[_litter, "carry"] call acme_sked_fnc_moveStart;
// B443c: the foot end comes up to his hands at once, level with the head end (0.4 of his eye height: about 0.65 m), as
// two men carry a litter; at 0 it stayed on the ground until he pressed Page Up four or five times ("it doesn't lift
// the patient on both sides", 2026-12-13). Page Up / Page Down still set it as before.
_litter setVariable ["acme_carry_liftLevel",0.4,true];
_litter setVariable ["acme_carry_rear", _unit, true];
_unit setVariable ["acme_carry_litter", _litter, true];
["foot handle taken", _litter, _unit, []] call acme_sked_fnc_traceTransport;
[_unit, "carryRearLocal", [_unit, _litter]] call acme_sked_fnc_sendLocal;
