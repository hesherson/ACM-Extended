// Shared test helpers (actor side). CASE lines are the verdicts the analyser collects: CASE|id|PASS/FAIL/INFO|text
MPS_place = {
    params ["_pos", "_dir"];
    _pos = +_pos; _pos set [2, getTerrainHeightASL _pos];
    player setPosASL _pos; player setDir _dir; player setVelocity [0, 0, 0];
};
MPS_set = {
    params ["_name", "_objs"];
    MPS_objs = [player] + _objs; publicVariable "MPS_objs";
    MPS_phase = [_name, serverTime]; publicVariable "MPS_phase";
    ("phase|" + _name) call MPS_log;
};
MPS_wait = {params ["_cond", "_max"]; private _t = time; waitUntil {sleep 0.1; (call _cond) || {time - _t > _max}}; call _cond};
MPS_case = {
    params ["_id", "_ok", "_txt"];
    private _v = if (_ok isEqualType "") then {_ok} else {["FAIL", "PASS"] select _ok};
    (format ["CASE|%1|%2|%3", _id, _v, _txt]) call MPS_log;
};
MPS_lookN = 0;
MPS_lookAt = {
    params ["_obj", "_from", "_to", "_cap", ["_units", []]];
    MPS_lookN = MPS_lookN + 1;
    if (_units isEqualTo []) then {_units = [MPX_pat, MPX_pat2, MPX_pat3]};
    MPS_look = [MPS_lookN, _obj modelToWorldVisualWorld _from, _obj modelToWorldVisualWorld _to, _cap, _units];
    publicVariable "MPS_look";
    (format ["LOOK|%1|%2", MPS_lookN, _cap]) call MPS_log;
    sleep 3;
};
// the observer's camera (and its player, for the network bubble) near a thing
MPS_camNear = {
    params ["_obj", ["_off", [-4, -4, 2.2]]];
    MPS_camAt = [_obj modelToWorldVisualWorld _off, _obj]; publicVariable "MPS_camAt";
};
MPS_anim = {toLowerANSI animationState player};
MPS_axis = {
    params ["_p"];
    private _hd = _p modelToWorldVisualWorld (_p selectionPosition "head");
    private _pv = _p modelToWorldVisualWorld (_p selectionPosition "pelvis");
    private _ax = _hd vectorDiff _pv; _ax set [2, 0];
    [vectorNormalized _ax, _hd, _pv]
};
MPS_head = {
    params ["_p", ["_d", 1.1]];
    ([_p] call MPS_axis) params ["_ax", "_hd"];
    [_hd vectorAdd (_ax vectorMultiply _d), ((_ax select 0) atan2 (_ax select 1)) + 180] call MPS_place;
};
MPS_side = {
    params ["_p", ["_d", 1.2]];
    ([_p] call MPS_axis) params ["_ax", "_hd", "_pv"];
    private _sd = [_ax select 1, -(_ax select 0), 0];
    [((_hd vectorAdd _pv) vectorMultiply 0.5) vectorAdd (_sd vectorMultiply _d), ((_sd select 0) atan2 (_sd select 1)) + 180] call MPS_place;
};
// run code on the server; with a reply variable, wait for it and return it
MPS_srvN = 0;
MPS_srv = {
    params ["_code", ["_args", []], ["_wait", true]];
    MPS_srvN = MPS_srvN + 1;
    private _r = format ["MPS_r%1", MPS_srvN];
    missionNamespace setVariable [_r, nil];
    MPX_do = [_code, _args, _r]; publicVariable "MPX_do";
    if (!_wait) exitWith {nil};
    [compile format ["!isNil '%1'", _r], 10] call MPS_wait;
    missionNamespace getVariable [_r, objNull]
};
// a prop made on the server: [class, pos ATL, dir] -> object
MPS_mk = {
    params ["_cls", "_pos", "_dir"];
    ["params ['_c','_p','_d']; private _o = createVehicle [_c, _p, [], 0, 'CAN_COLLIDE']; _o setDir _d; _o setPosATL _p; _o", [_cls, _pos, _dir]] call MPS_srv
};
MPS_cmd = {MPH_cmd = _this; publicVariable "MPH_cmd"};
// walk with the game's walking animation, turn with setDir at a rate: ["walk", m] ["turn", deg, deg/s] ["hold", s]
MPS_walk = {
    params ["_base", "_segs", "_objs"];
    {
        _x params ["_kind", "_amount", ["_rate", 45]];
        [format ["%1-%2-%3", _base, _forEachIndex, _kind], _objs] call MPS_set;
        private _t = time; private _from = getPosASL player; private _hd = getDir player; private _next = 0;
        switch (_kind) do {
            case "walk": {
                waitUntil {
                    if (time > _next) then {player playActionNow "WalkF"; _next = time + 0.4};
                    sleep 0.02; ((getPosASL player) distance2D _from) >= _amount || {time - _t > 60}
                };
                player playActionNow "Stop";
            };
            case "turn": {
                private _sgn = [1, -1] select (_amount < 0); private _abs = abs _amount;
                waitUntil {
                    private _want = (_rate * (time - _t)) min _abs;
                    player setDir (_hd + _sgn * _want);
                    if (time > _next) then {player playActionNow "WalkF"; _next = time + 0.4};
                    sleep 0.02; _want >= _abs
                };
                player playActionNow "Stop";
            };
            case "hold": {sleep _amount};
            // back / left / right: the game's walk back and sidestep for _amount s; spin: turn on the spot (no walk)
            case "back";
            case "left";
            case "right": {
                private _act = ["WalkB", "WalkL", "WalkR"] select (["back", "left", "right"] find _kind);
                waitUntil {if (time > _next) then {player playActionNow _act; _next = time + 0.4}; sleep 0.02; time - _t > _amount};
                player playActionNow "Stop";
            };
            case "spin": {
                private _sgn = [1, -1] select (_amount < 0); private _abs = abs _amount;
                waitUntil {private _want = (_rate * (time - _t)) min _abs; player setDir (_hd + _sgn * _want); sleep 0.02; _want >= _abs};
            };
        };
    } forEach _segs;
};
// the ACE actions of a thing whose condition holds for this player: [[path, display name, model position]]
MPS_menu = {
    params ["_obj"];
    private _out = [];
    private _walk = {
        params ["_nodes", "_path"];
        {
            _x params ["_act", "_kids"];
            private _target = _obj; private _player = player; private _actionParams = _act select 6;
            private _ok = false;
            private _c = _act select 4;
            if (_c isEqualType {}) then {_ok = [_target, _player, _actionParams] call _c;} else {_ok = true};
            if (isNil "_ok") then {_ok = false};
            if (_ok isEqualType true && {_ok}) then {
                private _pos = _act select 7;
                private _mp = if (_pos isEqualType {}) then {
                    private _w = [_target, _player, _actionParams] call _pos;
                    if (isNil "_w" || {!(_w isEqualType [])}) then {[]} else {_w} /* (ACE takes it in the object's own axes) */
                } else {if (_pos isEqualType []) then {_pos} else {if (_pos isEqualType "") then {_obj selectionPosition _pos} else {[]}}};
                private _p = _path + "/" + (_act select 0);
                _out pushBack [_p, _act select 1, _mp apply {_x toFixed 2}];
                [_kids, _p] call _walk;
            };
        } forEach _nodes;
    };
    [ace_interact_menu_ActNamespace getOrDefault [typeOf _obj, []], ""] call _walk;
    _out
};
// ACE treatments this medic can do on the casualty, per body part (class names), as the medical menu decides
MPS_treatAll = call {
    private _all = ("true" configClasses (configFile >> "ace_medical_treatment_actions")) apply {configName _x};
    _all
};
MPS_treatable = {
    params ["_pat"];
    private _r = [];
    {
        private _bp = _x;
        {
            if ([player, _pat, _bp, _x] call ace_medical_treatment_fnc_canTreatCached) then {_r pushBack (_bp + ":" + _x)};
        } forEach MPS_treatAll;
    } forEach ["head", "body", "leftarm", "rightarm", "leftleg", "rightleg"];
    _r
};
MPS_errCount = 0;
