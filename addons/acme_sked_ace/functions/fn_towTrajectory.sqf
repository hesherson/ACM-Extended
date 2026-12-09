// ASL grip centres at 30 Hz, ending at first support contact. The support
// callback returns [heightASL, normal] for the given world point.
params ["_roots","_start","_axis","_velocity","_length","_support"];
private _speed = vectorMagnitude _velocity;
if (_speed > 3.5) then {_velocity = _velocity vectorMultiply (3.5/_speed);};
private _path = [+_start];
private _socket = _axis vectorMultiply 0.086;
private _centres = [(_roots select 0) vectorAdd _socket,(_roots select 1) vectorDiff _socket];
private _mid = ((_centres select 0) vectorAdd (_centres select 1)) vectorMultiply 0.5;
private _half = (_centres select 1) vectorDiff _mid;
private _lengthSquared = _length^2 - (_half vectorDotProduct _half);
for "_frame" from 1 to 45 do {
    private _t = _frame/30;
    private _pos = (_start vectorAdd (_velocity vectorMultiply _t)) vectorAdd [0,0,-4.905*_t*_t];
    // Two equal sewn legs constrain the centres of their respective sockets.
    // Solve the distance to the farther root along this ray.
    private _offset = _pos vectorDiff _mid;
    private _radial = vectorNormalized _offset;
    private _along = abs (_radial vectorDotProduct _half);
    private _limit = sqrt ((_lengthSquared + _along^2) max 0) - _along;
    if (vectorMagnitude _offset > _limit) then {_pos = _mid vectorAdd (_radial vectorMultiply _limit);};
    ([_pos] call _support) params ["_floor","_normal"];
    private _height = _floor + 0.011/((_normal select 2) max 0.3);
    private _hit = (_pos select 2) <= _height;
    if (_hit) then {
        _pos set [2,_height];
        // Landing on a higher step changes Z after the tether projection.
        // Limit the horizontal radius at that height for both sockets.
        private _horizontal = _pos vectorDiff [_mid select 0,_mid select 1,_height];
        private _direction = vectorNormalized _horizontal;
        private _reach = vectorMagnitude _horizontal;
        {
            private _delta = [_mid select 0,_mid select 1,_height] vectorDiff _x;
            private _d = _direction vectorDotProduct _delta;
            _reach = _reach min ((sqrt ((_d^2 + _length^2 - (_delta vectorDotProduct _delta)) max 0) - _d) max 0);
        } forEach _centres;
        _pos = [_mid select 0,_mid select 1,_height] vectorAdd (_direction vectorMultiply _reach);
    };
    _path pushBack _pos;
    if (_hit) exitWith {};
};
_path
