/*
 * Server: a strapped casualty went into a vehicle. The SKED is stowed with them (deleted here, made again
 * round them when they are unloaded); the squeezed HPMK-I shell stays on.
 * Arguments: 0: casualty.
 */
params ["_patient"];
if (!isServer || {isNull objectParent _patient}) exitWith {};
private _litter = _patient getVariable ["acme_sked_litter", objNull];
if (isNull _litter) exitWith {};
if ([_litter] call acme_sked_fnc_isFieldCot) exitWith {
    _litter setVariable ["acme_sked_patient",objNull,true];
    _patient setVariable ["acme_sked_litter",nil,true];
    [_patient] call acme_sked_fnc_srvDragOn;
    [_patient,"cotSeatGear",[_patient]] call acme_sked_fnc_sendLocal;
};
// B451: his Talon's IV pole goes with the litter: how high it stood and which bags hung on it is kept for the ride
// (fn_srvRestore.sqf; on the server only, it does both). A set that is staged on it rides along in the vehicle.
private _pole = _litter getVariable ["acme_talon_pole", objNull];
private _was = [];
if (!isNull _pole) then {
    private _lines = ((_pole getVariable ["ACME_ivStand_seatLines", []]) select {diag_tickTime - (_x select 2) < 10}) apply {_x select [0, 2]};
    {
        _x params ["_stand", "", "_whose", "", ["_part", ""], ["_line", []]];
        if (_stand isEqualTo _pole && {_whose isEqualTo _patient}) then {_lines pushBackUnique [_part, _line];};
    } forEach (missionNamespace getVariable ["ACME_ivStand_hung", []]);
    _was = [_pole getVariable ["acme_talon_step", 27], _lines];
    private _holder = _pole getVariable ["ACME_ivStand_holder", objNull];
    // (a vehicle without an inventory would swallow it: then it is laid on the ground as before)
    if (!isNull _holder && {maxLoad objectParent _patient > 0}) then {_holder setVariable ["ACME_ivStand_rideIn", objectParent _patient];};
};
_patient setVariable ["acme_sked_stowedPole", _was];
[_litter, true] call acme_sked_fnc_srvRelease;
deleteVehicle _litter;
