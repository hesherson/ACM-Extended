/*
 * A casualty on an anchor of his own beside a still litter (fn_freeHold.sqf) is attached to the litter again and
 * the anchor is deleted. On his own machine that is done at once. The server, which puts him back before a litter
 * request is carried out (fn_request.sqf), tells his machine, ahead of whatever the request then sends it. Any
 * other machine only forgets that it held him.
 * Arguments: 0: casualty, 1: litter (null: he is only let go of, whatever took him off the litter places him).
 */
params ["_patient", ["_litter", objNull]];
if (isNull _patient) exitWith {ACME_sked_freeHeld = ACME_sked_freeHeld - [objNull];};
ACME_sked_freeHeld = ACME_sked_freeHeld - [_patient, objNull];
private _anchor = _patient getVariable ["acme_sked_freeAnchor", objNull];
_patient setVariable ["acme_sked_freeHold", nil];
_patient setVariable ["acme_sked_freeAnchor", nil];
// (the anchor another machine made, the one he was local to before: what he hangs on names him)
if (isNull _anchor) then {
    private _at = attachedTo _patient;
    if (!isNull _at && {(_at getVariable ["acme_sked_freeFor", objNull]) isEqualTo _patient}) then {_anchor = _at;};
};
// (a deleted litter reads as null here: the anchor still says he is held)
if (isNull (_patient getVariable ["acme_sked_freeOn", objNull]) && {isNull _anchor}) exitWith {};
if (!local _patient) exitWith {
    if (isServer) then {[_patient, "freeRelease", [_patient, _litter]] call acme_sked_fnc_sendLocal;};
};
_patient setVariable ["acme_sked_freeOn", nil, true];
// from the litter's own record of his place, not from where the anchor stands
if (!isNull _litter && {(_patient getVariable ["acme_sked_litter", objNull]) isEqualTo _litter}) then {
    [_patient, _litter, true] call acme_sked_fnc_reattach;
};
// (off the litter, or it is gone: he must not hang on a deleted anchor)
if (!isNull _anchor && {(attachedTo _patient) isEqualTo _anchor}) then {detach _patient;};
if (!isNull _anchor) then {deleteVehicle _anchor;};
["patient off his anchor", _litter, _patient, [attachedTo _patient]] call acme_sked_fnc_traceTransport;
