/*
 * Server: lift the SKED. It is attached to the lead rescuer at carry height, square to them (head end the
 * way they face), with its mass made negligible as ACE does for dragging; the other rescuers are attached
 * to the lead at their handles and follow; the casualty is re-attached to the lead.
 * Arguments: 0: lead rescuer, 1: SKED.
 */
params ["_lead", "_litter"];
if (!isServer || {isNull _litter} || {_litter getVariable ["acme_sked_lifted", false]} || {!isNull attachedTo _litter}
    || {!isNull (_litter getVariable ["ace_common_owner", objNull])}) exitWith {};
private _slots = getArray (configOf _litter >> "acmeLitterHandles");
private _bearers = _litter getVariable ["acme_sked_bearers", []];
private _i = _bearers find _lead;
if (_i < 0 || {!([_lead] call acme_sked_fnc_canLift)}) exitWith {};
[_litter, "lift"] call acme_sked_fnc_moveStart;
private _h = _litter selectionPosition [_slots select _i, "Memory"];
private _hold = _lead vectorWorldToModel (_litter vectorModelToWorld _h);
private _facing = _lead vectorWorldToModel (vectorDir _litter);
_facing set [2, 0];
private _z = missionNamespace getVariable ["acme_sked_liftHeight", 0.55];
private _mass = getMass _litter;
if (_mass <= 1) then {_mass = _litter getVariable ["ace_dragging_originalMass", 7]};
_litter setVariable ["acme_sked_mass", _mass, true];
["ace_common_setMass", [_litter, 1e-12]] call CBA_fnc_globalEvent;
private _offset = if (_litter getVariable ["acme_sked_side", false]) then {
    // (by its sides: it stays where it is, beside him, at the same height as by its ends; he stands at his side of it,
    // facing its head, fn_bearerLocal.sqf)
    private _at = _lead worldToModel (ASLToAGL getPosWorld _litter);
    [_at select 0, _at select 1, _z]
} else {
    [-(_hold select 0), -(_hold select 1), _z]
};
_litter setVariable ["acme_sked_lifted", true, true];
_litter setVariable ["acme_sked_lead", _lead, true];
["lifted", _litter, _lead, _bearers] call acme_sked_fnc_traceTransport;
[_lead, "bearerLocal", [_lead, _litter, "lead"]] call acme_sked_fnc_sendLocal;
// B437: it rises to his hands over 0.45 s on every machine (fn_glide.sqf, run on his machine; until B436 it was there
// in one frame, 0.55 m up: measured on a dedicated server). The casualty rides the litter meanwhile (fn_patientRoot.sqf)
// and is fixed on him once it is up.
private _time = missionNamespace getVariable ["acme_sked_liftTime", 0.45];
_litter setVariable ["acme_glideUntil", serverTime + _time + 1.5, true];
// (B442: run here, on the server: a glide run on his machine made objects there that BattlEye kicked him for,
// fn_glideServer.sqf)
[_lead, _litter, ["attach", _lead, _offset, vectorNormalized _facing, [0, 0, 1]], _time] call acme_sked_fnc_glideServer;
private _patient = _litter getVariable ["acme_sked_patient", objNull];
if (!isNull _patient) then {
    [{
        params ["_patient", "_litter"];
        // (once it hangs on him: it is still gliding while the time is not up)
        [{params ["_patient", "_litter"]; isNull _litter || {(_litter getVariable ["acme_glideUntil", -1]) < serverTime}}, {
            params ["_patient", "_litter"];
            if (!isNull _litter && {!isNull _patient}) then {[_patient, "reattach", [_patient, _litter]] call acme_sked_fnc_sendLocal;};
        }, [_patient, _litter], 4, {
            params ["_patient", "_litter"];
            if (!isNull _litter && {!isNull _patient}) then {[_patient, "reattach", [_patient, _litter]] call acme_sked_fnc_sendLocal;};
        }] call CBA_fnc_waitUntilAndExecute;
    }, [_patient, _litter], _time + 0.3] call CBA_fnc_waitAndExecute;
};
