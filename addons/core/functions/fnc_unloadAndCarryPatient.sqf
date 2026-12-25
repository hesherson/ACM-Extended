#include "..\script_component.hpp"
/*
 * Author: Blue
 * Unload patient from vehicle and carry (skip animation)
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorTarget] call ACM_core_fnc_unloadAndCarryPatient;
 *
 * Public: No
 */

params ["_medic", "_patient"];

// This goes past ACE's own question whether he can carry (canCarry): with a chest in front of him or an IV bag held up the
// casualty came into the same arms. He stays in the vehicle. (A tow is let go of by itself as the carry begins. Somebody he
// carries with ACE is not: the first casualty then stayed fixed to him for good.)
if (_medic getVariable [QACEGVAR(dragging,isCarrying), false]
    || {!isNil "acme_sked_fnc_holding" && {[_medic, "stays"] call acme_sked_fnc_holding}}) exitWith {
    ["Your hands are full. Let go of what you are holding first.", 2.5, _medic] call ACEFUNC(common,displayTextStructured);
};

[_medic, _patient] call ACEFUNC(medical_treatment,unloadUnit);
_patient setVariable [QACEGVAR(common,owner), _medic, true];

[{
    params ["_medic", "_patient"];

    [QACEGVAR(dragging,startCarry), [_medic, _patient, true, true], _medic] call CBA_fnc_targetEvent;
}, [_medic, _patient], 0.25] call CBA_fnc_waitAndExecute;
