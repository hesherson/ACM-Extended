// Normal admission, compression-driven transport, or no forward flow.
params ["_patient"];
private _spontaneous = !(_patient getVariable ["ace_medical_inCardiacArrest", false])
    && {([_patient] call ace_medical_status_fnc_getCardiacOutput) > 0.0001};
if (_spontaneous) exitWith {1};
if ([_patient] call ACM_core_fnc_cprActive) exitWith {0.25};
0
