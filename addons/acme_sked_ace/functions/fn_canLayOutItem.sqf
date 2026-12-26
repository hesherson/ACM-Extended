params ["_player", ["_item", "ACME_SKED_Item"]];
alive _player && {local _player} && {isNull objectParent _player}
    && {!(_player getVariable ["ACE_isUnconscious", false])}
    && {_item in ["ACME_SKED_Item", "ACME_TestZone_Talon"]} && {([_player, _item, false] call ACME_fnc_itemCount) > 0 || {_item == "ACME_SKED_Item" && {secondaryWeapon _player == "ACME_SKEDCarryBag"}} || {_item == "ACME_TestZone_Talon" && {["has", _player] call acme_sked_fnc_talonBag}}}
