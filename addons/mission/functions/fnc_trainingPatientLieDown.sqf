#include "..\script_component.hpp"
// One-time presentation for an awake casualty. Get Up and subsequent clinical transitions own the state.
params ["_patient"];
if (isNull _patient || {!local _patient} || {!alive _patient}
    || {_patient getVariable ["ACE_isUnconscious", false]}
    || {!([_patient] call EFUNC(core,canWake))}) exitWith {false};
[_patient, true, true] call EFUNC(core,setLyingState);
["ace_common_switchMove", [_patient, "ACM_LyingState"]] call CBA_fnc_globalEvent;
true
