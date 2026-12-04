// Follow the operator at walking pace. The axle bears the load while the
// handles are raised. On release, lower the parking feet around that axle.
// Every frame, and no faster than 4.5 m/s (B417: it moved in 25 steps a second, which showed as a judder).
params ["_cart","_actor"];
[{
    params ["_state","_id"];
    _state params ["_cart","_actor","_phase","_last"];
    private _dt = ((diag_tickTime - _last) max 0) min 0.1;
    _state set [3,diag_tickTime];
    private _stop = (_cart getVariable ["acme_cartParking",false]) || {isNull _cart} || {isNull _actor} || {!alive _actor}
        || {_actor getVariable ["ACE_isUnconscious",false]} || {!isNull objectParent _actor}
        || {_cart getVariable ["acme_cartOperator",objNull] != _actor}
        || {_actor distance2D _cart > 2.8};
    private _old = getPosWorld _cart;
    private _front = vectorDir _cart;
    private _pos = +_old;
    if (!_stop) then {
        _front = vectorDir _actor;
        _front set [2,0]; _front = vectorNormalized _front;
        private _ahead = (getPosASL _actor) vectorAdd (_front vectorMultiply 1.12);
        private _delta = _ahead vectorDiff _old; _delta set [2,0];
        private _step = (vectorMagnitude _delta) min (4.5 * _dt);
        _pos = _old vectorAdd ((vectorNormalized _delta) vectorMultiply _step);
        private _side = _front vectorCrossProduct [0,0,1];
        private _litter = _cart getVariable ["acme_cartLitter",objNull];
        private _reverse = (_delta vectorDotProduct _front) < -.005;
        private _reach = if (isNull _litter) then {[.65,-.78] select _reverse} else {[1.13,-1.13] select _reverse};
        private _blocked = [-.30,.30] findIf {
            private _from = _old vectorAdd (_side vectorMultiply _x) vectorAdd [0,0,.7];
            private _to = _pos vectorAdd (_side vectorMultiply _x) vectorAdd (_front vectorMultiply _reach) vectorAdd [0,0,.7];
            (lineIntersectsSurfaces [_from,_to,_cart,_actor,true,-1,"GEOM","NONE"]) findIf {
                private _hit = _x#2;
                !isNull _hit && {attachedTo _hit != _cart} && {_hit != _litter} && {isNull _litter || {attachedTo _hit != _litter}}
            } >= 0
        };
        if (_blocked >= 0) then {_stop=true; _pos=+_old};
        _phase = _phase + (((_pos vectorDiff _old) vectorDotProduct _front) / 1.596);
    };
    if (!isNull _cart) then {
        ([_pos,(_old#2)+.18,_cart,_actor] call acme_sked_fnc_dragSupport) params ["_height","_up"];
        private _side = vectorNormalized (_front vectorCrossProduct _up);
        _front = vectorNormalized (_up vectorCrossProduct _side);
        if (!_stop) then {
            _front = vectorNormalized (_front vectorDiff (_up vectorMultiply .09));
            _up = _side vectorCrossProduct _front;
            _height = _height+.036;
        };
        _pos set [2,_height]; _cart setVectorDirAndUp [_front,_up]; _cart setPosWorld _pos;
        _cart animateSource ["travel",(_phase mod 1 + 1) mod 1,true];
        _state set [2,_phase];
    };
    if (_stop) then {
        if (!isNull _cart) then {
            _cart animateSource ["released",0];
            _cart setVariable ["acme_cartParking",nil];
            _cart setVariable ["acme_cartOperator",nil,true];
        };
        if (!isNull _actor) then {
            _actor setVariable ["acme_cartInHand",nil,true];
            [_actor,"forceWalk","acme_wheel_carrier",false] call ace_common_fnc_statusEffect_set;
        };
        [_id] call CBA_fnc_removePerFrameHandler;
    };
},0,[_cart,_actor,_cart animationSourcePhase "travel",diag_tickTime]] call CBA_fnc_addPerFrameHandler;
