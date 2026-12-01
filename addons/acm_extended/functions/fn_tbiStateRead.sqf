// An older public object-variable update may arrive after a newer private sample.
// Only this ownership period's exact state may be used as input to another treatment.
params ["_patient"];
private _state = _patient getVariable ["ACME_tbi_State", createHashMap];
if (local _patient) then {_state = _patient getVariable ["ACME_tbi_ownerState", _state];};
_state
