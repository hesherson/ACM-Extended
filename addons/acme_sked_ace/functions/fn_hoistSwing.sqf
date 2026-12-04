// A suspended, tensioned four-leg bridle is a rigid pyramid with its hinge
// at the hook. Integrate its damped angular response in the moving hook frame.
params ["_pivot","_hook","_pin","_heading","_height","_state"];
if (_state isEqualTo []) exitWith {_state append [diag_tickTime,+_pin,[0,0,0],[0,0,0],[0,0,0],[0,0,1]]};
_state params ["_last","_oldPin","_oldSpeed","_angle","_rate","_oldUp"];
private _dt = (diag_tickTime-_last) max .004 min .12;
private _speed = (_pin vectorDiff _oldPin) vectorMultiply (1/_dt);
private _smooth = 1-exp(-_dt/.11);
_speed = _oldSpeed vectorAdd ((_speed vectorDiff _oldSpeed) vectorMultiply _smooth);
private _accel = (_speed vectorDiff _oldSpeed) vectorMultiply (1/_dt);
_accel set [2,0];
private _mag = vectorMagnitude _accel;
if (_mag>8) then {_accel = _accel vectorMultiply (8/_mag)};
private _arm = _height-.14;
private _omega2 = 9.81/_arm;
private _damping = 1.05*sqrt _omega2;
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
private _upLocal = _hook vectorWorldToModel _up;
if (_upLocal distance _oldUp > .0003 || {vectorDir _pivot distance _forward > .0006}) then {
    _pivot setVectorDirAndUp [_hook vectorWorldToModel _forward,_upLocal];
};
_state set [0,diag_tickTime];
_state set [1,+_pin];
_state set [2,_speed];
_state set [3,_angle];
_state set [4,_rate];
_state set [5,_upLocal];
