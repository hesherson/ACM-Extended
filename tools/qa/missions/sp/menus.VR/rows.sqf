// The table of windows. Each row says how a player opens the window, what he can press, and what must be gone after it.
// Fields:
//   name, class   the row's name and the dialog class ("" = no dialog: a held action or an overlay)
//   who           "pat" = needs a casualty, "obj" = needs a device, "self" = the player alone, "zeus" = opened for a Zeus
//   state         how the casualty starts: "down", "awake" or "up"
//   items         what the player carries for it
//   prep          code run once per casualty; gives "" or the reason why it can not be prepared
//   open          code that opens it; gives "" or the reason why not
//   shown         only for rows without a dialog: true while it is on
//   press         list of [name, code]; the code gets [display, casualty]
//   esc           what the Escape key runs. Without it the game itself closes the dialog
//   close         the window's own close button when it can not be read from the config
//   max           seconds to wait for the window
//   gone          list of [name, code]: true when nothing is left behind
//   dead          "stay" = the source says working on a dead casualty goes on; "any" = the source says nothing
//   single        true = no double click. Only the rows of the medical menu can be clicked twice before the window
//                 comes; every other way in lies under the window, or is not a click
//   known         list of [case, text]: the source shows that the window stays open in this case ("gone", "far", "out")
//   note          goes into the log: what the test had to do in another way than a player
MNU_rows = createHashMap;
MNU_row = {
    params ["_name", "_class", "_who", "_open", ["_more", []]];
    private _r = createHashMapFromArray [
        ["name", _name], ["class", _class], ["who", _who], ["open", _open], ["state", "down"], ["items", []],
        ["prep", {""}], ["press", []], ["esc", {}], ["close", {}], ["max", 6], ["gone", []], ["dead", "any"], ["note", ""],
        ["single", !("MNU_treat" in str _open)], ["known", []]
    ];
    {_r set [_x select 0, _x select 1]} forEach _more;
    MNU_rows set [_name, _r];
};
MNU_uiNull = {isNull (uiNamespace getVariable [_this, displayNull])};
MNU_contOff = {!(missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]) && {(player getVariable ["ACM_core_ContinuousAction_Session", []]) isEqualTo []}};

// ---------- the medical menu itself ----------
["Medical menu", "ACE_Medical_Menu", "pat", {params ["_pat"]; [{[_this] call ace_medical_gui_fnc_openMenu}, _pat] call MNU_un; ""}, [
    ["press", (["triage", "examine", "bandage", "medication", "airway", "advanced", "drag"] apply {
        [_x, compile format ["ace_medical_gui_selectedCategory = '%1'; for '_i' from 0 to 5 do {ace_medical_gui_selectedBodyPart = _i; sleep 0.12};", _x]]
    })],
    // (the key that opens this menu also closes it, so there is no double click here)
    ["dead", "stay"]
]] call MNU_row;

// ---------- chest ----------
["Chest seal", "ACME_ChestSeal_Dialog", "pat", {params ["_pat"]; [_pat, "body", "ACME_ApplyChestSeal"] call MNU_treat}, [
    ["items", [["ACME_ChestSeal", 6], ["ACME_NARSPEAR", 3], ["ACME_NCDKit", 2]]], ["max", 32],
    ["press", [
        ["pick up seal", {[] call ACME_fnc_chestSealToggleHeld}], ["put seal back", {[] call ACME_fnc_chestSealToggleHeld}],
        ["pick up needle", {[] call ACME_fnc_chestSealToggleSpear}], ["turn casualty with a needle in hand", {[] call ACME_fnc_chestSealFlip}],
        ["turn back", {sleep 1.5; isNil {[] call ACME_fnc_chestSealFlip}}]
    ]],
    ["esc", {[86400] call ACME_fnc_minigameClose}],
    ["gone", [["window variable", {"ACME_CS_DLG" call MNU_uiNull}], ["minigame flag", {!(missionNamespace getVariable ["ACME_minigame_open", false]) && {!(uiNamespace getVariable ["ACME_minigame_open", false])}}]]],
    ["dead", "stay"]
]] call MNU_row;
["Thoracostomy", "ACME_Thoracostomy_Dialog", "pat", {params ["_pat"]; [_pat, "body", "ACME_PerformThoracostomy"] call MNU_treat}, [
    ["items", [["ACME_ThoracostomyKit", 3], ["ACME_ChestTubeKit", 2], ["ACME_ChestSeal", 3]]], ["max", 24],
    ["press", [
        ["every tool", {
            params ["_d"];
            private _tools = ((allControls _d) apply {_x getVariable ["thoraTool", ""]}) select {_x != ""};
            {
                // The tray's own button code.
                isNil {if (_x in ["tube", "seal"]) then {[_x, true] call ACME_fnc_thoraSelectTool} else {[_x] call ACME_fnc_thoraSelectTool}};
                sleep 0.15;
            } forEach _tools;
            (format ["thoracostomy tools pressed: %1", _tools]) call MNU_info;
        }],
        ["turn casualty", {isNil {[] call ACME_fnc_thoraFlip}}], ["turn back", {sleep 1.5; isNil {[] call ACME_fnc_thoraFlip}}]
    ]],
    ["esc", {[86600] call ACME_fnc_minigameClose}],
    ["gone", [["window variable", {"ACME_Thora_DLG" call MNU_uiNull}]]],
    ["dead", "stay"]
]] call MNU_row;

// ---------- IV ----------
["IV placement", "ACME_IVMinigame_Dialog", "pat", {params ["_pat"]; [_pat, "leftarm", "ACME_IVMinigameStart"] call MNU_treat}, [
    ["items", [["ACME_IV_14g", 3], ["ACME_IV_16g", 3], ["ACME_IV_18g", 3], ["ACME_SalineFlush_10", 3]]], ["max", 10],
    ["press", [
        ["tourniquet", {[] call ACME_fnc_ivMinigameGrabBand}], ["pad", {[] call ACME_fnc_ivMinigameGrabPad}],
        ["needle 14", {[14] call ACME_fnc_ivMinigameGrabNeedle}], ["needle 20 that is not carried", {[20] call ACME_fnc_ivMinigameGrabNeedle}],
        ["line without a needle", {isNil {[] call ACME_fnc_ivMinigameGrabLine}}], ["other side", {isNil {[] call ACME_fnc_ivMinigameFlip}}], ["back", {sleep 0.6; isNil {[] call ACME_fnc_ivMinigameFlip}}]
    ]],
    ["esc", {[86500] call ACME_fnc_minigameClose}],
    ["close", {[] call ACME_fnc_ivMinigameDone}],
    ["gone", [["window variable", {"ACME_IV_DLG" call MNU_uiNull}]]],
    ["dead", "stay"]
]] call MNU_row;
["IV placement in the neck", "ACME_IVMinigame_Dialog", "pat", {params ["_pat"]; [_pat, "head", "ACME_EstablishEJ"] call MNU_treat}, [
    ["items", [["ACME_IV_14g", 3], ["ACME_IV_16g", 3]]], ["max", 10],
    ["esc", {[86500] call ACME_fnc_minigameClose}], ["close", {[] call ACME_fnc_ivMinigameDone}],
    ["gone", [["window variable", {"ACME_IV_DLG" call MNU_uiNull}]]], ["dead", "stay"]
]] call MNU_row;

// ---------- airway ----------
MNU_grabs = {(_this apply {[_x, compile format ["['%1'] call ACME_fnc_laryngoGrab", _x]]}) + (_this apply {["again " + _x, compile format ["['%1'] call ACME_fnc_laryngoGrab", _x]]})};
["Laryngoscopy", "ACME_Laryngoscopy_Dialog", "pat", {params ["_pat"]; [_pat, "head", "ACME_IntubateStart"] call MNU_treat}, [
    ["items", [["ACME_Laryngoscope", 1], ["ACME_ETTube", 3], ["ACME_SuctionBag", 2], ["ACME_Syringe_10", 2]]],
    ["press", ["scope", "tube", "syringe", "collar", "suction"] call MNU_grabs],
    ["gone", [["window variable", {"ACME_laryngo_dlg" call MNU_uiNull}]]]
]] call MNU_row;
["Suction", "ACME_Laryngoscopy_Dialog", "pat", {params ["_pat"]; [_pat, "head", "UseSuctionBag"] call MNU_treat}, [
    ["items", [["ACME_SuctionBag", 2], ["ACME_ACCUVAC", 1]]],
    ["press", ["suction", "scope"] call MNU_grabs],
    ["gone", [["window variable", {"ACME_laryngo_dlg" call MNU_uiNull}], ["suction flag", {!(uiNamespace getVariable ["ACME_suction_standalone", false])}]]]
]] call MNU_row;
["Surgical airway", "ACM_airway_SurgicalAirway_Dialog", "pat", {params ["_pat"]; [_pat, "head", "EstablishSurgicalAirway"] call MNU_treat}, [
    ["items", [["ACME_CricKit", 4]]],
    ["gone", [["in-progress flag on the casualty", {!(_this getVariable ["ACM_airway_SurgicalAirway_InProgress", false])}], ["held action", {call MNU_contOff}]]]
]] call MNU_row;

// ---------- ventilator ----------
MNU_ventPress = [
    ["power on", {isNil {["power"] call ACME_fnc_ventFlip}; sleep 0.5}],
    ["turn it over", {isNil {["toggle"] call ACME_fnc_ventFlip}; sleep 0.6}], ["battery", {isNil {["swap"] call ACME_fnc_ventFlip}; sleep 0.5}],
    ["power", {isNil {["power"] call ACME_fnc_ventFlip}; sleep 0.5}], ["turn it back", {isNil {["toggle"] call ACME_fnc_ventFlip}; sleep 1}],
    ["menu key", {[3] call ACME_fnc_ventPanelStripClick}],
    ["every row", {for "_i" from -1 to 8 do {isNil {[_i] call ACME_fnc_ventPanelListClick}; sleep 0.08}}],
    ["next", {["next"] call ACME_fnc_ventPanelNavClick}], ["confirm", {["confirm"] call ACME_fnc_ventPanelNavClick}],
    ["graph key", {[1] call ACME_fnc_ventPanelStripClick}], ["manual breath", {[2] call ACME_fnc_ventPanelStripClick}],
    ["alarm window", {[0] call ACME_fnc_ventPanelStripClick}], ["rate field", {["bpm"] call ACME_fnc_ventPanelFieldClick}],
    ["knob up and down", {{isNil {[_x] call ACME_fnc_ventPanelKnob}; sleep 0.09} forEach [1, 1, 1, 1, 1, 1, -1, -1, -1, -1, -1, -1, -1, -1]}],
    ["volume field", {["vt"] call ACME_fnc_ventPanelFieldClick}], ["wrong field name", {["none"] call ACME_fnc_ventPanelFieldClick}]
];
["Ventilator, on its own", "ACME_Ventilator_Dialog", "self", {[{[] call ACME_fnc_ventPanelOpen}] call MNU_un; ""}, [
    ["items", [["ACME_Ventilator", 1], ["ACME_VentBattery", 2]]], ["press", MNU_ventPress],
    ["gone", [["window variable", {"ACME_vent_dlg" call MNU_uiNull}], ["opening flag", {!(uiNamespace getVariable ["ACME_vent_openPending", false])}]]]
]] call MNU_row;
["Ventilator, on a casualty", "ACME_Ventilator_Dialog", "pat", {params ["_pat"]; [_pat, "head", "ACME_VentOpenPatient"] call MNU_treat}, [
    ["items", [["ACME_Ventilator", 3], ["ACME_VentBattery", 2], ["ACME_IGel", 6], ["ACME_OxygenTank_425", 2]]], ["press", MNU_ventPress],
    ["prep", {
        params ["_pat"];
        private _why = "";
        if (_pat getVariable ["ACME_vent_onPatient", false]) exitWith {""};
        if ((_pat getVariable ["ACM_airway_AirwayItem_Oral", ""]) != "SGA") then {_why = [_pat, "head", "InsertIGel"] call MNU_treatDone};
        if (_why == "") then {_why = [_pat, "head", "ACME_ConnectETVent", 10] call MNU_treatDone};
        if (_why == "" && {!([{MNU_cur getVariable ["ACME_vent_onPatient", false]}, 8] call MNU_wait)}) then {_why = "the ventilator did not connect"};
        _why
    }],
    ["gone", [["window variable", {"ACME_vent_dlg" call MNU_uiNull}], ["opening flag", {!(uiNamespace getVariable ["ACME_vent_openPending", false])}]]]
]] call MNU_row;

// ---------- Narc Box, lines and bags ----------
MNU_skPress = [
    ["size list", {params ["_d"]; private _l = _d displayCtrl 84130; if (!isNull _l) then {for "_i" from 0 to ((lbSize _l min 5) - 1) do {_l lbSetCurSel _i; sleep 0.1}}}],
    ["push with nothing drawn", {[1] call ACM_circulation_fnc_Syringe_Draw_Button}],
    ["draw", {[0] call ACM_circulation_fnc_Syringe_Draw_Button}],
    ["page right", {isNil {["right"] call ACME_fnc_skPageNavigate}; sleep 0.6}],
    ["body page button", {isNil {call ACME_fnc_skBodyActionClick}; sleep 0.3}],
    ["carousel", {{isNil {[_x] call ACME_fnc_skCarouselMove}; sleep 0.2} forEach [1, 1, -1, -1, -1]; isNil {[0] call ACME_fnc_skCarouselPick}}],
    ["page left", {isNil {["left"] call ACME_fnc_skPageNavigate}; sleep 0.6}],
    ["other inventory", {call ACM_circulation_fnc_Syringe_SwitchTargetInventory}]
];
MNU_skGone = [["launch note", {(uiNamespace getVariable ["ACME_SK_DrawLaunch", []]) isEqualTo []}]];
MNU_skItems = [["ACME_Syringe_10", 3], ["ACME_Syringe_5", 2], ["ACME_Syringe_3", 2], ["ACME_Syringe_1", 2], ["ACME_Vial_Epinephrine", 3], ["ACME_Vial_Ketamine", 2], ["ACME_Vial_Fentanyl", 2], ["ACME_SalineFlush_10", 3]];
["Narc Box, on its own", "ACM_circulation_SyringeDraw_Dialog", "self", {[{ACME_infusion_pendingContext = nil; [10] call ACME_fnc_skOpenDraw}] call MNU_un; ""}, [
    ["items", MNU_skItems], ["press", MNU_skPress], ["gone", MNU_skGone]
]] call MNU_row;
["Narc Box, on a casualty", "ACM_circulation_SyringeDraw_Dialog", "pat", {params ["_pat"]; [_pat, "leftarm", "UseSyringe_10"] call MNU_treat}, [
    ["items", MNU_skItems], ["press", MNU_skPress], ["gone", MNU_skGone], ["dead", "stay"]
]] call MNU_row;
MNU_ivPrep = {
    params ["_pat"];
    if ([_pat, "leftarm", 0, -1] call ACM_circulation_fnc_hasIV) exitWith {""};
    [{_this call ACM_circulation_fnc_setIV}, [player, _pat, "leftarm", 1, true, true, 0]] call MNU_un;
    if ([{[MNU_cur, "leftarm", 0, -1] call ACM_circulation_fnc_hasIV}, 5] call MNU_wait) then {""} else {"no IV line on the casualty"}
};
["Transfusion menu", "ACM_circulation_TransfusionMenu_Dialog", "pat", {params ["_pat"]; [_pat, "leftarm", "OpenTransfusionMenu"] call MNU_treat}, [
    ["items", [["ACME_BloodBag_O_500", 2], ["ACE_salineIV_500", 3], ["ACME_EsmololIV_250", 2], ["ACME_BloodCooler_CSWB4U", 1], ["ACME_FieldBloodTransfusionKit_500", 1]]],
    ["prep", MNU_ivPrep],
    ["press", (([2, 3, 4, 16, 17, 18, 30, 31, 32, 44, 45] apply {
        ["key " + str _x, compile format ["params ['_d']; ['onKeyDown', [_d, %1, false, false, false]] call ACM_circulation_fnc_TransfusionMenu_onKeyDown", _x]]
    }) + [
        ["clamp button without a drug bag", {call ACME_fnc_openRollerClamp}], ["hang with nothing chosen", {call ACME_fnc_hangBagFromMenu}],
        ["give a set that is not there", {[] call ACME_fnc_givePreparedBag}]
    ])],
    ["dead", "stay"]
]] call MNU_row;
["Roller clamp", "ACME_RollerClamp_Dialog", "pat", {params ["_pat"]; [{uiNamespace setVariable ["ACME_RollerClamp_Return", [player, _this, "leftarm"]]; createDialog "ACME_RollerClamp_Dialog"}, _pat] call MNU_un; ""}, [
    ["prep", MNU_ivPrep],
    ["note", "a player needs a running drug bag for this window; the test opens it without one, so only the window and its keys are tested"]
]] call MNU_row;
["Syringe bench", "ACME_SyringeKit_Dialog", "self", {[{[] call ACME_fnc_syringeKitOpen}] call MNU_un; ""}, [
    ["items", MNU_skItems], ["note", "no menu entry opens this window any more; opened by its own function"]
]] call MNU_row;

// ---------- monitors ----------
["AED monitor", "ACM_circulation_Lifepak_Monitor_Dialog", "pat", {params ["_pat"]; [_pat, "body", "AED_ViewMonitor"] call MNU_treat}, [
    ["items", [["ACME_AED", 1]]],
    ["prep", {
        params ["_pat"];
        if ([_pat, "body"] call ACM_circulation_fnc_hasAED) exitWith {""};
        private _why = [_pat, "body", "AED_ApplyPads", 20] call MNU_treatDone;
        if (_why == "" && {!([{[MNU_cur, "body", 1] call ACM_circulation_fnc_hasAED}, 25] call MNU_wait)}) then {_why = "the pads are not on"};
        _why
    }],
    ["press", [["sync", {call ACME_fnc_syncToggle}], ["sync off", {call ACME_fnc_syncToggle}]]]
]] call MNU_row;
["Blood pressure cuff", "ACM_circulation_MeasureBP_Dialog", "pat", {params ["_pat"]; [_pat, "leftarm", "MeasureBloodPressure"] call MNU_treat}, [
    ["items", [["ACME_PressureCuff", 6], ["ACME_Stethoscope", 1]]],
    ["prep", {params ["_pat"]; if ([_pat, "leftarm"] call ACM_circulation_fnc_hasPressureCuff) then {""} else {[_pat, "leftarm", "PressureCuff_Attach"] call MNU_treatDone}}],
    ["gone", [["held action", {call MNU_contOff}]]]
]] call MNU_row;
["Stethoscope", "ACM_breathing_Stethoscope_Dialog", "pat", {params ["_pat"]; [_pat, "body", "UseStethoscope"] call MNU_treat}, [
    ["items", [["ACME_Stethoscope", 1]]],
    ["press", [["turn casualty", {isNil {[] call ACME_fnc_stethoscopeFlip}}], ["turn back", {sleep 1.5; isNil {[] call ACME_fnc_stethoscopeFlip}}]]],
    ["gone", [["held action", {call MNU_contOff}], ["hearing", {(missionNamespace getVariable ["ace_hearing_volumeAttenuation", 1]) > 0.9}]]]
]] call MNU_row;
["TCCC card", "DD1380_Card1_dlg", "pat", {params ["_pat"]; [_pat, "body", "LNX_DD1380_TCCC_Open"] call MNU_treat}, [
    ["press", [
        ["turn the card over and back", {
            params ["_d"];
            // The back of the card is a second window; turning it back opens the first one again.
            isNil {[(allControls _d) select 0] call DD1380_card_fnc_flipPage};
            sleep 0.8;
            private _b = findDisplay getNumber (configFile >> "DD1380_Card2_dlg" >> "idd");
            ["TCCC card: the back opens", !isNull _b, "DD1380_Card2_dlg"] call MNU_check;
            if (!isNull _b) then {isNil {[(allControls _b) select 0] call DD1380_card_fnc_flipPage}};
            sleep 0.8;
        }]
    ]], ["dead", "stay"]
]] call MNU_row;
["Tempus Pro in hand", "ACME_Tempus_dlg", "self", {[{[player] call ACME_fnc_tempusUse}] call MNU_un; ""}, [
    ["items", [["ACME_TempusPro_Item", 1]]],
    ["gone", [["window variable", {"ACME_Tempus_dlg" call MNU_uiNull}], ["shown device", {(nearestObjects [player, ["ACME_TempusPro"], 3]) isEqualTo []}]]]
]] call MNU_row;
["Tempus LS in hand", "ACME_TempusLS_dlg", "self", {[{[player] call ACME_fnc_tempusLsUse}] call MNU_un; ""}, [
    ["items", [["ACME_TempusLS_Item", 1]]],
    ["gone", [["window variable", {"ACME_TempusLS_dlg" call MNU_uiNull}], ["shown device", {(nearestObjects [player, ["ACME_TempusLS"], 3]) isEqualTo []}]]]
]] call MNU_row;

// ---------- blood coolers and fridge ----------
["Cooler that is carried", "ACME_CoolerManager_Dialog", "self", {[{call ACME_fnc_coolerOpenCarried}] call MNU_un; ""}, [
    ["items", [["ACME_BloodCooler_CSWB4U", 1], ["ACME_BloodBag_O_500", 2]]],
    ["prep", {if ([{count ([player] call ACME_fnc_coolerRows) > 0}, 25] call MNU_wait) then {""} else {"no cooler in the ledger after 25 s"}}]
]] call MNU_row;
["Cooler box on the ground", "ACME_CoolerManager_Dialog", "obj", {params ["_box"]; [{[_this] call ACME_fnc_equipmentCoolerOpen}, _box] call MNU_un; ""}, [
    ["items", [["ACME_BloodBag_O_500", 2]]],
    ["make", {createVehicle ["ACME_BloodCoolerBox_CSWB4U", _this, [], 0, "CAN_COLLIDE"]}]
]] call MNU_row;
["Blood fridge", "ACME_BloodFridgeContents_Dialog", "obj", {params ["_fridge"]; [{[_this] call ACME_fnc_bloodFridgeContents}, _fridge] call MNU_un; ""}, [
    ["make", {[_this, 0, [["ACME_BloodBag_O_500", 6], ["ACME_BloodBag_ON_500", 2]], true, -1] call ACME_fnc_bloodFridgeSpawn}]
]] call MNU_row;

// ---------- trainer ----------
["Megacode panel", "ACME_Megacode_Panel", "obj", {params ["_doll"]; [{[_this, player] call ACME_fnc_megacodeOpenPanel}, _doll] call MNU_un; ""}, [
    ["make", {[_this, 0] call ACME_fnc_megacodeSpawn}],
    ["known", [["far", "the panel has no distance rule: an instructor walks about while the others work"]]],
    ["press", (["rhythm", "airway", "wounds", "neuro", "scenario", "log", "vitals"] apply {[_x + " page", compile format ["[87300, '%1'] call ACME_fnc_megacodeMenu", _x]]})
        + (["HR", "SBP", "DBP", "SpO2", "RR", "EtCO2", "Temp"] apply {["lowest and highest " + _x, compile format ["isNil {['%1', 0] call ACME_fnc_megacodeSetVital}; sleep 0.1; isNil {['%1', 999] call ACME_fnc_megacodeSetVital}", _x]]})
        + [["reset", {call ACME_fnc_megacodeReset}]]],
    ["gone", [["window variable", {"ACME_Megacode_DLG" call MNU_uiNull}], ["tick", {(uiNamespace getVariable ["ACME_MC_tickPFH", -1]) == -1}]]]
]] call MNU_row;
["Megacode cable tuner", "ACME_MC_CableTuner", "obj", {params ["_doll"]; [{[_this] call ACME_fnc_megacodeCableTunerOpen}, _doll getVariable ["ACME_MC_laptop", objNull]] call MNU_un; ""}, [
    ["make", {[_this, 0] call ACME_fnc_megacodeSpawn}], ["debug", true], ["close", {closeDialog 0}]
]] call MNU_row;

// ---------- tuners, only with the debug setting on ----------
["Head tilt tuner", "ACME_HeadElev_Tuner", "pat", {params ["_pat"]; [_pat, "head", "ACME_TuneHeadTilt"] call MNU_treat}, [
    ["debug", true],
    ["prep", {
        params ["_pat"];
        // (something to lean on: held up by hand, his head goes down again when the test ends all held actions)
        _pat addBackpackGlobal "B_AssaultPack_khk";
        private _why = [_pat, "head", "ACME_ElevateHead", 10] call MNU_treatDone;
        if (_why == "" && {!([{MNU_cur getVariable ["ACME_headElevated", false]}, 10] call MNU_wait)}) then {_why = "the head is not raised"};
        _why
    }],
    ["gone", [["tuner flag", {!(missionNamespace getVariable ["ACME_headElev_tuning", false])}]]]
]] call MNU_row;
["Held bag tuner", "ACME_HangBag_Tuner", "self", {[{player setVariable ["ACME_hang_Active", true]; call ACME_fnc_hangBagTuneOpen}] call MNU_un; ""}, [
    ["debug", true], ["after", {player setVariable ["ACME_hang_Active", false]}],
    ["note", "the flag for a raised bag is set by hand; no bag is really raised"]
]] call MNU_row;

// ---------- Zeus windows ----------
MNU_logic = {
    params ["_on"];
    private _l = (createGroup sideLogic) createUnit ["Logic", getPosATL _on, [], 0, "CAN_COLLIDE"];
    _l attachTo [_on, [0, 0, 0]];
    _l
};
["Zeus: brain injury", "ACME_TBIModule_Dialog", "pat", {params ["_pat"]; private _l = [_pat] call MNU_logic; sleep 0.2; [{[_this] call ACME_fnc_zeusInflictTBI}, _l] call MNU_un; ""}, [["zeus", true]]] call MNU_row;
["Zeus: place IV", "ACME_IVModule_Dialog", "pat", {params ["_pat"]; private _l = [_pat] call MNU_logic; sleep 0.2; [{[_this] call ACME_fnc_zeusInsertIV}, _l] call MNU_un; ""}, [["zeus", true]]] call MNU_row;
["Zeus: blood fridge", "ACME_BloodFridge_Dialog", "obj", {params ["_l"]; [{uiNamespace setVariable ["ACME_bf_placePos", getPosATL _this]; uiNamespace setVariable ["ACME_bf_placeDir", 0]; createDialog "ACME_BloodFridge_Dialog"}, _l] call MNU_un; ""}, [
    ["zeus", true], ["make", {(createGroup sideLogic) createUnit ["Logic", _this, [], 0, "CAN_COLLIDE"]}],
    ["note", "the module opens this only on a Zeus screen, which the test does not have; the window is opened by its class"]
]] call MNU_row;
// The windows that use the game's Zeus attribute frame. Found in the config, so a new one is not missed.
MNU_zeusRows = [];
{
    private _cls = configName _x;
    private _name = "Zeus: " + _cls;
    MNU_zeusRows pushBack _name;
    [_name, _cls, "pat", compile format ["
        params ['_pat'];
        private _l = [_pat] call MNU_logic;
        if ('cbrn' in toLowerANSI '%1') then {missionNamespace setVariable ['ACM_CBRN_enable', true]};
        [{missionNamespace setVariable ['BIS_fnc_initCuratorAttributes_target', _this]; createDialog '%1'}, _l] call MNU_un;
        sleep 0.4;
        private _idd = getNumber (configFile >> '%1' >> 'idd');
        private _d = if (_idd > 0) then {findDisplay _idd} else {allDisplays select (count allDisplays - 1)};
        {
            private _t = getText (_x >> 'onSetFocus');
            private _c = _d displayCtrl getNumber (_x >> 'idc');
            if (_t != '' && {!isNull _c}) then {[_c] call compile _t};
        } forEach ([configFile >> '%1'] call MNU_cfgControls);
        ''
    ", _cls], [["zeus", true], ["max", 3], ["note", "opened without a Zeus screen; the OK button's code is added at run time and can only be pressed if ctrlActivate works"]]] call MNU_row;
} forEach ("getNumber (_x >> 'idd') != 0 && {inheritsFrom _x isEqualTo (configFile >> 'RscDisplayAttributes')} && {((toLowerANSI configName _x) select [0, 3]) == 'acm'}" configClasses configFile);

// ---------- held actions without a window ----------
MNU_hold = {
    params ["_name", "_part", "_cls", ["_items", []]];
    [_name, "", "pat", compile format ["params ['_pat']; [_pat, '%1', '%2'] call MNU_treat", _part, _cls], [
        ["items", _items], ["shown", {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}],
        ["max", 10],
        // The Escape key's own handler does exactly this.
        ["esc", {ACM_core_ContinuousAction_Active = false}], ["gone", [["held action", {call MNU_contOff}], ["speed of movement", {abs (getAnimSpeedCoef player - 1) < 0.01}]]]
    ]] call MNU_row;
};
["Hold: feel the pulse", "", "pat", {params ["_pat"]; [_pat, "leftarm", "CheckPulse"] call MNU_treat}, [
    ["shown", {uiNamespace getVariable ["ACME_PulseCheckActive", false]}], ["max", 10],
    ["esc", {uiNamespace setVariable ["ACME_PulseCheckEscape", true]}],
    ["gone", [["speed of movement", {abs (getAnimSpeedCoef player - 1) < 0.01}]]]
]] call MNU_row;
["Hold: head tilt", "head", "BeginHeadTiltChinLift"] call MNU_hold;
["Hold: bag valve mask", "head", "UseBVM", [["ACME_BVM", 1]]] call MNU_hold;
["Hold: count breaths", "", "pat", {params ["_pat"]; [_pat, "body", "ACME_MeasureRespirations"] call MNU_treat}, [
    ["shown", {(uiNamespace getVariable ["ACME_RespirationSession", []]) isNotEqualTo []}],
    ["esc", {[false, false, -1, true] call ACME_fnc_respirationStop}]
]] call MNU_row;

// The rows of each block, in order. Block C logs every window class of the mod that no row covers.
MNU_blockA = ["Medical menu", "Chest seal", "Thoracostomy", "IV placement", "IV placement in the neck", "Laryngoscopy", "Suction", "Surgical airway"];
MNU_blockB = ["Ventilator, on its own", "Ventilator, on a casualty", "Narc Box, on its own", "Narc Box, on a casualty", "Transfusion menu", "Roller clamp", "AED monitor", "Blood pressure cuff", "Stethoscope", "TCCC card"];
MNU_blockC = ["Tempus Pro in hand", "Tempus LS in hand", "Cooler that is carried", "Cooler box on the ground", "Blood fridge", "Megacode panel", "Megacode cable tuner", "Syringe bench", "Head tilt tuner", "Held bag tuner",
    "Zeus: brain injury", "Zeus: place IV", "Zeus: blood fridge"] + MNU_zeusRows;
MNU_holds = ["Hold: feel the pulse", "Hold: head tilt", "Hold: bag valve mask", "Hold: count breaths"];
MNU_blockD = ["Chest seal", "Thoracostomy", "IV placement", "Laryngoscopy", "Suction", "Surgical airway", "Ventilator, on a casualty"];
MNU_blockE = ["Medical menu", "Narc Box, on a casualty", "Transfusion menu", "AED monitor", "Blood pressure cuff", "Stethoscope", "TCCC card"];
MNU_blockF = ["Ventilator, on its own", "Narc Box, on its own", "Tempus Pro in hand", "Tempus LS in hand", "Cooler that is carried", "Cooler box on the ground", "Blood fridge", "Megacode panel"] + MNU_holds;
