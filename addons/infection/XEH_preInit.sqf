#include "script_component.hpp"

ADDON = false;

PREP_RECOMPILE_START;
#include "XEH_PREP.hpp"
PREP_RECOMPILE_END;


// Basic

[
    QGVAR(infectionEnabled),
    "CHECKBOX",
    [LLSTRING(SETTING_Enable), LLSTRING(SETTING_Enable_Desc)],
    ["ACME: Systems", "Systems"],
    [true],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(infectionStageTime),
    "SLIDER",
    [LLSTRING(SETTING_StageTime), LLSTRING(SETTING_StageTime_Desc)],
    ["ACME: Trauma", "Infection"],
    [5, 60, 30, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(infectionRiskMultiplier),
    "SLIDER",
    [LLSTRING(SETTING_RiskMultiplier), LLSTRING(SETTING_RiskMultiplier_Desc)],
    ["ACME: Trauma", "Infection"],
    [0.1, 3, 1, 1],
    true
] call CBA_fnc_addSetting;
[
    QGVAR(antibioticCourseMinutes),
    "SLIDER",
    ["Antibiotic course length", "Minutes one working dose of an antibiotic (ertapenem, ceftriaxone or moxifloxacin) keeps full infection coverage. Real doses last many hours; the drug's own in-system clock is much shorter. A new dose after the course ends starts a new course."],
    ["ACME: Trauma", "Infection"],
    [15, 180, 60, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(hardcoreSepsisEvacMinutes),
    "SLIDER",
    ["[HARDCORE] Sepsis evacuation threshold", "Minutes continuously in septic shock before persistent organ dysfunction is latched. Only used while [HARDCORE] Infection / Sepsis is on (ACME: Systems)."],
    ["ACME: Trauma", "Infection"],
    [5, 30, 10, 0],
    true
] call CBA_fnc_addSetting;

[
    QGVAR(feverWarmPerMin),
    "SLIDER",
    ["Fever rise rate", "Maximum core-temperature rise in degrees C per minute from infection thermogenesis. Shock can blunt this response; hemorrhage and burn cooling still compete with it."],
    ["ACME: Trauma", "Infection"],
    [0.05, 0.40, 0.18, 2],
    true
] call CBA_fnc_addSetting;

ADDON = true;
