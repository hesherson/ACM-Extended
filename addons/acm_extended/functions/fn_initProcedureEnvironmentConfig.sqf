/*
 * Phase 24 subsystem ownership: Intubation geometry plus procedure darkness, adaptation and cyanosis presentation tunables.
 *
 * Extracted intact from ACME_fnc_postInit and invoked at the original point so startup
 * sequencing and CBA registration order are preserved.
 */

ACME_laryngo_toolScale = 0.44;  // laryngoscope size as a fraction of the head. it was 0.22, a toy next to a face.
// B49 intubation geometry. The supplied 10 mL barrel's distal Luer tip is at ~[0.50,0.370] on its 1024 canvas.
// The pilot-valve target is measured on the currently drawn ETT frame, so syringe magnetism follows the tube.
ACME_laryngo_cuffRunTime = 1.0;
ACME_laryngo_cuffPilotUV = [0.548, 0.455];
ACME_laryngo_syrTipUV = [0.50, 0.370];
ACME_laryngo_cuffStartMl = 8.0;       // B52: air syringe begins pulled back to 8 mL.
ACME_laryngo_cuffMagnet = 0.17;        // B52: stronger pilot-valve magnet.
ACME_laryngo_cuffBoxUV = [0.15, 0.19]; // B52: forgiving acceptance box around the actual pilot valve.
ACME_laryngo_tubeVisualLiftV = 0.010;  // B52: hide advancing frame cutoff behind the tongue.
ACME_ETT_MinSeatFrame = 5;  // seat at least one frame deeper than the old frame-4 threshold for most airways.
// ACME_darkness_boost (setting): multiplies ACE's alpha before the clamp. ACE tops out near 0.86 at a moonlit
                                    // ambient, because the map only needs to be hard to read. a minigame needs to be black, because 10 percent of
                                    // a white body image is still a readable silhouette.
// ACME_darkness_maxAlpha (setting): fully black with no light. it was 0.97, which still let 3 percent of the panel show,
                                    // and 3 percent of a bright white body image is plenty to work by. it should be black.
// ACME_darkness_cabinRelief (setting): a buttoned-up cabin gets a hint of instrument glow. it is not a reading light.
                                    // was 0.88, which combined with maxalpha to leave the cabin far too usable.
// The night vision model (dark adaptation, pupil and recovery times) is gone, see fn_darknessShade; its three
// options and its table of light colours went with it.

ACME_cyanosis_spo2Floor = 90;  // above this saturation ACM's cyanosis row is suppressed. cyanosis needs roughly
                                    // 5 g/dl of deoxygenated hemoglobin to be visible, which is the mid eighties in someone with a normal
                                    // hemoglobin and lower in a casualty who has bled, which is why an exsanguinating patient can be
                                    // profoundly hypoxic and never look blue. set it to 100 to get ACM's original rows back.
// ACME_darkness_beamScale (setting): beam width. it divides by each torch's own ACE_Flashlight_Size, exactly as ACE
                                    // does it, so a maglite throws a wider pool than a weapon light.
