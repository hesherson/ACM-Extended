/* Clear a spent guided puncture without committing a line or refunding it.
   The IJ also uses this to release the local controls at owner handoff. */
disableSerialization;
params ["_d"];
if !((uiNamespace getVariable ["ACME_IV_InsSite",""]) in ["usneck","uslimb","pij","pijmiss"]) exitWith {};
{
    uiNamespace setVariable ["ACME_IV_"+(_x select 0),_x select 1];
} forEach [["InsSite",""],["InsStage",""],["InsFrame",0],["InsPin",[]],["InsProg",0],
    ["InsHit",false],["InsFunded",false],["Held","none"],["Dragging",false],["Stage","ready"]];
{
    _d setVariable ["ACME_IV_US"+(_x select 0),_x select 1];
} forEach [["Needle",[]],["Tip",[]],["Shape",[]],["Choice",""],["Seated",false],["Risk",[]],["AimText",""]];
private _cath = uiNamespace getVariable ["ACME_IV_CathCtrl",controlNull];
if (!isNull _cath) then {_cath ctrlShow false;};
[] call ACME_fnc_ivMinigameRefreshBandSlot;
