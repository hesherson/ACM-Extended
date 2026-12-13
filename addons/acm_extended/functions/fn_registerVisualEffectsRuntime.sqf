// Client-only visual registration. Clinical dose handling remains owned by ACM/ACE.
if (hasInterface) then {
    // Post-process effects die with the mission, but uiNamespace outlives it. Handles kept from an earlier mission
    // in the same game session (a restart, back to the lobby, an Eden preview, another server) point at effects
    // that no longer exist, so from the second mission on every ACME screen effect stayed dark: ketamine,
    // hypoxia, shock, confusion, obtundation, the procedure focus blur and the transfusion menu glass. Forget them
    // here, once per mission, before anything can use them; each effect is created again on first use. They are
    // not destroyed: the engine already did that, and the old numbers are not ours any more.
    {
        uiNamespace setVariable [_x, -1];
    } forEach [
        "ACME_VFX_Wet", "ACME_VFX_KetWetDebug", "ACME_VFX_KetMotion", "ACME_VFX_KetZoom",
        "ACME_VFX_Chrom", "ACME_VFX_Blur", "ACME_VFX_Color", "ACME_VFX_Tunnel",
        "ACME_confused_blur", "ACME_Obtunded_DB", "ACME_Obtunded_CC", "ACME_NV_FocusHandle", "ACME_txGlassBlur"
    ];
    uiNamespace setVariable ["ACME_NV_FocusUsers", []];
    uiNamespace setVariable ["ACME_NV_FocusAmount", -1];
    uiNamespace setVariable ["ACME_ObtundedActive", false];
    // A new mission is a new life for the perception mixer: its next tick starts from a hard local zero.
    uiNamespace setVariable ["ACME_VFX_LastUnit", objNull];
    uiNamespace setVariable ["ACME_VFX_LastEpoch", -9999];

    // Local medication receipt is authoritative for the five-minute analgesic ketamine perception window. Any new
    // IV/IM/esketamine dose refreshes the window without changing ACM/ACE pharmacokinetics.
    ["ace_medical_treatment_medicationLocal", {
        params ["_patient", "_bodyPart", "_medication", "_dose", "_injection"];
        if (isNull _patient || {_patient != player} || {!(_medication isEqualType "")}) exitWith {};
        if ((toLowerANSI _medication) in ["ketamine","ketamine_iv","esketamine"]) then {
            uiNamespace setVariable ["ACME_VFX_KetLastDoseAt",diag_tickTime];
        };
    }] call CBA_fnc_addEventHandler;
    [{call ACME_fnc_visualFxTick}, (missionNamespace getVariable ["ACME_visualFx_updateSec",0.12]), []] call CBA_fnc_addPerFrameHandler;
};
