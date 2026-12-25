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
private _pole = _patient getVariable ["acme_sked_stowedPole", []];
_patient setVariable ["acme_sked_stowedPole", nil];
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
private _litter = [objNull, _patient, _open, true] call acme_sked_fnc_srvLoad;
if (isNull _litter) exitWith {[_patient] call _giveBack;};
// B451: the IV pole his Talon had before the ride (fn_srvStow.sqf), as high as it was, and the bags that still run go
// back on it once he lies on the litter here too. One that is dry, changed or held up by hand is left as it is.
if (_pole isEqualTo []) exitWith {};
_pole params ["_step", "_lines"];
[_litter, "restore", objNull, objNull, [_step]] call acme_sked_fnc_talonPole;
if (_lines isEqualTo []) exitWith {};
[{
    params ["_patient", "_litter"];
    isNull _patient || {isNull _litter} || {(attachedTo _patient) isEqualTo _litter} || {(_patient getVariable ["acme_sked_freeOn", objNull]) isEqualTo _litter}
}, {
    [{
        params ["_patient", "_litter", "_lines"];
        private _stand = _litter getVariable ["acme_talon_pole", objNull];
        if (isNull _patient || {isNull _stand} || {(_patient getVariable ["acme_sked_litter", objNull]) isNotEqualTo _litter}) exitWith {};
        {
            _x params ["_part", "_line"];
            ["request", [_stand, _patient, true, objNull, _part, _line, "", true]] call ACME_fnc_ivStandServer;
        } forEach _lines;
    }, _this, 1] call CBA_fnc_waitAndExecute;
// (he can lie loose for 9 s first, when he passed out just before: acme_sked_fallUntil, fn_attachLocal.sqf)
}, [_patient, _litter, _lines], 30] call CBA_fnc_waitUntilAndExecute;
