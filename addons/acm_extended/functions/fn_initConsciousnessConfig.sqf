/*
 * Phase 20 subsystem initialization: Obtundation, impaired-consciousness and recovery/input-lock tunables.
 *
 * This is a behavior-preserving extraction from ACME_fnc_postInit. Keep runtime
 * event/PFH ownership in postInit or the owning subsystem; this helper only establishes
 * startup state and tunables in the same order as before.
 */

// obtunded state, a clouded consciousness. it gives a dim soft-vignette swim, motion blur and head sway.
// every episode ragdolls briefly into prone. lighter obtundation stays prone and can crawl. deeper obtundation
// rolls onto the back and settles into the fixed basicdriveroutdying pose.
ACME_obtunded_fixedAnim = "ACME_ObtundedBack";  // obtunded-on-back pose. it acts the lying-wounded look with the forced-freelook lock set. set it to "ACM_LyingState" to use ACM's pose instead.
// runtime guard. if the custom animation state failed to compile into the game config, a switchmove to it
// does nothing and the casualty stays face-down. fall back to ACM's own pose.
if (!isClass (configFile >> "CfgMovesMaleSdr" >> "States" >> "ACME_ObtundedBack")) then {
    ACME_obtunded_fixedAnim = "ACM_LyingState";
};
ACME_obtunded_useRagdoll = false;  // legacy knob; B49 never ragdolls on obtundation entry.
ACME_obtunded_blur = 1.0;  // legacy alias; active B49 blur stays on ACE severe-pain scale 0..1.
ACME_obtunded_blurFadeIn = 0.18;
ACME_obtunded_blurFadeOut = 0.45;
ACME_obtunded_swayPower = 0.07;  // groggy head-sway amplitude (0 = off)
ACME_obtunded_swayInterval = 2.0;  // seconds between sway re-triggers
ACME_obtunded_muffleLevel = 0.35;  // master volume while obtunded (1 = normal; lower = duller)
ACME_obtunded_muffleFade = 1.5;  // fade time (s) in/out of the muffle
// physiological auto-obtundation band, with enter and exit hysteresis on SpO2 and MAP.
ACME_obtunded_spo2EnterLo = 70;  // SpO2 floor of the band. ACM knocks out for certain here. from 80 down to this it is a per-tick roll, and obtundation covers the whole of it.
ACME_obtunded_spo2EnterHi = 88;  // below this, and at or above the floor, they are obtunded.
ACME_obtunded_spo2Recover = 92;  // climb to here to leave the band
ACME_obtunded_mapEnterLo = 55;  // MAP floor of the band. ACM raises fatal vitals below this, so it is cardiac arrest rather than unconsciousness.
ACME_obtunded_mapEnterHi = 65;  // below this, and at or above the floor, they are obtunded.
ACME_obtunded_mapRecover = 70;  // climb to here to leave the band
// entry is sustained rather than instant, see fn_obtundedAuto (its times and limits are settings, XEH_preInit.sqf).
ACME_obtunded_blinkDuration = 0.6;  // length of one blink, the close and reopen, in seconds. slower reads as heavier-lidded.
ACME_obtunded_blinkIntervalMin = 3.0;  // min seconds between blinks
ACME_obtunded_blinkIntervalMax = 5.5;  // max seconds between blinks
ACME_obtunded_getUpTime = 5.5;  // seconds for the complete Get Up movement while awake-but-obtunded.
ACME_obtunded_sprintFallChance = 0.35;  // one roll per fresh sprint attempt.
ACME_obtunded_sprintFallDuration = 1.25;  // engine-ragdoll/down interval; never sets ACE medical unconsciousness.
ACME_obtunded_sprintFallCooldown = 2.5;
ACME_obtunded_blurWaveMin = 0.12;  // ACE severe-pain DynamicBlur scale is 0..1.
ACME_obtunded_blurWaveMax = 1.00;
ACME_obtunded_blurCycle = 4.5;  // seconds for one full fade-out/fade-in wave.
ACME_obtunded_lucidBlur = 0.08;
ACME_obtunded_vignetteMin = 0.10;
ACME_obtunded_vignetteMax = 0.34;
// getting up out of the lying state. UnconsciousOutProne is the vanilla roll onto the stomach and push up, and
// it is the same animation ACM used, at core/functions/fnc_getUp.sqf:23. the difference is the priority: ACM
// played it at 2, switchMove, which skips the transition and snaps. 1 is playMoveNow, which plays it.
ACME_getUp_anim     = "UnconsciousOutProne";
ACME_getUp_animTime = 1.6;   // how long the roll is held before the backstop checks whether it took.
ACME_obtunded_rollToBackAnim = "AinjPpneMstpSnonWrflDnon_rolltoback";  // prone bridge into the obtunded-back fixed pose
ACME_obtunded_careGraceMax   = 25;  // seconds a being-treated mark lasts if the treatment-end event is missed. it auto-clears so the rolls resume.
