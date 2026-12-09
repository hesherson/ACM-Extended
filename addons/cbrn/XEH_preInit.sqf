#include "script_component.hpp"

ADDON = false;

PREP_RECOMPILE_START;
#include "XEH_PREP.hpp"
PREP_RECOMPILE_END;


// Basic

[
    QGVAR(enable),
    "CHECKBOX",
    [LLSTRING(SETTING_Enable), LLSTRING(SETTING_Enable_Desc)],
    ["ACME: Systems", "Systems"],
    [false],
    true,
    {},
    true
] call CBA_fnc_addSetting;

// PPE List

[
    QGVAR(customPPEList_gasmask),
    "EDITBOX",
    [LLSTRING(SETTING_CustomPPEList_GasMask), LLSTRING(SETTING_CustomPPEList_GasMask_Desc)],
    ["ACME: CBRN", "Protection"],
    "",
    true,
    {},
    true
] call CBA_fnc_addSetting;

[
    QGVAR(customPPEList_suit),
    "EDITBOX",
    [LLSTRING(SETTING_CustomPPEList_Suit), LLSTRING(SETTING_CustomPPEList_Suit_Desc)],
    ["ACME: CBRN", "Protection"],
    "",
    true,
    {},
    true
] call CBA_fnc_addSetting;

// Vehicle List

[
    QGVAR(customVehicleList_CBRN),
    "EDITBOX",
    [LLSTRING(SETTING_CustomVehicleList_CBRN), LLSTRING(SETTING_CustomVehicleList_CBRN_Desc)],
    ["ACME: CBRN", "Protection"],
    "",
    true,
    {},
    true
] call CBA_fnc_addSetting;

[
    QGVAR(customVehicleList_sealed),
    "EDITBOX",
    [LLSTRING(SETTING_CustomVehicleList_Sealed), LLSTRING(SETTING_CustomVehicleList_Sealed_Desc)],
    ["ACME: CBRN", "Protection"],
    "",
    true,
    {},
    true
] call CBA_fnc_addSetting;

// Autoinjectors

[
    QGVAR(allowATNAAutoinjector),
    "LIST",
    [LLSTRING(SETTING_Allow_ATNAAutoinjector), LLSTRING(SETTING_Allow_ATNAAutoinjector_Desc)],
    ["ACME: CBRN", "Autoinjectors"],
    [SETTING_DROPDOWN_SKILL, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowMidazolamAutoinjector),
    "LIST",
    [LLSTRING(SETTING_Allow_MidazolamAutoinjector), LLSTRING(SETTING_Allow_MidazolamAutoinjector_Desc)],
    ["ACME: CBRN", "Autoinjectors"],
    [SETTING_DROPDOWN_SKILL, 0],
    true
] call CBA_fnc_addSetting;

// Chemical General

[
    QGVAR(chemicalAffectAI),
    "CHECKBOX",
    [LLSTRING(SETTING_ChemicalAffectAI), LLSTRING(SETTING_ChemicalAffectAI_Desc)],
    ["ACME: CBRN", "Chemical agents"],
    [true],
    true,
    {},
    true
] call CBA_fnc_addSetting;

[
    QGVAR(chemicalAffectAISkill),
    "CHECKBOX",
    [LLSTRING(SETTING_ChemicalAffectAISkill), LLSTRING(SETTING_ChemicalAffectAISkill_Desc)],
    ["ACME: CBRN", "Chemical agents"],
    [true],
    true,
    {},
    true
] call CBA_fnc_addSetting;

// CS Gas

[
    QGVAR(CSCauseBlindness),
    "CHECKBOX",
    [LLSTRING(SETTING_CSCauseBlindness), LLSTRING(SETTING_CSCauseBlindness_Desc)],
    ["ACME: CBRN", "Chemical agents"],
    [true],
    true,
    {},
    true
] call CBA_fnc_addSetting;

// Chlorine Gas

[
    QGVAR(chlorineCauseBlindness),
    "CHECKBOX",
    [LLSTRING(SETTING_ChlorineCauseBlindness), LLSTRING(SETTING_ChlorineCauseBlindness_Desc)],
    ["ACME: CBRN", "Chemical agents"],
    [true],
    true,
    {},
    true
] call CBA_fnc_addSetting;

// Sarin Gas

[
    QGVAR(sarinIsColorless),
    "CHECKBOX",
    [LLSTRING(SETTING_SarinIsColorless), LLSTRING(SETTING_SarinIsColorless_Desc)],
    ["ACME: CBRN", "Chemical agents"],
    [true],
    true,
    {},
    true
] call CBA_fnc_addSetting;

// Lewisite

[
    QGVAR(lewisiteCauseBlindness),
    "CHECKBOX",
    [LLSTRING(SETTING_LewisiteCauseBlindness), LLSTRING(SETTING_LewisiteCauseBlindness_Desc)],
    ["ACME: CBRN", "Chemical agents"],
    [true],
    true,
    {},
    true
] call CBA_fnc_addSetting;

[
    QGVAR(lewisiteIsColorless),
    "CHECKBOX",
    [LLSTRING(SETTING_LewisiteIsColorless), LLSTRING(SETTING_LewisiteIsColorless_Desc)],
    ["ACME: CBRN", "Chemical agents"],
    [true],
    true,
    {},
    true
] call CBA_fnc_addSetting;

ADDON = true;
