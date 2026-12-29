/* Wire schema 1. Component stamps are read from each loaded PBO's own CfgPatches class. */
private _components = [];
{
    private _cfg = configFile >> "CfgPatches" >> _x;
    _components pushBack [_x, isClass _cfg, getText (_cfg >> "acmeBuildBatch"),
        getNumber (_cfg >> "acmeNetworkProtocol"), getText (_cfg >> "acmeComponent")];
} forEach [
    "ACM_main", "ACM_core", "ACM_airway", "ACM_breathing", "ACM_circulation", "ACM_cbrn",
    "ACM_damage", "ACM_disability", "ACM_evacuation", "ACM_gui", "ACM_mission", "ACM_zeus",
    "ACM_Extended", "ACM_itemtext", "ACM_burns", "ACM_infection", "ACM_ophthalmology",
    "DD1380_main", "DD1380_card",
    // B451: the equipment addons, which a server may leave out (fn_networkCompatCompare.sqf)
    "acme_accuvac", "acme_atak", "acme_bloodcooler", "acme_equipment", "acme_gloves", "acme_hpmk",
    "acme_sked", "acme_sked_ace", "acme_talon", "acme_tempus", "acme_tempusls", "acme_torso", "acme_ventway"
];
[1, missionNamespace getVariable ["ACME_infusion_version", "?"],
    missionNamespace getVariable ["ACME_buildBatch", "?"],
    missionNamespace getVariable ["ACME_networkProtocol", getNumber (configFile >> "CfgPatches" >> "ACM_Extended" >> "acmeNetworkProtocol")],
    if (isServer) then {"server"} else {if (hasInterface) then {"client"} else {"HC"}}, _components]
