/*
    ACM Extended AED beat-clock metadata tick.

    v0.9.331 cleanup: this function no longer plays AED HR beeps and no longer
    suppresses ACM_circulation_AED_Pads_LastBeep. ACM owns audible AED beeps.
    The waveform generators may read ACM's LastBeep timestamp for phase anchoring,
    but ACME does not write it.
*/
if !(hasInterface) exitWith {};
if !(missionNamespace getVariable ["ACME_aedBeatClockEnabled", false]) exitWith {};

private _now = CBA_missionTime;
{
    private _patient = _x;
    if (isNull _patient) then { continue; };

    private _padsState = if (!isNil "ACM_circulation_fnc_hasAED") then {
        [_patient, "", 1] call ACM_circulation_fnc_hasAED
    } else {
        _patient getVariable ["ACM_circulation_AED_Placement_Pads", false]
    };
    if (!_padsState) then {
        _patient setVariable ["ACME_AED_BeatClockActive", false, false];
        continue;
    };

    // Engine-dead corpses cannot generate a live monitor rate. Clear any stale display/clock state once.
    if (!alive _patient || {(lifeState _patient) isEqualTo "DEAD"}) then {
        if ((round (_patient getVariable ["ACM_circulation_AED_Pads_Display", 0])) != 0) then {
            [_patient, [["aedPadsDisplay", 0]], true] call ACM_circulation_fnc_setRuntimeState;
        };
        _patient setVariable ["ACME_AED_BeatClockActive", false, false];
        _patient setVariable ["ACME_AED_BeatHR", 0, false];
        continue;
    };

    private _hr = if (!isNil "ACM_circulation_fnc_getEKGHeartRate") then {
        [_patient] call ACM_circulation_fnc_getEKGHeartRate
    } else {
        _patient getVariable ["ace_medical_heartRate", 0]
    };

    if (_hr <= 0) then {
        _patient setVariable ["ACME_AED_BeatClockActive", false, false];
        continue;
    };

    _patient setVariable ["ACME_AED_BeatPeriod", (60 / (_hr max 1)) max 0.18, false];
    _patient setVariable ["ACME_AED_BeatHR", _hr, false];
    _patient setVariable ["ACME_AED_BeatClockActive", true, false];
    _patient setVariable ["ACME_AED_BeatLastTime", _patient getVariable ["ACM_circulation_AED_Pads_LastBeep", _now], false];
} forEach (missionNamespace getVariable ["ACME_clinical_ownedUnits", []]);
