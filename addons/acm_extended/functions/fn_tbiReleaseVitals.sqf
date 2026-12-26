/*
 * Where the casualty is local: the brain injury lets go of the vitals it drove (pulse, breathing, pressure, vessel
 * tone). Called when its pattern has faded out, and when "TBI affects vitals" is switched off.
 * Arguments: 0: casualty, 1: the brain injury's state (a hash map).
 */
params ["_patient", ["_state", createHashMap]];
_patient setVariable ["ACME_tbi_mapLift", [0, CBA_missionTime]];
[_patient, "ACME_hrTarget_tbi", -1] call ACME_fnc_setVarNet;
[_patient, "ACME_rrDrive_tbi", -1] call ACME_fnc_setVarNet;
[_patient, "ACME_tbi_bpDiaOffset", 0] call ACME_fnc_setVarNet;
[_patient, "ACME_tbi_bpSysOffset", 0] call ACME_fnc_setVarNet;
[_patient, "ACME_tbi_pulsePressureTarget", -1] call ACME_fnc_setVarNet;
[_patient, "ACME_tbi_resistAdd", 0] call ACME_fnc_setVarNet;
// stop the cheyne-stokes breath sounds we may have started, unless a debug demo owns cs, which is marked by
// savedrr.
if ((_patient getVariable ["ACME_cs_active", false]) && {isNil {_patient getVariable "ACME_cs_savedRR"}}) then {
    [_patient, "ACME_cs_active", false] call ACME_fnc_setVarNet;
};
if !(isNil {_patient getVariable "ACME_tbi_savedRRTarget"}) then {
    [_patient, "ACME_tbi_savedRRTarget", nil] call ACME_fnc_setVarNet;
};
_state set ["termClock", 0];
