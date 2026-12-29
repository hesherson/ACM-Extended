#include "..\script_component.hpp"
// Read the owner's atomic ECG snapshot. ACE replicates the physiological
// heart rate separately and less frequently. Never write this into ACE.
params ["_patient", "_rhythm", "_compressing", "_capture"];
private _sample = _patient getVariable ["ACME_ECG_sample", []];
if !(_sample isEqualType [] && {count _sample == 5}) exitWith {[]};
_sample params ["_rate", "_sent", "_state", "", "_clock"];
if (!(_rate isEqualType 0) || {!finite _rate} || {_rate < 0}
    || {!(_sent isEqualType 0)} || {!finite _sent}
    || {serverTime < _sent - 1} || {serverTime > _sent + 5}
    || {_state isNotEqualTo ([_patient, _rhythm, _compressing, _capture, false] call FUNC(ekgSampleState))}) exitWith {[]};
// Convert the shared beat epoch to the viewer's sweep clock. Never mutate
// the array stored on the patient (also used by other open monitors).
if !(_clock isEqualType [] && {count _clock == 4}) exitWith {[_rate, []]};
private _localClock = +_clock;
_localClock set [0, CBA_missionTime + ((_clock select 0) - serverTime)];
[_rate, _localClock]
