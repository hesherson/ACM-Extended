params ["_actor","_stand"];
if (_stand isKindOf "ACME_IVCarabiner") exitWith {
    eyePos _actor vectorDistance getPosWorld _stand <= getNumber (configOf _stand >> "ACME_placementReach") + .25
};
_actor distance _stand <= 3
