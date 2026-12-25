if (isNil "BWK_phase") then {BWK_phase = ""};
BWK_poseEvents = 0;
["ACME_poseMove", {BWK_poseEvents = BWK_poseEvents + 1}] call CBA_fnc_addEventHandler;
BWK_wait = {params ["_cond", "_max"]; private _t = time; waitUntil {sleep 0.05; (call _cond) || {time - _t > _max}}; call _cond};
BWK_case = {params ["_id", "_ok", "_txt"]; (format ["%1|%2|%3", ["FAIL", "PASS"] select _ok, _id, _txt]) call BWK_log};
BWK_to = {
    params ["_pos", "_dir"];
    _pos = +_pos; _pos set [2, getTerrainHeightASL _pos];
    player setPosASL _pos; player setDir _dir; player setVelocity [0, 0, 0];
};
BWK_n = 0;
BWK_srv = {
    params ["_code", ["_args", []]];
    BWK_n = BWK_n + 1;
    private _r = format ["BWK_r_%1_%2", profileName, BWK_n];
    BWK_do = [_code, _args, _r]; publicVariableServer "BWK_do";
    [compile format ["!isNil '%1'", _r], 10] call BWK_wait;
    missionNamespace getVariable [_r, objNull]
};
BWK_mk = {["params ['_c','_p','_d']; private _o = createVehicle [_c, _p, [], 0, 'CAN_COLLIDE']; _o setDir _d; _o setPosATL _p; _o", _this] call BWK_srv};
BWK_litter = {_this getVariable ["acme_sked_litter", objNull]};
BWK_axis = {
    private _hd = _this modelToWorldVisualWorld (_this selectionPosition "head");
    private _pv = _this modelToWorldVisualWorld (_this selectionPosition "pelvis");
    private _ax = _hd vectorDiff _pv; _ax set [2, 0];
    [vectorNormalized _ax, _hd, _pv]
};
BWK_atHead = {
    (_this call BWK_axis) params ["_ax", "_hd"];
    [_hd vectorAdd (_ax vectorMultiply 1.1), ((_ax select 0) atan2 (_ax select 1)) + 180] call BWK_to;
};
BWK_atSide = {
    (_this call BWK_axis) params ["_ax", "_hd", "_pv"];
    private _sd = [_ax select 1, -(_ax select 0), 0];
    [((_hd vectorAdd _pv) vectorMultiply 0.5) vectorAdd (_sd vectorMultiply 1.2), ((_sd select 0) atan2 (_sd select 1)) + 180] call BWK_to;
};
BWK_say = {BWK_phase = _this; publicVariable "BWK_phase"; ("phase|" + _this) call BWK_log};
// what this machine draws, ten times a second while a phase runs: where the medic stands in the litter's axes measured from the
// face, which way he faces, his hands to the face, his feet over the ground
BWK_seen = -1;
addMissionEventHandler ["EachFrame", {
    if (BWK_phase == "" || {diag_tickTime < BWK_seen}) exitWith {};
    BWK_seen = diag_tickTime + 0.1;
    (missionNamespace getVariable ["BWK_pair", []]) params [["_m", objNull], ["_p", objNull]];
    if (isNull _m || {isNull _p}) exitWith {};
    private _l = _p call BWK_litter;
    if (isNull _l) exitWith {};
    private _f = vectorDirVisual _l; _f set [2, 0]; _f = vectorNormalized _f;
    private _r = [_f select 1, -(_f select 0), 0];
    // (the middle of the mask: over the eyes and 7 cm toward the chin, as it is drawn, fn_bvmVisualTick.sqf)
    private _face = (_p modelToWorldVisualWorld (_p selectionPosition ["pilot", "Memory"])) vectorAdd [0, 0, 0.027] vectorAdd (_f vectorMultiply -0.07);
    private _at = getPosASLVisual _m;
    private _d = _at vectorDiff _face;
    private _turn = (((getDirVisual _m) - ((_f select 0) atan2 (_f select 1))) mod 360 + 540) mod 360 - 180;
    private _hands = ["lefthand", "righthand"] apply {_face distance (_m modelToWorldVisualWorld (_m selectionPosition [_x, "Memory"]))};
    private _g = lineIntersectsSurfaces [_at vectorAdd [0, 0, 0.6], _at vectorAdd [0, 0, -1.5], _m, _l, true, 1, "ROADWAY", "GEOM"];
    (format ["W|%1|%2|%3|%4|%5|%6|%7|%8|%9|%10|%11", BWK_phase, serverTime toFixed 3, diag_fps toFixed 0, (_d vectorDotProduct _r) toFixed 3, (_d vectorDotProduct _f) toFixed 3,
        _turn toFixed 1, (_hands select 0) toFixed 3, (_hands select 1) toFixed 3, toLowerANSI animationState _m, ((_at select 2) - (if (_g isEqualTo []) then {getTerrainHeightASL _at} else {((_g select 0) select 0) select 2})) toFixed 3,
        (_face select 2) toFixed 2]
        // the casualty's eyes and the medic in the litter's own axes, and on his machine: how far he is from where he was put
        + (call {
            private _eye = _l worldToModelVisual (ASLToAGL (_p modelToWorldVisualWorld (_p selectionPosition ["pilot", "Memory"])));
            private _own = _l worldToModelVisual (ASLToAGL _at);
            private _w = _m getVariable ["ACME_bvmWalk", createHashMap];
            private _off = (getPosASL _m) vectorDiff (_w getOrDefault ["spot", getPosASL _m]);
            format ["|%1|%2|%3|%4|%5|%6|%7|%8", (_eye select 0) toFixed 3, (_eye select 1) toFixed 3, (_own select 0) toFixed 3, (_own select 1) toFixed 3,
                (_off vectorDotProduct _r) toFixed 3, (_off vectorDotProduct _f) toFixed 3, ((_w getOrDefault ["rel", [0, 0]]) select 0) toFixed 3,
                (collisionDisabledWith _m) apply {if (_x isEqualType objNull) then {typeOf _x} else {_x}}]
        })) call BWK_log;
}];
// beside a litter's side handles: 0 its left, 1 its right
BWK_sideAt = {
    params ["_o", "_which"];
    private _hs = (getArray (configOf _o >> "acmeLitterHandles")) apply {_o selectionPosition [_x, "Memory"]};
    private _mid = ((_hs select _which) vectorAdd (_hs select (_which + 2))) vectorMultiply 0.5;
    private _out = [-1, 1] select ((_mid select 0) > 0);
    [_o modelToWorldVisualWorld [(_mid select 0) + 0.6 * _out, _mid select 1, 0], getDir _o] call BWK_to;
};
