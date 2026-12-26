// the blood-before-pressor rule: has the casualty enough volume for a pressor to do all of its work?
// a pressor on an empty tank fakes a pressure while the perfusion worsens, so volume comes first.
// B452: every fluid in the vessels counts, not the red cells alone, and below this line the effect fades instead of
// switching off (ACME_fnc_tbiVolumeFraction).
params ["_patient"];
if (isNull _patient) exitWith {false};

([_patient] call ACME_fnc_tbiVolumeFraction) >= 1
