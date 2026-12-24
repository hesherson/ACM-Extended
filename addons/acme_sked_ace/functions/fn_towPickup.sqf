// Owner-side preparation and clock. All offsets are relative to the sleeve
// and the rescuer's current pelvis, including on a turned or re-dropped sled.
params ["_unit","_body","_carrier","_pickup"];
_pickup params ["_phase","_since","_posture","_turn","_restore"];
if (_phase == 2) exitWith {
    private _elapsed = time - _since;
    if (_restore && {_elapsed >= .88}) then {
        _pickup set [4,false];
        if (stance _unit == "CROUCH") then {_unit playActionNow "PlayerStand";};
    };
    _elapsed
};
private _at = _body modelToWorldVisualWorld ([_body] call acme_sked_fnc_towRest);
private _local = _unit worldToModelVisual (ASLToAGL _at);
// Face the sleeve while lowering into the reach. The left palm sits
// slightly left of centre. Keep the initial heading fixed during easing.
if (_phase == 0) then {
    _turn = ((((_local#0) atan2 (_local#1)) + 18 + 540) mod 360) - 180;
    if (abs _turn < 12) then {_turn = 0};
    _restore = _posture == "STAND";
    _pickup set [0,1];
    _pickup set [3,_turn];
    _pickup set [4,_restore];
    _pickup set [5,getDir _unit];
    if (_restore) then {_unit playActionNow "PlayerCrouch";};
};
private _elapsed = time - _since;
private _duration = (.0027 * abs _turn) max .09;
if (_turn != 0) then {
    private _k = (_elapsed / _duration) min 1;
    _unit setDir ((_pickup#5) + _turn * _k * _k * (3 - 2 * _k));
    if (_k >= 1) then {_pickup set [3,0];};
};
if (_elapsed < _duration || {_restore && {_elapsed < .42}}) exitWith {-1};
// Allow the pelvis to descend, but don't wait for idle foot sway to stop.
if (_posture != "PRONE" && {((_unit selectionPosition ["pelvis","Memory"])#2) > .58}) exitWith {
    if (_elapsed > .62 && {count _pickup == 6}) then {
        _unit playActionNow "PlayerCrouch";
        _pickup pushBack true;
    };
    if (_elapsed > 1.5) then {[_unit,true] call acme_sked_fnc_dragStop;};
    -1
};
private _gesture = ["ACME_TowPickupKneel","ACME_TowPickupProne"] select (stance _unit == "PRONE");
private _cfg = configFile >> "CfgGesturesMale" >> "States" >> _gesture;
private _points = getArray (_cfg >> "acmeGripPoints");
private _relative = _local vectorDiff (_unit selectionPosition ["pelvis","Memory"]);
(_unit selectionVectorDirAndUp ["pelvis","Memory"]) params ["_forward","_up"];
private _right = _forward vectorCrossProduct _up;
private _target = [_relative vectorDotProduct _right,_relative vectorDotProduct _forward,_relative vectorDotProduct _up];
// The tube is 18.6 cm wide. Leave room for the glove at either end
// and prefer grips close to its centre when two reaches fit equally well.
private _tube = _body getVariable ["acme_sked_towHandle",objNull];
private _drop = _body getVariable ["acme_sked_towDrop",[]];
private _axis = if (isNull _tube) then {_body vectorModelToWorldVisual (_drop param [1,[1,0,0]])} else {vectorDirVisual _tube};
_axis = _unit vectorWorldToModelVisual _axis;
_axis = [_axis vectorDotProduct _right,_axis vectorDotProduct _forward,_axis vectorDotProduct _up];
private _nearest = 0;
private _best = 1e9;
{
    private _delta = _x vectorDiff _target;
    private _along = ((_delta vectorDotProduct _axis) max -.055) min .055;
    private _distance = (_delta distanceSqr (_axis vectorMultiply _along)) + .12*(_along^2);
    if (_distance < _best) then {_best = _distance; _nearest = _forEachIndex;};
} forEach _points;
private _grip = ["acme_drag_grip",[_unit,true,_carrier,_body,_body,serverTime,_gesture,_nearest],"acme_drag_grip_"+netId _carrier] call CBA_fnc_globalEventJIP;
[_grip,_carrier] call CBA_fnc_removeGlobalEventJIP;
_pickup set [0,2];
_pickup set [1,time];
0
