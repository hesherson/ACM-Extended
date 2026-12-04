// Owner-side preparation and clock. All offsets are relative to the sleeve
// and the rescuer's current pelvis, including on a turned or re-dropped sled.
params ["_unit","_body","_carrier","_pickup"];
_pickup params ["_phase","_since","_posture","_turn","_restore"];
if (_phase == 2) exitWith {
    private _elapsed = time - _since;
    if (_restore && {_elapsed >= 1.0}) then {
        _pickup set [4,false];
        if (stance _unit == "CROUCH") then {_unit playActionNow "PlayerStand";};
    };
    _elapsed
};
private _at = _body modelToWorldVisualWorld ([_body] call acme_sked_fnc_towRest);
private _local = _unit worldToModelVisual (ASLToAGL _at);
if (_phase == 3) exitWith {
    private _range = _local distance2D [0,0,0];
    private _back = _pickup#9;
    if ((!_back && {_range <= .53}) || {_back && {_range >= .34}} || {time-_since > 2.05}) then {
        _pickup set [0,0];
        _pickup set [1,time];
        _pickup set [3,0];
        _pickup set [5,time];
        _pickup set [8,true];
        _unit playMoveNow (_pickup#11);
    } else {
        if (time-(_pickup#10) > .32 && {toLowerANSI animationState _unit find "mwlk"<0}) then {
            _unit playMoveNow (_pickup#12);
            _pickup set [10,time];
        };
    };
    -1
};
if (_phase == 0) exitWith {
    // The left hand reaches slightly left of the chest. Turn with the game's
    // stepping animation only when the grip falls outside that forward arc.
    private _angle = ((((_local#0) atan2 (_local#1)) + 18 + 540) mod 360) - 180;
    if (_local distance2D [0,0,0] > .14 && {abs _angle > ([5,16] select (_turn == 0))} && {time-_since < 1.8}) then {
        private _sign = [-1,1] select (_angle > 0);
        if (_sign != _turn || {(toLowerANSI animationState _unit) find "_turn" < 0}) then {
            _unit playActionNow (["TurnL","TurnR"] select (_sign == 1));
        };
        _pickup set [3,_sign];
        // Ease into the step and brake before the planted foot stops turning.
        private _dt = (time-(_pickup#5)) min .09;
        private _rate = (42+520*(time-_since)) min 175 min (sqrt (800*abs _angle));
        _unit setDir (getDir _unit + _sign * ((abs _angle) min (_rate*_dt)));
        _pickup set [5,time];
    } else {
        private _range = _local distance2D [0,0,0];
        if ((_range > .72 || {_range < .23 && {_posture != "PRONE"}}) && {!(_pickup param [8,false])}) exitWith {
            private _height = ["Perc","Pknl","Ppne"] select (["STAND","CROUCH","PRONE"] find _posture);
            private _weapon = currentWeapon _unit;
            private _arms = if (_weapon == "") then {"SnonWnon"} else {
                if (_weapon == handgunWeapon _unit) then {"SrasWpst"} else {"SrasWrfl"}
            };
            private _back = _range < .23;
            private _walk = "Amov"+_height+"Mwlk"+_arms+(["Df","Db"] select _back);
            _pickup set [9,_back];
            _pickup set [10,time];
            _pickup set [11,"Amov"+_height+"Mstp"+_arms+"Dnon"];
            _pickup set [12,_walk];
            _unit playMoveNow _walk;
            _pickup set [0,3];
            _pickup set [1,time];
        };
        _pickup set [0,1];
        _pickup set [1,time];
        if (_turn != 0 && {_posture != "STAND"}) then {
            _unit playActionNow (["PlayerCrouch","PlayerProne"] select (_posture == "PRONE"));
        };
        if (_posture == "STAND") then {
            _pickup set [4,true];
            _unit playActionNow "PlayerCrouch";
        };
    };
    -1
};
// Let the native step or kneel finish before measuring the target. Both
// feet remain under locomotion control throughout the subsequent reach.
private _settle = if (_restore) then {.50} else {[0,.24] select (_turn != 0)};
if (time-_since < _settle) exitWith {-1};
if (_posture != "PRONE" && {((_unit selectionPosition ["pelvis","Memory"])#2) > .58}) exitWith {
    if (time-(_pickup param [13,_since]) > 1.0) then {
        private _weapon = currentWeapon _unit;
        private _arms = if (_weapon == "") then {"SnonWnon"} else {
            if (_weapon == handgunWeapon _unit) then {"SrasWpst"} else {"SrasWrfl"}
        };
        _unit playMoveNow ("AmovPknlMstp"+_arms+"Dnon");
        _pickup set [13,time];
    };
    if (time-_since > 3) then {[_unit,true] call acme_sked_fnc_dragStop;};
    -1
};
private _feet = ["leftfoot","rightfoot"] apply {_unit modelToWorldVisualWorld (_unit selectionPosition [_x,"Memory"])};
private _prior = _pickup param [6,[]];
if (_prior isEqualTo [] || {(_feet#0) distance (_prior#0) > .004} || {(_feet#1) distance (_prior#1) > .004}) then {
    _pickup set [6,_feet];
    _pickup set [7,time];
};
if (time-(_pickup#7) < .15 && {time-_since < 1.8}) exitWith {-1};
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
