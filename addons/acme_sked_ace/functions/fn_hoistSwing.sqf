// A suspended, tensioned four-leg bridle is a rigid pyramid with its hinge
// at the hook. Integrate its damped angular response in the moving hook frame.
params ["_pivot","_pin","_heading","_height","_state"];
private _bearing = attachedTo _pivot;
_state params ["_last","_oldPin","_oldSpeed","_angle","_rate","_oldAccel"];
private _elapsed = time-_last;
if (_elapsed <= 0) exitWith {};
private _dt = _elapsed min .12;
// Local PhysX velocity already describes the cable tip. On a remote owner,
// recover it from successive simulation positions using the full sample interval.
private _sample = if (local _bearing) then {velocity _bearing} else {
    (_pin vectorDiff _oldPin) vectorMultiply (1/_elapsed)
};
private _speed = _oldSpeed vectorAdd ((_sample vectorDiff _oldSpeed) vectorMultiply (1-exp(-_elapsed/.20)));
private _measured = (_speed vectorDiff _oldSpeed) vectorMultiply (1/_elapsed);
private _accel = _oldAccel vectorAdd ((_measured vectorDiff _oldAccel) vectorMultiply (1-exp(-_elapsed/.18)));
_accel set [2,0];
private _mag = vectorMagnitude _accel;
if (_mag>8) then {_accel = _accel vectorMultiply (8/_mag)};
private _arm = _height-.14;
private _omega2 = 9.81/_arm;
private _damping = 1.60*sqrt _omega2;
private _steps = ceil (_dt/.016);
private _h = _dt/_steps;
for "_i" from 1 to _steps do {
    private _dd = ((_angle vectorMultiply -_omega2) vectorDiff (_rate vectorMultiply _damping)) vectorDiff (_accel vectorMultiply (1/_arm));
    _rate = _rate vectorAdd (_dd vectorMultiply _h);
    _angle = _angle vectorAdd (_rate vectorMultiply _h);
    private _length = vectorMagnitude _angle;
    if (_length > .25) then {
        private _axis = _angle vectorMultiply (1/_length);
        _angle = _axis vectorMultiply .25;
        _rate = _rate vectorDiff (_axis vectorMultiply (0 max (_rate vectorDotProduct _axis)));
    };
};
private _up = [-(_angle#0),-(_angle#1),sqrt (1-(_angle vectorDotProduct _angle))];
private _forward = vectorNormalized (_heading vectorDiff (_up vectorMultiply (_up vectorDotProduct _heading)));
// The native attachment pins the bearing even between server frames. Express
// the bridle orientation in swivel axes while the cable carries its mass.
private _upLocal = _bearing vectorWorldToModel _up;
if (vectorUp _pivot distance _up > .0003 || {vectorDir _pivot distance _forward > .0006}) then {
    _pivot setVectorDirAndUp [_bearing vectorWorldToModel _forward,_upLocal];
};
_state set [0,time];
_state set [1,+_pin];
_state set [2,_speed];
_state set [3,_angle];
_state set [4,_rate];
_state set [5,_accel];
