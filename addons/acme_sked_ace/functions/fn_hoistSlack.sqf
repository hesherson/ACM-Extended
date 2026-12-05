// Board-space Verlet chain. Segment lengths come from the same sewn sling as
// the loaded mesh. The eyelet and the connector socket are pinned endpoints.
params ["_rest","_end","_u","_surface","_state","_dt",["_boots",[]]];
private _root = _rest#0;
private _n = count _rest-1;
if (_state isEqualTo []) then {
    private _p = [];
    private _lengths = [];
    {
        private _t = _forEachIndex/_n;
        private _straight = _root vectorAdd ((_end vectorDiff _root) vectorMultiply _t);
        private _laid = _x vectorAdd ((_end vectorDiff (_rest#_n)) vectorMultiply _t);
        _p pushBack (_laid vectorAdd ((_straight vectorDiff _laid) vectorMultiply _u));
        if (_forEachIndex>0) then {_lengths pushBack (_x distance (_rest#(_forEachIndex-1)))};
    } forEach _rest;
    _state append [_p,+_p,_lengths];
};
_state params ["_p","_old","_lengths"];
private _friction = exp (-5*_dt);
for "_i" from 1 to (_n-1) do {
    private _a = _p#_i;
    private _v = (_a vectorDiff (_old#_i)) vectorMultiply _friction;
    _old set [_i,_a];
    _p set [_i,(_a vectorAdd _v) vectorAdd [0,0,-9.81*_dt*_dt]];
};
_p set [0,_root];
_p set [_n,_end];
for "_pass" from 0 to 7 do {
    for "_j" from 0 to (_n-1) do {
        private _i = [_j,_n-1-_j] select (_pass mod 2 == 1);
        private _a = _p#_i;
        private _b = _p#(_i+1);
        private _delta = _b vectorDiff _a;
        private _d = vectorMagnitude _delta max .0001;
        private _correction = _delta vectorMultiply (1-(_lengths#_i)/_d);
        if (_i>0) then {_p set [_i,_a vectorAdd (_correction vectorMultiply ([.5,1] select (_i+1==_n)))]};
        if (_i+1<_n) then {_p set [_i+1,_b vectorDiff (_correction vectorMultiply ([.5,1] select (_i==0)))]};
    };
    for "_i" from 1 to (_n-1) do {
        private _a = _p#_i;
        private _floor = .005;
        private _ix = ((_a#0)+.35)/.05;
        private _iy = ((_a#1)+.80)/.05;
        if (_ix>=0 && {_ix<14} && {_iy>=0} && {_iy<30} && {_a distance2D _root>.032}) then {
            private _x0 = floor _ix;
            private _y0 = floor _iy;
            private _fx = _ix-_x0;
            private _fy = _iy-_y0;
            private _s = _surface#_x0;
            private _t = _surface#(_x0+1);
            _floor = .007 + (1-_fx)*((1-_fy)*(_s#_y0)+_fy*(_s#(_y0+1)))
                + _fx*((1-_fy)*(_t#_y0)+_fy*(_t#(_y0+1)));
        };
        // A moving fold can otherwise sweep underneath a planted boot. Project
        // the centreline outside the heel-to-toe capsule, including the web edge.
        {
            _x params ["_ankle","_forward"];
            if (abs ((_a#2)-(_ankle#2)) < .17 && {_a distance2D _ankle < .37}) then {
                private _flat = _a vectorDiff _ankle;
                _flat set [2,0];
                private _along = ((_flat vectorDotProduct _forward) max -.075) min .205;
                private _outside = _flat vectorDiff (_forward vectorMultiply _along);
                private _gap = vectorMagnitude _outside;
                if (_gap < .109) then {
                    private _normal = if (_gap>.0001) then {_outside vectorMultiply (1/_gap)} else {_forward vectorCrossProduct [0,0,1]};
                    _a = _a vectorAdd (_normal vectorMultiply (.109-_gap));
                    _p set [_i,_a];
                };
            };
        } forEach _boots;
        if ((_a#2)<_floor) then {
            _a set [2,_floor];
            if (_pass==7) then {_old set [_i,(_old#_i) vectorAdd ((_a vectorDiff (_old#_i)) vectorMultiply .6)]};
        };
    };
};
_p
