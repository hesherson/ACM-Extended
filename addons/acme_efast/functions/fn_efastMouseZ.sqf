// ACME eFAST (dev only): the mouse wheel turns the probe about the skin normal, 15 degrees a notch
// (ACME_EFAST_wheelStep). Wheel up turns the marker counterclockwise as the medic looks down on the probe.
// [[controlOrDisplay, z], source] call ACME_fnc_efastMouseZ
// _source names who sent the event ("surface", "display"; a test uses its own name). One notch can reach both the
// surface control and the display: an event from a second source in the same frame is that same notch and is
// dropped. Several notches from one source in a frame all count.
// The one implementation is the library's ACME_EFAST_fnc_mouseZ (proof 2's EFP_fnc_mouseZ).
disableSerialization;
params [["_evt", [], [[]]], ["_source", "", [""]]];
if !(missionNamespace getVariable ["ACME_EFAST_on", false]) exitWith {};
private _z = _evt param [1, 0];
if !(_z isEqualType 0) exitWith {};
if (_z == 0) exitWith {};

private _frame = diag_frameNo;
if ((ACME_EFAST_zSeen select 0) == _frame && {(ACME_EFAST_zSeen select 1) != _source}) exitWith {};
ACME_EFAST_zSeen = [_frame, _source];
[displayNull, _z] call ACME_EFAST_fnc_mouseZ;
