// pressor-driven MAP support for the CPP, held back by missing volume.
// in a casualty who lacks volume a pressor does less, and at the bottom nothing, so the lesson stays: volume first.
// _requestedDelta is the MAP rise the pressor would give with enough volume.
// returns [the MAP rise to apply, true when nothing of it is left, the share the volume lets through (0..1)].
// B452: the share fades with the volume (ACME_fnc_tbiVolumeFraction). Before, it was all or nothing at 5.1 L of red cells.
params ["_patient", ["_requestedDelta", 0]];
if (isNull _patient) exitWith {[0, true, 0]};

private _fraction = [_patient] call ACME_fnc_tbiVolumeFraction;
if (_fraction < 1) then {
    // the pressor squeezes a tank that is partly empty. an optional penalty models the worsened perfusion and lactate,
    // in proportion to what is missing. it is off by default, so set it above 0.
    private _penalty = (missionNamespace getVariable ["ACME_tbi_pressorOnEmptyPenalty", 0]) * (1 - _fraction);  // todo[ref]
    if (_penalty > 0) then {
        private _state = [_patient] call ACME_fnc_tbiStateRead;
        if (count _state > 0) then {
            _state set ["severity", ((_state getOrDefault ["severity", 0.5]) + _penalty) min 1];
            [_patient, _state] call ACME_fnc_tbiStateCommit;
        };
    };
};

// capped, so that a pressor cannot stand in for the rest of the resuscitation.
private _cap = missionNamespace getVariable ["ACME_tbi_pressorMAPcap", 25];  // todo[ref]
[(_requestedDelta min _cap) * _fraction, _fraction <= 0, _fraction]
