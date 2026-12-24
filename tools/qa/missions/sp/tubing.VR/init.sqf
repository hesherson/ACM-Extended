// B438 tubing performance, single player (hidden client). The same scene is run with the B437 functions (OLD_, from
// the old_*.sqf files beside this one, compiled here with a query counter and a script timer) and with the build's (ACME_):
// 0, 1, 4 and 10 BVM oxygen hoses (6 m, the bag bobbing 3 cm at 12 breaths a minute) each with an IV line (3 m),
// all on screen 4 m away; then the camera turned away, then 80 m away, then the bags still. After that each
// Tubing physics setting (Full, Simple, Static) with 4 still hoses: drawn, hanging, settled.
disableUserInput true;
T_log = {diag_log text ("TPB| " + _this)};
OLD_q = 0; OLD_ms = 0;
{
    missionNamespace setVariable ["OLD_fnc_" + _x, compile preprocessFileLineNumbers ("old_" + _x + ".sqf")];
} forEach ["ivLineCreate", "ivLineDestroy", "pinnedCord", "ivSetLine", "bvmTubeDraw"];
T_bob = true;
T_sets = [];
T_center = [1000, 1010, 0];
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
            private _barb = _cyl modelToWorldVisualWorld (_cyl selectionPosition ["o2_barb", "Memory"]);
            private _gap = if (_links isEqualTo []) then {-1} else {round (((getPosWorldVisual (_links select 0)) vectorDistance _barb) * 1000) / 1000};
            _out pushBack [count _links, count _shown, if (_zs isEqualTo []) then {-1} else {round ((selectMin _zs) * 1000) / 1000}, round (_bagZ * 1000) / 1000, _gap, typeOf (_links param [0, objNull])];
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

[] spawn {
    waitUntil {time > 3 && {!isNull player}};
    player setPosATL [1000, 990, 0];
    player hideObject true;
    ("start build " + str (missionNamespace getVariable ["ACME_buildBatch", "?"]) + " tubePhysics " + str (missionNamespace getVariable ["ACME_perf_tubePhysics", "unset"])
        + " budget " + str (missionNamespace getVariable ["ACME_perf_tubeBudgetMs", "unset"])) call T_log;
    missionNamespace setVariable ["ACME_perf_tubePhysics", 2];
    call T_near;
    // the bags breathe: 3 cm up and down at 12 a minute, re-attached each frame (each bag's own phase)
    addMissionEventHandler ["EachFrame", {
        if (!T_bob) exitWith {};
        {
            private _bag = _x select 2;
            if (!isNull _bag) then {_bag attachTo [_x select 1, [0.15, 1.0, 0.3 + 0.03 * sin (time * 72 + _forEachIndex * 40)]];};
        } forEach T_sets;
    }];
    sleep 2;
    {
        private _impl = _x;
        T_bob = true;
        call T_near;
        ["0", _impl, 6] call T_measure;
        private _have = 0;
        {
            for "_i" from _have to (_x - 1) do {[_impl, _i] call T_add;};
            _have = _x;
            sleep 3;
            [str _x, _impl] call T_measure;
        } forEach [1, 4, 10];
        (_impl + " shape " + str (call T_shape)) call T_log;
        // turned away
        private _c = AGLToASL T_center;
        [_c vectorAdd [0, -3.6, 2.6], _c vectorAdd [0, -12, 2.6]] call T_camAt;
        sleep 1;
        ["10 turned away", _impl] call T_measure;
        // 80 m away, looking at them
        [_c vectorAdd [0, -80, 6], _c] call T_camAt;
        sleep 1;
        ["10 at 80 m", _impl] call T_measure;
        // back, the bags still (an NRB casualty at rest, a bag hung on a pole)
        call T_near;
        T_bob = false;
        sleep 4;
        ["10 still", _impl] call T_measure;
        screenshot (_impl + "_10.png");
        sleep 1;
        call T_clear;
        sleep 3;
        ["cleared", _impl, 4] call T_measure;
    } forEach ["OLD", "ACME"];

    // each Tubing physics setting with 4 still hoses (and IV lines): drawn, hanging, settled; then bobbing
    {
        _x params ["_mode", "_name"];
        missionNamespace setVariable ["ACME_perf_tubePhysics", _mode];
        T_bob = false;
        call T_near;
        for "_i" from 0 to 3 do {["ACME", _i] call T_add;};
        sleep 6;
        ("mode " + _name + " shape [links, shown, lowest link z, bag z] " + str (call T_shape)) call T_log;
        ["4 still " + _name, "ACME", 4] call T_measure;
        screenshot ("mode_" + _name + ".png");
        sleep 1;
        T_bob = true;
        sleep 2;
        ["4 bobbing " + _name, "ACME", 6] call T_measure;
        ("mode " + _name + " bobbing shape " + str (call T_shape)) call T_log;
        call T_clear;
        sleep 2;
    } forEach [[2, "Full"], [1, "Simple"], [0, "Static"]];
    missionNamespace setVariable ["ACME_perf_tubePhysics", 2];
    "DONE" call T_log;
};
