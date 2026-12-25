// Enable ocular injuries (dust and structural blast trauma).
[
    QGVAR(enable),
    "CHECKBOX",
    [LLSTRING(setting_enable), "Dust and close blasts can irritate or injure the eyes of anyone without eye protection."],
    ["ACME: Systems", "Systems"],
    [true],
    true
] call CBA_fnc_addSetting;

// Count goggles-named eyewear (no ACE_Resistance) as full eye protection
[
    QGVAR(goggles_name_fallback),
    "CHECKBOX",
    [LLSTRING(setting_goggles_name_fallback), "When off, eyewear without ACE protection data only gives the small protection of any facewear."],
    ["ACME: Trauma", "Eye injuries"],
    [true],
    true
] call CBA_fnc_addSetting;

// Probability to get dust in the eyes
[
    QGVAR(probability_dust),
    "SLIDER",
    [LLSTRING(setting_probability_dust), "Percent. Rolled at most every 10 seconds while unprotected eyes are in blowing dust or rotor wash."],
    ["ACME: Trauma", "Eye injuries"],
    [1, 100, 3, 0],
    true
] call CBA_fnc_addSetting;

// Probability to get dust in the eyes which is not treated by blink
[
    QGVAR(probability_dust_heavy),
    "SLIDER",
    [LLSTRING(setting_probability_dust_heavy), "Percent. How many of these rolls leave a heavy foreign body, which blinking does not clear. Also scales the chance that a close blast injures the eye."],
    ["ACME: Trauma", "Eye injuries"],
    [1, 100, 1, 0],
    true
] call CBA_fnc_addSetting;

// Probability to treat the dust in the eyes with blinking
[
    QGVAR(probability_treatment_dust),
    "SLIDER",
    [LLSTRING(setting_probability_treatment_dust), "Percent. A blink always clears some light irritation. With this chance it clears about twice as much."],
    ["ACME: Trauma", "Eye injuries"],
    [1, 100, 20, 0],
    true
] call CBA_fnc_addSetting;

// Natural clearance of eye irritation
[
    QGVAR(dustClearMinutes),
    "SLIDER",
    ["Eye irritation clear time", "Minutes for the worst light eye irritation (dust, rotor wash, blast debris) to clear on its own. Smaller amounts clear proportionally faster. A heavy foreign body takes five times as long. Blinking and eyewash clear it faster."],
    ["ACME: Trauma", "Eye injuries"],
    [0.5, 10, 2, 1],
    true
] call CBA_fnc_addSetting;

// Eye Wash treatment time
[
    QGVAR(eyewash_treatment_time),
    "SLIDER",
    [LLSTRING(setting_eyewash_treatment_time), "Seconds it takes to wash the eyes."],
    ["ACME: Trauma", "Eye injuries"],
    [1, 10, 2, 0],
    true
] call CBA_fnc_addSetting;

// Eye Wash medic required
[
    QGVAR(eyewash_medic_required),
    "LIST",
    [LLSTRING(setting_eyewash_medic_required), "Who can wash a casualty's eyes."],
    ["ACME: Trauma", "Eye injuries"],
    [[0, 1, 2], ["STR_ACE_Medical_Treatment_Anyone", "STR_ACE_Medical_Treatment_Medics", "STR_ACE_Medical_Treatment_Doctors"], 0],
    true
] call CBA_fnc_addSetting;

// Eye Shield treatment time
[
    QGVAR(eyeshield_treatment_time),
    "SLIDER",
    [LLSTRING(setting_eyeShield_treatment_time), "Seconds it takes to put an eye shield on."],
    ["ACME: Trauma", "Eye injuries"],
    [1, 10, 2, 0],
    true
] call CBA_fnc_addSetting;


// Eye Shield medic required
[
    QGVAR(eyeshield_medic_required),
    "LIST",
    [LLSTRING(setting_eyeShield_medic_required), "Who can put an eye shield on a casualty."],
    ["ACME: Trauma", "Eye injuries"],
    [[0, 1, 2], ["STR_ACE_Medical_Treatment_Anyone", "STR_ACE_Medical_Treatment_Medics", "STR_ACE_Medical_Treatment_Doctors"], 0],
    true
] call CBA_fnc_addSetting;


// ACME 1.3.0 structural ocular-trauma behavior.
// Ordinary mode is game-compressed: structural injury can resolve over a useful mission timescale,
// especially when protected. Hardcore converts structural trauma into a stabilization/evacuation problem.
[
    QGVAR(structuralRecoveryMinutes),
    "SLIDER",
    ["Structural eye recovery time", "Minutes for structural eye trauma to recover in normal mode while protected by an eye shield. Unshielded recovery is slower. Has no field-healing effect when Persistent Ocular Trauma is enabled."],
    ["ACME: Trauma", "Eye injuries"],
    [5, 30, 12, 0],
    true
] call CBA_fnc_addSetting;
