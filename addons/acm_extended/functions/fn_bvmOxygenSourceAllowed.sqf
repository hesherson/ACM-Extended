/* Portable cylinders cannot satisfy fixed facility/vehicle oxygen actions. No inventory mutation. */
params [["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]], ["_source", "facility", [""]], ["_delivering", false, [true]]];
if (isNull _medic || {isNull _patient}) exitWith {false};
switch (_source) do {
    // Either portable tank (M9 or D) with charge left; the same rule picks which one the BVM draws.
    case "portable": {([_medic] call ACME_fnc_oxygenTankCarried) != ""};
    case "vehicle": {[_medic] call ace_medical_treatment_fnc_isInMedicalVehicle
        || {[_patient] call ace_medical_treatment_fnc_isInMedicalVehicle}};
    case "facility": {
        private _atFacility = {
            params ["_unit"];
            private _classes = missionNamespace getVariable ["ace_medical_treatment_facilityClasses", []];
            private _isFacility = {typeOf _x in _classes || {_x getVariable ["ace_medical_isMedicalFacility", false]}};
            private _eye = eyePos _unit;
            ((_unit nearObjects 7.5) findIf _isFacility >= 0)
                || {(lineIntersectsWith [_eye, _eye vectorAdd [0,0,10], _unit]) findIf _isFacility >= 0}
        };
        private _available = {
            params ["_unit"];
            if (_delivering) exitWith {[_unit] call _atFacility};
            [[_unit], _atFacility, _unit, "ACME_bvmFacilityCache", 1, []] call ace_common_fnc_cachedCall
        };
        [_medic] call _available || {[_patient] call _available}
    };
    default {false};
}
