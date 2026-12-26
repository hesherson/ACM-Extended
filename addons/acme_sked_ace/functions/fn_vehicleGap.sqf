/*
 * v1.4.1.2: how far somebody stands from the outside of a vehicle. ("Unload Litter" is offered all along the hull, but its
 * timer measured 12 m from the middle: at the nose or the tail of a V-44 it stopped at once without a word.)
 * Arguments: 0: unit, 1: vehicle. Returns: metres, 0 beside or in it, 1e10 with no vehicle.
 */
params ["_unit", "_vehicle"];
if (isNull _unit || {isNull _vehicle}) exitWith {1e10};
private _at = _vehicle worldToModel (ASLToAGL (getPosASL _unit));
(0 boundingBoxReal _vehicle) params ["_low", "_high"];
private _off = [0, 1, 2] apply {((_low select _x) - (_at select _x)) max ((_at select _x) - (_high select _x)) max 0};
vectorMagnitude _off
