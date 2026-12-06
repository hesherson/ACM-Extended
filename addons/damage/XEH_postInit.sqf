#include "script_component.hpp"

[QGVAR(wrapBruisesLocal), LINKFUNC(wrapBruisesLocal)] call CBA_fnc_addEventHandler;
[QGVAR(wrapBodyPartLocal), LINKFUNC(wrapBodyPartLocal)] call CBA_fnc_addEventHandler;

[QGVAR(handleCoagulationPFH), LINKFUNC(handleCoagulationPFH)] call CBA_fnc_addEventHandler;
[QGVAR(handleIBCoagulationPFH), LINKFUNC(handleIBCoagulationPFH)] call CBA_fnc_addEventHandler;

// B400: a clot loop that finds its patient now owned by another machine retires and sends this to the new owner,
// which restarts whatever applies. Every start below is idempotent (each checks its own local PFH id).
["ACME_hemo_resumeLoops", {
    params ["_patient"];
    if (isNull _patient || {!local _patient} || {!alive _patient}) exitWith {};
    if (EGVAR(circulation,coagulationClotting) && {EGVAR(circulation,coagulationClottingAffectAI) || {isPlayer _patient}}) then {
        [_patient] call FUNC(handleCoagulationPFH);
        [_patient] call FUNC(handleIBCoagulationPFH);
    };
    [_patient, true] call EFUNC(breathing,handleHemothorax);
    if (!isNil "ACME_fnc_rebleedWatch") then {[_patient] call ACME_fnc_rebleedWatch;};
}] call CBA_fnc_addEventHandler;

// B107: bandages provide progressive hemostasis while their treatment timer is running.  State lives on the
// patient owner so the circulation/wound calculations never depend on the provider's locality.
[QGVAR(bandageProgressStart), LINKFUNC(bandageProgressStart)] call CBA_fnc_addEventHandler;
[QGVAR(bandageProgressStop), LINKFUNC(bandageProgressStop)] call CBA_fnc_addEventHandler;

GVAR(BandageProgressClasses) = [
    "BasicBandage",
    "FieldDressing",
    "PackingBandage",
    "ElasticBandage",
    "QuikClot",
    "PressureBandage",
    "EmergencyTraumaDressing",
    "ACME_PackJunctional",
    "ACME_WrapJunctional"
];

{
    [_x, {
        params ["_medic", "_patient", "", "_classname"];
        if !(_classname in GVAR(BandageProgressClasses)) exitWith {};
        private _token = _medic getVariable ["ACME_BandageProgressToken", ""];
        if (_token isEqualTo "") exitWith {};
        [QGVAR(bandageProgressStop), [_patient, _token], _patient] call CBA_fnc_targetEvent;
        _medic setVariable ["ACME_BandageProgressToken", nil];
    }] call CBA_fnc_addEventHandler;
} forEach ["ace_treatmentSucceded", "ace_treatmentFailed"];
