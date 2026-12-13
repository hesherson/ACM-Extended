// The reservoir pivots at the collar every rendered frame. Cache collision targets at 10 Hz.
// B438 (performance): the search for where the bag can lie (up to 60 tries of 4 collision queries) ran again at
// 10 Hz whenever the collar moved a centimeter, which it does while a casualty breathes or is carried. Now it runs
// when the collar has moved 2 cm, at most 4 times a second (once a second on Simple, never on Static, where the
// bag lies out of the face and down), with at most 30 tries. Queries are counted in ACME_perf_tubeQueries.
{
    private _entry = _y;
    _entry params ["_unit","_mask","_bag","","","_oxygen"];
    if (isNull _bag || {isNull _mask}) then {continue;};
        // ---- how the bag lies: it falls about the collar until something is under it
        private _out = vectorDirVisual _mask;
        private _top = vectorUpVisual _mask;
        private _right = _out vectorCrossProduct _top;
        private _pivot = _mask modelToWorldVisualWorld (_mask selectionPosition ["bag", "Memory"]);
        private _by = [_pivot apply {round (_x * 50)}, _out apply {round (_x * 50)}, _top apply {round (_x * 50)}, _oxygen, vest _unit];
        private _mode = missionNamespace getVariable ["ACME_perf_tubePhysics",2];
        if (_by isNotEqualTo (_entry select 8) && {diag_tickTime >= (_entry param [13,0])}) then {
            _entry set [13,diag_tickTime + ([0,1,0.25] select (_mode max 0))];
            _entry set [8, _by];
            // under the bag: half its thickness, what he wears over the shape the game knows of him (1 cm; a vest 4 cm more)
            private _gap = ([0.005, 0.021] select _oxygen) + 0.012 + ([0, 0.04] select ((vest _unit) != ""));
            private _upper = {
                params ["_d"];
                private _n = [0, 0, 1] vectorDiff (_d vectorMultiply (_d select 2));
                if ((vectorMagnitude _n) < 0.05) then {_n = _out vectorDiff (_d vectorMultiply (_d vectorDotProduct _out));};
                vectorNormalized _n
            };
            private _blocked = {
                params ["_d"];
                private _n = [_d] call _upper;
                private _w = _d vectorCrossProduct _n;
                private _hit = false;
                {
                    _x params ["_from", "_to", "_aside"];
                    private _a = _pivot vectorAdd (_d vectorMultiply _from) vectorAdd (_w vectorMultiply _aside) vectorDiff (_n vectorMultiply _gap);
                    private _b = _pivot vectorAdd (_d vectorMultiply _to) vectorAdd (_w vectorMultiply _aside) vectorDiff (_n vectorMultiply _gap);
                    {
                        private _what = _x select 2;
                        if (isNull _what || {_what isEqualTo _unit} || {!(_what isKindOf "CAManBase")}) exitWith {_hit = true;};
                    } forEach (lineIntersectsSurfaces [_a, _b, objNull, objNull, true, 4, "FIRE", "GEOM"]);
                    ACME_perf_tubeQueries = (missionNamespace getVariable ["ACME_perf_tubeQueries",0]) + 1;
                    if (_hit) exitWith {};
                } forEach [[0.02, 0.09, 0], [0.09, 0.275, 0], [0.09, 0.275, -0.06], [0.09, 0.275, 0.06]];
                _hit
            };
            // from out of his face and toward his feet, down by steps of 5 degrees, then finer
            private _d = vectorNormalized (_out vectorDiff _top);
            private _step = 5;
            private _tries = 0;
            if (_mode <= 0) then {_step = 0;};
            while {_step >= 1 && {_tries < 30}} do {
                _tries = _tries + 1;
                private _t = [0, 0, -1] vectorDiff (_d vectorMultiply (-(_d select 2)));
                if ((vectorMagnitude _t) < 0.02) exitWith {};
                private _try = vectorNormalized ((_d vectorMultiply (cos _step)) vectorAdd ((vectorNormalized _t) vectorMultiply (sin _step)));
                if ([_try] call _blocked) then {_step = _step / 2;} else {_d = _try;};
            };
            private _n = [_d] call _upper;
            _entry set [14, [
                [_d vectorDotProduct _right, _d vectorDotProduct _out, _d vectorDotProduct _top],
                [_n vectorDotProduct _right, _n vectorDotProduct _out, _n vectorDotProduct _top]
            ]];
        };

    private _target = _entry param [14,[]];
    if (_target isEqualTo []) then {continue;};
    private _basis = _entry param [15,_target];
    private _alpha = 1 - exp (-16 * (diag_deltaTime min 0.2));
    private _dir = vectorNormalized ((_basis select 0) vectorAdd (((_target select 0) vectorDiff (_basis select 0)) vectorMultiply _alpha));
    private _up = vectorNormalized ((_basis select 1) vectorAdd (((_target select 1) vectorDiff (_basis select 1)) vectorMultiply _alpha));
    _up = _up vectorDiff (_dir vectorMultiply (_up vectorDotProduct _dir));
    if (vectorMagnitude _up > 0.01) then {
        _basis = [_dir,vectorNormalized _up];
        _bag setVectorDirAndUp _basis;
        _entry set [15,_basis];
    };
} forEach (missionNamespace getVariable ["ACME_nrbVisuals",createHashMap]);
