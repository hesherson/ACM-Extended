/*
 * Server: strapping a casualty in was broken off. The litter is free for others again, the casualty lies on his own
 * and straps that were already closed over him are open.
 * Arguments: 0: medic (may be null when he left), 1: casualty, 2: litter, 3: only this claim <ARRAY> (default: any of his).
 */
params ["_medic", "_target", "_litter", ["_claim", []]];
if (!isServer || {isNull _litter}) exitWith {};
private _now = _litter getVariable ["acme_sked_placer", []];
if (_now isEqualTo [] || {_claim isEqualTo [] && {(_now select 0) isNotEqualTo _medic}} || {_claim isNotEqualTo [] && {(_claim select 1) != (_now select 1)}}) exitWith {};
_litter setVariable ["acme_sked_placer", nil, true];
if (isNull attachedTo _litter) then {_litter setVariable ["ace_cargo_canLoad", nil, true];};
// (a casualty who was deleted or left the game meanwhile: the straps over him are open again all the same)
if (!isNull _target && {(_target getVariable ["acme_sked_placing", objNull]) isNotEqualTo _litter}) exitWith {};
_target setVariable ["acme_sked_placing", nil, true];
[_target, "placeAbort", [_target, _litter]] call acme_sked_fnc_sendLocal;
// straps that were closed over the casualty meanwhile are open again
_litter setVariable ["acme_strap_stage", (_litter getVariable ["acme_strap_stage", 0]) + 1];
[_litter, false, 0] call acme_sked_fnc_strapArcs;
