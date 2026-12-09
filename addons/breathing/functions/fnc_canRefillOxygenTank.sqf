#include "..\script_component.hpp"
/*
 * Author: Blue
 * Check if player can refill oxygen tank at vehicle. Any empty portable tank (M9 or D) counts.
 *
 * Arguments:
 * 0: Unit <OBJECT>
 * 1: Vehicle <OBJECT>
 *
 * Return Value:
 * Can Refill <BOOL>
 *
 * Example:
 * [player, cursorTarget] call ACM_breathing_fnc_canRefillOxygenTank;
 *
 * Public: No
 */

params ["_unit", "_vehicle"];

(((call ACME_fnc_oxygenTankTypes) findIf {([_unit, _x select 1] call ACME_fnc_itemCount) > 0}) >= 0) && ([_vehicle] call ACEFUNC(medical_treatment,isMedicalVehicle));
