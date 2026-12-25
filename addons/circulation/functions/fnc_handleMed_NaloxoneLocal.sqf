#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle Naloxone effects (LOCAL)
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_circulation_fnc_handleMed_NaloxoneLocal;
 *
 * Public: No
 */

params ["_patient"];

private _medicationArray = _patient getVariable [VAR_MEDICATIONS, []];
private _mitigatedArray = _patient getVariable [QGVAR(MitigatedMedication), []];

private _naloxoneEffect = 1;

[_patient, "Overdose_Opioid"] call FUNC(removeMedicationAdjustment);

// One naloxone takes away one full opioid dose, or the whole of the last push. A slow push, and a dose given under
// compressions, are many small records: only the last of them was taken away, and he slept on.
private _removedAdjustments = [];
private _left = _naloxoneEffect;
private _lastClass = "";
private _lastAt = -1e6;
_medicationArray = _patient getVariable [VAR_MEDICATIONS, []];
{
    if ((_x param [13, ""]) == "Opioid") then {
        private _samePush = (_x select 0) == _lastClass && {(_x param [16, ""]) != "ACME_infusionPulse"} && {(_lastAt - (_x select 1)) <= 6};
        if (_left <= 0 && {!_samePush}) then {break;};
        _lastClass = _x select 0;
        _lastAt = _x select 1;
        _left = _left - (_x param [12, 1]);
        _removedAdjustments pushBack (_medicationArray deleteAt _forEachIndex);
    };
} forEachReversed _medicationArray;
if (_removedAdjustments isNotEqualTo []) then {_patient setVariable [VAR_MEDICATIONS, _medicationArray, true];};

{
    _mitigatedArray pushBack _x;
} forEach _removedAdjustments;

[{ // Naloxone time in system is 5 minutes
    params ["_patient"];

    if ([_patient, "Naloxone", false] call ACEFUNC(medical_status,getMedicationCount) == 0) then {
        private _mitigatedArray = _patient getVariable [QGVAR(MitigatedMedication), []];

        /*{
            _x params ["_medicationClassname", "_injectTime", "_timeToMaxEffect", "_maxTimeInSystem", "_hrAdjust", "_painAdjust", "_flowAdjust", "_administrationType", "_maxEffectTime", "_rrAdjust", "_coSensitivityAdjust", "_breathingEffectivenessAdjust", "_concentration", "_medicationType", "_bodyPartIndex"];

            if (_injectTime + _maxTimeInSystem > CBA_missionTime) then {
                private _timeRemaining = CBA_missionTime - _injectTime;
                private _newTimeToMaxEffect = 2;

                if !(_timeRemaining < _timeToMaxEffect) then {
                    _newTimeToMaxEffect = _timeToMaxEffect - (_maxTimeInSystem - _timeRemaining);
                };

                [_patient, _medicationClassname, _newTimeToMaxEffect, _timeRemaining, _hrAdjust, _painAdjust, _flowAdjust, _administrationType, _maxEffectTime, _rrAdjust, _coSensitivityAdjust, _breathingEffectivenessAdjust, _concentration, _medicationType, _bodyPartIndex] call ACEFUNC(medical_status,addMedicationAdjustment);
            };
        } forEach _mitigatedArray;*/

        _patient setVariable [QGVAR(MitigatedMedication), [], true];
    };
}, [_patient], 300] call CBA_fnc_waitAndExecute;
