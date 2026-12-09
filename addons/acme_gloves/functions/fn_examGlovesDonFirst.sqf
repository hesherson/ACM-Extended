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
// The donning gesture holds the arms for about 1.8 s. A treatment shorter than GESTURE_MIN would never show its own
// animation under it (2026-12-09, mavis: "bandaging animation does not work when starting it as the initial
// treatment option"), so there the gloves are simply on and the treatment's animation plays as usual.
#define GESTURE_MIN 5
private _time = 0;
private _config = configFile >> "ace_medical_treatment_actions" >> _classname >> "treatmentTime";
if (isNumber _config) then {_time = getNumber _config;};
if (isText _config) then {
    private _code = getText _config;
    // the text names a function, names a setting (a number, e.g. ace_medical_treatment_treatmentTimeTourniquet) or is code
    private _fnc = if (isNil _code) then {compile _code} else {missionNamespace getVariable _code};
    private _got = if (_fnc isEqualType {}) then {[_medic, _patient, _bodyPart, _classname, objNull, ""] call _fnc} else {_fnc};
    if (!isNil "_got" && {_got isEqualType 0}) then {_time = _got;};
};
private _quiet = _time < GESTURE_MIN;
_medic setVariable ["ACME_examGloves_quiet", _quiet];
private _on = [_medic, _patient] call ACME_fnc_examGlovesOn;
_medic setVariable ["ACME_examGloves_quiet", nil];
if (_on) then {
    diag_log format ["[ACME gloves] gloves on with %1 (no delay, %2 s, gesture %3)", _classname, _time, !_quiet];
};
false
