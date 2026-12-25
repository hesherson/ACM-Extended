// Flexible runs follow the glove, then the hook, until the cable takes the load.
// Parked and airborne litters use a single static mesh on every client.
// B451: one drawing takes some 35,000 script commands, and a hovering hook never quite stops. So a player who cannot see
// the litter draws nothing, and from 12 m on it is drawn less often and with fewer passes of the solver, too little to
// see at that distance. Once both ends are at rest the run is solved in full for everybody.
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
    _args params ["_litter","_sockets","_pin","_channels","_pool","_drawn","_halt","_haltSince","_chains","_settle","_lastStep"];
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
    if (visibleMap) exitWith {};
    private _eye = AGLToASL positionCameraToWorld [0,0,0];
    private _toward = getPosWorldVisual _litter vectorDiff _eye;
    // (the slings reach 1.7 m from the litter's middle, and the widest view 76 degrees to the side)
    private _ahead = _toward vectorDotProduct ((AGLToASL positionCameraToWorld [0,0,1]) vectorDiff _eye);
    if (_ahead < .15*vectorMagnitude _toward-2.5) exitWith {};
    // Through a scope it is as near as it looks. (no answer: not zoomed)
    private _fov = getObjectFOV cameraOn;
    private _range = vectorMagnitude _toward*([1,(_fov/.75) min 1] select (_fov > 0));
    private _gap = diag_tickTime-_lastStep;
    if (_gap < linearConversion [12,60,_range,0,.25,true]) exitWith {};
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
        private _turn = linearConversion [.44,.91,_age,0,1,true];
        _turn = _turn*_turn*(3-2*_turn);
        _forward = vectorNormalized ([0,1,0] vectorAdd ((_cross vectorDiff [0,1,0]) vectorMultiply _turn));
        private _up0 = [sin _roll,0,cos _roll];
        _up = vectorNormalized (_up0 vectorAdd ((_hookUp vectorDiff _up0) vectorMultiply _turn));
        _up = vectorNormalized (_up vectorDiff (_forward vectorMultiply (_up vectorDotProduct _forward)));
        private _pinAtHand = (_palm vectorAdd (_forward vectorMultiply .034)) vectorAdd (_up vectorMultiply .055);
        private _grasp = linearConversion [0,.06,_age,0,1,true];
        private _point = _rest vectorAdd ((_pinAtHand vectorDiff _rest) vectorMultiply _grasp);
        private _gate = _litter worldToModelVisual ((_job#1) modelToWorldVisual _pin);
        // Final wrist rotation seats the bearing while the glove is still on the spine.
        [_point,_gate,_age] call acme_sked_fnc_seatCarabiner
    } else {_litter worldToModelVisual (_hook modelToWorldVisual _pin)};
    private _contact = _litter modelToWorldVisualWorld _at;
    // How far apart two states of the ends are: the clip, the litter, and what a turn moves at its corners.
    private _apart = {
        params ["_a","_b"];
        ((_a#0) distance (_b#0)) max ((_a#1) distance (_b#1)) max (1.5*((_a#2) distance (_b#2)))
    };
    private _ends = [_at,getPosWorldVisual _litter,vectorDirVisual _litter];
    if ([_ends,_halt] call _apart >= .0015) then {
        _haltSince = diag_tickTime;
        _args set [6,_ends];
        _args set [7,_haltSince];
    };
    private _still = diag_tickTime-_haltSince > .5;
    private _off = [_ends,_drawn] call _apart;
    // Settling goes on for 1.5 s after the last move that can be seen from here (a third of a pixel). At rest each step
    // counts for its own length: from afar, with few steps a second, the run was left hanging before it had come down.
    _settle = _settle-(_gap min ([.1,.04] select _still));
    if (_pool isEqualTo [] || {!_held && {attachedTo (_pool#0) != _hook}} || {_off >= (.0015 max (.0004*_range))}) then {_settle = 1.5};
    // At rest the last of the way is made up, and a run that was solved in short is solved in full.
    if (_still && {_args#14 || {_off >= .0015}}) then {
        _settle = 1.5;
        _args set [14,false];
    };
    _args set [9,_settle];
    if (_settle <= 0) exitWith {};
    private _passes = if (_still) then {8} else {round linearConversion [12,60,_range,8,4,true]};
    if (_passes < 8) then {_args set [14,true]};
    // (the length of a step shows in how far the run gives: from afar the same step as near by, however long the pause)
    private _dt = _gap max .008 min ([.05,.04] select (_range > 12));
    _args set [10,diag_tickTime];
    _args set [5,_ends];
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
        private _curve = [_x,_end,_u,_surface,_chains#_forEachIndex,_dt,_boots,_passes,_gap > .1] call acme_sked_fnc_hoistSlack;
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
},.04,[_litter,_sockets,_pin,_channels,[],[[0,0,0],[0,0,0],[0,0,0]],[[0,0,0],[0,0,0],[0,0,0]],0,[],0,0,
    ["bare","covered"] apply {getArray (_cfg >> _x)},["bareSurface","coveredSurface"] apply {getArray (_cfg >> _x)},objNull,false]] call CBA_fnc_addPerFrameHandler;
