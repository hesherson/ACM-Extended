// Only the live wheeled mount raises the patient. A seat point may sit between litter and carrier.
params ["_patient"];
if (isNull _patient || {isNil "acme_sked_fnc_holder"}) exitWith {false};
private _litter = _patient getVariable ["acme_sked_litter", objNull];
!isNull _litter && {([_litter] call acme_sked_fnc_holder) isKindOf "ACME_WheeledLitterCarrier"}
