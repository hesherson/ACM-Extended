// NRB compatibility is intentionally narrow.
// A non-rebreather may coexist with no adjunct, an OPA and/or an NPA.
// Advanced airways (i-gel/SGA, ETT, surgical airway) occupy or bypass the mask interface and require BVM/vent support.
// B409 ("ensure that the NRB cannot be placed if they have an i-gel or ETT", 2026-11-28): with true as the second
// argument it returns the name of what is in the way ("" when nothing is), for the one-line notice the medic gets:
// "NRB not placed: i-gel in place." / "... ETT ..." / "... surgical airway ..." / "... ventilator mask ...".
params [["_patient", objNull, [objNull]], ["_name", false, [false]]];
if (isNull _patient) exitWith {[false, ""] select _name};

private _oral = toUpperANSI (_patient getVariable ["ACM_airway_AirwayItem_Oral", ""]);
private _ett = _patient getVariable ["ACME_ETT_Inserted", false];
private _surgical = _patient getVariable ["ACM_airway_SurgicalAirway_TubeInserted", false];

if (_name) exitWith {
    if (_ett) exitWith {"ETT"};
    if (_oral == "SGA") exitWith {"i-gel"};
    if (_surgical) exitWith {"surgical airway"};
    if (_patient getVariable ["ACME_vent_nivMask", false]) exitWith {"ventilator mask"};
    if !(_oral in ["", "OPA"]) exitWith {"airway device"};
    ""
};

(_oral in ["", "OPA"]) && {!_ett} && {!_surgical} && {!(_patient getVariable ["ACME_vent_nivMask", false])}
