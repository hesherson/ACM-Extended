// Read-only. Without a site, cap pressure-derived patency by circulating volume.
// With a limb site, ivSiteDifficulty already applied that cap before the BOA.
// Returns [depletion, arrest, mechanical bpm, phase (-1 if unsynced), class].
params [["_patient", objNull, [objNull]], ["_patency", 1, [0]],
    ["_bp", "", [""]], ["_site", "", ["", 0]], ["_syncBeat", true, [true]]];
if (isNull _patient || {!alive _patient}) exitWith {[1, false, 0, -1, 0]};
private _number = {
    params ["_key", "_default"];
    private _n = _patient getVariable [_key, _default];
    if (isNil "_n" || {!(_n isEqualType 0)} || {!finite _n}) exitWith {_default};
    _n
};

// ACE may report the compression rate during CPR. The arrest flag and the
// native rhythm can arrive separately, so either one can rule out pulsation.
// Rhythm 4 is perfusing VT. Mature torsades can precede the native PVT event.
private _arrest = (_patient getVariable ["ace_medical_inCardiacArrest", false]) isEqualTo true
    || {(_patient getVariable ["ACM_circulation_Cardiac_RhythmState", 0]) in [1, 2, 3, 5]}
    || {(_patient getVariable ["ACME_rhythm_active", 0]) isEqualTo 102 && {
        (_patient getVariable ["ACME_rhythm_torsadesNonPerfusing", false]) isEqualTo true
        || {(["ACME_rhythm_torsadesPerfusion", 1] call _number) <= 0.001}
    }};
if (_arrest) exitWith {[1, true, 0, -1, 5]};

// Use total circulating volume, including admitted fluids. The fallback
// matches ACME_TOTAL_CIRC_VOLUME when only the compartment values are present.
private _volume = ["ace_medical_bloodVolume", -1] call _number;
if (_volume < 0) then {_volume = ["ACME_circulatingVolume", -1] call _number;};
if (_volume < 0) then {
    _volume = ((["ACM_circulation_Blood_Volume", 6] call _number) max 0)
        + ((["ACM_circulation_Plasma_Volume", 0] call _number) max 0)
        + ((["ACM_circulation_Saline_Volume", 0] call _number) max 0);
};
// handleUnitVitals publishes the class at each transition, independently of
// the slower numeric vital updates. Mirror its strict cutoffs and 50 mL
// deadband when a casualty does not yet have a valid class on this client.
private _class = ["ace_medical_hemorrhage", -1] call _number;
if !(_class in [0, 1, 2, 3, 4]) then {
    _class = switch (true) do {
        case (_volume < 3.60): {4};
        case (_volume < 4.20): {3};
        case (_volume < 5.10): {2};
        case (_volume < 5.95): {1};
        default {0};
    };
};

// A new class can arrive before the corresponding volume. Limit the stale
// value to the highest possible volume in that class, then mirror cardiac
// output's 3 to 6 L preload range. The BOA only distends a local target.
_volume = _volume min ([6, 5.95, 5.10, 4.20, 3.60] select _class);
if (!finite _patency) then {_patency = 1;};
private _limbSite = (toLower _bp) in ["leftarm","rightarm","leftleg","rightleg"]
    && {_site in ["upper","middle","lower",0,1,2]};
private _depletion = (1 - _patency) max 0 min 1;
if (!_limbSite) then {_depletion = (_depletion max ((6 - _volume) / 3)) min 1;};
private _bpm = round (((["ace_medical_heartRate", 0] call _number) max 0) min 240);
if (_volume <= 3 || {!((_patient getVariable ["ACM_circulation_CirculationState", true]) isEqualTo true)}) then {
    _bpm = 0;
};
if (_bpm == 0 || {!_syncBeat}) exitWith {[_depletion, false, _bpm, -1, _class]};

// Borrow the ECG beat epoch only when the patient has a mechanical pulse.
// The monitor clock is optional. Never start a monitor or write a new beat.
private _phase = -1;
if (local _patient) then {
    private _beat = ["ACM_circulation_AED_Pads_LastBeep", -1] call _number;
    if (_beat >= 0 && {!isNil "CBA_missionTime"}) then {
        private _rr = ["ACME_AED_NextRR", 60 / _bpm] call _number;
        private _age = CBA_missionTime - _beat;
        private _source = ["ACME_AED_ClockRhythm", -1] call _number;
        if (_rr > 0 && {_age >= 0} && {_age < _rr}
            && {_source < 0 || {_source == ([_patient] call ACME_fnc_rhythmGet)}}) then {
            _phase = _age / _rr;
        };
    };
} else {
    // The native accessor rejects expired, wrong-rhythm and CPR samples,
    // and translates the owner's epoch to this client's mission clock.
    if (!isNil "ACM_circulation_fnc_getEKGSample" && {!isNil "ACME_fnc_tempusBeatPlan"}) then {
        private _rhythm = [_patient] call ACME_fnc_rhythmGet;
        private _capture = _patient getVariable ["acme_tempusls_capture", false];
        private _sample = [_patient, _rhythm, false, _capture] call ACM_circulation_fnc_getEKGSample;
        if (count _sample == 2 && {(_sample select 0) > 0} && {(_sample select 0) <= 300}
            && {count (_sample select 1) == 4}) then {
            private _clock = _sample select 1;
            if ((_clock findIf {!(_x isEqualType 0) || {!finite _x}}) < 0 && {(_clock select 2) > 0}) then {
                private _now = CBA_missionTime;
                private _plan = [_now, _now, 60 / (_sample select 0), _rhythm, _clock] call ACME_fnc_tempusBeatPlan;
                (_plan select 0) params ["_beat", "", "_rr"];
                if (_now >= _beat && {_rr > 0}) then {_phase = ((_now - _beat) / _rr) min 1;};
            };
        };
    };
};
[_depletion, false, _bpm, _phase, _class]
