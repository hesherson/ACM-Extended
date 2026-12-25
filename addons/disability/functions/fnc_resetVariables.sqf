#include "..\script_component.hpp"
/*
 * Author: Blue
 * Reset disability variables to default values
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_disability_fnc_resetVariables;
 *
 * Public: No
 */

params ["_patient"];

_patient setVariable [QGVAR(Tourniquet_Time), [0,0,0,0,0,0], true];
_patient setVariable [QGVAR(Tourniquet_ApplyTime), [-1,-1,-1,-1,-1,-1], true];

_patient setVariable [VAR_SPLINTS, DEFAULT_SPLINT_VALUES, true];

_patient setVariable [QGVAR(Fracture_State), [0,0,0,0,0,0], true];
_patient setVariable [QGVAR(Fracture_Prepared), [false,false,false,false,false,false], true];
_patient setVariable [QGVAR(Fracture_Pain), [false,false,false,false,false,false], true];
_patient setVariable [QGVAR(Fracture_ReFracture), [false,false,false,false,false,false], true];
_patient setVariable [QGVAR(Fracture_NoEffect), [false,false,false,false,false,false], true];

_patient setVariable [VAR_TOURNIQUET_NECROSIS, DEFAULT_TOURNIQUET_NECROSIS, true];
_patient setVariable [VAR_TOURNIQUET_NECROSIS_T, DEFAULT_TOURNIQUET_NECROSIS, true];
// (the handlers end here too: with only the number cleared the old one ran on beside a new one, and a new body kept the
// number of the old body's fracture worker, so that no later fracture hurt or broke again)
{
    private _handle = _patient getVariable [_x, -1];
    if (_handle != -1) then {[_handle] call CBA_fnc_removePerFrameHandler;};
    _patient setVariable [_x, -1];
} forEach [QGVAR(TourniquetEffects_PFH), QGVAR(Fracture_PFH)];
