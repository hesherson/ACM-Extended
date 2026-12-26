// Single rail point on the open and occupied frames. The head is the IV action target.
class acme_talon_pole {
    displayName = "IV Pole";
    icon = "\acm_extended\ui\actions\iv_hang_ca.paa";
    position = "[_target,[_target, 'pole'] call acme_sked_fnc_menuPos,'pole'] call acme_sked_fnc_menuClear";
    distance = ACME_LITTER_REACH;
    condition = "!(_target getVariable ['acme_talon_busy',false])";
    insertChildren = "[_target] call acme_sked_fnc_talonPoleMenu";
};
