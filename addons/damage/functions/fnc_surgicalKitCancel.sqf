#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle cancelling stitching action when using sutures.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 * 2: Used suture? <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorObject, true] call ACM_damage_fnc_surgicalKitCancel;
 *
 * Public: No
 */

params ["_medic", "_patient", ["_usedSuture", false]];

if (ACEGVAR(medical_treatment,consumeSurgicalKit) != 2 && !_usedSuture) exitWith {};

// It ended because there was no other suture for the next wound: the last one is in the wound before, not left over.
// (Given back, one suture closed every wound of the body part, one start after another.)
if (_medic getVariable [QGVAR(sutureSpent), false]) exitWith {
    _medic setVariable [QGVAR(sutureSpent), false];
};

[_medic, "ACE_suture"] call ACEFUNC(common,addToInventory);
