#include "script_component.hpp"

ADDON = false;

PREP_RECOMPILE_START;
#include "XEH_PREP.hpp"
PREP_RECOMPILE_END;


// Basic

[
    QGVAR(cardiacArrestBleedRate),
    "SLIDER",
    [LLSTRING(SETTING_CardiacArrestBleedRate), LLSTRING(SETTING_CardiacArrestBleedRate_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0.01, 1, 0.05, 2],
    true
] call CBA_fnc_addSetting;

// Coagulation

[
    QGVAR(coagulationClotting),
    "CHECKBOX",
    [LLSTRING(SETTING_CoagulationClotting), LLSTRING(SETTING_CoagulationClotting_Desc)],
    ["ACME: Circulation", "Coagulation"],
    [true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(coagulationClottingAffectAI),
    "CHECKBOX",
    [LLSTRING(SETTING_CoagulationClottingAffectAI), LLSTRING(SETTING_CoagulationClottingAffectAI_Desc)],
    ["ACME: Circulation", "Coagulation"],
    [true],
    true
] call CBA_fnc_addSetting;

// Cardiac Arrest

[
    QGVAR(bloodLossArrestChance),
    "SLIDER",
    [LLSTRING(SETTING_BloodLossArrestChance), LLSTRING(SETTING_BloodLossArrestChance_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0, 1, 1, 2, true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(bloodLossArrestThreshold),
    "SLIDER",
    [LLSTRING(SETTING_BloodLossArrestThreshold), LLSTRING(SETTING_BloodLossArrestThreshold_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0.30, 0.50, 0.40, 2, true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cardiacArrestChance),
    "SLIDER",
    [LLSTRING(SETTING_CardiacArrestChance), LLSTRING(SETTING_CardiacArrestChance_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0, 1, 0.1, 1, true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cardiacArrestDeteriorationRate),
    "SLIDER",
    [LLSTRING(SETTING_CardiacArrestDeteriorationRate), LLSTRING(SETTING_CardiacArrestDeteriorationRate_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0, 2, 1, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(Hardcore_PostCardiacArrest),
    "CHECKBOX",
    [LLSTRING(SETTING_Hardcore_PostCardiacArrest), LLSTRING(SETTING_Hardcore_PostCardiacArrest_Desc)],
    ["ACME: Systems", "Hardcore"],
    [false],
    true
] call CBA_fnc_addSetting;

// Defibrillator

[
    QGVAR(allowAED),
    "LIST",
    [LLSTRING(SETTING_Allow_AED), LLSTRING(SETTING_Allow_AED_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [SETTING_DROPDOWN_SKILL, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(AEDDistanceLimit),
    "SLIDER",
    [LLSTRING(SETTING_AEDDistanceLimit), LLSTRING(SETTING_AEDDistanceLimit_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [3, 8, 5, 1],
    true
] call CBA_fnc_addSetting;

// CPR

[
    QGVAR(CPREffectiveness),
    "SLIDER",
    [LLSTRING(SETTING_CPREffectiveness), LLSTRING(SETTING_CPREffectiveness_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0.1, 4, 1, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprFatigueEnabled),
    "CHECKBOX",
    [LLSTRING(SETTING_CPRFatigue), LLSTRING(SETTING_CPRFatigue_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    true,
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprDrainStamina),
    "CHECKBOX",
    [LLSTRING(SETTING_CPRDrainStamina), LLSTRING(SETTING_CPRDrainStamina_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    true,
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprStaminaRate),
    "SLIDER",
    [LLSTRING(SETTING_CPRStaminaRate), LLSTRING(SETTING_CPRStaminaRate_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0, 0.45, 0.25, 2, true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprEnduranceSeconds),
    "SLIDER",
    [LLSTRING(SETTING_CPREndurance), LLSTRING(SETTING_CPREndurance_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [30, 600, 180, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprRecoverySeconds),
    "SLIDER",
    [LLSTRING(SETTING_CPRRecovery), LLSTRING(SETTING_CPRRecovery_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [10, 600, 90, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprFatigueFloor),
    "SLIDER",
    [LLSTRING(SETTING_CPRFloor), LLSTRING(SETTING_CPRFloor_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0, 1, 0.2, 2, true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprRoleLimits),
    "CHECKBOX",
    [LLSTRING(SETTING_CPRRoleLimits), LLSTRING(SETTING_CPRRoleLimits_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    true,
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprQualityMultiplier),
    "SLIDER",
    [LLSTRING(SETTING_CPRQuality), LLSTRING(SETTING_CPRQuality_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0, 2, 1, 2, true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(cprQualityFloor),
    "SLIDER",
    [LLSTRING(SETTING_CPRQualityFloor), LLSTRING(SETTING_CPRQualityFloor_Desc)],
    ["ACME: Circulation", "Cardiac arrest & CPR"],
    [0, 1, 0.5, 2, true],
    true
] call CBA_fnc_addSetting;

// IV/IO

[
    QGVAR(IVComplications),
    "CHECKBOX",
    [LLSTRING(SETTING_IVComplications), LLSTRING(SETTING_IVComplications_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(IVComplicationsDeteriorate),
    "CHECKBOX",
    [LLSTRING(SETTING_IVComplicationsDeteriorate), LLSTRING(SETTING_IVComplicationsDeteriorate_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowIV),
    "LIST",
    [LLSTRING(SETTING_Allow_IV), LLSTRING(SETTING_Allow_IV_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowIO),
    "LIST",
    [LLSTRING(SETTING_Allow_IO), LLSTRING(SETTING_Allow_IO_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(treatmentTimeIV_16),
    "SLIDER",
    [LLSTRING(SETTING_TreatmentTime_IV_16), LLSTRING(SETTING_TreatmentTime_IV_16_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [1, 30, 6, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(treatmentTimeIV_14),
    "SLIDER",
    [LLSTRING(SETTING_TreatmentTime_IV_14), LLSTRING(SETTING_TreatmentTime_IV_14_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [1, 30, 8, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(treatmentTimeIO_FAST1),
    "SLIDER",
    [LLSTRING(SETTING_TreatmentTime_IO_FAST1), LLSTRING(SETTING_TreatmentTime_IO_FAST1_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [1, 3, 3, 1],  // v1.4.1.2: a FAST1 IO takes 3 s at most (mavis); InsertIO_FAST1 also clamps it.
    true
] call CBA_fnc_addSetting;

[
    QGVAR(selfIV),
    "LIST",
    [LLSTRING(SETTING_SelfIV), LLSTRING(SETTING_SelfIV_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [[0, 1], [ACELSTRING(common,No), ACELSTRING(common,Yes)], 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(selfIO),
    "LIST",
    [LLSTRING(SETTING_SelfIO), LLSTRING(SETTING_SelfIO_Desc)],
    ["ACME: IV & Blood", "IV & IO access"],
    [[0, 1], [ACELSTRING(common,No), ACELSTRING(common,Yes)], 0],
    true
] call CBA_fnc_addSetting;

// Medication

[
    QGVAR(reusableSyringe),
    "CHECKBOX",
    [LLSTRING(SETTING_ReusableSyringe), LLSTRING(SETTING_ReusableSyringe_Desc)],
    ["ACME: Circulation", "Medications"],
    [true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowSyringe),
    "LIST",
    [LLSTRING(SETTING_Allow_Syringe), LLSTRING(SETTING_Allow_Syringe_Desc)],
    ["ACME: Circulation", "Medications"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowAmmoniaInhalant),
    "LIST",
    [LLSTRING(SETTING_Allow_AmmoniaInhalant), LLSTRING(SETTING_Allow_AmmoniaInhalant_Desc)],
    ["ACME: Circulation", "Medications"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowFentanylLozenge),
    "LIST",
    [LLSTRING(SETTING_Allow_FentanylLozenge), LLSTRING(SETTING_Allow_FentanylLozenge_Desc)],
    ["ACME: Circulation", "Medications"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

// Blood Types

{
    _x params ["_type", "_string", "_default"];

    [
        format ["ACM_circulation_BloodType_Ratio_%1", _type],
        "SLIDER",
        [format [LLSTRING(SETTING_BloodType_Ratio_%1), _string], format [LLSTRING(SETTING_BloodType_Ratio_%1_Desc), _string]],
        ["ACME: IV & Blood", "Blood types"],
        [1, 100, _default, 0],
        true,
        {},
        true
    ] call CBA_fnc_addSetting;
} forEach [["O", "O+", 39],["ON", "O-", 5],["A", "A+", 28],["AN", "A-", 3],["B", "B+", 18],["BN", "B-", 2],["AB", "AB+", 4],["ABN", "AB-", 1]];

[
    QGVAR(customBloodTypeList_enable),
    "CHECKBOX",
    [LLSTRING(SETTING_CustomBloodTypeList), LLSTRING(SETTING_CustomBloodTypeList_Desc)],
    ["ACME: IV & Blood", "Blood types"],
    [false],
    true,
    {},
    true
] call CBA_fnc_addSetting;

ADDON = true;
