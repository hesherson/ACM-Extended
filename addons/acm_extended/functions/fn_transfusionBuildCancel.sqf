/* B443: Escape in the transfusion menu cancels the bag that is being built, so a wrong pick can be undone without
 * closing the menu. It covers a Y set with its blood armed or its saline paired, the Y build beat, the draw of its
 * blood from a cooler, and the spike beat of a single bag. Nothing is consumed before a beat completes, so every
 * part stays where it was. A unit already taken out of a cooler for the build stays in the medic's inventory.
 * Returns true when something was canceled; the caller then keeps the menu open. */
private _display = findDisplay 86000;
if (isNull _display) exitWith {false};
private _yArmed = (missionNamespace getVariable ["ACME_yPending", ""]) != ""
    || {(missionNamespace getVariable ["ACME_yPendingSaline", ""]) != ""};
private _yBuilding = (missionNamespace getVariable ["ACME_yBuildPending", []]) isNotEqualTo [];
private _yDrawing = (missionNamespace getVariable ["ACME_yCoolerDrawPending", []]) isNotEqualTo [];
// Only a bag spike carries its own session, so only that beat can be stopped safely here.
private _spike = missionNamespace getVariable ["ACME_spikingActive", []];
private _spiking = _spike isEqualType [] && {count _spike == 3};
if (!_yArmed && {!_yBuilding} && {!_yDrawing} && {!_spiking}) exitWith {false};
{
    missionNamespace setVariable [_x select 0, _x select 1];
} forEach [
    ["ACME_yPending", ""], ["ACME_yPendingData", ""], ["ACME_yPendingSaline", ""], ["ACME_yPendingSalineData", ""],
    ["ACME_yPendingBloodVol", 0], ["ACME_yPendingSalineVol", 0], ["ACME_yPendingBloodUsedId", ""],
    ["ACME_yPendingSalineUsedId", ""], ["ACME_yPendingBloodUsedRow", []], ["ACME_yPendingSalineUsedRow", []],
    ["ACME_yPendingPatient", objNull], ["ACME_ySelExactVol", 0], ["ACME_ySelUsedId", ""], ["ACME_ySelUsedRow", []],
    // The queued build and draw callbacks each check that they still own their request, so clearing it here
    // retires them without touching any inventory.
    ["ACME_yBuildPending", []], ["ACME_yBuildingActive", -1], ["ACME_yCoolerDrawPending", []]
];
if (_spiking) then {missionNamespace setVariable ["ACME_spikingActive", []];};
call ACME_fnc_transfusionFilterInventory;
call ACME_fnc_updateTransfusionControls;
["Bag build canceled.", 2, ACE_player] call ace_common_fnc_displayTextStructured;
true
