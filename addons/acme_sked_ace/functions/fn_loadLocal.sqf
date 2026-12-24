/*
 * Where the casualty is local: take them off the SKED and into the vehicle with ACE's own load (the
 * ace_loadPersonEvent handler, which picks the seat). If they are not in the vehicle 3 s later (no seat
 * after all), the pose guard puts them back on the SKED.
 * Arguments: 0: casualty, 1: vehicle, 2: rescuer.
 */
params ["_patient", "_vehicle", "_rescuer", "_litter"];
if (!local _patient || {!alive _patient} || {!isNull objectParent _patient}
    || {(_patient getVariable ["acme_sked_litter", objNull]) isNotEqualTo _litter}
    || {_patient getVariable ["acme_sked_loading", false]}) exitWith {};
// (told to everyone: the rescuers' own menus ask it, or they could lift, drag or unstrap the litter he is leaving)
_patient setVariable ["acme_sked_loading", true, true];
detach _patient;
["ace_loadPersonEvent", [_patient, _vehicle, _rescuer, [], false]] call CBA_fnc_localEvent;
[{
    params ["_patient", "_litter"];
    _patient setVariable ["acme_sked_loading", nil, true];
    if (!local _patient || {isNull _litter} || {!isNull objectParent _patient}
        || {(_patient getVariable ["acme_sked_litter", objNull]) isNotEqualTo _litter}
        || {(_litter getVariable ["acme_sked_patient", objNull]) isNotEqualTo _patient}) exitWith {};
    // A failed seat transfer can interrupt initial alignment before the guard was installed.
    // Install it here so the casualty is secured again even in that window.
    [_patient, _litter, false] call acme_sked_fnc_align;
    [_patient] call acme_sked_fnc_poseGuard;
}, [_patient, _litter], 3] call CBA_fnc_waitAndExecute;
