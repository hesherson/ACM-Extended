/* Are both hands of this medic in a longer piece of care, whoever the casualty is? The one list of it. It is read from what
 * runs right now, so nothing has to be cleared when that care ends:
 * - a held treatment (head tilt, stethoscope, blood pressure, surgical airway, bagging);
 * - rolling a casualty over, the recovery position, the head lift;
 * - his own open window: chest seal, thoracostomy, laryngoscope or suction, IV.
 * With exams also: checking the airway, feeling the pulse, watching the breathing.
 * (2026-12-24: pressure on one casualty went on clotting, and a raised IV bag stayed up with its fast flow, while the same
 * medic rolled over or intubated the casualty beside.)
 * Arguments: 0: medic, 1: with exams (default: false). Returns: <BOOL>. His own machine only: the windows are there. */
params [["_medic", objNull], ["_exams", false]];
if (isNull _medic || {!local _medic}) exitWith {false};
if (_medic getVariable ["ACME_rollProviderActive", false]) exitWith {true};
// (a head lift that broke off leaves its flag behind; the one that runs says so every frame, fn_providerStanceOwned.sqf)
if (_medic getVariable ["ACME_headElev_seqActive", false]
    && {(CBA_missionTime - (_medic getVariable ["ACME_headElev_seqLastSeen", -1e6])) <= 1}) exitWith {true};
if (missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]
    && {((missionNamespace getVariable ["ACM_core_ContinuousAction_Controller", []]) param [0, objNull]) isEqualTo _medic}) exitWith {true};
if ((toLowerANSI ((_medic getVariable ["ACME_nativeTreatmentRate", []]) param [3, ""])) in ["recoveryposition", "cancelrecoveryposition"]) exitWith {true};
if (([[86400, "ACME_CS_Medic"], [86500, "ACME_IV_Medic"], [86600, "ACME_Thora_Medic"], [87800, "ACME_laryngo_medic"]] findIf {
    !isNull (findDisplay (_x select 0)) && {(uiNamespace getVariable [_x select 1, objNull]) isEqualTo _medic}
}) >= 0) exitWith {true};
_exams && {
    (_medic getVariable ["ACME_assessment", []]) isNotEqualTo []
    || {uiNamespace getVariable ["ACME_PulseCheckActive", false] && {(uiNamespace getVariable ["ACME_PulseCheckMedic", objNull]) isEqualTo _medic}}
    || {((uiNamespace getVariable ["ACME_RespirationSession", []]) param [1, objNull]) isEqualTo _medic}
}
