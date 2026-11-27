/* B399: what the wound sees, for the native clot workers.
 *
 * Clots form at the wound and do not need a heartbeat. Whether a fresh clot holds depends on the pressure behind
 * the bleeding: little or none (shock, arrest, CPR) and clots hold easily; full pressure and only smaller wounds
 * seal on their own. In shock the body also breaks clots down as they form (hyperfibrinolysis); TXA blocks that,
 * which is what TXA really does. Clot capacity itself (platelets, dilution, plasma, the lethal triad) stays in
 * ACME_coag_clotStrength, written by ACME_fnc_coagulationTick.
 *
 * Returns [pressure factor 0.3..1, largest wound size pressure lets seal 1..3, fibrinolysis 0..1 after TXA,
 *          TXA stabilisation 0..0.85, MAP mmHg, windowed TXA count 0..2].
 * Cached for one second per patient so a clot attempt and its recursion read the same values.
 */
params ["_patient"];
private _cache = _patient getVariable ["ACME_hemo_cache", []];
if (_cache isNotEqualTo [] && {(CBA_missionTime - (_cache select 0)) < 1}) exitWith {_cache select 1};

private _bp = [_patient] call ace_medical_status_fnc_getBloodPressure;
_bp params [["_dia", 80, [0]], ["_sys", 120, [0]]];
private _map = (_dia + ((_sys - _dia) / 3)) max 0;

private _pressureF = linearConversion [
    missionNamespace getVariable ["ACME_hemo_easyMAP", 40],
    missionNamespace getVariable ["ACME_hemo_hardMAP", 110],
    _map, 1, 0.3, true];
// Wound size is ACE's 1 small, 2 medium, 3 large. Large wounds seal on their own only at permissive-hypotension
// pressures or lower; above that they need packing, pressure or a tourniquet. Medium wounds seal up to 110 mmHg:
// a bleeding casualty compensating normally runs 90-105 (seen in game), only true hypertension stops them.
// Small wounds always can.
private _maxSev = if (_map <= (missionNamespace getVariable ["ACME_hemo_largeSealMAP", 65])) then {3} else {
    [1, 2] select (_map <= (missionNamespace getVariable ["ACME_hemo_mediumSealMAP", 110]))
};

([_patient] call ACME_fnc_txaWindow) params ["_txa"];
private _txaStab = linearConversion [0, 1, _txa, 0, 0.85, true];

// Shock drives fibrinolysis: tissue hypoperfusion (acidosis, which ACME builds while MAP stays low, arrest
// included) and the volume lost. CPR slows the acidosis by restoring some flow.
private _acid = (_patient getVariable ["ACME_circ_State", createHashMap]) getOrDefault ["acidosis", 0];
private _vol = ((_patient getVariable ["ACM_circulation_Blood_Volume", 6])
    + ((_patient getVariable ["ACM_circulation_Plasma_Volume", 0]) * 0.3)
    - (_patient getVariable ["ACM_circulation_Overload_Volume", 0])) min 6 max 0;
private _shockFib = (linearConversion [0.15, 0.7, _acid, 0, 1, true]) max (linearConversion [4.8, 3.2, _vol, 0, 1, true]);
private _fib = _shockFib * (1 - _txaStab);

private _result = [_pressureF, _maxSev, _fib, _txaStab, _map, _txa];
_patient setVariable ["ACME_hemo_cache", [CBA_missionTime, _result]];
_result
