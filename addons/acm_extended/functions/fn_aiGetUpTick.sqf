// The owner sweep only calls this for an NPC that woke into a medical lying episode.
params ["_patient"];
if (!(_patient getVariable ["ACE_isUnconscious", false])
    && {_patient getVariable ["ACM_core_Lying_State", false]}
    && {[_patient] call ACME_fnc_aiCanResumeMovement}) then {
    [_patient, true, _patient] call ACM_core_fnc_getUp;
};
