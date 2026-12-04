// The server creates/deletes each global hiss exactly once. Handles never depend on a listener.
params ["_patient", "_flow", ["_bvm", false]];
if (!isServer || {isNull _patient}) exitWith {};
private _key = netId _patient;
private _entry = ACME_nrb_soundRegistry getOrDefault [_key, [_patient, objNull, CBA_missionTime]];
private _source = _entry select 1;
private _nrbFlow = if (_bvm) then {_entry param [3,false]} else {_flow};
private _bvmFlow = if (_bvm) then {_flow} else {
    _patient getVariable ["ACM_breathing_BVM_ConnectedOxygen",false]
        && {!isNull (_patient getVariable ["ACM_breathing_BVM_provider",objNull])}
};
if (!(_nrbFlow || _bvmFlow) || {!alive _patient}) exitWith {
    if (!isNull _source) then { deleteVehicle _source; };
    ACME_nrb_soundRegistry deleteAt _key;
    _patient setVariable ["ACME_nrb_sfxSource", objNull, true];
};
if (isNull _source) then {
    _source = createSoundSource ["ACM_NRB_SoundSource", getPosATL _patient, [], 0];
    if (!isNull _source) then { _source attachTo [_patient, [0.010, 0.032, -0.072], "pilot", true]; };
    _patient setVariable ["ACME_nrb_sfxSource", _source, true];
};
ACME_nrb_soundRegistry set [_key, [_patient, _source, CBA_missionTime, _nrbFlow]];
