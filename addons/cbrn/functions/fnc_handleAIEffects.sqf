#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle hazard effects on AI. (LOCAL)
 *
 * Arguments:
 * 0: Patient <OBJECT>
 * 1: Hazard Type <STRING>
 * 2: Is Exposed? <BOOL>
 * 3: Is Exposed Externally? <BOOL>
 * 4: Active PPE <ARRAY>
 *
 * Return Value:
 * None
 *
 * Example:
 * [this, 1, "chemical_cs", true, true, [false,false,false,0]] call ACM_CBRN_fnc_handleAIEffects;
 *
 * Public: No
 */

params ["_patient", "_buildup", "_hazardType", "_isExposed", "_isExposedExternal", "_activePPE"];
_activePPE params ["_filtered", "_protectedBody", "_protectedEyes", "_filterLevel"];

if (CBA_missionTime < (_patient getVariable [QGVAR(AIEffect_NextCheck), 0])) exitWith {};

_patient setVariable [QGVAR(AIEffect_NextCheck), (CBA_missionTime + 5)];

// What he was like before: initHazardUnit gives it back when the last agent has left him. Public, he may have another owner by then.
if (GVAR(chemicalAffectAISkill) && {isNil {_patient getVariable QGVAR(AISkill_BeforeGas)}}) then {
    _patient setVariable [QGVAR(AISkill_BeforeGas), (skill _patient), true];
};

if (_isExposed || (_isExposedExternal && (_hazardType == "chemical_lewisite"))) then {
    if !(_patient getVariable [QGVAR(AIFlees), false]) then {
        _patient setVariable [QGVAR(AIFlees), true, true];
    };
    [QACEGVAR(ai,allowFleeing), [_patient, 1], _patient] call CBA_fnc_targetEvent;

    // (only on foot: zones reach the crews too, and this order takes a driver off his road and a passenger out of his seat)
    if (isNull objectParent _patient) then {
        _patient doMove (_patient getPos [(20 + random 20), (150 + random 30)]);
        _patient setSpeedMode "FULL";
    };

    if (GVAR(chemicalAffectAISkill)) then {
        if (skill _patient > 0) then {
            _patient setSkill 0;
        };
    };
} else {
    if (GVAR(chemicalAffectAISkill)) then {
        private _targetSkill = _patient getVariable [QGVAR(AISkill_BeforeGas), (skill _patient)];

        private _skillImpact = linearConversion [5, 50, _buildup, 0.1, 1];

        _patient setSkill (0 max (_targetSkill - _skillImpact));
    };
};
