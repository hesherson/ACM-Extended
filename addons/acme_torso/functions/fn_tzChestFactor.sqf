// ACME torso zones (dev only): how likely the current torso hit can injure the lung, from where it struck.
//   [unit] call ACME_fnc_tzChestFactor -> 1 chest, 0.5 upper abdomen (through the diaphragm), 0 lower abdomen or
//   pelvis. 1 when the hit has no tag (Zeus, missions, old saves): native behavior.
params [["_unit", objNull, [objNull]]];
if (isNull _unit || {!(missionNamespace getVariable ["ACME_tz_enabled", true])}) exitWith {1};
private _cur = _unit getVariable ["ACME_tz_cur", []];
if (count _cur < 11 || {(diag_tickTime - (_unit getVariable ["ACME_tz_curTick", -10])) > 1}) exitWith {1};
switch (_cur select 0) do {
    case "abdomenUpper": {0.5};
    case "abdomenLower";
    case "pelvis": {0};
    default {1};
}
