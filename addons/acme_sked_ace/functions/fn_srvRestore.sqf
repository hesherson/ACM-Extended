/*
 * Server: a casualty stowed in a vehicle with their SKED has been unloaded. Restore the same litter type regardless of consciousness.
 * If restoring fails, release the equipment and return ACE drag and carry.
 * Arguments: 0: casualty.
 */
params ["_patient"];
if (!isServer || {!(_patient getVariable ["acme_sked_stowed", false])}) exitWith {};
if (!isNull objectParent _patient) exitWith {};
private _class = _patient getVariable ["acme_sked_stowedOpen", "ACME_SKED_Open"];
_patient setVariable ["acme_sked_stowedOpen", nil, true];
_patient setVariable ["acme_sked_stowed", nil, true];
acme_sked_stowedList = acme_sked_stowedList select {(_x select 0) isNotEqualTo _patient};
["unloaded", objNull, _patient, [_class]] call acme_sked_fnc_traceTransport;
private _giveBack = {
    params ["_patient"];
    [_patient, "hpmkSwap", [_patient, false]] call acme_sked_fnc_sendLocal;
    [_patient] call acme_sked_fnc_srvDragOn;
    // His kit too (ACE's "Carry Patient" out of the vehicle: he hangs on the medic, so no litter takes him). Not in the
    // medic's arms, where dressing him ends the carry pose: once he is put down. On another litter by then, he gets it when
    // he is unstrapped from that. (Until 2026-12-24 he never got it back.)
    [{
        params ["_p"];
        isNull _p || {!isNull objectParent _p} || {!isNull (_p getVariable ["acme_sked_litter", objNull])}
            || {isNull attachedTo _p && {isNull (_p getVariable ["ace_common_owner", objNull])}}
    }, {
        params ["_p"];
        [_p, "cotSeatGear", [_p]] call acme_sked_fnc_sendLocal;
    }, [_patient]] call CBA_fnc_waitUntilAndExecute;
};
// Lay the SKED along the body: head end toward the head, its casualty point under the chest. If the body
// gives no clear direction (head over pelvis), use the unit's own.
private _headW = _patient modelToWorldVisual ([_patient, "head"] call acme_sked_fnc_selPos);
private _pelW = _patient modelToWorldVisual ([_patient, "pelvis"] call acme_sked_fnc_selPos);
private _dir = if ((_pelW distance2D _headW) > 0.3) then {_pelW getDir _headW} else {getDir _patient};
private _chest = _pelW vectorAdd ((_headW vectorDiff _pelW) vectorMultiply 0.6);
private _pos = _chest vectorDiff [0.40 * sin _dir, 0.40 * cos _dir, 0];
private _open = [_class, _pos, _dir] call acme_sked_fnc_place;
if (isNull ([objNull, _patient, _open, true] call acme_sked_fnc_srvLoad)) then {
    [_patient] call _giveBack;
};
