// Position all slots symmetrically, including the midpoint, with enough clearance between bags.
params ["_start","_end"];
private _span = _start vectorDistance _end;
private _width = _start distance2D _end;
if (_span > 5.85 || {_width < 0.8}) exitWith {[]};
// Keep the outer bags clear of the pins. Reserve 25 cm per bag, including swing room.
private _padding = (0.12 * _width) max 0.14 min 0.36;
private _halfWidth = _width / 2 - _padding;
private _pairs = (floor (_halfWidth / 0.25)) min 6;
private _delta = _end vectorDiff _start;
private _dip = 0.22 min (0.055 * _span);
private _nodes = [_start];
for "_i" from (-_pairs) to _pairs do {
    private _t = 0.5 + _i * _halfWidth / (_pairs * _width);
    private _p = _start vectorAdd (_delta vectorMultiply _t);
    _nodes pushBack (_p vectorDiff [0,0,4 * _dip * _t * (1 - _t)]);
};
_nodes pushBack _end;
_nodes
