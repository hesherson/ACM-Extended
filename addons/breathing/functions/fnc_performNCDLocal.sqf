/* ACM needle-decompression owner callback, adapted by ACM Extended B35.
   Relief and persistent catheter drainage use one model. An unindicated pleural
   puncture remains an actual new injury; it never queues unconditional tension. */
params ["_medic", "_patient", ["_side", ""]];
if (isNull _patient) exitWith {};
if (!local _patient) exitWith {
    ["ACM_breathing_performNCDLocal", _this, _patient] call CBA_fnc_targetEvent;
};
[_patient] call ACME_fnc_ptxEnsure;

[_patient, 0.5] call ace_medical_fnc_adjustPainLevel;
private _indicated = (_patient getVariable ["ACM_breathing_Pneumothorax_State", 0]) > 0
    || {_patient getVariable ["ACM_breathing_TensionPneumothorax_State", false]};
// ACME dev (acme_torso): a decompression only treats the side that holds the air. On the other side it is a new
// puncture there, exactly like an unindicated one.
private _tzSide = (!isNil "ACME_fnc_tzSideShare") && {_side in ["left", "right"]};
if (_tzSide) then {
    [_patient] call ACME_fnc_tzPleuraCommit;
    if (_indicated) then {_indicated = ([_patient, _side, "air"] call ACME_fnc_tzSideShare) >= 0.15;};
};
if (!_indicated) then {
    [_patient, 1] call ACME_fnc_ptxInjury;
    if (_tzSide) then {[_patient, "air", ["right", "left"] find _side] call ACME_fnc_tzPleuraAdd;};
    _patient setVariable ["ACME_ncd_iatrogenic", true, true];
    _patient setVariable ["ACME_ncd_unindicatedCount", (_patient getVariable ["ACME_ncd_unindicatedCount", 0]) + 1, true];
};
[_patient, "ncd", _side] call ACME_fnc_ptxTreat;
[_patient] call ACM_breathing_fnc_updateLungState;
