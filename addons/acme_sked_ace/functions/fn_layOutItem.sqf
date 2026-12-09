params ["_player", ["_item", "ACME_SKED_Item"]];
if !([_player, _item] call acme_sked_fnc_canLayOutItem) exitWith {};
private _talon = _item == "ACME_TestZone_Talon";
[[6, 2] select _talon, [_player, _item], {
    (_this select 0) call acme_sked_fnc_deployInventoryLitter;
}, {}, ["Laying out SKED...", "Placing folded Talon II..."] select _talon, {
    (_this select 0) call acme_sked_fnc_canLayOutItem
}] call ace_common_fnc_progressBar;
