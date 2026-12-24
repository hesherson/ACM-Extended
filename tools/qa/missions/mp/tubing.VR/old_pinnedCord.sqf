// Local visible links for ropes whose cargo end Arma drops beneath an attached prop.
// Keep the native rope. Use its segment poses when available and pinned at both fittings,
// otherwise integrate the same paid-out length with gravity and two fixed endpoints.
params ["_rope","_from","_to","_length","_oxygen",["_aOffset",[0,0,0]],["_bOffset",[0,0,0]],["_sectionSag",-1],["_tubeMesh",""],["_aAxis",[]],["_bAxis",[]]];
private _count = (ceil (_length / 0.15) max 3) min 40;
// Uniformly scaled links also change diameter. Fixed spans already have sag
// samples at each hook, so fit the nearest number of nominal-length links.
if (_sectionSag >= 0 && {!_oxygen} && {_tubeMesh == ""}) then {
    _count = round (_length / 0.15) max 1 min 40;
};
private _mesh = ["acm_extended\models\acme_cord_link.p3d","acm_extended\models\acme_o2_link.p3d"] select _oxygen;
private _pinnedTube = _tubeMesh != "";
if (_pinnedTube) then {_mesh = _tubeMesh;};
// B431: an oxygen hose given a tube mesh is the IV tube's kind of line (three links a point, solved every frame,
// the same bend limit), without the IV set's luer lock. With the two fittings' axes (in the model axes of _from
// and _to) its first 5 cm at each fitting is one rigid link along the fitting, and the hose is solved between
// the ends of those two.
private _ends = [[],[_aAxis,_bAxis]] select (_oxygen && {_pinnedTube} && {_aAxis isNotEqualTo []} && {_bAxis isNotEqualTo []});
private _links = [];
private _renderCount = _count * ([1,3] select _pinnedTube);
for "_i" from 1 to _renderCount do {
    private _link = createSimpleObject [_mesh,getPosWorld _from,true];
    // B417: made hidden. The handler shows the links once both ends are in place and the
    // line has been laid between them, so a link never bridges to an end that is not there yet.
    _link hideObject true;
    _links pushBack _link;
};
// The rig's native rope has a dark tube model under the visible tan sheath.
if (_pinnedTube || {!_oxygen}) then {
    _rope hideObject true;
};
if (_pinnedTube) then {
    _rope setVariable ["ACME_ivPinnedLinks",_links];
};
private _luer = objNull;
if (_pinnedTube && {!_oxygen}) then {
    _luer = createSimpleObject ["acm_extended\models\iv_luer_lock.p3d",getPosWorld _from,true];
    _luer hideObject true;
    _rope setVariable ["ACME_ivLuer",_luer];
};
private _segments = ropeSegments _rope;
{_x hideObject true;} forEach _segments;
private _points = [];
private _prev = [];
private _outletWorld = {
    if (!_pinnedTube) exitWith {_to modelToWorldVisualWorld _bOffset};
    private _hardware = _to getVariable ["ACME_ivInlineTail",objNull];
    if (isNull _hardware) exitWith {_to modelToWorldVisualWorld (_to getVariable ["ACME_ivFlexibleOutlet",_bOffset])};
    _hardware modelToWorldVisualWorld (_hardware getVariable "ACME_ivTailOutlet")
};
// B417: the line is laid between its two ends by the handler, on the first pass that finds both in
// place and again after an end has jumped. In the frame a line is made its ends are often not there
// yet: fn_ivLineAnchor.sqf makes the helper at the map's corner and attaches it, the bag is made at
// [0,0,0] and attached, and the tail on the bag is attached a few lines before this runs.
private _lay = {
    params ["_a","_b","_length","_count","_oxygen","_pinnedTube","_points","_prev",["_wayA",[0,0,0]],["_wayB",[0,0,0]]];
    private _delta = _b vectorDiff _a;
    private _side = vectorNormalized (_delta vectorCrossProduct [0,0,1]);
    if (vectorMagnitude _side < 0.1) then {_side = [1,0,0];};
    private _slack = 0.5 * sqrt (0 max (_length^2 - (_a vectorDistance _b)^2));
    _points resize 0;
    _prev resize 0;
    // B431: a hose drawn as the IV tube is cannot be laid in a V, which folds it in two at the point. It is laid
    // leaving each fitting the way that fitting points, its spare length in round turns (ACME_fnc_hoseLay).
    if (_oxygen && {_pinnedTube}) exitWith {
        {_points pushBack _x; _prev pushBack (+_x);} forEach ([_a,_b,_length,_count,_wayA,_wayB] call ACME_fnc_hoseLay);
    };
    for "_i" from 0 to _count do {
        private _t = _i / _count;
        private _p = _a vectorAdd (_delta vectorMultiply _t);
        // Lay excess oxygen tubing beside the equipment. Tension can take up this slack immediately.
        if (_oxygen) then {_p = _p vectorAdd (_side vectorMultiply (_slack * (1 - abs (2*_t-1))));};
        if (_pinnedTube && {!_oxygen}) then {
            _p set [2,((_p#2) - 4*_t*(1-_t)*_slack) max (getTerrainHeightASL _p + 0.005)];
        };
        _points pushBack _p;
        _prev pushBack _p;
    };
};
private _a = _from modelToWorldVisualWorld _aOffset;
private _b = call _outletWorld;
[_a,_b,_length,_count,_oxygen,_pinnedTube,_points,_prev] call _lay;
[{ private _T0 = diag_tickTime; _this call {
    params ["_state","_id"];
    _state params ["_rope","_from","_to","_links","_points","_prev","_segments","_last","_quiet","_lastA","_lastB","_oldLength","_oxygen","_aOffset","_bOffset","_sectionSag","_pinnedTube","_tubeMesh","_renderMesh","_outletWorld","_luer","_placed","_shown","_made","_lay","_ends"];
    if (isNull _rope || {isNull _from} || {isNull _to}) exitWith {
        {if (!isNull _x) then {deleteVehicle _x;};} forEach _links;
        deleteVehicle _luer;
        [_id] call CBA_fnc_removePerFrameHandler;
    };
    private _a = _from modelToWorldVisualWorld _aOffset;
    private _b = call _outletWorld;
    private _length = ropeLength _rope;
    private _count = count _points - 1;
    private _stubbed = _ends isNotEqualTo [];
    private _tipA = _a;
    private _tipB = _b;
    private _dirA = [0,0,0];
    private _dirB = [0,0,0];
    if (_stubbed) then {
        // B431: a rigid 5 cm link at each fitting, along it. The hose between them is drawn through the middles
        // of the solved line's pieces, so the line's two fixed ends stand half a piece further out along the
        // fittings: the drawn hose then leaves each rigid link straight on, without a corner.
        _dirA = vectorNormalized ((_from modelToWorldVisualWorld (_aOffset vectorAdd (_ends#0))) vectorDiff _tipA);
        _dirB = vectorNormalized ((_to modelToWorldVisualWorld (_bOffset vectorAdd (_ends#1))) vectorDiff _tipB);
        private _piece = ((_length - .1) max .15) / (_count + 1);
        _a = _tipA vectorAdd (_dirA vectorMultiply (.05 + _piece / 2));
        _b = _tipB vectorAdd (_dirB vectorMultiply (.05 + _piece / 2));
        _length = _piece * _count;
    };
    // B417: "the IV line exploding and becoming really big when setting it up". A link is scaled whole by
    // the distance it has to cover, so its thickness grows with it, and nothing checked the ends: with one
    // end still at the map's corner the links were thousands of times their size, and the solver below
    // needed about a second to bring the far points home. Both ends are in place when they are no
    // further apart than the line could ever reach and neither has jumped since the last pass. Until then
    // (and whenever that stops being true) the links are hidden and the line is laid anew.
    private _span = _a vectorDistance _b;
    private _inPlace = _span <= 1.5 * (_length max _made max ([0.5,3] select _pinnedTube)) + 0.5
        && {(_a vectorDistance _lastA) <= 1.5} && {(_b vectorDistance _lastB) <= 1.5};
    if (!_inPlace) exitWith {
        _state set [8,0]; _state set [9,_a]; _state set [10,_b]; _state set [21,0];
        if (_shown) then {
            {_x hideObject true;} forEach _links;
            if (!isNull _luer) then {_luer hideObject true;};
            _state set [22,false];
        };
    };
    if (_placed == 0) then {
        // A line made before its length or its ends were known can have too few links for this span:
        // add links (to the nominal 15 cm a point) instead of stretching the few.
        private _want = (ceil ((_length max _span) / 0.15) max 3) min 40;
        if (_pinnedTube && {_want > 2 * _count}) then {
            for "_i" from 1 to ((_want - _count) * 3) do {
                private _link = createSimpleObject [_renderMesh,_a,true];
                _link hideObject true;
                _links pushBack _link;
            };
            _count = _want;
        };
        [_a,_b,_length max _made,_count,_oxygen,_pinnedTube,_points,_prev,_dirA,_dirB] call _lay;
        _quiet = 0;
    };
    private _thermal = _pinnedTube && {_to getVariable ["ACME_ivThermalTube",false]};
    private _desired = _tubeMesh;
    if (_thermal) then {
        private _fluid = _to getVariable ["ACME_ivTubeFluid","clear"];
        _desired = "acm_extended\models\qtts_link" + (["_"+_fluid,""] select (_fluid == "clear")) + ".p3d";
    };
    if (_desired != _renderMesh) then {
        {
            deleteVehicle _x;
            private _link = createSimpleObject [_desired,_a,true];
            _link hideObject true;
            _links set [_forEachIndex,_link];
        } forEach +_links;
        // Shown again at the end of this same pass, placed and scaled, when the line may be seen.
        _shown = false;
        _state set [22,false];
        _state set [18,_desired];
        _rope setVariable ["ACME_ivPinnedLinks",_links];
        _quiet = 0;
    };
    // The engine may publish rope segments a frame after ropeCreate.
    if ((_pinnedTube || {!_oxygen}) && {_segments isEqualTo []}) then {
        _segments = ropeSegments _rope;
        {_x hideObject true;} forEach _segments;
        _state set [6,_segments];
    };
    private _moving = _a vectorDistance _lastA > ([0.002,0.0002] select _pinnedTube) || {_b vectorDistance _lastB > ([0.002,0.0002] select _pinnedTube)} || {abs (_length-_oldLength)>0.003};
    private _dt = (diag_tickTime - _last) min 0.045;
    _state set [7,diag_tickTime];
    if (!_moving && {_quiet > 15}) exitWith {};
    _state set [9,_a]; _state set [10,_b]; _state set [11,_length];
    private _ends = ropeEndPosition _rope;
    private _native = !_pinnedTube && {count _segments >= _count} && {count _ends == 2}
        && {AGLToASL (_ends#1) vectorDistance _b < 0.025}
        && {getPosWorldVisual (_segments#0) vectorDistance _a < 0.16};
    _points set [0,_a]; _points set [_count,_b];
    private _before = +_points;
    switch (true) do {
    case (_sectionSag >= 0): {
        private _delta = _b vectorDiff _a;
        for "_i" from 1 to (_count - 1) do {
            private _t = _i / _count;
            _points set [_i,(_a vectorAdd (_delta vectorMultiply _t)) vectorDiff [0,0,4 * _sectionSag * _t * (1 - _t)]];
        };
    };
    case _native: {
        for "_i" from 1 to (_count - 1) do {
            private _p = getPosWorldVisual (_segments select floor (_i * count _segments / _count));
            _prev set [_i,_points#_i]; _points set [_i,_p];
        };
    };
    default {
        private _step = (_length max (_a vectorDistance _b)) / _count;
        private _gravity = [0,0,-9.81*_dt*_dt];
        for "_i" from 1 to (_count - 1) do {
            private _p = _points#_i;
            _points set [_i,(_p vectorAdd ((_p vectorDiff (_prev#_i)) vectorMultiply 0.90)) vectorAdd _gravity];
            _prev set [_i,_p];
        };
        for "_pass" from 1 to 6 do {
            for "_j" from 0 to (_count - 1) do {
                private _i = [_j,_count-1-_j] select (_pass mod 2 == 0);
                private _left = _points#_i;
                private _right = _points#(_i+1);
                private _d = _right vectorDiff _left;
                private _r = vectorMagnitude _d;
                if (_r > 0.0001) then {
                    private _w = if (_i==0 || {_i+1==_count}) then {1} else {0.5};
                    private _correction = _d vectorMultiply (_w*(1-_step/_r));
                    if (_i>0) then {_points set [_i,_left vectorAdd _correction];};
                    if (_i+1<_count) then {_points set [_i+1,_right vectorDiff _correction];};
                };
            };
            if (_stubbed) then {
                // B431: the hose leaves each rigid end piece onward, within the 36 degrees a joint may bend.
                {
                    _x params ["_i","_tip","_dir"];
                    private _near = (_points#_i) vectorDiff _tip;
                    private _reach = vectorMagnitude _near;
                    private _along = _near vectorDotProduct _dir;
                    if (_reach > .0001 && {_along < _reach * .809}) then {
                        private _aside = _near vectorDiff (_dir vectorMultiply _along);
                        if (vectorMagnitude _aside < .0001) then {_aside = _dir vectorCrossProduct [0,0,1];};
                        if (vectorMagnitude _aside < .0001) then {_aside = [1,0,0];};
                        _points set [_i,_tip vectorAdd ((_dir vectorMultiply (_reach * .809)) vectorAdd ((vectorNormalized _aside) vectorMultiply (_reach * .588)))];
                    };
                } forEach [[1,_a,_dirA],[_count-1,_b,_dirB]];
                // No joint of the hose bends more than those 36 degrees: the points on either side of a joint
                // keep at least the distance that bend leaves between them. They are pushed apart, which the
                // pieces' lengths follow in the next pass, so a fold in a long slack hose opens into a round
                // turn (pulling the joint in toward its chord, below, cannot open a fold: it shortens it).
                private _least = 2 * _step * .9511;
                for "_i" from 1 to (_count-1) do {
                    private _lo = _points#(_i-1);
                    private _hi = _points#(_i+1);
                    private _d = _hi vectorDiff _lo;
                    private _r = vectorMagnitude _d;
                    if (_r < _least) then {
                        if (_r < .0001) then {_d = [.0001,0,0]; _r = .0001;};
                        private _held = [_i == 1,_i+1 == _count];
                        private _push = _d vectorMultiply ((_least - _r) / _r * ([.5,1] select (true in _held)));
                        if !(_held#0) then {_points set [_i-1,_lo vectorDiff _push];};
                        if !(_held#1) then {_points set [_i+1,_hi vectorAdd _push];};
                    };
                };
            };
            if (_pinnedTube && {!_oxygen}) then {
                // The first flexible link must leave the moulded leader outward, even when
                // the patient moves back toward the bottle. Preserve lateral flex.
                private _axis = vectorUpVisual _to;
                private _near = (_points#(_count-1)) vectorDiff _b;
                private _projection = _near vectorDotProduct _axis;
                if (_projection < .025) then {
                    _points set [_count-1,_b vectorAdd (_near vectorAdd (_axis vectorMultiply (.025-_projection)))];
                };
            };
            if (_pinnedTube && {_pass mod 2 == 0}) then {
                // Project over-bent joints toward their chord before surface contacts.
                for "_i" from 1 to (_count-1) do {
                    private _lo = _points#(_i-1);
                    private _hi = _points#(_i+1);
                    private _mid = _lo vectorAdd ((_hi vectorDiff _lo) vectorMultiply .5);
                    private _deflection = (_points#_i) vectorDiff _mid;
                    private _limit = .5 * (_lo vectorDistance _hi) * tan 18;
                    if (vectorMagnitude _deflection > _limit) then {
                        _points set [_i,_mid vectorAdd ((vectorNormalized _deflection) vectorMultiply _limit)];
                    };
                };
            };
        };
        for "_i" from 1 to (_count-1) do {
            private _p = _points#_i;
            private _old = _before#_i;
            OLD_q = OLD_q + 1; private _hit = lineIntersectsSurfaces [_old vectorAdd [0,0,0.006],_p vectorDiff [0,0,0.006],_from,_to,true,1,"GEOM","NONE"];
            if (_hit isNotEqualTo []) then {
                _p = ((_hit#0)#0) vectorAdd (((_hit#0)#1) vectorMultiply 0.005);
            };
            _p set [2,(_p#2) max (getTerrainHeightASL _p + 0.005)];
            _points set [_i,_p];
        };
    };
    };
    private _render = _points;
    if (_pinnedTube) then {
        // A quadratic blend across each joint has a common tangent on both sides.
        // All weights are positive, so the tube stays inside the contact polygon.
        _render = [];
        // (B431: an end piece at each fitting takes one link, the hose between them the rest.)
        private _drawn = (count _links) - ([0,2] select _stubbed);
        private _per = _drawn / (_count + ([0,1] select _stubbed));
        for "_j" from 0 to _drawn do {
            private _f = _j / _per - ([0,.5] select _stubbed);
            private _i = (round _f) max 0 min _count;
            private _p = _points#_i;
            private _t = _f-_i+.5;
            private _lo = _points#((_i-1) max 0);
            private _hi = _points#((_i+1) min _count);
            if (_stubbed) then {
                // (the line's piece before its first point and after its last lies along the fitting)
                if (_i == 0) then {_lo = _p vectorDiff (_dirA vectorMultiply (_length / _count));};
                if (_i == _count) then {_hi = _p vectorDiff (_dirB vectorMultiply (_length / _count));};
            };
            private _point = _p vectorAdd (((_lo vectorDiff _p) vectorMultiply (.5*(1-_t)^2)) vectorAdd ((_hi vectorDiff _p) vectorMultiply (.5*_t^2)));
            if (!_stubbed && {_i == 0 || {_i == _count}}) then {
                private _end = [_p vectorAdd ((_hi vectorDiff _p) vectorMultiply _f),_p vectorAdd ((_lo vectorDiff _p) vectorMultiply (_count-_f))] select (_i == _count);
                _point = _end;
            };
            _render pushBack _point;
        };
        if (_stubbed) then {_render = [_tipA] + _render + [_tipB];};
    };
    if (!isNull _luer) then {
        private _axis = vectorNormalized (_a vectorDiff (_render#1));
        if (vectorMagnitude _axis > 0.5) then {
            private _face = _axis vectorCrossProduct [1,0,0];
            if (vectorMagnitude _face < .1) then {_face = _axis vectorCrossProduct [0,1,0]};
            private _base = _a vectorDiff (_axis vectorMultiply .018);
            _luer setVectorDirAndUp [vectorNormalized _face,_axis];
            _luer setPosWorld _base;
            _render set [0,_base];
        };
    };
    private _shift = 0;
    {_shift = _shift max (_x vectorDistance (_before#_forEachIndex));} forEach _points;
    private _nominal = [.15,.05] select _pinnedTube;
    private _worst = 0;
    {
        private _i = _forEachIndex;
        private _p = _render#_i;
        private _delta = (_render#(_i+1)) vectorDiff _p;
        private _up = vectorNormalized _delta;
        private _right = _up vectorCrossProduct [0,1,0];
        if (vectorMagnitude _right < 0.01) then {_right = _up vectorCrossProduct [1,0,0];};
        private _stretch = vectorMagnitude _delta / _nominal;
        _worst = _worst max _stretch;
        _x setVectorDirAndUp [vectorNormalized (_right vectorCrossProduct _up),_up];
        // B417: never past twice its size (a settled line is within 0.75 to 1.5).
        _x setObjectScale ((_stretch max 0.01) min 2);
        _x setPosWorld _p;
    } forEach _links;
    // B417: seen from the third pass in a row with both ends in place, and only while no link would
    // have to stretch past the limit (a line the solver has not brought home yet is not drawn).
    _placed = (_placed + 1) min 3;
    _state set [21,_placed];
    private _show = _placed >= 3 && {_worst <= 2};
    if (_show isNotEqualTo _shown) then {
        {_x hideObject !_show;} forEach _links;
        if (!isNull _luer) then {_luer hideObject !_show;};
        _state set [22,_show];
    };
    _state set [8,[_quiet+1,0] select (_moving || {_shift>0.001})];
}; OLD_ms = OLD_ms + 1000 * (diag_tickTime - _T0); },[0.033,0] select _pinnedTube,[_rope,_from,_to,_links,_points,_prev,_segments,diag_tickTime,0,_a,_b,_length,_oxygen,_aOffset,_bOffset,_sectionSag,_pinnedTube,_tubeMesh,_tubeMesh,_outletWorld,_luer,0,false,_length,_lay,_ends]] call CBA_fnc_addPerFrameHandler;
