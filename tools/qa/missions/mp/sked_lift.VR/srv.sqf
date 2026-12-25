// Server only: things the actor asks for, and the two parts the server runs by itself (blocks L and V).
LFT_S_mk = {
    params ["_c", "_p", ["_d", 0]];
    private _o = createVehicle [_c, _p, [], 0, "CAN_COLLIDE"];
    _o setDir _d; _o setPosATL _p;
    _o
};
LFT_S_pat = {
    params ["_p", ["_d", 90]];
    private _u = (createGroup [west, true]) createUnit ["B_Soldier_F", _p, [], 0, "CAN_COLLIDE"];
    _u setDir _d; _u setPosATL _p; _u allowDamage false; _u disableAI "ALL";
    [_u, true, 1e6, true] call ace_medical_fnc_setUnconscious;
    _u setVariable ["LFT_downAt", serverTime, true];
    _u
};
// a standing rescuer who does only what the test tells him
LFT_S_ai = {
    params ["_p", ["_d", 0]];
    private _u = (createGroup [west, true]) createUnit ["B_Soldier_F", _p, [], 0, "CAN_COLLIDE"];
    _u setDir _d; _u setPosATL _p; _u allowDamage false; _u setCaptive true;
    {_u disableAI _x} forEach ["MOVE", "PATH", "TARGET", "AUTOTARGET", "AUTOCOMBAT", "FSM"];
    _u
};
// a request as the mod gets it, from a rescuer who is the server's own. Requests must run in one go.
LFT_S_ask = {private _a = _this; isNil {_a call acme_sked_fnc_request}; true};
LFT_S_strap = {
    params ["_m", "_p", "_o"];
    [_m, "strap", _p, _o] call LFT_S_ask;
    [{!isNull (_p getVariable ["acme_sked_litter", objNull])}, 5] call LFT_wait;
    _p getVariable ["acme_sked_litter", objNull]
};

// ======== block L: eleven SKEDs, each carried by two rescuers, and one thing goes wrong with each ========
LFT_S_lanes = {
    params ["_pats"];
    private _kinds = ["partner dies", "partner knocked out", "partner 14 m away", "partner gets into a vehicle", "lead dies", "lead knocked out",
        "lead gets into a vehicle", "casualty dies", "casualty deleted", "litter deleted", "partner handcuffed"];
    private _lanes = [];
    {
        private _p = _x;
        if (_forEachIndex < count _kinds && {!isNull _p}) then {
            private _a = getPosATL _p; _a set [2, 0];
            private _o = ["ACME_SKED_Open", _a vectorAdd [0, 1.4, 0], 0] call LFT_S_mk;
            private _m1 = [_a vectorAdd [-1.4, 0.4, 0]] call LFT_S_ai;
            private _m2 = [_a vectorAdd [1.4, 0.4, 0]] call LFT_S_ai;
            _lanes pushBack [_kinds select _forEachIndex, _p, _o, _m1, _m2];
        };
    } forEach _pats;
    sleep 3;
    {_x params ["_kind", "_p", "_o", "_m1"]; _x set [2, [_m1, _p, _o] call LFT_S_strap]} forEach _lanes;
    sleep 3;
    // control: one rescuer alone at a side does not lift it
    {_x params ["", "", "_o", "_m1"]; [_o, "side0", 0.5, _m1] call LFT_atNode; [_m1, "takeSideL", _o] call LFT_S_ask} forEach _lanes;
    sleep 2.5;
    {
        _x params ["_kind", "_p", "_o", "_m1"];
        [_kind + ": one rescuer alone does not lift", (_m1 getVariable ["acme_sked_bearing", objNull]) isEqualTo _o && {!(_o getVariable ["acme_sked_lifted", false])},
            format ["holds %1, lifted %2", typeOf (_m1 getVariable ["acme_sked_bearing", objNull]), _o getVariable ["acme_sked_lifted", false]]] call LFT_ok;
    } forEach _lanes;
    {_x params ["", "", "_o", "", "_m2"]; [_o, "side1", 0.5, _m2] call LFT_atNode; [_m2, "takeSideR", _o] call LFT_S_ask} forEach _lanes;
    sleep 4;
    private _cars = [];
    {
        _x params ["_kind", "_p", "_o", "_m1", "_m2"];
        private _up = _o getVariable ["acme_sked_lifted", false];
        [_kind + ": two rescuers lift", _up && {((getPosATL _o) select 2) > 0.3} && {(attachedTo _p) isEqualTo _o}, format ["lifted %1, height %2 m, lead is the first %3, casualty on %4",
            _up, ((getPosATL _o) select 2) toFixed 2, (_o getVariable ["acme_sked_lead", objNull]) isEqualTo _m1, typeOf attachedTo _p]] call LFT_ok;
        if ("vehicle" in _kind) then {_cars pushBack (["C_Offroad_01_F", (getPosATL _o) vectorAdd [0, 8, -((getPosATL _o) select 2)], 90] call LFT_S_mk)} else {_cars pushBack objNull};
    } forEach _lanes;
    sleep 1;
    // ---- the trouble, all at the same time
    {
        _x params ["_kind", "_p", "_o", "_m1", "_m2"];
        switch (_kind) do {
            case "partner dies": {_m2 allowDamage true; _m2 setDamage 1};
            case "partner knocked out": {[_m2, true, 60, true] call ace_medical_fnc_setUnconscious};
            case "partner 14 m away": {_m2 setPosATL ((getPosATL _m2) vectorAdd [0, -14, 0])};
            case "partner gets into a vehicle": {_m2 moveInCargo (_cars select _forEachIndex)};
            case "lead dies": {_m1 allowDamage true; _m1 setDamage 1};
            case "lead knocked out": {[_m1, true, 60, true] call ace_medical_fnc_setUnconscious};
            case "lead gets into a vehicle": {_m1 moveInCargo (_cars select _forEachIndex)};
            case "casualty dies": {_p allowDamage true; _p setDamage 1};
            case "casualty deleted": {deleteVehicle _p};
            case "litter deleted": {deleteVehicle _o};
            case "partner handcuffed": {[_m2, true] call ace_captives_fnc_setHandcuffed};
        };
    } forEach _lanes;
    sleep 6;
    private _out = [];
    {
        _x params ["_kind", "_p", "_o", "_m1", "_m2"];
        private _holds = [_m1, _m2] apply {if (isNull _x) then {objNull} else {_x getVariable ["acme_sked_bearing", objNull]}};
        private _z = if (isNull _o) then {-1} else {(getPosATL _o) select 2};
        private _text = format ["lifted %1, height %2 m, bearers %3, the two hold %4, casualty on %5", if (isNull _o) then {"-"} else {_o getVariable ["acme_sked_lifted", false]}, _z toFixed 2,
            if (isNull _o) then {[]} else {(_o getVariable ["acme_sked_bearers", []]) apply {!isNull _x}}, _holds apply {typeOf _x}, if (isNull _p) then {"-"} else {typeOf attachedTo _p}];
        switch (_kind) do {
            case "casualty deleted": {
                private _near = (nearestObjects [_m1, ["ACME_SKED_Open"], 5]) select {isNull (_x getVariable ["acme_sked_patient", objNull])};
                [_kind + ": the SKED is laid out empty and both are free", isNull _o && {count _near == 1} && {_holds isEqualTo [objNull, objNull]}
                    && {((getPosATL (_near param [0, objNull])) select 2) < 0.4}, format ["%1, empty SKEDs near %2, at height %3", _text, count _near, _near apply {((getPosATL _x) select 2) toFixed 2}]] call LFT_ok;
                _o = _near param [0, objNull];
            };
            case "litter deleted": {
                [_kind + ": the casualty is free on the ground and both are free", isNull (_p getVariable ["acme_sked_litter", objNull]) && {isNull attachedTo _p}
                    && {_holds isEqualTo [objNull, objNull]} && {((getPosATL _p) select 2) < 0.5} && {!isObjectHidden _p},
                    format ["%1, casualty height %2", _text, ((getPosATL _p) select 2) toFixed 2]] call LFT_ok;
            };
            case "casualty dies": {
                [_kind + ": he stays on the SKED and it is still carried", (_p getVariable ["acme_sked_litter", objNull]) isEqualTo _o && {(attachedTo _p) isEqualTo _o} && {_o getVariable ["acme_sked_lifted", false]}, _text] call LFT_ok;
                [_m1, "setDown", _o] call LFT_S_ask;
                [{!(_o getVariable ["acme_sked_lifted", false])}, 4] call LFT_wait; sleep 1.5;
                [_kind + ": it can be set down", !(_o getVariable ["acme_sked_lifted", false]) && {((getPosATL _o) select 2) < 0.35}, format ["height %1", ((getPosATL _o) select 2) toFixed 2]] call LFT_ok;
                // (nobody unstraps him while a hand is on a handle: blkL.sqf goes on with him)
                {[_x, "letGo", _o] call LFT_S_ask} forEach [_m1, _m2];
            };
            default {
                private _left = [_m2, _m1] select ("partner" in _kind); private _gone = [_m1, _m2] select ("partner" in _kind);
                // (the one who is left stays at his side until he lets go: the mod does so after every set down)
                [_kind + ": it is set down and he holds it no more", !(_o getVariable ["acme_sked_lifted", false]) && {_z < 0.35} && {((_o getVariable ["acme_sked_bearers", []]) findIf {!isNull _x && {_x isEqualTo _gone}}) < 0}
                    && {isNull (_gone getVariable ["acme_sked_bearing", objNull])} && {(attachedTo _p) isEqualTo _o}, _text] call LFT_ok;
                [_left, "letGo", _o] call LFT_S_ask; sleep 0.6;
                [_kind + ": the one left can let go", isNull (_left getVariable ["acme_sked_bearing", objNull]) && {((_o getVariable ["acme_sked_bearers", []]) findIf {!isNull _x && {_x isEqualTo _left}}) < 0},
                    format ["bearers %1", (_o getVariable ["acme_sked_bearers", []]) apply {!isNull _x}]] call LFT_ok;
                [_o, "side0", 0.5, _left] call LFT_atNode;
                [_kind + ": the one left can take a side again", [_left, _o, 0] call acme_sked_fnc_canSideLift, format ["%1 m away", (_left distance _o) toFixed 1]] call LFT_ok;
            };
        };
        _out pushBack [_kind, _o, _p];
    } forEach _lanes;
    LFT_lanesOut = _out; publicVariable "LFT_lanesOut";
    [{!isNil "LFT_lanesSeen"}, 110] call LFT_wait;
    {_x params ["", "", "", "_m1", "_m2"]; {if (!isNull _x) then {deleteVehicle _x}} forEach [_m1, _m2]} forEach _lanes;
    {if (!isNull _x) then {deleteVehicle _x}} forEach _cars;
};

// ======== block V: every kind of vehicle in the game with a free seat: in, stowed, out, strapped again ========
LFT_S_vehicles = {
    private _seen = createHashMap; private _list = []; private _classes = 0;
    {
        private _cfg = _x; private _c = configName _cfg;
        if ((["Car", "Tank", "Helicopter", "Plane", "Ship"] findIf {_c isKindOf _x}) >= 0 && {getNumber (_cfg >> "isUav") != 1}
            && {!(_c isKindOf "ParachuteBase")} && {!(_c isKindOf "StaticWeapon")}) then {
            _classes = _classes + 1;
            private _m = toLowerANSI getText (_cfg >> "model");
            if (_m != "" && {!(_m in _seen)}) then {_seen set [_m, true]; _list pushBack _c};
        };
    } forEach ("getNumber (_x >> 'scope') == 2" configClasses (configFile >> "CfgVehicles"));
    [_list, _classes]
};
LFT_S_lane = {
    params ["_lane", "_until"];
    private _base = [4300 + (_lane mod 4) * 70, 3900 + (floor (_lane / 4)) * 70, 0];
    private _open = ["ACME_SKED_Open", "ACME_Talon_Open"] select (_lane mod 2);
    private _full = ["ACME_SKED_Wrapped", "ACME_Talon_Occupied"] select (_lane mod 2);
    private _m = [_base vectorAdd [-1.5, 0, 0], 90] call LFT_S_ai;
    private _p = objNull; private _o = objNull;
    private _fresh = {
        if (!isNull _p) then {deleteVehicle _p; sleep 0.5};
        {deleteVehicle _x} forEach (nearestObjects [_base, ["ACME_SKED_Base"], 25]);
        _p = [_base] call LFT_S_pat;
        sleep 11;
        private _l = [_open, _base vectorAdd [0, 1.2, 0], 0] call LFT_S_mk;
        sleep 0.5;
        _m setPosATL (_base vectorAdd [-1.3, 0.6, 0]);
        _o = [_m, _p, _l] call LFT_S_strap;
        sleep 1;
    };
    call _fresh;
    while {diag_tickTime < _until && {LFT_S_queue isNotEqualTo []}} do {
        private _c = ""; isNil {_c = LFT_S_queue deleteAt 0};
        if (isNil "_c" || {_c isEqualTo ""}) exitWith {};
        if (isNull _o || {isNull _p}) then {call _fresh};
        private _v = createVehicle [_c, _base vectorAdd [25, 0, 0], [], 0, "CAN_COLLIDE"];
        if (isNull _v) then {["INFO", _c, "could not be made"] call LFT_tell} else {
            _v allowDamage false; _v setDir 0;
            private _b = 0 boundingBoxReal _v;
            private _half = ((_b select 1) select 0) max 0.8;
            private _dist = (_half + 1.6) min 7.5;
            _v setPosATL (_base vectorAdd [_dist, 0, 0]);
            _o setPosATL _base; _o setDir 0;
            _m setPosATL (_base vectorAdd [-1.3, 0, 0]);
            sleep 1.2;
            private _name = format ["%1 (%2) %3", _c, getText (configFile >> "CfgVehicles" >> _c >> "displayName"), ["SKED", "Talon"] select (_lane mod 2)];
            private _seat = _v in ([_p, 10 max ((_p distance _v) + 1)] call ace_common_fnc_nearestVehiclesFreeSeat); // (reach: as fn_transferKind.sqf)
            private _kind = [_m, _o, _v, "seat"] call acme_sked_fnc_transferKind;
            private _why = format ["distance %1 m, half width %2, speed %3", (_o distance _v) toFixed 1, _half toFixed 1, (speed _v) toFixed 1];
            if (!_seat) then {
                [["FAIL", "PASS"] select (_kind == ""), _name + ": no passenger seat, not offered", format ["%1, seats %2, offered '%3'", _why, count (fullCrew [_v, "", true]), _kind]] call LFT_tell;
            } else {
                if (_kind != "seat") then {["FAIL", _name + ": has a seat but is not offered", _why] call LFT_tell} else {
                    private _t = diag_tickTime;
                    [_m, "transfer_seat", _o, _v, _p] call LFT_S_ask;
                    private _in = [{(objectParent _p) isEqualTo _v}, 6] call LFT_wait;
                    private _stow = [{(_p getVariable ["acme_sked_stowed", false]) && {isNull (_p getVariable ["acme_sked_litter", objNull])}}, 4] call LFT_wait;
                    private _t1 = diag_tickTime - _t;
                    sleep 1;
                    private _role = ((fullCrew _v) select {(_x select 0) isEqualTo _p}) apply {[_x select 1, _x select 2]};
                    private _out = false; private _back = false;
                    if (_in) then {
                        [_m, _p] call ace_medical_treatment_fnc_unloadUnit;
                        _out = [{isNull objectParent _p}, 6] call LFT_wait;
                        _back = [{private _l = _p getVariable ["acme_sked_litter", objNull]; !isNull _l && {typeOf _l == _full} && {(attachedTo _p) isEqualTo _l} && {!(_p getVariable ["acme_sked_stowed", false])}}, 7] call LFT_wait;
                    };
                    private _l = _p getVariable ["acme_sked_litter", objNull];
                    [["FAIL", "PASS"] select (_in && _stow && _out && _back), _name + ": in and out", format ["in %1 (%2 s, seat %3), litter stowed %4, out %5, strapped again %6 on %7 at height %8, %9 m from the vehicle; %10",
                        _in, _t1 toFixed 1, _role, _stow, _out, _back, typeOf _l, if (isNull _l) then {"-"} else {((getPosATL _l) select 2) toFixed 2}, (_p distance _v) toFixed 1, _why]] call LFT_tell;
                    if !(_in && _stow && _out && _back) then {if (!isNull objectParent _p) then {moveOut _p}; sleep 0.5; deleteVehicle _v; _o = objNull; call _fresh} else {_o = _l};
                };
            };
            if (!isNull _v) then {deleteVehicle _v};
            isNil {LFT_S_done = LFT_S_done + 1};
            sleep 0.3;
        };
    };
    deleteVehicle _p; deleteVehicle _m; if (!isNull _o) then {deleteVehicle _o};
};
LFT_S_sweep = {
    params [["_secs", 270], ["_n", 12]];
    (call LFT_S_vehicles) params ["_list", "_classes"];
    ["INFO", "vehicles found", format ["%1 classes a mission can place, %2 different models, tried one class of each", _classes, count _list]] call LFT_tell;
    LFT_S_queue = +_list; LFT_S_done = 0;
    private _until = diag_tickTime + _secs;
    private _all = [];
    for "_i" from 0 to (_n - 1) do {_all pushBack ([_i, _until] spawn LFT_S_lane); sleep 0.2};
    waitUntil {sleep 0.5; (_all findIf {!scriptDone _x}) < 0 || {diag_tickTime > _until + 45}};
    ["INFO", "vehicles done", format ["%1 of %2 models tried", LFT_S_done, count _list]] call LFT_tell;
    {["SKIP", _x + ": in and out", "no time left in this run"] call LFT_tell} forEach LFT_S_queue;
    {if (!scriptDone _x) then {terminate _x}} forEach _all;
    LFT_sweepDone = true; publicVariable "LFT_sweepDone";
};
"INFO|server|test code ready" call LFT_log;
