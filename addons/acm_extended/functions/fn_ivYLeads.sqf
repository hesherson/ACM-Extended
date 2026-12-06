// Fit the inlet limbs between the actual bag spikes and the shared chamber.
// All tube coordinates below are visual-world positions in metres.
params ["_primary","_secondary","_firstPort","_secondPort","_props"];
private _links = {
    params ["_mesh","_count"];
    private _result = [];
    for "_i" from 1 to _count do {
        // B417: made hidden, shown by _fitCurve when both ends of their limb are in place
        private _link = createSimpleObject [_mesh,getPosWorld _primary,true];
        _link hideObject true;
        _result pushBack _link;
    };
    _props append _result;
    _result
};
private _legs = [];
{
    _x params ["_bag","_port"];
    private _spike = createSimpleObject ["acm_extended\models\qtts_spike.p3d",getPosWorld _bag,true];
    if ((_bag selectionPosition ["iv_port","Memory"]) isNotEqualTo [0,0,0]) then {
        _spike attachTo [_bag,[0,0,0],"iv_port"];
        _spike setVectorDirAndUp [[0,1,0],[.087156,0,.996195]];
    } else {
        _spike attachTo [_bag,_port];
    };
    private _clamp = createSimpleObject ["acm_extended\models\qtts_clamp.p3d",getPosWorld _bag,true];
    _props append [_spike,_clamp];
    // Two overlapping lengths run through the entire channel at its moulded diameter.
    {
        private _tube = createSimpleObject ["acm_extended\models\qtts_flex.p3d",getPosWorld _bag,true];
        _tube attachTo [_clamp,[0,0,_x]];
        _props pushBack _tube;
    } forEach [0,.017];
    private _mesh = "acm_extended\models\qtts_flex.p3d";
    _legs pushBack [_spike,_clamp,[_mesh,2] call _links,[_mesh,8] call _links];
} forEach [[_primary,_firstPort],[_secondary,_secondPort]];
private _coil = _primary getVariable ["ACME_ivStagedCoil",objNull];
private _returnLinks = if (isNull _coil) then {[]} else {
    ["acm_extended\models\qtts_link.p3d",16] call _links
};
private _orient = {
    params ["_object","_axis"];
    private _face = _front vectorDiff (_axis vectorMultiply (_front vectorDotProduct _axis));
    _object setVectorDirAndUp [vectorNormalized _face,_axis];
};
private _fitCurve = {
    params ["_segments","_a","_b","_c","_d","_nominal"];
    // B417: a link is scaled whole, thickness included. A limb whose ends are further apart than three
    // times its links' own length has an end that is not in its place yet (a spike or the chamber's
    // socket in the frame it is made): it is not drawn, and no link goes past three times its size.
    private _fits = (_a vectorDistance _d) <= 3 * _nominal * (count _segments);
    private _prev = _a;
    {
        private _t = (_forEachIndex+1)/count _segments;
        private _u = 1-_t;
        private _p = (_a vectorMultiply (_u^3)) vectorAdd (_b vectorMultiply (3*_u^2*_t))
            vectorAdd (_c vectorMultiply (3*_u*_t^2)) vectorAdd (_d vectorMultiply (_t^3));
        private _delta = _p vectorDiff _prev;
        [_x,vectorNormalized _delta] call _orient;
        _x setObjectScale ((vectorMagnitude _delta / _nominal) max 0.01 min 3);
        _x setPosWorld _prev;
        _x hideObject !_fits;
        _prev = _p;
    } forEach _segments;
};
private _pose = {
    params ["_state","_pfh"];
    _state params ["_primary","_legs","_coil","_returnLinks","_orient","_fitCurve","_lastPose","_lastMount","_oldTail"];
    if (isNull _primary || {isNull ((_legs#0)#0)} || {isNull ((_legs#1)#0)}) exitWith {
        if (_pfh >= 0) then {[_pfh] call CBA_fnc_removePerFrameHandler};
    };
    // Deleted simple objects survive until the end of the frame. A retired
    // branch must never reposition the replacement single-bag assembly.
    private _mate = _primary getVariable ["ACME_ivSecondaryBag",objNull];
    if (isNull _mate || {_mate isNotEqualTo attachedTo ((_legs#1)#0)}) exitWith {};
    private _tail = _primary getVariable ["ACME_ivInlineTail",objNull];
    if (isNull _tail) exitWith {};
    private _ends = _legs apply {(_x#0) modelToWorldVisualWorld [0,0,.021]};
    private _mid = ((_ends#0) vectorAdd (_ends#1)) vectorMultiply .5;
    _mid set [2,(((_ends#0)#2) min ((_ends#1)#2))-.20];
    private _mount = (_primary worldToModelVisual (ASLToAGL _mid)) vectorDiff [.050,0,.182];
    // B417: the chamber hangs a hand's width under the two spikes. A mount further than a metre from the
    // bag means a spike is not on its bag yet (the frame it was made in): wait for it instead of sending
    // the chamber, and the patient's tube that starts at it, off to where that spike was made.
    if (vectorMagnitude _mount > 1) exitWith {};
    if (_tail != _oldTail || {_mount vectorDistance _lastMount > .001}) then {
        _tail attachTo [_primary,_mount];
        _tail setVectorDirAndUp [[0,1,0],[0,0,1]];
        _primary setVariable ["ACME_ivChamberSeat",_mount vectorAdd [.05,0,.20]];
        _primary setVariable ["ACME_ivFlexibleOutlet",_mount vectorAdd (_tail getVariable "ACME_ivTailOutlet")];
        _state set [7,_mount];
        _state set [8,_tail];
    };
    private _front = vectorDirVisual _tail;
    private _down = vectorUpVisual _tail;
    private _left = _tail modelToWorldVisualWorld [.044,0,.182];
    private _right = _tail modelToWorldVisualWorld [.056,0,.182];
    private _poseKey = _ends+[_left,_right,_front,_down];
    if (_poseKey isEqualTo _lastPose) exitWith {};
    _state set [6,_poseKey];
    private _ordered = ((_ends#0) vectorDiff (_ends#1)) vectorDotProduct (_left vectorDiff _right) >= 0;
    private _sockets = [[_right,_left],[_left,_right]] select _ordered;
    {
        _x params ["_spike","_clamp","_above","_below"];
        private _a = _ends#_forEachIndex;
        private _d = _sockets#_forEachIndex;
        private _axis = vectorNormalized (_d vectorDiff _a);
        private _clampIn = (_a vectorAdd ((vectorUpVisual _spike) vectorMultiply .012)) vectorAdd (_axis vectorMultiply .032);
        private _clampOut = _clampIn vectorAdd (_axis vectorMultiply .042);
        [_clamp,_axis] call _orient;
        _clamp setPosWorld _clampIn;
        [_above,_a,_a vectorAdd ((vectorUpVisual _spike) vectorMultiply .014),
            _clampIn vectorDiff (_axis vectorMultiply .014),_clampIn,.025] call _fitCurve;
        private _toCentre = ((_left vectorAdd _right) vectorMultiply .5) vectorDiff _d;
        private _barb = vectorNormalized (_toCentre vectorAdd (_down vectorMultiply .014));
        [_below,_clampOut,_clampOut vectorAdd (_axis vectorMultiply .045),
            _d vectorDiff (_barb vectorMultiply .032),_d,.025] call _fitCurve;
    } forEach _legs;
    if (!isNull _coil) then {
        private _out = _tail modelToWorldVisualWorld (_tail getVariable "ACME_ivTailOutlet");
        private _shoulder = _coil modelToWorldVisualWorld (_coil selectionPosition ["return_in","Memory"]);
        // A stowed set loops back up to the bundle resting in the primary carabiner.
        private _side = vectorNormalized ((_front vectorCrossProduct _down));
        [_returnLinks,_out,(_out vectorAdd (_down vectorMultiply .10)) vectorAdd (_side vectorMultiply .09),
            ((_shoulder vectorAdd (_down vectorMultiply .19)) vectorAdd (_side vectorMultiply .025)) vectorAdd (_front vectorMultiply .035),_shoulder,.05] call _fitCurve;
    };
};
private _state = [_primary,_legs,_coil,_returnLinks,_orient,_fitCurve,[],[0,0,0],objNull];
[_state,-1] call _pose;
[_pose,0,_state] call CBA_fnc_addPerFrameHandler;

