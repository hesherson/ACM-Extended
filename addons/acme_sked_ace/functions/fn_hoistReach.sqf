/* Run the glove on the actor owner and on nearby observers. Both ends are
   measured from the live models. The server changes the load state only on contact. */
params ["_actor","_litter","_hook","_start"];
if (isNull _actor || {isNull _litter} || {isNull _hook} || {!local _actor && {!hasInterface || {positionCameraToWorld [0,0,0] distance _litter > 100}}}) exitWith {};
if ((_litter getVariable ["acme_slingReachAt",-10]) == _start) exitWith {};
_litter setVariable ["acme_slingReachAt",_start];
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
    _args params ["_actor","_litter","_hook","_start","_ground","_grip","_pin","_origin","_spacing","_counts","_startDir","_angle","_initial","_bias"];
    private _now = [time,serverTime] select isMultiplayer;
    private _t = _now-_start;
    private _job = _litter getVariable ["acme_slingWork",[]];
    if (isNull _actor || {isNull _litter} || {isNull _hook} || {!alive _actor} || {_t>8.5}
        || {_t>.40 && {(_job param [2,-1]) != _start}}) exitWith {
        if (!isNull _actor && {toLowerANSI gestureState _actor == "acme_hoistreach"}) then {
            _actor switchGesture ["ACME_DragHandOpen",0,.08,false];
        };
        [_id] call CBA_fnc_removePerFrameHandler;
    };
    if (_t < .65) exitWith {
        if (local _actor && {abs _angle>22}) then {
            private _turn = linearConversion [0,.6,_t,0,1,true];
            _actor setDir (_startDir+_angle*_turn*_turn*(3-2*_turn));
        };
    };
    private _hand = ([_actor] call acme_sked_fnc_dragHand)#0;
    if (_initial isEqualTo []) then {_initial append _hand};
    private _pickup = _litter modelToWorldVisualWorld _ground;
    private _gate = _hook modelToWorldVisualWorld _pin;
    private _seated = _gate vectorAdd (_litter vectorModelToWorldVisual _grip);
    private _held = (_litter getVariable ["acme_hoistVisual",""]) == "held";
    private _from = _initial;
    private _to = _pickup;
    private _u = linearConversion [.65,1.65,_t,0,1,true];
    if (_held) then {
        _from = _pickup;
        _to = _seated;
        _u = linearConversion [.18,1.95,_now-(_litter getVariable ["acme_slingGripTime",_now]),0,1,true];
    };
    private _ease = _u*_u*(3-2*_u);
    private _goal = _from vectorAdd ((_to vectorDiff _from) vectorMultiply _ease);
    _goal = _goal vectorAdd (_litter vectorModelToWorldVisual [([.015,.075] select _held) * sin (180*_u),0,.055*sin (180*_u)]);
    // The authored pose library is in the neutral kneeling pelvis frame.
    // Remap the live pelvis basis (equipment, stance blend, and terrain).
    private _relative = (_actor worldToModelVisual (ASLToAGL _goal)) vectorDiff (_actor selectionPosition ["pelvis","Memory"]);
    (_actor selectionVectorDirAndUp ["pelvis","Memory"]) params ["_forward","_up"];
    private _right = _forward vectorCrossProduct _up;
    private _neutral = [0,0,.427] vectorAdd ([.332,.931,.150] vectorMultiply (_relative vectorDotProduct _forward));
    _neutral = _neutral vectorAdd ([.220,-.231,.948] vectorMultiply (_relative vectorDotProduct _up));
    _neutral = _neutral vectorAdd (([.332,.931,.150] vectorCrossProduct [.220,-.231,.948]) vectorMultiply (_relative vectorDotProduct _right));
    if (_u >= .98) then {
        private _error = _actor vectorWorldToModelVisual (_goal vectorDiff _hand);
        _bias = _bias vectorAdd (_error vectorMultiply .23);
        if (vectorMagnitude _bias > .11) then {_bias = vectorNormalized _bias vectorMultiply .11};
        _args set [13,_bias];
    } else {_args set [13,[0,0,0]]};
    private _p = (_neutral vectorAdd _bias) vectorDiff _origin;
    private _cell = [0,1,2] apply {((_p#_x)/(_spacing#_x)) max 0 min ((_counts#_x)-1)};
    private _key = ((round (_cell#0)*(_counts#1)+round (_cell#1))*(_counts#2))+(_cell#2);
    _actor switchGesture ["ACME_HoistReach",_key/((_counts#0)*(_counts#1)*(_counts#2)-1),1,false];
    if (!local _actor) exitWith {};
    if (!_held && {_t>1.30} && {_hand distance _pickup < .058} && {!(_args#14)}) then {
        _args set [14,true];[_actor,"slingGrip",_litter,_hook] call acme_sked_fnc_request;
    };
    if (_held && {_u>=.98} && {_hand distance _seated < .054} && {!(_args#15)}) then {
        _args set [15,true];[_actor,"slingLatch",_litter,_hook] call acme_sked_fnc_request;
    };
},0,[_actor,_litter,_hook,_start,_ground,_grip,getArray (_paths >> "hookPoint"),
     getArray (_cfg >> "origin"),getArray (_cfg >> "spacing"),getArray (_cfg >> "counts"),
     _startDir,_angle,[],[0,0,0],false,false]] call CBA_fnc_addPerFrameHandler;
