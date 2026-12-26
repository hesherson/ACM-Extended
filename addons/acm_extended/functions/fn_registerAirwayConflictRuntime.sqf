/*
 * v1.4.1.2: an airway action that starts (ACE's progress bar) marks the airway as worked on for its time; when ACE
 * reports it done or failed, its mark goes (ACME_fnc_airwayConflict). Events on the provider's machine only.
 */
// an airway action starts (ACE's progress bar): the airway is marked as worked on for its time
["ace_treatmentStarted", {
    params ["_medic", "_patient", "", ["_classname", ""]];
    if (isNull _medic || {isNull _patient} || {!local _medic}) exitWith {};
    if !(["isAirway", _classname] call ACME_fnc_airwayConflict) exitWith {};
    ["mark", _medic, _patient, ["label", _classname] call ACME_fnc_airwayConflict,
        ["seconds", _classname] call ACME_fnc_airwayConflict] call ACME_fnc_airwayConflict;
}] call CBA_fnc_addEventHandler;
// it ends: its mark goes with it (its own label only; the laryngoscopy screen keeps its own mark until it
// closes, fn_laryngoClose.sqf)
{
    [_x, {
        params ["_medic", "_patient", "", ["_classname", ""]];
        if (isNull _medic || {isNull _patient} || {!local _medic}) exitWith {};
        if !(["isAirway", _classname] call ACME_fnc_airwayConflict) exitWith {};
        ["mark", _medic, _patient, ["label", _classname] call ACME_fnc_airwayConflict, -1] call ACME_fnc_airwayConflict;
    }] call CBA_fnc_addEventHandler;
} forEach ["ace_treatmentSucceded", "ace_treatmentFailed"];
// A provider who leaves the game sends no end of his work. His unit may live on as AI, so the mark and the cric's own
// flag are cleared here; the flag alone kept every other medic from a second attempt.
if (isServer) then {
    addMissionEventHandler ["HandleDisconnect", {
        params ["_unit"];
        {
            if (((_x getVariable ["ACME_airwayWork", []]) param [0, objNull]) isEqualTo _unit) then {
                _x setVariable ["ACME_airwayWork", nil, true];
                ["ACM_airway_surgicalAirwayAbandoned", [_x]] call CBA_fnc_localEvent;
            };
        } forEach (nearestObjects [_unit, ["CAManBase"], 15]);
        false
    }];
};
