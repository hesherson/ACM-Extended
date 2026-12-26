params ["_box"];
if (isNull _box || {ACE_player distance _box>4}) exitWith {};
uiNamespace setVariable ["ACME_CLR_Box",_box];
uiNamespace setVariable ["ACME_CLR_Id","world"];
if (createDialog "ACME_CoolerManager_Dialog") then {
    // B451: opened on a box in the world, so it closes when that box is deleted (fn_equipmentCoolerVisualTick.sqf)
    (uiNamespace getVariable ["ACME_CLR_DLG",displayNull]) setVariable ["ACME_CLR_World",true];
};
[ACE_player,_box,true] remoteExecCall ["ACME_fnc_equipmentCoolerLease",2];
