/* The continuous-action worker owns animation and key-handler cleanup. */
params ["_medic", "_patient", "_token"];
if (!local _medic) exitWith {[_medic, "headElevHoldStop", _this] call ACME_fnc_ownerDispatch;};
if ((_medic getVariable ["ACME_headElev_holding", []]) isEqualTo [_patient, _token]
    // (his own hold: on the machine that got the body of a medic who left, the running one is somebody else's)
    && {((missionNamespace getVariable ["ACM_core_ContinuousAction_Controller", []]) param [0, objNull]) isEqualTo _medic}) then {
    ACM_core_ContinuousAction_Active = false;
};
