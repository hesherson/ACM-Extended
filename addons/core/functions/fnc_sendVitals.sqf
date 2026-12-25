#include "..\script_component.hpp"
/*
 * Sends a casualty's vital signs and volumes to every machine as this one has them now.
 * They are counted every second on the machine he is local to, but sent only every 10 to 20 s (fnc_handleUnitVitals).
 * When he goes over to another machine (a group with a new leader, a medic who takes hold of him, Zeus), that machine
 * counted on from what was sent last: what he had bled, or been given, since then was undone, and his pulse jumped
 * (measured 2026-12-24: 110 to 78 in 0.2 s). The machine that loses him sends its numbers once, before the new owner
 * counts for the first time (a second after he gets him: fn_ownerInit.sqf).
 * Nothing is sent for someone who is well: a group of soldiers that changes hands costs no traffic.
 * (A machine that leaves the game can send nothing any more: there the new owner still goes on from what was sent last.)
 *
 * Arguments: 0: patient <OBJECT>
 * Returns: whether they were sent <BOOL>
 * Example: [cursorTarget] call ACM_core_fnc_sendVitals
 */
params [["_patient", objNull, [objNull]]];
if (isNull _patient || {!alive _patient}) exitWith {false};
// (this machine has not counted for him lately: what it has is no newer than what the others have)
if (CBA_missionTime - (_patient getVariable [QACEGVAR(medical_vitals,lastTimeUpdated), -100]) > 10) exitWith {false};
if !(IS_UNCONSCIOUS(_patient) || {IN_CRDC_ARRST(_patient)}
    || {GET_BLOOD_VOLUME(_patient) < 5.95}
    || {GET_OXYGEN(_patient) < 95}
    || {(_patient getVariable [VAR_PAIN, 0]) > 0}
    || {(_patient getVariable [VAR_MEDICATIONS, []]) isNotEqualTo []}
    || {count (_patient getVariable [QEGVAR(circulation,IV_Bags), createHashMap]) > 0}) exitWith {false};
{
    private _value = _patient getVariable _x;
    if (!isNil "_value") then {_patient setVariable [_x, _value, true];};
} forEach [
    VAR_BLOOD_VOL, VAR_HEART_RATE, VAR_BLOOD_PRESS, VAR_SPO2, VAR_PERIPH_RES, VAR_PAIN_SUPP, VAR_PAIN,
    QEGVAR(circulation,Blood_Volume), QEGVAR(circulation,Plasma_Volume), QEGVAR(circulation,Saline_Volume),
    QEGVAR(circulation,Platelet_Count), QEGVAR(circulation,Calcium_Count), QEGVAR(circulation,Overload_Volume),
    QEGVAR(circulation,TransfusedBlood_Volume), QEGVAR(circulation,HemolyticReaction_Volume),
    QEGVAR(circulation,HemolyticReaction_Severity), QEGVAR(circulation,IV_Bags_FreshBloodEffect),
    QEGVAR(breathing,RespirationRate), QEGVAR(breathing,Hemothorax_Fluid),
    "ACME_circulatingVolume", "ACME_resp_neuralRR", "ACME_hypo_temp",
    "ACME_circ_salineGivenMl", "ACME_medicationDriveQueue", "ACME_vent_fightHRAdjust", "ACME_vent_fightResistAdjust"
];
// The list of drugs only while samples of a drip wait to be sent (fnc_sendMedications): everything else is in it already,
// and a push that reaches the new owner in this moment is not written over.
if (_patient getVariable [QGVAR(MedicationsWait), false]) then {
    _patient setVariable [QGVAR(MedicationsWait), false];
    {
        private _value = _patient getVariable _x;
        if (!isNil "_value") then {_patient setVariable [_x, _value, true];};
    } forEach [VAR_MEDICATIONS, "ACME_medicationAdmitted", "ACME_medicationGenerations"];
};
// (what a drip has brought into his blood: only the drugs he has had)
{
    private _level = _patient getVariable [_x, 0];
    if (_level > 0) then {_patient setVariable [_x, _level, true];};
} forEach ((keys (missionNamespace getVariable ["ACME_infusion_pk", createHashMap])) apply {format ["ACME_serum_%1", _x]});
true
