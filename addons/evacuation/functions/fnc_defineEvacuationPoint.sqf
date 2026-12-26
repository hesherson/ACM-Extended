#include "..\script_component.hpp"
/*
 * Author: Blue
 * Add actions to object to perform evacuation.
 *
 * Arguments:
 * 0: Reference Object <OBJECT>
 * 1: Side <NUMBER>
 *   0: BLUFOR
 *   1: REDFOR
 *   2: GREENFOR
 * 2: Interaction Point Distance <NUMBER>
 * 3: Interaction Point Position <ARRAY>
 *
 * Return Value:
 * None
 *
 * Example:
 * [_object, 0, 4, [0,0,0]] call ACM_evacuation_fnc_defineEvacuationPoint;
 *
 * Public: No
 */

params ["_object", ["_side", 0], ["_distance", 4], ["_position", [0,0,0]]];

_object setVariable [QGVAR(EvacuationSide), GET_SIDE(_side), true];

private _actions = [];

_actions pushBack (["ACM_Evacuation_EvacuatePatient",
LLSTRING(EvacuatePatient),
"",
{
    params ["_object", "_unit"];

    private _casualty = _unit getVariable [QACEGVAR(dragging,carriedObject), objNull];

    if (alive _casualty) then {
        [_unit, _casualty] call ACEFUNC(dragging,dropObject_carry);

        // (read before he is deleted: from a deleted unit it is always 0, and every ticket went to BLUFOR)
        private _casualtySide = _casualty getVariable [QGVAR(CasualtySide), 0];
        deleteVehicle _casualty;
        [true, _casualtySide] call FUNC(setCasualtyTicket);
        [LLSTRING(EvacuatePatient_Success), 2, _unit] call ACEFUNC(common,displayTextStructured);
    };
},
{
    params ["_object", "_unit"];

    if !(_unit getVariable [QACEGVAR(dragging,isCarrying), false]) exitWith {false};

    private _casualty = _unit getVariable [QACEGVAR(dragging,carriedObject), objNull];
    private _casualtySide = _casualty getVariable [QGVAR(CasualtySide), 0];

    private _evacuationSide = _object getVariable [QGVAR(EvacuationSide), sideEmpty];

    if (_evacuationSide == sideEmpty) exitWith {false};
    if (_evacuationSide != GET_SIDE(_casualtySide)) exitWith {false};

    ((_casualty getVariable [QGVAR(casualtyTicketClaimed), false]) && IS_UNCONSCIOUS(_casualty));
}, {}, [], _position, _distance] call ACEFUNC(interact_menu,createAction));

// B452: everybody who lies there at once, on litters too: until now each had to be picked up and carried to the point.
_actions pushBack (["ACM_Evacuation_EvacuateCasualties",
LLSTRING(EvacuateCasualties),
"",
{
    params ["_object", "_unit", "_args"];
    _args params ["_position", "_radius"];

    [QGVAR(evacuateCasualties), [_unit, _object, _position, _radius]] call CBA_fnc_serverEvent;
},
{
    params ["_object", "_unit", "_args"];
    _args params ["_position", "_radius"];

    if (_unit getVariable [QACEGVAR(dragging,isCarrying), false]) exitWith {false};
    // (asked twice a second at most, not every frame the menu is open)
    ([[_object, _position, _radius], FUNC(pointCasualties), _object, QGVAR(lyingHere), 0.5] call ACEFUNC(common,cachedCall)) isNotEqualTo []
}, {}, [_position, _distance max 10], _position, _distance, nil, {
    params ["_object", "", "", "_action"];
    _action set [1, format [LLSTRING(EvacuateCasualties_Count), count ((_object getVariable [QGVAR(lyingHere), [0, []]]) param [1, []])]];
}] call ACEFUNC(interact_menu,createAction));

// The new entry is shown to everybody who stands there with free hands. Where the point is the middle of a thing that has
// a menu of its own, it goes into that menu and not on top of it as a second node on the same spot.
private _own = [[], ["ACE_MainActions"]] select (_position isEqualTo [0,0,0] && {isClass (configOf _object >> "ACE_Actions" >> "ACE_MainActions")});
[_object, 0, [], _actions select 0] call ACEFUNC(interact_menu,addActionToObject);
[_object, 0, _own, _actions select 1] call ACEFUNC(interact_menu,addActionToObject);
