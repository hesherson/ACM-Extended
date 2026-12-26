/*
 * The lines under "Unload Litter" on a vehicle that has several litters on its cabin floor: all of them in one go, or
 * one by its casualty's name and triage. With a single litter there are none, and the entry itself takes it out.
 * B452: "All" takes the casualties out of the seats too, and is there as soon as there is one in a seat.
 * Arguments: 0: vehicle, 1: player. Returns: array of ACE actions.
 */
params ["_vehicle", "_player"];
private _litters = (_vehicle getVariable ["acme_sked_litters", []]) select {
    !isNull _x && {!isNull (_x getVariable ["acme_sked_patient", objNull])}
};
private _seated = count ([_vehicle] call acme_sked_fnc_vehicleSeated);
if (_litters isEqualTo [] || {count _litters + _seated < 2}) exitWith {[]};
private _icon = "\acm_extended\ui\actions\vehicle_unload_ca.paa";
private _all = ["acme_sked_litterOutAll", if (_seated == 0) then {format ["All (%1)", count _litters]} else {format ["All (%1, %2 in Seats)", count _litters + _seated, _seated]}, _icon, {
    params ["_target", "_player"];
    [_player, objNull, _target] call acme_sked_fnc_vehicleLitter;
}, {
    params ["_target"];
    [_target] call acme_sked_fnc_vehicleStands
}] call ace_interact_menu_fnc_createAction;
[[_all, [], _vehicle]] + (_litters apply {
    private _patient = _x getVariable ["acme_sked_patient", objNull];
    private _triage = [_patient] call ace_medical_treatment_fnc_getTriageStatus;
    private _name = [_patient, false, true] call ace_common_fnc_getName;
    // (triage only when somebody has set it)
    if ((_triage select 0) > 0) then {_name = format ["%1 (%2)", _name, _triage select 1];};
    private _action = [format ["acme_sked_litterOut_%1", netId _x], _name, _icon, {
        params ["_target", "_player", "_litter"];
        [_player, _litter, _target] call acme_sked_fnc_vehicleLitter;
    }, {
        params ["_target", "", "_litter"];
        (_litter getVariable ["acme_sked_inVehicle", objNull]) isEqualTo _target && {[_target] call acme_sked_fnc_vehicleStands}
    }, {}, _x] call ace_interact_menu_fnc_createAction;
    [_action, [], _vehicle]
})
