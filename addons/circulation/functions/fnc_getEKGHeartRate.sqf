#include "..\script_component.hpp"
/*
 * Author: Blue / ACM Extended
 * Read the electrical heart rate used by LifePak and Tempus.
 *
 * This accessor is intentionally side-effect free.  fnc_updateEKGHeartRate is
 * the single writer for the cached electrical rate, so the beep scheduler,
 * numeric display and waveform renderer cannot each advance the same value in
 * one frame.
 */
params ["_patient", ["_rhythm", -999], ["_requireSample", false]];

if (isNull _patient || {!alive _patient}) exitWith {0};

// updateHeartRate has already integrated the rhythm target, modifiers and pacing.
// The pulse-perfusion profile applies any deficit separately during palpation.
private _hr = GET_HEART_RATE(_patient);
if (!(_hr isEqualType 0) || {!finite _hr}) then {_hr = 0;};
_hr = _hr max 0;

private _compressing = alive (_patient getVariable [QACEGVAR(medical,CPR_provider), objNull]);
if (!_compressing && {[_patient] call FUNC(recentAEDShock)}) exitWith {0};
private _capture = _patient getVariable ["acme_tempusls_capture", false];
if (_rhythm == -999) then {_rhythm = [_patient] call ACME_fnc_rhythmGet;};

private _remote = isMultiplayer && {!local _patient};
private _sample = if (_remote) then {
    [_patient, _rhythm, _compressing, _capture] call FUNC(getEKGSample)
} else {[]};
if (_sample isNotEqualTo []) exitWith {_sample select 0};
// Debug can show a pending value instead of presenting an unsampled
// VF/PVT/PEA seed or the previous monitored rhythm as a measurement.
if (_remote && {_requireSample} && {
    (_rhythm in [ACM_Rhythm_VF, ACM_Rhythm_PVT, ACM_Rhythm_PEA] && {!_compressing && !_capture})
    || {private _sent = (_patient getVariable ["ACME_ECG_sample", []]) param [1,-10]; abs (serverTime - _sent) <= 5}
}) exitWith {-1};
if (_compressing || {_capture}) exitWith {_hr};

// Only after torsades has progressed to arrest does ACE lose the ventricular
// rate. Keep the independent torsades spindle running through native PVT.
if (_rhythm == 102 && {_patient getVariable ["ace_medical_inCardiacArrest", false]}) exitWith {
    private _rate = _patient getVariable ["ACME_rhythm_targetHR", 0];
    if (!(_rate isEqualType 0) || {!finite _rate} || {_rate <= 0}) then {
        _rate = missionNamespace getVariable ["ACME_rhythm_torsadesHR", 210];
    };
    _rate
};

switch (_rhythm) do {
    case ACM_Rhythm_Asystole: {0};
    case ACM_Rhythm_VF;
    case ACM_Rhythm_PVT;
    case ACM_Rhythm_PEA: {
        private _cached = if (_remote) then {-1} else {_patient getVariable [QGVAR(CardiacArrest_EKG_HR), -1]};
        private _cachedRhythm = _patient getVariable ["ACME_AED_ElectricalRateRhythm", -999];
        // A rhythm transition may be observed by the display one frame before the AED rate-writer PFH runs.
        // Never expose the prior rhythm's cached number during that handoff.
        if (_cachedRhythm != _rhythm || {!(_cached isEqualType 0)} || {!finite _cached} || {_cached < 0}) then {
            switch (_rhythm) do {
                case ACM_Rhythm_VF: {170};
                case ACM_Rhythm_PVT: {220};
                default {
                    private _seed = _patient getVariable ["ACME_peaElectricalHR", 80];
                    if (!(_seed isEqualType 0) || {!finite _seed}) then {_seed = 80;};
                    (_seed max 60) min 100
                };
            }
        } else {
            _cached
        }
    };
    default {_hr};
}
