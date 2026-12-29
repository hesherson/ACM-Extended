#include "..\script_component.hpp"
// A packet may arrive before or after a clinical transition on a viewer.
// Only use it for the same patient lifetime, rhythm and electrical source.
params ["_patient", "_rhythm", "_compressing", "_capture", "_shock"];
[
    _patient getVariable ["ACME_clinicalEpoch", 0],
    _rhythm,
    _patient getVariable ["ace_medical_inCardiacArrest", false],
    _compressing, _capture, _shock
]
