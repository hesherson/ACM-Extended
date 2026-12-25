/* The LifePak's readings, beeps, alarm and leash run on the machine that owns the casualty. When that machine leaves (a
   player with AI in his squad, a headless client, the casualty himself) the new owner starts them again; before this the
   numbers stayed at the last values and the medic could not use a LifePak on anybody else.
   _this is [_patient, _askOnly]. Returns whether the readings have to be started here. */
params ["_patient", ["_askOnly", false]];
if (isNull _patient || {!local _patient} || {(_patient getVariable ["ACM_circulation_AED_PFH", -1]) != -1}
    || {!([_patient] call ACM_circulation_fnc_hasAED)}) exitWith {false};
private _medic = _patient getVariable ["ACME_aed_medic", objNull];
// a medic who has another casualty on his LifePak by now has nothing to do with these sensors
if (!isNull _medic && {(_medic getVariable ["ACM_circulation_AED_Target_Patient", objNull]) isNotEqualTo _patient}) exitWith {false};
if (!_askOnly) then {[_medic, _patient, true] call ACM_circulation_fnc_handleAED;};
true
