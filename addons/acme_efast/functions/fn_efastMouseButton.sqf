// ACME eFAST (dev only): a mouse button went down on the scan's surface control or its display
// ([controlOrDisplay, button, x, y, shift, ctrl, alt]). The right button (1) ends the scan. Both the surface and
// the display send the same click: the second call finds the scan stopped. Esc needs nothing here: it closes
// the window, and the window's onUnload ends the scan.
// Returns true when the click was the scan's.
disableSerialization;
params ["", ["_button", -1]];
if !(missionNamespace getVariable ["ACME_EFAST_on", false]) exitWith {false};
if (_button isEqualTo 1) exitWith {
    ["right mouse button"] call ACME_fnc_efastStop;
    true
};
false
