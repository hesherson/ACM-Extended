#include "..\script_component.hpp"
/*
 * Author: Blue
 * Refill one empty oxygen tank in unit inventory. Each empty refills to its own full class (M9 to M9,
 * D to D), so it comes back with its own full charge. One tank per use; the M9 is taken first.
 *
 * Arguments:
 * 0: Unit <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_breathing_fnc_refillOxygenTank;
 *
 * Public: No
 */

params ["_unit"];

private _tank = [];
{
    if ([_unit, _x select 1] call ACME_fnc_itemTake) exitWith {_tank = _x;};
} forEach (call ACME_fnc_oxygenTankTypes);
if (count _tank == 0) exitWith {};
_tank params ["_fullClass", "_emptyClass"];

_unit call ACEFUNC(common,goKneeling);

[8, [_unit, _fullClass, _emptyClass], {
    params ["_args"];
    _args params ["_unit", "_fullClass"];

    [_unit, _fullClass] call ACEFUNC(common,addToInventory);
    [LSTRING(RefillOxygenTank_Complete), 1.5, _unit] call ACEFUNC(common,displayTextStructured);
}, {
    params ["_args"];
    _args params ["_unit", "", "_emptyClass"];

    [_unit, _emptyClass] call ACEFUNC(common,addToInventory);
    [LSTRING(RefillOxygenTank_Cancelled), 1.5, _unit] call ACEFUNC(common,displayTextStructured);
}, LSTRING(RefillOxygenTank_Progress)] call ACEFUNC(common,progressBar);
