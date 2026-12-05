/* Run the glove on the actor owner and on nearby observers. Both ends are
   measured from the live models. The server changes the load state only on contact. */
params ["_actor","_litter","_hook","_start"];
if (isNull _actor || {isNull _litter} || {isNull _hook} || {!local _actor && {!hasInterface || {positionCameraToWorld [0,0,0] distance _litter > 100}}}) exitWith {};
if ((_litter getVariable ["acme_slingReachAt",-10]) == _start) exitWith {};
_litter setVariable ["acme_slingReachAt",_start];
_actor setVariable ["acme_slingGesture",[_litter,_start]];
private _cfg = configFile >> "CfgGesturesMale" >> "States" >> "ACME_HoistReach";
private _paths = configFile >> "ACME_HoistPaths";
private _rest = getArray (_paths >> "restPin");
// The glove grasps the metal spine 55 mm below the bearing, including when the clip lies flat.
private _grip = [0,-.034,-.055];
private _ground = _rest vectorAdd [-.055*sin 100,-.034,-.055*cos 100];
private _startDir = getDir _actor;
private _angle = ((_actor getDir (_litter modelToWorld _ground))-_startDir+540) mod 360-180;
if (local _actor && {stance _actor != "CROUCH"}) then {_actor playActionNow "PlayerCrouch"};
[{
    params ["_args","_id"];
    _args params ["_actor","_litter","_hook","_start","_ground","_grip","_pin","_origin","_spacing","_counts","_startDir","_angle","_floorDistances","_phases"];
    private _motion = _args#19;
    _motion params ["_previousCell","_baseKey","_releaseAt","_lastPhase","_lastKey"];
    private _now = [time,serverTime] select isMultiplayer;
    private _t = _now-_start;
    private _job = _litter getVariable ["acme_slingWork",[]];
    if (isNull _actor || {!alive _actor} || {(_actor getVariable ["acme_slingGesture",[]]) isNotEqualTo [_litter,_start]} || {_job isNotEqualTo [] && {(_job#2) != _start}}) exitWith {
        [_id] call CBA_fnc_removePerFrameHandler;
    };
    if (isNull _litter || {isNull _hook} || {_t>8.5} || {_t>.40 && {_job isEqualTo []}}) exitWith {
        if (_baseKey < 0 || {toLowerANSI gestureState _actor != "acme_hoistreach"}) exitWith {
            [_id] call CBA_fnc_removePerFrameHandler;
        };
        if (_releaseAt < 0) then {_releaseAt = _now; _motion set [2,_now]};
        private _u = linearConversion [0,.55,_now-_releaseAt,0,1,true];
        private _seat = (_litter getVariable ["acme_hoistVisual",""]) in ["linked","loaded"];
        private _phase = if (_seat) then {7+2*_u} else {_lastPhase};
        private _weight = 1 - _u*_u*(3-2*_u);
        _actor switchGesture ["ACME_HoistReach",(_baseKey+_phase)/_lastKey,_weight,false];
        if (_u >= 1) then {
            _actor switchGesture ["ACME_DragGripRelease",0,0,false];
            [_id] call CBA_fnc_removePerFrameHandler;
        };
    };
    // An aligned, kneeling medic can reach immediately. Allow time for a larger turn.
    private _turnTime = .055 + .68*(abs _angle/180);
    if (_t < _turnTime) exitWith {
        if (local _actor && {abs _angle>.5}) then {
            private _turn = linearConversion [0,_turnTime,_t,0,1,true];
            _actor setDir (_startDir+_angle*_turn*_turn*(3-2*_turn));
        };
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
    // The authored pose library is in the neutral kneeling pelvis frame.
    // Remap the live pelvis basis (equipment, stance blend, and terrain).
    private _relative = (_actor worldToModelVisual (ASLToAGL _goal)) vectorDiff (_actor selectionPosition ["pelvis","Memory"]);
    (_actor selectionVectorDirAndUp ["pelvis","Memory"]) params ["_forward","_up"];
    private _right = _forward vectorCrossProduct _up;
    private _neutral = [0,0,.427] vectorAdd ([.332,.931,.150] vectorMultiply (_relative vectorDotProduct _forward));
    _neutral = _neutral vectorAdd ([.220,-.231,.948] vectorMultiply (_relative vectorDotProduct _up));
    _neutral = _neutral vectorAdd (([.332,.931,.150] vectorCrossProduct [.220,-.231,.948]) vectorMultiply (_relative vectorDotProduct _right));
    private _p = _neutral vectorDiff _origin;
    // Keep the current pose while the hook sways around a grid boundary.
    private _cell = [0,1,2] apply {
        private _coord = (_p#_x)/(_spacing#_x);
        if (_previousCell isNotEqualTo [] && {abs (_coord-(_previousCell#_x)) < .64}) then {_previousCell#_x}
        else {(round _coord) max 0 min ((_counts#_x)-1)}
    };
    _motion set [0,_cell];
    private _distance = _actor distance2D (ASLToAGL _pickup);
    private _floor = (round ((_distance-(_floorDistances#0))/((_floorDistances#1)-(_floorDistances#0)))) max 0 min (count _floorDistances-1);
    private _column = ((_cell#0)*(_counts#1)+(_cell#1))*(_counts#2)+(_cell#2);
    private _key = (_column*count _floorDistances+_floor)*_phases+_phase;
    private _last = (_counts#0)*(_counts#1)*(_counts#2)*count _floorDistances*_phases-1;
    _motion set [1,_key-_phase];
    _motion set [3,_phase];
    _motion set [4,_last];
    private _entry = linearConversion [0,.29,_reachTime,0,1,true];
    _actor switchGesture ["ACME_HoistReach",_key/_last,_entry*_entry*(3-2*_entry),false];
    if (!local _actor) exitWith {};
    // Only the animated hands follow the rope. If it moves away, let go.
    private _hookLocal = _actor worldToModelVisual (ASLToAGL _upper);
    if (_rightGap <= .085) then {_args set [18,_hookLocal]};
    // A pose transition can briefly displace the rendered glove while the
    // hook is still. Break away when the hook itself leaves the last grip.
    if (_braceAt >= 0 && {_rightGap > .14} && {(_args#18) isNotEqualTo []}
        && {_hookLocal distance (_args#18) > .15}) exitWith {
        if !(_args#17) then {_args set [17,true]; [_actor,"slingAbort",_litter,_hook] call acme_sked_fnc_request};
    };
    if (_braceAt < 0 && {_phase >= .99} && {_rightGap < .075} && {!(_args#16)}) then {
        _args set [16,true]; [_actor,"slingBrace",_litter,_hook] call acme_sked_fnc_request;
    };
    if (!_held && {_phase >= 2.98} && {_rightGap < .085} && {_hand distance _pickup < .065} && {!(_args#14)}) then {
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
        if (_rightGap <= .125 && {_seated distance _gate <= .004}) then {
            _args set [15,true];
            [_actor,"slingLatch",_litter,_hook] call acme_sked_fnc_request;
        } else {
            // A hook outside the finished pose needs repositioning. Release the
            // reservation promptly so the rescuer can lower it and try again.
            if (_age > 2.1) then {
                _args set [17,true];
                [_actor,"slingAbort",_litter,_hook] call acme_sked_fnc_request;
            };
        };
    };
},0,[_actor,_litter,_hook,_start,_ground,_grip,getArray (_paths >> "hookPoint"),
     getArray (_cfg >> "origin"),getArray (_cfg >> "spacing"),getArray (_cfg >> "counts"),
     _startDir,_angle,getArray (_cfg >> "floorDistances"),getNumber (_cfg >> "phases"),false,false,false,false,[],[[],-1,-1,0,1]]] call CBA_fnc_addPerFrameHandler;
