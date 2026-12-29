params ["_u", ["_sampleECG", false]];
if (isNull _u) exitWith {[]};
private _temp = _u getVariable ["ACME_hypo_temp", 37];
if (!alive _u) exitWith {[0, 0, 1, 0, 0, -1, 0, 0, _temp]};
private _hr = _u getVariable ["ace_medical_heartRate", 80];
// Only the local powered feed samples. A viewer can only read the last sample.
private _ehr = switch (true) do {
	case (_sampleECG && {local _u} && {!isNil "ACM_circulation_fnc_updateEKGHeartRate"}): {[_u] call ACM_circulation_fnc_updateEKGHeartRate};
	case (!isNil "ACM_circulation_fnc_getEKGHeartRate"): {[_u] call ACM_circulation_fnc_getEKGHeartRate};
	default {_hr};
};
private _rh = if (isNil "ACME_fnc_rhythmGet") then {
	_u getVariable ["ACM_circulation_Cardiac_RhythmState", [0, 1] select (_u getVariable ["ace_medical_inCardiacArrest", false])]
} else {
	[_u] call ACME_fnc_rhythmGet
};
private _bp = [_u] call ace_medical_status_fnc_getBloodPressure;
private _spo2 = if (isNil "ACM_breathing_fnc_getSpO2") then { _u getVariable ["ace_medical_spo2", 99] } else { [_u] call ACM_breathing_fnc_getSpO2 };
// The probe is on the right hand. Without a pulse there (systolic under 80, or a tourniquet on that arm) it reads nothing,
// which is not a saturation of 0: the screen shows ---, as the LifePak and the clip oximeter do. -1 stands for no reading.
if (_spo2 < 1 || {((_u getVariable ["ace_medical_tourniquets", [0, 0, 0, 0, 0, 0]]) select 3) > 0}) then { _spo2 = -1 };
private _rr = _u getVariable ["ACM_breathing_RespirationRate", 18];
private _co2 = if (isNil "ACM_breathing_fnc_getEtCO2") then { -1 } else { [_u] call ACM_breathing_fnc_getEtCO2 };
[round _hr, round _ehr, _rh, round (_bp select 1), round (_bp select 0), round _spo2, round _rr, round _co2, _temp]
