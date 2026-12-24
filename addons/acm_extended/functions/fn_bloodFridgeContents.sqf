// open the blood fridge contents screen.
// call it as [_fridge] call ACME_fnc_bloodFridgeContents.
// the interaction menu could only ever be a list of take actions, which tells a medic nothing until they have
// already committed to opening the door. this is the fridge itself: what is in it, by type, and how long the cold
// chain has left to run.
params ["_fridge"];
if (isNull _fridge) exitWith {};
private _anchor = _fridge getVariable ["ACME_bf_anchor", _fridge];
uiNamespace setVariable ["ACME_bfc_fridge", _anchor];
if !(createDialog "ACME_BloodFridgeContents_Dialog") exitWith {
    ["Could not open the fridge.", 2] call ace_common_fnc_displayTextStructured;
};
// the list closes when the medic is moved away from the fridge (its menu reaches 4 m) or the fridge is deleted. twice a
// second is enough for a list, and the check ends with the window.
[{
    params ["_args", "_handle"];
    _args params ["_display", "_medic", "_anchor"];
    if (isNull _display) exitWith {[_handle] call CBA_fnc_removePerFrameHandler;};
    if !([_medic, _anchor, _display, 4, "fridge"] call ACME_fnc_windowContact) then {_display closeDisplay 2;};
}, 0.5, [uiNamespace getVariable ["ACME_bfc_dlg", displayNull], ACE_player, _anchor]] call CBA_fnc_addPerFrameHandler;
