/*
 * Server: a drag is over (let go, or the rescuer is dead, out, gone). The target is free again. If the rescuer's
 * machine could not put it down itself, it is put down here.
 * Arguments: 0: rescuer.
 */
params ["_unit",["_drop",[]]];
if (!isServer || {isNull _unit}) exitWith {};
private _target = _unit getVariable ["acme_drag_target", objNull];
_unit setVariable ["acme_drag_target", nil, true];
if (isNull _target) exitWith {};
if ((_target getVariable ["acme_drag_by", objNull]) isNotEqualTo _unit) exitWith {};
// The rescuer's machine sets the target down itself. If it could not (the rescuer is gone), it is done here.
// a second rescuer at its foot end lets go with him
private _rear = _target getVariable ["acme_carry_rear", objNull];
if (!isNull _rear) then {[_rear] call acme_sked_fnc_carrySrvEnd;};
_target setVariable ["acme_carry_rear", nil, true];
// A dedicated server need not be playing the same gesture as clients.
["acme_drag_grip", [_unit,false]] call CBA_fnc_globalEvent;
// Before the grasp, neither the handle nor its previous resting pose has moved.
if (_drop isNotEqualTo [] || {!isNull attachedTo _target}) then {
    [_target,_unit,_drop] call acme_sked_fnc_towSaveDrop;
};
// (the wheeled carrier: the rescuer's machine set its carrier where it rests, and everybody sees it there at once,
// fn_dragStop.sqf. It is taken off once that has reached this machine. A carrier left alone is still removed by the
// sweep in XEH_postInit.sqf.)
// (both timers free it from what it hangs on now, and from nothing else: taken again within that time, by him or by
// somebody else, it was torn out of the hands that had just taken it)
private _from = attachedTo _target;
if (typeOf _target == "ACME_WheeledLitterCarrier" && {_from getVariable ["acme_drag_carrier", false]}) then {
    [{_this call acme_sked_fnc_dragFree}, [_target, _unit, _from], 0.5] call CBA_fnc_waitAndExecute;
} else {
    // B437: a Talon let go is still being lowered on the drag's carrier by the rescuer's machine (fn_glide.sqf), which
    // takes it off and removes the carrier itself: only what is left after that is freed here
    private _gliding = (_target getVariable ["acme_glideUntil", -1]) - serverTime;
    if (_gliding > 0 || {getNumber (configOf _target >> "acmeDragLift") > 0 && {_from getVariable ["acme_drag_carrier", false]}}) exitWith {
        [{_this call acme_sked_fnc_dragFree}, [_target, _unit, _from], (_gliding max 1) + 0.3] call CBA_fnc_waitAndExecute;
    };
    [_target, _unit] call acme_sked_fnc_dragFree;
};
// a wheeled carrier is parked: brakes on, legs down, loadable again when empty (fn_carrierCommand.sqf, cartPull)
if (typeOf _target == "ACME_WheeledLitterCarrier") then {
    _target animateSource ["released",0];
    _target setVariable ["acme_cartOperator",nil,true];
    _target setVariable ["ace_cargo_canLoad",isNull (_target getVariable ["acme_cartLitter",objNull]),true];
    _target setVariable ["acme_cartWheel",nil];
    if (!isNull _unit) then {
        _unit setVariable ["acme_cartInHand",nil,true];
        [_unit,"carrierGrip",[_unit,_target,_target getVariable ["acme_cartLitter",objNull],false]] call acme_sked_fnc_sendLocal;
    };
};
private _clone = _target getVariable ["acme_drag_clone", objNull];
if (!isNull _clone) then {
    // a dead body was being dragged as ACE's clone of it: the body comes back where the clone is
    [_clone, _unit] call acme_sked_fnc_dragFree;
    [_unit, _clone, false] call ace_dragging_fnc_deleteClone;
    _target setVariable ["acme_drag_clone", nil, true];
};
_target setVariable ["acme_drag_by", nil, true];
[objNull, _target, true] call ace_common_fnc_claim;
["drag ended", _target, _unit, []] call acme_sked_fnc_traceTransport;
