// Render the four flexible runs only while the litter is grounded on a live hook.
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
    if (isNull _litter || {isNull _hook} || {(_litter getVariable ["acme_hoistVisual",""]) != "linked"}
        || {positionCameraToWorld [0,0,0] distance _litter > 100}) exitWith {
        {deleteVehicle _x} forEach _pool;
        _pool resize 0;
        _chains resize 0;
        if (isNull _litter) then {[_id] call CBA_fnc_removePerFrameHandler};
    };
    private _contact = _hook modelToWorldVisualWorld _pin;
    private _at = _litter worldToModelVisual (ASLToAGL _contact);
    private _moved = _pool isEqualTo [] || {_at distance _last >= .0015}
        || {getPosWorldVisual _litter distance _oldPos >= .0015} || {vectorDirVisual _litter distance _oldDir >= .001};
    if (!_moved && {diag_tickTime > _activeUntil}) exitWith {};
    if (_moved) then {_args set [9,diag_tickTime+1.5]};
    private _dt = (diag_tickTime-_lastStep) max .008 min .05;
    _args set [10,diag_tickTime];
    _args set [5,_at];
    _args set [6,getPosWorldVisual _litter];
    _args set [7,vectorDirVisual _litter];
    private _cfg = configFile >> "ACME_HoistPaths";
    private _rest = getArray (_cfg >> "restPin");
    private _loaded = getArray (_cfg >> "loadedPin");
    private _u = linearConversion [_rest#2,_loaded#2,_at#2,0,1,true];
    private _angle = 100*(1-_u);
    private _roll = [sin _angle,0,cos _angle];
    private _side = [cos _angle,0,-sin _angle];
    if (_pool isEqualTo []) then {
        private _crown = createSimpleObject ["acme_sked\sked_sling_eyes.p3d",_contact,true];
        _crown attachTo [_hook,_pin];
        _pool pushBack _crown;
        for "_j" from 1 to 4 do {
            _pool pushBack createSimpleObject ["acme_sked_ace\anim\webbing\drag_span.p3d",_contact,true];
        };
    };
    private _crown = _pool#0;
    _crown setVectorDirAndUp [_hook vectorWorldToModelVisual (vectorDirVisual _litter),
        _hook vectorWorldToModelVisual (_litter vectorModelToWorldVisual _roll)];
    private _covered = _litter getVariable ["acme_hoistCovered",false];
    private _curves = (_args#11)#([0,1] select _covered);
    private _surface = (_args#12)#([0,1] select _covered);
    {
        private _span = _pool#(_forEachIndex+1);
        private _socket = _sockets#_forEachIndex;
        private _end = ((_at vectorAdd (_side vectorMultiply (_socket#0))) vectorAdd [0,_socket#1,0]) vectorAdd (_roll vectorMultiply (_socket#2));
        private _root = _x#0;
        if (_forEachIndex >= count _chains) then {_chains pushBack []};
        private _curve = [_x,_end,_u,_surface,_chains#_forEachIndex,_dt] call acme_sked_fnc_hoistSlack;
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
    ["bare","covered"] apply {getArray (_cfg >> _x)},["bareSurface","coveredSurface"] apply {getArray (_cfg >> _x)}]] call CBA_fnc_addPerFrameHandler;
