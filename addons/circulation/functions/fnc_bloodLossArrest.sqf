#include "..\script_component.hpp"
// Called on the patient owner only, after bleedout, existing arrest and AED checks.
// Compare worsening loss against one shared draw. Stable volume never rerolls.
params ["_patient","_volume"];
if (!ACM_CUSTOM_BLOOD_LOSS_ARREST) exitWith {_volume < BLOOD_VOLUME_CLASS_4_HEMORRHAGE};
private _chance = ACM_BLOOD_LOSS_CHANCE max 0 min 1;
if (_chance <= 0) exitWith {false};
private _threshold = ACM_BLOOD_LOSS_THRESHOLD max 0.30 min 0.50;
private _start = DEFAULT_BLOOD_VOLUME - DEFAULT_BLOOD_VOLUME * _threshold;
if (_volume >= _start) exitWith {false};
if (_chance >= 1) exitWith {true};

private _roll = _patient getVariable [QGVAR(bloodLossArrestRoll),-1];
if (_roll < 0) then {
    _roll = random 1;
    _patient setVariable [QGVAR(bloodLossArrestRoll),_roll,true];
};
// At the 50% endpoint there is no remaining escalation interval.
private _risk = if (_start > BLOOD_VOLUME_FATAL) then {
    linearConversion [_start,BLOOD_VOLUME_FATAL,_volume,_chance,1,true]
} else {_chance};
_roll < _risk
