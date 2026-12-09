/* Where a slack oxygen hose is first laid (B431): the points of the line ACME_fnc_pinnedCord solves, from one
   fitting's end to the other's.
   [a, b, length, count, wayA, wayB] call ACME_fnc_hoseLay -> count + 1 points [x, y, z] (ASL), a first, b last.
   a, b: the line's two fixed ends. wayA, wayB: the way the hose leaves each of them (world, unit vectors).

   A 6 m hose between fittings half a metre apart has more than five metres to spare. The hose is drawn with the IV
   tube's bend limit (36 degrees a joint), so a fold in it shows as a kink, and a point that has come to lie against
   a casualty's head stays there: the hose has to start out the way it will lie. Laid here it leaves each fitting
   straight on, the way the fitting points, and takes up its spare length in round turns, never under a quarter of
   a metre in radius: a turn about a circle touching the first fitting's line, a straight run, and a turn about a
   circle of the same size into the second fitting, both turns the same way round, with up to two whole turns
   more about the first circle where the hose is long for that. The radius is the largest that uses up the hose's
   length to 6 cm (1 %, which the solving takes up), looked for from a metre down, first turning away from the
   other fitting (so the loop lies clear of the casualty when a bottle lies beside his head) and then the other
   way round. (The turn about a circle goes from nothing to a whole turn where the straight run lines up with the
   fitting: the length for a radius jumps there, and the whole turns more are what carry on across the jump.)

   A fitting that points up or down gives no way to go on the ground (a bottle carried on a provider's back): the
   hose is then laid in one arc of a circle of its length on the line between its ends, to the side the fittings
   point to taken together, and what hangs is left to its weight.
   The height runs evenly from one end to the other; the hose comes down from there by itself. */
params ["_a","_b","_length","_count",["_wayA",[0,0,0]],["_wayB",[0,0,0]]];
private _delta = _b vectorDiff _a;
private _points = [];
private _flatA = [_wayA#0,_wayA#1,0];
private _flatB = [_wayB#0,_wayB#1,0];
private _best = [];
private _error = 1e9;
if (vectorMagnitude _flatA > 0.3 && {vectorMagnitude _flatB > 0.3}) then {
    // headings in degrees from +x toward +y: leaving a, and arriving at b (against the way b's fitting points)
    private _headA = (_flatA#1) atan2 (_flatA#0);
    private _headB = (-(_flatB#1)) atan2 (-(_flatB#0));
    // +1 turns to the left of the heading. First the turn whose circle at a lies away from b.
    private _away = [-1,1] select ((((_a#0)-(_b#0)) * -(sin _headA) + ((_a#1)-(_b#1)) * (cos _headA)) >= 0);
    {
        private _turn = _x;
        private _radius = 1;
        while {_radius >= 0.25 && {_error > 0.06}} do {
            private _c1 = [(_a#0) - _turn*_radius*(sin _headA),(_a#1) + _turn*_radius*(cos _headA)];
            private _c2 = [(_b#0) - _turn*_radius*(sin _headB),(_b#1) + _turn*_radius*(cos _headB)];
            private _dx = (_c2#0) - (_c1#0);
            private _dy = (_c2#1) - (_c1#1);
            private _straight = sqrt (_dx*_dx + _dy*_dy);
            private _head = if (_straight < 0.001) then {_headA} else {_dy atan2 _dx};
            private _first = ((_turn*(_head-_headA)) mod 360 + 360) mod 360;
            private _second = ((_turn*(_headB-_head)) mod 360 + 360) mod 360;
            {
                private _long = _radius*(_first+360*_x+_second)*pi/180 + _straight;
                if (abs (_long-_length) < _error) then {
                    _error = abs (_long-_length);
                    _best = [_turn,_radius,_c1,_c2,_head,_first+360*_x,_straight,_long,_headA];
                };
            } forEach [0,1,2];
            _radius = _radius - 0.005;
        };
    } forEach [_away,-_away];
};
if (_error <= 0.3) exitWith {
    _best params ["_turn","_radius","_c1","_c2","_head","_first","_straight","_long","_headA"];
    private _arc = _radius*_first*pi/180;
    for "_i" from 0 to _count do {
        private _s = _long * _i / _count;
        private _p = if (_s <= _arc) then {
            private _h = _headA + _turn*(_s/_radius)*180/pi;
            [(_c1#0) + _turn*_radius*(sin _h),(_c1#1) - _turn*_radius*(cos _h)]
        } else {
            if (_s <= _arc + _straight) then {
                private _t = _s - _arc;
                [(_c1#0) + _turn*_radius*(sin _head) + _t*(cos _head),(_c1#1) - _turn*_radius*(cos _head) + _t*(sin _head)]
            } else {
                private _h = _head + _turn*((_s-_arc-_straight)/_radius)*180/pi;
                [(_c2#0) + _turn*_radius*(sin _h),(_c2#1) - _turn*_radius*(cos _h)]
            }
        };
        _points pushBack [_p#0,_p#1,(_a#2) + (_delta#2)*_i/_count];
    };
    // (the ends are the line's fixed ends exactly)
    _points set [0,+_a];
    _points set [_count,+_b];
    _points
};

// one arc on the line between the ends
private _side = vectorNormalized (_delta vectorCrossProduct [0,0,1]);
if (vectorMagnitude _side < 0.1) then {_side = [1,0,0];};
if (((_wayA vectorAdd _wayB) vectorDotProduct _side) < 0) then {_side = _side vectorMultiply -1;};
private _flat = [0,0,1] vectorCrossProduct _side;
private _chord = (abs (_delta vectorDotProduct _flat)) max 0.01;
if ((_delta vectorDotProduct _flat) < 0) then {_flat = _flat vectorMultiply -1;};
// half the arc's angle, in radians, by halving: sin(h) / h = chord / length
private _least = 0.001;
private _most = pi;
for "_n" from 1 to 24 do {
    private _try = (_least + _most) / 2;
    if ((sin (_try*180/pi)) / _try > _chord / (_length max _chord)) then {_least = _try;} else {_most = _try;};
};
private _half = (_least + _most) * 90 / pi;
private _radius = _chord / (2 * sin _half);
private _centre = (_a vectorAdd (_delta vectorMultiply 0.5)) vectorDiff (_side vectorMultiply (_radius * cos _half));
for "_i" from 0 to _count do {
    private _t = _i / _count;
    private _at = _half * (2*_t-1);
    private _p = (_centre vectorAdd (_flat vectorMultiply (_radius * sin _at))) vectorAdd (_side vectorMultiply (_radius * cos _at));
    _p set [2,(_a#2) + (_delta#2) * _t];
    _points pushBack _p;
};
_points
