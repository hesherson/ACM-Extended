/* B399: rebleeding when pressure rises.
 *
 * A clot that formed at low pressure can fail when pressure comes back quickly: a fluid bolus, blood, pressors or
 * return of a pulse ("popping the clot"). The clot tracks the pressure it has held: it follows falls at once and
 * adapts to rises slowly (ACME_hemo_adaptPerSec), so a slow rise is tolerated and a fast one is dangerous.
 * Fresh clots are the weakest; risk falls over ACME_hemo_matureSecs. TXA stabilisation cuts the risk, shock
 * fibrinolysis raises it, and weak clot strength raises it. A failure reopens part of ONE clotted wound through
 * ACME_fnc_popClots and shares its casualty-wide cooldown. Physical dressings are never touched.
 *
 * Runs on the patient's owner every 2 s while any clotted wound exists. Idempotent start.
 */
params ["_patient"];
if (isNull _patient || {!local _patient} || {!alive _patient}) exitWith {};
if ((_patient getVariable ["ACME_hemo_rebleedPFH", -1]) >= 0) exitWith {};

private _id = [{
    params ["_patient", "_idPFH"];
    private _stop = {
        if (!isNull _patient) then {
            _patient setVariable ["ACME_hemo_rebleedPFH", -1];
            _patient setVariable ["ACME_hemo_clotMAP", -1];
        };
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };
    if (isNull _patient || {!alive _patient}) exitWith {call _stop};
    // B400: hand the watch to the new owner rather than letting it lapse until the next wound update there.
    if (!local _patient) exitWith {call _stop; ["ACME_hemo_resumeLoops", [_patient], _patient] call CBA_fnc_targetEvent;};
    private _clotted = _patient getVariable ["ACM_damage_ClottedWounds", createHashMap];
    if (!(_clotted isEqualType createHashMap) || {((values _clotted) findIf {_x isNotEqualTo []}) < 0}) exitWith {call _stop};

    ([_patient] call ACME_fnc_hemostasis) params ["", "", "_fib", "_txaStab", "_map"];
    private _ref = _patient getVariable ["ACME_hemo_clotMAP", -1];
    if (_ref < 0 || {_map < _ref}) then {
        _ref = _map;
    } else {
        _ref = (_ref + (2 * (missionNamespace getVariable ["ACME_hemo_adaptPerSec", 0.5]))) min _map;
    };
    _patient setVariable ["ACME_hemo_clotMAP", _ref];

    private _rise = _map - _ref;
    private _threshold = missionNamespace getVariable ["ACME_hemo_riseThreshold", 15];
    if (_rise <= _threshold) exitWith {};
    if (serverTime < (_patient getVariable ["ACME_clotPop_nextServer", -1])) exitWith {};

    private _age = (CBA_missionTime - (_patient getVariable ["ACME_hemo_lastClotAt", CBA_missionTime])) max 0;
    private _maturity = linearConversion [0, missionNamespace getVariable ["ACME_hemo_matureSecs", 1800], _age, 1, 0.25, true];
    private _strength = (_patient getVariable ["ACME_coag_clotStrength", 1]) max 0.08 min 1.15;
    private _weak = linearConversion [1.15, 0.2, _strength, 0.5, 1.5, true];
    private _chance = (missionNamespace getVariable ["ACME_hemo_rebleedPer2s", 0.04])
        * (((_rise - _threshold) / 30) min 1.5) * _weak * _maturity * (1 - (0.8 * _txaStab)) * (1 + _fib);
    if (random 1 >= _chance) exitWith {};

    _patient setVariable ["ACME_clotPop_nextServer", serverTime + (missionNamespace getVariable ["ACME_hemo_rebleedCooldown", 45]), true];
    [_patient, missionNamespace getVariable ["ACME_hemo_rebleedFraction", 0.25]] call ACME_fnc_popClots;
}, 2, _patient] call CBA_fnc_addPerFrameHandler;

_patient setVariable ["ACME_hemo_rebleedPFH", _id];
