#include "..\script_component.hpp"
/*
 * Author: Blue
 * Goes on with what was running for a casualty on the machine that had them before (ACME_fnc_ownerResumeWorkers):
 * an IV site that is going bad, a lozenge in the cheek.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Example:
 * [player] call ACM_circulation_fnc_resumeWorkers;
 *
 * Public: No
 */

params ["_patient"];

if (!local _patient || {!alive _patient}) exitWith {};

// (with the server's setting off no site ever gets worse, see fnc_setIVComplication.sqf)
if (GVAR(IVComplicationsDeteriorate) && {(GET_IV_COMPLICATIONS_PAIN(_patient)) isNotEqualTo ACM_IV_PLACEMENT_DEFAULT_0
    || {(GET_IV_COMPLICATIONS_FLOW(_patient)) isNotEqualTo ACM_IV_PLACEMENT_DEFAULT_0}}) then {
    [_patient, 0, "body", 0] call FUNC(handleIVComplication);
};

private _lozenge = _patient getVariable [QGVAR(LozengeItem), ""];
if (_lozenge != "") then {
    [objNull, _patient, _lozenge, true] call FUNC(setLozengeLocal);
};
