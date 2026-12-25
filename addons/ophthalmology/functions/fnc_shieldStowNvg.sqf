#include "..\script_component.hpp"
/*
 * Where the casualty is local: night vision that belongs in a slot an eye shield is worn in now. It goes into his
 * pockets (beside him when they are full), and is remembered as fnc_shieldCommit.sqf does, so it goes back on when
 * the shield comes off.
 * Arguments: 0: casualty, 1: class of the night vision.
 */
params [["_patient", objNull, [objNull]], ["_nvg", "", [""]]];
if (isNull _patient || {!local _patient} || {_nvg == ""} || {(_nvg find "ACME_EyeCover") == 0}) exitWith {};
[_patient, _nvg] call ace_common_fnc_addToInventory;
if ((_patient getVariable [QGVAR(shieldDisplacedHmd), ""]) == "") then {
    _patient setVariable [QGVAR(shieldDisplacedHmd), _nvg, true];
};
