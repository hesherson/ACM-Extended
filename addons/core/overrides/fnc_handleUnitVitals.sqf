#include "\x\ACM\addons\core\script_component.hpp"
/*
 * Author: Glowbal
 * Updates the vitals. Called from the statemachine's onState functions.
 *
 * Arguments:
 * 0: The Unit <OBJECT>
 *
 * Return Value:
 * Update Ran (at least 1 second between runs) <BOOL>
 *
 * Example:
 * [player] call ace_medical_vitals_fnc_handleUnitVitals
 *
 * Public: No
 */

params ["_unit"];

private _lastTimeUpdated = _unit getVariable [QACEGVAR(medical_vitals,lastTimeUpdated), 0];
private _acmeBinding = "NA3:handleUnitVitals";
private _acmeReconcile = "B106:vasoconstrictionPersist";
if (!local _unit) exitWith {false};
private _elapsed = (CBA_missionTime - _lastTimeUpdated) max 0;
private _deltaT = _elapsed min 5;
if (_deltaT < 1) exitWith { false }; // state machines could be calling this very rapidly depending on number of local units

// (a unit seen for the first time has no last time: that is no delay)
if (_elapsed > 7 && {_lastTimeUpdated > 0} && (GVAR(NextWarningTime) < CBA_missionTime)) then {
    GVAR(NextWarningTime) = CBA_missionTime + 600;
    WARNING_1("VITALS TIME BETWEEN SYNC IS LONG (%1s)",_elapsed);
};

private _acmePerf = missionNamespace getVariable ["ACME_performance_enabled", false];
private _acmePerfGeneration = if (_acmePerf) then {(missionNamespace getVariable ["ACME_performance_state", createHashMap]) get "generation"} else {-1};
private _acmePerfStart = if (_acmePerf) then {diag_tickTime} else {0};
BEGIN_COUNTER(Vitals);

_unit setVariable [QACEGVAR(medical_vitals,lastTimeUpdated), CBA_missionTime];
private _lastTimeValuesSynced = _unit getVariable [QACEGVAR(medical_vitals,lastMomentValuesSynced), 0];
private _syncValues = (CBA_missionTime - _lastTimeValuesSynced) >= (10 + floor(random 10));

if (_syncValues) then {
    _unit setVariable [QACEGVAR(medical_vitals,lastMomentValuesSynced), CBA_missionTime];
};

private _bloodVolume = ([_unit, _deltaT, _syncValues] call EFUNC(circulation,getBloodVolumeChange));
_bloodVolume = 0 max _bloodVolume min DEFAULT_BLOOD_VOLUME;

// (this and the other vital signs are kept here only; what changed goes out below, FUNC(syncVitals))
_unit setVariable [VAR_BLOOD_VOL, _bloodVolume];

// Set variables for synchronizing information across the net
private _hemorrhage = switch (true) do {
    case (_bloodVolume < BLOOD_VOLUME_CLASS_4_HEMORRHAGE): { 4 };
    case (_bloodVolume < BLOOD_VOLUME_CLASS_3_HEMORRHAGE): { 3 };
    case (_bloodVolume < BLOOD_VOLUME_CLASS_2_HEMORRHAGE): { 2 };
    case (_bloodVolume < (BLOOD_VOLUME_CLASS_1_HEMORRHAGE - 0.05)): { 1 };
    default {0};
};

if (_hemorrhage != GET_HEMORRHAGE(_unit)) then {
    _unit setVariable [VAR_HEMORRHAGE, _hemorrhage, true];
};

// Rearm after recovery out of class III, not on small swings at the slider threshold.
if (_bloodVolume >= BLOOD_VOLUME_CLASS_3_HEMORRHAGE && {!isNil {_unit getVariable QEGVAR(circulation,bloodLossArrestRoll)}}) then {
    _unit setVariable [QEGVAR(circulation,bloodLossArrestRoll),nil,true];
};

private _woundBloodLoss = GET_WOUND_BLEEDING(_unit);

private _inPain = GET_PAIN_PERCEIVED(_unit) > 0;
if (_inPain isNotEqualTo IS_IN_PAIN(_unit)) then {
    _unit setVariable [VAR_IN_PAIN, _inPain, true];
};

// Handle pain from tourniquets, that have been applied more than 120 s ago
private _tourniquetPain = 0;
private _tourniquets = _unit getVariable [QEGVAR(disability,Tourniquet_ApplyTime), [-1,-1,-1,-1,-1,-1]];
{
    if (_x != -1 && {CBA_missionTime - _x > 120}) then {
        _tourniquetPain = _tourniquetPain max (CBA_missionTime - _x - 120) * 0.001;
    };
} forEach _tourniquets;
if (_tourniquetPain > 0) then {
    [_unit, _tourniquetPain] call ACEFUNC(medical_status,adjustPainLevel);
};

private _pendingMeds = _unit getVariable ["ACME_medicationPendingFlow", []];
if (_pendingMeds isNotEqualTo [] && {alive _unit}) then {
    [_unit, _pendingMeds, _deltaT] call ACME_fnc_medicationTransportTick;
};

// Native vitals own toxicity timing, independent of Extended circulation switches.
[_unit] call ACME_fnc_medicationToxicityTick;
[_unit] call ACME_fnc_medicationCBRNTick;
// Get Medication Adjustments:
private _hrTargetAdjustment = 0;
private _painSuppressAdjustment = 0;
private _peripheralResistanceAdjustment = 0;
private _respirationRateAdjustment = 0;
private _coSensitivityAdjustment = 0;
private _breathingEffectivenessAdjustment = 0;
private _adjustments = _unit getVariable [VAR_MEDICATIONS,[]];

if (_adjustments isNotEqualTo []) then {
    // These working copies are consumed only by the medication branch. Untreated casualties need none.
    private _HRAdjustmentMap = +GVAR(MedicationTypes_MaxHRAdjust);
    private _RRAdjustmentMap = +GVAR(MedicationTypes_MaxRRAdjust);
    private _painSuppressAdjustmentMap = +GVAR(MedicationTypes_MaxPainAdjust);
    private _deleted = false;
    private _deletedDose = false;
    {
        _x params ["", "_timeAdded", "", "", "_hrAdjust", "_painAdjust", "_flowAdjust", "", "", "_rrAdjust", "_coSensitivityAdjust", "_breathingEffectivenessAdjust", "", "_medicationType"];
        private _timeInSystem = ([true] call ACME_fnc_clinicalClock) - _timeAdded;
        if !([_x,_timeInSystem,"active"] call ACME_fnc_medicationKineticEffect) then {
            _deleted = true;
            if ((_x param [16, ""]) != "ACME_infusionPulse") then {_deletedDose = true;};
            _adjustments deleteAt _forEachIndex;
        } else {
            private _effectRatio = ([_x,_timeInSystem] call ACME_fnc_medicationKineticEffect) * ([_unit, _x] call ACME_fnc_medicationAvailability);
            if (_hrAdjust != 0 && (GET_HEART_RATE(_unit) > 0)) then {
                private _HREffect = [(GET_HEART_RATE(_unit) / ((ACM_TARGETVITALS_HR(_unit) - 20) max 0.001)), ((ACM_TARGETVITALS_HR(_unit) + 20) / GET_HEART_RATE(_unit))] select (_hrAdjust > 0);

                if (_medicationType in _HRAdjustmentMap) then {
                    (_HRAdjustmentMap get _medicationType) params ["_medHRIncrease", "_medMaxHRIncrease"];

                    private _newHRIncrease = _medHRIncrease + _hrAdjust * _effectRatio * _HREffect;
                    private _positive = _medMaxHRIncrease > 0;

                    if ([(_medHRIncrease > (_newHRIncrease max _medMaxHRIncrease)), (_medHRIncrease < (_newHRIncrease min _medMaxHRIncrease))] select _positive) then {
                        private _cappedHRIncrease = [(_newHRIncrease max _medMaxHRIncrease), (_newHRIncrease min _medMaxHRIncrease)] select _positive;
                        _HRAdjustmentMap set [_medicationType, [_cappedHRIncrease, _medMaxHRIncrease]];
                    };
                } else {
                    _hrTargetAdjustment = _hrTargetAdjustment + _hrAdjust * _effectRatio * _HREffect;
                };
            };
            if (_flowAdjust != 0) then { _peripheralResistanceAdjustment = _peripheralResistanceAdjustment + _flowAdjust * _effectRatio; };
            if (_rrAdjust != 0) then {
                if (_medicationType in _RRAdjustmentMap) then {
                    (_RRAdjustmentMap get _medicationType) params ["_medRRAdjust", "_medMaxRRAdjust"];

                    private _newRRAdjust = _medRRAdjust + _rrAdjust * _effectRatio;
                    private _positive = _medMaxRRAdjust > 0;

                    if ([(_medRRAdjust > (_newRRAdjust max _medMaxRRAdjust)), (_medRRAdjust < (_newRRAdjust min _medMaxRRAdjust))] select _positive) then {
                        private _cappedRRAdjust = [(_newRRAdjust max _medMaxRRAdjust), (_newRRAdjust min _medMaxRRAdjust)] select _positive;
                        _RRAdjustmentMap set [_medicationType, [_cappedRRAdjust, _medMaxRRAdjust]];
                    };
                } else {
                    _respirationRateAdjustment = _respirationRateAdjustment + _rrAdjust * _effectRatio;
                };
            };
            if (_coSensitivityAdjust != 0) then { _coSensitivityAdjustment = _coSensitivityAdjustment + _coSensitivityAdjust * _effectRatio; };
            if (_breathingEffectivenessAdjust != 0) then { _breathingEffectivenessAdjustment = _breathingEffectivenessAdjustment + _breathingEffectivenessAdjust * _effectRatio; };

            if (_painAdjust != 0) then {
                if (_medicationType in _painSuppressAdjustmentMap) then {
                    (_painSuppressAdjustmentMap get _medicationType) params ["_medPainReduce", "_medMaxPainAdjust"];

                    private _newPainAdjust = _medPainReduce + _painAdjust * _effectRatio;

                    if (_medPainReduce < (_newPainAdjust min _medMaxPainAdjust)) then {
                        _painSuppressAdjustmentMap set [_medicationType, [(_newPainAdjust min _medMaxPainAdjust), _medMaxPainAdjust]];
                    };
                };
            };
        };
    } forEachReversed _adjustments;

    {
        _x params ["_medHRIncrease"];

        _hrTargetAdjustment = _hrTargetAdjustment + _medHRIncrease;
    } forEach ((toArray _HRAdjustmentMap) select 1);

    {
        _x params ["_medRRAdjust"];

        _respirationRateAdjustment = _respirationRateAdjustment + _medRRAdjust;
    } forEach ((toArray _RRAdjustmentMap) select 1);

    {
        _x params ["_medPainAdjust"];

        _painSuppressAdjustment = _painSuppressAdjustment + _medPainAdjust;
    } forEach ((toArray _painSuppressAdjustmentMap) select 1);

    if (_deletedDose) then {
        _unit setVariable [VAR_MEDICATIONS, _adjustments, true];
        _syncValues = true;
    } else {
        // Only samples of a drip have run out: every few seconds one, for as long as the drip had run. The list goes out
        // with what waits, and the vital signs at their own time.
        if (_deleted) then {
            _unit setVariable [VAR_MEDICATIONS, _adjustments];
            [_unit, "", true] call FUNC(sendMedications);
        };
    };
};

// B14: medication-specific hemodynamics, shared by bolus and admitted infusion.
private _sedPhys = [_unit] call ACME_fnc_sedationPhysiology;
_hrTargetAdjustment = _hrTargetAdjustment + (_sedPhys select 0) + ([_unit,_deltaT] call ACME_fnc_adenosineTick);
_peripheralResistanceAdjustment = _peripheralResistanceAdjustment + (_sedPhys select 1);
// B18: actual ventilator dyssynchrony supplies only a bounded, slowly accumulated sympathetic stress. The
// respiratory consequences are primary; this adjustment is deliberately too small to be an arrest shortcut.
if (missionNamespace getVariable ["ACME_sys_vent", true]) then {
    _hrTargetAdjustment = _hrTargetAdjustment + (_unit getVariable ["ACME_vent_fightHRAdjust", 0]);
    _peripheralResistanceAdjustment = _peripheralResistanceAdjustment + (_unit getVariable ["ACME_vent_fightResistAdjust", 0]);
};
_respirationRateAdjustment = _respirationRateAdjustment + (_sedPhys select 2);
_coSensitivityAdjustment = _coSensitivityAdjustment + (_sedPhys select 3);

private _reactionSeverity = _unit getVariable [QEGVAR(circulation,HemolyticReaction_Severity), 0];

if (_reactionSeverity > 0) then {
    _hrTargetAdjustment = _hrTargetAdjustment + (_reactionSeverity * 15);
    _respirationRateAdjustment = _respirationRateAdjustment - _reactionSeverity * 5;
    _peripheralResistanceAdjustment = _peripheralResistanceAdjustment - _reactionSeverity * 15;
    _breathingEffectivenessAdjustment = _breathingEffectivenessAdjustment - (_reactionSeverity * 0.05);
};

// Update SPO2 intake and usage since last update
private _oxygenSaturation = [_unit, _respirationRateAdjustment, _coSensitivityAdjustment, _breathingEffectivenessAdjustment, _deltaT, false] call ACEFUNC(medical_vitals,updateOxygen);

if (_oxygenSaturation < ACM_OXYGEN_HYPOXIA) then { // Severe hypoxia causes heart to give out
    _hrTargetAdjustment = _hrTargetAdjustment - 10 * abs (ACM_OXYGEN_HYPOXIA - _oxygenSaturation);
};

if ((_unit getVariable [QEGVAR(breathing,TensionPneumothorax_State), false]) || (_unit getVariable [QEGVAR(breathing,Hardcore_Pneumothorax), false])) then {
    _hrTargetAdjustment = _hrTargetAdjustment - ([25,35] select (_unit getVariable [QEGVAR(breathing,TensionPneumothorax_State), false]));
} else {
    if (_unit getVariable [QEGVAR(breathing,Pneumothorax_State), 0] > 0) then {
        _hrTargetAdjustment = _hrTargetAdjustment - (5 * (_unit getVariable [QEGVAR(breathing,Pneumothorax_State), 0]));
    };
};

if ((_unit getVariable [QEGVAR(circulation,TransfusedBlood_Volume), 0]) > 0.05) then {
    _hrTargetAdjustment = _hrTargetAdjustment - ((_unit getVariable [QEGVAR(circulation,TransfusedBlood_Volume), 0]) / 0.05);
};

if (EGVAR(CBRN,enable)) then {
    _hrTargetAdjustment = _hrTargetAdjustment - (linearConversion [15, 100, (_unit getVariable [QGVAR_BUILDUP(Chemical_Sarin), 0]), 0, 35, true]) - (linearConversion [15, 100, (_unit getVariable [QGVAR_BUILDUP(Chemical_Lewisite), 0]), 0, 35, true]);
};

private _heartRate = [_unit, _hrTargetAdjustment, _deltaT, false] call ACEFUNC(medical_vitals,updateHeartRate);
[_unit, _painSuppressAdjustment, _deltaT, false] call ACEFUNC(medical_vitals,updatePainSuppress);

private _vasoconstriction = GET_VASOCONSTRICTION(_unit);
private _targetVasoconstriction = 0;

if (_bloodVolume < 5.9) then {
    _targetVasoconstriction = linearConversion [5.9, 4.5, _bloodVolume, 0, 50, true];
};

if (_bloodVolume > 4) then {
    private _MAPAdjustment = 0;
    private _MAP = GET_MAP_PATIENT(_unit);

    if (_MAP > 94) then {
        _MAPAdjustment = linearConversion [94, 120, _MAP, 0, -60, true];
    } else {
        if (_MAP < 88) then {
            _MAPAdjustment = linearConversion [88, 60, _MAP, 0, 40, true];
        };
    };

    _targetVasoconstriction = (_targetVasoconstriction + _MAPAdjustment) min 50;

    if (IS_BLEEDING(_unit) && _targetVasoconstriction < 0) then {
        _targetVasoconstriction = _targetVasoconstriction * 0.75;
    };
};

private _vasoconstrictionChange = (_targetVasoconstriction - _vasoconstriction) / 4;

if (_targetVasoconstriction > _vasoconstriction) then {
    _vasoconstriction = (_vasoconstriction + _vasoconstrictionChange * (_deltaT min 1.2)) min _targetVasoconstriction;
} else {
    _vasoconstriction = (_vasoconstriction + _vasoconstrictionChange * (_deltaT min 1.2)) max _targetVasoconstriction;
};

// (0 to 50. The others need it only for the debug page and for a take-over, where it settles again within seconds)
[_unit, QEGVAR(circulation,Vasoconstriction_State), _vasoconstriction, 5, 10] call ACME_fnc_setVarNetApprox;

_peripheralResistanceAdjustment = _peripheralResistanceAdjustment + _vasoconstriction;

[_unit, _peripheralResistanceAdjustment, _deltaT, false] call ACEFUNC(medical_vitals,updatePeripheralResistance);

private _bloodPressure = [_unit] call ACEFUNC(medical_status,getBloodPressure);
_unit setVariable [VAR_BLOOD_PRESS, _bloodPressure];

if (_syncValues) then {[_unit] call FUNC(syncVitals);};

_bloodPressure params ["_BPDiastolic", "_BPSystolic"];

private _respirationRate = GET_RESPIRATION_RATE(_unit);

private _activeGracePeriod = IN_CRITICAL_STATE(_unit);

// Statements are ordered by most lethal first.
switch (true) do {
    case (ACEGVAR(medical_statemachine,cardiacArrestBleedoutEnabled) && _bloodVolume < BLOOD_VOLUME_FATAL): {
        TRACE_3("BloodVolume Fatal",_unit,BLOOD_VOLUME_FATAL,_bloodVolume);
        [QACEGVAR(medical,Bleedout), _unit] call CBA_fnc_localEvent;
    };
    case (_oxygenSaturation < ACM_OXYGEN_DEATH): {
        if (ACM_OXYGEN_DEATH - (random 5) > _oxygenSaturation) then {
            [_unit, "Oxygen Deprivation"] call ACEFUNC(medical_status,setDead);
        };
    };
    case (IN_CRDC_ARRST(_unit)): {}; // if in cardiac arrest just break now to avoid throwing unneeded events
    case ([_unit] call EFUNC(circulation,recentAEDShock)): {};
    case (_hemorrhage >= 3 && {[_unit,_bloodVolume] call EFUNC(circulation,bloodLossArrest)}): {
        TRACE_3("Blood loss arrest",_unit,_hemorrhage,_bloodVolume);
        [QACEGVAR(medical,FatalVitals), _unit] call CBA_fnc_localEvent;
        [_unit] call EFUNC(circulation,updateCirculationState);
    };
    case ((_unit getVariable [QEGVAR(circulation,ROSC_Time), 0]) + 10 > CBA_missionTime): {};
    case (_oxygenSaturation < ACM_OXYGEN_HYPOXIA): {
        private _nextCheck = _unit getVariable [QEGVAR(circulation,ReversibleCardiacArrest_HypoxiaTime), CBA_missionTime];
        private _enterCardiacArrest = false;
        if (CBA_missionTime >= _nextCheck) then {
            _enterCardiacArrest = (ACM_OXYGEN_HYPOXIA - (random 10) > _oxygenSaturation);
            _unit setVariable [QEGVAR(circulation,ReversibleCardiacArrest_HypoxiaTime), CBA_missionTime + 5];
            [_unit] call EFUNC(circulation,updateCirculationState);
        };
        if (_enterCardiacArrest) then {
            [QACEGVAR(medical,FatalVitals), _unit] call CBA_fnc_localEvent;
        } else {
            [QACEGVAR(medical,CriticalVitals), _unit] call CBA_fnc_localEvent;
        };
    };
    case (!_activeGracePeriod && {_heartRate < 40 || {_heartRate > 220}}): {
        // Keep ACM's native fatal-rate contract intact.  Extended rhythms may shape a perfusing rate below the
        // threshold, but once the actual ACE/ACM heart rate crosses <40 or >220 this branch owns the transition.
        TRACE_2("heartRate Fatal",_unit,_heartRate);
        if (_heartRate > 220) then {
            _unit setVariable [QEGVAR(circulation,Cardiac_RhythmState), ACM_Rhythm_VT, true];
            _unit setVariable [QEGVAR(circulation,CardiacArrest_TargetRhythm), ACM_Rhythm_PVT];
        } else {
            if ([_unit, "Adenosine_IV", false] call ACEFUNC(medical_status,getMedicationCount) > 0.5) then {
                _unit setVariable [QEGVAR(circulation,Cardiac_RhythmState), ACM_Rhythm_Asystole, true];
                _unit setVariable [QEGVAR(circulation,CardiacArrest_TargetRhythm), ACM_Rhythm_Asystole];
            } else {
                _unit setVariable [QEGVAR(circulation,Cardiac_RhythmState), ACM_Rhythm_VF, true];
                _unit setVariable [QEGVAR(circulation,CardiacArrest_TargetRhythm), ACM_Rhythm_VF];
            };
        };
        [QGVAR(handleFatalVitals), _unit] call CBA_fnc_localEvent;
    };
    case (GET_MAP(_BPSystolic,_BPDiastolic) < 55): {
        if (([_unit,GET_MAP(_BPSystolic,_BPDiastolic)] call EFUNC(circulation,arrestMAP)) < 55) then {
            [QGVAR(handleFatalVitals), _unit] call CBA_fnc_localEvent;
        } else {
            if !(IS_UNCONSCIOUS(_unit)) then {[QACEGVAR(medical,CriticalVitals), _unit] call CBA_fnc_localEvent;};
        };
    };
    case (GET_MAP(_BPSystolic,_BPDiastolic) > 200): {
        [QGVAR(handleFatalVitals), _unit] call CBA_fnc_localEvent;
    };
    case (IS_UNCONSCIOUS(_unit)): {}; // Already unconscious
    case (_woundBloodLoss > BLOOD_LOSS_KNOCK_OUT_THRESHOLD): {
        [QACEGVAR(medical,CriticalVitals), _unit] call CBA_fnc_localEvent;
    };
    case (_oxygenSaturation < ACM_OXYGEN_UNCONSCIOUS): {
        if (ACM_OXYGEN_UNCONSCIOUS - (random 10) > _oxygenSaturation) then {
            [QACEGVAR(medical,CriticalVitals), _unit] call CBA_fnc_localEvent;
        };
    };
    case (_respirationRate < 6): {
        [QACEGVAR(medical,CriticalVitals), _unit] call CBA_fnc_localEvent;
    };
    case (_woundBloodLoss > 0): {
        [QACEGVAR(medical,LoweredVitals), _unit] call CBA_fnc_localEvent;
    };
    case (_inPain): {
        [QACEGVAR(medical,LoweredVitals), _unit] call CBA_fnc_localEvent;
    };
};

END_COUNTER(Vitals);

//placed outside the ACE counter as 3rd-party code may be called from this event.
// The opt-in ACME total deliberately includes synchronous listeners; its nested event row isolates their cost.
private _acmePerfEventStart = if (_acmePerf) then {diag_tickTime} else {0};
[QACEGVAR(medical,handleUnitVitals), [_unit, _deltaT]] call CBA_fnc_localEvent;
if (_acmePerf) then {
    private _acmePerfEnd = diag_tickTime;
    ["handleUnitVitalsEvent", (_acmePerfEnd - _acmePerfEventStart) * 1000, -1, _acmePerfGeneration] call ACME_fnc_performanceRecord;
    ["handleUnitVitals", (_acmePerfEnd - _acmePerfStart) * 1000, -1, _acmePerfGeneration] call ACME_fnc_performanceRecord;
};

true
