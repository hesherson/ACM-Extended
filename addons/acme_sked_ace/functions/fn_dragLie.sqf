/*
 * How a dragged thing lies on what is under it. The height of the ground (fn_dragGround.sqf) is taken at nine
 * places along it, each looked for from the one before (the pulled end from the rescuer's feet).
 *
 * Stiff (a litter taken by its handles, the wheeled carrier, a casualty; and a bed looked for under a carried
 * litter): as a board does. It rests on the two places that carry its middle with none of the others sticking
 * through (the edge of their upper hull over its middle): on even ground and on a slope those are its ends; over a
 * kerb, a step or a sill they are the edge and one end, the other end in the air; on stairs the noses of two steps.
 * Where two such lines meet under its middle it takes the flatter.
 * (Measured 2026-11-18: with the ground under the two ends only, a casualty pulled up a doorstep had its middle
 * 12 cm inside the step; with five places the nose of a 0.4 m stair step still stood up to 0.5 m through it.)
 *
 * Dragged flat (a SKED on its strap; argument 8): it rolls over an edge instead of standing on it like a board and
 * tipping over at once when its middle has passed.
 * (Measured 2026-12-09 in Mehland, the side door of the grey barn, a stoop 0.75 m over the ground: a SKED pulled
 * over it lay flat on the stoop with its head end 0.76 m in the air for as long as its middle was on the stoop, and
 * then fell over the edge from one frame to the next.)
 *   - Where two neighbouring places differ by more than 10 cm, the edge between them is looked for (four halvings,
 *     to 2 cm), so what it lies on does not change in jumps of an eighth of its length as it is pulled along.
 *   - Its slope is the mean slope of the upper hull, each part of it counted by where along the thing it is: the
 *     middle most, the ends not at all. So it tips over an edge little by little while the edge passes under it,
 *     both ends at half the height of the edge when the edge is under its middle, and on even ground, a slope and a
 *     flight of stairs it lies as the board does.
 *   - With that slope it is put on the hull. Where it then rests on an edge with both ends in the air, it lies into
 *     the edge by up to what it can bend (argument 8), never more than either end is in the air.
 *   - Its pulled end is lifted to a step it is about to be pulled onto over the last 25 cm before it, the way the
 *     strap takes it up there, instead of jumping onto the step.
 *
 * Arguments: 0: x, y of its pulled end, 1: x, y of its trailing end, 2: where the rescuer stands (ASL),
 * 3 and 4: objects to look through, 5: how far it reaches beyond its pulled end <NUMBER> (default: 0; a casualty
 * is pulled by the neck and the head lies beyond it), 6: heights to look for a bed under (fn_dragSupport.sqf),
 * 7: the heights (ASL) of the ground under its pulled end and its trailing end as it lies now <ARRAY> (default:
 * [], not known), 8: how far it may lie into an edge it is pulled over <NUMBER> (default: -1, it is stiff).
 * Returns: [height of its pulled end, height of its trailing end] (ASL), and how it leans to its right (rise per
 * metre).
 * Where it lies now is the limit of what it can get onto: a walk surface more than a step (0.3 m) over where it
 * lies at that place is not ground for it, unless the rescuer stands that high himself. Stairs, kerbs, doorsteps
 * and ramps it comes to are within that, and the rescuer is on them first; the floor of a building it is pulled
 * past outside, 0.6 m over the ground it lies on, is not (fn_dragGround.sqf).
 */
params ["_front", "_rear", "_hand", "_ignore1", "_ignore2", ["_beyond", 0], ["_ceilings",[]], ["_lies",[]], ["_bend", -1]];
private _length = (_front distance2D _rear) max 0.1;
// the far end of what is laid out: the pulled end, or what reaches beyond it
private _tip = [(_front select 0) + ((_front select 0) - (_rear select 0)) * _beyond / _length, (_front select 1) + ((_front select 1) - (_rear select 1)) * _beyond / _length];
private _z = [0, 0, 0, 0, 0, 0, 0, 0, 0];
private _supportNormal = [];
private _known = _hand select 2;
private _reach = ((_tip distance2D _hand) max 0.3) min 0.8;
private _part = (_length + _beyond) / 8;
// the highest a walk surface may be at a place along it (0: its trailing end, 1: its far end)
private _limit = {
    if (_lies isEqualTo []) then {1e9} else {
        (((_lies select 1) + ((_lies select 0) - (_lies select 1)) * _this * (_length + _beyond) / _length) + 0.3) max ((_hand select 2) + 0.1)
    }
};
for "_i" from 8 to 0 step -1 do {
    private _s = _i / 8;
    private _xy = [(_rear select 0) + ((_tip select 0) - (_rear select 0)) * _s,
        (_rear select 1) + ((_tip select 1) - (_rear select 1)) * _s];
    if (_ceilings isEqualTo []) then {
        _known = [_xy select 0,_xy select 1,_known,_ignore1,_ignore2,_reach,_s call _limit] call acme_sked_fnc_dragGround;
    } else {
        private _ceiling = (_ceilings select 1) + ((_ceilings select 0) - (_ceilings select 1)) * _s;
        private _support = [_xy,_ceiling,_ignore1,_ignore2] call acme_sked_fnc_dragSupport;
        _known = _support select 0;
        if (_i == 4) then {_supportNormal = _support select 1;};
    };
    _z set [_i, _known];
    _reach = _part;
};
private _best = [_z select 8, _z select 0];
if (_bend < 0 || {_ceilings isNotEqualTo []}) then {
    // the upper hull of the nine, from the trailing end (0) to the far end (8)
    private _hull = [];
    for "_i" from 0 to 8 do {
        while {
            private _n = count _hull;
            _n >= 2 && {
                private _a = _hull select (_n - 2);
                private _b = _hull select (_n - 1);
                ((_z select _b) - (_z select _a)) * (_i - _a) <= ((_z select _i) - (_z select _a)) * (_b - _a) + 1e-6
            }
        } do {
            _hull deleteAt ((count _hull) - 1);
        };
        _hull pushBack _i;
    };
    // the edge of it that carries the middle (4); where the middle is a corner of it, the flatter of the two
    private _least = 1e9;
    for "_k" from 0 to ((count _hull) - 2) do {
        private _a = _hull select _k;
        private _b = _hull select (_k + 1);
        if (_a <= 4 && {_b >= 4}) then {
            private _slope = ((_z select _b) - (_z select _a)) / (_b - _a);       // per eighth of its length
            if (abs _slope < _least) then {
                _least = abs _slope;
                private _base = (_z select _a) - _slope * _a;
                _best = [_base + _slope * 8 * _length / (_length + _beyond), _base];
            };
        };
    };
} else {
    // Between two places of different height: where the edge is. 0: the height at a share of the way from the
    // first place (0) to the second (1) <CODE>, 1 and 2: the heights at the two. Returns [share and height on the
    // first place's side of the edge, share and height on the other side], or [] where the ground only slopes
    // (half way it is at about half the height: no edge to find).
    private _edge = {
        params ["_ground", "_z0", "_z1"];
        private _a = 0;
        private _b = 1;
        private _za = _z0;
        private _zb = _z1;
        private _stepped = true;
        for "_k" from 0 to 3 do {
            private _m = (_a + _b) / 2;
            private _zm = _m call _ground;
            if (_k == 0 && {abs (_zm - (_z0 + _z1) / 2) < 0.25 * abs (_z1 - _z0)}) exitWith {_stepped = false;};
            if (abs (_zm - _za) <= abs (_zm - _zb)) then {_a = _m; _za = _zm;} else {_b = _m; _zb = _zm;};
        };
        if (_stepped) then {[_a, _za, _b, _zb]} else {[]}
    };
    // the places: [where along it (0: its trailing end, 1: its far end), height, the top of an edge (1) or not (0)]
    private _places = [];
    {_places pushBack [_forEachIndex / 8, _x, 0];} forEach _z;
    // Its pulled end is lifted to a step it is about to be pulled onto, the nearer the higher. (Toward the rescuer,
    // not along itself: pulled along a kerb it does not rise to it.)
    private _ahead = _tip distance2D _hand;
    if (_ahead > 0.1) then {
        private _far = 0.25 min _ahead;
        private _to = [(_tip select 0) + ((_hand select 0) - (_tip select 0)) * _far / _ahead, (_tip select 1) + ((_hand select 1) - (_tip select 1)) * _far / _ahead];
        private _top = 1 call _limit;
        private _zTo = [_to select 0, _to select 1, _hand select 2, _ignore1, _ignore2, ((_ahead - _far) max 0.3) min 0.8, _top] call acme_sked_fnc_dragGround;
        if (_zTo > (_z select 8) + 0.06) then {
            private _step = [{
                [(_tip select 0) + ((_to select 0) - (_tip select 0)) * _this, (_tip select 1) + ((_to select 1) - (_tip select 1)) * _this,
                    _zTo, _ignore1, _ignore2, _part, _top] call acme_sked_fnc_dragGround
            }, _z select 8, _zTo] call _edge;
            if (_step isNotEqualTo []) then {
                (_places select 8) set [1, (_z select 8) + (_zTo - (_z select 8)) * (1 - (_step select 0))];
            };
        };
    };
    // the edges between its places (each looked for from the higher of the two, as far as fn_dragGround.sqf reaches
    // over one part of it): the two sides of each, between the places they lie between
    private _between = [[], [], [], [], [], [], [], []];
    for "_i" from 8 to 1 step -1 do {
        private _za = _z select _i;
        private _zb = _z select (_i - 1);
        if (abs (_za - _zb) > 0.10) then {
            private _high = _za max _zb;
            private _step = [{
                private _s = (_i - _this) / 8;
                [(_rear select 0) + ((_tip select 0) - (_rear select 0)) * _s, (_rear select 1) + ((_tip select 1) - (_rear select 1)) * _s,
                    _high, _ignore1, _ignore2, _part, _s call _limit] call acme_sked_fnc_dragGround
            }, _za, _zb] call _edge;
            if (_step isNotEqualTo []) then {
                _step params ["_fa", "_ha", "_fb", "_hb"];
                private _pa = if (_fa == 0) then {_places select _i} else {[(_i - _fa) / 8, _ha, 0]};
                private _pb = if (_fb == 1) then {_places select (_i - 1)} else {[(_i - _fb) / 8, _hb, 0]};
                if (_fb != 1) then {(_between select (_i - 1)) pushBack _pb;};
                if (_fa != 0) then {(_between select (_i - 1)) pushBack _pa;};
                ([_pb, _pa] select (_ha > _hb)) set [2, 1];
            };
        };
    };
    private _line = [];
    {
        _line pushBack _x;
        if (_forEachIndex < 8) then {_line append (_between select _forEachIndex);};
    } forEach _places;
    // their upper hull, from the trailing end to the far end
    private _hull = [];
    {
        private _p = _x;
        while {
            private _n = count _hull;
            _n >= 2 && {
                private _a = _hull select (_n - 2);
                private _b = _hull select (_n - 1);
                ((_b select 1) - (_a select 1)) * ((_p select 0) - (_a select 0)) <= ((_p select 1) - (_a select 1)) * ((_b select 0) - (_a select 0)) + 1e-9
            }
        } do {
            _hull deleteAt ((count _hull) - 1);
        };
        _hull pushBack _p;
    } forEach _line;
    // How much of the thing counts up to a place along it: nothing at its ends, most in its middle (the share of a
    // triangle over its length that lies before the place).
    private _share = {if (_this <= 0.5) then {2 * _this * _this} else {1 - 2 * (1 - _this) * (1 - _this)}};
    private _weights = [];
    private _slope = 0;     // over its whole laid out length
    for "_k" from 0 to ((count _hull) - 2) do {
        (_hull select _k) params ["_sa", "_ha"];
        (_hull select (_k + 1)) params ["_sb", "_hb"];
        private _weight = ((_sb call _share) - (_sa call _share)) max 0;
        _weights pushBack _weight;
        if (_sb - _sa > 1e-6) then {_slope = _slope + (_hb - _ha) / (_sb - _sa) * _weight;};
    };
    // with that slope, on the hull: the height of its trailing end, and whether what it rests on is the top of an edge
    private _base = -1e9;
    private _onEdge = false;
    {
        private _c = (_x select 1) - _slope * (_x select 0);
        if (_c > _base) then {_base = _c; _onEdge = (_x select 2) > 0;};
    } forEach _hull;
    // On an edge, both ends in the air: it lies into the edge, by three times its mean height over the hull (so it
    // comes on little by little), at most by what it can bend, and never more than either end is in the air. (Not
    // on a rise of the terrain: there its middle would lie in the ground.)
    if (_onEdge && {_bend > 0}) then {
        private _mean = 0;
        {
            (_hull select _forEachIndex) params ["_sa", "_ha"];
            (_hull select (_forEachIndex + 1)) params ["_sb", "_hb"];
            _mean = _mean + _x * ((_base + _slope * _sa - _ha) + (_base + _slope * _sb - _hb)) / 2;
        } forEach _weights;
        private _last = _hull select ((count _hull) - 1);
        _base = _base - (((((3 * _mean) min _bend) min (_base - ((_hull select 0) select 1))) min (_base + _slope - (_last select 1))) max 0);
    };
    _best = [_base + _slope * _length / (_length + _beyond), _base];
};
// How it leans to the side: with the terrain, where it lies on the terrain. (Not with kerbs and steps beside it:
// that would throw it over from one frame to the next. Measured on a 23 degree slope: without this a SKED lying
// across the slope had one edge 12 cm in the ground and the other as far over it.)
private _midAt = [((_rear select 0) + (_tip select 0)) / 2, ((_rear select 1) + (_tip select 1)) / 2];
private _side = 0;
if (_supportNormal isNotEqualTo [] || {abs ((_z select 4) - getTerrainHeightASL _midAt) < 0.05}) then {
    private _normal = if (_supportNormal isEqualTo []) then {surfaceNormal _midAt} else {_supportNormal};
    // to its right: the rise per metre
    _side = (-(((_normal select 0) * ((_front select 1) - (_rear select 1)) - (_normal select 1) * ((_front select 0) - (_rear select 0))) / _length)
        / ((_normal select 2) max 0.5)) max -0.6 min 0.6;
};
_best + [_side]
