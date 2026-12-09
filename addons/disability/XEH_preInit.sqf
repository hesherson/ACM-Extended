#include "script_component.hpp"

ADDON = false;

PREP_RECOMPILE_START;
#include "XEH_PREP.hpp"
PREP_RECOMPILE_END;


[
    QGVAR(tourniquetImpactLimbs),
    "CHECKBOX",
    [LLSTRING(SETTING_TourniquetImpactLimbs), LLSTRING(SETTING_TourniquetImpactLimbs_Desc)],
    ["ACME: Trauma", "Bleeding"],
    [true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(enableFractureSeverity),
    "CHECKBOX",
    [LLSTRING(SETTING_EnableFractureSeverity), LLSTRING(SETTING_EnableFractureSeverity_Desc)],
    ["ACME: Trauma", "Fractures"],
    [true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowInspectForFracture),
    "LIST",
    [LLSTRING(SETTING_Allow_InspectForFracture), LLSTRING(SETTING_Allow_InspectForFracture_Desc)],
    ["ACME: Trauma", "Fractures"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowFractureRealignment),
    "LIST",
    [LLSTRING(SETTING_Allow_FractureRealignment), LLSTRING(SETTING_Allow_FractureRealignment_Desc)],
    ["ACME: Trauma", "Fractures"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(Hardcore_ComplexFracture),
    "CHECKBOX",
    [LLSTRING(SETTING_Hardcore_ComplexFracture), LLSTRING(SETTING_Hardcore_ComplexFracture_Desc)],
    ["ACME: Systems", "Hardcore"],
    [false],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(treatmentTimeSAMSplint),
    "SLIDER",
    [LLSTRING(SETTING_TreatmentTime_SAMSplint), LLSTRING(SETTING_TreatmentTime_SAMSplint_Desc)],
    ["ACME: Trauma", "Fractures"],
    [1, 30, 3, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(treatmentTimeWrapSplint),
    "SLIDER",
    [LLSTRING(SETTING_TreatmentTime_WrapSplint), LLSTRING(SETTING_TreatmentTime_WrapSplint_Desc)],
    ["ACME: Trauma", "Fractures"],
    [1, 30, 5, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(splintFallOffTime),
    "SLIDER",
    [LLSTRING(SETTING_SplintFallOffTime), LLSTRING(SETTING_SplintFallOffTime_Desc)],
    ["ACME: Trauma", "Fractures"],
    [1, 300, 60, 1],
    true
] call CBA_fnc_addSetting;

ADDON = true;
