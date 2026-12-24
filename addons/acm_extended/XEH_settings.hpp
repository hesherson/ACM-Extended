// CBA settings. they are exposed in addon options under the "ACM Extended:" listings, covering systems,
// circulation, infusion and iv, neuro and TBI, debug, and accessibility.
// this holds the debug toggle and the most useful live-tunable knobs for testing the TBI loop.

// the master debug gate. it defaults to off, and every debug menu action, HUD and feature is hidden unless it is
// on.
// the duplicate setting ACME_debug_enabled is registered in XEH_preInit.sqf. it is kept out here so CBA does not
// overwrite saved values.

// the duplicate setting ACME_tbi_applyVitals is registered in XEH_preInit.sqf. it is kept out here so CBA does
// not overwrite saved values.

// the duplicate setting ACME_tbi_cppTarget is registered in XEH_preInit.sqf. it is kept out here so CBA does not
// overwrite saved values.

// the duplicate setting ACME_tbi_volumeAdequateFloor is registered in XEH_preInit.sqf. it is kept out here so
// CBA does not overwrite saved values.

// the duplicate setting ACME_tbi_herniationICP is registered in XEH_preInit.sqf. it is kept out here so CBA does
// not overwrite saved values.

// the blood spoilage master toggle. on, the default, means the cold chain spoils warm blood as normal. off means
// blood never turns into spoiled blood, so the cooler, the coolant and the thaw still tick and the final spoil
// step is skipped. it is for servers and sessions that do not want to manage the cold chain.
[
    "ACME_bloodSpoilEnabled",
    "CHECKBOX",
    ["Blood spoilage", "When ON, warm/out-of-date blood spoils into Spoiled Blood (the normal cold-chain). Turn OFF to disable new spoilage. Server setting. Restart the mission after editing."],
    ["ACME: IV & Blood", "Blood"],
    true,
    1,
    {},
    true
] call CBA_fnc_addSetting;

[
    "ACME_flushReqEnabled",
    "CHECKBOX",
    ["Require saline flush after push", "When ON, selected Narc Box IV/IO pushes require a saline flush before taking effect."],
    ["ACME: Circulation", "Medications"],
    true,
    1,
    {}
] call CBA_fnc_addSetting;

// cold-blood transfusion hypothermia.
// unwarmed, cooler-stored, [cooled] blood pulls the core temperature of the patient down as it transfuses, which
// feeds the lethal triad, unless a medic runs it through the LifeWarmer quantum, which flips it to warming.
[
    "ACME_coldBloodHypothermia",
    "CHECKBOX",
    ["Cold blood causes hypothermia", "When ON, unwarmed (cold/[Cooled]) blood drops the patient's core temperature during transfusion. Use the LifeWarmer to negate it. Turn OFF to make all blood temperature-neutral."],
    ["ACME: IV & Blood", "Blood"],
    true,
    1,
    {}
] call CBA_fnc_addSetting;

[
    "ACME_cooler_tempDropPerLiter",
    "SLIDER",
    ["Cold blood cooling (C per liter)", "How many degrees C of core temperature one liter of unwarmed cold blood removes as it transfuses. Higher = harsher transfusion hypothermia."],
    ["ACME: IV & Blood", "Blood"],
    [0, 4, 1.1, 2],
    1,
    {}
] call CBA_fnc_addSetting;

// temperature-dependent blood flow rate.
// cold, cooler-stored blood is viscous and runs slower, warmed blood runs slightly faster, and normal
// room-temperature blood is unaffected, at a multiplier of 1. it encourages running cold units through the
// warmer.
[
    "ACME_coldBlood_flowMult",
    "SLIDER",
    ["Cold blood flow rate (x)", "Flow-rate multiplier for unwarmed COLD ([Cooled]) blood. Below 1 = slower (more viscous). Set to 1 to remove the cold flow penalty."],
    ["ACME: IV & Blood", "Blood"],
    [0.2, 1, 0.65, 2],
    1,
    {}
] call CBA_fnc_addSetting;

[
    "ACME_warmedBlood_flowMult",
    "SLIDER",
    ["Warmed blood flow rate (x)", "Flow-rate multiplier for WARMED blood. Above 1 = slightly faster. Set to 1 for no warmed-flow bonus."],
    ["ACME: IV & Blood", "Blood"],
    [1, 2, 1.1, 2],
    1,
    {}
] call CBA_fnc_addSetting;

// hold-bag weapon handling.
// while holding an iv bag up, the back-slung weapons of the medic are removed and restored afterward, so they
// cannot clip the ground in the crouch and loop collision audio with some weapon mods. turn it off to stow the
// weapon on the back instead, with no removal, which avoids any weapon-loss risk on a hard disconnect
// mid-hold.
[
    "ACME_hang_removeWeapon",
    "CHECKBOX",
    ["Stow weapons off-body while holding bag", "ON: remove back weapons during the hold (restored when it ends) to stop the ground-collision audio loop. OFF: keep the weapon on the back."],
    ["ACME: IV & Blood", "Infusion"],
    true,
    1,
    {}
] call CBA_fnc_addSetting;


// accessibility: the global colorblind-safe cue palette.
// it applies to the procedural colored cues across the ACM extended minigames and HUD overlays.
[
    "ACME_a11y_colorblindMode",
    "LIST",
    ["Colorblind mode", "Recolors ACM Extended procedural cues into palettes that remain distinguishable for common color-vision deficiencies. Applies to IV palpation, chest-seal fingers, BVM/EMMA/AED cues, and other colored runtime overlays."],
    ["ACME: Interface", "Accessibility"],
    [
        ["normal", "deuteranomaly", "deuteranopia", "protanomaly", "protanopia", "tritanomaly", "tritanopia", "achromatopsia"],
        ["Off / normal", "Deuteranomaly", "Deuteranopia", "Protanomaly", "Protanopia", "Tritanomaly", "Tritanopia", "Achromatopsia / monochrome"],
        0
    ],
    2,
    {
        missionNamespace setVariable ["ACME_a11y_colorblindMode", _this, false];
        // force color-built displays to rebuild immediately. per-frame cues recolor on their next tick.
        if (!isNil "BIS_fnc_rscLayer") then {
            private _emmaLayer = "ACME_EMMA" call BIS_fnc_rscLayer;
            _emmaLayer cutText ["", "PLAIN"];
            uiNamespace setVariable ["ACME_EMMA_DLG", displayNull];
            private _bvmLayer = "ACME_BVMVent" call BIS_fnc_rscLayer;
            _bvmLayer cutText ["", "PLAIN"];
            uiNamespace setVariable ["ACME_BVMVent_DLG", displayNull];
        };
        if (!isNil "ACME_fnc_chestSealRender") then { [] call ACME_fnc_chestSealRender; };
        if (!isNil "ACME_fnc_ivMinigameRenderMarks") then { [] call ACME_fnc_ivMinigameRenderMarks; };
    }
] call CBA_fnc_addSetting;

// the wristwatch while giving breaths (ACME_fnc_bvmWatch, B410).
[
    "ACME_bvmWatch",
    "CHECKBOX",
    ["Watch during CPR and bagging", "Automatically show your watch during chest compressions and manual BVM ventilation."],
    ["ACME: Interface", "Accessibility"],
    true,
    2,
    {}
] call CBA_fnc_addSetting;

// accessibility: the BVM ventilation visual cue.
// the blue circle pulses from the same instant ACM plays the BVM squeeze sound.
[
    "ACME_a11y_bvmVentCircle",
    "CHECKBOX",
    ["BVM ventilation visual cue", "Show a blue inflating circle when the BVM ventilation sound plays. Client-side per player."],
    ["ACME: Interface", "Accessibility"],
    true,
    2,
    {}
] call CBA_fnc_addSetting;

// the inflate window. the default is the squeeze's 1 s (fnc_useBVM.sqf, tools/build_bvm_poses.py SQUEEZE).
[
    "ACME_a11y_bvmVentInflateSec",
    "SLIDER",
    ["BVM cue: inflate time (s)", "How long the circle takes to inflate from default size to peak."],
    ["ACME: Interface", "Accessibility"],
    [0.3, 3, 1, 2],
    2,
    {}
] call CBA_fnc_addSetting;

// accessibility: the optional left-aligned medical menu.
// it left-aligns the treatment menu labels. it is client-side per player.
[
    "ACME_a11y_menuLeftAlign",
    "CHECKBOX",
    ["Left-align medical menu", "Left-align treatment menu button labels. Client-side per player."],
    ["ACME: Interface", "Medical menu"],
    false,
    2,
    {
        private _disp = uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull];
        if (isNull _disp) exitWith {};
        if (isNil "ace_medical_gui_fnc_updateActions") exitWith {};
        // The renderer selects the new button class without clearing open groups.
        [_disp] call ace_medical_gui_fnc_updateActions;
    }
] call CBA_fnc_addSetting;

// Grouped menus use left-aligned headers and children. The independent alignment
// checkbox still controls the flat layout; neither setting overwrites the other.
[
    "ACME_menuNestEnabled",
    "CHECKBOX",
    ["Group medical menu into dropdowns", "Groups treatments into expandable Airway, Breathing, Chest, Positioning, Capnography, AED and Debug sections. Head medications use PO/IN/BUC or By Mouth/Inhaled/Buccal, according to Clinical Descriptors. Groups use left alignment; turning this off restores a flat menu and your alignment choice. Client-side per player."],
    ["ACME: Interface", "Medical menu"],
    true,
    2,
    {
        private _disp = uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull];
        if (!isNull _disp && {!isNil "ace_medical_gui_fnc_updateActions"}) then {
            // The renderer resets groups only if the setting value actually changed.
            [_disp] call ace_medical_gui_fnc_updateActions;
        };
    }
] call CBA_fnc_addSetting;

// ventilator: the battery model, on or off.
// the electrical clock is the point of the battery. a ventilated casualty becomes a reason to move, and reaching
// a vehicle becomes an objective rather than a ride home. not every mission wants that pressure, so it can be
// switched off wholesale. with it off the battery is pinned full and flagged as externally powered, which means
// the icon, the readouts and the LOW and CRITICAL alarms all resolve to fine without any of them needing to
// know the setting exists. it is mission-side, so a server decides it for everyone.
[
    "ACME_vent_batteryEnabled",
    "CHECKBOX",
    ["Ventilator battery drains", "ON (default): the Ventway Sparrow runs on its battery, drains faster at high PEEP, rate and pressure, raises LOW BATTERY at 25% and BATTERY CRITICAL at 10%, and stops at 0% leaving you to bag. Vehicle power halts the drain and recharges it. OFF: the machine simply runs, no charge management and no battery alarms."],
    ["ACME: Airway & Breathing", "Ventilator"],
    true,
    1,
    {}
] call CBA_fnc_addSetting;

// accessibility: colored group headers.
[
    "ACME_menuColorHeaders",
    "CHECKBOX",
    ["Use separate colors for medical menu sections", "OFF (default): all dropdown headings use cream text. ON: each section uses its own color. Open headings keep their brightness. Regular action rows use uniform white text. Requires grouped menus for headings. Personal display preference."],
    ["ACME: Interface", "Medical menu"],
    false,
    2,
    {}
] call CBA_fnc_addSetting;

// color-vision correction strength for the comprehensive client-local mode registered above.
[
    "ACME_a11y_colorblindStrength",
    "SLIDER",
    ["Colorblind correction strength", "How far to push the correction. Full strength is not always the most readable result, particularly for mild deficiency, so this can be dialled back. No effect when the mode above is Off."],
    ["ACME: Interface", "Accessibility"],
    [0, 1, 1, 2],
    2,
    { missionNamespace setVariable ["ACME_a11y_colorblindStrength", _this, false]; }
] call CBA_fnc_addSetting;

// junctional wounds: the bleed rate and the appearance frequency.
// this is the bleed rate multiplier on the tuned per-part junctional arterial drain, whose baseline
// ACME_junctionalBleedNorm is 0.10 l/min per part in normal mode and 0.15 in Hardcore. 1.0 is the default balance. the change-callback writes the
// effective base variable the bleed pfh reads, so live changes take effect on the next tick with no
// rebleed.
[
    "ACME_junctionalBleedMult",
    "SLIDER",
    ["Junctional bleed rate", "Multiplier on the junctional arterial bleed rate (per open/packed junction). 1.0 = default. Higher bleeds out faster."],
    ["ACME: Trauma", "Bleeding"],
    [0.25, 3.0, 1.0, 2],
    1,
    {
        params ["_value"];
        private _base = if (missionNamespace getVariable ["ACME_hc_junc", false]) then {
            missionNamespace getVariable ["ACME_junctionalBleedHardcoreNorm", 0.15]
        } else {
            missionNamespace getVariable ["ACME_junctionalBleedBaseNorm", 0.10]
        };
        missionNamespace setVariable ["ACME_junctionalBleedNorm", _base * _value, false];
    }
] call CBA_fnc_addSetting;

// the appearance-frequency multiplier on both junctional spawn chances, where the velocity-wound baseline is
// 0.60 and the large-avulsion baseline is 0.15, rolled per incoming wound in fn_junctionalrollspawn. 1.0 is the
// default and 0 never spawns junctionals from wounds. it is clamped, so the effective chance never exceeds
// 1.0.
[
    "ACME_junctionalFreqMult",
    "SLIDER",
    ["Junctional appearance frequency", "Multiplier on the chance an incoming wound spawns a junctional bleed. 1.0 = default. 0 = junctionals never spawn from wounds."],
    ["ACME: Trauma", "Bleeding"],
    [0.0, 2.0, 1.0, 2],
    1,
    {
        params ["_value"];
        private _hardcore = missionNamespace getVariable ["ACME_hc_junc", false];
        private _velocityBase = [0.60, 0.85] select _hardcore;
        private _avulsionBase = [0.15, 0.30] select _hardcore;
        missionNamespace setVariable ["ACME_junctionalChanceVelocity", (_velocityBase * _value) min 1.0, false];
        missionNamespace setVariable ["ACME_junctionalChanceAvulsion", (_avulsionBase * _value) min 1.0, false];
    }
] call CBA_fnc_addSetting;

// the blood type lock, for single player only.
// it is client-side. it forces the ACM blood type of every casualty to a chosen type instead of ACM's per-reload
// random roll, which in single player rerolls on every reload by design. mp already derives a stable type from
// the player UID, so this is pointless and disabled there.
// the index maps to ACM's blood type constants: 0 is off, 1 is o+, 2 is o-, 3 is a+, 4 is a-, 5 is b+, 6 is b-,
// 7 is ab+ and 8 is ab-. the option index minus 1 is the ACM constant.
[
    "ACME_bloodTypeLock",
    "LIST",
    ["Lock blood type (Single player ONLY!)", "SINGLE PLAYER ONLY. Forces every casualty to the chosen blood type instead of ACM's random per-reload roll, for repeatable testing. Has no effect in multiplayer (blood type is UID-stable there). Clientside."],
    ["ACME: IV & Blood", "Blood"],
    [
        [0, 1, 2, 3, 4, 5, 6, 7, 8],
        ["Off", "O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"],
        0
    ],
    2,
    {}
] call CBA_fnc_addSetting;

// blood fridge: the default stock and the regen interval.
// these are global and server-authoritative. they set the default load a blood fridge spawns with and how often
// it regenerates, used when a fridge is placed with no explicit per-placement overrides, because the eden
// attributes or the zeus popup override these per fridge. the counts are 500 ml units.
[
    "ACME_bf_defOPos", "SLIDER",
    ["Blood fridge: default O+ units", "Default number of 500 mL O-positive units a newly placed blood fridge spawns with (and regenerates to)."],
    ["ACME: IV & Blood", "Blood fridge"],
    [0, 40, 6, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_bf_defOPos", round _v, false]; }
] call CBA_fnc_addSetting;
[
    "ACME_bf_defONeg", "SLIDER",
    ["Blood fridge: default O- units", "Default number of 500 mL O-negative (universal donor) units a newly placed blood fridge spawns with."],
    ["ACME: IV & Blood", "Blood fridge"],
    [0, 40, 2, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_bf_defONeg", round _v, false]; }
] call CBA_fnc_addSetting;
[
    "ACME_bf_defOther", "SLIDER",
    ["Blood fridge: default units (each other type)", "Default number of 500 mL units of each remaining type (A+, A-, B+, B-, AB+, AB-) a newly placed fridge spawns with."],
    ["ACME: IV & Blood", "Blood fridge"],
    [0, 40, 0, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_bf_defOther", round _v, false]; }
] call CBA_fnc_addSetting;

// the regen interval, expressed in in-game hours and minutes. the fridge refills to its configured load once
// this much in-game time has elapsed since its last restock. the default is 24 in-game hours and 0 minutes,
// which is the classic daily behavior. the two sliders sum, and if both are 0 the fridge never
// regenerates.
[
    "ACME_bf_regenHours", "SLIDER",
    ["Blood fridge: regen interval (hours)", "In-game HOURS between blood fridge regenerations. Adds to the minutes setting. Default 24. Set hours and minutes both to 0 to disable regeneration."],
    ["ACME: IV & Blood", "Blood fridge"],
    [0, 72, 24, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_bf_regenHours", round _v, false]; }
] call CBA_fnc_addSetting;
[
    "ACME_bf_regenMinutes", "SLIDER",
    ["Blood fridge: regen interval (minutes)", "In-game MINUTES between blood fridge regenerations, added to the hours setting. Default 0."],
    ["ACME: IV & Blood", "Blood fridge"],
    [0, 59, 0, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_bf_regenMinutes", round _v, false]; }
] call CBA_fnc_addSetting;

// B14: IV legacy threshold retained; IM and nasal routes have distinct equivalent contributions.
// The shared hypnotic load is induction-normalized. Maintenance has hysteresis and all consumers
// read the same live setting; no startup write silently overrides a server's customization.
[
    "ACME_ket_induceThreshold", "SLIDER",
    ["Ketamine: induction threshold", "Legacy IV-equivalent ketamine load for AI induction. Default 7 equals approximately 1.75 mg/kg IV or 4.4 mg/kg IM at full modeled effect, without other sedatives. Game tuning, not a clinical dosing tool. Propofol and midazolam contribute through a shared normalized hypnosis model; small analgesic doses alone do not cause induction."],
    ["ACME: Airway & Breathing", "Intubation & RSI"],
    [2, 25, 7, 1],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_ket_induceThreshold", _v, false]; }
] call CBA_fnc_addSetting;
[
    "ACME_ket_maintainThreshold", "SLIDER",
    ["Ketamine: maintenance threshold", "Legacy-equivalent maintenance setting shared by ALL hypnotics. Divided by the induction setting to obtain the normalized maintenance threshold. Default 1.2 supports sustained manual infusions after induction. Below it, only drug-caused unconsciousness can resolve, and only with stable native vitals. Tube presence does not provide sedation."],
    ["ACME: Airway & Breathing", "Intubation & RSI"],
    [0.5, 20, 1.2, 1],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_ket_maintainThreshold", _v, false]; }
] call CBA_fnc_addSetting;

// rocuronium paralysis, the RSI paralytic. The native medication-count value already includes its onset envelope.
// Runtime/debug logic uses 0.5 as the normal block threshold; the old CBA default of 3 silently overwrote that on
// every mission and left even very large doses reported as sub-dose. This is a game-model tuning scale, not a
// clinical dosing recommendation.
[
    "ACME_roc_blockThreshold", "SLIDER",
    ["Rocuronium: paralysis threshold", "Effective modeled rocuronium level at/above which neuromuscular blockade is established. Default 0.5 matches the runtime/debug model. Game tuning only; not a clinical dosing tool."],
    ["ACME: Airway & Breathing", "Intubation & RSI"],
    [0.1, 3, 0.5, 1],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_roc_blockThreshold", _v, false]; }
] call CBA_fnc_addSetting;
[
    "ACME_roc_onsetSeconds", "SLIDER",
    ["Rocuronium: onset (seconds)", "Time from a paralyzing dose to full paralysis. Real rocuronium onset at an intubating dose is about 45-60 s."],
    ["ACME: Airway & Breathing", "Intubation & RSI"],
    [15, 120, 60, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_roc_onsetSeconds", _v, false]; }
] call CBA_fnc_addSetting;

// the ventilator scroll rate cap.
// this is the minimum time in seconds between accepted dial and scroll steps on the ventilator. higher gives a
// slower maximum scroll, and less dial-sound spam, and lower gives a faster one. scroll steps arriving sooner
// than this after the last one are ignored entirely. the default is 0.065 s, about 15 steps per second. it was 0.09 until 2026-12-05, which overrode the 0.065 that the dial sounds were sped up for;
// the two now agree.
[
    "ACME_vent_scrollCooldown", "SLIDER",
    ["Ventilator: scroll rate cap (s)", "Minimum seconds between dial steps on the ventilator. Higher slows the max scroll speed and reduces dial-sound spam."],
    ["ACME: Airway & Breathing", "Ventilator"],
    [0.02, 0.30, 0.065, 3],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_vent_scrollCooldown", _v, false]; }
] call CBA_fnc_addSetting;

// cabin motion, the minigame shake in a moving vehicle.
// every number in fn_motionshake is exposed. the defaults are the tuned values, so leaving these alone changes
// nothing. the two most worth touching by feel are the lull floor, which gives bigger openings, and the bump
// cooldown, which is how often rough air is allowed to ruin a stick you had lined up.

[
    "ACME_motion_enable", "CHECKBOX",
    ["Enable cabin motion", "Minigames shake in a moving vehicle. Off = perfectly steady everywhere."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [true],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_enable", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_maxSpeed", "SLIDER",
    ["Full-shake airspeed (km/h)", "Airspeed at which the vibration reaches full strength. MH-60 cruises 260-280 km/h."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [120, 320, 260, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_maxSpeed", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_vibAmplitude", "SLIDER",
    ["Vibration strength", "The airframe humming. Small and fast. Felt, not seen."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0, 0.03, 0.007, 3],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_vibAmplitude", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_vibTau", "SLIDER",
    ["Vibration ramp (s)", "Seconds for the vibration to settle to a new level. Nothing snaps."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0.1, 4, 1.1, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_vibTau", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_taperSpeed", "SLIDER",
    ["Taper below (km/h)", "Below this airspeed the buzz falls away. Landing should feel like landing."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0, 200, 100, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_taperSpeed", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_rotorIdle", "SLIDER",
    ["Rotors-idling hum", "Rotors turning on the deck: a gentle hum, not silence, not a cruise."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0, 0.6, 0.12, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_rotorIdle", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_manAmplitude", "SLIDER",
    ["Bank strength", "The airframe banking. Large and slow. This is where the severity lives."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0, 0.2, 0.055, 3],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_manAmplitude", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_manTau", "SLIDER",
    ["Bank ramp (s)", "Seconds for a bank to ramp in and ramp back out. No instant on/off."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0.1, 4, 0.75, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_manTau", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_envMin", "SLIDER",
    ["Lull floor (the opening)", "In a lull the cabin settles to this fraction of full strength, giving you a WINDOW to commit. Lower = bigger openings."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0.05, 1, 0.3, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_envMin", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_envRateA", "SLIDER",
    ["Swell rate A (Hz)", "First envelope oscillator. Incommensurate with B so the pattern never repeats."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0.03, 0.8, 0.17, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_envRateA", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_envRateB", "SLIDER",
    ["Swell rate B (Hz)", "Second envelope oscillator."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0.03, 0.8, 0.29, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_envRateB", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_bumpAmp", "SLIDER",
    ["Bump strength", "A discrete jolt of rough air. Sharp attack, fast decay."],
    ["ACME: Evacuation & Transport", "Cabin bumps"],
    [0, 0.1, 0.022, 3],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_bumpAmp", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_bumpDur", "SLIDER",
    ["Bump duration (s)", "How long one jolt lasts. Short. It is a hit, not a wallow."],
    ["ACME: Evacuation & Transport", "Cabin bumps"],
    [0.05, 1, 0.2, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_bumpDur", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_burstMax", "SLIDER",
    ["Max bumps per burst", "Rough air hits you up to this many times in quick succession."],
    ["ACME: Evacuation & Transport", "Cabin bumps"],
    [1, 6, 3, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_burstMax", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_burstGapMin", "SLIDER",
    ["Gap within a burst, min (s)", "Spacing between hits inside one burst."],
    ["ACME: Evacuation & Transport", "Cabin bumps"],
    [0.05, 1, 0.13, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_burstGapMin", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_burstGapMax", "SLIDER",
    ["Gap within a burst, max (s)", "Spacing between hits inside one burst."],
    ["ACME: Evacuation & Transport", "Cabin bumps"],
    [0.05, 1.5, 0.34, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_burstGapMax", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_bumpCooldownMin", "SLIDER",
    ["Cooldown after a burst, min (s)", "The calm after rough air. This is what PROTECTS the window: if a bump could land at any instant there would be no safe moment to commit."],
    ["ACME: Evacuation & Transport", "Cabin bumps"],
    [0.5, 30, 4, 1],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_bumpCooldownMin", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_motion_bumpCooldownMax", "SLIDER",
    ["Cooldown after a burst, max (s)", "The calm after rough air."],
    ["ACME: Evacuation & Transport", "Cabin bumps"],
    [1, 60, 14, 1],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_motion_bumpCooldownMax", _v, false]; }
] call CBA_fnc_addSetting;

// Local presentation preferences. These do not change patient state or treatment rates.
[
    "ACME_motion_interpolate", "CHECKBOX",
    ["Smooth vehicle shake", "Smooths the shared motion offset before artwork and hit targets move. Helps readability at low FPS. Does not generate frames."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    true, 2, {}
] call CBA_fnc_addSetting;
[
    "ACME_motion_interpolationTime", "SLIDER",
    ["Vehicle shake smoothing (s)", "Longer values soften rapid vibration more. Lower values follow the original movement more closely."],
    ["ACME: Evacuation & Transport", "Cabin motion"],
    [0.02, 0.4, 0.12, 2], 2, {}
] call CBA_fnc_addSetting;
[
    "ACME_minigameNV_focusBlur", "SLIDER",
    ["NV scene focus blur", "Adds a small local scene blur while goggles are on in a procedure. Zero disables it. Native NV masks, colors, grain and gain are left alone. This does not blur 2D dialog text or art."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [0, 1, 0.35, 2], 2, {}
] call CBA_fnc_addSetting;

// minigame darkness.
// it ports ACE's map light. the beam is not a light, it is a shade with a hole in it, because arma has no blend
// modes and you cannot paint light onto black to reveal what is under it.

[
    "ACME_darkness_enable", "CHECKBOX",
    ["Enable minigame darkness", "Minigames go dark at night. You need a light source to work."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [true],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_darkness_enable", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_darkness_maxAlpha", "SLIDER",
    ["Darkness intensity", "How black it gets with no light. 1.0 = fully black. Anything less and a bright body image is still readable."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [0.5, 1, 1.0, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_darkness_maxAlpha", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_darkness_cabinRelief", "SLIDER",
    ["Closed-cabin relief", "A buttoned-up vehicle gets a hint of instrument glow. 1.0 = none at all. A doorless bird always gets none."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [0.5, 1, 0.97, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_darkness_cabinRelief", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_darkness_beamScale", "SLIDER",
    ["Torch beam width", "Divided by each flashlight's own size value, exactly as ACE does it, so a Maglite throws a wider pool than a weapon light."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [0.5, 4, 1.55, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_darkness_beamScale", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_darkness_boost", "SLIDER",
    ["Darkness boost", "Multiplies ACE's own darkness before clamping. ACE tops out near 0.86 at a moonlit ambient because the map only needs to be hard to read. Raise this until the body image is genuinely invisible without a torch."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [1.0, 3.0, 1.25, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_darkness_boost", _v, false]; }
] call CBA_fnc_addSetting;


[
    "ACME_darkness_adaptRelief", "SLIDER",
    ["Dark adaptation relief", "How much fully dark-adapted eyes lift the shade. Not enough to work by: enough to make out a limb. This is the ONLY thing that is ever less than black at night, and using a torch takes it away. Set to 0 to disable dark adaptation entirely."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [0, 0.35, 0.11, 2],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_darkness_adaptRelief", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_darkness_constrictTau", "SLIDER",
    ["Pupil constriction (s)", "Seconds for your pupils to shut when the light comes on. Fast."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [0.2, 8, 1.6, 1],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_darkness_constrictTau", _v, false]; }
] call CBA_fnc_addSetting;

[
    "ACME_darkness_dilateTau", "SLIDER",
    ["Dark recovery (s)", "Seconds for your night vision to come back after the light goes off. SLOW. The asymmetry is the point: switching the torch off does not hand you your night vision back."],
    ["ACME: Evacuation & Transport", "Minigame darkness"],
    [1, 60, 16, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_darkness_dilateTau", _v, false]; }
] call CBA_fnc_addSetting;

// intubation, the laryngoscopy attempt.
// this is the seconds a single laryngoscopy attempt can run before it is abandoned as no view. the apnea clock
// latches on when the blade first enters the mouth and runs until the tube passes or the attempt fails.
// standard teaching is a thirty second cap per look, and higher is more forgiving.
[
    "ACME_laryngo_attemptLimit", "SLIDER",
    ["Intubation: attempt time limit (s)", "Seconds a single laryngoscopy attempt may run before it is abandoned as no view. The clock runs from blade insertion until the tube passes."],
    ["ACME: Airway & Breathing", "Intubation & RSI"],
    [10, 90, 30, 0],
    1,
    { params ["_v"]; missionNamespace setVariable ["ACME_laryngo_attemptLimit", _v, false]; }
] call CBA_fnc_addSetting;

// ACME consumes the Server source only. Restart fixes the policy for the mission's saved clocks.
["ACME_clinicalTimeBasis","LIST",
 ["Drug and blood clock","Server setting. In-game time follows the server's time multiplier. Real-life time uses elapsed seconds. Restart the mission after editing."],
 ["ACME: Systems", "Persistence"],[[0,1],["Real-life time","In-game time"],0],1,{},true] call CBA_fnc_addSetting;
["ACME_medicationTimeScale","SLIDER",
 ["Medication half-life multiplier","Server setting. 1.00 uses reference half-lives; lower values speed up washout. Restart the mission after editing."],
 ["ACME: Circulation", "Medications"],[0.05,4,1,2],1,{},true] call CBA_fnc_addSetting;
["ACME_bloodRealTime","CHECKBOX",
 ["Real-time blood storage","Server setting. Uses reference cold-chain and use windows in real elapsed seconds. Disable for the older short-mission cold chain. Restart the mission after editing."],
 ["ACME: Systems", "Persistence"],true,1,{},true] call CBA_fnc_addSetting;
{
    _x params ["_name","_title","_max","_default"];
    [_name,"SLIDER",[_title,"Server setting. Restart the mission after editing."],
        ["ACME: Systems", "Persistence"],[1,_max,_default,0],1,{},true] call CBA_fnc_addSetting;
} forEach [
    ["ACME_persistentCooler1Hours","1U cooler cooling hours",120,24],
    ["ACME_persistentCooler2Hours","2U cooler cooling hours",120,24],
    ["ACME_persistentCooler4Hours","4U cooler cooling hours",120,48],
    ["ACME_bloodStoredWarmHours","Stored whole blood out of controlled storage (hours)",24,4],
    ["ACME_bloodFreshHours","Fresh whole blood from collection (hours)",48,24],
    ["ACME_bloodSpikedHours","Spiked whole blood use window (hours)",24,4],
    ["ACME_bloodFridgeDays","Refrigerated CPD whole blood stock (days)",42,21]
];

// B407 server load. The clinical workers tick a few casualties per frame (ACME_fnc_sliceDue). These three knobs
// trade how often a far AI casualty is updated against script time on the machine that owns it.
[
    "ACME_perf_aiLod",
    "CHECKBOX",
    ["Slower updates for far AI casualties", "When ON, an AI casualty with no player nearby is updated about once a second instead of four times a second. The physiology integrates over the real elapsed time, so outcomes do not change. Players, casualties near a player and ventilated patients always keep the full rate."],
    ["ACME: Systems", "Performance"],
    true,
    1,
    {}
] call CBA_fnc_addSetting;
[
    "ACME_perf_hotRadius",
    "SLIDER",
    ["Full-rate radius around players (m)", "AI casualties within this distance of any player are updated at the full rate."],
    ["ACME: Systems", "Performance"],
    [10, 300, 50, 0],
    1,
    {}
] call CBA_fnc_addSetting;
[
    "ACME_perf_sliceBudgetMs",
    "SLIDER",
    ["Clinical script budget per frame (ms)", "Upper bound on the clinical worker time spent in one frame on each machine. When more casualties are due than fit, the rest wait for the next frames."],
    ["ACME: Systems", "Performance"],
    [0.5, 5, 1.5, 1],
    1,
    {}
] call CBA_fnc_addSetting;
[
    "ACME_pose_lookCam",
    "CHECKBOX",
    ["Mouse look during CPR and bagging", "While you compress or bag, the mouse turns your view like a head, up, down and to the sides, without Alt. The view key switches between first and third person. Off: the game's own view (up and down by the mouse, sideways only in free look)."],
    ["ACME: Interface", "Medical menu"],
    true,
    2,
    {}
] call CBA_fnc_addSetting;
[
    "ACME_pose_freeLook",
    "CHECKBOX",
    ["Look around during CPR and bagging", "The provider is held at the casualty without being attached, so the head follows the mouse while the hands stay on the chest or the mask. Off: attached as before (the view is locked)."],
    ["ACME: Systems", "General"],
    true,
    1,
    {}
] call CBA_fnc_addSetting;
[
    "ACME_downedNoPush",
    "CHECKBOX",
    ["Downed casualties can't be pushed", "People walk through an unconscious casualty lying on the ground instead of shoving him around. Collision comes back when he wakes up. Each machine handles only the people near a casualty; nothing is sent over the network."],
    ["ACME: Systems", "General"],
    true,
    1,
    {}
] call CBA_fnc_addSetting;
