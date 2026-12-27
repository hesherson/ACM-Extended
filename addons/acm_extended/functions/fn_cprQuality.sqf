/* How good the chest compressions on a casualty are: 0 to 1.
   [casualty] -> 0..1

   The provider publishes remaining capacity. Read it here without sampling
   the observer's stamina or advancing fatigue on each monitor query.
   Numbers: ACME_cpr_qualitySkill [other, medic, doctor] = [0.55, 0.8, 1]
            ACME_cpr_qualityBuild [share at the start, seconds to the full share] = [0.5, 60] */
params ["_patient"];
private _medic = _patient getVariable ["ace_medical_CPR_provider", objNull];
if (isNull _medic || {!alive _medic} || {_medic getVariable ["ACE_isUnconscious", false]}) exitWith {0};
(missionNamespace getVariable ["ACME_cpr_qualitySkill", [0.55, 0.8, 1]]) params [["_other", 0.55, [0]], ["_trained", 0.8, [0]], ["_doctor", 1, [0]]];
private _skill = switch (true) do {
    case (!(missionNamespace getVariable ["ACM_circulation_cprRoleLimits", true])): {_doctor};
    case ([_medic, 2] call ace_medical_treatment_fnc_isMedic): {_doctor};
    case ([_medic, 1] call ace_medical_treatment_fnc_isMedic): {_trained};
    default {_other};
};
(missionNamespace getVariable ["ACME_cpr_qualityBuild", [0.5, 60]]) params [["_first", 0.5, [0]], ["_seconds", 60, [0]]];
// Since when: the session of these compressions, which the casualty's machine tells everybody (ACME_fnc_resusCommit).
// Compressions without one (an AI medic) count as going on for long.
private _row = _patient getVariable ["ACME_resus_cpr", []];
private _since = -1;
if (_row isEqualType [] && {count _row == 11} && {(_row select 0) isEqualTo _medic} && {(_row select 8) isEqualType 0}) then {_since = _row select 8;};
private _build = if (_since < 0) then {1} else {linearConversion [0, _seconds max 1, CBA_missionTime - _since, _first, 1, true]};
private _scale = missionNamespace getVariable ["ACM_circulation_cprQualityMultiplier", 1];
private _quality = ((_skill * _build * _scale) max 0) min 1;
if (missionNamespace getVariable ["ACM_circulation_cprFatigueEnabled", true]) then {
    _quality = _quality * (_medic getVariable ["ACM_circulation_cprCapacity", 1]);
};
// Floor the final reading, without exceeding this provider's fully built quality.
private _minimum = missionNamespace getVariable ["ACM_circulation_cprQualityFloor", 0.5];
_quality max (_minimum min (_skill * _scale) min 1)
