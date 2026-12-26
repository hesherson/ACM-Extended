#include "..\script_component.hpp"
// The pressure endpoint already includes depleted preload and active bleeding.
// On custom settings isolate those penalties for the low-MAP arrest test only.
// Keep other shock causes, actual observations, and the high-MAP test intact.
params ["_patient","_map"];
if (_map >= 55 || {GET_BLOOD_VOLUME(_patient) >= BLOOD_VOLUME_CLASS_3_HEMORRHAGE}
    || {!ACM_CUSTOM_BLOOD_LOSS_ARREST}) exitWith {_map};
([_patient,true,false,-1,true] call ACME_fnc_bpCompute) params ["_dia","_sys"];
_map max (55 min GET_MAP(_sys,_dia))
