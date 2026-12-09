/* Physical patient connection. Existing devices can still be stopped and recovered. */
params ["_patient", ["_interface", "INVASIVE"]];
if (isNull _patient || {_patient getVariable ["ACM_airway_RecoveryPosition_State", false]}) exitWith {false};
if (_interface == "MASK") exitWith {[_patient] call ACME_fnc_ventNivEligible};
if (_interface != "INVASIVE") exitWith {false};

(_patient getVariable ["ACME_ETT_Inserted", false] && {_patient getVariable ["ACME_ETT_CuffInflated", false]})
    || {(_patient getVariable ["ACM_airway_AirwayItem_Oral", ""]) isEqualTo "SGA"}
    || {_patient getVariable ["ACM_airway_SurgicalAirway_State", false]
        && {_patient getVariable ["ACM_airway_SurgicalAirway_TubeInserted", false]}
        && {_patient getVariable ["ACM_airway_SurgicalAirway_CuffInflated", false]}}
