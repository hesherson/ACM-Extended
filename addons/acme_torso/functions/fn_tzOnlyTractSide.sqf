// ACME torso zones (dev only): the side of the only thoracostomy tract or chest tube, "" if none or both.
params [["_p", objNull, [objNull]]];
private _sides = ["right", "left"] select {
    ((_p getVariable [format ["ACME_thora_open_%1", _x], ""]) isNotEqualTo "")
    || {_p getVariable [format ["ACME_thora_tube_%1", _x], false]}
};
if (count _sides == 1) then {_sides select 0} else {""}
