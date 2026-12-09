// Both the litter interaction and the patient treatment use the same duration.
params ["_litter"];
if (isNull _litter) exitWith {8};
private _time = getNumber (configOf _litter >> "acmeLitterUnstrapTime");
if (_time > 0) then {_time} else {8}
