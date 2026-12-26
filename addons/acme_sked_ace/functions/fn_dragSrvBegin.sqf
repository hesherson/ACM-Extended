/*
 * Server: give a target to a rescuer to drag. The target is claimed (ACE claim too, so ACE cargo, drag and carry
 * leave it alone), then the rescuer's machine does the dragging (fn_dragLocal.sqf).
 * Arguments: 0: rescuer, 1: target.
 */
params ["_unit", "_target", ["_end",""]];
if (!isServer || {isNull _target} || {_unit distance _target > 5}) exitWith {};
if !([_unit, _target] call acme_sked_fnc_dragCan) exitWith {};
// B448: a SKED strapped before this fix still has its tow web stowed at the waist; it comes off as the drag begins
// ("i also can't grab the tow handle on the sked anymore", mavis 2026-12-15). Staged hoist slings keep it (dragCan).
if (_target getVariable ["acme_waistStowed",false] && {!(_target getVariable ["acme_hoistRigged",false])}) then {
    [_target,false] call acme_sked_fnc_skedWaist;
};
// B439: CPR and bagging on the casualty end, an HPMK laid out under him is wrapped (fn_moveStart.sqf)
[_target, "drag"] call acme_sked_fnc_moveStart;
if (getNumber (configOf _target >> "acmeDragLift") > 0) then {
    private _head = _target modelToWorld ([_target,"head"] call acme_sked_fnc_menuPos);
    private _foot = _target modelToWorld ([_target,"foot"] call acme_sked_fnc_menuPos);
    _target setVariable ["acme_carry_footFirst", _end == "talonFoot" || {_end == "" && {_unit distance2D _foot < _unit distance2D _head}},true];
};
_target setVariable ["acme_drag_by", _unit, true];
_unit setVariable ["acme_drag_target", _target, true];
[_unit, _target, true] call ace_common_fnc_claim;
acme_drag_active pushBack [_unit, _target, serverTime];      // watched from XEH_postInit.sqf
["drag begun", _target, _unit, []] call acme_sked_fnc_traceTransport;
[_unit, "dragLocal", [_unit, _target]] call acme_sked_fnc_sendLocal;
