/*
 * Where he is local: a casualty held free on a still litter (fn_freeHold.sqf) is attached to it again, at once.
 * Arguments: 0: casualty, 1: litter (may be null: then he is only let go of).
 */
params ["_patient", ["_litter", objNull]];
if (isNull _patient) exitWith {ACME_sked_freeHeld = ACME_sked_freeHeld - [objNull];};
ACME_sked_freeHeld = ACME_sked_freeHeld - [_patient, objNull];
if (isNull (_patient getVariable ["acme_sked_freeOn", objNull])) exitWith {};
_patient setVariable ["acme_sked_freeOn", nil, true];
_patient setVariable ["acme_sked_freeHold", nil];
if (!local _patient) exitWith {};
if (!isNull _litter && {(_patient getVariable ["acme_sked_litter", objNull]) isEqualTo _litter}) then {
    // put him where the litter says first, so the attach starts from his place on it, not where he was held
    [_patient, _litter, true] call acme_sked_fnc_reattach;
};
["patient held free: released", _litter, _patient, [attachedTo _patient]] call acme_sked_fnc_traceTransport;
