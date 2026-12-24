// TQA (2026-12-15): combined hidden QA of tonight's installed changes. Blocks in blk*.sqf, run in the order of
// blocks.sqf (a string such as "BADCEF"). Every line "TQA| ..."; the run ends with "VW| DONE".
disableUserInput true;
TQ_log = {diag_log text ("TQA| " + _this)};
TQ_f3 = {_this apply {_x toFixed 3}};
TQ_res = [];
TQ_check = {params ["_id", "_ok", "_info"]; TQ_res pushBack [_id, _ok]; (format ["%1 %2 %3", ["FAIL", "PASS"] select _ok, _id, _info]) call TQ_log;};

// screenshots: requested from a script, taken in the next EachFrame
T_shotReq = ""; T_shotRes = [];
addMissionEventHandler ["EachFrame", {
    if (T_shotReq == "") exitWith {};
    private _r = screenshot T_shotReq;
    T_shotRes pushBack [T_shotReq, _r];
    T_shotReq = "";
}];
T_shot = {
    T_shotReq = _this;
    private _t = diag_tickTime + 4;
    waitUntil {T_shotReq == "" || {diag_tickTime > _t}};
};
// per-frame sampler: TQ_sampCode is called every frame while TQ_sampOn, pushing into TQ_samples
TQ_sampOn = false; TQ_samples = []; TQ_sampCode = {};
addMissionEventHandler ["EachFrame", {
    if (!TQ_sampOn) exitWith {};
    private _r = call TQ_sampCode;
    if (!isNil "_r") then {TQ_samples pushBack _r};
}];

TQ_cam = objNull;
TQ_camOn = {
    if (isNull TQ_cam) then {TQ_cam = "camera" camCreate ((getPosATL player) vectorAdd [0, 0, 3]);};
    TQ_cam cameraEffect ["internal", "back"]; showCinemaBorder false; cameraEffectEnableHUD false;
};
TQ_aim = {
    params ["_eyeW", "_lookW", "_fov"];
    call TQ_camOn;
    TQ_cam camSetPos _eyeW; TQ_cam camSetTarget _lookW; TQ_cam camSetFov _fov; TQ_cam camCommit 0;
};
// [eye AGL, look AGL, fov, name]: aim, let it settle (real time), shoot
TQ_at = {
    params ["_eyeW", "_lookW", "_fov", "_name"];
    [_eyeW, _lookW, _fov] call TQ_aim;
    uiSleep 1.2; (_name + ".png") call T_shot; uiSleep 0.3;
    (format ["SHOT %1", _name]) call TQ_log;
};
TQ_camOff = {if (!isNull TQ_cam) then {TQ_cam cameraEffect ["terminate", "back"];};};
TQ_wait = {params ["_cond", "_max"]; private _t = time; waitUntil {sleep 0.1; (call _cond) || {time - _t > _max}}; call _cond};
TQ_place = {params ["_pos", "_dir"]; _pos = +_pos; _pos set [2, 0]; player setPosATL _pos; player setDir _dir; player setVelocity [0, 0, 0];};
// a body point of a man (ASL), from his FireGeometry
TQ_bp = {params ["_u", "_n"]; _u modelToWorldVisualWorld (_u selectionPosition [_n, "FireGeometry", "AveragePoint"])};
// distance from a point (ASL) to the bounding box of an object
TQ_obbDist = {
    params ["_o", "_pASL"];
    private _bb = boundingBoxReal _o;
    private _m = _o worldToModelVisual (ASLToAGL _pASL);
    private _c = [0, 1, 2] apply {((_m select _x) max ((_bb select 0) select _x)) min ((_bb select 1) select _x)};
    _m distance _c
};
// lowest bounding box corner of an object above the terrain
TQ_bottom = {
    params ["_o"];
    private _bb = boundingBoxReal _o; private _lo = _bb select 0; private _hi = _bb select 1;
    private _z = 1e9;
    {
        private _w = _o modelToWorldVisualWorld _x;
        _z = _z min ((_w select 2) - getTerrainHeightASL _w);
    } forEach [[_lo#0,_lo#1,_lo#2],[_hi#0,_lo#1,_lo#2],[_lo#0,_hi#1,_lo#2],[_hi#0,_hi#1,_lo#2],[_lo#0,_lo#1,_hi#2],[_hi#0,_lo#1,_hi#2],[_lo#0,_hi#1,_hi#2],[_hi#0,_hi#1,_hi#2]];
    _z
};
TQ_clear = {params ["_pos"]; count ((nearestObjects [_pos, [], 12]) select {!(_x isKindOf "Logic") && {_x != player}})};
// an ACE action tree walk with conditions evaluated: [tree, target, player, path, out]; out rows [path, disp, cond]
TQ_aceWalk = {
    params ["_nodes", "_t", "_u", "_path", "_out"];
    {
        _x params ["_d", ["_kids", []]];
        _d params ["_name", "_disp", "", "", "_cond", ["_ins", {}], ["_cp", []]];
        private _target = _t; private _player = _u; private _actionParams = _cp;
        private _c = "nil";
        if (_cond isEqualType {}) then {private _r = [_target, _player, _cp] call _cond; _c = if (isNil "_r") then {"nil"} else {str _r};};
        private _dn = if (_disp isEqualType "") then {_disp} else {str _disp};
        _out pushBack [_path + [_name], _dn, _c];
        if (_kids isEqualType [] && {count _kids > 0}) then {[_kids, _t, _u, _path + [_name], _out] call TQ_aceWalk};
        // dynamic children (insertChildren) of a node whose condition holds
        if (_c == "true" && {_ins isEqualType {}} && {!(_ins isEqualTo {})}) then {
            private _dyn = [_target, _player, _cp] call _ins;
            if (!isNil "_dyn" && {_dyn isEqualType []}) then {
                {
                    if (_x isEqualType [] && {count _x >= 1}) then {
                        private _a = _x select 0;
                        if (_a isEqualType [] && {count _a >= 5}) then {
                            [[[_a, _x param [1, []]]], _t, _u, _path + [_name], _out] call TQ_aceWalk;
                        };
                    };
                } forEach _dyn;
            };
        };
    } forEach _nodes;
};

[] spawn {
    waitUntil {time > 2 && {!isNull player} && {player getVariable ["ACME_testZoneKitApplied", false]}};
    sleep 2;
    private _blocks = call compile preprocessFileLineNumbers "blocks.sqf";
    (format ["start blocks=%1 player=%2 at %3 bp=%4 primary=%5 secondary=%6 deltabag=%7", _blocks, typeOf player, (getPosATL player) call TQ_f3, backpack player,
        primaryWeapon player, secondaryWeapon player, isClass (configFile >> "CfgPatches" >> "spdb_deltabag")]) call TQ_log;
    player allowDamage false;
    player setVariable ["ace_medical_medicClass", 2, true];
    TQ_home = getPosATL player; TQ_homeDir = getDir player;
    {
        private _b = _x;
        private _file = format ["blk%1.sqf", _b];
        (format ["BLOCK %1 begin", _b]) call TQ_log;
        private _t0 = time; private _rt = diag_tickTime;
        private _h = [] execVM _file;
        waitUntil {sleep 0.5; scriptDone _h || {diag_tickTime - _rt > 420}};
        if (!scriptDone _h) then {terminate _h; (format ["BLOCK %1 TIMEOUT (420 s real)", _b]) call TQ_log;};
        setAccTime 1;
        TQ_sampOn = false;
        if (!isNull TQ_cam) then {call TQ_camOff};
        (format ["BLOCK %1 end after %2 s game, %3 s real", _b, round (time - _t0), round (diag_tickTime - _rt)]) call TQ_log;
        sleep 1;
    } forEach (_blocks splitString "");
    (format ["SUMMARY %1", TQ_res]) call TQ_log;
    (format ["shots %1", T_shotRes]) call TQ_log;
    diag_log text "VW| DONE";
};
