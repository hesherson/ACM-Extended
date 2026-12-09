// Clinical recovery does not release a patient from transport.
params ["_patient"];
if (!local _patient || {!alive _patient}) exitWith {false};
private _litter = _patient getVariable ["acme_sked_litter", objNull];
if (isNull _litter) then {_litter = _patient getVariable ["acme_sked_placing", objNull];};
if (isNull _litter) exitWith {_patient getVariable ["acme_sked_stowed", false] && {isNull objectParent _patient}};
if (!isNull objectParent _patient) exitWith {false};
[_patient, true, true] call ACM_core_fnc_setLyingState;
if (!(_patient getVariable ["acme_sked_loading",false])
    && {isNil "ACME_fnc_patientAnimHeld" || {!([_patient] call ACME_fnc_patientAnimHeld)}}) then {
    private _pose = [_patient,_litter] call acme_sked_fnc_patientPose;
    if (toLowerANSI animationState _patient != toLowerANSI _pose) then {
        [_patient,_pose,2] call ace_common_fnc_doAnimation;
    };
};
true
