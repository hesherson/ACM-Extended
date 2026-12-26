"""B452, choice 22, second half: start-up values that nothing reads are removed.

The init scripts set about 220 values at start which no script, config or page of the mod read. 173 of them are removed
here: plain numbers, texts and lists whose only trace was the line that set them. Players see nothing of it.
A further 31 had a note that they were kept so that an old mission does not fail. They are removed in a commit of
their own: no mission or other mod on the build machine names one, and a mission that only sets one loses nothing.

Not removed:
* values the scan calls unread although they are in use: the marks that keep an event handler from being added twice,
  and names that scripts build from parts (ACME_hang_handOffset_250, ACME_tbi_osmICPdrop_HTS3);
* ACME_infusion_bagTally (also set elsewhere) and ACME_sed_adequateThresh (kept on purpose, to be looked at).
"""
import re

from test_b451_names_never_set import sources
from test_b451_options_have_readers import expand, readers

REMOVED = """
ACME_acidosis_debugPrecision ACME_aedMonitorQRSBeepEnabled ACME_aedQrsBeepLockEnabled ACME_aedQrsCooldownFactor
ACME_aedQrsCooldownMax ACME_aedQrsCooldownMin ACME_aedQrsNegThreshold ACME_aedQrsPosThreshold
ACME_amio_serumTherapeuticHigh ACME_amio_serumTherapeuticLow ACME_bag_useDistinctType ACME_ca_elementalFrac
ACME_ca_overdoseArrhythmiaFrac ACME_chestAccess_providerAnimSpeed ACME_chestAccess_vestRemoveAnimSpeed
ACME_chestAccess_vestRestoreAnimSpeed ACME_circ_distalDripHazardPerMin ACME_circ_hrStepPerCall
ACME_circ_paCO2ApneaBonusPerSec ACME_circ_paCO2RisePerSec ACME_circ_pushDoseBolusMcg ACME_circ_pushDoseMAPcap
ACME_circ_shockInitialSeverity ACME_CS_minHoles ACME_cs_targetFloor ACME_CS_woundTable ACME_darkness_bleachByColor
ACME_DP_fractureWakeMinMAP ACME_DP_fractureWakeMinSpO2 ACME_ejBodyMarkH ACME_ejBodyMarkW ACME_ejBodyMarkX
ACME_ejBodyMarkY ACME_esmolol_clearanceLmin ACME_esmolol_serumTherapeuticLow ACME_ettWakeGraceSec
ACME_fent_durationSec ACME_fent_peakSec ACME_getUp_priority ACME_hang_bagDir ACME_hang_bagUp ACME_hang_stowWeapon
ACME_hang_tintBlood ACME_hang_tintFluid ACME_hang_tintPlasma ACME_hcTx_caDropPerUnit ACME_hcTx_coldDropPerMin
ACME_hcTx_freeUnits ACME_headElev_faceDownInvert ACME_headElev_providerAnimSpeed ACME_headElev_providerPinTime
ACME_headElev_rollTime ACME_hrDriveStepPerSec ACME_hrSmoothStepPerSec ACME_hrWrapFreshSecs ACME_hypo_bradyRatePerSec
ACME_hypo_debugStages ACME_infusion_hypertonicBagTypes ACME_infusion_maxDeltaSeconds ACME_infusion_maxMedEntries
ACME_infusion_PremixedBags ACME_infusion_therapeuticDoseMg ACME_ioFluidPain ACME_iv_prepBruiseAlphaMax
ACME_iv_prepBruiseMeanFull ACME_iv_prepBruiseMeanOn ACME_iv_prepBruiseSpread ACME_junctionalImageFadeInSec
ACME_ko_wakePainCap ACME_laryngo_frameGamma ACME_laryngo_lightBrightness ACME_laryngo_traySlot
ACME_lido_seizureBenzoBase ACME_megacode_animOutTime ACME_megacode_ropeClass ACME_megacode_sweepSecs
ACME_megacode_waveCols ACME_megacode_waveColSecs ACME_menuRowColorAlternate ACME_minigameDisplays
ACME_monitorHRFallBpmPerSec ACME_monitorHRHardResetGap ACME_monitorHRRiseBpmPerSec ACME_monitorRhythmSwitchMaxWait
ACME_monitorRhythmSwitchSafeAbs ACME_monitorRhythmSwitchSafeSlope ACME_ncd_iatrogenicTension
ACME_ncd_iatrogenicTensionChance ACME_ncd_iatrogenicTensionDelay ACME_net_epsilon ACME_obtunded_blockedActions
ACME_obtunded_blurPulseDepth ACME_obtunded_blurPulseRate ACME_obtunded_dimMax ACME_obtunded_dimMin
ACME_obtunded_fixedSettle ACME_obtunded_proneAnim ACME_obtunded_proneHold ACME_obtunded_proneSettle
ACME_obtunded_ragdollTime ACME_obtunded_rollSettle ACME_obtunded_swellRate ACME_obtunded_wakeSettle
ACME_peaVariationHz ACME_rhythm_acmProxy ACME_rhythm_esmololControlSec ACME_rhythm_hrRatePerSec
ACME_rhythm_lidoFullSec ACME_rhythm_lidoTherapeuticEffect ACME_rhythm_lidoWashoutSec ACME_rhythm_magSuppressSec
ACME_rhythm_perfusingCustom ACME_rhythm_pvtElectricalHR ACME_rhythm_tickDt ACME_rhythm_torsadesEntryLeadIn
ACME_rhythm_vfElectricalHR ACME_rhythmACMHighClearHR ACME_rhythmACMLowClearHR ACME_rhythmCriticalHighHR
ACME_rhythmCriticalLowHR ACME_rhythmCriticalSustainSec ACME_rhythmNativeClearSustainSec ACME_rhythmNativeHighHoldHR
ACME_rhythmNativeHighHRFloorSec ACME_rhythmNativeHoldMinSec ACME_rhythmNativePersistentEnabled
ACME_rhythmNativeVTRecoverHR ACME_rhythmNativeVTRecoverSec ACME_rhythmUseACMFatalEventMirror
ACME_rhythmUseACMNativeFatalThresholds ACME_roc_paralysisThresh ACME_rrDriveStepPerSec ACME_SK_AccessColor
ACME_SK_BodyHeightFrac ACME_SK_SiteHitScale ACME_sync_cardiovertibleRhythms ACME_sync_flagArrowSize
ACME_sync_flagGlyph ACME_tbi_blastChanceMin ACME_tbi_blastTriggerDamage ACME_tbi_bpStepPerSec
ACME_tbi_headTriggerDamage ACME_tbi_hrStepPerCall ACME_tbi_mapTargetHigh ACME_tbi_mapTargetLow
ACME_tbi_norepiDoseHighMcgKgMin ACME_tbi_norepiDoseLowMcgKgMin ACME_tbi_norepiDripGtt ACME_tbi_norepiDripMg
ACME_tbi_norepiDripVolMl ACME_tbi_terminalHR ACME_thora_bloodStainInterval ACME_thora_kellyOpenH
ACME_thora_kellyOpenW ACME_thora_openAngleOffset ACME_thora_openAngleSign ACME_thora_openAspect
ACME_thora_openDrawScale ACME_thora_rotateOpening ACME_thora_useHoleFrames ACME_vent_alarmHighMvAdequacy
ACME_vent_alarmLowMvAdequacy ACME_vent_alertApneaDefault ACME_vent_alertLeakDefault ACME_vent_alertLowTVeDefault
ACME_vent_alertPEEPDefault ACME_vent_brightSteps ACME_vent_nightNvgMult ACME_vent_pSupportDefault
ACME_vent_saiKetamineDose ACME_vesicant_windowSec ACME_vitalSmooth_bpMaxPerSec ACME_YFlushVolume
""".split()

# once kept so that an old mission that names them does not fail; removed in a commit of their own
ONCE_KEPT_FOR_OLD_MISSIONS = """
ACME_edema_spo2Floor ACME_hang_inAnim ACME_hang_inTime ACME_hang_outTime ACME_headElev_autoReleaseOnAnim
ACME_headElev_faceDownTiltDeg ACME_headElev_releaseAnimTime ACME_headElev_releaseTime ACME_headElev_standTime
ACME_headElev_transTime ACME_junctionalPackControl ACME_junctionalPackedOoze ACME_junctionalPackFalloff
ACME_megacode_cableBends ACME_obtunded_blur ACME_obtunded_useRagdoll ACME_rhythm_epiDripChance
ACME_rhythm_epiSVTSplit ACME_rhythm_torsadesTwistDeg ACME_rhythmNativeFallbackSec ACME_seizure_burstMax
ACME_seizure_burstMin ACME_seizure_camShake ACME_seizure_jerkHz ACME_seizure_pauseMax ACME_seizure_pauseMin
ACME_seizure_ragdollChance ACME_seizure_ragdollDur ACME_seizure_yawAmp ACME_seizure_yawChaos
ACME_tbi_hypotensionMAPFloor
""".split()

# in use, although no script names them in a way the scan sees
IN_USE = """
ACME_acmSpawnerPlateCarrierEventInstalled ACME_acmSpawnerPlateCarrierPFH ACME_DP_BleedRecalcEH
ACME_DP_ServerCleanupInstalled ACME_dropCarryLyingEH ACME_emma_contactHooksRegistered ACME_hang_gestureEH
ACME_hang_handOffset_1000 ACME_hang_handOffset_250 ACME_hang_handOffset_500 ACME_infusion_bagTally
ACME_sed_adequateThresh ACME_tbi_osmICPdrop_HTS3 ACME_tbi_osmICPdrop_Mannitol ACME_tbi_osmNaRise_HTS3
ACME_tbi_osmNaRise_Mannitol ACME_tbi_osmRefDose_HTS3 ACME_tbi_osmRefDose_Mannitol
""".split()


def start_values(files):
    texts = {name: expand(name, files) for name in files}
    start = {}
    for name, text in texts.items():
        if re.search(r"fn_init\w*\.sqf$", name):
            for word in re.findall(r"^\s*(ACME_\w+)\s*=(?!=)", text, re.M):
                start[word] = name
    seen = readers({name: text for name, text in texts.items() if not name.endswith("fn_clinicalFields.sqf")}, list(start))
    return start, {name for name in start if not seen.get(name.lower())}


def test_the_lists_do_not_overlap():
    assert len(REMOVED) == len(set(REMOVED)) == 173
    assert len(ONCE_KEPT_FOR_OLD_MISSIONS) == len(set(ONCE_KEPT_FOR_OLD_MISSIONS)) == 31
    assert not set(REMOVED) & set(ONCE_KEPT_FOR_OLD_MISSIONS) and not set(REMOVED) & set(IN_USE)
    assert not set(ONCE_KEPT_FOR_OLD_MISSIONS) & set(IN_USE)


def test_nothing_names_a_removed_value():
    files = sources()
    gone = {name.lower() for name in REMOVED + ONCE_KEPT_FOR_OLD_MISSIONS}
    hits = set()
    for name, text in files.items():
        if name.endswith("fn_clinicalFields.sqf"):  # a list of names saved with a casualty; it sets and reads no value
            continue
        for word in re.findall(r"\b(?:ACME?|acme)_\w+", text, re.I):
            if word.lower() in gone:
                hits.add((name, word))
    assert not hits, sorted(hits)[:20]


def test_what_is_in_use_is_still_set():
    start, _ = start_values(sources())
    missing = [name for name in IN_USE if name not in start]
    assert not missing, missing


def test_no_other_start_value_is_read_by_nothing():
    """A new value that an init script sets and nothing reads does nothing. Read it, or do not set it.
    (A mark that keeps a handler from being added twice is in use: add it to IN_USE.)"""
    _, unread = start_values(sources())
    new = sorted(unread - set(IN_USE))
    assert not new, new
