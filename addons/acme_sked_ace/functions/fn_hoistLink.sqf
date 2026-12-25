// The upstream rope retains its physics helper and ownership on the aircraft.
params ["_litter","_hook"];
if (!isServer) exitWith {};
private _previous = _litter getVariable ["acme_hoistHook",objNull];
private _pivot = _litter getVariable ["acme_hoistPivot",objNull];
private _pfh = _litter getVariable ["acme_hoistPFH",-1];
if (_pfh >= 0) then {[_pfh] call CBA_fnc_removePerFrameHandler};
_litter setVariable ["acme_hoistPFH",-1];
private _helper = _litter getVariable ["acme_hoistHelper",objNull];
if (!isNull _helper) then {
    ["acme_sked_hoistMass",[_helper,0],_helper] call CBA_fnc_targetEvent;
    _litter setVariable ["acme_hoistHelper",nil];
};
if (!isNull _previous && {(_previous getVariable ["vtx_attachedUnit",objNull]) isEqualTo _litter}) then {
    _previous setVariable ["vtx_attachedUnit",objNull,true];
};
_litter setVariable ["acme_hoistHook",_hook,true];
if (isNull _hook) exitWith {
    if (!isNull attachedTo _litter) then {detach _litter};
    [_litter,objNull] call acme_sked_fnc_hoistFrame;
    deleteVehicle _pivot;
    _litter setVariable ["acme_hoistPivot",nil];
    [_litter,"staged"] call acme_sked_fnc_hoistVisual;
};
_hook setVariable ["vtx_attachedUnit",_litter,true];
private _heli = _hook getVariable "vtx_uh60_hoist_heli";
_helper = (_heli getVariable ["vtx_uh60_hoist_vars",[]]) param [1,objNull];
_litter setVariable ["acme_hoistHelper",_helper];
private _cfg = configFile >> "ACME_HoistPaths";
private _apex = getArray (_cfg >> "loadedPin");
private _ground = getPosWorld _litter;
private _yaw = getDir _litter;
[_litter,"linked"] call acme_sked_fnc_hoistVisual;
private _roots = getArray (_cfg >> "bare");
private _legs = [];
{
    private _root = (_roots#_forEachIndex)#0;
    _legs pushBack [_root,_x,_root distance (_apex vectorAdd _x)];
} forEach getArray (_cfg >> "sockets");
private _handler = [{
    params ["_args","_id"];
    _args params ["_litter","_hook","_heli","_apex","_yaw","_ground","_swing"];
    if (isNull _litter) exitWith {[_id] call CBA_fnc_removePerFrameHandler};
    private _held = !isNull attachedTo _litter;
    private _winch = _heli getVariable ["vtx_uh60_hoist_vars",[]];
    if (isNull _hook || {!alive _heli} || {isNull (_winch param [0,objNull])} || {(_winch param [2,objNull]) != _hook}
        || {(_hook getVariable ["vtx_attachedUnit",objNull]) != _litter} || {crew _hook isNotEqualTo []}) exitWith {
        // Give the released ThingX back to PhysX at the hook's last velocity.
        private _speed = _swing param [2,velocity _litter];
        [_litter,objNull] call acme_sked_fnc_hoistLink;
        if (_held) then {_litter setVelocity _speed; _litter awake true};
    };
    // Turn the rescue swivel crosswise to the clip, around the cable axis.
    // The clip is integral to the sewn eyes and stays aligned with the bridle.
    if (_args#9 != owner _hook) then {
        ["acme_sked_seatHook",[_hook,_litter,_yaw],_hook] call CBA_fnc_targetEvent;
        _args set [9,owner _hook];
    };
    private _pin = _hook modelToWorldWorld (getArray (configFile >> "ACME_HoistPaths" >> "hookPoint"));
    // B445: taken up close to the hoist boom, it goes inside the aircraft before it can strike the fuselage, which
    // flung the aircraft (fn_hoistCabin.sqf). The boom is where Hatchet's own hoist takes a rescued man in
    // (vtx_uh60_hoist_fnc_canRecoverPerson); 2.3 m under it the SKED still hangs about a metre clear of the belly.
    if (_held && {(_pin distance (_heli modelToWorldWorld (missionNamespace getVariable ["acme_sked_hoistBoom",[1.405,2.03,0.45]])))
        < (missionNamespace getVariable ["acme_sked_hoistCabinReach",2.3])} && {[_litter,_hook,_heli] call acme_sked_fnc_hoistCabin}) exitWith {};
    private _dir = [sin _yaw,cos _yaw,0];
    private _base = (_pin vectorDiff (_dir vectorMultiply (_apex#1))) vectorDiff [0,0,_apex#2];
    // A hook pulled obliquely tensions the far sling first. Slide the board
    // toward the cable as that leg runs out, before the whole load lifts.
    if (!_held) then {
        private _at = _litter worldToModel (ASLToAGL _pin);
        private _stretch = 0;
        {
            _x params ["_root","_socket","_length"];
            private _end = _at vectorAdd _socket;
            _stretch = _stretch max ((_root distance _end)-_length);
        } forEach (_args#7);
        if (_stretch>.006) then {
            private _toward = _base vectorDiff getPosWorld _litter;
            _toward set [2,0];
            private _distance = vectorMagnitude _toward;
            if (_distance>.004) then {
                private _step = (_stretch*1.4) min _distance min .065;
                private _next = getPosWorld _litter vectorAdd (_toward vectorMultiply (_step/_distance));
                private _terrain = [_next,_next#2,_litter,_heli] call acme_sked_fnc_dragSupport;
                _next set [2,(_terrain#0)+.012];
                _litter setPosWorld _next;
                _args set [5,_next];
            };
        };
    };
    // Probe just beneath the board, including decks and platforms.
    // B451: every frame near the ground, ten times a second while it hangs more than 5 m clear of it.
    private _support = _args#11;
    private _high = _held && {(_base#2)-(_support#0) > 5};
    if (!_high || {time >= _args#12}) then {
        private _ceiling = (_base#2) max (_ground#2);
        // (from where it hung at the last look: a roof edge it came down past in between is still under it)
        if (_high) then {_ceiling = _ceiling max (_args#13)};
        _support = [_base,_ceiling,_litter,_heli] call acme_sked_fnc_dragSupport;
        _args set [11,_support];
        _args set [12,time+.1];
        _args set [13,_base#2];
    };
    private _floor = (_support#0)+.012;
    private _pivot = _litter getVariable ["acme_hoistPivot",objNull];
    private _bearing = attachedTo _hook;
    private _offset = getArray (configFile >> "ACME_HoistPaths" >> "hookPoint");
    if (isNull _bearing) then {_bearing = _hook} else {
        // Hatchet mounts the hook at -sling_point on the cable helper.
        _offset = (_bearing vectorWorldToModel (_hook vectorModelToWorld _offset)) vectorDiff (_hook selectionPosition "sling_point");
    };
    if (isNull _pivot) then {
        // Give Arma time to interpolate both siblings before showing the taut rig.
        _pivot = createSimpleObject ["acme_sked\sked_slings_bare.p3d",_pin];
        _pivot hideObjectGlobal true;
        _litter setVariable ["acme_hoistPivot",_pivot];
    };
    // Reattaching an airborne object restarts its render interpolation.
    // Cache the seated offset for the duration of the lift.
    if (attachedTo _pivot != _bearing || {!_held && {_offset distance (_args#10) > .001}}) then {
        _pivot attachTo [_bearing,_offset];
        _pivot setVectorDirAndUp [_bearing vectorWorldToModel _dir,_bearing vectorWorldToModel [0,0,1]];
        _args set [10,_offset];
    };
    private _lowest = _base#2;
    if (_held) then {
        // An inclined nose or corner can touch down before the centre.
        { _lowest = _lowest min ((_litter modelToWorldWorld _x)#2) } forEach
            [[-.26,-.78,0],[.26,-.78,0],[-.26,.78,0],[.26,.78,0]];
    };
    if (_lowest > _floor + ([.05,.005] select _held)) then {
        if (!_held) then {
            private _lean = getPosWorld _litter vectorDiff _base;
            _lean set [2,0];
            _lean = _lean vectorMultiply (1/(_apex#2-.14));
            if (vectorMagnitude _lean > .25) then {_lean = vectorNormalized _lean vectorMultiply .25};
            _pivot hideObjectGlobal false;
            _litter attachTo [_pivot,_apex vectorMultiply -1];
            _litter setVectorDirAndUp [[0,1,0],[0,0,1]];
            [_litter,_pivot] call acme_sked_fnc_hoistFrame;
            [_litter,"loaded"] call acme_sked_fnc_hoistVisual;
            _swing resize 0;
            _swing append [time,+_pin,velocity _bearing,_lean,[0,0,0],[0,0,0]];
        };
        private _helper = _litter getVariable ["acme_hoistHelper",objNull];
        if (_args#8 != owner _helper) then {
            private _mass = 4 + (60 max getMass (_litter getVariable ["acme_sked_patient",objNull]));
            ["acme_sked_hoistMass",[_helper,_mass],_helper] call CBA_fnc_targetEvent;
            _args set [8,owner _helper];
        };
        [_pivot,_pin,_dir,_apex#2,_swing] call acme_sked_fnc_hoistSwing;
    } else {
        if (_held) then {
            detach _litter;
            _pivot hideObjectGlobal true;
            private _helper = _litter getVariable ["acme_hoistHelper",objNull];
            ["acme_sked_hoistMass",[_helper,0],_helper] call CBA_fnc_targetEvent;
            _args set [8,-1];
            _base set [2,_floor];
            _litter setDir _yaw;
            _litter setVectorUp (_support#1);
            _litter setPosWorld _base;
            _args set [5,_base];
            [_litter,objNull] call acme_sked_fnc_hoistFrame;
            [_litter,"linked"] call acme_sked_fnc_hoistVisual;
        };
    };
},0,[_litter,_hook,_heli,_apex,_yaw,_ground,[],_legs,-1,-1,[0,0,0],[1e6],0,0]] call CBA_fnc_addPerFrameHandler;
_litter setVariable ["acme_hoistPFH",_handler];
