#include "..\script_component.hpp"
/*
 * Author: Blue
 * Set Pressure Cuff placement on patient (LOCAL)
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 * 2: Body Part <STRING>
 * 3: State <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorTarget, "leftarm", false] call ACM_circulation_fnc_setPressureCuffLocal;
 *
 * Public: No
 */

params ["_medic", "_patient", "_bodyPart", "_state"];

private _pressureCuffState = GET_PRESSURECUFF(_patient);
private _partIndex = ALL_BODY_PARTS find _bodyPart;

// (two medics at the same arm: the second one takes off nothing, or gets back the cuff he brought for nothing)
if ((_pressureCuffState select (_partIndex - 2)) isEqualTo _state) exitWith {
    if (_state) then {["ACME_itemReturn", [_medic, "ACME_PressureCuff"], _medic] call CBA_fnc_targetEvent;};
};

_pressureCuffState set [(_partIndex - 2), _state];

_patient setVariable [QGVAR(PressureCuff_Placement), _pressureCuffState, true];

if !(_state) then {
    ["ACME_itemReturn", [_medic, "ACME_PressureCuff"], _medic] call CBA_fnc_targetEvent;
};
