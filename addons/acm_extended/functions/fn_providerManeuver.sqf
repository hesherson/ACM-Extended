/* Is this medic himself compressing, bagging or holding a treatment (a head tilt, a stethoscope)?
 * Another medic's work on the same casualty does not count: until 2026-12-24 it did, and a medic whose pressure or whose
 * treatment ended while somebody else compressed that casualty stayed tied to his kneel.
 * Arguments: 0: medic, 1: casualty (default: none). Returns: <BOOL>. His own machine only. */
params [["_medic", objNull], ["_patient", objNull]];
missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]
|| {_medic getVariable ["ACM_circulation_isPerformingCPR", false]}
|| {_medic getVariable ["ACM_breathing_isUsingBVM", false]}
|| {!isNull _patient && {alive _medic} && {
    (_patient getVariable ["ace_medical_CPR_provider", objNull]) isEqualTo _medic
    || {(_patient getVariable ["ACM_breathing_BVM_provider", objNull]) isEqualTo _medic}
}}
