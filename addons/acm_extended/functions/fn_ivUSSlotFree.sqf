/* Simple checks the intended slot before charging for a puncture. Both
   modes check it again when threading, in case another provider used it. */
params ["_part","_site",["_ij",false]];
private _patient = uiNamespace getVariable ["ACME_IV_Patient",objNull];
private _row = ["ej","body","leftarm","rightarm","leftleg","rightleg"] find _part;
if (isNull _patient || {_row < 0} || {_row == 1}) exitWith {false};
private _index = if (_part == "ej") then {
    if (_ij) then {2} else {["left","right"] find _site}
} else {
    ["upper","middle","lower"] find _site
};
private _placements = _patient getVariable ["ACM_circulation_IV_Placement",[]];
_index >= 0 && {((_placements param [_row,[]]) param [_index,0]) == 0}
