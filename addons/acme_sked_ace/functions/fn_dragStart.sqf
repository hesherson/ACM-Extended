/*
 * The drag action: ask the server for the target. Arguments: 0: rescuer, 1: target.
 */
params ["_unit", "_target"];
if !([_unit, _target] call acme_sked_fnc_dragCan) exitWith {};
private _strapped = getNumber (configOf _target >> "acmeDragStrap") > 0 && {([] call acme_sked_fnc_dragStrapClass) != ""}
    && {!(_target isKindOf "CAManBase")};
private _rest = if (_strapped) then {_target modelToWorld ([_target] call acme_sked_fnc_towRest)} else {[0,0,0]};
if (_unit getVariable ["acme_sked_approaching",false]) exitWith {};
private _range = _unit distance2D _rest;
if (!_strapped || {!local _unit} || {_range >= .22 && {_range <= .67}}) exitWith {
    [_unit, "dragBegin", _target] call acme_sked_fnc_request;
};
// One short approach to the reach bank, instead of stopping outside it
// and then trying to walk the last half metre in a second animation.
_unit setVariable ["acme_sked_approaching",true];
private _from = getPosATL _unit;
private _facing = getDir _unit;
private _heading = if (_range < .10) then {_facing - 18} else {_from getDir _rest};
private _goal = _rest getPos [.48,_heading + 180];
private _turn = ((_heading + 18 - _facing + 540) mod 360) - 180;
private _duration = (.16 + .17 * (_from distance2D _goal)) max (.002 * abs _turn);
[{
    params ["_args", "_handle"];
    _args params ["_unit","_target","_from","_goal","_facing","_turn","_start","_duration","_last"];
    private _k = ((time - _start) / _duration) min 1;
    if (!local _unit || {!alive _unit} || {!isNull objectParent _unit} || {isNull _target}
        || {_unit getVariable ["ACE_isUnconscious",false]} || {!isNull (_unit getVariable ["acme_drag_target",objNull])}
        || {_unit distance2D _last > .45} || {!isNull (_target getVariable ["acme_drag_by",objNull])}) exitWith {
        [_handle] call CBA_fnc_removePerFrameHandler;
        _unit setVariable ["acme_sked_approaching",nil];
    };
    private _ease = _k * _k * (3 - 2 * _k);
    private _at = _from vectorAdd ((_goal vectorDiff _from) vectorMultiply _ease);
    _args set [8,_at];
    _unit setPosATL [_at#0,_at#1,(getPosATL _unit)#2];
    _unit setDir (_facing + _turn * _ease);
    if (_k >= 1) then {
        [_handle] call CBA_fnc_removePerFrameHandler;
        _unit setVariable ["acme_sked_approaching",nil];
        if ([_unit,_target] call acme_sked_fnc_dragCan) then {[_unit,"dragBegin",_target] call acme_sked_fnc_request;};
    };
},0,[_unit,_target,_from,_goal,_facing,_turn,time,_duration,_from]] call CBA_fnc_addPerFrameHandler;
