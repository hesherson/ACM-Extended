// Local visible links for ropes whose cargo end Arma drops beneath an attached prop.
// Keep the native rope. Use its segment poses when available and pinned at both fittings,
// otherwise integrate the same paid-out length with gravity and two fixed endpoints.
// B438 (performance, "Option to turn off physics on tubing", 2026-12-12): players measured about 1,000 collision
// queries a second for each hose, with frame drops, desync and server crashes. The IV line and oxygen hose
// keep every link and the same solving, but:
//  - _rope is a local line record without a PhysX rope (ACME_fnc_ivLineCreate): nothing is simulated by the
//    engine or sent over the network. The engine rope is still used, and read, for the cord rigs' preview.
//  - a line sleeps once its ends have stopped for 1.5 s, and is not solved while all of it is off screen.
//    Past ACME_tubeFarDistance (60 m) from the camera it is hidden and laid again on the way back.
//  - object collision (lineIntersectsSurfaces) is checked for at most a few points a line each frame
//    (2, or 6 within 15 m of the camera), and for at most ACME_tubeQueryCap (24) points a frame over all
//    lines, round robin, each from where the point was last known to be clear. A point that came to rest
//    on something keeps clear of that surface between checks.
//  - setting ACME_perf_tubePhysics (-1 Off: IV lines and oxygen hoses not drawn at all, no work a frame):
//    2 Full (that), 1 Simple (terrain only, no object collision, 3 passes,
//    at most 30 solves a second), 0 Static (no simulation: the laid shape follows its two ends).
//  - all lines together get at most ACME_perf_tubeBudgetMs (1 ms) of script time a frame; a line over it waits
//    for a later frame, but never longer than 0.1 s.
//  ACME_perf_tubeQueries, ACME_perf_tubeSolves and ACME_perf_tubeMs count the queries, solves and script time
//  (milliseconds) on this machine, for measuring.
//  - (measured in game, _review\tube-perf-b438) setPosWorld on a local simple object costs time in proportion to how
//    many local simple objects exist: 120 links took 1.4 ms with 120 of them about and 19.5 ms with 1,800 (a few
//    hoses' links), so the links' own moving was most of a line's cost, and it grew with every line. The links are
//    now local objects of a link class (CfgVehicles_tubeLinks.hpp), attached to one hidden local parent per line and
//    moved by attachTo: the same 120 links take 0.17 ms with 1,800 others about. Same models, same number of links.
//  - B445: the 550 cord's sections are local line records too (fn_ivRigPreview.sqf, no engine rope). A fixed section
//    (_sectionSag) is its sag curve, checked ten times a second instead of thirty.
//  - the collision check skips hidden objects (the lines' invisible end helpers) and tube links (its own and other
//    lines'): measured in game, points of a hose lying on the ground were snapped onto the hose's own links, which
//    stretched links past the limit and hid whole hoses while the bag moved. Hoses rest on the ground, people and
//    gear, and pass through each other.
params ["_rope","_from","_to","_length","_oxygen",["_aOffset",[0,0,0]],["_bOffset",[0,0,0]],["_sectionSag",-1],["_tubeMesh",""],["_aAxis",[]],["_bAxis",[]],["_linkMesh",""]];
// B445: the 550 cord reaches 11.7 m, and the cord being walked out is made for up to 11.85 m (fn_ivRigPreview.sqf):
// up to 80 of its 15 cm links, so they are never scaled (and thickened) past their size. Other lines keep 40.
private _count = (ceil (_length / 0.15) max 3) min ([40,80] select (!_oxygen && {_tubeMesh == ""} && {_linkMesh == ""}));
// Uniformly scaled links also change diameter. Fixed spans already have sag
// samples at each hook, so fit the nearest number of nominal-length links.
if (_sectionSag >= 0 && {!_oxygen} && {_tubeMesh == ""}) then {
    _count = round (_length / 0.15) max 1 min 40;
};
private _mesh = ["acm_extended\models\acme_cord_link.p3d","acm_extended\models\acme_o2_link.p3d"] select _oxygen;
private _pinnedTube = _tubeMesh != "";
if (_pinnedTube) then {_mesh = _tubeMesh;};
// B441: another 15 cm link model for a line drawn as one link a point (the Megacode Kelly cable, ACME_fnc_megacodeCableLocal).
if (!_pinnedTube && {_linkMesh != ""}) then {_mesh = _linkMesh;};
// B431: an oxygen hose given a tube mesh is the IV tube's kind of line (three links a point, solved every frame,
// the same bend limit), without the IV set's luer lock. With the two fittings' axes (in the model axes of _from
// and _to) its first 5 cm at each fitting is one rigid link along the fitting, and the hose is solved between
// the ends of those two.
private _ends = [[],[_aAxis,_bAxis]] select (_oxygen && {_pinnedTube} && {_aAxis isNotEqualTo []} && {_bAxis isNotEqualTo []});
// B438: link models with a link class are made as local objects of that class, attached to the line's parent
// (moving one is cheap); any other model is a local simple object, as before (moved with setPosWorld).
if (isNil "ACME_tubeLinkClasses") then {
    ACME_tubeLinkClasses = createHashMapFromArray [
        ["acm_extended\models\acme_cord_link.p3d","ACME_TubeLink_Cord"],
        ["acm_extended\models\acme_o2_link.p3d","ACME_TubeLink_O2"],
        ["acm_extended\models\acme_cable_link.p3d","ACME_TubeLink_Cable"],
        ["acm_extended\models\acme_o2_tube_link.p3d","ACME_TubeLink_O2Tube"],
        ["acm_extended\models\acme_iv_link.p3d","ACME_TubeLink_IV"],
        ["acm_extended\models\acme_iv_link_blood.p3d","ACME_TubeLink_IV_Blood"],
        ["acm_extended\models\acme_iv_link_plasma.p3d","ACME_TubeLink_IV_Plasma"],
        ["acm_extended\models\acme_iv_link_propofol.p3d","ACME_TubeLink_IV_Propofol"],
        ["acm_extended\models\qtts_link.p3d","ACME_TubeLink_QTTS"],
        ["acm_extended\models\qtts_link_blood.p3d","ACME_TubeLink_QTTS_Blood"],
        ["acm_extended\models\qtts_link_plasma.p3d","ACME_TubeLink_QTTS_Plasma"],
        ["acm_extended\models\qtts_link_propofol.p3d","ACME_TubeLink_QTTS_Propofol"],
        ["acm_extended\models\iv_luer_lock.p3d","ACME_TubeLink_Luer"]
    ];
    ACME_tubeLinkMake = {
        params ["_mesh","_parent","_at"];
        private _class = ACME_tubeLinkClasses getOrDefault [toLower _mesh,""];
        private _link = objNull;
        if (_class != "" && {!isNull _parent}) then {
            _link = _class createVehicleLocal [0,0,0];
            _link enableSimulation false;
            _link hideObject true;
            _link attachTo [_parent,_at vectorDiff (getPosWorld _parent)];
        };
        if (isNull _link) then {
            _link = createSimpleObject [_mesh,_at,true];
            _link hideObject true;
        };
        _link
    };
};
private _parent = "ACME_TubeLink_Parent" createVehicleLocal [0,0,0];
if (!isNull _parent) then {
    _parent enableSimulation false;
    _parent hideObject true;
    _parent setPosWorld getPosWorld _from;
    _parent setVectorDirAndUp [[0,1,0],[0,0,1]];
};
_rope setVariable ["ACME_ivLinkParent",_parent];
private _links = [];
private _renderCount = _count * ([1,3] select _pinnedTube);
for "_i" from 1 to _renderCount do {
    // B417: made hidden. The handler shows the links once both ends are in place and the
    // line has been laid between them, so a link never bridges to an end that is not there yet.
    _links pushBack ([_mesh,_parent,getPosWorld _from] call ACME_tubeLinkMake);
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
    _luer = ["acm_extended\models\iv_luer_lock.p3d",_parent,getPosWorld _from] call ACME_tubeLinkMake;
    _rope setVariable ["ACME_ivLuer",_luer];
};
private _virtual = _rope getVariable ["ACME_lineVirtual",false];
private _segments = if (_virtual) then {[]} else {ropeSegments _rope};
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
[{
    params ["_state","_id"];
    _state params ["_rope","_from","_to","_links","_points","_prev","_segments","_last","_quiet","_lastA","_lastB","_oldLength","_oxygen","_aOffset","_bOffset","_sectionSag","_pinnedTube","_tubeMesh","_renderMesh","_outletWorld","_luer","_placed","_shown","_made","_lay","_ends","_virtual","_movedAt","_verified","_contacts","_cursor","_staticBase","_solvedAt","_lastMode","_settle","_laidAt"];
    if (isNull _rope || {isNull _from} || {isNull _to}) exitWith {
        {if (!isNull _x) then {deleteVehicle _x;};} forEach _links;
        deleteVehicle _luer;
        deleteVehicle (_state param [36,objNull]);
        [_id] call CBA_fnc_removePerFrameHandler;
    };
    // B438 "Off" (ACME_perf_tubePhysics -1): IV lines and oxygen hoses are not drawn and cost nothing a frame. A
    // line is laid again when the setting is switched back.
    // (B441: the Megacode Kelly cable, a line with its own link model, too)
    if ((_pinnedTube || {_state param [37,false]}) && {(missionNamespace getVariable ["ACME_perf_tubePhysics",2]) < 0}) exitWith {
        if (_shown || {_placed > 0}) then {
            {_x hideObject true;} forEach _links;
            if (!isNull _luer) then {_luer hideObject true;};
            _state set [21,0];
            _state set [22,false];
        };
    };
    private _a = _from modelToWorldVisualWorld _aOffset;
    private _b = call _outletWorld;
    private _length = if (_virtual) then {_rope getVariable ["ACME_lineLength",_made]} else {ropeLength _rope};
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
    // B438: far from the camera a line is not drawn at all; it is laid again when the camera comes back.
    private _eye = AGLToASL (positionCameraToWorld [0,0,0]);
    private _far = (_eye vectorDistance _a) min (_eye vectorDistance _b);
    if (_far > (missionNamespace getVariable ["ACME_tubeFarDistance",60])) exitWith {
        _state set [21,0];
        if (_shown) then {
            {_x hideObject true;} forEach _links;
            if (!isNull _luer) then {_luer hideObject true;};
            _state set [22,false];
        };
    };
    private _span = _a vectorDistance _b;
    // A litter carries the spare line at the bag. Draw the deployed span
    // plus a hand of slack. Leave the line record intact for reach and
    // tension, including when the casualty is taken off the frame.
    private _litterLine = _pinnedTube && {!_oxygen} && {_to getVariable ["ACME_litterLine",false]};
    // When both ends ride one frame, draw in hook coordinates. The engine
    // then moves the whole curve, including during turns and cabin transfers.
    private _mast = if (_litterLine) then {_to getVariable ["ACME_ivPoleHead",attachedTo _to]} else {objNull};
    private _frame = if (isNull _mast) then {objNull} else {(_mast getVariable ["acme_talon_mount",[]]) param [0,attachedTo _mast]};
    private _root = if (_litterLine) then {attachedTo _to} else {objNull};
    private _rider = if (isNull _frame) then {objNull} else {attachedTo _from};
    private _fixed = !isNull _root && {!isNull _frame} && {!isNull _rider}
        && {(_frame getVariable ["acme_sked_patient",objNull]) isEqualTo _rider}
        && {(_rider getVariable ["acme_sked_litter",objNull]) isEqualTo _frame};
    if (_fixed) then {
        // An animated anchor is one level deeper than the bag. The simulation
        // transforms are synchronous even at speed. Render transforms are not.
        _a = _from modelToWorldWorld _aOffset;
        _b = _to modelToWorldWorld (_to getVariable ["ACME_ivFlexibleOutlet",_bOffset]);
        _span = _a vectorDistance _b;
    };
    if (_litterLine) then {
        _length = _length min (_span + .12);
        if (abs (_length-_oldLength) > .10 || {abs (_length-.15*_count) > .21 && {_count > 3 || {_length > .66}}}) then {
            _placed = 0;
        };
    };
    private _cache = _state param [38,[]];
    if (!_fixed && {_cache isNotEqualTo []}) then {
        _state set [38,[]];
        _placed = 0;
        _quiet = 0;
        _luer attachTo [_state#36,[0,0,0]];
    };
    // Keep the last seated curve during the short patient reparenting
    // interval. Never stretch it across the map to a stale attachment.
    if (_fixed && {_span > 1.65 || {_span < .04}}) exitWith {};
    private _inPlace = _fixed || {_span <= 1.5 * (_length max _made max ([0.5,3] select _pinnedTube)) + 0.5
        && {(_a vectorDistance _lastA) <= 1.5} && {(_b vectorDistance _lastB) <= 1.5}};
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
        if (_litterLine) then {
            _made = _length; // use the paid-out length for this lay only
            // Link scale also controls tube diameter. Resize only on a
            // new lay, keeping the same three links per solver interval.
            while {count _links > 3*_want} do {deleteVehicle (_links deleteAt (count _links - 1))};
            while {count _links < 3*_want} do {
                _links pushBack ([_renderMesh,_state select 36,_a] call ACME_tubeLinkMake);
            };
            _count = _want;
        };
        if (_pinnedTube && {_want > 2 * _count}) then {
            for "_i" from 1 to ((_want - _count) * 3) do {
                _links pushBack ([_renderMesh,_state select 36,_a] call ACME_tubeLinkMake);
            };
            _count = _want;
        };
        [_a,_b,_length max _made,_count,_oxygen,_pinnedTube,_points,_prev,_dirA,_dirB] call _lay;
        _quiet = 0;
        // B438: a fresh line is clear where it was laid, rests on nothing yet, and starts again from its new shape.
        _verified = _points apply {+_x};
        _contacts = _points apply {[]};
        _state set [28,_verified]; _state set [29,_contacts]; _state set [30,0]; _state set [31,[]];
        _movedAt = diag_tickTime;
        _state set [27,_movedAt];
        _laidAt = _movedAt;
        _state set [35,_laidAt];
        _settle = 0;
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
            _links set [_forEachIndex,[_desired,_state select 36,_a] call ACME_tubeLinkMake];
        } forEach +_links;
        // Shown again at the end of this same pass, placed and scaled, when the line may be seen.
        _shown = false;
        _state set [22,false];
        _state set [18,_desired];
        _rope setVariable ["ACME_ivPinnedLinks",_links];
        _quiet = 0;
    };
    // The engine may publish rope segments a frame after ropeCreate.
    if (!_virtual && {_pinnedTube || {!_oxygen}} && {_segments isEqualTo []}) then {
        _segments = ropeSegments _rope;
        {_x hideObject true;} forEach _segments;
        _state set [6,_segments];
    };
    if (_fixed) exitWith {
        private _start = _root worldToModel (ASLToAGL _a);
        private _end = _root worldToModel (ASLToAGL _b);
        if (_shown && {count _cache == 3} && {_cache#0 == _root}
            && {_start vectorDistance (_cache#1) < .004} && {_end vectorDistance (_cache#2) < .002}) exitWith {};
        private _delta = _end vectorDiff _start;
        private _side = [-1,1] select ((_to getVariable ["ACME_ivPoleSlot",0]) == 0);
        private _heading = (_frame getVariable ["acme_sked_vehicleFrame",[]]) param [1,0];
        private _bow = [sin _heading,cos _heading,0] vectorMultiply ((.085 min (_span*.24)) * _side);
        _bow set [2,-.04];
        private _n = count _links;
        private _p = _start;
        {
            private _t = (_forEachIndex+1)/_n;
            private _q = (_start vectorAdd (_delta vectorMultiply _t)) vectorAdd (_bow vectorMultiply sin(180*_t));
            private _axis = vectorNormalized (_q vectorDiff _p);
            private _right = _axis vectorCrossProduct [0,1,0];
            if (vectorMagnitude _right < .01) then {_right = _axis vectorCrossProduct [1,0,0]};
            private _face = vectorNormalized (_right vectorCrossProduct _axis);
            if (_forEachIndex == 0 && {!isNull _luer}) then {
                _luer attachTo [_root,_start];
                _luer setVectorDirAndUp [_face,_axis vectorMultiply -1];
                _luer hideObject false;
            };
            _x attachTo [_root,_p];
            _x setVectorDirAndUp [_face,_axis];
            _x setObjectScale (((_q vectorDistance _p)/.05) min 2); // never thicker than twice its size, like below
            _x hideObject false;
            _p = _q;
        } forEach _links;
        _state set [9,_a]; _state set [10,_b]; _state set [11,_length];
        _state set [21,3]; _state set [22,true]; _state set [38,[_root,_start,_end]];
    };
    private _moving = _a vectorDistance _lastA > ([0.002,0.0002] select _pinnedTube) || {_b vectorDistance _lastB > ([0.002,0.0002] select _pinnedTube)} || {abs (_length-_oldLength)>0.003};
    private _now = diag_tickTime;
    if (_moving) then {_movedAt = _now; _state set [27,_now]; _settle = 0;};
    private _mode = missionNamespace getVariable ["ACME_perf_tubePhysics",2];
    if (_mode isNotEqualTo _lastMode) then {
        _state set [33,_mode]; _state set [31,[]]; _staticBase = [];
        _quiet = 0; _movedAt = _now; _state set [27,_now]; _settle = 0;
    };
    _state set [34,_settle];
    // B438: settled, or its ends have not moved for 1.5 s and it has been solved 60 times since: nothing to do.
    // (A slack line can keep creeping by a millimeter a frame under gravity against a surface, which used to keep it
    // solving, and querying, forever. The count keeps a line that was off screen from stopping in mid-air.)
    if (!_moving && {_quiet > 15 || {_placed >= 3 && {_settle >= 60} && {_now - _movedAt > 1.5}}}) exitWith {};
    // B438: all of it off screen: solved again once it is seen (its ends are compared with where they were solved).
    private _mid = _points select floor (_count / 2);
    if (_shown && {(worldToScreen ASLToAGL _a) isEqualTo []} && {(worldToScreen ASLToAGL _b) isEqualTo []}
        && {(worldToScreen ASLToAGL _mid) isEqualTo []}) exitWith {};
    // B438: Simple and Static are solved at most 30 times a second, Full beyond 15 m too.
    if (_placed >= 3 && {_mode < 2 || {_far > 15}} && {_now - _solvedAt < 0.033}) exitWith {};
    // B438: all lines together get at most ACME_perf_tubeBudgetMs of script time a frame. A line over it waits for
    // a later frame; one that has waited 0.1 s is solved anyway, so no line freezes.
    if ((missionNamespace getVariable ["ACME_tubeMsFrame",-1]) != diag_frameNo) then {
        ACME_tubeMsFrame = diag_frameNo;
        ACME_tubeMsUsed = 0;
    };
    if (_placed >= 3 && {ACME_tubeMsUsed >= (missionNamespace getVariable ["ACME_perf_tubeBudgetMs",1])} && {_now - _solvedAt < 0.1}) exitWith {};
    private _tick = diag_tickTime;
    _state set [32,_now];
    _state set [34,_settle + 1];
    private _dt = (_now - _last) min 0.045;
    _state set [7,_now];
    _state set [9,_a]; _state set [10,_b]; _state set [11,_length];
    private _ends = if (_virtual) then {[]} else {ropeEndPosition _rope};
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
    case (_mode == 0 && {_now - _laidAt > 1.5} && {_pinnedTube || {!_native}}): {
        // B438 "Static": no simulation. The line keeps the shape it came to rest in (it is solved as Simple for its
        // first 1.5 s, so it lies down rather than hanging in the air where it was laid) and follows its two ends,
        // each point moved by its share of the two ends' travel since then.
        if (_staticBase isEqualTo [] || {count (_staticBase#2) != count _points}) then {
            _staticBase = [+_a,+_b,_points apply {+_x}];
            _state set [31,_staticBase];
        };
        _staticBase params ["_baseA","_baseB","_shape"];
        private _dA = _a vectorDiff _baseA;
        private _dB = _b vectorDiff _baseB;
        for "_i" from 1 to (_count - 1) do {
            private _t = _i / _count;
            private _p = (_shape#_i) vectorAdd ((_dA vectorMultiply (1 - _t)) vectorAdd (_dB vectorMultiply _t));
            _points set [_i,_p];
            _prev set [_i,+_p];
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
        for "_pass" from 1 to ([3,6] select (_mode >= 2 && {_far <= 15})) do {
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
        // B438: object collision on a budget. Before, every point was checked every frame (39 queries a frame for a
        // 6 m hose). Now at most 2 points a line a frame (6 within 15 m of the camera), and at most ACME_tubeQueryCap
        // over all lines, taken round robin, each from where that point was last known to be clear, so a point not
        // checked this frame is still caught on its way through something. A point that hit a surface keeps clear
        // of that surface for 0.3 s or 6 cm without a query. Simple: terrain only.
        if (count _verified != count _points) then {
            _verified = _points apply {+_x}; _contacts = _points apply {[]};
            _state set [28,_verified]; _state set [29,_contacts]; _cursor = 0;
        };
        private _budget = 0;
        if (_mode >= 2) then {
            if ((missionNamespace getVariable ["ACME_tubeQueryFrame",-1]) != diag_frameNo) then {
                ACME_tubeQueryFrame = diag_frameNo;
                ACME_tubeQueryUsed = 0;
            };
            _budget = (([2,6] select (_far <= 15)) min ((missionNamespace getVariable ["ACME_tubeQueryCap",24]) - ACME_tubeQueryUsed)) max 0;
        };
        private _queries = 0;
        private _n = _count - 1;
        for "_k" from 0 to (_n - 1) do {
            private _i = 1 + ((_cursor + _k) mod _n);
            private _p = _points#_i;
            private _contact = _contacts#_i;
            if (_contact isNotEqualTo []) then {
                _contact params ["_at","_normal","_until"];
                if (_now > _until || {_p vectorDistance _at > 0.06}) then {
                    _contacts set [_i,[]];
                } else {
                    private _depth = (_p vectorDiff _at) vectorDotProduct _normal;
                    if (_depth < 0.005) then {_p = _p vectorAdd (_normal vectorMultiply (0.005 - _depth));};
                };
            };
            private _clear = _verified#_i;
            if (_queries < _budget && {_clear vectorDistance _p > 0.001}) then {
                _queries = _queries + 1;
                _state set [30,_i mod _n];
                // (hidden objects are skipped: the lines' invisible end helpers sit right at the fittings; so are the tube
                // links, this line's own and other lines': a point snapped onto a link of its own line ahead of it)
                // (swept from where the point was last known clear, unless that is over 10 cm away: a line that got no
                // checks for a while, behind others in the frame's cap, then swept from far back and snapped there)
                private _start = [_before#_i,_clear] select (_clear vectorDistance _p < 0.1);
                private _hit = (lineIntersectsSurfaces [_start vectorAdd [0,0,0.006],_p vectorDiff [0,0,0.006],_from,_to,true,3,"GEOM","NONE"])
                    select {isNull (_x#2) || {!isObjectHidden (_x#2) && {!((_x#2) isKindOf "ACME_TubeLink_Base")}}};
                if (_hit isNotEqualTo []) then {
                    private _surface = (_hit#0)#0;
                    private _normal = (_hit#0)#1;
                    _p = _surface vectorAdd (_normal vectorMultiply 0.005);
                    _contacts set [_i,[_surface,_normal,_now + 0.3]];
                };
                _p set [2,(_p#2) max (getTerrainHeightASL _p + 0.005)];
                _verified set [_i,+_p];
            } else {
                _p set [2,(_p#2) max (getTerrainHeightASL _p + 0.005)];
            };
            _points set [_i,_p];
        };
        if (_queries > 0) then {
            ACME_tubeQueryUsed = ACME_tubeQueryUsed + _queries;
            ACME_perf_tubeQueries = (missionNamespace getVariable ["ACME_perf_tubeQueries",0]) + _queries;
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
    // B438: attached links are placed relative to the line's parent (a fixed, unturned local object), which is brought
    // along when the line has gone more than 100 m from it.
    private _parent = _state param [36,objNull];
    private _origin = [0,0,0];
    if (!isNull _parent) then {
        _origin = getPosWorld _parent;
        if (_origin vectorDistance _a > 100) then {
            _parent setPosWorld _a;
            _parent setVectorDirAndUp [[0,1,0],[0,0,1]];
            _origin = getPosWorld _parent;
        };
    };
    if (!isNull _luer) then {
        private _axis = vectorNormalized (_a vectorDiff (_render#1));
        if (vectorMagnitude _axis > 0.5) then {
            private _face = _axis vectorCrossProduct [1,0,0];
            if (vectorMagnitude _face < .1) then {_face = _axis vectorCrossProduct [0,1,0]};
            private _base = _a vectorDiff (_axis vectorMultiply .018);
            if (isNull attachedTo _luer) then {_luer setPosWorld _base;} else {_luer attachTo [attachedTo _luer,_base vectorDiff _origin];};
            _luer setVectorDirAndUp [vectorNormalized _face,_axis];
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
        if (isNull attachedTo _x) then {_x setPosWorld _p;} else {_x attachTo [_parent,_p vectorDiff _origin];};
        _x setVectorDirAndUp [vectorNormalized (_right vectorCrossProduct _up),_up];
        // B417: never past twice its size (a settled line is within 0.75 to 1.5).
        _x setObjectScale ((_stretch max 0.01) min 2);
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
    ACME_perf_tubeSolves = (missionNamespace getVariable ["ACME_perf_tubeSolves",0]) + 1;
    private _spent = 1000 * (diag_tickTime - _tick);
    ACME_tubeMsUsed = ACME_tubeMsUsed + _spent;
    ACME_perf_tubeMs = (missionNamespace getVariable ["ACME_perf_tubeMs",0]) + _spent;
},[[0.033,0.1] select (_sectionSag >= 0),0] select _pinnedTube,[_rope,_from,_to,_links,_points,_prev,_segments,diag_tickTime,0,_a,_b,_length,_oxygen,_aOffset,_bOffset,_sectionSag,_pinnedTube,_tubeMesh,_tubeMesh,_outletWorld,_luer,0,false,_length,_lay,_ends,
    _virtual,diag_tickTime,_points apply {+_x},_points apply {[]},0,[],0,missionNamespace getVariable ["ACME_perf_tubePhysics",2],0,diag_tickTime,_parent,_linkMesh != ""]] call CBA_fnc_addPerFrameHandler;
