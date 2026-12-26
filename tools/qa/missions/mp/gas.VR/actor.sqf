waitUntil {time > 1 && {!isNull player}};
"join actor" call GAS_log;
player allowDamage false;
[{!isNil "GAS_helperIn"}, 700] call GAS_wait; sleep 3;
GAS_other = {
    // what the helper's machine knows: [code, arguments]
    params ["_code", ["_args", []]];
    GAS_n = GAS_n + 1;
    private _r = format ["GAS_h_%1", GAS_n];
    GAS_get = [_r, _code, _args]; publicVariable "GAS_get";
    [compile format ["!isNil '%1'", _r], 10] call GAS_wait;
    missionNamespace getVariable [_r, "no answer"]
};
GAS_say = {GAS_phase = _this; publicVariable "GAS_phase"; ("phase|" + _this) call GAS_log};
private _build = {_this getVariable ["ACM_CBRN_chemical_cs_Buildup", 0]};
// Out of the gas he would need minutes to be clear of it: the build-up is set low, the rest is the mod's own way out.
private _clear = {
    player setVariable ["ACM_CBRN_chemical_cs_Buildup", 0.5];
    [{(player getVariable ["ACM_CBRN_chemical_cs_PFH", -1]) == -1}, 15] call GAS_wait
};
private _here = [4000, 4000, 0];

// ======== people in an open truck ========
"truck" call GAS_say;
private _made = ["
    params ['_at'];
    private _t = createVehicle ['B_Truck_01_transport_F', _at, [], 0, 'CAN_COLLIDE'];
    private _d = [_at vectorAdd [6, 0, 0]] call GAS_man; _d moveInDriver _t;
    private _f = [_at vectorAdd [4, 4, 0]] call GAS_man;
    [_t, _d, _f]", [_here]] call GAS_srv;
_made params ["_truck", "_driver", "_foot"];
player moveInCargo _truck;
[{!isNull objectParent player}, 5] call GAS_wait; sleep 1;
GAS_zoneAt = ["GAS_z = _this call GAS_zone; publicVariable 'GAS_z'; GAS_z", [_here, 12]] call GAS_srv;
[{(player getVariable ["ACM_CBRN_chemical_cs_Buildup", 0]) > 0}, 10] call GAS_wait; sleep 8;
private _ai = ["_this apply {[_x getVariable ['ACM_CBRN_chemical_cs_Buildup', 0], skill _x]}", [_driver, _foot]] call GAS_srv;
["a player in an open truck is in the gas", player call _build > 0, format ["build-up %1", player call _build]] call GAS_case;
["an AI in an open truck is in the gas", (_ai select 0 select 0) > 0, str _ai] call GAS_case;
["an AI on foot is in the gas", (_ai select 1 select 0) > 0, str _ai] call GAS_case;
["the other player's machine knows of it", (["_this getVariable ['ACM_CBRN_Exposed_External_State', false]", player] call GAS_other) isEqualTo true, "exposed on the helper's machine"] call GAS_case;
private _mist = count (allMissionObjects "#particlesource");
["the cloud", true, format ["%1 particle sources here, %2 on the server, %3 on the helper's machine", _mist, ["count allMissionObjects '#particlesource'"] call GAS_srv, ["count allMissionObjects '#particlesource'"] call GAS_other]] call GAS_case;

// ======== the zone goes when Zeus deletes its object ========
"away" call GAS_say;
["deleteVehicle _this; 1", GAS_zoneAt] call GAS_srv; sleep 3;
private _left = ["count (missionNamespace getVariable ['ACM_CBRN_chemical_cs_HazardZones', createHashMap])"] call GAS_srv;
["a deleted zone leaves the list", _left isEqualTo 0, format ["%1 zones left", _left]] call GAS_case;
["{_x setVariable ['ACM_CBRN_chemical_cs_Buildup', 0.5]} forEach _this; 1", [_driver, _foot]] call GAS_srv;
private _out = call _clear; sleep 4;
["out of it, nothing goes on", _out && {(player getVariable ["ACM_CBRN_LocalHandlers", []]) isEqualTo []}, format ["handlers %1, cough %2", player getVariable ["ACM_CBRN_LocalHandlers", []], player getVariable ["ACM_CBRN_CoughPFH", -1]]] call GAS_case;
_ai = ["_this apply {[_x getVariable ['ACM_CBRN_chemical_cs_Buildup', 0], skill _x, _x getVariable ['ACM_CBRN_LocalHandlers', []], _x getVariable ['ACM_CBRN_AIFlees', false]]}", [_driver, _foot]] call GAS_srv;
["AI have their skill back and nothing goes on", (_ai findIf {abs ((_x select 1) - 0.7) > 0.02 || {(_x select 2) isNotEqualTo []} || {_x select 3}}) < 0, str _ai] call GAS_case;

// ======== eyes ========
"eyes" call GAS_say;
private _can = [player] call ACM_CBRN_fnc_canWashEyes;
[player, player] call ACM_CBRN_fnc_washEyes; sleep 1;
private _after = [player] call ACM_CBRN_fnc_canWashEyes;
["washing the eyes is offered once", _can && {!_after}, format ["before %1, after %2", _can, _after]] call GAS_case;
moveOut player; sleep 1;
player setPosATL (_here vectorAdd [0, 30, 0]);
GAS_zoneAt = ["GAS_z = _this call GAS_zone; publicVariable 'GAS_z'; GAS_z", [_here vectorAdd [0, 30, 0], 6]] call GAS_srv;
[{(player getVariable ["ACM_CBRN_chemical_cs_Buildup", 0]) > 3}, 15] call GAS_wait;
["new gas in the eyes: offered again", [player] call ACM_CBRN_fnc_canWashEyes, format ["build-up %1", player call _build]] call GAS_case;
["deleteVehicle _this; 1", GAS_zoneAt] call GAS_srv; sleep 2; call _clear;

// ======== a sealed vehicle ========
"sealed" call GAS_say;
private _hv = ["createVehicle ['B_MRAP_01_F', _this, [], 0, 'CAN_COLLIDE']", _here vectorAdd [0, 60, 0]] call GAS_srv;
sleep 1; player moveInDriver _hv; [{!isNull objectParent player}, 5] call GAS_wait; sleep 1;
GAS_zoneAt = ["GAS_z = _this call GAS_zone; publicVariable 'GAS_z'; GAS_z", [_here vectorAdd [0, 60, 0], 8]] call GAS_srv;
sleep 8;
["shut doors keep the gas out", player call _build == 0 && {_hv getVariable ["ACM_CBRN_Vehicle_Exposed_State", false]}, format ["build-up %1, exposed %2", player call _build, _hv getVariable ["ACM_CBRN_Vehicle_Exposed_State", false]]] call GAS_case;
["deleteVehicle _this; 1", GAS_zoneAt] call GAS_srv; sleep 4;
["out of the gas it is not exposed any more", !(_hv getVariable ["ACM_CBRN_Vehicle_Exposed_State", false]), ""] call GAS_case;
moveOut player; sleep 1.5; player moveInDriver _hv; sleep 1.5;
["a door in clean air lets nothing in", !(_hv getVariable ["ACM_CBRN_Vehicle_Contaminated_State", false]), ""] call GAS_case;
GAS_zoneAt = ["GAS_z = _this call GAS_zone; publicVariable 'GAS_z'; GAS_z", [_here vectorAdd [0, 60, 0], 8]] call GAS_srv; sleep 5;
moveOut player; sleep 1.5; player moveInDriver _hv; sleep 5;
["a door in the gas lets it in", _hv getVariable ["ACM_CBRN_Vehicle_Contaminated_State", false] && {player call _build > 0}, format ["contaminated %1, build-up %2", _hv getVariable ["ACM_CBRN_Vehicle_Contaminated_State", false], player call _build]] call GAS_case;
["deleteVehicle _this; 1", GAS_zoneAt] call GAS_srv; sleep 2; moveOut player; call _clear;

// ======== load: forty people ========
"calm" call GAS_say;
["GAS_many = []; for '_i' from 0 to 39 do {GAS_many pushBack ([[4100 + (_i % 8) * 1.5, 4000 + floor (_i / 8) * 1.5, 0]] call GAS_man)}; 1"] call GAS_srv;
sleep 20;
"forty" call GAS_say;
GAS_zoneAt = ["GAS_z = _this call GAS_zone; publicVariable 'GAS_z'; GAS_z", [[4105, 4003, 0], 14]] call GAS_srv;
sleep 25;
private _in = ["{(_x getVariable ['ACM_CBRN_chemical_cs_Buildup', 0]) > 0} count GAS_many"] call GAS_srv;
["forty people are in the gas", _in isEqualTo 40, format ["%1 of 40", _in]] call GAS_case;
"after" call GAS_say;
["deleteVehicle _this; {_x setVariable ['ACM_CBRN_chemical_cs_Buildup', 0.5]} forEach GAS_many; 1", GAS_zoneAt] call GAS_srv; sleep 10;
_in = ["{(_x getVariable ['ACM_CBRN_LocalHandlers', []]) isNotEqualTo []} count GAS_many"] call GAS_srv;
["and nothing of it goes on afterwards", _in isEqualTo 0, format ["%1 of 40 still have a handler", _in]] call GAS_case;

// ======== somebody joins: detectors stay as they are ========
"join" call GAS_say;
player setVariable ["ACM_CBRN_Detector_State", true, true];
player setVariable ["ACM_CBRN_Detector_Alarm_State", false, true];
GAS_helperIn = objNull;
diag_log text "MPS|JIPGO";
private _again = [{!isNull GAS_helperIn}, 2400] call GAS_wait; sleep 8;
["the helper came back", _again, ""] call GAS_case;
["detectors stay as they are when somebody joins", player getVariable ["ACM_CBRN_Detector_State", false] && {!(player getVariable ["ACM_CBRN_Detector_Alarm_State", true])}, format ["on %1, alarm %2", player getVariable ["ACM_CBRN_Detector_State", false], player getVariable ["ACM_CBRN_Detector_Alarm_State", true]]] call GAS_case;
"" call GAS_say;
"DONE" call GAS_log;
