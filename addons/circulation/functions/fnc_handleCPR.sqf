#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle CPR being performed on patient (LOCAL)
 *
 * Arguments:
 * 0: Patient <OBJECT>
 * 1: CPR Start Time <NUMBER>
 *
 * Return Value:
 * None
 *
 * Example:
 * [cursorTarget, CBA_missionTime] call ACM_circulation_fnc_handleCPR;
 *
 * Public: No
 */

params ["_patient", "_CPRStartTime", ["_grant", []]];
if (isNull _patient || {!local _patient}) exitWith {};

private _ownerEpoch = _patient getVariable ["ACME_providerLocalityEpoch",0];
private _identity = if (_grant isEqualTo []) then {[]} else {_grant select [0,6]};
private _currentGrant = _patient getVariable ["ACME_resus_cpr",[]];
if (!(_grant isEqualTo []) && {count _currentGrant != 11 || {(_currentGrant select [0,6]) isNotEqualTo _identity}
    || {(_currentGrant select 2) != ([_patient] call ACME_fnc_clinicalEpoch)}}) exitWith {};
private _existing = _patient getVariable [QGVAR(CPR_PFH),-1];
private _worker = _patient getVariable ["ACME_cprClinicalWorker",[]];
private _sameWorker = _existing >= 0 && {count _worker == 3}
    && {(_worker select 0) == _existing} && {(_worker select 1) isEqualTo _identity} && {(_worker select 2) == _ownerEpoch};
// (Review 2026-11-27: the worker that is kept, here, belongs to the episode before when CPR is started again
// inside its 5 s tick, CPR -> bag -> CPR. It reads the start time from the casualty, so the new episode counts
// from its own start.)
_patient setVariable ["ACME_cprWorkerStart", _CPRStartTime, false];
if (_sameWorker || {_grant isEqualTo [] && {_existing >= 0}}) exitWith {};
// A new accepted grant/ownership period cannot wait behind an obsolete clinical PFH.
if (_existing >= 0) then {[_existing] call CBA_fnc_removePerFrameHandler;};

private _PFH = [{
    params ["_args", "_idPFH"];
    _args params ["_patient", "_CPRStartTime", "_grant", "_ownerEpoch"];
    private _captured = _patient getVariable ["ACME_resus_cpr",[]];
    private _grantCurrent = _grant isEqualTo [] || {count _captured == 11 && {count _grant == 11}
        && {(_captured select [0,6]) isEqualTo (_grant select [0,6])}
        && {(_captured select 2) == ([_patient] call ACME_fnc_clinicalEpoch)}};
    if (isNull _patient || {!local _patient} || {!_grantCurrent}
        || {(_patient getVariable ["ACME_providerLocalityEpoch",0]) != _ownerEpoch}) exitWith {
        if ((_patient getVariable [QGVAR(CPR_PFH),-1]) == _idPFH) then {_patient setVariable [QGVAR(CPR_PFH),-1];};
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    private _medic = _patient getVariable [QACEGVAR(medical,CPR_provider), objNull];

    if (!(alive _medic) || {!([_medic] call ACEFUNC(common,isAwake))}) exitWith {
        // Pausing compressions preserves the exact reservation. Keep the dormant worker so a later
        // resume cannot leave a live animation/provider with no clinical ROSC processing.
        private _reserved = _patient getVariable [QGVAR(CPR_Medic),objNull];
        if !([_reserved,_patient] call FUNC(cprSessionValid)) then {
            if ((_patient getVariable [QGVAR(CPR_PFH),-1]) == _idPFH) then {_patient setVariable [QGVAR(CPR_PFH),-1];};
            [_idPFH] call CBA_fnc_removePerFrameHandler;
        };
    };

    // The patient owner can observe a teleport or separation before the provider's
    // stop packet arrives. No active compression effects survive lost contact.
    if !([_medic,_patient] call FUNC(cprSessionValid)) exitWith {
        if ((_patient getVariable [QGVAR(CPR_PFH),-1]) == _idPFH) then {_patient setVariable [QGVAR(CPR_PFH),-1];};
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    private _rhythmState = _patient getVariable [QGVAR(Cardiac_RhythmState), ACM_Rhythm_Sinus];

    if (!(IN_CRDC_ARRST(_patient)) || _rhythmState == ACM_Rhythm_PEA || !(alive _patient)) exitWith {};

    private _bloodVolume = GET_BLOOD_VOLUME(_patient);

    if (_bloodVolume < BLOOD_VOLUME_CLASS_4_HEMORRHAGE) exitWith {};

    private _medicSkill = switch (true) do {
        case (!(missionNamespace getVariable [QGVAR(cprRoleLimits), true])): {0.55};
        case ([_medic, 2] call ACEFUNC(medical_treatment,isMedic)): {0.55}; // Doctor
        case ([_medic, 1] call ACEFUNC(medical_treatment,isMedic)): {0.4}; // Medic
        default {0.2}; // Other
    };

    private _lastCPRTime = _patient getVariable [QGVAR(CPR_StoppedTotal), 0];
    private _lastCPRStoppedTime = _patient getVariable [QGVAR(CPR_StoppedTime), 0];

    private _noFlowTime = CBA_missionTime - _lastCPRStoppedTime;

    private _lastConsistencyEffect = 1.5 min ((linearConversion [65, 120, _lastCPRTime, 0.1, 1, false]) * ((30 / (_noFlowTime max 0.1)))) max 0.5;

    private _CPRTime = CBA_missionTime - (_patient getVariable ["ACME_cprWorkerStart", _CPRStartTime]);
    private _consistencyEffect = 1.2 min _lastConsistencyEffect * (linearConversion [65, 120, _CPRTime, 0.1, 1, false]);
    private _bloodlossEffect = linearConversion [BLOOD_VOLUME_CLASS_4_HEMORRHAGE, BLOOD_VOLUME_CLASS_2_HEMORRHAGE, _bloodVolume, 0, 1, true];

    private _shockEffect = ((120 / (CBA_missionTime - (_patient getVariable [QGVAR(AED_LastShock), -120]))) min 1.7) max 0.8;
    private _rhythmEffect = 1;
    private _medicationEffect = 1;

    private _cardiacMedication = [_patient] call FUNC(getCardiacMedicationEffects);

    private _epinephrine = _cardiacMedication get "epinephrine";
    private _morphine = _cardiacMedication get "morphine";
    private _fentanyl = _cardiacMedication get "fentanyl";
    private _amiodarone = _cardiacMedication get "amiodarone";
    private _lidocaine = _cardiacMedication get "lidocaine";

    switch (_rhythmState) do {
        case ACM_Rhythm_PVT: {
            _rhythmEffect = 0.9 * _shockEffect;
            _medicationEffect = ((1 max ((_epinephrine + _amiodarone + _lidocaine) min 2.2)) - _morphine) - _fentanyl;
        };
        case ACM_Rhythm_VF: {
            _rhythmEffect = 0.85 * _shockEffect;
            _medicationEffect = ((1 max ((_epinephrine + _amiodarone + _lidocaine) min 2.2)) - _morphine) - _fentanyl;
        };
        case ACM_Rhythm_Asystole: {
            _rhythmEffect = 1.2;
            _medicationEffect = ((1 max _epinephrine) - _morphine) - _fentanyl;
        };
    };

    // Use the same provider capacity as EtCO2. Do not apply its training
    // factor or first-minute ramp twice: this worker has its own equivalents.
    private _capacity = if (missionNamespace getVariable [QGVAR(cprFatigueEnabled), true]) then {
        _medic getVariable [QGVAR(cprCapacity), 1]
    } else {1};
    private _chance = (_medicSkill * _capacity * GVAR(CPREffectiveness) * _bloodlossEffect * _consistencyEffect * _rhythmEffect * _medicationEffect) max 0;

    if (_chance > 0.1 && {random 1 < _chance}) then {
        if (_rhythmState == 1) then {
            private _newRhythm = [ACM_Rhythm_VF,ACM_Rhythm_PVT] select (random 1 < 0.5);

            _patient setVariable [QGVAR(Cardiac_RhythmState), _newRhythm, true];
        } else {
            [QGVAR(attemptROSC), _patient] call CBA_fnc_localEvent;
        };
    };
}, 5, [_patient, _CPRStartTime, _grant, _ownerEpoch]] call CBA_fnc_addPerFrameHandler;

_patient setVariable [QGVAR(CPR_PFH), _PFH];
_patient setVariable ["ACME_cprClinicalWorker",[_PFH,_identity,_ownerEpoch],false];
