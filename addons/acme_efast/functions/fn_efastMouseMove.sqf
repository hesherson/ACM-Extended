// ACME eFAST (dev only): the mouse moved. One entry point for the two events ACME_fnc_efastBegin wires up:
//   the surface control's MouseMoving / MouseHolding: [control, x, y], the cursor's place in dialog UI
//     coordinates. Stored in ACME_EFAST_cursor; in cursor mode (ACME_EFAST_mouseMode 0, the default) the tick moves
//     the probe to it.
//   the display's MouseMoving: [display, dx, dy], movement. In relative mode (ACME_EFAST_mouseMode 1) each event
//     pushes the probe over the skin in that direction, as proof 2's EFP_fnc_mouseMoving did (the one
//     implementation is the library's ACME_EFAST_fnc_mouseMoving; sensitivity ACME_EFAST_sens).
// The two do not report in the same basis (fn_laryngoInit.sqf found that out): they are told apart by who sent
// the event and never mixed. A scripted [displayNull, dx, dy] counts as the display's.
disableSerialization;
params [["_src", displayNull], ["_a", 0], ["_b", 0]];
if !(missionNamespace getVariable ["ACME_EFAST_on", false]) exitWith {};
if !((_a isEqualType 0) && {_b isEqualType 0} && {finite _a} && {finite _b}) exitWith {};

if (_src isEqualType controlNull) exitWith {
    ACME_EFAST_cursor = [_a, _b];
};
if ((missionNamespace getVariable ["ACME_EFAST_mouseMode", 0]) != 1) exitWith {};
[_src, _a, _b] call ACME_EFAST_fnc_mouseMoving;
