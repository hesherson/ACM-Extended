/* Short-axis atlas in patient coordinates. x is relative to the site's
   vessel axis, positive toward the side specified by _sign. y is a fraction
   of the displayed depth. The neck scan promotes a visible IJ to a second target. */
params ["_index","_center","_sign","_along","_loss","_arrest"];
private _other = [];
private _landmarks = [];
private _t = (_along / 0.08) max -1 min 1;
private _depth = [3.5,3,2.5,4,5,2,4] select _index;
private _y = [0.264,0.243,0.243,0.30,0.466,0.219,0.196] select _index;
private _fill = [0.82 * _loss,1] select _arrest;
private _add = {
    params ["_xRel","_yRel","_w","_h","_kind"];
    private _cx = _center + _sign * _xRel;
    if (_cx + _w < -0.06 || {_cx - _w > 1.06}) exitWith {};
    if (_kind == 9) then {
        _w = _w * (1-0.245*_fill);
        _h = _h * (1-0.65*_fill);
    };
    private _item = [_cx,_yRel,_w,_h,_kind];
    if (_kind in [1,9]) then {_other pushBack _item;} else {_landmarks pushBack _item;};
};
switch (_index) do {
    case 0: {
        // Medial arm. Deep brachial bundle, median nerve and humerus.
        [-0.19,0.54,0.064,0.064,1] call _add;
        [-0.31,0.51,0.044,0.037,9] call _add;
        [-0.06,0.60,0.046,0.039,9] call _add;
        [-0.08,0.448,0.061,0.040,3] call _add;
        [0.28,0.66,0.27,0.225,4] call _add;
        [-0.22,1.08,0.33,0.319,2] call _add;
    };
    case 1: {
        // ACME uses positive _sign for the medial branch on the volar view.
        // From lateral to medial: biceps tendon, brachial artery, median nerve.
        [-0.025,0.57,0.105,0.053,8] call _add;
        [0.201,0.52,0.065,0.065,1] call _add;
        [0.370,0.55,0.066,0.043,3] call _add;
        [0.28,0.618,0.038,0.032,9] call _add;
        [-0.405,0.58,0.208,0.186,4] call _add;
        [-0.16,1.15,0.40,0.31,2] call _add;
    };
    case 2: {
        // Radial forearm. A superficial cephalic vein, sensory radial
        // nerve, deep radial artery, tendon and radius.
        [-0.14,0.345,0.044,0.026,3] call _add;
        [0.165,0.448,0.046,0.046,1] call _add;
        [0.247,0.46,0.027,0.022,9] call _add;
        [0.341,0.355,0.075,0.048,8] call _add;
        [-0.08,0.94,0.337,0.319,2] call _add;
        [0.42,0.816,0.19,0.225,4] call _add;
    };
    case 3: {
        // The GSV sits within its own fascial compartment. The deeper
        // femoral pair enters from the lateral edge, not beside the GSV.
        [-0.41,0.568,0.27,0.105,4] call _add;
        [-0.49,0.814,0.080,0.080,1] call _add;
        [-0.297,0.820,0.091,0.071,9] call _add;
        [0.111,0.79,0.263,0.212,4] call _add;
    };
    case 4: {
        // Posterior knee. Tibial nerve superficial, vein over artery.
        [0.095,0.296,0.071,0.050,3] call _add;
        [-0.047+0.06*_t,0.659,0.071,0.071,1] call _add;
        [-0.407,0.47,0.212,0.261,4] call _add;
        [0.429,0.474,0.221,0.295,4] call _add;
        [0.023,1.32,0.47,0.411,2] call _add;
    };
    case 5: {
        // Dorsal arch crosses the extensor tendons and metatarsal bases.
        [0.206,0.362,0.084,0.039,8] call _add;
        [-0.214,0.378,0.105,0.044,8] call _add;
        [0.04,0.481,0.054,0.054,1] call _add;
        [-0.066,0.489,0.035,0.027,3] call _add;
        [-0.231,0.859,0.204,0.231,2] call _add;
        [0.245,0.864,0.209,0.245,2] call _add;
    };
    case 6: {
        // Two targets in one neck section. EJ crosses superficial to SCM.
        // The jugular-carotid relationship changes down the neck.
        private _ij = -0.154 - 0.071*_t;
        private _ca = _ij - 0.228 + 0.070*_t;
        [_ij,0.449,0.135,0.109,9] call _add;
        [_ij+0.106,0.284,0.343,0.055,4] call _add;
        [_ca,0.562,0.081,0.081,1] call _add;
        [_ca-0.165,0.467,0.083,0.167,7] call _add;
        [_ca-0.418,0.685,0.156,0.34,5] call _add;
        [_ij+0.272,0.618,0.217,0.152,4] call _add;
        [_ij+0.014,1.062,0.224,0.225,2] call _add;
    };
};
[_other,_landmarks,_depth,_y]
