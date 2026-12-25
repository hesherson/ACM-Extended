#include "..\script_component.hpp"
/*
 * Author: Blue
 * Make target/unit replace gas mask filter.
 *
 * Arguments:
 * 0: Target <OBJECT>
 * 1: Unit <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_CBRN_fnc_replaceFilter;
 *
 * Public: No
 */

params ["_target", ["_unit", objNull]];

private _medic = [_unit, _target] select (isNull _unit);
// the wearer's own spare filter first, otherwise the medic's
private _supplier = [_medic, _target] select ([_target] call FUNC(hasFilter));

_medic call ACEFUNC(common,goKneeling);

[3, [_target, _medic, _supplier], {
    params ["_args"];
    _args params ["_target", "_medic", "_supplier"];

    if !([_supplier] call FUNC(hasFilter)) exitWith {};

    _supplier removeItem "ACME_GasMaskFilter";
    // public: the filter is read, and used up, on the wearer's own machine
    _target setVariable [QGVAR(Filter_State), DEFAULT_FILTER_CONDITION, true];

    [LLSTRING(GasMask_ReplaceFilter_Complete), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
}, {}, LLSTRING(GasMask_ReplaceFilter_Progress), {true}, ["isNotInside"]] call ACEFUNC(common,progressBar);
