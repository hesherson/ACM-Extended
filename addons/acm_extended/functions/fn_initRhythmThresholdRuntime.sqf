// rhythm threshold guard. do not let a critical hr stay displayed as plain sinus.
ACME_rhythmThresholdsEnabled = true;
ACME_hrHardMax = 260;
ACME_rhythmACMFatalHighHR = 220;  // exact ACM high-hr fatal threshold: strict hr > 220
ACME_rhythmACMFatalLowHR = 40;  // exact ACM low-hr fatal threshold: strict hr < 40
ACME_rhythmNativeShockGraceSec = 10;
ACME_rhythmAutoSVTFromRateEnabled = false;  // hemorrhagic sinus tachycardia should stay sinus tachycardia
ACME_rhythmCustomSVTHR = 190;
ACME_rhythmCustomSVTSustainSec = 8;
ACME_rhythmCriticalSVTHR = 190;
[{call ACME_fnc_rhythmThresholdTick}, 0.5, []] call CBA_fnc_addPerFrameHandler;
