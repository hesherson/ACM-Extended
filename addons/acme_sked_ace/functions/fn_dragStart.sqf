/*
 * The drag action: ask the server for the target. Arguments: 0: rescuer, 1: target.
 */
params ["_unit", "_target"];
if !([_unit, _target] call acme_sked_fnc_dragCan) exitWith {};
// B436: the menu offers the drag from 3 m, as every other litter action (fn_dragCan.sqf), but the hand takes up a
// tow strap only within 1.2 m of its handle, and the drag ends at once beyond 1.5 m (fn_dragLocal.sqf: measured on
// a dedicated server, 2.1 m from a released SKED handle, it began and ended in the same moment). He first steps in
// to the handle, facing it, in a third of a second, then takes it up.
private _strapped = getNumber (configOf _target >> "acmeDragStrap") > 0 && {([] call acme_sked_fnc_dragStrapClass) != ""}
    && {!(_target isKindOf "CAManBase")};
private _rest = if (_strapped) then {_target modelToWorld ([_target] call acme_sked_fnc_towRest)} else {[0,0,0]};
if (!_strapped || {!local _unit} || {_unit distance2D _rest <= 1.2}) exitWith {
    [_unit, "dragBegin", _target] call acme_sked_fnc_request;
};
private _from = getPosATL _unit;
private _away = (_from vectorDiff _rest) select [0, 2];
private _goal = _rest vectorAdd ((vectorNormalized (_away + [0])) vectorMultiply 0.9);
_goal set [2, _from select 2];
private _dir = (_goal getDir _rest);
[{
    params ["_args", "_handle"];
    _args params ["_unit", "_target", "_from", "_goal", "_dir", "_start"];
    private _k = ((diag_tickTime - _start) / 0.33) min 1;
    if (isNull _unit || {!alive _unit} || {!isNull objectParent _unit} || {isNull _target}
        || {_unit getVariable ["ACE_isUnconscious", false]}) exitWith {[_handle] call CBA_fnc_removePerFrameHandler;};
    private _at = _from vectorAdd ((_goal vectorDiff _from) vectorMultiply (_k * _k * (3 - 2 * _k)));
    _unit setPosATL [_at select 0, _at select 1, (getPosATL _unit) select 2];
    _unit setDir ((getDir _unit) + ((((_dir - getDir _unit) mod 360) + 540) mod 360 - 180) * _k);
    if (_k >= 1) then {
        [_handle] call CBA_fnc_removePerFrameHandler;
        if ([_unit, _target] call acme_sked_fnc_dragCan) then {[_unit, "dragBegin", _target] call acme_sked_fnc_request;};
    };
}, 0, [_unit, _target, _from, _goal, _dir, diag_tickTime]] call CBA_fnc_addPerFrameHandler;
