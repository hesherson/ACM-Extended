// Cosmetic webbing on each rendering client. No networked props or collision.
params ["_medic","_carrier","_body","_target"];
if (_carrier getVariable ["acme_drag_webbingActive",false]) exitWith {};
_carrier setVariable ["acme_drag_webbingActive",true];
[{
    params ["_args","_handle"];
    _args params ["_medic","_carrier","_body","_target","_pools","_lastGrip","_release","_tension","_socketSign","_heldAxis"];
    private _clear = {{ {_x hideObject true; deleteVehicle _x} forEach _x; _x resize 0; } forEach _pools;};
    private _detach = isNull _carrier || {attachedTo _body != _carrier};
    if (isNull _body || {isNull _medic} || {isNull _target}
        || {isNull _carrier && {_lastGrip isEqualTo []}}
        || {_release >= 0 && {diag_tickTime - _release >= 0.38 || {!isNull attachedTo _body}}}) exitWith {
        call _clear;
        [_handle] call CBA_fnc_removePerFrameHandler;
    };
    if (positionCameraToWorld [0,0,0] distance _medic > 50 || {_detach && {_lastGrip isEqualTo []}}) exitWith {
        call _clear;
        if (_detach && {isNull _carrier}) then {[_handle] call CBA_fnc_removePerFrameHandler;};
    };
    ([_medic] call acme_sked_fnc_dragHand) params ["_hand","_axis"];
    private _up = vectorUpVisual _body;
    private _right = (vectorDirVisual _body) vectorCrossProduct _up;
    private _roots = [];
    private _wraps = [];
    private _rest = [];
    private _point = {_body modelToWorldVisualWorld (_body selectionPosition _this)};
    private _left = "leftarm" call _point;
    private _rightArm = "rightarm" call _point;
    private _neck = "neck" call _point;
    private _chest = "spine3" call _point;
    _right = vectorNormalized (_rightArm vectorDiff _left);
    private _foot = vectorNormalized (_chest vectorDiff _neck);
    // Run across the upper back, around each posterior armpit and out
    // beside the shoulder. The fabric stays lateral to the jaw.
    private _back = ((_left vectorAdd _rightArm) vectorMultiply 0.5) vectorAdd (_foot vectorMultiply 0.065);
    _back = _back vectorDiff (_up vectorMultiply 0.078);
    {
        _x params ["_arm","_sign"];
        private _out = _right vectorMultiply _sign;
        private _curve = [_back];
        {
            _x params ["_lateral","_along","_height"];
            _curve pushBack (((_arm vectorAdd (_out vectorMultiply _lateral)) vectorAdd (_foot vectorMultiply _along)) vectorAdd (_up vectorMultiply _height));
        } forEach [[-0.045,0.085,-0.075],[0.005,0.122,-0.060],[0.048,0.130,-0.030],
            [0.073,0.110,0.018],[0.078,0.073,0.049],[0.070,0.025,0.064],[0.061,-0.020,0.065]];
        _wraps pushBack _curve;
        _roots pushBack (_curve select (count _curve - 1));
    } forEach [[_left,-1],[_rightArm,1]];
    _rest = (_neck vectorDiff (_foot vectorMultiply 0.35)) vectorAdd (_right vectorMultiply 0.23);
    if (_detach) then {
        if (_release < 0) then {_release = diag_tickTime; _args set [6,_release];};
        private _t = ((diag_tickTime - _release) / 0.38) min 1;
        _hand = _lastGrip vectorAdd ((_rest vectorDiff _lastGrip) vectorMultiply (_t*_t*(3-2*_t)));
    } else {
        _args set [5,_hand];
    };
    // Choose which end feeds the left shoulder once, when the handle is
    // picked up. The casualty can turn past the wrist during a drag.
    if (_socketSign == 0) then {
        _socketSign = [1,-1] select ((_axis vectorDotProduct _right) < 0);
        _args set [8,_socketSign];
    };
    _axis = _axis vectorMultiply _socketSign;
    if (_detach && {_heldAxis isNotEqualTo []}) then {_axis = _heldAxis} else {_args set [9,_axis];};
    _tension = [_body,_hand,_axis,_roots,_wraps,_right,_pools,_detach,_tension] call acme_sked_fnc_dragDrawWebbing;
    _args set [7,_tension];
},0,[_medic,_carrier,_body,_target,[[],[],[]],[],-1,0,0,[]]] call CBA_fnc_addPerFrameHandler;
