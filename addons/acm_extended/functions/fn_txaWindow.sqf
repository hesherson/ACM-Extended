/* B399: TXA in the circulation, weighted by when it was first given after injury.
 * TXA only helps if it is started early. In trauma it saves lives given within 3 h of injury and does best within
 * 1 h; started after 3 h it no longer helps. The weight is fixed by the EARLIEST TXA dose still in the system,
 * measured from ACME_hemo_injuredAt (first bleeding of this injury episode, written by updateWoundBloodLoss).
 * Delivery stays circulation dependent: ACE/ACM only count TXA_IV once it has been absorbed.
 * Returns [windowed TXA count 0..2, window 0..1, raw TXA count 0..2].
 */
params ["_patient"];
private _txa = ([_patient, "TXA_IV", false] call ACME_fnc_medicationCountCompat) max 0 min 2;
if (_txa <= 0) exitWith {[0, 1, 0]};

private _first = -1;
{
    if ((_x param [0, ""]) == "TXA_IV") then {
        private _t = (_x param [1, -1]) - (_x param [17, 0, [0]]);
        if (_t isEqualType 0 && {_first < 0 || {_t < _first}}) then {_first = _t;};
    };
} forEach (_patient getVariable ["ace_medical_medications", []]);

private _window = 1;
private _injuredAt = _patient getVariable ["ACME_hemo_injuredAt", -1];
if (_first >= 0 && {_injuredAt >= 0}) then {
    private _delay = (_first - _injuredAt) max 0;
    private _full = missionNamespace getVariable ["ACME_txa_fullWindow", 3600];
    private _late = missionNamespace getVariable ["ACME_txa_lateWindow", 10800];
    private _zero = missionNamespace getVariable ["ACME_txa_zeroWindow", 12600];
    _window = if (_delay <= _late) then {
        linearConversion [_full, _late, _delay, 1, 0.6, true]
    } else {
        linearConversion [_late, _zero, _delay, 0.6, 0, true]
    };
};
[_txa * _window, _window, _txa]
