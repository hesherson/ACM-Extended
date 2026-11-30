/* The physical circuit determines the selectable rows on a deployed device. */
params ["_target", "_screen"];
private _preset = uiNamespace getVariable ["ACME_vent_presetMode", false];
private _mask = !_preset && {_target getVariable ["ACME_vent_nivMask", false]};
if (_screen == "mode") exitWith {
    if (_mask) then {["CPAP PS HF"]} else {["SIMV VC PS","IMV VC (CPR)","SIMV PC","CPAP PS HF"]}
};
if (_preset) exitWith {["INVASIVE","NON INVASIVE","NEBULIZER"]};
if (_mask) then {["NON INVASIVE"]} else {["INVASIVE"]}
