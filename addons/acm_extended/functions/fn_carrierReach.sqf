// Finite arm gesture. Never change feet, facing or speed, and never queue a reach after a cancelled action.
params ["_medic", "_patient"];
if (!local _medic || {!alive _medic} || {stance _medic != "STAND"} || {!isNull objectParent _medic}
    || {!(missionNamespace getVariable ["ACME_interventionAnimations", true])}
    || {_medic getVariable ["ACE_isUnconscious", false]}
    || {_medic getVariable ["ACME_hang_Active", false]} || {[_medic] call ACME_fnc_animBlocked}
    || {abs speed _medic > 1} || {_medic distance2D _patient > 1.6}
    || {CBA_missionTime < (_medic getVariable ["ACME_carrierReachUntil", -1])}) exitWith {};
if !([_medic] call ACME_fnc_medicAnimationReady) exitWith {[_medic] call ACME_fnc_medicAnimationPrep;};
_medic setVariable ["ACME_carrierReachUntil", CBA_missionTime + 1.6];
_medic playActionNow "ACME_CarrierReach";
