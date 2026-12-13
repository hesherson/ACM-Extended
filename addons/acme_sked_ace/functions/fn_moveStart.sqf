/*
 * B439: someone starts moving a casualty, the litter he lies on, or the carrier that litter is docked on. Called once,
 * where the move is accepted (mostly the server; ACE's own drag and carry of the body on the dragger's machine).
 *
 * ("ensure that fixed animations like CPR or BVM cancel immediately if the litter is moved by someone ... if an HPMK is
 * staged and is has not been wrapped before moving a casualty that it does it automatically", 2026-12-12.)
 *
 * One global event per casualty, "acme_patient_moving" [casualty, kind]: every machine ends its own CPR, bagging and
 * other held treatment on him at once (XEH_postInit.sqf), and the server wraps an HPMK that is laid out under him
 * but not wrapped (fn_moveWrap.sqf). Nothing runs per frame.
 *
 * Arguments: 0: the casualty, his litter, or a wheeled carrier; 1: what starts (for the log): "drag", "carry",
 *   "lift", "front", "pull", "mount", "unmount", "transfer", "vehicle", "aceDrag", "aceCarry"
 */
params [["_object", objNull, [objNull]], ["_kind", "", [""]]];
if (isNull _object) exitWith {};
private _litter = if (_object isKindOf "ACME_WheeledLitterCarrier") then {_object getVariable ["acme_cartLitter", objNull]} else {_object};
if (isNull _litter) exitWith {};
private _patient = if (_litter isKindOf "CAManBase") then {_litter} else {_litter getVariable ["acme_sked_patient", objNull]};
if (isNull _patient) exitWith {};
["acme_patient_moving", [_patient, _kind]] call CBA_fnc_globalEvent;
