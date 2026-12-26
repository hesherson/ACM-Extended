#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle setting lozenge for patient. (LOCAL)
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 * 2: Type <STRING>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorTarget, "Fentanyl"] call ACM_circulation_fnc_setLozengeLocal;
 *
 * Public: No
 */

params ["_medic", "_patient", ["_type", ""], ["_resume", false]];

if (isNull _patient || {!local _patient}) exitWith {};
if (_type == "") exitWith {
    _patient setVariable [QGVAR(LozengeItem), "", true];
    _patient setVariable [QGVAR(LozengeItem_InsertTime), -1, true];
    _patient setVariable ["ACME_lozengeInsertServer", -1, true];
};

// (_resume: the lozenge is in his cheek already, this machine goes on for the one that had the casualty before)
private _insertTime = if (_resume) then {_patient getVariable [QGVAR(LozengeItem_InsertTime), CBA_missionTime]} else {CBA_missionTime};
if ((_patient getVariable [QGVAR(Lozenge_Worker), -1]) == _insertTime) exitWith {};
_patient setVariable [QGVAR(Lozenge_Worker), _insertTime];
if (!_resume) then {
    _patient setVariable [QGVAR(LozengeItem_InsertTime), _insertTime, true];
    _patient setVariable [QGVAR(LozengeItem), _type, true];
    _patient setVariable ["ACME_lozengeInsertServer", serverTime, true];
};

[{
    params ["_args", "_idPFH"];
    _args params ["_patient", "_insertTime", "_type"];

    if (!local _patient || {(_patient getVariable [QGVAR(Lozenge_Worker), -1]) != _insertTime}) exitWith {
        if ((_patient getVariable [QGVAR(Lozenge_Worker), -1]) == _insertTime) then {_patient setVariable [QGVAR(Lozenge_Worker), -1];};
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };

    private _woreOff = CBA_missionTime - _insertTime > 180;
    private _inLyingState = _patient getVariable [QEGVAR(core,Lying_State), false];
    private _inSittingState = _patient getVariable [QEGVAR(core,Sitting_State), false];
    private _lozengeItem = _patient getVariable [QGVAR(LozengeItem), ""];

    if (_lozengeItem != _type || IS_UNCONSCIOUS(_patient) || _woreOff || (!_inLyingState && !_inSittingState)) exitWith {
        private _classname = format ["%1_BUC", _type];

        if (!_woreOff) then {
            private _pending = _patient getVariable ["ACME_medicationPendingFlow", []];
            private _keep = _pending select {(_x select 1) != _classname};
            if (count _keep != count _pending) then {_patient setVariable ["ACME_medicationPendingFlow", _keep, true];};
        };
        private _medicationList = +(_patient getVariable [VAR_MEDICATIONS,[]]);
        private _index = _medicationList findIf {(_x select 0) == _classname};

        if (!_woreOff && _index > -1) then {
            (_medicationList select _index) params ["", "_medAdministrationTime", "_medTimeToMaxEffect", "_medMaxTimeInSystem", "_medHRAdjust", "_medPainAdjust", "_medFlowAdjust", "_medAdministrationType", "_medMaxEffectTime", "_medRRAdjust", "_medCOSensitivityAdjust", "_medBreathingEffectivenessAdjust", "", "_medMedicationType"];

            private _timePassed = CBA_missionTime - _medAdministrationTime;
            private _effectReached = [_medAdministrationType, _timePassed, _medTimeToMaxEffect, _medMaxTimeInSystem, _medMaxEffectTime] call FUNC(getMedicationEffect);

            _medicationList set [_index, [_classname, _medAdministrationTime, _timePassed, _medMaxTimeInSystem, _medHRAdjust * _effectReached, _medPainAdjust * _effectReached, _medFlowAdjust * _effectReached, _medAdministrationType, _medMaxEffectTime * _effectReached, _medRRAdjust * _effectReached, _medCOSensitivityAdjust * _effectReached, _medBreathingEffectivenessAdjust * _effectReached, _effectReached, _medMedicationType, 0]];

            _patient setVariable [VAR_MEDICATIONS, _medicationList, true];
        };

        _patient setVariable [QGVAR(LozengeItem), "", true];
        _patient setVariable [QGVAR(LozengeItem_InsertTime), -1, true];
        _patient setVariable ["ACME_lozengeInsertServer", -1, true];
        _patient setVariable [QGVAR(Lozenge_Worker), -1];

        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };
}, 0.1, [_patient, _insertTime, _type]] call CBA_fnc_addPerFrameHandler;
