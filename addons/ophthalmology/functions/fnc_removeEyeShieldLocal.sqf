#include "..\script_component.hpp"
/*
 * Author: mavis
 * Take a fitted eye shield off on the patient's own machine and put back the NVG it displaced.
 * The used shield is a disposable dressing and is discarded. Called when the eye has recovered,
 * from the Remove Eye Shield action, and on full heal.
 *
 * Arguments:
 * 0: Patient <OBJECT>
 *
 * Return Value:
 * None
 *
 * Public: No
 */
params ["_patient"];
if (isNull _patient || {!local _patient}) exitWith {};

private _hmd = hmd _patient;
if (_hmd in ["ACME_EyeCover_Left","ACME_EyeCover_Right","ACME_EyeCover"]) then {
    _patient unlinkItem _hmd;
};
if ((_patient getVariable [QGVAR(eyeShieldItem),""]) != "") then {_patient setVariable [QGVAR(eyeShieldItem),"",true];};
if ((_patient getVariable [QGVAR(eyeShieldIndex),-1]) != -1) then {_patient setVariable [QGVAR(eyeShieldIndex),-1,true];};
if ((_patient getVariable [QGVAR(eyeShieldAppliedAt),-1]) != -1) then {_patient setVariable [QGVAR(eyeShieldAppliedAt),-1,true];};

// Give back the night vision (or other HMD item) the shield pushed into the inventory,
// if the patient still carries it and the slot is free.
private _displaced = _patient getVariable [QGVAR(shieldDisplacedHmd),""];
if (_displaced != "") then {
    _patient setVariable [QGVAR(shieldDisplacedHmd),"",true];
    if ((hmd _patient) == "" && {_displaced in (items _patient)}) then {
        _patient removeItem _displaced;
        _patient linkItem _displaced;
    };
};
