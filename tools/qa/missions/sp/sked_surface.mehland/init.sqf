// SKED surface QA (hidden run): lay out, strap, drag, drop, lift and set down a SKED in and around the barns of
// the loaded terrain, through the mod's real functions, and log every frame how far its underside is from the
// surface that is really under it. Results: "SQ| ..." lines in the RPT.
disableUserInput true;
SQ_log = {diag_log text ("SQ| " + _this)};
SQ_r2 = {round (_this * 100) / 100};
SQ_r3 = {round (_this * 1000) / 1000};
SQ_v2 = {_this apply {round (_x * 100) / 100}};
SQ_patterns = ["barn_", "cowshed"]; SQ_maxBuildings = 99; SQ_perModel = 1; SQ_budget = 40; SQ_skip = 0; SQ_doLift = true;
SQ_cal = createHashMap; SQ_stat = createHashMap;
SQ_track = objNull; SQ_phase = ""; SQ_label = ""; SQ_nextT = 0; SQ_nextD = 0;
SQ_wp = []; SQ_wpi = 0; SQ_walk = false; SQ_stuck = false; SQ_bestD = 1e9; SQ_progAt = 0; SQ_moveAt = 0;
SQ_move = "AmovPercMwlkSnonWnonDf";
SQ_nodes = []; SQ_cells = createHashMap; SQ_adjC = createHashMap; SQ_rw = createHashMap;
SQ_dg = []; SQ_dl = []; SQ_dgFrame = -1; SQ_fixed = []; SQ_wrapOK = false;
SQ_probe = []; SQ_wallN = 0; SQ_wallSpot = [12212.7, 16493.2]; SQ_talon = []; SQ_lastKey = ""; SQ_lastFrame = -1; SQ_lastZ = [0, 0]; SQ_jumpN = 0;
SQ_fix = []; SQ_inFlag = 3; SQ_budgetB = 18; SQ_shotMax = 8; SQ_shotN = 0; SQ_nextShot = 0; SQ_shotAt = -1; SQ_shotName = ""; SQ_cam = objNull; SQ_maps = true;
call compile preprocessFileLineNumbers "cfg.sqf";
// a still for the tester: the camera is put at a place for a few frames, looking at another (both ASL)
SQ_aim = {
    params ["_from", "_to", "_name"];
    if (isNull SQ_cam) then {SQ_cam = "camera" camCreate (ASLToAGL _from);};
    SQ_cam setPosASL _from;
    private _d = vectorNormalized (_to vectorDiff _from);
    private _r = vectorNormalized (_d vectorCrossProduct [0, 0, 1]);
    SQ_cam setVectorDirAndUp [_d, _r vectorCrossProduct _d];
    SQ_cam cameraEffect ["internal", "back"];
    showCinemaBorder false;
    SQ_shotName = _name; SQ_shotAt = diag_frameNo + 4;
};
SQ_still = {
    _this call SQ_aim;
    waitUntil {SQ_shotAt < 0};
    sleep 0.5;
};

// not a surface to lie on: people, litters, what hangs on something, the mod's own strap pieces
SQ_ign = {
    if (isNull _this) exitWith {false};
    if (_this isKindOf "CAManBase" || {_this isKindOf "ACME_SKED_Base"} || {typeOf _this == "ACME_DragCarrier"}) exitWith {true};
    if (!isNull attachedTo _this) exitWith {true};
    private _m = toLowerANSI ((getModelInfo _this) param [0, ""]);
    (_m find "drag_" == 0) || {_m find "sked_" == 0} || {_m find "hpmk" == 0}
};
// the highest thing between two heights at a place: [height ASL, LOD or "terrain", class, model]
SQ_first = {
    params ["_p", "_zFrom", "_zTo"];
    private _best = [-1e9, "none", "", ""];
    private _t = getTerrainHeightASL _p;
    if (_t >= _zTo) then {_best = [_t, "terrain", "", ""];};
    {
        private _lod = _x;
        {
            _x params ["_pos", "", "_obj"];
            if !(_obj call SQ_ign) exitWith {
                if ((_pos select 2) > (_best select 0)) then {
                    _best = [_pos select 2, _lod, typeOf _obj, if (isNull _obj) then {""} else {(getModelInfo _obj) param [0, ""]}];
                };
            };
        } forEach (lineIntersectsSurfaces [[_p select 0, _p select 1, _zFrom], [_p select 0, _p select 1, _zTo], objNull, objNull, true, -1, _lod, "NONE"]);
    } forEach ["GEOM", "ROADWAY", "VIEW"];
    _best
};
// where a man stands at a place, looked for from a height down: terrain or the first walk surface
SQ_walkZ = {
    params ["_p", "_zFrom"];
    private _t = getTerrainHeightASL _p;
    private _h = lineIntersectsSurfaces [[_p select 0, _p select 1, _zFrom], [_p select 0, _p select 1, _t - 0.1], player, objNull, true, 1, "ROADWAY", "NONE"];
    if (_h isEqualTo []) then {_t} else {(((_h select 0) select 0) select 2) max _t}
};
// the gap under a litter at its head end, middle and foot end: [gap, surface under it, how far it is sunk under a
// surface over it (0: not), that surface]
SQ_gaps = {
    params ["_l"];
    (SQ_cal getOrDefault [typeOf _l, [0.02, [1, 0, -1]]]) params ["_h0", "_ys"];
    _ys apply {
        private _p = _l modelToWorldVisualWorld [0, _x, 0];
        private _under = (_p select 2) - _h0;
        private _s = [_p, _under + 0.12, _under - 8] call SQ_first;
        private _a = [_p, _under + 1.6, _under + 0.121] call SQ_first;
        [_under - (_s select 0), _s, if ((_a select 0) > -1e8) then {(_a select 0) - _under} else {0}, _a, _under]
    }
};
// its outline in its own axes (without its drag strap): [x0, x1, y0, y1]
SQ_body = {
    params ["_l"];
    (0 boundingBoxReal _l) params ["_mn", "_mx"];
    private _root = getArray (configOf _l >> "acmeTowRoot");
    [_mn select 0, _mx select 0, _mn select 1, if (count _root == 3) then {((_root select 1) + 0.05) min (_mx select 1)} else {_mx select 1}]
};
// how many of 18 lines over its outline (13 across, 5 along; 0.10 and 0.25 m over its base) meet something solid,
// for a litter whose middle is at a place with a heading: [lines, the first model met]
SQ_wallAt = {
    params ["_l", "_cx", "_cy", "_dir", "_zBase"];
    ([_l] call SQ_body) params ["_x0", "_x1", "_y0", "_y1"];
    private _s = sin _dir; private _c = cos _dir;
    private _lines = [];
    for "_i" from 0 to 12 do {private _py = _y0 + (_y1 - _y0) * _i / 12; _lines pushBack [_x0, _py, _x1, _py];};
    for "_i" from 0 to 4 do {private _px = _x0 + (_x1 - _x0) * _i / 4; _lines pushBack [_px, _y0, _px, _y1];};
    private _n = 0; private _what = "";
    {
        _x params ["_ax", "_ay", "_bx", "_by"];
        private _hit = false;
        {
            private _a = [_cx + _ax * _c + _ay * _s, _cy - _ax * _s + _ay * _c, _zBase + _x];
            private _b = [_cx + _bx * _c + _by * _s, _cy - _bx * _s + _by * _c, _zBase + _x];
            {
                {
                    private _o = _x select 2;
                    if (!isNull _o && {!(_o call SQ_ign)} && {abs ((_x select 1) select 2) < 0.7}) exitWith {
                        _hit = true;
                        if (_what == "") then {
                            _what = format ["%1@normal%2@over-its-base%3@at%4", (getModelInfo _o) select 0, ((_x select 1) call SQ_v2) joinString ";", (((_x select 0) select 2) - _zBase) call SQ_r2,
                                ((_l worldToModel (ASLToAGL (_x select 0))) call SQ_v2) joinString ";"];
                        };
                    };
                } forEach (lineIntersectsSurfaces [_x select 0, _x select 1, _l, player, true, -1, "GEOM", "NONE"]);
            } forEach [[_a, _b], [_b, _a]];
        } forEach [0.1, 0.25];
        if (_hit) then {_n = _n + 1;};
    } forEach _lines;
    [_n, _what]
};
SQ_np = {private _n = SQ_nodes select _this; [_n select 0, _n select 1, _n select 2]};

// ---- the building as a grid of places a man can stand, one metre apart, in the building's own axes
SQ_scan = {
    params ["_b"];
    (0 boundingBoxReal _b) params ["_mn", "_mx"];
    SQ_nodes = []; SQ_cells = createHashMap; SQ_adjC = createHashMap; SQ_rw = createHashMap;
    private _zTop = ((getPosWorld _b) select 2) + (_mx select 2) + 0.5;
    private _m = 4;
    for "_i" from (floor ((_mn select 0) - _m)) to (ceil ((_mx select 0) + _m)) do {
        for "_j" from (floor ((_mn select 1) - _m)) to (ceil ((_mx select 1) + _m)) do {
            private _w = _b modelToWorldWorld [_i, _j, 0];
            private _px = _w select 0; private _py = _w select 1;
            private _t = getTerrainHeightASL [_px, _py];
            if (_t > 0.2) then {
                private _zs = [];
                {
                    private _z = (_x select 0) select 2;
                    private _o = _x select 2;
                    if (_z > _t + 0.03 && {!isNull _o}) then {
                        if ((_zs findIf {abs (_x - _z) < 0.2}) < 0) then {_zs pushBack _z;};
                        private _k = format ["%1 +%2", (getModelInfo _o) select 0, (round ((_z - _t) * 5)) / 5];
                        SQ_rw set [_k, (SQ_rw getOrDefault [_k, 0]) + 1];
                    };
                } forEach (lineIntersectsSurfaces [[_px, _py, _zTop], [_px, _py, _t - 0.1], player, objNull, true, -1, "ROADWAY", "NONE"]);
                if ((_zs findIf {_x - _t < 0.3}) < 0) then {_zs pushBack _t;};
                {
                    private _z = _x;
                    if ((lineIntersectsSurfaces [[_px, _py, _z + 0.4], [_px, _py, _z + 1.8], player, objNull, true, 1, "GEOM", "NONE"]) isEqualTo []
                        && {([[0.4, 0], [-0.4, 0], [0, 0.4], [0, -0.4]] findIf {(lineIntersectsSurfaces [[_px, _py, _z + 1.0], [_px + (_x select 0), _py + (_x select 1), _z + 1.0], player, objNull, true, 1, "GEOM", "NONE"]) isNotEqualTo []}) < 0}) then {
                        private _in = _i > (_mn select 0) + 0.3 && {_i < (_mx select 0) - 0.3} && {_j > (_mn select 1) + 0.3} && {_j < (_mx select 1) - 0.3};
                        private _out = _i < (_mn select 0) - 2.5 || {_i > (_mx select 0) + 2.5} || {_j < (_mn select 1) - 2.5} || {_j > (_mx select 1) + 2.5};
                        // really inside: under its roof, away from its eaves, and not on the terrain under a low floor
                        private _roofed = _i > (_mn select 0) + 1.2 && {_i < (_mx select 0) - 1.2} && {_j > (_mn select 1) + 1.2} && {_j < (_mx select 1) - 1.2}
                            && {((lineIntersectsSurfaces [[_px, _py, _z + 1.9], [_px, _py, _z + 15], player, objNull, true, 1, "VIEW", "GEOM"]) findIf {(_x select 2) isEqualTo _b}) >= 0}
                            && {_z > _t + 0.03 || {(_zs findIf {_x > _t + 0.03 && {_x < _t + 1.9}}) < 0}};
                        (SQ_cells getOrDefault [format ["%1,%2", _i, _j], [], true]) pushBack (count SQ_nodes);
                        SQ_nodes pushBack [_px, _py, _z, _in, _i, _j, _out, _roofed];
                    };
                } forEach _zs;
            };
        };
    };
};
// the places a man can walk to from one in a straight line: [[place, distance], ...]
SQ_adj = {
    params ["_n"];
    private _c = SQ_adjC get _n;
    if (!isNil "_c") exitWith {_c};
    (SQ_nodes select _n) params ["_ax", "_ay", "_az", "", "_ai", "_aj"];
    _c = [];
    {
        _x params ["_di", "_dj"];
        private _d = sqrt (_di * _di + _dj * _dj);
        {
            private _k = _x;
            (SQ_nodes select _k) params ["_bx", "_by", "_bz"];
            if (abs (_bz - _az) <= 0.75 * _d
                && {([0.55, 1.05, 1.6] findIf {(lineIntersectsSurfaces [[_ax, _ay, _az + _x], [_bx, _by, _bz + _x], player, objNull, true, 1, "GEOM", "NONE"]) isNotEqualTo []}) < 0}) then {
                _c pushBack [_k, _d];
            };
        } forEach (SQ_cells getOrDefault [format ["%1,%2", _ai + _di, _aj + _dj], []]);
    } forEach [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [1, -1], [-1, 1], [-1, -1]];
    SQ_adjC set [_n, _c];
    _c
};
SQ_bfs = {
    params ["_src"];
    private _dist = createHashMap; private _prev = createHashMap;
    _dist set [_src, 0];
    private _q = [_src]; private _qi = 0;
    while {_qi < count _q} do {
        private _n = _q select _qi; _qi = _qi + 1;
        private _dn = _dist get _n;
        {
            _x params ["_k", "_d"];
            if !(_k in _dist) then {_dist set [_k, _dn + _d]; _prev set [_k, _n]; _q pushBack _k;};
        } forEach ([_n] call SQ_adj);
    };
    [_dist, _prev]
};
SQ_route = {
    params ["_from", "_to", "_prev"];
    private _seg = [_to]; private _n = _to; private _guard = 0;
    while {_n != _from && {_guard < 5000}} do {_n = _prev get _n; _seg pushBack _n; _guard = _guard + 1;};
    reverse _seg;
    _seg
};
// a walk from outside the building to its far end and then round what is left of its inside: places
SQ_plan = {
    params ["_b"];
    private _c = getPosWorld _b;
    private _inside = [];
    {if (_x select SQ_inFlag) then {_inside pushBack _forEachIndex;};} forEach SQ_nodes;
    if (_inside isEqualTo []) exitWith {[]};
    private _seen = createHashMap; private _bestSeed = -1; private _bestCount = 0; private _bestRes = [];
    {
        if !(_x in _seen) then {
            private _res = [_x] call SQ_bfs;
            private _nIn = 0; private _hasOut = false;
            {
                _seen set [_x, true];
                private _n = SQ_nodes select _x;
                if (_n select SQ_inFlag) then {_nIn = _nIn + 1;};
                if (_n select 6) then {_hasOut = true;};
            } forEach (keys (_res select 0));
            if (_hasOut && {_nIn > _bestCount}) then {_bestCount = _nIn; _bestSeed = _x; _bestRes = _res;};
        };
    } forEach _inside;
    if (_bestSeed < 0) exitWith {[]};
    private _dist = _bestRes select 0;
    // start: the place outside that is nearest (by the way one walks) to the middle of that inside
    private _mid = -1; private _md = 1e9;
    {if ((SQ_nodes select _x) select SQ_inFlag) then {private _d = (_x call SQ_np) distance2D _c; if (_d < _md) then {_md = _d; _mid = _x;};};} forEach (keys _dist);
    ([_mid] call SQ_bfs) params ["_dm"];
    private _start = -1; private _sd = 1e9;
    {if ((SQ_nodes select _x) select 6 && {_y < _sd}) then {_sd = _y; _start = _x;};} forEach _dm;
    if (_start < 0) exitWith {[]};
    private _path = [_start]; private _visited = createHashMap; private _cur = _start; private _len = 0;
    private _mark = {
        private _p = _this call SQ_np;
        {if (((_x call SQ_np) distance _p) < 1.7) then {_visited set [_x, true];};} forEach _inside;
    };
    // first to the inside place that is farthest from the start
    ([_cur] call SQ_bfs) params ["_d0", "_p0"];
    private _far = -1; private _fd = -1;
    {if ((SQ_nodes select _x) select SQ_inFlag && {_y > _fd}) then {_fd = _y; _far = _x;};} forEach _d0;
    if (_far < 0) exitWith {[]};
    private _seg = [_cur, _far, _p0] call SQ_route;
    _seg deleteAt 0;
    {_path pushBack _x; _x call _mark;} forEach _seg;
    _cur = _far;
    while {_len < SQ_budget} do {
        ([_cur] call SQ_bfs) params ["_d", "_prev"];
        private _tgt = -1; private _td = 1e9;
        {if ((SQ_nodes select _x) select SQ_inFlag && {!(_x in _visited)} && {_y < _td} && {_y > 0}) then {_td = _y; _tgt = _x;};} forEach _d;
        if (_tgt < 0) exitWith {};
        private _s2 = [_cur, _tgt, _prev] call SQ_route;
        _s2 deleteAt 0;
        {_path pushBack _x; _x call _mark;} forEach _s2;
        _len = _len + _td; _cur = _tgt;
    };
    _path
};

// ---- a settled object: wait, then one line
SQ_rest = {
    params ["_o", "_name"];
    SQ_track = _o; SQ_phase = _name + "_settle"; sleep 2.2; SQ_phase = _name; sleep 1.3;
    if (isNull _o) exitWith {SQ_phase = "";};
    private _g = [_o] call SQ_gaps;
    private _c = getPosWorld _o;
    private _wall = [_o, _c select 0, _c select 1, getDir _o, (selectMin (_g apply {_x select 4}))] call SQ_wallAt;
    format ["REST|%1|%2|%3|gap %4|sink %5|surf %6|pos %7|atl %8|up %9|vel %10|on %11|wall %12 %13", SQ_label, _name, typeOf _o, (_g apply {_x select 0}) call SQ_v2, (_g apply {_x select 2}) call SQ_v2,
        _g apply {[(_x select 1) select 1, (_x select 1) select 3]}, (getPosWorld _o) call SQ_v2, (getPosATL _o) call SQ_v2, (vectorUp _o) call SQ_v2, (velocity _o) call SQ_v2, typeOf attachedTo _o,
        _wall select 0, _wall select 1] call SQ_log;
    SQ_phase = "";
};
SQ_attached = {((player getVariable ["acme_drag_state", []]) param [6, []]) param [3, false]};
SQ_begin = {
    params ["_w"];
    // the tow handle of a strapped SKED is stowed at the casualty's waist: it is released first, as a player does,
    // from the side of the litter that is clear
    if (_w getVariable ["acme_waistStowed", false]) then {
        private _c0 = (getPosWorld _w) vectorAdd [0, 0, 1.0];
        private _sx = [1.1, -1.1] select ((lineIntersectsSurfaces [_c0, (_w modelToWorldWorld [1.1, 0.4, 0]) vectorAdd [0, 0, 1.0], _w, player, true, 1, "GEOM", "NONE"]) isNotEqualTo []);
        private _side = _w modelToWorldWorld [_sx, 0.4, 0];
        _side set [2, [_side, (_side select 2) + 0.35] call SQ_walkZ];
        player setPosASL _side; player setVelocity [0, 0, 0];
        sleep 0.6;
        [player, "releaseWaist", _w] call acme_sked_fnc_request;
        sleep 2;
        format ["DRAG|%1|tow handle released from the waist: still stowed %2, rest %3", SQ_label, _w getVariable ["acme_waistStowed", false], ([_w] call acme_sked_fnc_towRest) call SQ_v2] call SQ_log;
    };
    private _grip = _w modelToWorldWorld ([_w] call acme_sked_fnc_towRest);
    private _c = getPosWorld _w;
    private _dw = vectorNormalized [(_grip select 0) - (_c select 0), (_grip select 1) - (_c select 1), 0];
    private _stand = [(_grip select 0) + (_dw select 0) * 0.45, (_grip select 1) + (_dw select 1) * 0.45];
    _stand pushBack ([_stand, (_grip select 2) + 0.35] call SQ_walkZ);
    player setDir (((_dw select 0) atan2 (_dw select 1)) + 180);
    player setPosASL _stand; player setVelocity [0, 0, 0];
    sleep 1;
    private _can = [player, _w] call acme_sked_fnc_dragCan;
    private _try = {
        [player, "dragBegin", _w] call acme_sked_fnc_request;
        private _t0 = time;
        waitUntil {sleep 0.1; time > _t0 + 9 || {call SQ_attached}};
        call SQ_attached
    };
    private _ok = call _try;
    if (!_ok) then {
        format ["DRAG|%1|tow handle pickup did not attach (can %2, stance %3, anim %4): again with the strap left flat", SQ_label, _can, stance player, animationState player] call SQ_log;
        [player, true] call acme_sked_fnc_dragStop;
        sleep 0.6;
        acme_drag_strapRope = false;
        _ok = call _try;
    };
    sleep 2;
    private _st = player getVariable ["acme_drag_state", []];
    format ["DRAG|%1|begun %2 (can %3)|rise %4|strapRope %5|sked %6 atl %7|feet %8|grip %9", SQ_label, _ok, _can, (_st param [5, []]) param [2, -1],
        missionNamespace getVariable ["acme_drag_strapRope", true], (getPosWorld _w) call SQ_v2, (getPosATL _w) call SQ_v2, (getPosASL player) call SQ_v2, _grip call SQ_v2] call SQ_log;
    _ok
};
SQ_go = {
    params ["_wps", "_phase", "_limit"];
    SQ_phase = _phase;
    SQ_wp = _wps; SQ_wpi = 0; SQ_bestD = 1e9; SQ_progAt = diag_tickTime; SQ_stuck = false; SQ_walk = true;
    private _t0 = time;
    waitUntil {sleep 0.2; !SQ_walk || {time > _t0 + _limit}};
    SQ_walk = false;
    format ["WALK|%1|%2 ended: point %3 of %4, stuck %5, %6 s, dragging %7, feet %8", SQ_label, _phase, SQ_wpi, count _wps, SQ_stuck, (time - _t0) call SQ_r2,
        !isNil {player getVariable "acme_drag_state"}, (getPosASL player) call SQ_v2] call SQ_log;
};
SQ_stats = {
    {
        if (_x find (SQ_label + "|") == 0) then {
            _y params ["_n", "_sum", "_max", "_min", "_n3", "_n5", "_n10", "_n30", "_sink", "_nSink", "_jump", "_nFast", "_long", "", "_into", "_nInto", "_end", "_nEnd30", "_buried", "_nBuried"];
            format ["STAT|%1|frames %2|mean of the largest gap %3|largest %4|smallest %5|over 3 cm %6%7|over 5 cm %8%7|over 10 cm %9%7|over 30 cm %10%7|deepest under a surface %11 (frames over 5 cm: %12)", _x, _n, (_sum / (_n max 1)) call SQ_r3, _max call SQ_r3, _min call SQ_r3,
                round (100 * _n3 / (_n max 1)), "%", round (100 * _n5 / (_n max 1)), round (100 * _n10 / (_n max 1)), round (100 * _n30 / (_n max 1)), _sink call SQ_r3, _nSink] call SQ_log;
            format ["STAT2|%1|frames %2|largest move of an end in one frame %3|frames an end moved faster than 3.5 m/s %4|longest time over 30 cm %5|deepest into the surface under it %6 (frames over 10 cm: %7)|largest gap of an end %8 (frames over 30 cm: %9)|deepest under a surface that is less than 0.6 m over it %10 (frames: %11)", _x, _n,
                _jump call SQ_r3, _nFast, _long call SQ_r2, _into call SQ_r3, _nInto, _end call SQ_r3, _nEnd30, _buried call SQ_r3, _nBuried] call SQ_log;
        };
    } forEach SQ_stat;
};

// ---- set down where the lifted SKED reaches into something solid: places inside the building where it would,
// for the player standing at a place with a heading; the nearest to SQ_wallSpot if that is in this building,
// else spread from grazing to deep
SQ_wallTrials = {
    params ["_w", "_label"];
    if (SQ_wallN <= 0 || {isNull _w}) exitWith {};
    private _lift = {
        // the same handle every time: from beside its head end, on its left
        [player, "letGo"] call acme_sked_fnc_request; sleep 0.5;
        private _side = _w modelToWorldWorld [-0.75, 0.7, 0];
        _side set [2, [_side, (_side select 2) + 0.5] call SQ_walkZ];
        player setDir (getDir _w);
        player setPosASL _side; player setVelocity [0, 0, 0];
        sleep 0.6;
        [player, "takeHandle", _w] call acme_sked_fnc_request; sleep 0.6;
        [player, "lift", _w] call acme_sked_fnc_request; sleep 1.5;
        _w getVariable ["acme_sked_lifted", false]
    };
    if !(call _lift) exitWith {format ["WALL|%1|lift refused (up %2, attached to %3)", _label, (vectorUp _w) call SQ_v2, typeOf attachedTo _w] call SQ_log;};
    private _rel = player worldToModel (ASLToAGL getPosWorld _w);
    private _relDir = (getDir _w) - (getDir player);
    private _cands = [];
    isNil {
        {
            _x params ["_px", "_py", "_pz"];
            // (where he really stands there: on the floor, not on the ground under it)
            _pz = [[_px, _py], _pz + 1.5] call SQ_walkZ;
            // (not on a roof or a loft)
            if (_x select 3 && {_pz - (getTerrainHeightASL [_px, _py]) < 1.5}) then {
                for "_h" from 0 to 330 step 30 do {
                    private _cx = _px + (_rel select 0) * cos _h + (_rel select 1) * sin _h;
                    private _cy = _py - (_rel select 0) * sin _h + (_rel select 1) * cos _h;
                    // (over the floor that is under its middle there)
                    private _n = ([_w, _cx, _cy, _h + _relDir, [[_cx, _cy], _pz + 0.8] call SQ_walkZ] call SQ_wallAt) select 0;
                    if (_n > 0) then {_cands pushBack [_px, _py, _pz, _h, _n, _cx, _cy];};
                };
            };
        } forEach SQ_nodes;
    };
    private _near = ((getPosWorld _w) distance2D SQ_wallSpot) < 40;
    private _picks = [];
    if (_cands isNotEqualTo []) then {
        private _sorted = if (_near) then {
            [_cands, [], {[_x select 5, _x select 6] distance2D SQ_wallSpot}, "ASCEND"] call BIS_fnc_sortBy
        } else {
            [_cands, [], {(_x select 4) + ((_x select 3) / 1000)}, "ASCEND"] call BIS_fnc_sortBy
        };
        if (_near) then {
            _picks = _sorted select [0, SQ_wallN];
        } else {
            for "_k" from 0 to (SQ_wallN - 1) do {
                private _i = round (_k * ((count _sorted) - 1) / ((SQ_wallN - 1) max 1));
                private _c = _sorted select _i;
                if !(_c in _picks) then {_picks pushBack _c;};
            };
        };
    };
    format ["WALL|%1|it hangs at %2 from him, turned %3|%4 places where it would reach into something solid, %5 taken (nearest to the spot: %6)", _label, _rel call SQ_v2, round _relDir, count _cands, count _picks, _near] call SQ_log;
    {
        _x params ["_px", "_py", "_pz", "_h", "_n"];
        if !(_w getVariable ["acme_sked_lifted", false]) then {call _lift;};
        if (_w getVariable ["acme_sked_lifted", false]) then {
            player setDir _h; player setPosASL [_px, _py, _pz]; player setVelocity [0, 0, 0];
            sleep 1;
            private _c0 = getPosWorld _w;
            private _d0 = getDir _w;
            private _in = [_w, _c0 select 0, _c0 select 1, _d0, [_c0, (_c0 select 2) + 0.3] call SQ_walkZ] call SQ_wallAt;
            [player, "setDown", _w] call acme_sked_fnc_request;
            [_w, format ["wall_%1", _forEachIndex]] call SQ_rest;
            private _c1 = getPosWorld _w;
            format ["WALL|%1|trial %2|he stood at %3 heading %4|it hung at %5 heading %6 with %7 lines in something solid (%8)|it lies %9 m from there, turned %10, %11 m from him", _label, _forEachIndex, [_px, _py, _pz] call SQ_v2, _h,
                _c0 call SQ_v2, round _d0, _in select 0, _in select 1, (_c0 distance2D _c1) call SQ_r2, round ((((getDir _w) - _d0 + 540) mod 360) - 180), (player distance2D _w) call SQ_r2] call SQ_log;
        } else {
            format ["WALL|%1|trial %2|lift refused (up %3, attached to %4, bearing %5)", _label, _forEachIndex, (vectorUp _w) call SQ_v2, typeOf attachedTo _w, typeOf (player getVariable ["acme_sked_bearing", objNull])] call SQ_log;
        };
    } forEach _picks;
    [player, "letGo"] call acme_sked_fnc_request; sleep 0.6;
};
// ---- the Talon II over the same way in and back (it is carried by its handles: its rule is not changed)
SQ_talonRun = {
    params ["_wps", "_label"];
    private _s = _wps select 0; private _n1 = _wps select 1;
    private _din = vectorNormalized [(_n1 select 0) - (_s select 0), (_n1 select 1) - (_s select 1), 0];
    private _at = [(_s select 0) - (_din select 0) * 3.4, (_s select 1) - (_din select 1) * 3.4];
    _at pushBack (getTerrainHeightASL _at);
    private _t = ["ACME_Talon_Open", ASLToATL _at, (_din select 0) atan2 (_din select 1)] call acme_sked_fnc_place;
    sleep 2;
    if (isNull _t) exitWith {format ["TALON|%1|not made", _label] call SQ_log;};
    private _head = _t modelToWorldWorld [0, 1.25, 0];
    _head set [2, [_head, (_head select 2) + 0.5] call SQ_walkZ];
    player setDir (getDir _t); player setPosASL _head; player setVelocity [0, 0, 0];
    sleep 1;
    private _can = [player, _t] call acme_sked_fnc_dragCan;
    [player, "dragBegin", _t] call acme_sked_fnc_request;
    private _t0 = time;
    waitUntil {sleep 0.1; time > _t0 + 8 || {!isNil {player getVariable "acme_drag_state"}}};
    sleep 2.5;
    private _ok = !isNil {player getVariable "acme_drag_state"};
    format ["TALON|%1|begun %2 (can %3)|talon %4|feet %5", _label, _ok, _can, (getPosWorld _t) call SQ_v2, (getPosASL player) call SQ_v2] call SQ_log;
    if (_ok) then {
        SQ_track = _t;
        private _way = _wps select [0, 14 min (count _wps)];
        [_way, "talon_in", 30 + 3 * count _way] call SQ_go;
        SQ_phase = "talon_still"; sleep 1.5; SQ_phase = "";
        private _back = +_way;
        reverse _back;
        _back pushBack [(_s select 0) - (_din select 0) * 4, (_s select 1) - (_din select 1) * 4, _s select 2];
        [_back, "talon_out", 30 + 3 * count _back] call SQ_go;
        SQ_phase = "";
    };
    [player, true] call acme_sked_fnc_dragStop;
    [_t, "talon_dropped"] call SQ_rest;
    SQ_track = objNull;
    {deleteVehicle _x;} forEach (attachedObjects _t);
    deleteVehicle _t;
    sleep 0.5;
};

SQ_runBuilding = {
    params ["_b", "_label"];
    SQ_label = _label;
    private _path = [];
    isNil {[_b] call SQ_scan; _path = [_b] call SQ_plan;};
    (0 boundingBoxReal _b) params ["_mn", "_mx"];
    private _bp = getPosWorld _b;
    format ["BLD|%1|%2|pos %3 dir %4|bbox %5 %6|terrain at its middle %7 normal %8|places %9 (inside %10)", _label, typeOf _b, _bp call SQ_v2, round getDir _b, _mn call SQ_v2, _mx call SQ_v2,
        (getTerrainHeightASL _bp) call SQ_r2, (surfaceNormal _bp) call SQ_v2, count SQ_nodes, {_x select 3} count SQ_nodes] call SQ_log;
    private _rw = (keys SQ_rw) select {(SQ_rw get _x) >= 2};
    _rw sort true;
    for "_k" from 0 to ((count _rw) - 1) step 10 do {
        format ["RW|%1|walk surfaces over the terrain (model +metres: places)|%2", _label, (_rw select [_k, 10]) apply {[_x, SQ_rw get _x]}] call SQ_log;
    };
    SQ_shotN = 0;
    private _file = (_label splitString "#") joinString "_";
    if (SQ_maps) then {
        // what stands in it up to 2.4 m over the terrain, every half metre, in its own axes (x across the line, y down
        // the lines): "." nothing, 0-9 decimetres over the terrain, a-n 1.0 to 2.3 m; walk surfaces, then solid shapes
        {
            private _lod = _x;
            private _rows = [];
            isNil {
                for "_my" from (_mx select 1) to (_mn select 1) step -0.5 do {
                    private _row = "";
                    for "_mxx" from (_mn select 0) to (_mx select 0) step 0.5 do {
                        private _p = _b modelToWorldWorld [_mxx, _my, 0];
                        private _t = getTerrainHeightASL _p;
                        private _h = (lineIntersectsSurfaces [[_p select 0, _p select 1, _t + 2.4], [_p select 0, _p select 1, _t + 0.03], player, objNull, true, 1, _lod, "NONE"]) select {!isNull (_x select 2)};
                        _row = _row + (if (_h isEqualTo []) then {"."} else {
                            private _d = floor ((((((_h select 0) select 0) select 2) - _t) max 0) * 10);
                            "0123456789abcdefghijklmnop" select [_d min 25, 1]
                        });
                    };
                    _rows pushBack _row;
                };
            };
            format ["MAP|%1|%2|x %3 to %4, y %5 down to %6, step 0.5", _label, _lod, (_mn select 0) call SQ_r2, (_mx select 0) call SQ_r2, (_mx select 1) call SQ_r2, (_mn select 1) call SQ_r2] call SQ_log;
            {format ["MAP|%1|%2|%3", _label, _lod, _x] call SQ_log;} forEach _rows;
        } forEach ["ROADWAY", "GEOM"];
    };
    if (SQ_shotMax > 0) then {
        private _mid = _b modelToWorldWorld [0, 0, 0];
        _mid set [2, (getTerrainHeightASL _mid) + 0.4];
        private _long = if (((_mx select 0) - (_mn select 0)) > ((_mx select 1) - (_mn select 1))) then {[1, 0]} else {[0, 1]};
        private _half = (((_mx select 0) - (_mn select 0)) max ((_mx select 1) - (_mn select 1))) / 2;
        {
            _x params ["_k", "_tag"];
            private _p = _b modelToWorldWorld [(_long select 0) * _k * _half, (_long select 1) * _k * _half, 0];
            _p set [2, (getTerrainHeightASL _p) + 1.7];
            [_p, _mid, format ["%1_view_%2.png", _file, _tag]] call SQ_still;
        } forEach [[0.75, "in_a"], [-0.75, "in_b"], [1.6, "out_a"], [-1.6, "out_b"]];
        SQ_cam cameraEffect ["terminate", "back"];
    };
    if (count _path < 3) exitWith {format ["BLD|%1|no way in found (%2 points)", _label, count _path] call SQ_log;};
    private _wps = _path apply {_x call SQ_np};
    for "_k" from 0 to ((count _wps) - 1) step 12 do {
        format ["TOUR|%1|%2 points, from %3|%4", _label, count _wps, _k, (_wps select [_k, 12]) apply {_x call SQ_v2}] call SQ_log;
    };
    private _s = _wps select 0; private _n1 = _wps select 1;
    private _din = vectorNormalized [(_n1 select 0) - (_s select 0), (_n1 select 1) - (_s select 1), 0];
    private _dirIn = (_din select 0) atan2 (_din select 1);
    private _back = [(_s select 0) - (_din select 0) * 4.4, (_s select 1) - (_din select 1) * 4.4];
    _back pushBack ([_back, (_s select 2) + 1.5] call SQ_walkZ);
    player setDir _dirIn; player setPosASL _back; player setVelocity [0, 0, 0];
    player switchMove "AmovPercMstpSnonWnonDnon";
    sleep 2;

    // lay out from the inventory
    while {({_x == "ACME_SKED_Item"} count (items player)) < 2} do {player addItemToBackpack "ACME_SKED_Item";};
    private _before = entities [["ACME_SKED_Open"], [], false, true];
    [player, "ACME_SKED_Item"] call acme_sked_fnc_deployInventoryLitter;
    sleep 0.3;
    private _new = (entities [["ACME_SKED_Open"], [], false, true]) - _before;
    if (_new isEqualTo []) exitWith {format ["LAYOUT|%1|refused outside at %2 (items %3)", _label, _back call SQ_v2, {_x == "ACME_SKED_Item"} count items player] call SQ_log;};
    private _open = _new select 0;
    [_open, "laidout_out"] call SQ_rest;

    // strap a casualty in
    private _cas = (createGroup [west, true]) createUnit ["B_Soldier_F", ASLToAGL (_open modelToWorldWorld [1.0, 0, 0.1]), [], 0, "CAN_COLLIDE"];
    _cas disableAI "ALL"; _cas allowDamage false;
    sleep 0.6;
    [player, "strap", _cas, _open] call acme_sked_fnc_request;
    sleep 0.4;
    private _w = _cas getVariable ["acme_sked_litter", objNull];
    if (isNull _w) exitWith {
        format ["STRAP|%1|refused (valid %2)", _label, [_cas] call acme_sked_fnc_validCasualty] call SQ_log;
        deleteVehicle _open; deleteVehicle _cas;
    };
    [_w, "strapped_out"] call SQ_rest;

    // drag it in and round
    private _ok = [_w] call SQ_begin;
    if (_ok) then {
        SQ_track = _w;
        [_wps, "drag_in", 30 + 3 * count _wps] call SQ_go;
        SQ_phase = "drag_still"; sleep 2; SQ_phase = "";
        format ["DRAG|%1|before letting go inside|sked %2|feet %3|state %4", _label, (getPosWorld _w) call SQ_v2, (getPosASL player) call SQ_v2, (player getVariable ["acme_drag_dbg", [""]]) select 0] call SQ_log;
    };
    private _wpi = SQ_wpi;
    [player, true] call acme_sked_fnc_dragStop;
    [_w, "dropped_in"] call SQ_rest;

    // lay out a second one where he stands now
    _before = entities [["ACME_SKED_Open"], [], false, true];
    [player, "ACME_SKED_Item"] call acme_sked_fnc_deployInventoryLitter;
    sleep 0.3;
    _new = (entities [["ACME_SKED_Open"], [], false, true]) - _before;
    if (_new isEqualTo []) then {
        format ["LAYOUT|%1|refused inside at %2", _label, (getPosASL player) call SQ_v2] call SQ_log;
    } else {
        [_new select 0, "laidout_in"] call SQ_rest;
        deleteVehicle (_new select 0);
        player addItemToBackpack "ACME_SKED_Item";
    };

    // lift it by a handle, walk a few steps, set it down
    if (SQ_doLift) then {
        [player, "takeHandle", _w] call acme_sked_fnc_request; sleep 0.6;
        [player, "lift", _w] call acme_sked_fnc_request; sleep 1.5;
        if (_w getVariable ["acme_sked_lifted", false]) then {
            SQ_track = _w;
            private _all = _wps;
            private _i = (_wpi min (count _all)) - 1;
            [[_all select ((_i - 1) max 0), _all select ((_i - 2) max 0), _all select ((_i - 3) max 0)], "lifted", 20] call SQ_go;
            SQ_phase = ""; sleep 1.2;
            format ["LIFT|%1|before set down|sked %2 atl %3|feet %4", _label, (getPosWorld _w) call SQ_v2, (getPosATL _w) call SQ_v2, (getPosASL player) call SQ_v2] call SQ_log;
            [player, "setDown", _w] call acme_sked_fnc_request;
            [_w, "setdown_in"] call SQ_rest;
        } else {
            format ["LIFT|%1|refused (bearing %2, canLift %3)", _label, typeOf (player getVariable ["acme_sked_bearing", objNull]), [player] call acme_sked_fnc_canLift] call SQ_log;
        };
        [player, "letGo"] call acme_sked_fnc_request; sleep 0.6;
    };

    // drag it back out
    _ok = [_w] call SQ_begin;
    if (_ok) then {
        private _out = [];
        isNil {
            private _pp = getPosASL player;
            private _near = -1; private _nd = 1e9;
            {
                private _d = ([_x select 0, _x select 1, _x select 2] distance _pp);
                if (_d < _nd) then {_nd = _d; _near = _forEachIndex;};
            } forEach SQ_nodes;
            ([_near] call SQ_bfs) params ["_d", "_prev"];
            if ((_path select 0) in _d) then {_out = ([_near, _path select 0, _prev] call SQ_route) apply {_x call SQ_np};};
        };
        if (_out isEqualTo []) then {
            format ["WALK|%1|no way back out from %2", _label, (getPosASL player) call SQ_v2] call SQ_log;
        } else {
            // and on, straight away from the building, so the litter comes out all the way
            private _last = _out select ((count _out) - 1);
            _out pushBack [(_last select 0) - (_din select 0) * 4, (_last select 1) - (_din select 1) * 4, _last select 2];
            SQ_track = _w;
            [_out, "drag_out", 30 + 3 * count _out] call SQ_go;
            SQ_phase = "drag_still"; sleep 2; SQ_phase = "";
        };
    };
    [player, true] call acme_sked_fnc_dragStop;
    [_w, "dropped_out"] call SQ_rest;

    // ---- the same again over its real inside: in by a door, round on its floor, and out the way it came
    private _pathB = [];
    private _budgetA = SQ_budget;
    SQ_inFlag = 7; SQ_budget = SQ_budgetB;
    isNil {_pathB = [_b] call SQ_plan;};
    SQ_inFlag = 3; SQ_budget = _budgetA;
    format ["BLD|%1|inside under its roof: %2 places, way of %3 points", _label, {_x select 7} count SQ_nodes, count _pathB] call SQ_log;
    if (count _pathB >= 3) then {
        private _wpB = _pathB apply {_x call SQ_np};
        for "_k" from 0 to ((count _wpB) - 1) step 12 do {
            format ["TOURB|%1|%2 points, from %3|%4", _label, count _wpB, _k, (_wpB select [_k, 12]) apply {_x call SQ_v2}] call SQ_log;
        };
        private _s2 = _wpB select 0; private _n2 = _wpB select 1;
        private _d2 = vectorNormalized [(_n2 select 0) - (_s2 select 0), (_n2 select 1) - (_s2 select 1), 0];
        private _at = [(_s2 select 0) - (_d2 select 0) * 3.2, (_s2 select 1) - (_d2 select 1) * 3.2];
        _at pushBack ((getTerrainHeightASL _at) + 0.03);
        player setPosASL [(_at select 0) - (_d2 select 0) * 3, (_at select 1) - (_d2 select 1) * 3, getTerrainHeightASL [(_at select 0) - (_d2 select 0) * 3, (_at select 1) - (_d2 select 1) * 3]];
        _w setDir ((_d2 select 0) atan2 (_d2 select 1));
        _w setPosASL _at; _w setVelocity [0, 0, 0];
        [_w, "moved_out"] call SQ_rest;
        _ok = [_w] call SQ_begin;
        if (_ok) then {
            SQ_track = _w;
            [_wpB, "drag_floor_in", 30 + 3 * count _wpB] call SQ_go;
            SQ_phase = "drag_floor_still"; sleep 2; SQ_phase = "";
        };
        private _reached = SQ_wpi;
        [player, true] call acme_sked_fnc_dragStop;
        [_w, "dropped_floor"] call SQ_rest;
        _before = entities [["ACME_SKED_Open"], [], false, true];
        [player, "ACME_SKED_Item"] call acme_sked_fnc_deployInventoryLitter;
        sleep 0.3;
        _new = (entities [["ACME_SKED_Open"], [], false, true]) - _before;
        if (_new isEqualTo []) then {
            format ["LAYOUT|%1|refused on the floor at %2", _label, (getPosASL player) call SQ_v2] call SQ_log;
        } else {
            [_new select 0, "laidout_floor"] call SQ_rest;
            deleteVehicle (_new select 0);
            player addItemToBackpack "ACME_SKED_Item";
        };
        if (SQ_doLift) then {
            [player, "takeHandle", _w] call acme_sked_fnc_request; sleep 0.6;
            [player, "lift", _w] call acme_sked_fnc_request; sleep 1.5;
            if (_w getVariable ["acme_sked_lifted", false]) then {
                sleep 1;
                [player, "setDown", _w] call acme_sked_fnc_request;
                [_w, "setdown_floor"] call SQ_rest;
            };
            [player, "letGo"] call acme_sked_fnc_request; sleep 0.6;
        };
        _ok = [_w] call SQ_begin;
        if (_ok) then {
            private _back2 = _wpB select [0, (_reached min (count _wpB)) max 1];
            reverse _back2;
            _back2 pushBack [(_s2 select 0) - (_d2 select 0) * 5, (_s2 select 1) - (_d2 select 1) * 5, _s2 select 2];
            SQ_track = _w;
            [_back2, "drag_floor_out", 30 + 3 * count _back2] call SQ_go;
            SQ_phase = "drag_floor_still"; sleep 2; SQ_phase = "";
        };
        [player, true] call acme_sked_fnc_dragStop;
        [_w, "dropped_floor_out"] call SQ_rest;
    };
    SQ_track = objNull;
    [_w, _label] call SQ_wallTrials;
    if ((SQ_talon findIf {_x in _label}) >= 0) then {[_wps, _label] call SQ_talonRun;};
    SQ_track = objNull;
    acme_drag_strapRope = true;
    {deleteVehicle _x;} forEach ((attachedObjects _w) select {!(_x isKindOf "CAManBase")});
    deleteVehicle _cas; deleteVehicle _w;
    call SQ_stats;
    sleep 1;
};

[] spawn {
    waitUntil {time > 1 && {!isNull player} && {!isNil "acme_sked_fnc_dragStop"} && {!isNil "CBA_fnc_addPerFrameHandler"}};
    sleep 6;
    player allowDamage false;
    removeAllWeapons player; removeBackpack player; player addBackpack "B_Carryall_mcamo";
    for "_i" from 1 to 3 do {player addItemToBackpack "ACME_SKED_Item";};
    acme_sked_allowConscious = true; acme_sked_bearersRequired = 1;

    // functions from the mission folder in place of the mod's (a fix under test), then the two recorders
    {
        private _f = format ["fix\fn_%1.sqf", _x];
        if (_x in SQ_fix) then {
            private _code = compile preprocessFileLineNumbers _f;
            missionNamespace setVariable ["acme_sked_fnc_" + _x, _code];
            if ((missionNamespace getVariable ("acme_sked_fnc_" + _x)) isEqualTo _code) then {SQ_fixed pushBack _x;} else {SQ_fixed pushBack (_x + " NOT TAKEN");};
        };
    } forEach ["dragGround", "dragLie", "dragSupport", "dragLocal", "dragStop", "dragFree", "place", "deployInventoryLitter", "srvSetDown", "srvLoad", "request", "frontRelease", "srvVehicleLitter", "dragSrvEnd", "clearSpot", "liftClear"];
    // (the event of the build under test that the set down asks for: fn_srvSetDown.sqf, XEH_postInit.sqf)
    if ("clearSpot" in SQ_fix) then {
        ["acme_sked_still", {
            params ["_thing"];
            if (!isNull _thing && {isNull attachedTo _thing}) then {_thing setVelocity [0, 0, 0];};
        }] call CBA_fnc_addEventHandler;
    };
    SQ_origGround = acme_sked_fnc_dragGround;
    SQ_origLie = acme_sked_fnc_dragLie;
    [] spawn {
        acme_sked_fnc_dragGround = {
            private _r = _this call SQ_origGround;
            if (diag_frameNo != SQ_dgFrame) then {SQ_dgFrame = diag_frameNo; SQ_dg = []; SQ_dl = [];};
            SQ_dg pushBack [_this select 0, _this select 1, _this select 2, _this param [5, 0.8], _r, _this param [6, 1e9]];
            _r
        };
    };
    [] spawn {
        acme_sked_fnc_dragLie = {
            private _r = _this call SQ_origLie;
            SQ_dl pushBack [_this select 0, _this select 1, _this select 2, _this param [5, 0], _this param [6, []], _r, _this param [7, []]];
            _r
        };
    };
    sleep 0.5;
    SQ_wrapOK = !(acme_sked_fnc_dragGround isEqualTo SQ_origGround);
    format ["START|world %1 size %2|items %3|fix files %4|recorders %5", worldName, worldSize, {_x == "ACME_SKED_Item"} count items player, SQ_fixed, SQ_wrapOK] call SQ_log;

    // every frame: the gaps under the litter that is watched
    // (at the drawing of the frame: after everything that places it in this frame, so what is measured is what is seen;
    // as a handler of each frame it ran before the drag's own and saw the place of the frame before on a rescuer who
    // had already moved)
    SQ_recorder = {
        if (isNull SQ_track || {SQ_phase == ""}) exitWith {};
        private _g = [SQ_track] call SQ_gaps;
        private _gs = _g apply {_x select 0};
        private _sk = _g apply {_x select 2};
        private _mx = selectMax _gs; private _mn = selectMin _gs; private _sink = selectMax _sk;
        private _s = SQ_stat getOrDefault [SQ_label + "|" + SQ_phase, [0, 0, -1e9, 1e9, 0, 0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, -1e9, 0, 0, 0], true];
        _s set [0, (_s select 0) + 1];
        _s set [1, (_s select 1) + _mx];
        if (_mx > (_s select 2)) then {_s set [2, _mx];};
        if (_mn < (_s select 3)) then {_s set [3, _mn];};
        {if (_mx > _x) then {_s set [4 + _forEachIndex, (_s select (4 + _forEachIndex)) + 1];};} forEach [0.03, 0.05, 0.10, 0.30];
        if (_sink > (_s select 8)) then {_s set [8, _sink];};
        if (_sink > 0.05) then {_s set [9, (_s select 9) + 1];};
        private _now = diag_tickTime;
        // how far an end moved up or down since the last frame; how long it has been over 30 cm; how deep it is in
        // the surface under it (not counted where that surface is over it: under a wall); the gaps of its two ends
        private _zs = [(_g select 0) select 4, (_g select 2) select 4];
        private _key = SQ_label + "|" + SQ_phase;
        if (SQ_lastKey == _key && {diag_frameNo == SQ_lastFrame + 1}) then {
            private _jump = (abs ((_zs select 0) - (SQ_lastZ select 0))) max (abs ((_zs select 1) - (SQ_lastZ select 1)));
            if (_jump > (_s select 10)) then {_s set [10, _jump];};
            if (_jump > 0.03 && {_jump / (diag_deltaTime max 0.004) > 3.5}) then {
                _s set [11, (_s select 11) + 1];
                if (SQ_jumpN < 60) then {
                    SQ_jumpN = SQ_jumpN + 1;
                    format ["J|%1|%2|%3|an end moved %4 m in a frame of %5 s|ends were at %6, are at %7|gap %8", SQ_label, SQ_phase, time call SQ_r2, _jump call SQ_r3, diag_deltaTime call SQ_r3, SQ_lastZ call SQ_v2, _zs call SQ_v2, _gs call SQ_v2] call SQ_log;
                };
            };
        };
        SQ_lastKey = _key; SQ_lastFrame = diag_frameNo; SQ_lastZ = _zs;
        if (_mx > 0.3) then {
            if ((_s select 13) < 0) then {_s set [13, _now];};
            if (_now - (_s select 13) > (_s select 12)) then {_s set [12, _now - (_s select 13)];};
        } else {
            _s set [13, -1];
        };
        private _into = 0;
        {if ((_sk select _forEachIndex) < 0.01 && {-_x > _into}) then {_into = -_x;};} forEach _gs;
        if (_into > (_s select 14)) then {_s set [14, _into];};
        if (_into > 0.10) then {_s set [15, (_s select 15) + 1];};
        private _endGap = (_gs select 0) max (_gs select 2);
        if (_endGap > (_s select 16)) then {_s set [16, _endGap];};
        if (_endGap > 0.3) then {_s set [17, (_s select 17) + 1];};
        private _buried = selectMax (_sk apply {if (_x > 0.12 && {_x <= 0.6}) then {_x} else {0}});
        if (_buried > (_s select 18)) then {_s set [18, _buried];};
        if (_buried > 0) then {_s set [19, (_s select 19) + 1];};
        private _feet = getPosASLVisual player;
        if (_now >= SQ_nextT) then {
            SQ_nextT = _now + 0.25;
            private _fs = [_feet, (_feet select 2) + 0.3, (_feet select 2) - 8] call SQ_first;
            private _st = player getVariable ["acme_drag_state", []];
            format ["T|%1|%2|%3|feet %4 over %5|sked %6|gap %7|sink %8|%9|rise %10", SQ_label, SQ_phase, time call SQ_r2, _feet call SQ_v2, ((_feet select 2) - (_fs select 0)) call SQ_r2,
                (getPosWorldVisual SQ_track) call SQ_v2, _gs call SQ_v2, _sk call SQ_v2, (player getVariable ["acme_drag_dbg", [""]]) select 0, (_st param [5, []]) param [2, -1]] call SQ_log;
        };
        if (_mx > 0.3 && {SQ_shotN < SQ_shotMax} && {_now >= SQ_nextShot} && {SQ_shotAt < 0} && {SQ_phase find "drag" == 0}) then {
            SQ_nextShot = _now + 2.5; SQ_shotN = SQ_shotN + 1;
            private _c = (getPosWorldVisual SQ_track) vectorAdd [0, 0, 0.3];
            private _from = [];
            {
                private _p = SQ_track modelToWorldVisualWorld _x;
                if (_from isEqualTo [] && {(lineIntersectsSurfaces [_p, _c, SQ_track, player, true, 1, "VIEW", "GEOM"]) isEqualTo []}) then {_from = _p;};
            } forEach [[3.4, 0.4, 1.3], [-3.4, 0.4, 1.3], [2.4, 2.6, 1.4], [-2.4, 2.6, 1.4], [2.4, -2.6, 1.4], [-2.4, -2.6, 1.4], [1.6, 0, 2.2], [-1.6, 0, 2.2]];
            if (_from isEqualTo []) then {_from = SQ_track modelToWorldVisualWorld [0.6, 0, 3.2];};
            private _name = format ["%1_%2_%3_gap%4.png", (SQ_label splitString "#") joinString "_", SQ_phase, round (time * 10), round (_mx * 100)];
            [_from, _c, _name] call SQ_aim;
            format ["SHOT|%1|%2|gap %3|sked %4", SQ_label, _name, _gs call SQ_v2, (getPosWorldVisual SQ_track) call SQ_v2] call SQ_log;
        };
        if ((_mx > 0.10 || {_sink > 0.08}) && {_now >= SQ_nextD} && {SQ_phase != "lifted"}) then {
            SQ_nextD = _now + 0.7;
            format ["D|%1|%2|%3|feet %4|sked %5 up %6|head, middle, foot: [gap, surface height, its LOD, its model, sunk by, under model] %7", SQ_label, SQ_phase, time call SQ_r2, _feet call SQ_v2,
                (getPosWorldVisual SQ_track) call SQ_v2, (vectorUpVisual SQ_track) call SQ_v2,
                _g apply {[(_x select 0) call SQ_r2, ((_x select 1) select 0) call SQ_r2, (_x select 1) select 1, (_x select 1) select 3, (_x select 2) call SQ_r2, (_x select 3) select 3]}] call SQ_log;
            {
                _x params ["_front", "_rear", "_hand", "_beyond", "_ceil", "_r", "_lies"];
                format ["L|%1|front %2 rear %3 hand %4 beyond %5 ceilings %6 -> %7|lies now %8", _forEachIndex, _front call SQ_v2, _rear call SQ_v2, _hand call SQ_v2, _beyond, _ceil call SQ_v2, _r call SQ_v2, _lies call SQ_v2] call SQ_log;
            } forEach SQ_dl;
            {
                _x params ["_gx", "_gy", "_from", "_reach", "_r", "_top"];
                private _hits = (lineIntersectsSurfaces [[_gx, _gy, _from + 0.5 + _reach], [_gx, _gy, _from - 0.5 - 1.5 * _reach], SQ_track, player, true, -1, "ROADWAY", "NONE"]) apply {
                    [((_x select 0) select 2) call SQ_r2, if (isNull (_x select 2)) then {"-"} else {(getModelInfo (_x select 2)) select 0}]
                };
                format ["G|%1|xy %2|from %3 reach %4 -> %5|terrain %6|walk surfaces in its window, from the top %7|limit %8", _forEachIndex, [_gx, _gy] call SQ_v2, _from call SQ_r2, _reach call SQ_r2, _r call SQ_r2,
                    (getTerrainHeightASL [_gx, _gy]) call SQ_r2, _hits, if (_top > 1e8) then {"none"} else {_top call SQ_r2}] call SQ_log;
            } forEach SQ_dg;
        };
    };
    addMissionEventHandler ["Draw3D", {call SQ_recorder}];
    [{
        if (SQ_shotAt < 0) exitWith {};
        if (diag_frameNo == SQ_shotAt) then {screenshot SQ_shotName;};
        if (diag_frameNo >= SQ_shotAt + 3) then {
            if (SQ_phase != "") then {SQ_cam cameraEffect ["terminate", "back"];};
            SQ_shotAt = -1;
        };
    }, 0] call CBA_fnc_addPerFrameHandler;
    // every frame: walk the player to the next point, turning at no more than 150 degrees a second
    [{
        if (!SQ_walk) exitWith {};
        if (SQ_wpi >= count SQ_wp) exitWith {SQ_walk = false;};
        private _t = SQ_wp select SQ_wpi;
        private _p = getPosASL player;
        private _d = _p distance2D _t;
        if (_d < 0.4) exitWith {SQ_wpi = SQ_wpi + 1; SQ_bestD = 1e9; SQ_progAt = diag_tickTime;};
        private _want = ((_t select 0) - (_p select 0)) atan2 ((_t select 1) - (_p select 1));
        private _cur = getDir player;
        private _diff = (((_want - _cur) mod 360) + 540) mod 360 - 180;
        private _step = 150 * (diag_deltaTime min 0.1);
        player setDir (_cur + ((_diff max -_step) min _step));
        if (diag_tickTime > SQ_moveAt && {abs _diff < 50}) then {SQ_moveAt = diag_tickTime + 0.3; player playMoveNow SQ_move;};
        if (_d < SQ_bestD - 0.05) then {SQ_bestD = _d; SQ_progAt = diag_tickTime;};
        if (diag_tickTime - SQ_progAt > 6) then {SQ_walk = false; SQ_stuck = true;};
    }, 0] call CBA_fnc_addPerFrameHandler;

    // ---- a look at one place: what stands there in each kind of shape, as heights over a level, every 0.2 m
    // ("." nothing within 2 m over it, 0-9 decimetres, a-k 1.0 to 2.0 m; x east, y north down the lines)
    if (SQ_probe isNotEqualTo []) exitWith {
        SQ_probe params ["_at", "_half"];
        player setPosASL [(_at select 0) + 30, _at select 1, getTerrainHeightASL [(_at select 0) + 30, _at select 1]];
        sleep 8;
        {
            private _lod = _x;
            format ["PROBE|%1|around %2, level %3, x %4 to %5, y %6 down to %7, step 0.2", _lod, _at call SQ_v2, (_at select 2) call SQ_r2, -_half, _half, _half, -_half] call SQ_log;
            private _rows = [];
            isNil {
                for "_dy" from _half to -_half step -0.2 do {
                    private _row = "";
                    for "_dx" from -_half to _half step 0.2 do {
                        private _h = (lineIntersectsSurfaces [[(_at select 0) + _dx, (_at select 1) + _dy, (_at select 2) + 2], [(_at select 0) + _dx, (_at select 1) + _dy, (_at select 2) + 0.03], player, objNull, true, 1, _lod, "NONE"]) select {!isNull (_x select 2)};
                        _row = _row + (if (_h isEqualTo []) then {"."} else {
                            "0123456789abcdefghijklmnop" select [(floor ((((((_h select 0) select 0) select 2) - (_at select 2)) max 0) * 10)) min 25, 1]
                        });
                    };
                    _rows pushBack _row;
                };
            };
            {format ["PROBE|%1|%2", _lod, _x] call SQ_log;} forEach _rows;
        } forEach ["GEOM", "VIEW", "FIRE", "ROADWAY", "PHYSX"];
        // the same from the side: lines 2.4 m long through the place at heights over the level, both ways, per kind of shape
        {
            private _lod = _x;
            {
                private _hgt = _x;
                private _n = 0; private _what = [];
                for "_a" from 0 to 150 step 30 do {
                    for "_o" from -1.2 to 1.2 step 0.2 do {
                        private _p0 = [(_at select 0) + _o * cos _a - 1.2 * sin _a, (_at select 1) - _o * sin _a - 1.2 * cos _a, (_at select 2) + _hgt];
                        private _p1 = [(_at select 0) + _o * cos _a + 1.2 * sin _a, (_at select 1) - _o * sin _a + 1.2 * cos _a, (_at select 2) + _hgt];
                        {
                            private _hits = (lineIntersectsSurfaces [_x select 0, _x select 1, player, objNull, true, -1, _lod, "NONE"]) select {!isNull (_x select 2) && {abs ((_x select 1) select 2) < 0.7}};
                            if (_hits isNotEqualTo []) then {_n = _n + 1; _what pushBackUnique ((getModelInfo ((_hits select 0) select 2)) select 0);};
                        } forEach [[_p0, _p1], [_p1, _p0]];
                    };
                };
                format ["PROBE|%1|side lines at %2 m over the level: %3 of 156 meet something upright %4", _lod, _hgt, _n, _what] call SQ_log;
            } forEach [0.06, 0.15, 0.3, 0.45];
        } forEach ["GEOM", "VIEW", "FIRE", "PHYSX"];
        "DONE" call SQ_log;
    };
    // ---- how each litter lies on flat, empty ground (the reference for "no gap"), and whether it falls
    private _flat = [];
    isNil {
        for "_k" from 1 to 20000 do {
            private _p = [(_k * 617.3) mod worldSize, (_k * 389.7) mod worldSize];
            if ((getTerrainHeightASL _p) > 2 && {((surfaceNormal _p) select 2) > 0.99995} && {!surfaceIsWater _p}
                && {(nearestTerrainObjects [_p, [], 12, false]) isEqualTo []} && {(nearestObjects [_p, [], 12]) isEqualTo []}
                && {([[6, 0], [-6, 0], [0, 6], [0, -6]] findIf {abs ((getTerrainHeightASL [(_p select 0) + (_x select 0), (_p select 1) + (_x select 1)]) - (getTerrainHeightASL _p)) > 0.02}) < 0}) exitWith {_flat = _p;};
        };
    };
    if (_flat isEqualTo []) then {_flat = [worldSize / 2, worldSize / 2]; "CAL|no flat empty ground found: the middle of the map is used" call SQ_log;};
    player setPosASL [(_flat select 0) + 4, _flat select 1, getTerrainHeightASL [(_flat select 0) + 4, _flat select 1]];
    sleep 1;
    {
        private _cls = _x;
        private _o = if (_cls == "ACME_SKED_Open") then {[_cls, [_flat select 0, _flat select 1, 0], 0] call acme_sked_fnc_place} else {createVehicle [_cls, [_flat select 0, _flat select 1, 0], [], 0, "CAN_COLLIDE"]};
        sleep 3;
        private _c = getPosWorld _o; private _t = getTerrainHeightASL _c;
        private _root = getArray (configOf _o >> "acmeTowRoot");
        private _foot = _o selectionPosition ["foot_end", "Memory"];
        private _bb = 0 boundingBoxReal _o;
        private _ys = [(_root select 1) - 0.12, 0, (_foot select 1) + 0.12];
        if (_foot isEqualTo [0, 0, 0]) then {_ys set [2, ((_bb select 0) select 1) + 0.2];};
        private _undersides = _ys apply {
            private _p = _o modelToWorldWorld [0, _x, 0];
            ["GEOM", "VIEW", "FIRE", "ROADWAY"] apply {
                private _h = (lineIntersectsSurfaces [[_p select 0, _p select 1, (_p select 2) - 0.6], [_p select 0, _p select 1, (_p select 2) + 0.6], player, objNull, true, -1, _x, "NONE"]) select {(_x select 2) isEqualTo _o};
                if (_h isEqualTo []) then {-9} else {((((_h select 0) select 0) select 2) - _t) call SQ_r3}
            }
        };
        format ["CAL|%1|at %2|centre over the terrain %3|atl %4|up %5|box (visual) %6|box (geometry) %7|tow root %8 foot_end %9|sampled at y %10|its own shapes from below, over the terrain [GEOM, VIEW, FIRE, ROADWAY] per place %11|mass %12 sim %13",
            _cls, _c call SQ_v2, ((_c select 2) - _t) call SQ_r3, (getPosATL _o) apply {_x call SQ_r3}, (vectorUp _o) apply {_x call SQ_r3}, [(_bb select 0) apply {_x call SQ_r3}, (_bb select 1) apply {_x call SQ_r3}],
            ((2 boundingBoxReal _o) select [0, 2]) apply {_x apply {_x call SQ_r3}}, _root, _foot apply {_x call SQ_r3}, _ys call SQ_v2, _undersides, getMass _o, simulationEnabled _o] call SQ_log;
        SQ_cal set [_cls, [(_c select 2) - _t, _ys]];
        _o setPosWorld (_c vectorAdd [0, 0, 1]);
        sleep 2.5;
        format ["CAL|%1|put 1 m up, 2.5 s later: centre over the terrain %2, velocity %3", _cls, (((getPosWorld _o) select 2) - _t) call SQ_r3, (velocity _o) call SQ_v2] call SQ_log;
        deleteVehicle _o;
    } forEach ["ACME_SKED_Open", "ACME_SKED_Wrapped"];

    // ---- the buildings
    private _blds = [];
    isNil {
        private _all = nearestTerrainObjects [[worldSize / 2, worldSize / 2], ["BUILDING", "HOUSE", "HIDE", "RUIN", "CHURCH", "CHAPEL", "FUELSTATION", "HOSPITAL", "BUNKER", "FORTRESS", "VIEW-TOWER", "TRANSMITTER", "WATERTOWER", "STACK", "TOURISM", "LIGHTHOUSE", "BUSSTOP"], worldSize, false, true];
        private _by = createHashMap;
        {
            private _m = toLowerANSI ((getModelInfo _x) select 0);
            if ((SQ_patterns findIf {_x in _m}) >= 0) then {(_by getOrDefault [_m, [], true]) pushBack _x;};
        } forEach _all;
        private _models = keys _by;
        _models sort true;
        format ["SURVEY|%1 buildings on the map|models that match %2: %3", count _all, SQ_patterns, _models apply {[_x, count (_by get _x)]}] call SQ_log;
        {
            private _sorted = [_by get _x, [], {
                private _bb = _x;
                (0 boundingBoxReal _bb) params ["_mn", "_mx"];
                private _hs = [[_mn select 0, _mn select 1], [_mx select 0, _mn select 1], [_mn select 0, _mx select 1], [_mx select 0, _mx select 1]] apply {getTerrainHeightASL (_bb modelToWorldWorld [_x select 0, _x select 1, 0])};
                (selectMax _hs) - (selectMin _hs)
            }, "DESCEND"] call BIS_fnc_sortBy;
            private _n = count _sorted;
            private _picks = [0];
            if (SQ_perModel > 1 && {_n > 1}) then {_picks pushBack (_n - 1);};
            if (SQ_perModel > 2 && {_n > 2}) then {_picks pushBack (floor (_n / 2));};
            {_blds pushBack (_sorted select _x);} forEach _picks;
        } forEach _models;
    };
    format ["SURVEY|%1 buildings picked (the steepest ground of each model first)", count _blds] call SQ_log;
    {
        if (_forEachIndex >= SQ_skip && {_forEachIndex < SQ_skip + SQ_maxBuildings}) then {
            private _m = (getModelInfo _x) select 0;
            [_x, format ["%1#%2", _m select [0, (count _m) - 4], _forEachIndex]] call SQ_runBuilding;
        };
    } forEach _blds;
    "DONE" call SQ_log;
};
