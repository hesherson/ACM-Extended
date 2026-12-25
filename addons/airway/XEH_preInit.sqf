#include "script_component.hpp"

ADDON = false;

PREP_RECOMPILE_START;
#include "XEH_PREP.hpp"
PREP_RECOMPILE_END;


// Basic

[
    QGVAR(enable),
    "CHECKBOX",
    [LSTRING(SETTING_Enable), LSTRING(SETTING_Enable_Desc)],
    ["ACME: Systems", "Systems"],
    [true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(airwayCollapseChance),
    "SLIDER",
    [LSTRING(SETTING_AirwayCollapseChance), "How easily the airway of an unconscious casualty falls shut when nothing holds it open. 1 is normal, 2 twice as often, 0 never."],
    ["ACME: Airway & Breathing", "Airway"],
    [0, 2, 1, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(airwayObstructionBloodChance),
    "SLIDER",
    [LSTRING(SETTING_AirwayObstructionChance_Blood), "How easily a bleeding head wound fills the airway of an unconscious casualty with blood. 1 is normal, 2 twice as often, 0 never."],
    ["ACME: Airway & Breathing", "Airway"],
    [0, 2, 1, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(airwayObstructionVomitChance),
    "SLIDER",
    [LSTRING(SETTING_AirwayObstructionChance_Vomit), "How easily an unconscious casualty vomits into the airway. 1 is normal, 2 twice as often, 0 never."],
    ["ACME: Airway & Breathing", "Airway"],
    [0, 2, 1, 1],
    true
] call CBA_fnc_addSetting;

// Airway Management

[
    QGVAR(allowSuctionBag),
    "LIST",
    [LSTRING(SETTING_Allow_SuctionBag), LSTRING(SETTING_Allow_SuctionBag_Desc)],
    ["ACME: Airway & Breathing", "Airway management"],
    [SETTING_DROPDOWN_SKILL, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowACCUVAC),
    "LIST",
    [LSTRING(SETTING_Allow_ACCUVAC), LSTRING(SETTING_Allow_ACCUVAC_Desc)],
    ["ACME: Airway & Breathing", "Airway management"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

// Surgical Airway

[
    QGVAR(allowSurgicalAirway),
    "LIST",
    [LSTRING(SETTING_Allow_SurgicalAirway), LSTRING(SETTING_Allow_SurgicalAirway_Desc)],
    ["ACME: Airway & Breathing", "Airway management"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

// Airway Adjunct

[
    QGVAR(treatmentTimeOPA),
    "SLIDER",
    [LSTRING(SETTING_TreatmentTime_OPA), LSTRING(SETTING_TreatmentTime_OPA_Desc)],
    ["ACME: Airway & Breathing", "Airway adjuncts"],
    [1, 30, 3, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(treatmentTimeNPA),
    "SLIDER",
    [LSTRING(SETTING_TreatmentTime_NPA), LSTRING(SETTING_TreatmentTime_NPA_Desc)],
    ["ACME: Airway & Breathing", "Airway adjuncts"],
    [1, 30, 3, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(treatmentTimeSGA),
    "SLIDER",
    [LSTRING(SETTING_TreatmentTime_SGA), LSTRING(SETTING_TreatmentTime_SGA_Desc)],
    ["ACME: Airway & Breathing", "Airway adjuncts"],
    [1, 30, 5, 1],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowOPA),
    "LIST",
    [LSTRING(SETTING_Allow_OPA), LSTRING(SETTING_Allow_OPA_Desc)],
    ["ACME: Airway & Breathing", "Airway adjuncts"],
    [SETTING_DROPDOWN_SKILL, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowNPA),
    "LIST",
    [LSTRING(SETTING_Allow_NPA), LSTRING(SETTING_Allow_NPA_Desc)],
    ["ACME: Airway & Breathing", "Airway adjuncts"],
    [SETTING_DROPDOWN_SKILL, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(allowSGA),
    "LIST",
    [LSTRING(SETTING_Allow_SGA), LSTRING(SETTING_Allow_SGA_Desc)],
    ["ACME: Airway & Breathing", "Airway adjuncts"],
    [SETTING_DROPDOWN_SKILL, 1],
    true
] call CBA_fnc_addSetting;

/*[
    QGVAR(airwayAdjunctReusable),
    "CHECKBOX",
    [LSTRING(SETTING_AirwayAdjunctsReusable), LSTRING(SETTING_AirwayAdjunctsReusable_Desc)],
    ["ACME: Airway & Breathing", "Airway adjuncts"],
    [false],
    true
] call CBA_fnc_addSetting;*/

ADDON = true;
