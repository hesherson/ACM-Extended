#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle coagulation for internal bleeding (LOCAL)
 *
 * Arguments:
 * 0: Target <OBJECT>
 * 1: Coagulation was initiated by TXA <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_damage_fnc_handleIBCoagulationPFH;
 *
 * Public: No
 */

params ["_patient", ["_fromTXA", false]];

if (_patient getVariable [QGVAR(IBCoagulation_PFH), -1] != -1 || !(IS_I_BLEEDING(_patient))) exitWith {};

_patient setVariable [QGVAR(IBCoagulation_Active), true, true];

_patient setVariable [QGVAR(IBCoagulation_NextAttempt), (CBA_missionTime + (5 + random 4))];

private _id = [{
    params ["_args", "_idPFH"];
    _args params ["_patient", ["_fromTXA", false]];

    // B400: retire on death or when the patient moved to another machine (the new owner restarts it).
    if (!(alive _patient) || {!local _patient}) exitWith {
        _patient setVariable [QGVAR(IBCoagulation_PFH), -1];
        _patient setVariable [QGVAR(IBCoagulation_Active), false, true];
        [_idPFH] call CBA_fnc_removePerFrameHandler;
        if (alive _patient && {!local _patient}) then {["ACME_hemo_resumeLoops", [_patient], _patient] call CBA_fnc_targetEvent;};
    };

    if ((_patient getVariable [QGVAR(IBCoagulation_NextAttempt), 0]) > CBA_missionTime) exitWith {};

    private _plateletCount = _patient getVariable [QEGVAR(circulation,Platelet_Count), 3];
    private _clotStrength = (_patient getVariable ["ACME_coag_clotStrength", 1]) max 0.08 min 1.15;
    // B399 hemostasis: no heart-rate or blood-volume switch (see ACME_fnc_hemostasis). Minor internal bleeds stop
    // readily, more so at low pressure. Major internal bleeds (solid organ, large vessel) rarely stop on their own;
    // TXA helps only modestly. Shock fibrinolysis lyses forming clots unless TXA blocks it.
    ([_patient] call ACME_fnc_hemostasis) params ["_pressureF", "_pressureMaxSev", "_fibrinolysis", "_txaStab", "_map", "_txaCount"];

    private _interval = ((9 - (_txaCount + _plateletCount)) max 1.5) / (0.35 + (0.65 * _clotStrength));
    _patient setVariable [QGVAR(IBCoagulation_NextAttempt), CBA_missionTime + _interval];

    if (_plateletCount < 0.1 || {_clotStrength < 0.10}) exitWith {};
    if (random 1 < (0.6 * _fibrinolysis)) exitWith {};

    private _exit = true;

    private _clotEffectiveness = 1;

    if ((_plateletCount > 4 || _txaStab > 0.35) && {_clotStrength >= 0.70}) then {
        _clotEffectiveness = 2;
    };

    // B400: try minor internal wounds first, on any body part, then major ones. Upstream took the first wound of the
    // first bleeding part, so a major bleed that rarely clots held up every minor bleed queued behind it.
    private _done = false;
    {
        private _passSeverity = _x;
        {
            private _internalWounds = GET_INTERNAL_WOUNDS(_patient);
            private _internalWoundsOnPart = _internalWounds getOrDefault [_x, []];

            if (_internalWoundsOnPart isEqualTo []) then {
                continue;
            };

            if ([_patient, _x] call ACEFUNC(medical_treatment,hasTourniquetAppliedTo)) then {
                _exit = false;
                continue;
            };

            private _woundIndex = _internalWoundsOnPart findIf {(_x select 1) > 0 && {((_x select 0) % 10) == _passSeverity}};

            if (_woundIndex != -1) exitWith {
                (_internalWoundsOnPart select _woundIndex) params ["_woundType", "_woundCount", "_woundBleeding"];

                private _minorChance = ((0.30 + (0.70 * _clotStrength)) * (0.5 + (0.5 * _pressureF))) min 1;
                private _majorChance = ((missionNamespace getVariable ["ACME_hemo_ibMajorChance", 0.06])
                    * _clotStrength * _pressureF * (1 + (0.5 * _txaStab))) min 1;
                if (random 1 < ([_majorChance, _minorChance] select (_passSeverity == 1))) then {
                    private _newWoundCount = _woundCount - _clotEffectiveness;

                    if (_newWoundCount < 1) then {
                        _internalWoundsOnPart deleteAt _woundIndex;
                    } else {
                        private _newWoundBleeding = (_woundBleeding / _woundCount) * _newWoundCount;
                        _internalWoundsOnPart set [_woundIndex, [_woundType, _newWoundCount, _newWoundBleeding]];
                    };

                    _patient setVariable [VAR_INTERNAL_WOUNDS, _internalWounds, true];
                    [_patient] call ACEFUNC(medical_status,updateWoundBloodLoss);
                };

                _exit = false;
                _done = true;
            };
        } forEach ALL_BODY_PARTS_PRIORITY;
        if (_done) exitWith {};
    } forEach [1, 2];

    if (_exit) exitWith {
        _patient setVariable [QGVAR(IBCoagulation_PFH), -1];
        _patient setVariable [QGVAR(IBCoagulation_Active), false, true];
        [_idPFH] call CBA_fnc_removePerFrameHandler;
    };
}, 1, [_patient]] call CBA_fnc_addPerFrameHandler;

_patient setVariable [QGVAR(IBCoagulation_PFH), _id];
