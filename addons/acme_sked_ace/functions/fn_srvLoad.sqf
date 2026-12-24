/*
 * Server: strap a casualty into a laid out SKED. The laid out SKED is replaced by the wrapped one at the
 * same place; the casualty is posed and placed in it where they are local; ACE body drag and carry of the
 * casualty are turned off while they are strapped in (the SKED is what is moved). The casualty's own ACE
 * drag and carry state is kept, to give back when they come out.
 * Arguments: 0: rescuer, 1: casualty, 2: laid out SKED.
 * Returns: the wrapped SKED, or objNull if the casualty or the SKED could not be used.
 */
params ["_rescuer", "_patient", "_open", ["_restoring",false], ["_from",objNull]];
if (!isServer) exitWith {objNull};
private _cart = if ([_open] call acme_sked_fnc_carrierParked) then {[_open] call acme_sked_fnc_holder} else {objNull};
private _cot = !isNull _from && {[_open] call acme_sked_fnc_isFieldCot};
if (isNull _open || {!_cot && {!(_open isKindOf "ACME_SKED_Open")}} || {!isNull attachedTo _open && {isNull _cart}}
    || {_open getVariable ["acme_talon_busy", false]}
    || {!isNull (_open getVariable ["ace_common_owner", objNull])} || {isNull _from && {!([_patient,_restoring] call acme_sked_fnc_validCasualty)}}
    // another casualty is being laid on this litter
    || {(((_open getVariable ["acme_sked_placer", []]) param [1, -100]) > serverTime - 30)
        && {(_patient getVariable ["acme_sked_placing", objNull]) isNotEqualTo _open}}) exitWith {objNull};
if (!isNull _from && {([_rescuer,_from,_open] call acme_sked_fnc_transferKind) != (["litter","cot"] select _cot)
    || {(_from getVariable ["acme_sked_patient",objNull]) != _patient}}) exitWith {objNull};
// B439: he is moved onto the litter: CPR and bagging on him end, an HPMK laid out under him is wrapped first
[_patient, "transfer"] call acme_sked_fnc_moveStart;
private _laid = (attachedTo _patient) isEqualTo _open;
private _posASL = getPosASL _open;
private _dir = getDir _open;
private _up = vectorUp _open;
private _class = getText (configOf _open >> "acmeLitterOccupied");
private _litter = if (_cot) then {_open} else {createVehicle [_class, ASLToATL _posASL, [], 0, "CAN_COLLIDE"]};
if (isNull _litter) exitWith {objNull};
// Allocate both replacement objects before changing either litter or the patient.
private _vacated = objNull;
private _vacateLitter = !isNull _from && {!([_from] call acme_sked_fnc_isFieldCot)};
if (_vacateLitter) then {
    _vacated = createVehicle [getText (configOf _from >> "acmeLitterOpen"),getPosATL _from,[],0,"CAN_COLLIDE"];
};
if (_vacateLitter && {isNull _vacated}) exitWith {if (!_cot) then {deleteVehicle _litter;}; objNull};
if (!isNull _from) then {_from setVariable ["acme_sked_patient",objNull,true];};
if (_vacateLitter) then {
    [_from,"swap",objNull,_vacated] call acme_sked_fnc_talonPole;
    _vacated setVectorDirAndUp [vectorDir _from,vectorUp _from];
    _vacated setPosASL getPosASL _from;
    _vacated hideObjectGlobal true;
    // (B422: from a Talon docked on the wheeled carrier, the emptied Talon takes its place in the clamps)
    if ([_from] call acme_sked_fnc_carrierParked) then {[[_from] call acme_sked_fnc_holder,_vacated] call acme_sked_fnc_carrierMount;};
    deleteVehicle (_from getVariable ["acme_sked_bag",objNull]);
    // Keep the old attachment alive until the patient's owner has switched to the new one.
    [{
        params ["_args","_id"];
        _args params ["_patient","_old","_empty","_new","_retryAt"];
        // (another machine's casualty still on his own anchor, fn_freeHold.sqf: his machine has yet to put him
        // back on the old litter, fn_freeRelease.sqf; that is not "switched to the new one")
        private _on = attachedTo _patient;
        if (isNull _patient || {isNull _old}
            || {_on != _old && {isNull _on || {(_on getVariable ["acme_sked_freeFor",objNull]) isNotEqualTo _patient}
                // (his anchor is by the NEW litter: he was on the new litter before he got that)
                || {!isNull _new && {(_patient getVariable ["acme_sked_freeOn",objNull]) isEqualTo _new}}}}) exitWith {
            _empty hideObjectGlobal false;
            deleteVehicle _old;
            [_id] call CBA_fnc_removePerFrameHandler;
        };
        if (serverTime >= _retryAt && {!isNull _new} && {(_new getVariable ["acme_sked_patient",objNull]) == _patient}) then {
            [_patient,"attachLocal",[_patient,_new]] call acme_sked_fnc_sendLocal;
            _args set [4,serverTime + 2];
        };
    },0.25,[_patient,_from,_vacated,_litter,serverTime + 2]] call CBA_fnc_addPerFrameHandler;
};
// A casualty who was laid on the open litter during the timer hangs on it until they are on the new one: the
// open litter is only hidden now and deleted a moment later, so the casualty never drops to the ground.
{deleteVehicle _x} forEach (_open getVariable ["acme_strap_arcs", []]);
// An HPMK was laid out ready on the litter ("Stage HPMK", fn_stageHpmk.sqf): the casualty is wrapped in it below.
private _staged = _open getVariable ["acme_sked_hpmkStaged", false];
if (_staged) then {
    deleteVehicle (_open getVariable ["acme_sked_hpmkSheet", objNull]);
    _open setVariable ["acme_sked_hpmkStaged", false, true];
};
if (!_cot) then {[_open,"swap",objNull,_litter] call acme_sked_fnc_talonPole;};
if (_laid) then {
    _open hideObjectGlobal true;
    [{deleteVehicle _this;}, _open, 3] call CBA_fnc_waitAndExecute;
} else {
    if (!_cot) then {deleteVehicle _open;};
};
_patient setVariable ["acme_sked_placing", nil, true];
if (!_cot) then {
    _litter setDir _dir;
    _litter setPosASL _posASL;
    _litter setVectorUp _up;
};
if (!isNull _cart) then {
    [_cart,_litter] call acme_sked_fnc_carrierMount;
};
_litter setVariable ["acme_sked_patient", _patient, true];
_litter setVariable ["acme_sked_bearers", [objNull, objNull, objNull, objNull], true];
_patient setVariable ["acme_sked_litter", _litter, true];
// its straps are on the casualty from the first moment (fn_strapFit.sqf)
[_litter] call acme_sked_fnc_strapFit;
[_patient] call acme_sked_fnc_srvDragOff;
if (!isNull _from && {_class != "ACME_SKED_Wrapped"}) then {
    [_patient,"hpmkSwap",[_patient,false]] call acme_sked_fnc_sendLocal;
};
if (_class == "ACME_SKED_Wrapped" && {missionNamespace getVariable ["acme_sked_hpmkSqueeze", true]}) then {
    [_patient, "hpmkSwap", [_patient, true]] call acme_sked_fnc_sendLocal;
};
["strapped", _litter, _patient, [_rescuer]] call acme_sked_fnc_traceTransport;
[_patient, "attachLocal", [_patient, _litter]] call acme_sked_fnc_sendLocal;
if (_staged) then {[_rescuer, _patient, "wrap", _litter] call acme_sked_fnc_stageHpmk;};
_litter
