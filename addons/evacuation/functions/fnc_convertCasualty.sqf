#include "..\script_component.hpp"
/*
 * Author: Blue
 * Handle converting casualty from player to AI.
 *
 * Arguments:
 * 0: Medic <OBJECT>
 * 1: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player, cursorTarget] call ACM_evacuation_fnc_convertCasualty;
 *
 * Public: No
 */

params ["_medic", "_patient"];

private _group = group _patient;

_patient setVariable [QGVAR(TargetGroup), _group, true];

private _casualtySide = GET_SIDE_NUM(side _group);

_patient setVariable [QGVAR(CasualtySide), _casualtySide, true];

[false, _casualtySide] call FUNC(setCasualtyTicket);

[QGVAR(createReinforcementAndSwitch), [_patient], _patient] call CBA_fnc_targetEvent;

_patient setVariable [QGVAR(casualtyTicketClaimed), true, true];
// (B452: the evacuation point leaves him alone for some seconds, until his player has moved on, see fnc_pointCasualties.sqf)
_patient setVariable [QGVAR(convertedAt), CBA_missionTime, true];
_patient setVariable [QACEGVAR(medical_statemachine,AIUnconsciousness), true, true];

[{
    params ["_medic", "_patient"];

    _patient disableAI "ALL";

    // (made with the first one, gone with the last: before, every machine that joined left an empty group behind)
    if (isNull (missionNamespace getVariable [QGVAR(CasualtyGroup), grpNull])) then {
        GVAR(CasualtyGroup) = createGroup [civilian, true];
    };
    [_patient] joinSilent GVAR(CasualtyGroup);
    [LLSTRING(ConvertCasualty_Complete), 1.5, _medic] call ACEFUNC(common,displayTextStructured);
}, [_medic, _patient], 2] call CBA_fnc_waitAndExecute;
