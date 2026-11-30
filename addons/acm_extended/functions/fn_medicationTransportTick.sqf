// Owner vitals tick. Each delayed dose takes four normal-flow seconds to distribute,
// or sixteen seconds of compressions. This is a gameplay transit time.
params ["_patient", "_pending", "_deltaT"];
private _flow = [_patient] call ACME_fnc_medicationTransportFlow;
if (_flow <= 0) exitWith {};
private _now = [true] call ACME_fnc_clinicalClock;
private _retained = [];
private _arrivals = [];
{
    _x params ["_part", "_class", "_total", "_iv", "_delivery", "_remaining", "_givenAt"];
    private _elapsed = (_deltaT min (_now - _givenAt)) max 0;
    private _fraction = (_elapsed * _flow / 4) min _remaining;
    private _left = _remaining - _fraction;
    if (_left < 0.000001) then {_fraction = _remaining; _left = 0;};
    if (_left > 0) then {
        _retained pushBack [_part, _class, _total, _iv, _delivery, _left, _givenAt];
    };
    if (_fraction > 0) then {
        _arrivals pushBack [_patient, _part, _class, _total * _fraction, _iv, true, _delivery,
            [_fraction, _remaining == 1, _now - _givenAt]];
    };
} forEach _pending;
if (_arrivals isEqualTo []) exitWith {};
// Commit before any callback can give another medication synchronously.
_patient setVariable ["ACME_medicationPendingFlow", _retained, true];
{
    _x call ace_medical_treatment_fnc_medicationLocal;
} forEach _arrivals;
