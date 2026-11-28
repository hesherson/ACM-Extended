/* Portable cylinders cannot satisfy fixed facility/vehicle oxygen actions. No inventory mutation. */
params [["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]], ["_source", "facility", [""]]];
if (isNull _medic || {isNull _patient}) exitWith {false};
switch (_source) do {
    // Either portable tank (M9 or D) with charge left; the same rule picks which one the BVM draws.
    case "portable": {([_medic] call ACME_fnc_oxygenTankCarried) != ""};
    case "vehicle": {[_medic] call ace_medical_treatment_fnc_isInMedicalVehicle
        || {[_patient] call ace_medical_treatment_fnc_isInMedicalVehicle}};
    case "facility": {[_medic] call ace_medical_treatment_fnc_isInMedicalFacility
        || {[_patient] call ace_medical_treatment_fnc_isInMedicalFacility}};
    default {false};
}
