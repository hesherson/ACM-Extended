// A native vehicle seat owns its occupant's pose during loading and stowage.
params ["_patient"];
private _litter = _patient getVariable ["acme_sked_litter", objNull];
if (isNull _litter || {!isNull objectParent _patient}
    || {_patient getVariable ["acme_sked_loading", false]}
    || {(_litter getVariable ["acme_sked_patient", objNull]) isNotEqualTo _patient}) exitWith {""};
[_patient, _litter] call acme_sked_fnc_patientPose
