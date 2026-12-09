// Each carrier only publishes their own requested level. The lead animates both ends.
params ["_step"];
private _unit = call ace_common_fnc_player;
private _target = _unit getVariable ["acme_drag_target",objNull];
private _rear = isNull _target;
if (_rear) then {_target = _unit getVariable ["acme_carry_litter",objNull];};
if (isNull _target || {!alive _unit} || {_unit getVariable ["ACE_isUnconscious",false]}) exitWith {false};
// (a wheeled carrier's handles stay at the hand: the wheel does not raise them)
if (_target isKindOf "ACME_WheeledLitterCarrier") exitWith {false};
private _talon = getNumber (configOf _target >> "acmeDragLift") > 0;
if (!_talon && {!([_target] call acme_sked_fnc_soloLiftAllowed)}) exitWith {false};
private _role = ["acme_drag_by","acme_carry_rear"] select _rear;
if ((_target getVariable [_role,objNull]) isNotEqualTo _unit) exitWith {false};
private _key = ["acme_drag_liftLevel","acme_carry_liftLevel"] select _rear;
private _level = _target getVariable [_key,[0,0.4] select (_talon && {!_rear})];
if (_level < 0) then {_level = 0.4;};
private _next = (0 max (round ((_level + _step) * 10) / 10)) min 1;
if (_talon && {!_rear}) then {
    if (_step > 0 && {isNull (_target getVariable ["acme_carry_rear",objNull])}) then {
        _target setVariable ["acme_drag_soloBalanced",true];
    };
    _target setVariable ["acme_drag_lowerToRest",_next == 0 && {_step < 0}];
};
if (_next != _level) then {_target setVariable [_key,_next,_rear];};
true
