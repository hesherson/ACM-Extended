// Gloves first: a medic who starts a treatment with bare hands puts the nitrile gloves on as the opening part of that
// treatment (the quick donning gesture plays over the treatment's own start), and the treatment begins at once.
// Called at the top of ACM's treatment bridge (core overrides fnc_treatment.sqf) with that call's arguments. It never
// holds the treatment back any more: it always returns false (2026-12-09, mavis: "get rid of the delay in treatment
// ... include the initial glove donning action in the treatment"; it used to wait 1.55 s for the gloves).
params ["_args"];
_args params [["_medic", objNull], ["_patient", objNull], ["_bodyPart", ""], ["_classname", ""]];
if (isNull _medic || {!local _medic} || {!alive _medic}) exitWith {false};
if !(missionNamespace getVariable ["ACME_examGloves_enabled", true]) exitWith {false};
if ((_medic getVariable ["ACME_examGloves_state", []]) isNotEqualTo []) exitWith {false};
// menus, stopping, and debug commands are not hands-on care
if (_classname in ["ACME_StopDirectPressure", "OpenTransfusionMenu", "ACME_OpenPlateCarrierInventory", "ACME_FlushLine",
    "ACME_DebugInduceSeizure", "ACM_ContinuousAction"]) exitWith {false};
if (isNull _patient || {!(_args call ace_medical_treatment_fnc_canTreatCached)}) exitWith {false};
if ([_medic, _patient] call ACME_fnc_examGlovesOn) then {
    diag_log format ["[ACME gloves] gloves on with %1 (no delay)", _classname];
};
false
