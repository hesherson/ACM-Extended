/* Run the glove on the actor owner and on nearby observers. Both ends are
   measured from the live models. The server changes the load state only on contact. */
params ["_actor","_litter","_hook","_start",["_standing",false]];
if (isNull _actor || {isNull _litter} || {isNull _hook} || {!local _actor && {!hasInterface || {positionCameraToWorld [0,0,0] distance _litter > 100}}}) exitWith {};
if ((_litter getVariable ["acme_slingReachAt",-10]) == _start) exitWith {};
_litter setVariable ["acme_slingReachAt",_start];
_actor setVariable ["acme_slingGesture",[_litter,_start]];
if (local _actor && {stance _actor == "PRONE"}) then {_actor playActionNow "PlayerCrouch"};
private _gesture = ["ACME_HoistReach","ACME_HoistReachStand"] select _standing;
private _cfg = configFile >> "CfgGesturesMale" >> "States" >> _gesture;
private _paths = configFile >> "ACME_HoistPaths";
private _rest = getArray (_paths >> "restPin");
// The glove grasps the metal spine 55 mm below the bearing, including when the clip lies flat.
private _grip = [0,-.034,-.055];
private _ground = _rest vectorAdd [-.055*sin 100,-.034,-.055*cos 100];
private _startDir = getDir _actor;
private _angle = ((_actor getDir (_litter modelToWorld _ground))-_startDir+540) mod 360-180;

[{
    params ["_args","_id"];
    _args params ["_actor","_litter","_hook","_start","_ground","_grip","_pin","_origin","_spacing","_counts","_startDir","_angle","_floorDistances","_phases"];
    private _motion = _args#19;
    private _gesture = _args#20;
    _motion params ["_previousCell","_baseKey","_releaseAt","_lastPhase","_lastKey"];
    private _now = [time,serverTime] select isMultiplayer;
    private _t = _now-_start;
    private _job = _litter getVariable ["acme_slingWork",[]];
    if (isNull _actor || {!alive _actor} || {(_actor getVariable ["acme_slingGesture",[]]) isNotEqualTo [_litter,_start]}) exitWith {
        [_id] call CBA_fnc_removePerFrameHandler;
    };
    // A replacement job on this litter still owes the previous rescuer a release.
    // A new reach by this actor owns a different token and was excluded above.
    if (isNull _litter || {isNull _hook} || {_t>8.5} || {_job isNotEqualTo [] && {(_job#2) != _start}} || {_t>.40 && {_job isEqualTo []}}) exitWith {
        if (_baseKey < 0 || {toLowerANSI gestureState _actor != toLowerANSI _gesture}) exitWith {
            [_id] call CBA_fnc_removePerFrameHandler;
        };
        if (_releaseAt < 0) then {_releaseAt = _now; _motion set [2,_now]};
        private _u = linearConversion [0,.55,_now-_releaseAt,0,1,true];
        // Zero blend can leave a full-body rifle idle on the gesture layer.
        // Hand off directly to the same release used by tow pickup.
        if (_u >= 1) exitWith {
            _actor switchGesture ["ACME_DragGripRelease",0,0.12,false];
            [_id] call CBA_fnc_removePerFrameHandler;
        };
        private _seat = (_litter getVariable ["acme_hoistVisual",""]) in ["linked","loaded"];
        private _phase = if (_seat) then {7+2*_u} else {_lastPhase};
        private _weight = (1 - _u*_u*(3-2*_u)) max 0.01;
        _actor switchGesture [_gesture,(_baseKey+_phase)/_lastKey,_weight,false];
    };
    // Face the staged clip before shifting weight onto the reaching leg.
    private _turnTime = .055 + .68*(abs _angle/180);
    if (_t < _turnTime || {!(_motion#7)}) exitWith {
        if (local _actor && {abs _angle>.5}) then {
            private _turn = linearConversion [0,_turnTime,_t,0,1,true];
            _actor setDir (_startDir+_angle*_turn*_turn*(3-2*_turn));
        };
        if (_t >= _turnTime) then {_motion set [7,true]};
    };
    private _hand = ([_actor] call acme_sked_fnc_dragHand)#0;
    private _pickup = _litter modelToWorldVisualWorld _ground;
    private _gate = _hook modelToWorldVisualWorld _pin;
    private _goal = _gate vectorAdd (_litter vectorModelToWorldVisual _grip);
    private _upper = _hook modelToWorldVisualWorld (_pin vectorAdd [0,0,.111]);
    private _rightHand = ([_actor,"righthand"] call acme_sked_fnc_dragHand)#0;
    private _rightGap = _rightHand distance _upper;
    private _braceAt = _litter getVariable ["acme_slingBraceTime",-1];
    private _held = (_litter getVariable ["acme_hoistVisual",""]) == "held";
    private _reachTime = _t-_turnTime;
    private _u = linearConversion [0,.41,_reachTime,0,1,true];
    private _first = 0;
    private _span = 1;
    if (_braceAt >= 0) then {
        _u = linearConversion [0,.50,_now-_braceAt,0,1,true];
        _first = 1;
        _span = 2;
    };
    if (_held) then {
        _u = linearConversion [0,1.51,_now-(_litter getVariable ["acme_slingGripTime",_now]),0,1,true];
        // Accelerate the scoop off the floor and leave time for the precise gate entry.
        _u = _u*(2-_u);
        _first = 3;
        _span = 4;
    };
    private _phase = _first + _span*_u*_u*(3-2*_u);
    // Both banks plant the boots in actor space. Feeding the animated
    // pelvis back into the selector makes the glove chase its own hip turn.
    private _target = _actor worldToModelVisual (ASLToAGL _goal);
    private _filtered = _motion#5;
    if (_filtered isEqualTo []) then {
        _filtered = _target;
    } else {
        private _dt = (_now-(_motion#6)) max 0 min .15;
        _filtered = _filtered vectorAdd ((_target vectorDiff _filtered) vectorMultiply (1-exp(-_dt/.095)));
    };
    _motion set [5,_filtered];
    _motion set [6,_now];
    private _p = _filtered vectorDiff _origin;
    // Keep the current pose while the hook sways around a grid boundary.
    private _cell = [0,1,2] apply {
        private _coord = (_p#_x)/(_spacing#_x);
        if (_previousCell isNotEqualTo [] && {abs (_coord-(_previousCell#_x)) < .78}) then {_previousCell#_x}
        else {(round _coord) max 0 min ((_counts#_x)-1)}
    };
    _motion set [0,_cell];
    private _distance = _args#21;
    private _floor = (round ((_distance-(_floorDistances#0))/((_floorDistances#1)-(_floorDistances#0)))) max 0 min (count _floorDistances-1);
    private _column = ((_cell#0)*(_counts#1)+(_cell#1))*(_counts#2)+(_cell#2);
    private _key = (_column*count _floorDistances+_floor)*_phases+_phase;
    private _last = (_counts#0)*(_counts#1)*(_counts#2)*count _floorDistances*_phases-1;
    _motion set [1,_key-_phase];
    _motion set [3,_phase];
    _motion set [4,_last];
    private _entry = linearConversion [0,.29,_reachTime,0,1,true];
    _actor switchGesture [_gesture,_key/_last,(_entry*_entry*(3-2*_entry)) max 0.01,false];
    if (!local _actor) exitWith {};
    // Only the animated hands follow the rope. If it moves away, let go.
    private _hookLocal = _actor worldToModelVisual (ASLToAGL _upper);
    if (_rightGap <= .085) then {_args set [18,_hookLocal]};
    // A pose transition can briefly displace the rendered glove while the
    // hook is still. Break away when the hook itself leaves the last grip.
    // (B445: only when the hook swings well away, 0.6 m, not 0.15 m)
    if (_braceAt >= 0 && {_rightGap > .6} && {(_args#18) isNotEqualTo []}
        && {_hookLocal distance (_args#18) > .6}) exitWith {
        if !(_args#17) then {_args set [17,true]; [_actor,"slingAbort",_litter,_hook] call acme_sked_fnc_request};
    };
    // B445: each step goes on when the glove is at the hook, or else once its motion has had its time: a hook a little
    // off the grip, or out of the reach the animation covers, still gets clipped (mavis 2026-12-13: "a much more
    // lenient window"). Until now the glove had to come within 7.5 cm, then 4 mm on the latch, or it was given up.
    if (_braceAt < 0 && {_phase >= .99} && {_rightGap < .075 || {_reachTime > .9}} && {!(_args#16)}) then {
        _args set [16,true]; [_actor,"slingBrace",_litter,_hook] call acme_sked_fnc_request;
    };
    if (!_held && {_phase >= 2.98} && {(_rightGap < .085 && {_hand distance _pickup < .065}) || {_braceAt >= 0 && {_now - _braceAt > 1}}} && {!(_args#14)}) then {
        _args set [14,true]; [_actor,"slingGrip",_litter,_hook] call acme_sked_fnc_request;
    };
    if (_held && {_phase >= 6.95} && {!(_args#15)} && {!(_args#17)}) then {
        // The right hand has already braced the swivel. Test the metal bearing
        // against the bowl using the same final grip and wrist motion as the mesh.
        private _age = _now-(_litter getVariable ["acme_slingGripTime",_now]);
        private _up = vectorUpVisual _hook;
        private _along = vectorNormalized ((vectorDirVisual _hook) vectorCrossProduct _up);
        if (_along vectorDotProduct (vectorDirVisual _litter) < 0) then {_along = _along vectorMultiply -1};
        private _bearing = (_hand vectorAdd (_along vectorMultiply .034)) vectorAdd (_up vectorMultiply .055);
        private _seated = [_bearing,_gate,_age] call acme_sked_fnc_seatCarabiner;
        // (B445: or after 1.8 s with the hook still in reach: the server checks 3.5 m, fn_hoistHandle.sqf; until now
        // it was given up after 2.1 s unless seated within 4 mm)
        if ((_rightGap <= .125 && {_seated distance _gate <= .004}) || {_age > 1.8}) then {
            _args set [15,true];
            [_actor,"slingLatch",_litter,_hook] call acme_sked_fnc_request;
        };
    };
},0,[_actor,_litter,_hook,_start,_ground,_grip,getArray (_paths >> "hookPoint"),
     getArray (_cfg >> "origin"),getArray (_cfg >> "spacing"),getArray (_cfg >> "counts"),
     _startDir,_angle,getArray (_cfg >> "floorDistances"),getNumber (_cfg >> "phases"),false,false,false,false,[],[[],-1,-1,0,1,[],-1,false],_gesture,_actor distance2D (_litter modelToWorld _ground)]] call CBA_fnc_addPerFrameHandler;
