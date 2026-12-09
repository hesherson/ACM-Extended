// B430: a card's hover or focus flag, written by its MouseEnter/MouseExit/SetFocus/KillFocus handlers. The cards
// are painted again only when the flag really changes: the engine repeats focus events while a layout pass shows,
// hides or moves controls, and a repaint for every repeat is how the pass came to call itself (see the note at the
// top of fn_updateTransfusionCards.sqf).
params [["_control",controlNull,[controlNull]],["_flag","",[""]],["_on",false,[false]]];
if (isNull _control || {_flag == ""}) exitWith {};
private _group = ctrlParentControlsGroup _control;
if (isNull _group || {(_group getVariable [_flag,false]) isEqualTo _on}) exitWith {};
_group setVariable [_flag,_on];
[ctrlParent _control] call ACME_fnc_updateTransfusionCards;
