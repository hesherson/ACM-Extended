// ACME eFAST (dev only): the chest map library and the scan core's shared helpers.
// The chest map part is the port of _review/efast-proof/EF2.VR/fn.sqf (proof 2), EFP_ -> ACME_EFAST_; the helpers
// after it (bones, frame, screen, rays, sampling, placement, view, cursor chase, logging) are the port of the
// same proof's ef2.sqf. Called once from ACME_fnc_efastInit, after data/nodes.sqf. Defines code in missionNamespace.
// The chest map: th = degrees round the trunk axis (0 = midline, + = the casualty's right), v = m along the trunk
// from spine3 toward the head. ACME_EFAST_rho holds the fitted radius on a grid over that map.

ACME_EFAST_th0 = -125; ACME_EFAST_dth = 5; ACME_EFAST_nth = 51;
ACME_EFAST_v0 = -0.28; ACME_EFAST_dv = 0.02; ACME_EFAST_nv = 23;
ACME_EFAST_vTop = ACME_EFAST_vN - ACME_EFAST_topDrop;
ACME_EFAST_skin = ACME_EFAST_skinDefault;
// the settings (ACME_fnc_efastInit registers them with CBA before this runs): only a missing one gets its default
if (isNil "ACME_EFAST_sens") then {ACME_EFAST_sens = 0.4;};            // m of skin per unit of mouse movement (relative mode)
if (isNil "ACME_EFAST_mouseMode") then {ACME_EFAST_mouseMode = 0;};    // 0 the probe follows the cursor, 1 relative mouse movement
if (isNil "ACME_EFAST_viewMode") then {ACME_EFAST_viewMode = 0;};      // 0 the medic's forward at the top, 1 the casualty's head
if (isNil "ACME_EFAST_debug") then {ACME_EFAST_debug = false;};
if (isNil "ACME_allowUltrasound") then {ACME_allowUltrasound = true;};
ACME_EFAST_stepMax = 0.03;             // m of skin per mouse event (relative mode) or per frame (cursor mode) at most
ACME_EFAST_wheelStep = 15;             // degrees of probe rotation per wheel notch
ACME_EFAST_jacTh = 40;                 // the screen directions are read on the front of the chest (see ACME_EFAST_jac)
ACME_EFAST_subDrop = 0.03;             // the probe may go this far below the costal margin (the view under the margin)
ACME_EFAST_subDropFront = 0.03;        // pass 6: extra drop in front (full within 20 deg of the midline, none past 40)
ACME_EFAST_fitRound = 7; ACME_EFAST_fitAlong = 4;      // smoothing passes of the fit: where proof 2's search ended
ACME_EFAST_deadPx = 1;                 // cursor mode: nearer than this to the cursor the probe rests (no jitter)
ACME_EFAST_freeMin = 300;              // rays that must find free chest for a scan to start (proof 2: 825 of 1173)
ACME_EFAST_armClamp = true;
ACME_EFAST_limL = []; ACME_EFAST_limR = [];
ACME_EFAST_webStats = []; ACME_EFAST_webReadyIn = -1; ACME_EFAST_webLoadedIn = -1; ACME_EFAST_webLast = "";     // the panel's live picture (ACME_EFAST_webMsg)
ACME_EFAST_rho = []; ACME_EFAST_raw = []; ACME_EFAST_flag = []; ACME_EFAST_filled = [];
ACME_EFAST_on = false; ACME_EFAST_th = 0; ACME_EFAST_v = 0; ACME_EFAST_psi = 0; ACME_EFAST_moves = 0; ACME_EFAST_direct = 0;
// what the scan core keeps besides the contract's session variables (all idle here)
ACME_EFAST_bn = createHashMap;                         // bone key -> [selection name, lookup mode]
ACME_EFAST_tip = [0, 0, 0];                            // the probe model's contact face in its own axes
ACME_EFAST_boxL = [0, 0, 0]; ACME_EFAST_boxC = [0, 0, 0];      // box center on the sternum: in the chest frame, in the world
ACME_EFAST_onTerrain = true; ACME_EFAST_floorZ = 0;    // what the casualty lies on (see ACME_EFAST_groundSet)
ACME_EFAST_live = false;                               // ACME_fnc_efastBegin has set things up that a stop must take down
ACME_EFAST_stopping = false;                           // ACME_fnc_efastStop is running (its own dialog close calls it again)
ACME_EFAST_pending = false; ACME_EFAST_pendingId = 0;  // between ACME_fnc_efastStart and ACME_fnc_efastBegin
ACME_EFAST_pendMed = objNull; ACME_EFAST_pendCas = objNull;
ACME_EFAST_posed = false;                              // the medic is fixed to the casualty in the scan's kneel
ACME_EFAST_efh = -1; ACME_EFAST_killEH = -1;           // handler ids
ACME_EFAST_view0 = ""; ACME_EFAST_weapon0 = ""; ACME_EFAST_anim0 = "";    // the medic before the scan
ACME_EFAST_kneel = "ACME_CPR_Hold";
ACME_EFAST_casAt = [0, 0, 0];                          // where the casualty lay when the scan began
ACME_EFAST_camSet = [];                                // [pos ASL, dir, up] the camera was last put to
ACME_EFAST_chaseCur = []; ACME_EFAST_chaseDone = false; ACME_EFAST_chaseErr = -1;
ACME_EFAST_zSeen = [-1, ""];                           // [frame, source] of the last wheel notch (see ACME_fnc_efastMouseZ)
ACME_EFAST_panelNext = 0; ACME_EFAST_logNext = 0; ACME_EFAST_animNext = 0; ACME_EFAST_animFix = 0; ACME_EFAST_gestFix = 0; ACME_EFAST_reachAt = 0;
ACME_EFAST_costSum = 0; ACME_EFAST_costMax = 0; ACME_EFAST_costN = 0;
// the picture's loops (ACME_fnc_efastTick, ACME_fnc_efastImage): breath and heart phase 0..1, the rates that drive them, last advance
ACME_EFAST_breathPh = 0; ACME_EFAST_pulsePh = 0; ACME_EFAST_rrNow = 0; ACME_EFAST_hrNow = 0; ACME_EFAST_phAt = 0;

// ---- logging: RPT lines "ACME_EFAST| ...", only with the debug setting on -------------------------------------------
ACME_EFAST_log = {
    if (missionNamespace getVariable ["ACME_EFAST_debug", false]) then {diag_log text ("ACME_EFAST| " + _this);};
};
ACME_EFAST_rn = {
    params ["_v", "_k"];
    if (isNil "_v") exitWith {"nil"};
    if (_v isEqualType 0) exitWith {round (_v * _k) / _k};
    if (_v isEqualType []) exitWith {_v apply {[_x, _k] call ACME_EFAST_rn}};
    _v
};
ACME_EFAST_r3 = {[_this, 1000] call ACME_EFAST_rn};
ACME_EFAST_r2 = {[_this, 100] call ACME_EFAST_rn};
ACME_EFAST_r1 = {[_this, 10] call ACME_EFAST_rn};
ACME_EFAST_ang = {acos ((((_this select 0) vectorDotProduct (_this select 1)) min 1) max -1)};

// ---- the box ---------------------------------------------------------------------------------------------------
// bottom edge = the costal margin: m along the trunk at the angle _this
ACME_EFAST_vBot = {
    private _a = abs _this;
    private _n = count ACME_EFAST_marginTab;
    private _d = (ACME_EFAST_marginTab select (_n - 1)) select 1;
    private _done = false;
    for "_i" from 1 to (_n - 1) do {
        if (!_done) then {
            (ACME_EFAST_marginTab select _i) params ["_t1", "_d1"];
            if (_a <= _t1) then {
                (ACME_EFAST_marginTab select (_i - 1)) params ["_t0", "_d0"];
                _d = _d0 + (_d1 - _d0) * (_a - _t0) / (_t1 - _t0);
                _done = true;
            };
        };
    };
    ACME_EFAST_vN - _d
};
// how far round the chest the lying arms leave free at the height _this: [lo, hi] degrees
ACME_EFAST_thLim = {
    if (!ACME_EFAST_armClamp || {ACME_EFAST_limL isEqualTo []}) exitWith {[-ACME_EFAST_thMax, ACME_EFAST_thMax]};
    private _y = (((_this - ACME_EFAST_v0) / ACME_EFAST_dv) max 0) min (ACME_EFAST_nv - 1.001);
    private _j = floor _y; private _f = _y - _j;
    [((ACME_EFAST_limL select _j) * (1 - _f) + (ACME_EFAST_limL select (_j + 1)) * _f) max -ACME_EFAST_thMax,
     ((ACME_EFAST_limR select _j) * (1 - _f) + (ACME_EFAST_limR select (_j + 1)) * _f) min ACME_EFAST_thMax]
};
// as proof 2, but the lower edge lies ACME_EFAST_subDrop below the costal margin: the picture under the margin
// (liver, spleen, the fluid view) must be within reach
ACME_EFAST_clampState = {
    ACME_EFAST_v = (ACME_EFAST_v max (-0.19 - ACME_EFAST_subDrop)) min ACME_EFAST_vTop;
    private _lim = ACME_EFAST_v call ACME_EFAST_thLim;
    ACME_EFAST_th = (ACME_EFAST_th max (_lim select 0)) min (_lim select 1);
    // pass 6: under the xiphoid the probe may go 3 cm further (the heart window, aimed up under the sternum)
    private _drop = ACME_EFAST_subDrop + ACME_EFAST_subDropFront * ((((40 - abs ACME_EFAST_th) / 20) max 0) min 1);
    ACME_EFAST_v = (ACME_EFAST_v max ((ACME_EFAST_th call ACME_EFAST_vBot) - _drop)) min ACME_EFAST_vTop;
};

// ---- the fitted surface ------------------------------------------------------------------------------------------
ACME_EFAST_rhoAt = {
    params ["_th", "_v"];
    private _x = (((_th - ACME_EFAST_th0) / ACME_EFAST_dth) max 0) min (ACME_EFAST_nth - 1.001);
    private _y = (((_v - ACME_EFAST_v0) / ACME_EFAST_dv) max 0) min (ACME_EFAST_nv - 1.001);
    private _i = floor _x; private _j = floor _y;
    private _fx = _x - _i; private _fy = _y - _j;
    private _r0 = ACME_EFAST_rho select _j; private _r1 = ACME_EFAST_rho select (_j + 1);
    ((_r0 select _i) * (1 - _fx) + (_r0 select (_i + 1)) * _fx) * (1 - _fy) + ((_r1 select _i) * (1 - _fx) + (_r1 select (_i + 1)) * _fx) * _fy
};
// a point of the fitted surface; _fr = [spine3, right, up, normal] of the chest (world, or the chest's own axes)
ACME_EFAST_pt = {
    params ["_fr", "_th", "_v"];
    _fr params ["_o", "_r", "_up", "_n"];
    private _rho = [_th, _v] call ACME_EFAST_rhoAt;
    ((_o vectorAdd (_r vectorMultiply (ACME_EFAST_axisR + _rho * sin _th))) vectorAdd (_n vectorMultiply (ACME_EFAST_axisN + _rho * cos _th))) vectorAdd (_up vectorMultiply _v)
};
// [point of the fit, outward normal, the same point on the visible skin]
ACME_EFAST_surfAt = {
    params ["_fr", "_th", "_v"];
    private _p = [_fr, _th, _v] call ACME_EFAST_pt;
    private _a = ([_fr, _th + ACME_EFAST_dth, _v] call ACME_EFAST_pt) vectorDiff ([_fr, _th - ACME_EFAST_dth, _v] call ACME_EFAST_pt);
    private _b = ([_fr, _th, _v + ACME_EFAST_dv] call ACME_EFAST_pt) vectorDiff ([_fr, _th, _v - ACME_EFAST_dv] call ACME_EFAST_pt);
    private _nn = vectorNormalized (_b vectorCrossProduct _a);
    private _d = ((_fr select 3) vectorMultiply (cos _th)) vectorAdd ((_fr select 1) vectorMultiply (sin _th));
    if ((_nn vectorDotProduct _d) < 0) then {_nn = _nn vectorMultiply -1;};
    [_p, _nn, _p vectorAdd (_nn vectorMultiply ACME_EFAST_skin)]
};

// ---- fitting: fill the holes, smooth, give the smoothing's shrink back ("twicing") ------------------------------------
ACME_EFAST_fill = {
    private _g = _this apply {+_x};
    private _okRows = [];
    {
        private _row = _x; private _j = _forEachIndex;
        private _valid = [];
        {if (_x > 0) then {_valid pushBack _forEachIndex;};} forEach _row;
        if ((count _valid) > 0) then {
            _okRows pushBack _j;
            private _src = +_row;
            for "_i" from 0 to ((count _row) - 1) do {
                if ((_src select _i) <= 0) then {
                    private _l = -1; private _rr = -1;
                    {if (_x < _i) then {_l = _x;}; if (_x > _i && {_rr < 0}) then {_rr = _x;};} forEach _valid;
                    if (_l >= 0 && {_rr >= 0}) then {
                        _row set [_i, (_src select _l) + ((_src select _rr) - (_src select _l)) * (_i - _l) / (_rr - _l)];
                    } else {
                        _row set [_i, _src select (if (_l >= 0) then {_l} else {_rr})];
                    };
                };
            };
        };
    } forEach _g;
    {
        private _j = _forEachIndex;
        if !(_j in _okRows) then {
            private _best = -1; private _bd = 1000000;
            {if ((abs (_x - _j)) < _bd) then {_bd = abs (_x - _j); _best = _x;};} forEach _okRows;
            if (_best >= 0) then {_g set [_j, +(_g select _best)];};
        };
    } forEach _g;
    _g
};
ACME_EFAST_blur1 = {
    private _a = _this; private _n = count _a; private _o = [];
    for "_i" from 0 to (_n - 1) do {
        _o pushBack (((_a select ((_i - 2) max 0)) + 4 * (_a select ((_i - 1) max 0)) + 6 * (_a select _i)
            + 4 * (_a select ((_i + 1) min (_n - 1))) + (_a select ((_i + 2) min (_n - 1)))) / 16);
    };
    _o
};
ACME_EFAST_smooth = {
    params ["_g", "_pt", "_pv"];
    private _s = _g apply {+_x};
    for "_k" from 1 to _pt do {_s = _s apply {_x call ACME_EFAST_blur1};};
    for "_k" from 1 to _pv do {
        private _nv = count _s; private _nt = count (_s select 0);
        private _cols = [];
        for "_i" from 0 to (_nt - 1) do {_cols pushBack ((_s apply {_x select _i}) call ACME_EFAST_blur1);};
        _s = [];
        for "_j" from 0 to (_nv - 1) do {_s pushBack (_cols apply {_x select _j});};
    };
    _s
};
ACME_EFAST_gridOp = {      // [a, b, sign]: a + sign * b, cell by cell
    params ["_a", "_b", "_sg"];
    private _o = [];
    {
        private _rb = _b select _forEachIndex;
        private _row = [];
        {_row pushBack (_x + _sg * (_rb select _forEachIndex));} forEach _x;
        _o pushBack _row;
    } forEach _a;
    _o
};
ACME_EFAST_fit = {
    params ["_raw", "_pt", "_pv"];
    private _s1 = [_raw, _pt, _pv] call ACME_EFAST_smooth;
    private _s2 = [[_raw, _s1, -1] call ACME_EFAST_gridOp, _pt, _pv] call ACME_EFAST_smooth;
    [_s1, _s2, 1] call ACME_EFAST_gridOp
};
// the fit's tilt change between neighbours 5 mm apart on the skin, over the whole box: [max deg, mean deg, [th, v] of the max, samples]
ACME_EFAST_tiltStat = {
    private _fr = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, -1]];
    private _mx = 0; private _sum = 0; private _cnt = 0; private _at = [0, 0];
    private _v = -0.18;
    while {_v <= ACME_EFAST_vTop + 0.0001} do {
        private _th = -ACME_EFAST_thMax; private _prev = [];
        while {_th <= ACME_EFAST_thMax} do {
            if (_v >= ((_th call ACME_EFAST_vBot) - 0.0101)) then {
                private _nn = ([_fr, _th, _v] call ACME_EFAST_surfAt) select 1;
                if (_prev isNotEqualTo []) then {
                    private _a = acos (((_nn vectorDotProduct _prev) min 1) max -1);
                    _sum = _sum + _a; _cnt = _cnt + 1;
                    if (_a > _mx) then {_mx = _a; _at = [_th, _v];};
                };
                _prev = _nn;
            } else {_prev = [];};
            _th = _th + (0.005 / ((([_th, _v] call ACME_EFAST_rhoAt) max 0.05) * 0.0174533));
        };
        _v = _v + 0.02;
    };
    private _th = -ACME_EFAST_thMax;
    while {_th <= ACME_EFAST_thMax} do {
        private _v = _th call ACME_EFAST_vBot; private _prev = [];
        while {_v <= ACME_EFAST_vTop + 0.0001} do {
            private _nn = ([_fr, _th, _v] call ACME_EFAST_surfAt) select 1;
            if (_prev isNotEqualTo []) then {
                private _a = acos (((_nn vectorDotProduct _prev) min 1) max -1);
                _sum = _sum + _a; _cnt = _cnt + 1;
                if (_a > _mx) then {_mx = _a; _at = [_th, _v];};
            };
            _prev = _nn;
            _v = _v + 0.005;
        };
        _th = _th + 7.5;
    };
    [_mx, _sum / (_cnt max 1), _at, _cnt]
};
// how far the fit is from what was measured, inside the box: [mean mm, rms mm, max mm]
ACME_EFAST_fitError = {
    private _sum = 0; private _sq = 0; private _mx = 0; private _cnt = 0;
    for "_j" from 0 to (ACME_EFAST_nv - 1) do {
        private _v = ACME_EFAST_v0 + _j * ACME_EFAST_dv;
        for "_i" from 0 to (ACME_EFAST_nth - 1) do {
            private _th = ACME_EFAST_th0 + _i * ACME_EFAST_dth;
            if ((abs _th) <= ACME_EFAST_thMax && {_v <= ACME_EFAST_vTop + 0.01} && {_v >= (_th call ACME_EFAST_vBot) - 0.01} && {((ACME_EFAST_raw select _j) select _i) > 0}) then {
                private _e = (((ACME_EFAST_rho select _j) select _i) - ((ACME_EFAST_raw select _j) select _i)) * 1000;
                _sum = _sum + _e; _sq = _sq + _e * _e; _mx = _mx max (abs _e); _cnt = _cnt + 1;
            };
        };
    };
    [_sum / (_cnt max 1), sqrt (_sq / (_cnt max 1)), _mx]
};
// per height: how far round each side the chest is free (flags: 0 free, 1 an arm lies over it, 2 nothing hit, 3 on the ground)
ACME_EFAST_limits = {
    ACME_EFAST_limL = []; ACME_EFAST_limR = [];
    private _i0 = round (-ACME_EFAST_th0 / ACME_EFAST_dth);
    {
        private _fl = _x;
        private _l = _i0; private _r = _i0;
        if ((_fl select _i0) == 0) then {
            while {_r < ACME_EFAST_nth - 1 && {(_fl select (_r + 1)) == 0}} do {_r = _r + 1;};
            while {_l > 0 && {(_fl select (_l - 1)) == 0}} do {_l = _l - 1;};
        };
        ACME_EFAST_limL pushBack (if (_l == 0) then {ACME_EFAST_th0} else {ACME_EFAST_th0 + _l * ACME_EFAST_dth + 6});
        ACME_EFAST_limR pushBack (if (_r == ACME_EFAST_nth - 1) then {-ACME_EFAST_th0} else {ACME_EFAST_th0 + _r * ACME_EFAST_dth - 6});
    } forEach ACME_EFAST_flag;
};

// ---- reach poses: the nearest of the built poses, measured over the skin ------------------------------------------------
ACME_EFAST_nodeDist = {
    params ["_th", "_v", "_i"];
    private _k = (([_th, _v] call ACME_EFAST_rhoAt) max 0.05) * 0.0174533;
    private _nd = ACME_EFAST_nodes select _i;
    sqrt (((_th - (_nd select 0)) * _k) ^ 2 + (_v - (_nd select 1)) ^ 2)
};
ACME_EFAST_nodeAt = {
    params ["_th", "_v"];
    private _best = 0; private _bd = 1000000;
    {
        private _d = [_th, _v, _forEachIndex] call ACME_EFAST_nodeDist;
        if (_d < _bd) then {_bd = _d; _best = _forEachIndex;};
    } forEach ACME_EFAST_nodes;
    _best
};

// ---- the probe's own axis: the skin normal, lifted where its tail would go into the ground ------------------------------
ACME_EFAST_axisFix = {
    params ["_p", "_nn", "_h"];
    private _s = ((0.015 - _h) / ACME_EFAST_tailLen) min 0.999;
    if ((_nn select 2) >= _s) exitWith {_nn};
    private _hz = [_nn select 0, _nn select 1, 0];
    if ((vectorMagnitude _hz) < 0.001) exitWith {[0, 0, 1]};
    ((vectorNormalized _hz) vectorMultiply (sqrt ((1 - _s * _s) max 0))) vectorAdd [0, 0, _s]
};

// ---- input ---------------------------------------------------------------------------------------------------------------
// Where the two chest directions (round the chest, along the trunk) point on the screen, px per m of skin:
// [[ax, ay], [bx, by]], or [] with nothing on the screen. Read at the probe's own place on the front of the chest;
// past +-ACME_EFAST_jacTh the front's directions are kept, so that a mouse stroke carries the probe on round the flank
// (read at the flank itself the skin turns edge-on to the eye and the probe would stick at the outline).
ACME_EFAST_jac = {
    private _fr = call ACME_EFAST_frame;
    private _thr = (ACME_EFAST_th max -ACME_EFAST_jacTh) min ACME_EFAST_jacTh;
    private _p0 = ([_fr, _thr, ACME_EFAST_v] call ACME_EFAST_surfAt) select 2;
    private _p1 = ([_fr, _thr + 2, ACME_EFAST_v] call ACME_EFAST_surfAt) select 2;
    private _p2 = ([_fr, _thr, ACME_EFAST_v + 0.01] call ACME_EFAST_surfAt) select 2;
    private _s0 = _p0 call ACME_EFAST_scr; private _s1 = _p1 call ACME_EFAST_scr; private _s2 = _p2 call ACME_EFAST_scr;
    if (_s0 isEqualTo [] || {_s1 isEqualTo []} || {_s2 isEqualTo []}) exitWith {[]};
    private _l1 = (_p0 distance _p1) max 0.0005; private _l2 = (_p0 distance _p2) max 0.0005;
    [[((_s1 select 0) - (_s0 select 0)) / _l1, ((_s1 select 1) - (_s0 select 1)) / _l1],
     [((_s2 select 0) - (_s0 select 0)) / _l2, ((_s2 select 1) - (_s0 select 1)) / _l2]]
};
// a screen direction (x right, y DOWN, as the mouse reports it) -> the unit direction on the skin [round the chest, toward the head]
ACME_EFAST_mouseDir = {
    params ["_mx", "_my"];
    private _J = call ACME_EFAST_jac;
    if (_J isEqualTo []) exitWith {[-_mx, -_my]};
    (_J select 0) params ["_ax", "_ay"]; (_J select 1) params ["_bx", "_by"];
    private _m11 = _ax * _ax + _bx * _bx; private _m12 = _ax * _ay + _bx * _by; private _m22 = _ay * _ay + _by * _by;
    private _lam = 0.02 * (_m11 + _m22) + 0.000001;
    _m11 = _m11 + _lam; _m22 = _m22 + _lam;
    private _det = _m11 * _m22 - _m12 * _m12;
    private _y0 = (_m22 * _mx - _m12 * _my) / _det; private _y1 = (_m11 * _my - _m12 * _mx) / _det;
    private _al = _ax * _y0 + _ay * _y1; private _be = _bx * _y0 + _by * _y1;
    private _l = sqrt (_al * _al + _be * _be);
    if (_l < 0.000000001) exitWith {[0, 0]};
    [_al / _l, _be / _l]
};
// the real handler of relative mouse movement: MouseMoving on the dialog gives [display, dx, dy]. It does not ask
// for the mouse mode (ACME_fnc_efastMouseMove does): the scripted drivers below go through it in either mode.
ACME_EFAST_fnc_mouseMoving = {
    params ["", ["_dx", 0], ["_dy", 0]];
    if (!ACME_EFAST_on) exitWith {};
    private _mm = sqrt (_dx * _dx + _dy * _dy);
    if (_mm < 0.0000001) exitWith {};
    private _ab = [_dx / _mm, _dy / _mm] call ACME_EFAST_mouseDir;
    private _len = (ACME_EFAST_sens * _mm) min ACME_EFAST_stepMax;
    private _rho = ([ACME_EFAST_th, ACME_EFAST_v] call ACME_EFAST_rhoAt) max 0.05;
    ACME_EFAST_th = ACME_EFAST_th + (_ab select 0) * _len / (_rho * 0.0174533);
    ACME_EFAST_v = ACME_EFAST_v + (_ab select 1) * _len;
    call ACME_EFAST_clampState;
    ACME_EFAST_moves = ACME_EFAST_moves + 1;
};
// the real handler: MouseZChanged gives [display, scroll]. Wheel up turns the marker counterclockwise as the provider
// looks down on the probe (from "toward the head" to "toward the casualty's right").
ACME_EFAST_fnc_mouseZ = {
    params ["", ["_z", 0]];
    if (_z == 0) exitWith {};
    ACME_EFAST_psi = ACME_EFAST_psi + ACME_EFAST_wheelStep * (if (_z > 0) then {1} else {-1});
    if (ACME_EFAST_psi > 180) then {ACME_EFAST_psi = ACME_EFAST_psi - 360;};
    if (ACME_EFAST_psi <= -180) then {ACME_EFAST_psi = ACME_EFAST_psi + 360;};
};
// scripted driver: one mouse event toward a place on the chest map, sent through the handler. Gives the skin distance left.
ACME_EFAST_gotoStep = {
    params ["_tt", "_tv"];
    private _rho = ([ACME_EFAST_th, ACME_EFAST_v] call ACME_EFAST_rhoAt) max 0.05;
    private _al = (_tt - ACME_EFAST_th) * _rho * 0.0174533; private _be = _tv - ACME_EFAST_v;
    private _d = sqrt (_al * _al + _be * _be);
    if (_d < 0.0003) exitWith {_d};
    private _J = call ACME_EFAST_jac;
    private _sx = -_al; private _sy = -_be;
    if (_J isNotEqualTo []) then {
        _sx = _al * ((_J select 0) select 0) + _be * ((_J select 1) select 0);
        _sy = _al * ((_J select 0) select 1) + _be * ((_J select 1) select 1);
    };
    private _sl = sqrt (_sx * _sx + _sy * _sy);
    if (_sl < 0.000001) exitWith {ACME_EFAST_th = _tt; ACME_EFAST_v = _tv; call ACME_EFAST_clampState; ACME_EFAST_direct = ACME_EFAST_direct + 1; call ACME_EFAST_chaseHold; 0};
    private _mag = (_d min ACME_EFAST_stepMax) / ACME_EFAST_sens;
    [displayNull, _sx / _sl * _mag, _sy / _sl * _mag] call ACME_EFAST_fnc_mouseMoving;
    // in cursor mode the probe would be drawn straight back to the cursor: it stays where the driver put it until
    // the cursor moves again
    call ACME_EFAST_chaseHold;
    _d
};
// to a place and stop: [events sent, skin distance left]
ACME_EFAST_goto = {
    params ["_tt", "_tv"];
    private _n = 0; private _d = 1; private _last = 1000; private _stuck = 0;
    while {_n < 120 && {_d > 0.0005} && {_stuck < 4}} do {
        _d = [_tt, _tv] call ACME_EFAST_gotoStep;
        if (_d > _last - 0.0002) then {_stuck = _stuck + 1;} else {_stuck = 0;};
        _last = _d;
        _n = _n + 1;
    };
    private _rho = ([ACME_EFAST_th, ACME_EFAST_v] call ACME_EFAST_rhoAt) max 0.05;
    [_n, sqrt (((_tt - ACME_EFAST_th) * _rho * 0.0174533) ^ 2 + (_tv - ACME_EFAST_v) ^ 2)]
};

// =============================================================================================================
// the scan core's helpers: port of proof 2's ef2.sqf (EFP_resolve, EFP_bp, EFP_bw, EFP_frame, EFP_scr, EFP_rayRho,
// EFP_sampleAll, EFP_put, EFP_gapNow, EFP_view), and what the cursor mode needs on top
// =============================================================================================================

// ---- who may scan whom: shared by the action's condition, the start and the watchdog ---------------------------
// a medic who can act: alive, awake, on foot, on this machine
ACME_EFAST_canAct = {
    params [["_m", objNull]];
    !isNull _m && {alive _m} && {local _m} && {isNull objectParent _m} && {!(_m getVariable ["ACE_isUnconscious", false])}
};
// A medic whose hands the mod already holds: an IV bag held up (one or two: ACME_hang_Active, ACME_hang2_Active,
// fn_hangBagStart.sqf, fn_hangBagSecond.sqf) or direct pressure (ACME_DP_Active). Both keep their own arm pose
// alive from their own ticks; the scan needs both arms, so it does not start on top of them.
ACME_EFAST_handsBusy = {
    params [["_m", objNull]];
    !isNull _m && {(_m getVariable ["ACME_hang_Active", false]) isEqualTo true
        || {(_m getVariable ["ACME_hang2_Active", false]) isEqualTo true}
        || {(_m getVariable ["ACME_DP_Active", false]) isEqualTo true}}
};
// lying as the mod tells it: ACE unconscious, or ACM's lying state (a bool, on some paths a number)
ACME_EFAST_lying = {
    params [["_p", objNull]];
    if (isNull _p) exitWith {false};
    if (_p getVariable ["ACE_isUnconscious", false]) exitWith {true};
    private _l = _p getVariable ["ACM_core_Lying_State", false];
    if (_l isEqualType true) exitWith {_l};
    (_l isEqualType 0) && {_l > 0}
};
// on the ground by himself: in no vehicle, fixed to nothing (a litter, a carrier, someone dragging him)
ACME_EFAST_casFree = {
    params [["_p", objNull]];
    !isNull _p && {isNull objectParent _p} && {isNull attachedTo _p} && {isNull (_p getVariable ["acme_sked_litter", objNull])}
};
// how far the chest faces up: 1 flat on his back, 0 on his side, -1 face down. Plain selection names: this runs
// before the bones are resolved (ACME_fnc_efastStart).
ACME_EFAST_supine = {
    params ["_p"];
    private _b = ["pelvis", "neck", "leftshoulder", "rightshoulder"] apply {_p modelToWorldVisualWorld (_p selectionPosition _x)};
    private _n = ((_b select 1) vectorDiff (_b select 0)) vectorCrossProduct ((_b select 3) vectorDiff (_b select 2));
    private _m = vectorMagnitude _n;
    if (_m < 0.0001) exitWith {0};
    (_n select 2) / _m
};
// Is the medic still fixed to the casualty? The mod's free-look watch (acm_extended fn_poseFreeWatch.sqf, every
// frame on a player's machine) lets go of a player who has stood still for 0.6 s attached in an acme_cpr* pose,
// which the scan's kneel ACME_CPR_Hold is, and holds him at the same place without the attachment (collision with
// the casualty off) so that the game gives him his look back. Measured in pass 3's run: 0.6 s after the begin.
// That hold counts as fixed: its anchor is in ACME_poseFree select 0, and ACME_fnc_poseReattach attaches him again.
ACME_EFAST_heldBy = {
    params ["_m", "_c"];
    if (isNull _m || {isNull _c}) exitWith {false};
    ((attachedTo _m) isEqualTo _c) || {(((_m getVariable ["ACME_poseFree", []]) param [0, objNull]) isEqualTo _c)}
};
// the public mark on the casualty: who scans him
ACME_EFAST_claim = {
    params ["_cas", "_med"];
    if (!isNull _cas) then {_cas setVariable ["ACME_EFAST_scannedBy", _med, true];};
};
ACME_EFAST_release = {
    params ["_cas", "_med"];
    if (isNull _cas) exitWith {};
    private _by = _cas getVariable ["ACME_EFAST_scannedBy", objNull];
    if (!isNull _by && {isNull _med || {_by isEqualTo _med}}) then {_cas setVariable ["ACME_EFAST_scannedBy", objNull, true];};
};
// a short line to the medic, the way the mod's own actions speak
ACME_EFAST_say = {
    params ["_text", ["_med", objNull]];
    if (!hasInterface) exitWith {};
    if (isNil "ace_common_fnc_displayTextStructured") then {hint _text;} else {[_text, 2, _med] call ace_common_fnc_displayTextStructured;};
};

// ---- bones -------------------------------------------------------------------------------------------------
// [unit, [name, mode]] -> the bone's point in the unit's own axes
ACME_EFAST_bone = {
    params ["_u", "_nm"];
    _nm params ["_n", "_m"];
    if (_m == 0) exitWith {_u selectionPosition _n};
    if (_m == 1) exitWith {_u selectionPosition [_n, "Memory"]};
    _u selectionPosition [_n, "FireGeometry", "AveragePoint"]
};
// find the selection that gives the bone on this unit's model; true when one was found
ACME_EFAST_resolve = {
    params ["_u", "_key", "_names"];
    private _found = [];
    {
        private _n = _x;
        {
            if (_found isEqualTo []) then {
                private _p = [_u, [_n, _x]] call ACME_EFAST_bone;
                if !(_p isEqualTo [0, 0, 0]) then {
                    _found = [_n, _x];
                    if (ACME_EFAST_debug) then {(format ["bone|%1|%2|mode %3|%4", _key, _n, _x, _p call ACME_EFAST_r3]) call ACME_EFAST_log;};
                };
            };
        } forEach [0, 1, 2];
    } forEach _names;
    private _ok = _found isNotEqualTo [];
    if (!_ok) then {
        (format ["bone|%1|NOT FOUND", _key]) call ACME_EFAST_log;
        _found = [_names select 0, 0];
    };
    ACME_EFAST_bn set [_key, _found];
    _ok
};
ACME_EFAST_bp = {
    params ["_u", "_key"];
    [_u, ACME_EFAST_bn get _key] call ACME_EFAST_bone
};
ACME_EFAST_bw = {
    params ["_u", "_key"];
    _u modelToWorldVisualWorld ([_u, _key] call ACME_EFAST_bp)
};
// chest frame: origin spine3, right = left shoulder -> right shoulder, up = pelvis -> neck, normal = up x right
ACME_EFAST_frame = {
    private _c = ACME_EFAST_cas;
    private _o = [_c, "spine3"] call ACME_EFAST_bw;
    private _up = vectorNormalized (([_c, "neck"] call ACME_EFAST_bw) vectorDiff ([_c, "pelvis"] call ACME_EFAST_bw));
    private _r = ([_c, "rsh"] call ACME_EFAST_bw) vectorDiff ([_c, "lsh"] call ACME_EFAST_bw);
    _r = vectorNormalized (_r vectorDiff (_up vectorMultiply (_r vectorDotProduct _up)));
    [_o, _r, _up, _up vectorCrossProduct _r]
};
// a point given in the chest frame's own axes [right, up, normal] -> world
ACME_EFAST_frameToWorld = {
    params ["_fr", "_l"];
    (((_fr select 0) vectorAdd ((_fr select 1) vectorMultiply (_l select 0))) vectorAdd ((_fr select 2) vectorMultiply (_l select 1))) vectorAdd ((_fr select 3) vectorMultiply (_l select 2))
};
ACME_EFAST_worldToFrame = {
    params ["_fr", "_p"];
    private _d = _p vectorDiff (_fr select 0);
    [_d vectorDotProduct (_fr select 1), _d vectorDotProduct (_fr select 2), _d vectorDotProduct (_fr select 3)]
};

// ---- the ground --------------------------------------------------------------------------------------------------
// The height of what lies under a point (ASL): the first thing going down from _top that is the terrain or a real
// object. People, and whatever is fixed to the two of this scan, do not count (the way fnc_cprSpot.sqf looks for
// the provider's ground; an ignored object that is attached hides its parent too, so they are filtered by hand).
ACME_EFAST_surfaceZ = {
    params ["_at", "_top"];
    private _floor = getTerrainHeightASL _at;
    private _done = false;
    {
        if (!_done) then {
            private _obj = _x select 2;
            if (isNull _obj) then {
                _floor = (_x select 0) select 2; _done = true;
            } else {
                private _mine = _obj isKindOf "CAManBase";
                private _upO = attachedTo _obj;
                while {!_mine && {!isNull _upO}} do {
                    _mine = _upO isKindOf "CAManBase";
                    _upO = attachedTo _upO;
                };
                if (!_mine) then {_floor = (_x select 0) select 2; _done = true;};
            };
        };
    } forEach (lineIntersectsSurfaces [[_at select 0, _at select 1, _top], [_at select 0, _at select 1, _top - 3], objNull, objNull, true, 8, "GEOM", "FIRE"]);
    _floor
};
// Proof 2 took the terrain as the ground everywhere (it ran in the open). On a floor the terrain is somewhere
// else: there the floor under the chest counts, taken as level.
ACME_EFAST_groundSet = {
    params ["_at"];
    private _z = [_at, (_at select 2) + 0.1] call ACME_EFAST_surfaceZ;
    ACME_EFAST_floorZ = _z;
    ACME_EFAST_onTerrain = (abs (_z - (getTerrainHeightASL _at))) < 0.05;
};
ACME_EFAST_terr = {
    if (ACME_EFAST_onTerrain) then {getTerrainHeightASL _this} else {ACME_EFAST_floorZ}
};

// ---- the screen ------------------------------------------------------------------------------------------------
// world ASL -> the game's own screen point in UI coordinates, [] when it is not on the screen
ACME_EFAST_w2s = {
    private _s = worldToScreen (ASLToAGL _this);
    if (isNil "_s") exitWith {[]};
    if !(_s isEqualType []) exitWith {[]};
    if ((count _s) < 2) exitWith {[]};
    _s
};
// UI coordinates -> px, x right, y down (pixelW and pixelH: the same scale on both axes whatever the aspect)
ACME_EFAST_uiPx = {
    [((_this select 0) - safeZoneXAbs) / pixelW, ((_this select 1) - safeZoneY) / pixelH]
};
// world ASL -> px from the game, [] when it is not on the screen
ACME_EFAST_scr = {
    private _s = _this call ACME_EFAST_w2s;
    if (_s isEqualTo []) exitWith {[]};
    _s call ACME_EFAST_uiPx
};
// [th, v, (frame)] -> UI coordinates of the probe's VIRTUAL screen point, [] with nothing on the screen.
// Up to +-ACME_EFAST_jacTh it is the real projected skin point. Beyond, the skin turns edge-on to the eye and its
// real screen point piles up at the chest's outline (a cursor could never pull the probe round the flank): there
// the point at the limit is carried on in a straight line, in the screen direction the skin runs at the limit and
// at the limit's px per m of skin (proof 2 kept the front's directions past the limit for the same reason).
ACME_EFAST_scrVirt = {
    params ["_th", "_v", ["_fr", []]];
    if (_fr isEqualTo []) then {_fr = call ACME_EFAST_frame;};
    private _lim = ACME_EFAST_jacTh;
    if ((abs _th) <= _lim) exitWith {(([_fr, _th, _v] call ACME_EFAST_surfAt) select 2) call ACME_EFAST_w2s};
    private _sg = if (_th > 0) then {1} else {-1};
    private _p0 = ([_fr, _sg * _lim, _v] call ACME_EFAST_surfAt) select 2;
    private _p1 = ([_fr, _sg * (_lim - 2), _v] call ACME_EFAST_surfAt) select 2;
    private _s0 = _p0 call ACME_EFAST_w2s; private _s1 = _p1 call ACME_EFAST_w2s;
    if (_s0 isEqualTo [] || {_s1 isEqualTo []}) exitWith {[]};
    // m of skin from the limit to the place (the radius changes on the way: the mean of the two ends)
    private _arc = ((abs _th) - _lim) * 0.0174533 * (((([_sg * _lim, _v] call ACME_EFAST_rhoAt) max 0.05) + (([_th, _v] call ACME_EFAST_rhoAt) max 0.05)) / 2);
    private _k = _arc / ((_p0 distance _p1) max 0.0005);
    [(_s0 select 0) + ((_s0 select 0) - (_s1 select 0)) * _k, (_s0 select 1) + ((_s0 select 1) - (_s1 select 1)) * _k]
};

// ---- measuring the chest: one ray from outside toward the trunk axis: [radius or -1, flag] ---------------------------
// flags: 0 free, 1 an arm lies over it, 2 nothing hit, 3 within 3 cm of the ground
ACME_EFAST_rayRho = {
    params ["_A", "_d"];
    private _res = [-1, 2];
    private _blocked = false;
    private _hits = lineIntersectsSurfaces [_A vectorAdd (_d vectorMultiply 0.45), _A, objNull, objNull, true, 12, "FIRE", "NONE", false];
    {
        if ((_res select 0) < 0 && {(_x select 2) isEqualTo ACME_EFAST_cas}) then {
            private _names = _x param [4, []];
            if ((_names findIf {private _s = toLowerANSI _x; ("arm" in _s) || {"hand" in _s}}) >= 0) then {
                _blocked = true;
            } else {
                private _fl = [0, 1] select _blocked;
                private _p = _x select 0;
                if (_fl == 0 && {((_p select 2) - (_p call ACME_EFAST_terr)) < 0.03}) then {_fl = 3;};
                _res = [_p distance _A, _fl];
            };
        };
    } forEach _hits;
    if ((_res select 0) < 0 && {_blocked}) then {_res = [-1, 1];};
    _res
};
ACME_EFAST_sampleAll = {
    private _fr = call ACME_EFAST_frame;
    _fr params ["_o", "_r", "_up", "_n"];
    private _A0 = (_o vectorAdd (_r vectorMultiply ACME_EFAST_axisR)) vectorAdd (_n vectorMultiply ACME_EFAST_axisN);
    ACME_EFAST_raw = []; ACME_EFAST_flag = [];
    for "_j" from 0 to (ACME_EFAST_nv - 1) do {
        private _A = _A0 vectorAdd (_up vectorMultiply (ACME_EFAST_v0 + _j * ACME_EFAST_dv));
        private _row = []; private _fl = [];
        for "_i" from 0 to (ACME_EFAST_nth - 1) do {
            private _th = ACME_EFAST_th0 + _i * ACME_EFAST_dth;
            private _h = [_A, (_n vectorMultiply (cos _th)) vectorAdd (_r vectorMultiply (sin _th))] call ACME_EFAST_rayRho;
            _row pushBack (_h select 0); _fl pushBack (_h select 1);
        };
        ACME_EFAST_raw pushBack _row; ACME_EFAST_flag pushBack _fl;
    };
};
// The whole measurement, once per scan (call it unscheduled): rays, holes filled, the fit with proof 2's final
// passes, the arms' limits. Gives the number of rays that found free chest.
ACME_EFAST_measure = {
    call ACME_EFAST_sampleAll;
    private _cnt = [0, 0, 0, 0];
    {{_cnt set [_x, (_cnt select _x) + 1];} forEach _x;} forEach ACME_EFAST_flag;
    ACME_EFAST_filled = ACME_EFAST_raw call ACME_EFAST_fill;
    ACME_EFAST_rho = [ACME_EFAST_filled, ACME_EFAST_fitRound, ACME_EFAST_fitAlong] call ACME_EFAST_fit;
    call ACME_EFAST_limits;
    if (ACME_EFAST_debug) then {
        (format ["surface|rays %1|free %2|arm over it %3|no hit %4|within 3 cm of the ground %5|ground: %6", ACME_EFAST_nth * ACME_EFAST_nv,
            _cnt select 0, _cnt select 1, _cnt select 2, _cnt select 3, ["a floor, taken level", "the terrain"] select ACME_EFAST_onTerrain]) call ACME_EFAST_log;
        {(format ["flag|%1|%2", _forEachIndex, (_x apply {[".", "A", "x", "g"] select _x}) joinString ""]) call ACME_EFAST_log;} forEach ACME_EFAST_flag;
        (format ["reach|free of the lying arms, degrees round the chest per height: toward his left %1|toward his right %2", ACME_EFAST_limL, ACME_EFAST_limR]) call ACME_EFAST_log;
    };
    _cnt select 0
};
// debug only (about as dear as the fit itself): how smooth the fit is and how far from the measurement
ACME_EFAST_fitReport = {
    private _ts = call ACME_EFAST_tiltStat;
    private _er = call ACME_EFAST_fitError;
    (format ["fit|passes round %1 along %2|tilt between neighbours 5 mm apart: max %3 deg, mean %4 deg, worst at th %5 v %6|fit against the measured radius in the box: mean %7 mm, rms %8 mm, max %9 mm",
        ACME_EFAST_fitRound, ACME_EFAST_fitAlong, (_ts select 0) call ACME_EFAST_r2, (_ts select 1) call ACME_EFAST_r2, ((_ts select 2) select 0) call ACME_EFAST_r1, ((_ts select 2) select 1) call ACME_EFAST_r3,
        (_er select 0) call ACME_EFAST_r2, (_er select 1) call ACME_EFAST_r2, (_er select 2) call ACME_EFAST_r2]) call ACME_EFAST_log;
};

// ---- placing things ------------------------------------------------------------------------------------------------
// an object so that its own point _tip sits at _pos (ASL), its y axis along _dir, its z axis along _upv
ACME_EFAST_put = {
    params ["_obj", "_tip", "_pos", "_dir", "_upv"];
    private _side = _dir vectorCrossProduct _upv;
    _obj setPosWorld (_pos vectorDiff (((_side vectorMultiply (_tip select 0)) vectorAdd (_dir vectorMultiply (_tip select 1))) vectorAdd (_upv vectorMultiply (_tip select 2))));
    _obj setVectorDirAndUp [_dir, _upv];
};
// The probe at its place on the chest map, the body of proof 2's EFP_tick: the contact face on the skin, the long
// axis along the skin normal (lifted where the tail would go into the ground), the marker ridge turned by psi from
// "toward the head". Sets ACME_EFAST_cur and ACME_EFAST_fr.
ACME_EFAST_place = {
    params ["_fr"];
    private _s = [_fr, ACME_EFAST_th, ACME_EFAST_v] call ACME_EFAST_surfAt;
    _s params ["_pf", "_nn", "_ps"];
    private _ax = [_ps, _nn, (_ps select 2) - (_ps call ACME_EFAST_terr)] call ACME_EFAST_axisFix;
    private _upv = _fr select 2;
    private _t = vectorNormalized (_upv vectorDiff (_ax vectorMultiply (_upv vectorDotProduct _ax)));
    private _m = (_t vectorMultiply (cos ACME_EFAST_psi)) vectorAdd ((_ax vectorCrossProduct _t) vectorMultiply (sin ACME_EFAST_psi));
    if (!isNull ACME_EFAST_probe) then {[ACME_EFAST_probe, ACME_EFAST_tip, _ps, _ax vectorCrossProduct _m, _ax] call ACME_EFAST_put;};
    ACME_EFAST_cur = [_ps, _nn, _ax, _m, _pf]; ACME_EFAST_fr = _fr;
};
// how far the right hand is from where it should hold the probe: [gap m, how far the shown pose is from the built one m]
ACME_EFAST_gapNow = {
    if (ACME_EFAST_reachCur < 0 || {ACME_EFAST_cur isEqualTo []} || {isNull ACME_EFAST_med} || {!("rhand" in ACME_EFAST_bn)}) exitWith {[-1, -1]};
    private _nd = ACME_EFAST_nodes select ACME_EFAST_reachCur;
    private _dev = ([ACME_EFAST_med, "rhand"] call ACME_EFAST_bp) vectorDiff (_nd select 3);
    private _held = (_nd select 2) vectorAdd _dev;
    private _g = ACME_EFAST_med worldToModelVisual (ASLToAGL ((ACME_EFAST_cur select 0) vectorAdd ((ACME_EFAST_cur select 2) vectorMultiply ACME_EFAST_gripUp)));
    [_g distance _held, vectorMagnitude _dev]
};

// ---- the medic's view: level by an explicit up direction, never by a target (proof 2: EFP_view, EFP_viewA) ------------
// [eye ASL, box center ASL, up hint, second hint] -> [camera pos ASL, dir, up]
ACME_EFAST_viewCalc = {
    params ["_eye", "_box", "_hint", "_alt"];
    private _d = vectorNormalized (_box vectorDiff _eye);
    private _pos = (_eye vectorAdd (_d vectorMultiply ACME_EFAST_camAlong)) vectorAdd [0, 0, ACME_EFAST_camUp];
    private _u = _hint vectorDiff (_d vectorMultiply (_hint vectorDotProduct _d));
    if ((vectorMagnitude _u) < 0.01) then {_u = _alt vectorDiff (_d vectorMultiply (_alt vectorDotProduct _d));};
    if ((vectorMagnitude _u) < 0.01) then {_u = [0, 0, 1] vectorDiff (_d vectorMultiply (_d select 2));};
    [_pos, _d, vectorNormalized _u]
};
// the view of this frame from the medic's head point (a constant of his pose: the view does not bob with his head)
ACME_EFAST_viewNow = {
    params ["_fr"];
    private _eye = ACME_EFAST_med modelToWorldVisualWorld ACME_EFAST_headPoint;
    ACME_EFAST_boxC = [_fr, ACME_EFAST_boxL] call ACME_EFAST_frameToWorld;
    // (his forward from two of his own points: he is attached, and what the direction commands give for an attached
    // unit is not the same on every path)
    private _fwd = vectorNormalized ((ACME_EFAST_med modelToWorldVisualWorld [0, 1, 0]) vectorDiff (ACME_EFAST_med modelToWorldVisualWorld [0, 0, 0]));
    if ((missionNamespace getVariable ["ACME_EFAST_viewMode", 0]) == 1) then {
        [_eye, ACME_EFAST_boxC, _fr select 2, _fwd] call ACME_EFAST_viewCalc
    } else {
        [_eye, ACME_EFAST_boxC, _fwd, _fr select 2] call ACME_EFAST_viewCalc
    }
};
// a scripted camera keeps what it is given only when it is given every frame (measured, proof 2: EFP_x_camHold)
ACME_EFAST_camPut = {
    params ["_pos", "_d", "_u"];
    ACME_EFAST_camSet = [_pos, _d, _u];
    if (isNull ACME_EFAST_cam) exitWith {};
    ACME_EFAST_cam setPosASL _pos;
    ACME_EFAST_cam setVectorDirAndUp [_d, _u];
};

// ---- cursor mode: the probe follows the cursor ---------------------------------------------------------------------
// the cursor the probe goes to, UI coordinates: the test hook when it holds two numbers, else the surface
// control's last event; [] while there is none
ACME_EFAST_cursorNow = {
    private _c = missionNamespace getVariable ["ACME_EFAST_cursorTest", []];
    if !(_c isEqualType [] && {(count _c) == 2} && {(_c select 0) isEqualType 0} && {(_c select 1) isEqualType 0}) then {
        _c = missionNamespace getVariable ["ACME_EFAST_cursor", []];
        if !(_c isEqualType [] && {(count _c) == 2} && {(_c select 0) isEqualType 0} && {(_c select 1) isEqualType 0}) then {_c = [];};
    };
    _c
};
// the probe was put somewhere by other means (the scripted drivers, relative mouse movement): it stays there until
// the cursor moves again
ACME_EFAST_chaseHold = {
    ACME_EFAST_chaseCur = call ACME_EFAST_cursorNow;
    ACME_EFAST_chaseDone = true;
};
// One step of the probe toward the cursor [cx, cy] (UI coordinates): the probe's virtual screen point is read at
// its place and one small step round the chest and along the trunk from it (the 2 x 2 screen Jacobian, px per m
// of skin), and the step over the skin that takes the point to the cursor is solved from those: damped least
// squares, so that a skin patch seen nearly edge-on gives a short step and not a wild one. The step is capped at
// ACME_EFAST_stepMax m of skin and taken only when it brings the probe nearer. Gives the distance to the cursor
// in px before the step, -1 with nothing on the screen. Within ACME_EFAST_deadPx nothing moves: a resting cursor
// leaves the probe at rest.
ACME_EFAST_chaseStep = {
    params ["_cx", "_cy", ["_fr", []]];
    if (_fr isEqualTo []) then {_fr = call ACME_EFAST_frame;};
    private _th = ACME_EFAST_th; private _v = ACME_EFAST_v;
    private _s0 = [_th, _v, _fr] call ACME_EFAST_scrVirt;
    if (_s0 isEqualTo []) exitWith {-1};
    private _ex = (_cx - (_s0 select 0)) / pixelW; private _ey = (_cy - (_s0 select 1)) / pixelH;
    private _err = sqrt (_ex * _ex + _ey * _ey);
    if (_err < ACME_EFAST_deadPx) exitWith {_err};
    private _k = (([_th, _v] call ACME_EFAST_rhoAt) max 0.05) * 0.0174533;      // m of skin per degree round the chest
    // the small steps go toward the middle of the map, so they never leave it
    private _dth = if (_th > 0) then {-2} else {2};
    private _dv = if (_v > -0.05) then {-0.01} else {0.01};
    private _s1 = [_th + _dth, _v, _fr] call ACME_EFAST_scrVirt;
    private _s2 = [_th, _v + _dv, _fr] call ACME_EFAST_scrVirt;
    if (_s1 isEqualTo [] || {_s2 isEqualTo []}) exitWith {-1};
    private _ax = ((_s1 select 0) - (_s0 select 0)) / pixelW / (_dth * _k); private _ay = ((_s1 select 1) - (_s0 select 1)) / pixelH / (_dth * _k);
    private _bx = ((_s2 select 0) - (_s0 select 0)) / pixelW / _dv; private _by = ((_s2 select 1) - (_s0 select 1)) / pixelH / _dv;
    private _m11 = _ax * _ax + _ay * _ay; private _m12 = _ax * _bx + _ay * _by; private _m22 = _bx * _bx + _by * _by;
    private _lam = 0.02 * (_m11 + _m22) + 0.000001;
    _m11 = _m11 + _lam; _m22 = _m22 + _lam;
    private _g1 = _ax * _ex + _ay * _ey; private _g2 = _bx * _ex + _by * _ey;
    private _det = _m11 * _m22 - _m12 * _m12;
    private _al = (_m22 * _g1 - _m12 * _g2) / _det; private _be = (_m11 * _g2 - _m12 * _g1) / _det;
    private _len = sqrt (_al * _al + _be * _be);
    if (_len > ACME_EFAST_stepMax) then {_al = _al * ACME_EFAST_stepMax / _len; _be = _be * ACME_EFAST_stepMax / _len;};
    // (a part of the step, kept inside the box)
    private _go = {
        ACME_EFAST_th = _th + _al * _this / _k;
        ACME_EFAST_v = _v + _be * _this;
        call ACME_EFAST_clampState;
    };
    // (px from the cursor at the place the probe is at now)
    private _off = {
        private _s = [ACME_EFAST_th, ACME_EFAST_v, _fr] call ACME_EFAST_scrVirt;
        if (_s isEqualTo []) exitWith {1e9};
        sqrt ((((_cx - (_s select 0)) / pixelW) ^ 2) + (((_cy - (_s select 1)) / pixelH) ^ 2))
    };
    private _part = 1;
    1 call _go;
    // the cap holds in m of skin as it lies: where the radius changes fast (the flank) the step over the map is longer
    private _moved = (([_fr, _th, _v] call ACME_EFAST_surfAt) select 2) distance (([_fr, ACME_EFAST_th, ACME_EFAST_v] call ACME_EFAST_surfAt) select 2);
    if (_moved > ACME_EFAST_stepMax) then {_part = ACME_EFAST_stepMax / _moved; _part call _go;};
    // A step is taken only when it brings the probe nearer to the cursor: at the edge of the box, with the cursor
    // beyond it, the solved step is cut by the edge and would otherwise walk the probe to and fro along it for
    // ever (the dry run showed a 1.5 mm cycle). Half the step is tried once; then the probe rests.
    if ((call _off) > (_err - 0.05)) then {
        (_part / 2) call _go;
        if ((call _off) > (_err - 0.05)) then {ACME_EFAST_th = _th; ACME_EFAST_v = _v;};
    };
    _err
};
// the tick's cursor step: nothing without a cursor, nothing while the probe rests on an unchanged cursor
ACME_EFAST_chase = {
    params ["_fr"];
    private _c = call ACME_EFAST_cursorNow;
    if (_c isEqualTo []) exitWith {};
    if (ACME_EFAST_chaseDone && {_c isEqualTo ACME_EFAST_chaseCur}) exitWith {};
    ACME_EFAST_chaseCur = _c; ACME_EFAST_chaseDone = false;
    private _t0 = ACME_EFAST_th; private _v0 = ACME_EFAST_v;
    private _err = [_c select 0, _c select 1, _fr] call ACME_EFAST_chaseStep;
    ACME_EFAST_chaseErr = _err;
    // there, or at the edge of the box with the cursor beyond it: at rest until the cursor moves
    if (_err >= 0 && {_err < ACME_EFAST_deadPx || {(abs (ACME_EFAST_th - _t0)) < 0.0005 && {(abs (ACME_EFAST_v - _v0)) < 0.000005}}}) then {ACME_EFAST_chaseDone = true;};
};

// ---- the start: between the action and the scan ------------------------------------------------------------------------
// the start is called off: the casualty is free for others again, the medic is told why (an empty text says nothing)
ACME_EFAST_startAbort = {
    params ["_cas", "_med", ["_text", ""], ["_why", ""]];
    ACME_EFAST_pending = false;
    [_cas, _med] call ACME_EFAST_release;
    if (_text != "") then {[_text, _med] call ACME_EFAST_say;};
    (format ["start|called off|%1", _why]) call ACME_EFAST_log;
};
// An unconscious casualty into the mod's flat face-up rest (ACME_uncon_faceUp, ACM_LyingState: the state proof 2
// measured the chest and built the reach poses in). Through the mod's own arbiter of casualty animations where it
// is there, as CPR lays him flat (fnc_beginCPR.sqf "cpr-faceup"): it sends the global ace_common_switchMove event
// and holds a one-second lease, so that the mod's other pose keepers stand aside. Without it, or with _force, the
// event itself, as proof 2 did. Gives false when the arbiter refused (someone else holds the casualty right now).
ACME_EFAST_layFlat = {
    params ["_cas", "_med", ["_force", false]];
    private _state = missionNamespace getVariable ["ACME_uncon_faceUp", "ACM_LyingState"];
    if (!_force && {!isNil "ACME_fnc_patientAnimRequest"}) exitWith {
        ([_cas, _state, 2, "efast-faceup", _med, 1, 1] call ACME_fnc_patientAnimRequest) isNotEqualTo ""
    };
    ["ace_common_switchMove", [_cas, _state]] call CBA_fnc_globalEvent;
    true
};

// ---- the props -----------------------------------------------------------------------------------------------------
// the local probe at a place (ASL): [object, the addon's own model is there]. The model path has no leading
// backslash, as it ran in proof 2; a phone prop stands in when the model is missing.
ACME_EFAST_makeProbe = {
    params ["_at"];
    private _o = createSimpleObject ["acme_efast\data\probe.p3d", _at, true];
    if (isNull _o) then {_o = createSimpleObject ["\acme_efast\data\probe.p3d", _at, true];};
    private _own = !isNull _o;
    if (!_own) then {_o = createSimpleObject ["Land_MobilePhone_old_F", _at, true];};
    [_o, _own]
};
// the contact face of a probe object in its own axes (the marker ridge is on its +x side, 2.5 cm from the middle
// of the face: proof 2 EFP_p_props)
ACME_EFAST_tipOf = {
    params ["_o", "_own"];
    if (isNull _o) exitWith {[0, 0, 0]};
    (boundingBoxReal _o) params ["_mn", "_mx"];
    [if (_own) then {(_mn select 0) + 0.025} else {((_mn select 0) + (_mx select 0)) / 2}, ((_mn select 1) + (_mx select 1)) / 2, _mn select 2]
};
// the local phone in a unit's left hand (the reach gestures hold the left arm for it)
ACME_EFAST_makePhone = {
    params ["_unit"];
    private _ph = createSimpleObject ["Land_MobilePhone_smart_F", getPosASL _unit, true];
    if (!isNull _ph) then {
        _ph attachTo [_unit, ACME_EFAST_phonePose select 0];
        _ph setVectorDirAndUp [ACME_EFAST_phonePose select 1, ACME_EFAST_phonePose select 2];
    };
    _ph
};
// the scan panel's live picture (pass 4): what the page says through alert(), one frame after the browser control's
// JSDialog event ([message]; the handler in ACME_fnc_efastPanel returns true at once and sends it here).
//   efast:loaded                   the page's script started: noted in ACME_EFAST_webLoadedIn, the panel does not switch
//   efast:ready                    the page drew its first frame: the stored picture goes, efast.set feeds the page
//   efast:stats:MS:BEAMS:FRAMES    the answer to efast.stats(): kept in ACME_EFAST_webStats
// A ready after the 3 s limit (ACME_EFAST_webGaveUp) still switches to the live picture (the control is shown again).
// Under debug every message is logged with its time since the page was loaded.
// pass 6e: a call into the page, made so that it works wherever ExecJS runs. In the game the page sits in a frame: if
// the call lands in the page, efast is there and it runs; if it lands in the parent, it is posted to the frame(s), and
// the page runs it from its message listener (the way acme_atak's BATDOK page takes both). A call with a double quote
// in it goes unwrapped.
ACME_EFAST_webJs = {
    params [["_js", "", [""]]];
    if ((_js find """") >= 0) exitWith {_js};
    format ["(function(c){if(window.efast){(0,eval)(c);return;}var f=document.getElementsByTagName('iframe');for(var i=0;i<f.length;i++){try{f[i].contentWindow.postMessage({efast:c},'*');}catch(e){}}})(""%1"")", _js]
};
ACME_EFAST_webMsg = {
    disableSerialization;
    params [["_msg", ""]];
    if !(_msg isEqualType "") exitWith {};
    private _d = uiNamespace getVariable ["ACME_EFAST_display", displayNull];
    if !(_d isEqualType displayNull) exitWith {};
    if (isNull _d) exitWith {};
    private _dbg = missionNamespace getVariable ["ACME_EFAST_debug", false];
    private _in = diag_tickTime - (_d getVariable ["ACME_EFAST_webAt", diag_tickTime]);
    if (_dbg) then {diag_log text format ["ACME_EFAST| panel|web|msg|%1|after %2 s", _msg select [0, 120], (round (_in * 100)) / 100];};
    if (_msg == "efast:loaded") exitWith {
        if (ACME_EFAST_webLoadedIn < 0) then {ACME_EFAST_webLoadedIn = _in;};
    };
    if (_msg == "efast:ready") exitWith {
        if (_d getVariable ["ACME_EFAST_webReady", false]) exitWith {};
        private _late = _d getVariable ["ACME_EFAST_webGaveUp", false];
        _d setVariable ["ACME_EFAST_webReady", true];
        _d setVariable ["ACME_EFAST_webGaveUp", false];
        (_d displayCtrl 86715) ctrlShow true;
        (_d displayCtrl 86712) ctrlShow false;
        ACME_EFAST_webReadyIn = _in;
        if (_dbg) then {diag_log text format ["ACME_EFAST| panel|web|ready after %1 s%2: live picture", (round (_in * 100)) / 100, ["", " (after the 3 s limit)"] select _late];};
    };
    if ((_msg select [0, 12]) == "efast:stats:") exitWith {
        private _a = (_msg select [12]) splitString ":";
        ACME_EFAST_webStats = [parseNumber (_a param [0, "-1"]), parseNumber (_a param [1, "-1"]), parseNumber (_a param [2, "-1"]), diag_tickTime];
    };
};
