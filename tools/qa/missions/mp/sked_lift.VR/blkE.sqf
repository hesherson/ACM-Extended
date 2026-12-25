// ======== E: into vehicles (seat, full, destroyed, deleted, cabin floor), cots, litter to litter, wrong places ========
{missionNamespace setVariable [format ["LFT_E%1", _forEachIndex], _x]} forEach [0 call LFT_pat, 1 call LFT_pat, 2 call LFT_pat, 3 call LFT_pat, 4 call LFT_pat, 5 call LFT_pat];
// a vehicle beside a casualty, along the board
LFT_E_car = {params ["_cls", "_p", ["_off", 3.4]]; private _a = getPosATL _p; [_cls, [(_a select 0) + _off, _a select 1, 0], 0] call LFT_mk};
LFT_E_strap = {params ["_p", "_cls"]; private _o = [_cls, _p] call LFT_beside; sleep 1.2; [_p, _o] call LFT_quick};
LFT_E_back = {
    params ["_id", "_p", "_cls"];
    private _ok = [{private _l = [_p] call LFT_litter; !isNull _l && {(attachedTo _p) isEqualTo _l} && {!(_p getVariable ["acme_sked_stowed", false])}}, 8] call LFT_wait; sleep 1.5;
    private _l = [_p] call LFT_litter;
    [_id, _ok && {typeOf _l == _cls} && {isNull objectParent _p}, format ["%1, height %2, stowed %3, in '%4'", _l call LFT_name, if (isNull _l) then {"-"} else {((getPosATL _l) select 2) toFixed 2}, _p getVariable ["acme_sked_stowed", false], typeOf objectParent _p]] call LFT_ok;
    _l
};
["full car, then a seat", {
    private _o = [LFT_E0, "ACME_SKED_Open"] call LFT_E_strap;
    LFT_Ecar = ["C_Hatchback_01_F", LFT_E0] call LFT_E_car; sleep 1.5;
    // every passenger seat taken
    private _n = ["server", {params ["_v"]; LFT_S_pass = []; private _i = 0; while {(_v emptyPositions "cargo") > 0 && {_i < 12}} do {private _u = [(getPosATL _v) vectorAdd [0, 6 + _i, 0]] call LFT_S_ai; _u moveInCargo _v; LFT_S_pass pushBack _u; _i = _i + 1}; count LFT_S_pass}, [LFT_Ecar]] call LFT_on;
    sleep 1; [_o, 0.9, 0] call LFT_at; sleep 0.4;
    ["a full car takes nobody", ([player, _o, LFT_Ecar] call acme_sked_fnc_transferKind) == "", format ["%1 passengers put in", _n]] call LFT_ok;
    [player, "transfer_seat", _o, LFT_Ecar, LFT_E0] call acme_sked_fnc_request; sleep 2;
    ["a request for a full car changes nothing", [LFT_E0, _o] call LFT_strapped && {isNull objectParent LFT_E0} && {(attachedTo LFT_E0) isEqualTo _o}, ""] call LFT_ok;
    ["server", {deleteVehicle (LFT_S_pass deleteAt 0); true}] call LFT_on; sleep 1;
    ["one seat free", _o, LFT_Ecar, "seat"] call LFT_transfer;
    ["one seat free: he sits in the car", [{(objectParent LFT_E0) isEqualTo LFT_Ecar}, 6] call LFT_wait && {[{(LFT_E0 getVariable ["acme_sked_stowed", false]) && {isNull ([LFT_E0] call LFT_litter)}}, 4] call LFT_wait} && {isNull _o}, format ["stowed %1, SKED left behind %2", LFT_E0 getVariable ["acme_sked_stowed", false], !isNull _o]] call LFT_ok;
    ["server", {{deleteVehicle _x} forEach LFT_S_pass; true}] call LFT_on; sleep 1;
    ["seated in the car", objNull, LFT_E0, 0.3, true, false] call LFT_look;
    ["strapped menus are gone in the car", LFT_E0, [], ["acme_sked_loadAtHips", "acme_drag"]] call LFT_must;
}, 70] call LFT_step;
["unload with ACE", {
    if (LFT_hasWatch) then {["watch", {if (!isNull objectParent player) then {moveOut player}; true}] call LFT_on};
    [LFT_Ecar modelToWorldWorld [-2.2, 0, 0], 90] call LFT_put; sleep 1;
    private _can = [player, LFT_E0] call ace_medical_treatment_fnc_canUnloadUnit;
    ["ACE offers to unload him", _can, ""] call LFT_ok;
    [player, LFT_E0] call ace_medical_treatment_fnc_unloadUnit;
    private _l = ["unloaded: strapped on his SKED again", LFT_E0, "ACME_SKED_Wrapped"] call LFT_E_back;
    ["unloaded", _l, LFT_E0] call LFT_look;
    [LFT_Ecar] call LFT_del;
}, 40] call LFT_step;
["vehicle destroyed, vehicle deleted", {
    private _o1 = [LFT_E1, "ACME_SKED_Open"] call LFT_E_strap; private _o2 = [LFT_E2, "ACME_Talon_Open"] call LFT_E_strap;
    private _c1 = ["C_Offroad_01_F", LFT_E1] call LFT_E_car; private _c2 = ["C_Offroad_01_F", LFT_E2] call LFT_E_car; sleep 1.5;
    [_o1, 0.9, 0] call LFT_at; sleep 0.3; ["car to be destroyed", _o1, _c1, "seat", false] call LFT_transfer;
    [_o2, 0.9, 0] call LFT_at; sleep 0.3; ["car to be deleted", _o2, _c2, "seat", false] call LFT_transfer;
    private _in = [{(objectParent LFT_E1) isEqualTo _c1 && {(objectParent LFT_E2) isEqualTo _c2}}, 8] call LFT_wait; sleep 1.5;
    ["both are seated", _in && {LFT_E1 getVariable ["acme_sked_stowed", false]} && {LFT_E2 getVariable ["acme_sked_stowed", false]}, ""] call LFT_ok;
    [(getPosASL player) vectorAdd [0, -12, 0], 0] call LFT_put;
    ["server", {params ["_a", "_b"]; _a setDamage 1; deleteVehicle _b; true}, [_c1, _c2]] call LFT_on; sleep 6;
    // the game may throw him out or leave him in the wreck. Either way there must be a way back.
    ["car destroyed", format ["alive %1, in '%2', stowed %3, on %4", alive LFT_E1, typeOf objectParent LFT_E1, LFT_E1 getVariable ["acme_sked_stowed", false], ([LFT_E1] call LFT_litter) call LFT_name]] call LFT_info;
    if (!isNull objectParent LFT_E1) then {[_c1 modelToWorldWorld [-2.4, 0, 0], 90] call LFT_put; sleep 1; [player, LFT_E1] call ace_medical_treatment_fnc_unloadUnit};
    private _l1 = ["car destroyed: out of the wreck and on his SKED again", LFT_E1, "ACME_SKED_Wrapped"] call LFT_E_back;
    ["car destroyed", _l1, LFT_E1] call LFT_snap;
    private _l2 = [LFT_E2] call LFT_litter;
    ["car deleted under him: he is not lost and not stuck as stowed", !isNull LFT_E2 && {isNull objectParent LFT_E2} && {!(LFT_E2 getVariable ["acme_sked_stowed", false])} && {!isNull _l2 || {[LFT_E2] call acme_sked_fnc_validCasualty}},
        format ["exists %1, in '%2', stowed %3, on %4, can be loaded %5", !isNull LFT_E2, typeOf objectParent LFT_E2, LFT_E2 getVariable ["acme_sked_stowed", false], _l2 call LFT_name, [LFT_E2] call acme_sked_fnc_validCasualty]] call LFT_ok;
    if (!isNull LFT_E2) then {["car deleted", _l2, LFT_E2] call LFT_snap};
    [_c1] call LFT_del;
}, 80] call LFT_step;
["cabin floor", {
    // Only the Talon goes on a cabin floor, and only in the vehicle classes named in acme_sked_vehicleLitterKinds. The real one is
    // the Hatchet UH-60; description.ext adds two vanilla vehicles with a cargo bay so that the code runs without it.
    private _at = LFT_station vectorAdd [20, 60, 0];
    [LFT_E3, _at, 90] call LFT_moveTo; [_at vectorAdd [-3, 0, 0], 90] call LFT_put; sleep 3;
    if (LFT_hasWatch) then {["watch", {params ["_a"]; [_a vectorAdd [-4, -4, 0], 0] call LFT_put; true}, [_at]] call LFT_on};
    if (LFT_hasHelper) then {["helper", {params ["_a"]; [_a vectorAdd [-4, -6, 0], 0] call LFT_put; true}, [_at]] call LFT_on};
    LFT_Eo = [LFT_E3, "ACME_Talon_Open"] call LFT_E_strap;
    {
        private _cls = _x;
        if (!isClass (configFile >> "CfgVehicles" >> _cls)) then {[_cls + " cabin floor", "class not in the game"] call LFT_no} else {
            private _v = [_cls, LFT_E3, 5.5] call LFT_E_car; sleep 2.5;
            ["server", {params ["_v"]; _v allowDamage false; true}, [_v]] call LFT_on;
            [LFT_Eo, -0.9, 0] call LFT_at; sleep 0.4;
            private _spot = [_v, LFT_Eo] call acme_sked_fnc_vehicleLitterSpot;
            private _kind = [player, LFT_Eo, _v, "rack"] call acme_sked_fnc_transferKind;
            [_cls + " floor place", format ["bay %1, place %2, offered '%3', distance %4 m", getArray (configOf _v >> "VehicleTransport" >> "Carrier" >> "cargoBayDimensions"), _spot, _kind, (LFT_Eo distance _v) toFixed 1]] call LFT_info;
            if (_kind != "rack") then {[_cls + " cabin floor", "the mod finds no floor place in it: see the INFO line before this"] call LFT_no} else {
                [_cls + " floor", LFT_Eo, _v, "rack", false] call LFT_transfer;
                [_cls + ": on the cabin floor", [{(LFT_Eo getVariable ["acme_sked_inVehicle", objNull]) isEqualTo _v && {(attachedTo LFT_Eo) isEqualTo _v}}, 6] call LFT_wait && {sleep 1.5; (attachedTo LFT_E3) in [LFT_Eo, _v] && {[LFT_E3, LFT_Eo] call LFT_strapped}}, format ["casualty on '%1'", typeOf attachedTo LFT_E3]] call LFT_ok;
                [_cls + ": on the floor", LFT_Eo, LFT_E3, 0.25, false] call LFT_look;
                [_cls + ": Talon on the floor", LFT_Eo, ["acme_sked_unloadVehicle"], ["acme_sked_unstrapObj", "acme_sked_transfer", "acme_talon_head", "acme_talon_foot"]] call LFT_must;
                if (LFT_hasWatch) then {
                    private _c = ["watch", {params ["_p", "_v"]; private _w = _p modelToWorldWorld [0, 0, 0]; [_w vectorAdd [-1.6, 0, 0], 90] call LFT_put; sleep 0.5; [_p, false] call LFT_M_care}, [LFT_E3, _v], 25] call LFT_on;
                    [_cls + ": treatment on the floor, from the ground beside it", str _c] call LFT_info;
                };
                // from the far end of the vehicle: the entry is there, the bar runs, and then it must really come out
                private _bb = 0 boundingBoxReal _v;
                private _far = [((_bb select 0) select 1) - 1, ((_bb select 1) select 1) + 1] select (abs ((_bb select 1) select 1) >= abs ((_bb select 0) select 1));
                private _w = _v modelToWorldWorld [0, _far, 0]; [_w, _w getDir _v] call LFT_put; sleep 0.6;
                private _d = player distance LFT_Eo;
                private _near = (_v modelToWorldVisual [0, 0, 0]) distance player;
                if (_d <= 4.2) then {[_cls + ": unload from the far end", format ["the vehicle is too short: %1 m from the litter", _d toFixed 1]] call LFT_no} else {
                    if !([_v, "acme_sked_litterOut"] call LFT_act) then {[_cls + ": unload from the far end", format ["the entry is not offered there, %1 m from the litter: nothing to run", _d toFixed 1]] call LFT_no} else {
                        private _ran = [7] call LFT_bar; sleep 1.5;
                        [_cls + ": unload from the far end, offered and bar run, brings it out", isNull (LFT_Eo getVariable ["acme_sked_inVehicle", objNull]), format ["%1 m from the litter, %2 m from the vehicle's middle, bar seen %3", _d toFixed 1, _near toFixed 1, _ran]] call LFT_ok;
                    };
                };
                if (!isNull (LFT_Eo getVariable ["acme_sked_inVehicle", objNull])) then {
                    [LFT_Eo modelToWorldWorld [-2.6, 0, 0], 90] call LFT_put; sleep 0.5;
                    [_v, "acme_sked_litterOut"] call LFT_act; [7] call LFT_bar; sleep 1.5;
                };
                sleep 1;
                [_cls + ": taken out, on the ground beside it", isNull (LFT_Eo getVariable ["acme_sked_inVehicle", objNull]) && {isNull attachedTo LFT_Eo} && {((getPosATL LFT_Eo) select 2) < 0.4} && {[LFT_E3, LFT_Eo] call LFT_strapped}, format ["height %1, %2 m from the vehicle's middle", ((getPosATL LFT_Eo) select 2) toFixed 2, (LFT_Eo distance _v) toFixed 1]] call LFT_ok;
                [_cls + ": taken out", LFT_Eo, LFT_E3] call LFT_snap;
                // once more, and the vehicle is destroyed with the Talon on its floor
                if (_forEachIndex == 1) then {
                    [LFT_Eo, -0.9, 0] call LFT_at; sleep 0.4;
                    [_cls + " floor again", LFT_Eo, _v, "rack", false] call LFT_transfer; sleep 2.5;
                    if (isNull (LFT_Eo getVariable ["acme_sked_inVehicle", objNull])) exitWith {["vehicle destroyed with the Talon on its floor", "it did not go in a second time"] call LFT_no};
                    [(getPosASL player) vectorAdd [-10, 0, 0], 90] call LFT_put;
                    ["server", {params ["_v"]; _v allowDamage true; _v setDamage 1; true}, [_v]] call LFT_on; sleep 6;
                    ["vehicle destroyed with the Talon on its floor: it comes free", isNull (LFT_Eo getVariable ["acme_sked_inVehicle", objNull]) && {isNull attachedTo LFT_Eo} && {[LFT_E3, LFT_Eo] call LFT_strapped}, format ["on '%1', height %2", typeOf attachedTo LFT_Eo, ((getPosATL LFT_Eo) select 2) toFixed 2]] call LFT_ok;
                    ["vehicle destroyed, Talon free", LFT_Eo, LFT_E3] call LFT_snap;
                };
            };
            [_v] call LFT_del; sleep 1.5;
            private _p = LFT_station vectorAdd [20, 60, 0];
            [LFT_Eo, _p vectorAdd [0, 1.4, 0], 0] call LFT_moveTo; sleep 1.5;
        };
    } forEach ["B_T_VTOL_01_vehicle_F", "B_Truck_01_flatbed_F"];
}, 130] call LFT_step;
["cots, litter to litter, wrong places", {
    if (LFT_hasWatch) then {["watch", {[LFT_station, 0] call LFT_put; true}] call LFT_on};
    if (LFT_hasHelper) then {["helper", {[LFT_station vectorAdd [3, -3, 0], 0] call LFT_put; true}] call LFT_on};
    private _a = getPosATL LFT_E5; _a set [2, 0];
    private _cots = [];
    {_cots pushBack ([_x, _a vectorAdd [[0, 1.8, 3.6] select _forEachIndex, [1.6, 1.6, 1.6] select _forEachIndex, 0], 0] call LFT_mk)} forEach ["Land_Stretcher_01_F", "Land_Stretcher_01_sand_F", "Land_Stretcher_01_olive_F"];
    sleep 1.5;
    [LFT_E5, 1.1] call LFT_by; sleep 0.5;
    // (a cot is no litter: nobody is strapped onto it from the ground, he comes onto it by "Transfer")
    ["casualty beside a cot", LFT_E5, [], ["acme_sked_loadAtHips", "acme_sked_transferPatient"]] call LFT_must;
    private _s0 = [LFT_E5, "ACME_SKED_Open"] call LFT_E_strap; sleep 1;
    ["server", {params ["_s", "_at"]; _s setPosATL _at; true}, [_s0, _a vectorAdd [-1.7, 1.6, 0]]] call LFT_on; sleep 1.5;
    private _w0 = ((getPosASL _s0) vectorAdd (getPosASL (_cots select 0))) vectorMultiply 0.5; [_w0, 90] call LFT_put; sleep 0.3;
    ["SKED to a cot", _s0, _cots select 0, "cot"] call LFT_transfer;
    ["load onto a cot", [{([LFT_E5] call LFT_litter) isEqualTo (_cots select 0)}, 5] call LFT_wait, ([LFT_E5] call LFT_litter) call LFT_name] call LFT_ok; sleep 2.5;
    ["on the cot", _cots select 0, LFT_E5] call LFT_look;
    [_cots select 0, 0.2, -1.6] call LFT_at; sleep 0.3;
    ["cot to cot", _cots select 0, _cots select 1, "cot"] call LFT_transfer;
    ["cot to the sand cot", [{([LFT_E5] call LFT_litter) isEqualTo (_cots select 1)}, 8] call LFT_wait, ([LFT_E5] call LFT_litter) call LFT_name] call LFT_ok; sleep 2;
    [_cots select 1, 0.2, -1.6] call LFT_at; sleep 0.3;
    ["cot to the olive cot", _cots select 1, _cots select 2, "cot", false] call LFT_transfer;
    ["cot to the olive cot", [{([LFT_E5] call LFT_litter) isEqualTo (_cots select 2)}, 8] call LFT_wait && {isNull ((_cots select 0) getVariable ["acme_sked_patient", objNull])} && {isNull ((_cots select 1) getVariable ["acme_sked_patient", objNull])}, ([LFT_E5] call LFT_litter) call LFT_name] call LFT_ok; sleep 2;
    ["on the olive cot", _cots select 2, LFT_E5] call LFT_snap;
    // cot to SKED, SKED to Talon, and places that must be refused
    private _s = ["ACME_SKED_Open", _a vectorAdd [5.6, 1.6, 0], 0] call LFT_mk; private _t = ["ACME_Talon_Open", _a vectorAdd [7.4, 1.6, 0], 0] call LFT_mk; sleep 1.5;
    private _w = (getPosASL _s) vectorAdd [-0.9, 0, 0]; [_w, 90] call LFT_put; sleep 0.3;
    ["cot to SKED", _cots select 2, _s, "litter", false] call LFT_transfer;
    ["cot to SKED", [{typeOf ([LFT_E5] call LFT_litter) == "ACME_SKED_Wrapped"}, 8] call LFT_wait, ([LFT_E5] call LFT_litter) call LFT_name] call LFT_ok; sleep 2;
    _s = [LFT_E5] call LFT_litter;
    _w = ((getPosASL _s) vectorAdd (getPosASL _t)) vectorMultiply 0.5; [_w, 90] call LFT_put; sleep 0.3;
    {
        _x params ["_name", "_to"];
        ["not offered: " + _name, ([player, _s, _to] call acme_sked_fnc_transferKind) == "", ""] call LFT_ok;
        {[player, "transfer_" + _x, _s, _to, LFT_E5] call acme_sked_fnc_request} forEach ["litter", "cot", "seat", "rack"];
    } forEach [["itself", _s], ["another casualty", LFT_E4], ["himself", player], ["the casualty on it", LFT_E5], ["a litter with someone on it", LFT_Eo]];
    [player, "transfer_litter", _s, _t, LFT_E4] call acme_sked_fnc_request;
    sleep 1.5;
    ["wrong transfers change nothing", [LFT_E5, _s] call LFT_strapped && {isNull (_t getVariable ["acme_sked_patient", objNull])}, ""] call LFT_ok;
    ["SKED to Talon", _s, _t, "litter"] call LFT_transfer;
    ["SKED to Talon", [{typeOf ([LFT_E5] call LFT_litter) == "ACME_Talon_Occupied"}, 8] call LFT_wait, ([LFT_E5] call LFT_litter) call LFT_name] call LFT_ok; sleep 2;
    ["on the Talon after the transfers", [LFT_E5] call LFT_litter, LFT_E5] call LFT_look;
    // a dead casualty: is there a way to take him along in a car?
    private _o4 = [LFT_E4, "ACME_SKED_Open"] call LFT_E_strap;
    ["server", {params ["_u"]; _u allowDamage true; _u setDamage 1; true}, [LFT_E4]] call LFT_on; sleep 2;
    private _c = ["C_Offroad_01_F", LFT_E4] call LFT_E_car; sleep 1.2; [_o4, 0.9, 0] call LFT_at; sleep 0.3;
    ["a dead casualty in a SKED and a car with free seats", format ["the mod offers '%1' (alive: 'seat')", [player, _o4, _c] call acme_sked_fnc_transferKind]] call LFT_info;
    ["a casualty who dies strapped stays on his SKED", [LFT_E4, _o4] call LFT_strapped && {(attachedTo LFT_E4) isEqualTo _o4}, ""] call LFT_ok;
    ["dead on the SKED", _o4, LFT_E4] call LFT_snap;
    [_c] call LFT_del;
}, 130] call LFT_step;
