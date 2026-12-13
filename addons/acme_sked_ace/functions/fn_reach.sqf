/*
 * How far a unit is from a thing: the distance to the nearest point of its bounding box, seen from above and
 * from the side (0 inside it). Every ACE action on a SKED, a Talon and the wheeled carrier is offered within
 * ACME_LITTER_REACH (3 m, config.cpp) of its point, and every such point lies on the thing, so a condition
 * that asks for [unit, thing] call acme_sked_fnc_reach <= 3 never hides an action that ACE shows ("i want the
 * range of all ace options for the sked or talon to be the same so it's easier to see them", mavis 2026-12-11).
 * Arguments: 0: unit, 1: thing. Returns: metres.
 */
params ["_unit", "_thing"];
if (isNull _unit || {isNull _thing}) exitWith {1e9};
private _p = _thing worldToModel (ASLToAGL getPosASL _unit);
(0 boundingBoxReal _thing) params ["_min", "_max"];
private _gap = [0, 1, 2] apply {(((_min select _x) - (_p select _x)) max 0) max ((_p select _x) - (_max select _x))};
// (his feet: a man stands up to 1.8 m over what he reaches, so the height counts only past that)
_gap set [2, (((_gap select 2) - ([0, 1.8] select ((_p select 2) < (_min select 2) || {(_p select 2) > (_max select 2)}))) max 0)];
vectorMagnitude _gap
