// custom cardiac rhythms.
// the three ACM waveform generators are overridden at compile time through CfgFunctions, because ACM compiles
// its functions final and a runtime reassignment is ignored silently. the ekg override delegates codes of 100
// and above to ACME_fnc_genRhythmEKG. the pleth and capno overrides render a custom code as sinus. there is
// nothing to install here at runtime.

// sustain the active custom rhythms. this holds the display rhythm and drives hr to the target.
[{call ACME_fnc_rhythmTick}, 0.5, []] call CBA_fnc_addPerFrameHandler;
// physical awake-but-lying state change. it runs where the patient is local.
["ACME_obtundedApply", {_this call ACME_fnc_obtundedApply}] call CBA_fnc_addEventHandler;

// Reset the new life only. The dead unit remains available for examination.
// the mission-level handler is "EntityRespawned", with params [newentity, oldentity]. the "Respawn" enum exists
// only as a unit event handler. EntityRespawned fires for every entity, so we guard to humans only.
addMissionEventHandler ["EntityRespawned", {
    params ["_newUnit", "_oldUnit"];
    if !(_newUnit isKindOf "CAManBase") exitWith {};

    // MP copies object variables, including the previous reset flag and epoch.
    // Strip inherited clinical values on the new owner, once at the event.
    // The delayed clinical retry must never clear a wound from the new life.
    if (local _newUnit && {alive _newUnit} && {!isNull _oldUnit} && {!alive _oldUnit} && {_newUnit != _oldUnit}) then {
        private _parts = ["leftarm", "rightarm", "leftleg", "rightleg"];
        private _clearCopied = {
            if (!isNil {_newUnit getVariable _x} && {!isNil {_oldUnit getVariable _x}}
                && {(_newUnit getVariable _x) isEqualTo (_oldUnit getVariable _x)}) then {
                _newUnit setVariable [_x, nil, true];
            };
        };
        // Native ACM and ACE run their own respawn initializers. Use the
        // Extended reset registry without replaying physical teardown, which
        // would remove equipment or cancel handlers belonging to the corpse.
        // Junctionals below need an additional same-source check.
        private _clinical = (call ACME_fnc_clinicalFields) select {
            _x params ["_name", "", "_reset"];
            _reset && {(_name find "ACME_") == 0} && {(_name find "ACME_Junc_") != 0}
                && {!(_name in ["ACME_XStat_needsSurgery", "ACME_XStat_impaired"])}
                && {!isNil {_newUnit getVariable _name}}
        };
        _clearCopied forEach (_clinical apply {_x select 0});

        // Transient procedure state, physical links and old treatment marks
        // are not all part of the saved clinical snapshot. Forget references
        // here, never move, delete, or refund devices from the previous life.
        _clearCopied forEach [
            "ACME_IV_Marks", "ACME_EJTransfusionSite", "ACME_IV_MarkVer", "ACME_IV_SupplyBindings",
            "ACME_eq_accu", "ACME_eq_pro", "ACME_eq_ls", "ACME_eq_vent", "ACME_faceLinks",
            "ACME_vent_custodyId", "ACME_vent_supplier", "ACME_vent_supplierUID", "ACME_vent_recovering",
            "ACME_vent_breathTimes", "ACME_vent_manualBreathTimes", "ACME_nrb_handBottle",
            "ACME_nrb_session", "ACME_nrb_sfxSource", "ACME_nrb_sfxWanted", "ACME_hpmk_provider",
            "ACME_emma_bvmAttached", "ACME_emma_igelAttached", "ACME_emma_igelAttachedTime",
            "ACME_emma_igelAttachedByName", "ACME_emma_igelAttachedByUID", "ACME_opaEjected",
            "ACME_airwayWork", "ACME_mouthOpen", "ACME_bvm_breathTimes", "ACME_bvmFaceSeal",
            "ACME_bvm_lastBreathServer", "ACME_o2Drain_mainstem", "ACME_coldBlood", "ACME_warmedBlood",
            "ACME_peaElectricalState", "ACME_peaElectricalHR", "ACME_peaElectricalStart",
            "ACME_coag_clotStrength", "ACME_coag_extraMult", "ACME_coag_dilutionSeverity",
            "ACME_shockCommitted", "ACME_shock_forced", "ACME_shock_ownsCirc", "ACME_plasmaLyteAcidCredit",
            "ACME_ioPainFlowing", "ACME_ioPainStates", "ACME_ioSyncopeToken", "ACME_hemo_clotMAP",
            "ACME_headElevated", "ACME_confused", "ACME_confused_manual", "ACME_debugSeizureUntil",
            "ACME_sarinSeizureCause", "ACME_edema_debugForce", "ACME_thora_bloodDecals",
            "ACME_ncd_tensionEpoch", "ACME_Thora_ChestAccessActive", "ACME_chestSealActivityLogTimes",
            "ACME_ko_since", "ACME_ko_holdUntil", "ACME_tbi_mapLift", "ACME_tbi_ownerState",
            "ACME_beingTreated_until", "ACME_patientAnimLock", "ACME_nativeTreatmentRate",
            "ACME_suctionManualSession", "ACME_suction_pinned", "ACME_suction_pinPos",
            "ACME_hang_Medic", "ACME_hang_Stand", "ACME_hang_StandParts", "ACME_hang_LeaseUntil",
            "ACME_hang_Active", "ACME_hang_Claimed", "ACME_hang_flowMult", "ACME_YPins",
            "ACME_hpmk_stowed", "ACME_hpmk_returnPending", "acme_sked_litter", "acme_sked_diedSecured",
            "acme_sked_freeAnchor", "acme_sked_freeHold", "acme_sked_freeOn", "acme_sked_loading", "acme_sked_deferredFall",
            "acme_sked_guard", "acme_sked_placing", "acme_sked_stowed", "acme_sked_stowedOpen",
            "acme_sked_gear", "acme_sked_gearOxygen", "acme_sked_gearReturning",
            // his plate carrier beside the old body: copied, nobody could take one off the new one, and a kit kept over his
            // death (ACE's Save Gear) was not put back
            "ACME_carrierCargo", "ACME_carrierRecordOf",
            // a restore of his kit that was still under way: copied, no kit of the new life was ever saved whole
            "ACME_persistenceRestorePending", "ACME_equipmentRestoreJournal", "ACME_bloodRestoreOutbox", "ACME_bloodRestoreUnresolved",
            // what he had in his hands when he died: copied, his new hands never counted as free (acme_sked_fnc_handsFree)
            "acme_sked_bearing", "acme_cartInHand", "acme_frontObject", "acme_frontAction", "acme_frontPlaceSent",
            "acme_slingWorkLitter", "acme_sked_leading", "acme_sked_approaching", "acme_litterAhead",
            // the casualty his LifePak was on when he died: copied, no LifePak could be put on anybody else
            "ACM_circulation_AED_Target_Patient", "ACM_circulation_AED_Medic_InUse", "ACME_aed_medic", "ACME_aed_operator"
        ];
        // ACE's drag and carry were off for the old life (strapped in, acme_sked_fnc_srvDragOff), not for this one
        if (!isNil {_newUnit getVariable "acme_sked_prevDrag"}) then {[_newUnit] call acme_sked_fnc_srvDragOn;};
        _clearCopied forEach ((allVariables _newUnit) select {
            private _name = toLowerANSI _x;
            (["acme_ivcompromised_", "acme_ivinfiltrationvisual_", "acme_headelev_",
              "acme_chestaccess_", "acme_seizure_motion", "acme_confused_", "acme_blast_",
              "acme_obtunded_", "acme_aajt_", "acme_cs_", "acme_bs_", "acme_dp_",
              "acme_drag_", "acme_carry_", "acme_pace_", "acme_sked_bearer",
              "acme_manualplatecarrier"] findIf {(_name find _x) == 0}) >= 0
        });

        {
            private _part = _x;
            private _key = "ACME_Junc_" + _part;
            // A scenario may already have inflicted a different wound here.
            private _source = "ACME_Junc_SourceWound_" + _part;
            if ((_newUnit getVariable [_key, ""]) == (_oldUnit getVariable [_key, ""])
                && {(_newUnit getVariable [_source, -1]) == (_oldUnit getVariable [_source, -1])}) then {
                _clearCopied forEach (["", "SourceWound_", "At_", "Packing_", "PackedAt_", "PackStamp_", "XStatAt_", "XStatRebled_"] apply {
                    "ACME_Junc_" + _x + _part
                });
            };
        } forEach _parts;
        private _active = _parts findIf {
            private _key = "ACME_Junc_" + _x;
            !isNil {_newUnit getVariable _key} && {(_newUnit getVariable _key) != ""}
        };
        if (_active < 0) then {
            _clearCopied forEach ["ACME_XStat_needsSurgery", "ACME_XStat_impaired", "ACME_Junc_AAJTApplying", "ACME_JuncLeakSfxSrc", "ACME_JuncLeakNext"];
            // Drop local references only. Any inherited handles belong to the old body.
            {_newUnit setVariable [_x, nil]} forEach ["ACME_juncWorker", "ACME_juncPFH", "ACME_JuncBleedActive", "ACME_junctionalBleedLPS"];
        };
    };

    // The old body remains a corpse snapshot. Stop any residual local workers without deleting its injuries,
    // airway devices, vascular access, chest interventions, AAJT-S, dressings or other treatment evidence.
    if (!isNull _oldUnit && {local _oldUnit}) then {[_oldUnit] call ACME_fnc_deathFreeze;};

    // Initialize through the current owner once. The retry carries the original
    // issue time and completion/clinical-epoch fence, so damage or medication
    // acquired between this event and the retry can never be full-healed again.
    private _issuedAt = serverTime;
    [_newUnit, _issuedAt] call ACME_fnc_respawnClinicalReset;
    [{
        params ["_u", "_issuedAt"];
        [_u, _issuedAt] call ACME_fnc_respawnClinicalReset;
    }, [_newUnit, _issuedAt], 2.0] call CBA_fnc_waitAndExecute;

    if (!isNil "ACME_hpmk_activePatients") then {ACME_hpmk_activePatients = ACME_hpmk_activePatients - [_oldUnit];};
}];


// clear the native rhythm persistence after a confirmed ROSC. vt, vf and PVT must not self-clear from an hr
// wobble, but ACM's successful resuscitation pathway must be able to restore an organized rhythm.
["ace_medical_CPRSucceeded", {
    params ["_patient"];
    if (isNull _patient) exitWith {};
    [_patient, CBA_missionTime + (missionNamespace getVariable ["ACME_rhythmNativeShockGraceSec", 10]), true, false] call ACME_fnc_rhythmNativeShockGraceCommit;
    [_patient, "", -1, true, false] call ACME_fnc_rhythmNativeHoldCommit;
    [_patient, 0, false, false, false] call ACME_fnc_rhythmNativeHighHRFloorCommit;
    if (local _patient) then {
        _patient setVariable ["ACME_peaElectricalHR", nil, true];
        _patient setVariable ["ACME_peaElectricalState", nil, true];
    };
}] call CBA_fnc_addEventHandler;
