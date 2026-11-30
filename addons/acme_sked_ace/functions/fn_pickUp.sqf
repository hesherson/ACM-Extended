/*
 * Pick up a SKED (in its bag, or rolled) into the inventory.
 * Arguments: 0: player, 1: the bag or the rolled SKED.
 */
params ["_player", "_pack"];
private _item = if (typeOf _pack == "ACME_Talon_Folded") then {"ACME_TestZone_Talon"} else {"ACME_SKED_Item"};
if !(_player canAdd _item) exitWith {
    ["No room for the packed litter."] call ace_common_fnc_displayTextStructured;
};
[_player, "pickUp", _pack] call acme_sked_fnc_request;
