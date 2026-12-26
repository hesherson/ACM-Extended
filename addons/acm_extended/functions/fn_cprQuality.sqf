/* B452: how good the chest compressions on a casualty are: 0 (nobody compresses) to 1.
   [casualty] -> 0..1

   Made of what the mod already knows about compressions, all of it known on every machine, so every screen shows the
   same number: who compresses (the three classes ACM's own chance of a return of circulation uses), and for how long
   they have gone on (the first minute builds up). The EtCO2 reads it (fnc_getEtCO2.sqf of the breathing addon).
   Nothing is kept and nothing is sent.
   Numbers: ACME_cpr_qualitySkill [other, medic, doctor] = [0.55, 0.8, 1]
            ACME_cpr_qualityBuild [share at the start, seconds to the full share] = [0.5, 60] */
params ["_patient"];
private _medic = _patient getVariable ["ace_medical_CPR_provider", objNull];
if (isNull _medic || {!alive _medic} || {_medic getVariable ["ACE_isUnconscious", false]}) exitWith {0};
(missionNamespace getVariable ["ACME_cpr_qualitySkill", [0.55, 0.8, 1]]) params [["_other", 0.55, [0]], ["_trained", 0.8, [0]], ["_doctor", 1, [0]]];
private _skill = switch (true) do {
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
((_skill * _build) max 0) min 1
