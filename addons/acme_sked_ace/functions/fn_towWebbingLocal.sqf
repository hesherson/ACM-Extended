// One renderer per laid-out/occupied SKED, including existing litters at JIP.
params ["_body"];
if (!hasInterface || {_body getVariable ["acme_sked_towActive",false]}) exitWith {};
_body setVariable ["acme_sked_towActive",true];
private _root = getArray (configOf _body >> "acmeTowRoot");
private _home = getArray (configOf _body >> "acmeTowRest");
private _length = (getNumber (configOf _body >> "acmeDragStrap")) max (_root distance _home);
[{
    params ["_args","_pfh"];
    _args params ["_body","_root","_home","_pools","_state","_groundCache","_length"];
    if (isNull _body || {_body getVariable ["acme_hoistRigged",false]} || {_body getVariable ["acme_waistStowed",false]} || {isObjectHidden _body} || {positionCameraToWorld [0,0,0] distance _body > 75}) exitWith {
        if ((_pools select 2) isNotEqualTo []) then {
            {{deleteVehicle _x} forEach _x; _x resize 0;} forEach _pools;
            _state resize 0;
            _groundCache resize 0;
        };
        if (isNull _body) then {[_pfh] call CBA_fnc_removePerFrameHandler;};
    };
    private _carrier = attachedTo _body;
    private _medic = _body getVariable ["acme_drag_by",objNull];
    // (B449: a resting carrier, fn_dragLocal.sqf B434, is still his drag: the handle stays in his fist while he stands.
    // Counted as let go, it fell to the ground each time he stood still, from the moment he stood up with it on,
    // "i really need the tow handle to work", mavis 2026-12-15.)
    if (isNull _carrier || {!(_carrier getVariable ["acme_drag_carrier",false])}
        || {(_carrier getVariable ["acme_drag_unit", objNull]) != _medic} || {([] call acme_sked_fnc_dragStrapClass) == ""}) then {_medic = objNull;};
    private _held = !isNull _medic;
    private _drop = _body getVariable ["acme_sked_towDrop",[]];
    _state params [["_wasHeld",false],["_last",[]],["_axis",[1,0,0]],["_start",[]],["_since",0],
        ["_sign",0],["_tension",0],["_stamp",[]],["_next",0],["_flight",[]],["_landed",[]],["_startAxis",[]],["_lies",[]]];
    private _revision = _drop param [2,-1];
    private _pose = [getPosWorldVisual _body,vectorDirVisual _body,vectorUpVisual _body,_revision];
    // Stationary hardware still samples moving platforms at five Hz. That is one probe, under the handle: the strap itself
    // (34 more probes, 68 bones, 3 ms) is drawn again only when what it lies on moved, and every four to six seconds. Twelve
    // SKEDs lying still cost each client a fifth of its frame time (B451, load test).
    // With the bare terrain under the handle there is less to wait for: one probe a second, the strap again every half minute.
    // On an object (a deck, a truck bed, a crate) it stays as it was. In one frame only one strap is drawn for its age.
    if (!_held && {!_wasHeld} && {_flight isEqualTo []} && {_pose isEqualTo _stamp} && {time < _next || {
        if (_lies isEqualTo []) exitWith {false};
        if (time >= (_lies select 3) && {(missionNamespace getVariable ["acme_sked_towAgedFrame",-1]) != diag_frameNo}) exitWith {
            missionNamespace setVariable ["acme_sked_towAgedFrame",diag_frameNo];
            false
        };
        private _z = ([_lies select 0, _lies select 1, _body, objNull] call acme_sked_fnc_dragSupport) select 0;
        if (abs (_z - (_lies select 2)) > 0.002) exitWith {false};
        _state set [8, time + ([0.2,1] select (_lies select 4))];
        true
    }}) exitWith {};
    private _right = (vectorDirVisual _body) vectorCrossProduct (vectorUpVisual _body);
    private _roots = [-0.08,0.08] apply {_body modelToWorldVisualWorld (_root vectorAdd [_x,0,0])};
    private _rootASL = _body modelToWorldVisualWorld _root;
    private _deckZ = _rootASL select 2;
    private _floorAt = {
        params ["_pt","_slot"];
        private _entry = _groundCache param [_slot,[]];
        if (_entry isNotEqualTo [] && {time < (_entry select 2)} && {_pt distance2D (_entry select 0) < 0.025}
            && {abs (_deckZ-(_entry select 3)) < 0.02}) exitWith {_entry select 1};
        private _ceiling = _deckZ + 0.28 + 0.35*(_pt distance2D _rootASL);
        private _support = [_pt,_ceiling,_body,_medic] call acme_sked_fnc_dragSupport;
        _groundCache set [_slot,[+_pt,_support,time+0.16,_deckZ]];
        _support
    };
    private _at = _body modelToWorldVisualWorld (_drop param [0,_home]);
    private _floorUp = [0,0,1];
    private _contact = 0;
    if (_held) then {
        if (_wasHeld) then {_pose set [3,_stamp select 3];};
        ([_medic] call acme_sked_fnc_dragHand) params ["_fist","_across"];
        if (!_wasHeld) then {
            _flight = [];
            _landed = [];
            _start = if (_last isEqualTo []) then {[]} else {_last vectorDiff _fist};
            _startAxis = +_axis;
            _since = time;
            _sign = [1,-1] select ((_across vectorDotProduct _startAxis) < 0);
        };
        _axis = _across vectorMultiply _sign;
        _at = _fist;
        if (_start isNotEqualTo []) then {
            private _t = ((time-_since)/0.22) min 1;
            private _mix = _t*_t*(3-2*_t);
            _at = _fist vectorAdd (_start vectorMultiply (1-_mix));
            _axis = vectorNormalized ((_startAxis vectorMultiply (1-_mix)) vectorAdd (_axis vectorMultiply _mix));
            if (_t >= 1) then {_start = [];};
        };
        private _sample = _body getVariable ["acme_sked_towMotion",[]];
        private _velocity = velocity _medic;
        if (_wasHeld && {_start isEqualTo []} && {_sample isNotEqualTo []} && {_sample select 0 == _carrier}) then {
            private _dt = time-(_sample select 1);
            if (_dt > 0 && {_dt < 0.15}) then {
                private _observed = (_at vectorDiff _last) vectorMultiply (1/_dt);
                if (vectorMagnitude _observed < 5) then {
                    private _mix = 1-exp (-_dt*18);
                    _velocity = ((_sample select 2) vectorMultiply (1-_mix)) vectorAdd (_observed vectorMultiply _mix);
                };
            };
        };
        _body setVariable ["acme_sked_towMotion",[_carrier,time,_velocity]];
    } else {
        // Predict from this client's last visible pose until the server's
        // one release record arrives. JIP can resume an in-flight drop too.
        if (_wasHeld) then {
            _start = [];
            _since = serverTime;
            private _motion = _body getVariable ["acme_sked_towMotion",[]];
            private _speed = _motion param [2,[0,0,0]];
            private _support = {[_this select 0,35] call _floorAt};
            _flight = [_roots,_last,_axis,_speed,_length,_support] call acme_sked_fnc_towTrajectory;
            _flight = _flight apply {_body worldToModelVisual (ASLToAGL _x)};
            _landed = _flight select (count _flight-1);
        };
        if (_revision >= 0 && {_revision != (_stamp param [3,-1])}) then {
            _flight = _drop select 3;
            _since = _revision;
            _landed = _drop select 0;
        };
        if (_landed isNotEqualTo []) then {_at = _body modelToWorldVisualWorld _landed;};
        private _restAxis = _body vectorModelToWorldVisual (_drop param [1,[1,0,0]]);
        if (_restAxis vectorDotProduct _right < 0) then {_restAxis = _restAxis vectorMultiply -1;};
        if (_flight isNotEqualTo []) then {
            private _lastFrame = count _flight-1;
            private _frame = (((serverTime-_since) max 0)*30) min _lastFrame;
            private _i = floor _frame;
            private _a = _flight select _i;
            private _b = _flight select ((_i+1) min _lastFrame);
            _at = _body modelToWorldVisualWorld (_a vectorAdd ((_b vectorDiff _a) vectorMultiply (_frame-_i)));
            if (_frame >= _lastFrame) then {_flight = [];};
        };
        ([_at,34] call _floorAt) params ["_floor","_normal"];
        _floorUp = _normal;
        private _radius = 0.011 / ((_normal select 2) max 0.3);
        private _hanging = _deckZ - sqrt (0 max (_length^2 - (_at distance2D _rootASL)^2));
        private _stop = _floor + _radius;
        if (_rootASL distance [_at select 0,_at select 1,_stop] > _length+0.005) then {_stop = _stop max _hanging;};
        if (_flight isEqualTo []) then {_at set [2,_stop];};
        _contact = linearConversion [0,0.18,(_at select 2)-_floor-_radius,1,0,true];
        private _flat = vectorNormalized (_restAxis vectorDiff (_normal vectorMultiply (_normal vectorDotProduct _restAxis)));
        if (vectorMagnitude _flat < 0.5) then {_flat = _right;};
        private _mix = [1,((serverTime-_since)/0.35) max 0 min 1] select (_flight isNotEqualTo []);
        _axis = vectorNormalized ((_axis vectorMultiply (1-_mix)) vectorAdd (_flat vectorMultiply _mix));
    };
    _lies = [];
    if (!_held && {_flight isEqualTo []}) then {
        private _ceiling = _deckZ + 0.28 + 0.35*(_at distance2D _rootASL);
        private _under = [_at, _ceiling, _body, objNull] call acme_sked_fnc_dragSupport;
        private _ground = isNull (_under param [2, _body]);
        _lies = [+_at, _ceiling, _under select 0, time + ([4,30] select _ground) + random 2, _ground];
    };
    _tension = [_body,_at,_axis,_roots,[],_right,_pools,!_held,_tension,true,_floorUp,_contact,_floorAt,_groundCache] call acme_sked_fnc_dragDrawWebbing;
    _args set [4,[_held,_at,_axis,_start,_since,_sign,_tension,_pose,time+0.2,_flight,_landed,_startAxis,_lies]];
},0,[_body,_root,_home,[[],[],[],[]],[],[],_length]] call CBA_fnc_addPerFrameHandler;
