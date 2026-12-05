// Flexible runs follow the glove, then the hook, until the cable takes the load.
// Parked and airborne litters use a single static mesh on every client.
params ["_litter"];
private _cfg = configFile >> "ACME_HoistPaths";
private _sockets = getArray (_cfg >> "sockets");
private _pin = getArray (_cfg >> "hookPoint");
private _channels = [];
for "_i" from 0 to 16 do {
    _channels pushBack (["l","r"] apply {
        private _bone = _x + str _i;
        ["x","y","z"] apply {_bone+_x}
    });
};
[{
    params ["_args","_id"];
    _args params ["_litter","_sockets","_pin","_channels","_pool","_last", "_oldPos","_oldDir","_chains","_activeUntil","_lastStep"];
    private _hook = _litter getVariable ["acme_hoistHook",objNull];
    private _job = _litter getVariable ["acme_slingWork",[]];
    if (_job isNotEqualTo [] && {positionCameraToWorld [0,0,0] distance _litter < 100}) then {
        [_job#0,_litter,_job#1,_job#2] call acme_sked_fnc_hoistReach;
    };
    private _pose = _litter getVariable ["acme_hoistVisual",""];
    private _held = _pose == "held" && {!isNull (_job param [0,objNull])};
    if (isNull _litter || {!_held && {isNull _hook || {_pose != "linked"}}}
        || {positionCameraToWorld [0,0,0] distance _litter > 100}) exitWith {
        {deleteVehicle _x} forEach _pool;
        _pool resize 0;
        _chains resize 0;
        if (isNull _litter) then {[_id] call CBA_fnc_removePerFrameHandler};
    };
    if (_held) then {_args set [13,_job#0]};
    private _rescuer = _args#13;
    private _boots = [];
    if (!isNull _rescuer && {_rescuer distance2D _litter < 2}) then {
        private _forward = _litter vectorWorldToModelVisual (vectorDirVisual _rescuer);
        _forward set [2,0];
        _forward = vectorNormalized _forward;
        {
            private _ankle = _litter worldToModelVisual (_rescuer modelToWorldVisual (_rescuer selectionPosition [_x,"Memory"]));
            _boots pushBack [_ankle,_forward];
        } forEach ["leftfoot","rightfoot"];
    };
    // The clip lies in the longitudinal plane of the litter while staged.
    // As it enters the bowl, turn its plane across the actual hook swivel.
    private _hardware = if (_held) then {_job#1} else {_hook};
    private _crossHook = (vectorDirVisual _hardware) vectorCrossProduct (vectorUpVisual _hardware);
    private _sign = [1,-1] select (_crossHook vectorDotProduct vectorDirVisual _litter < 0);
    private _cross = _litter vectorWorldToModelVisual (_crossHook vectorMultiply _sign);
    private _hookUp = _litter vectorWorldToModelVisual (vectorUpVisual _hardware);
    private _forward = _cross;
    private _up = _hookUp;
    private _at = if (_held) then {
        private _palm = _litter worldToModelVisual (ASLToAGL (([_job#0] call acme_sked_fnc_dragHand)#0));
        private _roll = linearConversion [.032,.26,_palm#2,100,0,true];

        private _now = [time,serverTime] select isMultiplayer;
        private _age = _now-(_litter getVariable ["acme_slingGripTime",_now]);
        private _rest = getArray (configFile >> "ACME_HoistPaths" >> "restPin");
        private _turn = linearConversion [.91,1.48,_age,0,1,true];
        _turn = _turn*_turn*(3-2*_turn);
        _forward = vectorNormalized ([0,1,0] vectorAdd ((_cross vectorDiff [0,1,0]) vectorMultiply _turn));
        private _up0 = [sin _roll,0,cos _roll];
        _up = vectorNormalized (_up0 vectorAdd ((_hookUp vectorDiff _up0) vectorMultiply _turn));
        _up = vectorNormalized (_up vectorDiff (_forward vectorMultiply (_up vectorDotProduct _forward)));
        private _pinAtHand = (_palm vectorAdd (_forward vectorMultiply .034)) vectorAdd (_up vectorMultiply .055);
        private _grasp = linearConversion [0,.085,_age,0,1,true];
        private _point = _rest vectorAdd ((_pinAtHand vectorDiff _rest) vectorMultiply _grasp);
        private _gate = _litter worldToModelVisual ((_job#1) modelToWorldVisual _pin);
        // Final wrist rotation seats the bearing while the glove is still on the spine.
        private _seat = linearConversion [1.40,1.65,_age,0,1,true];
        private _capture = linearConversion [.10,.05,_point distance _gate,0,1,true];
        _point = _point vectorAdd ((_gate vectorDiff _point) vectorMultiply (_capture*_seat*_seat*(3-2*_seat)));
        _point
    } else {_litter worldToModelVisual (_hook modelToWorldVisual _pin)};
    private _contact = _litter modelToWorldVisualWorld _at;
    private _moved = _pool isEqualTo [] || {!_held && {attachedTo (_pool#0) != _hook}}
        || {_at distance _last >= .0015}
        || {getPosWorldVisual _litter distance _oldPos >= .0015} || {vectorDirVisual _litter distance _oldDir >= .001};
    if (!_moved && {diag_tickTime > _activeUntil}) exitWith {};
    if (_moved) then {_args set [9,diag_tickTime+1.5]};
    private _dt = (diag_tickTime-_lastStep) max .008 min .05;
    _args set [10,diag_tickTime];
    _args set [5,_at];
    _args set [6,getPosWorldVisual _litter];
    _args set [7,vectorDirVisual _litter];
    private _cfg = configFile >> "ACME_HoistPaths";
    private _loaded = getArray (_cfg >> "loadedPin");
    private _u = linearConversion [.015,_loaded#2,_at#2,0,1,true];
    if (_pool isEqualTo []) then {
        private _crown = createSimpleObject ["acme_sked\sked_sling_eyes.p3d",_contact,true];

        _pool pushBack _crown;
        for "_j" from 1 to 4 do {
            _pool pushBack createSimpleObject ["acme_sked_ace\anim\webbing\drag_span.p3d",_contact,true];
        };
    };
    private _crown = _pool#0;
    if (_held) then {
        _crown setVectorDirAndUp [_litter vectorModelToWorldVisual _forward,_litter vectorModelToWorldVisual _up];
        _crown setPosWorld _contact;
    } else {
        if (attachedTo _crown != _hook) then {
            _crown attachTo [_hook,_pin];
            _crown setVectorDirAndUp [[_sign,0,0],[0,0,1]];
        };
    };
    private _covered = _litter getVariable ["acme_hoistCovered",false];
    private _curves = (_args#11)#([0,1] select _covered);
    private _surface = (_args#12)#([0,1] select _covered);
    {
        private _span = _pool#(_forEachIndex+1);
        private _socket = _sockets#_forEachIndex;
        private _end = _litter worldToModelVisual (_crown modelToWorldVisual _socket);
        private _root = _x#0;
        if (_forEachIndex >= count _chains) then {_chains pushBack []};
        private _curve = [_x,_end,_u,_surface,_chains#_forEachIndex,_dt,_boots] call acme_sked_fnc_hoistSlack;
        _span setVectorDirAndUp [vectorDirVisual _litter,vectorUpVisual _litter];
        _span setPosWorld (_litter modelToWorldVisualWorld _root);
        private _prev = [];
        for "_i" from 0 to 16 do {
            private _p = (_curve#_i) vectorDiff _root;
            private _tangent = vectorNormalized ((_curve#((_i+1) min 16)) vectorDiff (_curve#((_i-1) max 0)));
            private _width = vectorNormalized ([0,1,0] vectorDiff (_tangent vectorMultiply (_tangent#1)));
            if (_prev isNotEqualTo [] && {_width vectorDotProduct _prev < 0}) then {_width = _width vectorMultiply -1};
            _prev = _width;
            {
                private _point = _p vectorAdd (_width vectorMultiply (_x*.0127));
                private _offset = _point vectorDiff [_x*.016,_i/16,0];
                private _names = (_channels#_i)#_forEachIndex;
                {_span animate [_names#_forEachIndex,2+_x,true]} forEach _offset;
            } forEach [-1,1];
        };
    } forEach _curves;
},.04,[_litter,_sockets,_pin,_channels,[],[0,0,0],[0,0,0],[0,0,0],[],0,0,
    ["bare","covered"] apply {getArray (_cfg >> _x)},["bareSurface","coveredSurface"] apply {getArray (_cfg >> _x)},objNull]] call CBA_fnc_addPerFrameHandler;
