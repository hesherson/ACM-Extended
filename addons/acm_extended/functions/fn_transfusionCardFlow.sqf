/* Pause/play on a bag card. Flow belongs to the access the bag hangs on, so this is the same
   single toggle the native Pause/Resume button runs; no second writer and no local state. */
disableSerialization;
params ["_button"];
private _display = ctrlParent _button;
if (isNull _display || {!isNull (findDisplay 86200)} || {!isNull (findDisplay 84000)}) exitWith {true};
// The same observers the native stop button carries: an unrelated action cancels pending intent only.
uiNamespace setVariable ["ACME_lineWarmerConfirm",[]];
["cancel"] call ACME_fnc_piggybackWorkflow;
call ACM_circulation_fnc_TransfusionMenu_ToggleIVFlow;
true
