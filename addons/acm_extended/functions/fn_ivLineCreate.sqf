/*
    Creates the physical IV-line rope between two rope-capable endpoint objects.

    The line is the ENGINE DEFAULT rope (plain ropeCreate), exactly as ACE fastroping deploys its ropes
    (ace_fastroping_fnc_deployRopes: ropeCreate [_dummy,[0,0,0],_hook,[0,0,0],0.5]). That rope is binarized
    into the engine, ALWAYS renders, and collides with terrain. no custom segment .p3d, nothing to
    binarize, no "p3d not found", no distorted geometry. Both endpoints must be rope-capable physics objects
    (ace_fastroping_helper), which is why the caller ropes helper-to-helper rather than to the soldier/bag.

    Set ACME_hang_ropeClass to a real binarized rope class (e.g. "ace_refuel_fuelHose") to use a thicker
    visible hose instead; "" (default) uses the thin engine default rope.

    Arguments:
    0: Start object  <OBJECT>   (rope-capable)
    1: Start attachment point: model-space offset or selection/memory-point name <ARRAY or STRING>
    2: End object    <OBJECT>   (rope-capable)
    3: End attachment point: model-space offset or selection/memory-point name <ARRAY or STRING>
    4: Rope length in meters; use -1 to calculate distance plus 0.12 m of slack <NUMBER>
    5: Segment count (engine default rope ignores this; kept for back-compat) <NUMBER>
    6: Optional rope class; empty string uses the engine-default fallback <STRING>
    7: Enable endpoint reattachment and stale-rope recovery (default true) <BOOL>

    Returns:
    Rope object, or objNull on failure.
*/
params [
    ["_fromObject", objNull, [objNull]],
    ["_fromPoint", [0, 0, 0], [[], ""]],
    ["_toObject", objNull, [objNull]],
    ["_toPoint", [0, 0, 0], [[], ""]],
    ["_length", -1, [0]],
    ["_segments", 32, [0]],
    ["_ropeClass", "", [""]],
    ["_recover", true, [true]]
];

if (isNull _fromObject || {isNull _toObject}) exitWith {
    objNull
};

private _resolveWorldPoint = {
    params ["_object", "_point"];
    if (_point isEqualType "") exitWith {
        _object modelToWorldVisualWorld (_object selectionPosition _point)
    };
    _object modelToWorldVisualWorld _point
};

if (_length < 0) then {
    private _fromWorld = [_fromObject, _fromPoint] call _resolveWorldPoint;
    private _toWorld = [_toObject, _toPoint] call _resolveWorldPoint;
    _length = 0.05 max ((_fromWorld distance _toWorld) + 0.12);
};

_fromObject enableRopeAttach true;
_toObject enableRopeAttach true;

private _rope = objNull;

if (_ropeClass isEqualTo "") then {
    // the engine default rope: the proven, model-free, terrain-colliding rope, in the ACE fastroping form.
    _rope = ropeCreate [_fromObject, _fromPoint, _toObject, _toPoint, _length];
} else {
    // a custom binarized rope class, in the 8-element form ending in the classname. the two slots before the classname
    // must be [], because a nil there collapses the array and ropecreate rejects it.
    _rope = ropeCreate [
        _fromObject,
        _fromPoint,
        _toObject,
        _toPoint,
        _length,
        [],
        [],
        _ropeClass,
        // B395: the segment count (9th argument, engine maximum 63); without it the engine made about 20 for a
        // 3 m line, which showed as straight pieces
        ((round _segments) max 2) min 63
    ];
};

// Walking the bag can pull the free end loose before the treatment's distance
// check fires. Reconnect only a detached end that the existing line can reach.
if (_recover && {!isNull _rope}) then {
    private _spec = [_fromObject, _fromPoint, _toObject, _toPoint, _length, _segments, _ropeClass];
    private _handler = [{
        params ["_args", "_handler"];
        _args params ["_rope", "_spec", "_resolve", "_staleSince"];
        _spec params ["_source", "_sourcePoint", "_bag", "_outlet"];
        if (isNull _rope || {isNull _source} || {isNull _bag}) exitWith {
            [_handler] call CBA_fnc_removePerFrameHandler;
        };
        private _a = [_source, _sourcePoint] call _resolve;
        private _b = [_bag, _outlet] call _resolve;
        if ((_a vectorDistance _b) > (ropeLength _rope + 0.02)) exitWith {_args set [3, -1];};
        if !(_source in ropesAttachedTo _bag) exitWith {
            [_bag, _outlet, [0,0,-1]] ropeAttachTo _rope;
            _args set [3, -1];
        };
        // PhysX can retain an old position even though the helpers are still
        // attached. Compare the actual ends in ASL and allow the solver to settle.
        private _ends = ropeEndPosition _rope;
        if (count _ends != 2 || {((AGLToASL (_ends select 0)) vectorDistance _a) < 0.10
            && {((AGLToASL (_ends select 1)) vectorDistance _b) < 0.10}}) exitWith {_args set [3,-1];};
        if (_staleSince < 0) exitWith {_args set [3,diag_tickTime];};
        if (diag_tickTime - _staleSince < 0.8) exitWith {};
        _args set [3,-1];
        private _binding = _rope getVariable ["ACME_ivLineBinding", []];
        if (_binding isEqualTo []) exitWith {};
        _binding params ["_holder", "_slot"];
        private _record = _holder isEqualType [];
        private _current = if (_record) then {_holder select _slot} else {_holder getVariable [_slot,objNull]};
        if (_current isNotEqualTo _rope) exitWith {};
        private _fresh = _spec call ACME_fnc_ivLineCreate;
        if (isNull _fresh) exitWith {};
        _fresh setVariable ["ACME_ivLineBinding", _binding];
        if (_record) then {_holder set [_slot,_fresh];} else {_holder setVariable [_slot,_fresh];};
        [_rope] call ACME_fnc_ivLineDestroy;
    }, 0.35, [_rope, _spec, _resolveWorldPoint, -1]] call CBA_fnc_addPerFrameHandler;
    _rope setVariable ["ACME_ivLineHandler", _handler];
};
_rope
