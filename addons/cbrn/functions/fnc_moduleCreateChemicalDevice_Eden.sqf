#include "..\script_component.hpp"
/*
 * Author: Blue
 * Module to create hazard zone. (Eden)
 *
 * Arguments:
 * 0: The module logic <OBJECT>
 * 1: Synchronized objects <ARRAY>
 * 2: Activated <BOOL>
 *
 * Return Value:
 * None
 *
 * Example:
 * [LOGIC, [], true] call ACM_CBRN_fnc_moduleCreateChemicalDevice_Eden;
 *
 * Public: No
 */

params ["_logic", "_syncedObjects", "_activated"];

// The game runs this module on every machine: the server makes the one zone.
if (!isServer || {!_activated} || {!(GVAR(enable))}) exitWith {};

[{
    params ["_logic", "_syncedObjects"];

    private _attachedObject = _syncedObjects param [0, objNull]; // (nothing synchronized: nothing to wait for)

    private _hazardTypeSelection = _logic getVariable ["HazardType", 0];
    private _hazardType = switch (_hazardTypeSelection) do {
        case 1: {"chemical_sarin"};
        case 2: {"chemical_lewisite"};
        default {"chemical_chlorine"};
    };

    private _cloudSizeSelection = _logic getVariable ["ExplosionCloudSize", 0];

    private _radius = 1 max (_logic getVariable ["ZoneRadius", 0]);
    private _affectAI = _logic getVariable ["AffectAI", 0];

    private _effectTime = [(20 + (random 15)), -1] select (_logic getVariable ["PermanentHazard", 0]);

    [QGVAR(armChemicalDevice), [_attachedObject, _hazardType, _radius, _effectTime, _affectAI, _cloudSizeSelection]] call CBA_fnc_localEvent;

    deleteVehicle _logic;
}, [_logic, _syncedObjects], 1] call CBA_fnc_waitAndExecute;
