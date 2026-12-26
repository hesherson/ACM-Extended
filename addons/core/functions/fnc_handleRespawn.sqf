#include "..\script_component.hpp"
/*
 * Author: Blue
 * Reset unit variables on respawn.
 *
 * Arguments:
 * 0: Unit <OBJECT>
 * 1: Dead body <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [alive, body] call ACM_core_fnc_handleRespawn;
 *
 * Public: No
 */

params ["_unit", ["_dead", objNull]];

if !(local _unit) exitWith {};

[_unit] call FUNC(resetVariables);
[_unit] call EFUNC(airway,resetVariables);
[_unit] call EFUNC(breathing,resetVariables);
[_unit] call EFUNC(circulation,resetVariables);
// These workers run for the old body and end there; with a copy of its number the new one never got its own (no clotting of
// a hemothorax, no arrest alarm on his LifePak, for the rest of the mission). The numbers are only forgotten, not removed:
// they belong to the old body.
{_unit setVariable [_x, -1];} forEach [
    QEGVAR(circulation,IV_Complication_PFH), QEGVAR(circulation,AED_AlarmPFH), QEGVAR(circulation,AED_TonePFH),
    QEGVAR(breathing,Hemothorax_PFH), QEGVAR(damage,Coagulation_PFH), QEGVAR(damage,IBCoagulation_PFH),
    QEGVAR(airway,SurgicalAirway_Strap_PFH), QGVAR(Sitting_State_PFH), "ACME_hemo_rebleedPFH"
];
[_unit] call EFUNC(CBRN,resetVariables);
// The chemical detector's two handlers run for the old body: they end there, and the new one can start its own.
// (He has a copy of their numbers, and with those the detector stayed dead for the rest of the mission.)
if (!isNull _dead) then {_dead setVariable [QEGVAR(CBRN,Detector_State), false, true];};
_unit setVariable [QEGVAR(CBRN,Detector_PFH), -1];
_unit setVariable [QEGVAR(CBRN,DetectorUI_PFH), -1];
// The same with the agents he had in him: back within a second he has a copy of their numbers, and no zone could ever harm him
// with one of them again.
{
    if ((_unit getVariable [_x, -1]) != -1) then {_unit setVariable [_x, -1, true];};
} forEach ((EGVAR(CBRN,HazardType_Array) apply {format ["ACM_CBRN_%1_PFH", toLower _x]}) + [QEGVAR(CBRN,CoughPFH)]);
_unit setVariable [QEGVAR(CBRN,LocalHandlers), []];
[_unit] call EFUNC(damage,resetVariables);
[_unit] call EFUNC(disability,resetVariables);
