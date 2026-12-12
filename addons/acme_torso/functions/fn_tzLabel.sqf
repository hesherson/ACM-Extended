// ACME torso zones (dev only): plain place name of a torso hit, e.g. "Left lower chest", "Right flank".
// Chest or abdomen follows the menu's diaphragm split (ACME_fnc_tzRegionOf), so a site named "chest" is always
// listed under Chest; within each, upper/lower follows the wound zone.
params [["_h", [], [[]]]];
if (count _h < 5) exitWith {"Torso"};
_h params ["_zone", "_side", "_th", "_dcm", "_face"];
private _back = _face == "back";
private _chest = ([_th, _dcm] call ACME_fnc_tzRegionOf) == 0;
private _part = if (_back) then {
    if (_chest) then {
        ["mid back", "upper back"] select (_zone == "chestUpper")
    } else {
        switch (_zone) do {
            case "abdomenLower": {"lower back"};
            case "pelvis": {"buttock"};
            default {"flank"};
        }
    }
} else {
    if (_chest) then {
        ["lower chest", "upper chest"] select (_zone == "chestUpper")
    } else {
        switch (_zone) do {
            case "abdomenLower": {"lower abdomen"};
            case "pelvis": {"pelvis"};
            default {"upper abdomen"};
        }
    }
};
private _s = switch (_side) do {
    case "right": {"Right"};
    case "left": {"Left"};
    default {"Midline"};
};
format ["%1 %2", _s, _part]
