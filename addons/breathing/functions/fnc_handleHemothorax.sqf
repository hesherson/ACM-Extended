#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle hemothorax process (LOCAL)
 *
 * Arguments:
 * 0: Patient <OBJECT>
 * 1: Resume existing clot PFH only <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_breathing_fnc_handleHemothorax;
 *
 * Public: No
 */

params ["_patient", ["_resumeOnly", false]];

private _state = _patient getVariable [QGVAR(Hemothorax_State), 0];

// Normal injury calls create/increment the hemothorax. Resume-only is used when TXA is given to an already-active
// hemothorax whose clot PFH was lost, and must never increase injury severity simply because medication was given.
if (_resumeOnly && {_state <= 0}) exitWith {};
if (!_resumeOnly && {_state >= 10}) exitWith {};

if (!_resumeOnly) then {
    if (_state == 0) then {
        _state = 5 + round (random 5);
    } else {
        _state = _state + 1;
    };

    _patient setVariable [QGVAR(Hemothorax_State), _state, true];
    [_patient, (linearConversion [1, 6, _state, 0.3, 1, true])] call ACEFUNC(medical,adjustPainLevel);
};

if (_patient getVariable [QGVAR(Hemothorax_PFH), -1] != -1) exitWith {};

private _time = [(10 + (random 10)), (15 + (random 15))] select GVAR(Hardcore_HemothoraxBleeding);

private _PFH = [{
    params ["_args", "_idPFH"];
    _args params ["_patient"];

    private _hemothoraxState = _patient getVariable [QGVAR(Hemothorax_State), 0];

    // Retire a completed/dead episode before any setting-specific early return. This prevents stale PFHs and keeps
    // the non-Hardcore path able to reach a true zero state.
    // B400: also retire when the patient moved to another machine.
    if (!(alive _patient) || {!local _patient} || {_hemothoraxState <= 0}) exitWith {
        _patient setVariable [QGVAR(Hemothorax_PFH), -1];
        [_idPFH] call CBA_fnc_removePerFrameHandler;
        if (alive _patient && {!local _patient} && {_hemothoraxState > 0}) then {["ACME_hemo_resumeLoops", [_patient], _patient] call CBA_fnc_targetEvent;};
    };

    private _plateletCount = _patient getVariable [QEGVAR(circulation,Platelet_Count), 3];
    private _clotStrength = (_patient getVariable ["ACME_coag_clotStrength", 1]) max 0.08 min 1.15;
    ([_patient] call ACME_fnc_hemostasis) params ["_pressureF", "", "_fibrinolysis", "_txaStab", "", "_TXACount"];

    // Hardcore intentionally leaves a low-grade residual source at state 1-2 when untreated. TXA is treatment,
    // so it must still be allowed to complete the native clot process. With Hardcore disabled this branch never
    // runs and state 1-2 can clot normally.
    if (GVAR(Hardcore_HemothoraxBleeding) && {_hemothoraxState <= 2} && {_TXACount < 0.1}) exitWith {};

    // B399 hemostasis: no heart-rate or blood-volume switch (see ACME_fnc_hemostasis). Most hemothoraces come from
    // low-pressure vessels and stop with time and a chest tube; a massive one (state 8+) rarely stops until a
    // chest tube is in, because the re-expanded lung is what presses the bleeding surface closed. TXA does not
    // replace platelets and helps modestly; shock fibrinolysis works against the clot.
    if (_plateletCount < 1) exitWith {};

    private _clotChance = (0.25 * _plateletCount / 4) * _clotStrength * (0.5 + (0.5 * _pressureF))
        * (1 + (0.5 * _txaStab)) * (1 - (0.6 * _fibrinolysis));
    if (_hemothoraxState >= 8 && {(_patient getVariable [QGVAR(Thoracostomy_State), 0]) < 2}) then {
        _clotChance = _clotChance * (missionNamespace getVariable ["ACME_hemo_massiveNoTubeMult", 0.35]);
    };
    _clotChance = _clotChance min 1;

    if (random 1 < _clotChance) then {
        private _clearAmount = 1;

        if (_txaStab >= 0.5 && {random 1 < 0.25}) then {
            _clearAmount = 2;
        };

        _hemothoraxState = (_hemothoraxState - _clearAmount) max 0;
        _patient setVariable [QGVAR(Hemothorax_State), _hemothoraxState, true];

        if (_hemothoraxState <= 0) then {
            _patient setVariable [QGVAR(Hemothorax_PFH), -1];
            [_idPFH] call CBA_fnc_removePerFrameHandler;
        };
    };
}, _time, [_patient]] call CBA_fnc_addPerFrameHandler;

_patient setVariable [QGVAR(Hemothorax_PFH), _PFH];
