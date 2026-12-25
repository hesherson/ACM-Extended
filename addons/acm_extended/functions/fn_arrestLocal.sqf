/* Native arrest transition on the patient owner. ACM's reversible-cause priority remains authoritative. */
params ["_patient", ["_rhythm", 5], ["_epoch", -1]];
if (isNull _patient) exitWith {};
if (_epoch < 0) then {_epoch = [_patient] call ACME_fnc_clinicalEpoch;};
if (!local _patient) exitWith {[_patient, "arrest", [_patient, _rhythm, _epoch]] call ACME_fnc_ownerDispatch;};
if (!alive _patient || {_epoch != ([_patient] call ACME_fnc_clinicalEpoch)} || {!(_rhythm in [1,2,3,5])}) exitWith {};
if (_rhythm == 5) then {
    private _brady = (random 1) < (missionNamespace getVariable ["ACME_peaBradyChance", 0]);
    private _peaHR = if (_brady) then {
        round (random [
            missionNamespace getVariable ["ACME_peaBradyMinHR", 60],
            missionNamespace getVariable ["ACME_peaBradyModeHR", 72],
            missionNamespace getVariable ["ACME_peaBradyMaxHR", 86]
        ])
    } else {
        round (random [
            missionNamespace getVariable ["ACME_peaNormalMinHR", 60],
            missionNamespace getVariable ["ACME_peaNormalModeHR", 80],
            missionNamespace getVariable ["ACME_peaNormalMaxHR", 100]
        ])
    };
    _patient setVariable ["ACME_peaElectricalHR", _peaHR, true];
    _patient setVariable ["ACME_peaElectricalStart", CBA_missionTime, true];
};
// (an arrest that is already running gets the rhythm directly, below: as a request it stayed, outlived the arrest, and
// kept low pressure from ever becoming critical again, or sent the next arrest straight into asystole)
[_patient, [_rhythm, 0] select (_patient getVariable ["ace_medical_inCardiacArrest", false])] call ACM_circulation_fnc_setCardiacArrestTargetRhythm;
_patient setVariable ["ACME_nativeRequestedRhythm", _rhythm, false];
if (_patient getVariable ["ace_medical_inCardiacArrest", false]) exitWith {
    [_patient] call ACM_circulation_fnc_updateCirculationState;
    if (_rhythm != 1 && {!(_patient getVariable ["ACM_circulation_CirculationState", true])}) then {_rhythm = 5;};
    [_patient, [["cardiacRhythmState", _rhythm]], true] call ACM_circulation_fnc_setRuntimeState;
    _patient setVariable ["ACME_nativeRequestedRhythm", nil, false];
};
if (([_patient] call ACME_fnc_rhythmNative) in [1,2,3,5]) then {[_patient, [["cardiacRhythmState", 0]], false] call ACM_circulation_fnc_setRuntimeState;};
// An early raw-asystole write would short-circuit ACM's onCardiacArrest initialization.
["ace_medical_FatalVitals", _patient] call CBA_fnc_localEvent;
_patient setVariable ["ACME_nativeRequestedRhythm", nil, false];
