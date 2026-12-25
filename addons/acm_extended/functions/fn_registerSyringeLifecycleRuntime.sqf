// B279: physical prepared syringes remain on the corpse for native inventory transfer.
if (hasInterface) then {
    player addEventHandler ["Killed", {
        params ["_unit"];
        uiNamespace setVariable ["ACME_SK_SelectedSyringeId", ""];
        uiNamespace setVariable ["ACME_SK_CarouselIdx", -1];
        uiNamespace setVariable ["ACME_SK_SelDrawn", -1];
    }];

    player addEventHandler ["Respawn", {
        params ["_unit", ["_corpse", objNull]];
        if (isNull _unit || {!local _unit}) exitWith {};
        // ACE's Save Gear has given him the kit of his last life already (ace_respawn_fnc_handleRespawn runs first), and
        // CBA_loadoutSet began a new kit for it. A second one here gave up on what is restored after that: his opened
        // vials, and the plate carrier that lay beside him (ACME_fnc_persistenceRestoreExtended).
        if (!isNull _corpse && {(_unit getVariable ["ACME_equipmentKitEpoch", 0]) != (_corpse getVariable ["ACME_equipmentKitEpoch", 0])}) exitWith {};
        [_unit] call ACM_core_fnc_equipmentKitChanged;
        [_unit] call ACME_fnc_resetPersonalMedicationKit;
    }];

    // B268: saved-load and clipboard-import buttons both use CBA's extended
    // setter. The owner-local CBA_loadoutSet completion hook in core is the
    // single kit-reset boundary for those operations. ACE's later button
    // notifications are UI events: loadoutImported also fires for parsed
    // arrays that never call the setter. Do not treat them as new equipment.
};
