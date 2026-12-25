#include "..\script_component.hpp"
/*
 * Author: BaerMitUmlaut, PabstMirror
 * Adds a medication and it's effects
 *
 * Arguments:
 * 0: The Unit <OBJECT>
 * 1: Medication <STRING>
 * 2: Time in system for the adjustment to reach its peak <NUMBER>
 * 3: Duration the adjustment will have an effect <NUMBER>
 * 4: Heart Rate Adjust <NUMBER>
 * 5: Pain Suppress Adjust <NUMBER>
 * 6: Flow Adjust <NUMBER>
 * 7: Administration Route <NUMBER>
    * 0: IM
    * 1: IV
    * 2: PO
    * 3: Inhale
 * 8: Max Effect Time <NUMBER>
 * 9: Respiration Rate Adjust <NUMBER>
 * 10: Carbon Dioxide Sensitivity Adjustment <NUMBER>
 * 11: Breathing Effectiveness Adjustment <NUMBER>
 * 12: Medication Concentration <NUMBER>
 * 13: Medication Type <STRING>
 * 14: Body Part Index <NUMBER>
 * 15: Infusion delivery sample <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, "Morphine", 100, 1800, -12, 0.85, -10, ACM_ROUTE_IM, 1200, 0, -0.03, 0, 1, "Opioid", BODYPART_N_BODY] call ace_medical_status_fnc_addMedicationAdjustment
 *
 * Public: No
 */
params ["_unit", "_medication", "_timeToMaxEffect", "_maxTimeInSystem", "_hrAdjust", "_painAdjust", "_flowAdjust", ["_administrationType", ACM_ROUTE_IM], "_maxEffectTime", "_rrAdjust", "_coSensitivityAdjust", "_breathingEffectivenessAdjust", "_concentration", ["_medicationType", "Default"], "_bodyPartIndex",["_infusion",false], ["_transitDelay",0]];
TRACE_7("addMedicationAdjustment",_unit,_medication,_timeToMaxEffect,_maxTimeInSystem,_hrAdjust,_painAdjust,_flowAdjust);

if (_maxTimeInSystem <= 0) exitWith { WARNING_1("bad value for _maxTimeInSystem - %1",_this); };
_timeToMaxEffect = _timeToMaxEffect max 1;

private _adjustments = _unit getVariable [VAR_MEDICATIONS, []];

private _record = [_medication, ([true] call ACME_fnc_clinicalClock), _timeToMaxEffect, _maxTimeInSystem, _hrAdjust, _painAdjust, _flowAdjust, _administrationType, _maxEffectTime, _rrAdjust, _coSensitivityAdjust, _breathingEffectivenessAdjust, _concentration, _medicationType, _bodyPartIndex];
if (_infusion) then {_record append ["","ACME_infusionPulse"];};
if (_medication == "TXA_IV" && {_transitDelay > 0}) then {
    if (!_infusion) then {_record append ["",""];};
    _record pushBack _transitDelay;
};
_adjustments pushBack _record;
if (_infusion && {count _adjustments > 32}) then {
    _adjustments = [_adjustments,([true] call ACME_fnc_clinicalClock)] call ACME_fnc_compactMedicationRecords;
};
// (a sample of a drip: FUNC(sendMedications) tells the others, at its start and then every ten seconds)
if (_infusion) exitWith {_unit setVariable [VAR_MEDICATIONS, _adjustments];};
_unit setVariable [VAR_MEDICATIONS, _adjustments, true];
