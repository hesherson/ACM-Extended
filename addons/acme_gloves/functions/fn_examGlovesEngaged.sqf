// Whether a gloved medic is still at work on his casualty, so that the gloves stay on past the linger time: holding
// direct pressure, in a continuous maneuver (BVM, CPR, a surgical airway...), in an ACE progress bar, or with the
// medical menu or a procedure's dialog open on that casualty.
params ["_unit", "_patient"];
if (isNull _patient) exitWith {false};
if (_unit getVariable ["ACME_DP_Active", false]) exitWith {true};
if (_unit getVariable ["ACM_circulation_isPerformingCPR", false]) exitWith {true};
if (_unit getVariable ["ACM_breathing_isUsingBVM", false]) exitWith {true};
private _session = _unit getVariable ["ACM_core_ContinuousAction_Session", []];
if (_session isNotEqualTo [] && {(_session select 0) isEqualTo _patient}
    && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}) exitWith {true};
if (_unit isNotEqualTo ACE_player) exitWith {false};
// an ACE progress bar (treatment in progress) or the medical menu / a procedure's dialog on this casualty
if (!isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])) exitWith {true};
dialog && {(missionNamespace getVariable ["ace_medical_gui_target", objNull]) isEqualTo _patient}
