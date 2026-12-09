// Fit the short patient-side run once in the animated bone frame. The free span
// remains a PhysX rope. Only this initial fit queries the patient collision LOD.
params ["_patient", "_kind", "_frame", "_device"];
private _point = {
    _patient modelToWorldVisualWorld (_patient selectionPosition _this)
};
private _shoulder = "rightarm" call _point;
private _right = vectorNormalized (_shoulder vectorDiff ("leftarm" call _point));
private _up = vectorNormalized (("neck" call _point) vectorDiff ("pelvis" call _point));
private _front = vectorNormalized (_up vectorCrossProduct _right);
if (vectorMagnitude _front < 0.9) exitWith {[[0,0,0], []]};
private _center = getPosWorldVisual _frame;
private _side = [-1,1] select (((getPosWorldVisual _device vectorDiff _center) vectorDotProduct _right) >= 0);
private _width = 0.19;
private _depth = 0.125 + ([0,0.035] select (vest _patient != ""));
private _startAngle = 20;
switch (_kind) do {
    case "spo2": {
        private _finger = _patient selectionPosition ["righthandindex2",1];
        _center = if (_finger isEqualTo [0,0,0]) then {
            _center vectorAdd ((vectorNormalized (_center vectorDiff ("rightforearm" call _point))) vectorMultiply 0.085)
        } else {_patient modelToWorldVisualWorld _finger};
        _width = 0.014; _depth = 0.012; _startAngle = 0;
    };
    case "nibp": {
        _center = _shoulder vectorAdd ((("rightforearm" call _point) vectorDiff _shoulder) vectorMultiply 0.48);
        _width = 0.058; _depth = 0.058; _startAngle = 35;
    };
    case "capno": {
        // Pilot is the same face attachment used by the NRB and airway visuals.
        _center = _frame modelToWorldVisualWorld [0,0,-0.072];
        _width = 0.075; _depth = 0.046; _startAngle = 0;
    };
    case "pads": {_startAngle = -47;};
    case "temp": {_center = _shoulder vectorAdd ((("spine3" call _point) vectorDiff _shoulder) vectorMultiply 0.23); _width = 0.038; _depth = 0.042; _startAngle = 34;};
};
private _parts = [];
private _last = [];
private _local = [];
private _endAngle = _side * 87;
for "_i" from 0 to 6 do {
    private _a = linearConversion [0,6,_i,_startAngle,_endAngle];
    private _radial = (_front vectorMultiply (_depth * cos _a)) vectorAdd (_right vectorMultiply (_width * sin _a));
    private _normal = vectorNormalized _radial;
    private _site = _center vectorAdd _radial;
    private _probe = _site vectorAdd (_normal vectorMultiply 0.06);
    private _hits = lineIntersectsSurfaces [_probe,_center,_device,_frame,true,6,"FIRE","GEOM"];
    private _hit = _hits findIf {((_x select 2) isEqualTo _patient || {(_x select 3) isEqualTo _patient}) && {((_x select 0) distance _site) < 0.065}};
    if (_hit >= 0) then {
        _site = (_hits select _hit) select 0;
        _normal = (_hits select _hit) select 1;
    };
    _site = _site vectorAdd (_normal vectorMultiply 0.005);
    _local = _frame worldToModelVisual (ASLToAGL _site);
    if (_last isNotEqualTo []) then {
        private _delta = _local vectorDiff _last;
        private _length = vectorMagnitude _delta;
        if (_length > 0.001) then {
            private _along = vectorNormalized _delta;
            private _across = _along vectorCrossProduct [0,0,1];
            if (vectorMagnitude _across < 0.05) then {_across = _along vectorCrossProduct [1,0,0]};
            private _part = createSimpleObject ["acm_extended\models\iv_line_segment_dark.p3d",_site,true];
            _part attachTo [_frame,_last];
            _part setVectorDirAndUp [vectorNormalized _across,_along];
            _part setObjectScale ((_length + 0.001) / 0.036);
            _parts pushBack _part;
        };
    };
    _last = _local;
};
[_local,_parts]

