/* Supplement action config checks, including the dead-casualty menu bypass. */
params ["_medic", "_action"];
// Asked for every treatment on every body part while a menu is open, so the table is made once.
if (isNil "ACME_procedureActionPolicies") then {
    ACME_procedureActionPolicies = createHashMap;
    {
        _x params ["_actions", "_policy"];
        {ACME_procedureActionPolicies set [toLowerANSI _x, _policy]} forEach _actions;
    } forEach [
        [["ACME_PerformThoracostomy"], ["thoracostomy", false]],
        [["ACME_InsertChestTube"], ["chestTube", false]],
        [["ACME_DrainFluid_ACCUVAC", "ACME_DrainFluid_SuctionBag", "ACME_ResealChestTube", "ACME_CloseIncision", "ACME_SutureChestTube"], ["thoracostomy", true]],
        [["ACME_IntubateStart"], ["intubation", false]],
        [["ACME_Extubate", "ACME_OpenAirwayView"], ["intubation", true]],
        [["ACME_VentMaskCPAP", "ACME_ConnectNIVVent", "ACME_ConnectETVent"], ["ventilator", false]],
        [["ACME_DisconnectETVent", "ACME_VentOpenPatient"], ["ventilator", true]],
        [["ACME_PerformNARSPEAR"], ["ncd", false]],
        [["ACME_SyringeKit_DrawPatient", "ACME_GiveDrawnSyringe"], ["medicationPreparation", false]],
        [["ACME_PushDoseEpi"], ["pushDoseEpi", false]],
        [["ACME_OsmoBolus_HTS", "ACME_OsmoBolus_Mannitol"], ["htsBolus", false]]
    ];
};
private _policy = ACME_procedureActionPolicies getOrDefault [toLowerANSI _action, []];
if (_policy isEqualTo []) exitWith {true};
[_medic, _policy select 0, _policy select 1] call ACME_fnc_procedureAllowed
