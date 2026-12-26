// B438 tubing performance, dedicated server + 1 hidden client. The client draws 4 BVM oxygen hoses (bobbing) and
// 4 IV lines, first with the B437 functions (OLD_, compiled from the old_*.sqf files beside this one), then with the build's.
// The server logs once a second its frame rate and the ropes, rope segments and objects it knows of.
T_log = {diag_log text ("TPM| " + _this)};
if (isNil "T_phase") then {T_phase = "start";};
if (isServer) then {
    [] spawn {
        while {true} do {
            private _r = allMissionObjects "Rope";
            private _s = 0;
            {_s = _s + count (ropeSegments _x);} forEach _r;
            (format ["SRV|%1|fps=%2|fpsMin=%3|ropes=%4|ropeSegments=%5|objects=%6|all=%7|phase=%8", serverTime toFixed 1, diag_fps toFixed 1, diag_fpsMin toFixed 1,
                count _r, _s, count allMissionObjects "", count allMissionObjects "All", T_phase]) call T_log;
            sleep 1;
        };
    };
};
if (!hasInterface) exitWith {};
disableUserInput true;
OLD_q = 0; OLD_ms = 0;
{
    missionNamespace setVariable ["OLD_fnc_" + _x, compile preprocessFileLineNumbers ("old_" + _x + ".sqf")];
} forEach ["ivLineCreate", "ivLineDestroy", "pinnedCord", "ivSetLine", "bvmTubeDraw"];
T_bob = true;
T_sets = [];
T_center = [3992, 3998, 0];
T_ropeCount = {
    private _r = allMissionObjects "Rope";
    private _s = 0;
    {_s = _s + count (ropeSegments _x);} forEach _r;
    [count _r, _s]
};
// one setup: an oxygen bottle on the ground, a Pocket BVM bag 1.4 m away 30 cm up (bobbing), the 6 m hose between
// them; an IV line of 3 m from a point 20 cm above the ground to a bag 1.6 m up.
T_add = {
    params ["_impl", "_i"];
    private _row = floor (_i / 5);
    private _col = _i mod 5;
    private _base = T_center vectorAdd [(_col - 2) * 1.1, _row * 1.6, 0];
    private _cyl = "ACME_O2_DCyl_Visual" createVehicleLocal [0, 0, 0];
    _cyl setPosATL _base;
    _cyl setDir 0;
    _cyl setVectorUp [0, 0, 1];
    private _bag = "ACME_PBVM_Bag_Visual" createVehicleLocal [0, 0, 0];
    _bag attachTo [_cyl, [0.15, 1.0, 0.3]];
    private _hose = [[], _cyl, _bag] call (missionNamespace getVariable (_impl + "_fnc_bvmTubeDraw"));
    // IV line
    private _anchor = "ace_fastroping_helper" createVehicleLocal [0, 0, 0];
    _anchor hideObject true;
    _anchor attachTo [_cyl, [0.45, 0.2, 0.2]];
    private _ivBag = "Land_Can_V3_F" createVehicleLocal [0, 0, 0];
    _ivBag setPosATL (_base vectorAdd [0.45, 1.3, 1.6]);
    _ivBag enableSimulation false;
    private _helper = "ace_fastroping_helper" createVehicleLocal [0, 0, 0];
    _helper hideObject true;
    _helper attachTo [_ivBag, [0, 0, -0.06]];
    private _iv = [_anchor, _helper, _ivBag, [0, 0, -0.06], 3, 24, "ACME_IVLine_Rope"] call (missionNamespace getVariable (_impl + "_fnc_ivSetLine"));
    T_sets pushBack [_impl, _cyl, _bag, _hose, _anchor, _ivBag, _helper, _iv];
};
T_clear = {
    {
        _x params ["_impl", "_cyl", "_bag", "_hose", "_anchor", "_ivBag", "_helper", "_iv"];
        private _destroy = missionNamespace getVariable (_impl + "_fnc_ivLineDestroy");
        if (_hose isNotEqualTo []) then {
            [_hose select 0] call _destroy;
            {deleteVehicle _x;} forEach [_hose select 1, _hose select 2];
        };
        [_iv] call _destroy;
        {deleteVehicle _x;} forEach [_bag, _cyl, _helper, _ivBag, _anchor];
    } forEach T_sets;
    T_sets = [];
};
// links shown, lowest link above the ground, and the hose's ends' height
T_shape = {
    private _out = [];
    {
        _x params ["_impl", "_cyl", "_bag", "_hose"];
        if (_hose isNotEqualTo []) then {
            private _links = (_hose select 0) getVariable ["ACME_ivPinnedLinks", []];
            private _shown = _links select {!isObjectHidden _x};
            private _zs = _shown apply {(getPosWorldVisual _x) select 2};
            private _bagZ = (_bag modelToWorldVisualWorld [0, 0, 0]) select 2;
            _out pushBack [count _links, count _shown, if (_zs isEqualTo []) then {-1} else {round ((selectMin _zs) * 1000) / 1000}, round (_bagZ * 1000) / 1000];
        };
    } forEach T_sets;
    _out
};
T_cam = objNull;
T_camAt = {
    params ["_from", "_to"];
    if (isNull T_cam) then {
        T_cam = "camera" camCreate (ASLToAGL _from);
        T_cam cameraEffect ["INTERNAL", "BACK"];
        showCinemaBorder false;
    };
    T_cam camSetPos (ASLToAGL _from);
    T_cam camSetTarget (ASLToAGL _to);
    T_cam camSetFov 0.95;
    T_cam camCommit 0;
};
T_near = {
    private _c = AGLToASL T_center;
    [_c vectorAdd [0, -3.6, 2.6], _c vectorAdd [0, 1.2, 0.2]] call T_camAt;
};
// measure for _secs: frame time, FPS, queries/s, line script ms a frame, solves/s, ropes, objects
T_measure = {
    params ["_label", "_impl", ["_secs", 8]];
    T_m = [0, 0];
    private _id = addMissionEventHandler ["EachFrame", {T_m set [0, (T_m select 0) + 1]; T_m set [1, (T_m select 1) + diag_deltaTime];}];
    private _q0 = [missionNamespace getVariable ["ACME_perf_tubeQueries", 0], OLD_q] select (_impl == "OLD");
    private _ms0 = [missionNamespace getVariable ["ACME_perf_tubeMs", 0], OLD_ms] select (_impl == "OLD");
    private _s0 = missionNamespace getVariable ["ACME_perf_tubeSolves", 0];
    private _t0 = diag_tickTime;
    private _f0 = diag_frameNo;
    sleep _secs;
    removeMissionEventHandler ["EachFrame", _id];
    private _el = diag_tickTime - _t0;
    private _frames = diag_frameNo - _f0;
    private _q = ([missionNamespace getVariable ["ACME_perf_tubeQueries", 0], OLD_q] select (_impl == "OLD")) - _q0;
    private _ms = ([missionNamespace getVariable ["ACME_perf_tubeMs", 0], OLD_ms] select (_impl == "OLD")) - _ms0;
    private _s = (missionNamespace getVariable ["ACME_perf_tubeSolves", 0]) - _s0;
    private _ropes = call T_ropeCount;
    (format ["M|%1|%2|lines=%3|frameMs=%4|fps=%5|queriesPerS=%6|tubeMsPerFrame=%7|solvesPerS=%8|ropes=%9|ropeSegments=%10|simpleObjects=%11|missionObjects=%12|frames=%13|secs=%14",
        _impl, _label, 2 * count T_sets,
        round (1000 * (T_m select 1) / ((T_m select 0) max 1) * 100) / 100,
        round (_frames / _el * 10) / 10,
        round (_q / _el),
        round (_ms / (_frames max 1) * 1000) / 1000,
        round (_s / _el),
        _ropes select 0, _ropes select 1, count allSimpleObjects [], count allMissionObjects "", _frames, round (_el * 10) / 10]) call T_log;
};

T_phaseSet = {T_phase = _this; publicVariable "T_phase"; ("phase " + _this) call T_log;};
[] spawn {
    waitUntil {time > 3 && {!isNull player}};
    "join" call T_log;
    player setPosATL [3992, 3990, 0];
    player hideObject true;
    missionNamespace setVariable ["ACME_perf_tubePhysics", 2];
    call T_near;
    addMissionEventHandler ["EachFrame", {
        if (!T_bob) exitWith {};
        {
            private _bag = _x select 2;
            if (!isNull _bag) then {_bag attachTo [_x select 1, [0.15, 1.0, 0.3 + 0.03 * sin (time * 72 + _forEachIndex * 40)]];};
        } forEach T_sets;
    }];
    sleep 5;
    "idle0" call T_phaseSet;
    ["idle", "ACME", 15] call T_measure;
    {
        private _impl = _x;
        (_impl + " 4+4") call T_phaseSet;
        for "_i" from 0 to 3 do {[_impl, _i] call T_add;};
        sleep 5;
        ["4 bobbing", _impl, 15] call T_measure;
        ["4 bobbing b", _impl, 15] call T_measure;
        (_impl + " cleared") call T_phaseSet;
        call T_clear;
        sleep 4;
        ["cleared", _impl, 10] call T_measure;
    } forEach ["OLD", "ACME"];
    "end" call T_phaseSet;
    sleep 3;
    "DONE" call T_log;
};
