// ACME torso zones (dev only): wound places on the eFAST chest map.
//   [patient] call ACME_fnc_tzSpots -> [[kind, th, dcm, radiusCm, severity], ...]
//   kind "wound": a penetrating hole in the skin (back hits have |th| > 90); severity 0.1..1 from the hit's damage.
params [["_p", objNull, [objNull]]];
([_p] call ACME_fnc_tzActive) apply {
    ["wound", _x select 2, _x select 3, 1, (((_x select 5) max 0.1) min 1)]
}
