#include "..\script_component.hpp"
/*
 * Author: mavis
 * The converted casualties who lie at an evacuation point, on the ground or on a litter (B452).
 * Left out: whoever is still held by a rescuer (carried, dragged, lifted, lifted in front, on a carrier that is pushed),
 * whoever is aboard a vehicle, and a casualty whose player has not left the body yet: his machine still moves him to his
 * reinforcement and reads the body for some seconds after the conversion.
 *
 * Arguments:
 * 0: Evacuation Point Object <OBJECT>
 * 1: Centre, in the object's own axes <ARRAY>
 * 2: Radius in meters <NUMBER>
 *
 * Return Value:
 * Casualties <ARRAY>
 *
 * Example:
 * [_object, [0,0,0], 10] call ACM_evacuation_fnc_pointCasualties;
 *
 * Public: No
 */

params ["_object", ["_position", [0,0,0]], ["_radius", 10]];

private _side = _object getVariable [QGVAR(EvacuationSide), sideEmpty];
if (_side == sideEmpty) exitWith {[]};
private _centre = _object modelToWorldVisual _position;

allUnits select {
    (_x getVariable [QGVAR(casualtyTicketClaimed), false])
    && {alive _x} && {IS_UNCONSCIOUS(_x)} && {isNull (objectParent _x)}
    && {!isPlayer _x} && {(CBA_missionTime - (_x getVariable [QGVAR(convertedAt), -1e6])) > 5}
    && {private _number = _x getVariable [QGVAR(CasualtySide), 0]; GET_SIDE(_number) == _side}
    && {(_x distance _centre) <= _radius}
    && {
        // the litter under him, the carrier under that: none of them in somebody's hands, none on a vehicle
        private _thing = _x;
        private _lies = true;
        for "_i" from 0 to 4 do {
            if (!isNull (_thing getVariable ["acme_drag_by", objNull]) || {_thing getVariable ["acme_sked_lifted", false]} || {!isNull (_thing getVariable ["acme_frontHolder", objNull])}) exitWith {_lies = false;};
            _thing = attachedTo _thing;
            if (isNull _thing) exitWith {};
            if (_thing isKindOf "AllVehicles") exitWith {_lies = false;};
        };
        _lies
    }
}
