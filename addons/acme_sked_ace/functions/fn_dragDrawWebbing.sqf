// Draw into the caller's reusable local pool and return the filtered tension.
params ["_body","_hand","_axis","_roots","_wraps","_right","_pools","_detach","_tension",
    ["_sked",false],["_floorUp",[0,0,1]],["_contact",0],["_floorAt",{}],["_groundCache",[]]];
private _up = vectorUpVisual _body;
private _counts = [0,0,0,0];
private _take = {
    params ["_kind","_model","_origin"];
    private _pool = _pools select _kind;
    private _i = _counts select _kind;
    private _part = _pool param [_i,objNull];
    if (isNull _part) then {
        _part = createSimpleObject [_model,_origin,true];
        _pool set [_i,_part];
    };
    _counts set [_kind,_i+1];
    if (isObjectHidden _part) then {_part hideObject false;};
    _part
};
// Each span is one skinned surface. Neighbouring quads share both
// selvages, even through a fold. Only the real ends have caps.
private _draw = {
    params ["_points","_kind","_widthAxis",["_forward",[]],["_leg",0]];
    private _last = count _points-1;
    private _origin = _points select 0;
    if (_forward isEqualTo []) then {_forward = vectorNormalized ((_points select _last) vectorDiff _origin);};
    if (vectorMagnitude _forward < 0.5) exitWith {};
    private _normal = _widthAxis vectorCrossProduct _forward;
    if (vectorMagnitude _normal < 0.05) then {_normal = _up vectorCrossProduct _forward;};
    if (vectorMagnitude _normal < 0.05) then {_normal = _right vectorCrossProduct _forward;};
    _normal = vectorNormalized _normal;
    private _width = _forward vectorCrossProduct _normal;
    private _model = ["\acme_sked_ace\anim\webbing\drag_span.p3d","\acme_sked_ace\anim\webbing\drag_tail.p3d"] select _kind;
    if (_sked && {_kind == 1}) then {_model = "\acme_sked_ace\anim\webbing\sked_tow_tail.p3d"};
    // Centre the SKED tail bind bounds on the run so a camera near either
    // socket keeps the span even when the socket axis points into the ground.
    private _isTow = _sked && {_kind == 1};
    private _pivot = if (_isTow) then {((_points select _last) vectorDiff _origin) vectorMultiply 0.5} else {[0,0,0]};
    private _base = _origin vectorAdd _pivot;
    private _part = [_kind,_model,_base] call _take;
    _part setVectorDirAndUp [_forward,_normal];
    _part setPosWorld _base;
    private _names = localNamespace getVariable "acme_drag_spanChannels";
    if (isNil "_names") then {
        _names = [];
        for "_i" from 0 to 16 do {
            _names pushBack (["l","r"] apply {
                private _bone = _x + str _i;
                ["x","y","z"] apply {_bone + _x}
            });
        };
        localNamespace setVariable ["acme_drag_spanChannels",_names];
    };
    private _previousWidth = [];
    private _lastOffsets = _part getVariable ["acme_drag_spanOffsets",[]];
    for "_i" from 0 to 16 do {
        private _fraction = _i/16;
        private _u = _fraction*_last;
        private _k = floor _u min (_last-1);
        private _a = _points select _k;
        private _delta = (_points select (_k+1)) vectorDiff _a;
        private _centre = (_a vectorDiff _origin) vectorAdd (_delta vectorMultiply (_u-_k));
        private _tangent = vectorNormalized ((_points select ((_k+1) min _last)) vectorDiff (_points select ((_k-1) max 0)));
        if (_i == 16) then {_tangent = vectorNormalized _delta;};
        private _edge = _widthAxis vectorDiff (_tangent vectorMultiply (_widthAxis vectorDotProduct _tangent));
        if (vectorMagnitude _edge < 0.03) then {_edge = +_width;};
        _edge = vectorNormalized _edge;
        if (_sked && {_i < 12}) then {
            // Broad face on the floor, even when the handle and the tow run
            // are perpendicular. Blend back to the socket roll above contact.
            private _sample = _groundCache param [_leg*17+(_i max 1),[]];
            if (_sample isNotEqualTo []) then {
                (_sample select 1) params ["_height","_surfaceUp"];
                private _flat = vectorNormalized (_tangent vectorCrossProduct _surfaceUp);
                if (_flat vectorDotProduct _edge < 0) then {_flat = _flat vectorMultiply -1;};
                private _mix = linearConversion [0.003,0.065,(_origin select 2)+(_centre select 2)-_height,1,0,true];
                if (vectorMagnitude _flat > 0.5) then {_edge = vectorNormalized ((_flat vectorMultiply _mix) vectorAdd (_edge vectorMultiply (1-_mix)));};
            };
        };
        if (_sked && {_i < 3}) then {
            // Give the fold a transverse width even with a nearly vertical tangent.
            private _lipAxis = _right vectorDiff (_tangent vectorMultiply (_right vectorDotProduct _tangent));
            if (vectorMagnitude _lipAxis > 0.2) then {
                _edge = (vectorNormalized _lipAxis) vectorMultiply ([-1,1] select (_edge vectorDotProduct _lipAxis >= 0));
            };
        };
        if (_previousWidth isNotEqualTo [] && {_previousWidth vectorDotProduct _edge < 0}) then {_edge = _edge vectorMultiply -1;};
        if (_kind == 1 && {_i >= 12}) then {_edge = _widthAxis;};
        _previousWidth = _edge;
        {
            private _side = _x*.016;
            private _widthScale = if (!_sked && {_kind == 1} && {_i > 12}) then {[.98,.87,.66,.56] select (_i-13)} else {1};
            if (_sked && {_kind == 1} && {_i < 2}) then {
                _widthScale = [0.43,0.71] select _i;
            };
            private _point = _centre vectorAdd (_edge vectorMultiply (_side*_widthScale));
            if (_sked && {_i > 0} && {_i < 16}) then {
                // Keep both selvages above the local support plane, including
                // at a folded socket corner where the width points downhill.
                private _entry = (_groundCache select (_leg*17+_i));
                (_entry select 1) params ["_z","_n"];
                private _world = _origin vectorAdd _point;
                private _offsetXY = _world vectorDiff (_entry select 0);
                private _surfaceZ = _z - ((_offsetXY select 0)*(_n select 0)+(_offsetXY select 1)*(_n select 1))/((_n select 2) max 0.3);
                _point set [2,(_point select 2) max (_surfaceZ+0.003-(_origin select 2))];
            };
            private _channels = (_names select _i) select _forEachIndex;
            if (_isTow) then {_point = _point vectorDiff _pivot;};
            private _bind = if (_isTow) then {(_fraction-0.5)*1.9} else {_fraction};
            private _offset = [(_point vectorDotProduct _width)-_side,(_point vectorDotProduct _forward)-_bind,_point vectorDotProduct _normal];
            private _index = 2*_i + _forEachIndex;
            if (_index >= count _lastOffsets || {(_lastOffsets select _index) distance _offset > 0.00025}) then {
                {_part animate [_channels select _forEachIndex,2+_x,true];} forEach _offset;
                _lastOffsets set [_index,_offset];
            };
        } forEach [-1,1];
    };
    _part setVariable ["acme_drag_spanOffsets",_lastOffsets];
};
private _middle = ((_roots select 0) vectorAdd (_roots select 1)) vectorMultiply 0.5;
private _pull = vectorNormalized (_middle vectorDiff _hand);
private _across = _axis vectorCrossProduct _pull;
if (vectorMagnitude _across < 0.05) then {_across = _axis vectorCrossProduct _up;};
if (vectorMagnitude _across < 0.05) then {_across = _axis vectorCrossProduct (vectorDirVisual _body);};
_across = vectorNormalized _across;
private _outletDir = _across vectorCrossProduct _axis;
if (_sked) then {
    // Roll the sleeve flat as it meets the floor. The sockets rotate with it.
    private _flatUp = _floorUp vectorDiff (_axis vectorMultiply (_floorUp vectorDotProduct _axis));
    private _blend = (_outletDir vectorMultiply (1-_contact)) vectorAdd ((vectorNormalized _flatUp) vectorMultiply _contact);
    if (vectorMagnitude _blend > 0.01) then {
        _outletDir = vectorNormalized _blend;
        _across = _axis vectorCrossProduct _outletDir;
    };
};
private _gripModel = ["\acme_sked_ace\anim\drag_tow_handle.p3d","\acme_sked_ace\anim\sked_tow_tube.p3d"] select _sked;
private _grip = [2,_gripModel,_hand] call _take;
_grip setVectorDirAndUp [_axis,_outletDir];
_grip setPosWorld _hand;
if (_sked) then {
    _body setVariable ["acme_sked_towHandle",_grip];
    private _knots = [3,"\acme_sked_ace\anim\sked_tow_stoppers.p3d",_middle] call _take;
    // The stopper tails sit underneath the apron. Only the standing
    // legs of webbing emerge through the two outer brass eyelets.
    _knots setVectorDirAndUp [vectorDirVisual _body,_up vectorMultiply -1];
    _knots setPosWorld (_middle vectorDiff (_up vectorMultiply 0.007));
};
{[_x,0,vectorDirVisual _body] call _draw;} forEach _wraps;
private _reach = [0.95,getNumber (configOf _body >> "acmeDragStrapReach") max 0.5] select _sked;
private _load = linearConversion [0.52,1.0,(_middle distance2D _hand)/_reach,0,1,true];
if (_detach) then {_load=0;};
_tension = _tension + (_load-_tension)*(1-exp (-(diag_deltaTime min 0.10)*8));

private _relaxed = 1-_tension;
private _radius = 0.014 + 0.024*_relaxed;
{
    private _sign = [-1,1] select _forEachIndex;
    // Model sockets lie inside the ends of the folded nylon on the grip.
    private _socket = ["web_left","web_right"] select _forEachIndex;
    // Use the same frame as the grip placement, including during its drop.
    (_grip selectionPosition [_socket,"Memory"]) params ["_sx","_sy","_sz"];
    private _end = ((_hand vectorAdd (_across vectorMultiply _sx)) vectorAdd (_axis vectorMultiply _sy)) vectorAdd (_outletDir vectorMultiply _sz);
    // Leave the rubber on its axis before bending toward this shoulder.
    // The tight radius under load and the broader relaxed radius move
    // the same rings, so there is no joint at the outside of the corner.
    private _outward = _axis vectorMultiply _sign;
    private _lip = _end vectorAdd (_outward vectorMultiply 0.008);
    private _control = _lip vectorAdd (_outward vectorMultiply _radius);
    private _direction = vectorNormalized (_x vectorDiff _control);
    private _bendEnd = _control vectorAdd (_direction vectorMultiply (2*_radius));
    private _delta = _bendEnd vectorDiff _x;
    private _curve = [];
    private _leg = _forEachIndex;
    private _floor = ((_x select 2) min (_bendEnd select 2)) - 0.045;
    for "_k" from 0 to 12 do {
        private _t = _k/12;
        // Spend two of the existing stations on the short fold over the lip.
        if (_sked && {_k > 0}) then {
            _t = if (_k == 1) then {0.009} else {0.036 + 0.964*((_k-2)/10)};
        };
        private _bell = sin (180*_t);
        private _slack = _relaxed*(1-_t*_t);
        private _pt = _x vectorAdd (_delta vectorMultiply _t);
        // Each SKED leg runs directly from its own eye to its own grip end.
        if (!_sked) then {
            _pt = _pt vectorAdd (_right vectorMultiply (_sign*_bell*_slack*(0.105 + 0.060*sin (540*_t))));
        };
        _pt set [2, ((_pt select 2) - _bell*_slack*(0.26 + 0.055*sin (540*_t))) max ([_floor,-1e6] select _sked)];
        if (_sked && {_k > 0}) then {
            if (_k < 3) then {
                private _rise = [0,0.018,0.023] select _k;
                private _clearance = _rise - ((_pt vectorDiff _x) vectorDotProduct _up);
                _pt = _pt vectorAdd (_up vectorMultiply (_clearance max 0));
            };
            private _surface = [_pt,_leg*17+_k] call _floorAt;
            _pt set [2,(_pt select 2) max ((_surface select 0)+0.003)];
        };
        _curve pushBack _pt;
    };
    {
        private _u = _x;
        private _a = _lip vectorAdd ((_control vectorDiff _lip) vectorMultiply _u);
        private _b = _control vectorAdd ((_bendEnd vectorDiff _control) vectorMultiply _u);
        _curve pushBack (_a vectorAdd ((_b vectorDiff _a) vectorMultiply _u));
    } forEach [0.58,0.26];
    _curve append [_lip,_end];
    if (_sked) then {
        // The folded corners just outside the sockets follow the same surface.
        for "_k" from 13 to 15 do {
            private _pt = _curve select _k;
            private _surface = [_pt,_leg*17+_k] call _floorAt;
            _pt set [2,(_pt select 2) max ((_surface select 0)+0.004)];
        };
    };
    [_curve,1,_across vectorMultiply _sign,_outletDir vectorMultiply -1,_leg] call _draw;
} forEach _roots;
{
    private _used = _counts select _forEachIndex;
    // Arma defers deletion. Hide surplus links in this frame, then reuse
    // them if the strap extends again. Final cleanup owns the entire pool.
    for "_i" from _used to (count _x-1) do {
        private _part = _x select _i;
        if (!isObjectHidden _part) then {_part hideObject true;};
    };
} forEach _pools;
_tension
