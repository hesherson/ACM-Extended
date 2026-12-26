#include "..\script_component.hpp"
/*
 * Author: mavis
 * Server: evacuates everybody who lies at an evacuation point (B452). The server looks who lies there itself: two medics
 * who click together evacuate nobody twice, and each casualty gives back one ticket.
 * A litter stays behind, empty.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Evacuation Point Object <OBJECT>
 * 2: Centre, in the object's own axes <ARRAY>
 * 3: Radius in meters <NUMBER>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, _object, [0,0,0], 10] call ACM_evacuation_fnc_evacuatePoint;
 *
 * Public: No
 */

params ["_medic", "_object", ["_position", [0,0,0]], ["_radius", 10]];
if (!isServer || {isNull _object}) exitWith {};

private _count = 0;
{
    if !(_x getVariable [QGVAR(evacuated), false]) then {
        _x setVariable [QGVAR(evacuated), true];
        // (read before he is deleted, as in fnc_defineEvacuationPoint.sqf)
        private _casualtySide = _x getVariable [QGVAR(CasualtySide), 0];
        deleteVehicle _x;
        [true, _casualtySide] call FUNC(setCasualtyTicket);
        _count = _count + 1;
    };
} forEach ([_object, _position, _radius] call FUNC(pointCasualties));

private _text = if (_count > 0) then {[LSTRING(EvacuateCasualties_Success), _count]} else {LSTRING(EvacuateCasualties_None)};
[QACEGVAR(common,displayTextStructured), [_text, 2], _medic] call CBA_fnc_targetEvent;
