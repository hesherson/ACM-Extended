// Block G: the LifePak, the finger probe and the Tempus LS with two medics, a casualty of another player's, a casualty who IS
// another player, and a change of owner. Block H: the procedures and Zeus modules that were repaired on 2026-12-24.
// SYN_fRun / SYN_sRun run a piece of code on the helper or on the server and give back what it returns.
SYN_fRun = {params ["_code", ["_a", []]]; private _r = _a call compile _code; if (isNil "_r") then {"nil"} else {_r}};
SYN_sRun = SYN_fRun;
if (!SYN_isActor) exitWith {};
SYN_onHelper = {params ["_code", ["_a", []], ["_max", 12]]; [["SYN_fRun", [_code, _a]] call SYN_other, _max] call SYN_answer};
SYN_onServer = {params ["_code", ["_a", []]]; ["SYN_sRun", [_code, _a]] call SYN_srv};
SYN_gIn = {
    // more kit for this block
    {
        _x params ["_i", "_n"];
        if !([_i] call SYN_isItem) then {["kit." + _i, "no such item in this build"] call SYN_skipped};
        if (isClass (configFile >> "CfgMagazines" >> _i)) then {(unitBackpack player) addMagazineCargoGlobal [_i, _n]} else {(unitBackpack player) addItemCargoGlobal [_i, _n]};
    } forEach _this;
};
SYN_gOwner = {
    // [labels, machine]: whose they are, and it has arrived
    params ["_ls", "_m"];
    if (_m == "server") then {["SYN_sApart", [_ls]] call SYN_srv} else {["SYN_sGroupOwner", [_ls, _m]] call SYN_srv};
    private _ok = [{(["SYN_sOwners", [_this select 0]] call SYN_srv) isEqualTo ((_this select 0) apply {_this select 1})}, 12, [_ls, _m]] call SYN_wait;
    [format ["%1.owner.%2", SYN_at, _m], _ok, format ["%1 belong to %2", _ls, _m]] call SYN_case;
    sleep 4;
    _ok
};
SYN_gVar = {params ["_p", "_n", ["_d", false]]; _p getVariable ["ACM_circulation_AED_" + _n, _d]};
SYN_gPfh = {
    // on which machines a worker of this casualty runs: [actor, helper, server]
    params ["_p", "_n"];
    private _q = "(_this select 0) getVariable [_this select 1, -1]";
    [_p getVariable [_n, -1], [_q, [_p, _n]] call SYN_onHelper, [_q, [_p, _n]] call SYN_onServer] apply {_x isEqualType 0 && {_x > -1}}
};
SYN_gSay = {
    params ["_p"];
    (["InUse", "Analyze_Busy", "Charged", "MotionDetected_Active", "TrackingCPR", "PressureCuffBusy"] select {[_p, _x] call SYN_gVar}) joinString "+"
};
SYN_blockG = {
    ["G", [["g_led"], ["g_ox"]]] call SYN_begin;
    [["ACME_AED", 1], ["ACME_PulseOximeter", 1], ["ACME_TempusLS_Item", 1]] call SYN_gIn;
    [["g_led", "g_ox"], "helper"] call SYN_gOwner;
    private _p = ["g_led"] call SYN_cas_;
    // (the finger probe of the other casualty first: he lies 5 m away, and the LifePak comes off beyond that)
    private _ox = ["g_ox"] call SYN_cas_;
    private _put = ["g_ox", "rightarm", "PlacePulseOximeter"] call SYN_fTreat; sleep 1;

    ["G.lifepak"] call SYN_ph;
    private _on = [["g_led", "body", "AED_ApplyPads"] call SYN_fTreat, ["g_led", "leftarm", "AED_ConnectPressureCuff"] call SYN_fTreat];
    sleep 2;
    ["G.lifepak.on", [_p, "body", 1] call ACM_circulation_fnc_hasAED && {[_p, "leftarm", 3] call ACM_circulation_fnc_hasAED}, str _on] call SYN_case;
    private _w = [_p, "ACM_circulation_AED_PFH"] call SYN_gPfh;
    ["G.lifepak.runs with the casualty's owner only", _w isEqualTo [false, true, false], format ["actor, helper, server: %1", _w]] call SYN_case;

    // the cuff comes off in the middle of a reading
    private _bp = ["g_led", "body", "AED_MeasureBP"] call SYN_fTreat; sleep 3;
    private _busy = [_p, "PressureCuffBusy"] call SYN_gVar;
    ["g_led", "leftarm", "AED_DisconnectPressureCuff"] call SYN_fTreat; sleep 2.5;
    private _seen = ["(_this select 0) getVariable ['ACM_circulation_AED_PressureCuffBusy', false]", [_p]];
    private _still = [[_p, "PressureCuffBusy"] call SYN_gVar, _seen call SYN_onHelper, _seen call SYN_onServer];
    ["g_led", "leftarm", "AED_ConnectPressureCuff"] call SYN_fTreat; sleep 1;
    ["G.cuff.off in a reading, then another reading", _busy && {_still isEqualTo [false, false, false]} && {[player, _p, ""] call ACM_circulation_fnc_AED_CanMeasureBP},
        format ["first reading %1, busy %2; busy after: %3", _bp, _busy, _still]] call SYN_case;
    ["g_led", "body", "AED_MeasureBP"] call SYN_fTreat;
    private _read = [{(([_this select 0, "NIBP_Display", [0, 0]] call SYN_gVar) select 0) > 0}, 16, [_p]] call SYN_wait;
    ["G.cuff.reading", _read, str ([_p, "NIBP_Display", [0, 0]] call SYN_gVar)] call SYN_case;

    // SYNC: two open monitors, one device
    [player, _p] call ACM_circulation_fnc_displayAEDMonitor;
    ["['g_led'] call SYN_fNear; [player, _this select 0] call ACM_circulation_fnc_displayAEDMonitor; true", [_p]] call SYN_onHelper; sleep 3;
    private _q = "[uiNamespace getVariable ['ACME_sync_localArmed', 'none'], dialog || {!isNull (uiNamespace getVariable ['ACM_circulation_AED_Monitor_DLG', displayNull])}]";
    private _open = [[] call compile _q, [_q] call SYN_onHelper];
    [] call ACME_fnc_syncToggle; sleep 2.5;
    private _one = [([] call compile _q) select 0, ([_q] call SYN_onHelper) param [0, "none"]];
    ["[] call ACME_fnc_syncToggle; true"] call SYN_onHelper; sleep 2.5;
    private _two = [([] call compile _q) select 0, ([_q] call SYN_onHelper) param [0, "none"]];
    ["G.sync.both monitors show the device", _one isEqualTo [true, true] && {_two isEqualTo [false, false]}, format ["open %1; the actor armed it: %2; the helper took it off: %3", _open, _one, _two]] call SYN_case;
    closeDialog 0; ["closeDialog 0; true"] call SYN_onHelper; sleep 1;

    // ventricular fibrillation: analysis with compressions going on, then none, a charge taken back, a shock
    ["G.shock"] call SYN_ph;
    ["[_this select 0, 2] call ACME_fnc_arrestLocal; true", [_p]] call SYN_onHelper;
    private _vf = [{([_this select 0] call ACME_fnc_rhythmGet) == 2}, 12, [_p]] call SYN_wait;
    ["G.shock.fibrillation", _vf, str ([_p] call ACME_fnc_rhythmGet)] call SYN_case;
    private _id = ["SYN_fCPR", ["g_led"]] call SYN_other; private _cpr = [_id, 14] call SYN_answer;
    ["g_led", "body", "AED_AnalyzeRhythm"] call SYN_fTreat; sleep 7;
    private _mid = [_p] call SYN_gSay;
    [["SYN_fStop"] call SYN_other, 8] call SYN_answer;
    private _charged = [{[_this select 0, "Charged"] call SYN_gVar}, 40, [_p]] call SYN_wait;
    ["G.shock.advised once the compressions stop", _cpr isEqualTo true && {_charged}, format ["compressions %1, meanwhile '%2', then '%3'", _cpr, _mid, [_p] call SYN_gSay]] call SYN_case;
    ["g_led", "body", "AED_CancelCharge"] call SYN_fTreat; sleep 2;
    private _free = [player, _p] call ACM_circulation_fnc_AED_CanAnalyzeRhythm;
    ["G.shock.charge taken back: it can analyze again", _free, [_p] call SYN_gSay] call SYN_case;
    // cancelled while it waits for the compressions to end
    ["SYN_fCPR", ["g_led"]] call SYN_other; sleep 5;
    ["g_led", "body", "AED_AnalyzeRhythm"] call SYN_fTreat; sleep 4;
    private _wait = [_p] call SYN_gSay;
    [player, _p] call ACM_circulation_fnc_AED_CancelCharge; sleep 4;
    [["SYN_fStop"] call SYN_other, 8] call SYN_answer; sleep 3;
    private _after = [_p] call SYN_gSay;
    ["G.shock.analysis cancelled during compressions: not locked", _after == "" && {[player, _p] call ACM_circulation_fnc_AED_CanAnalyzeRhythm}, format ["during '%1', after '%2'", _wait, _after]] call SYN_case;
    ["g_led", "body", "AED_AnalyzeRhythm"] call SYN_fTreat;
    _charged = [{[_this select 0, "Charged"] call SYN_gVar}, 40, [_p]] call SYN_wait;
    private _n = [_p, "ShockTotal", 0] call SYN_gVar;
    ["g_led", "body", "AED_Shock"] call SYN_fTreat; sleep 4;
    ["G.shock.given to another player's casualty", _charged && {([_p, "ShockTotal", 0] call SYN_gVar) > _n}, format ["charged %1, shocks %2 -> %3, rhythm now %4, '%5'", _charged, _n, [_p, "ShockTotal", 0] call SYN_gVar, [_p] call ACME_fnc_rhythmGet, [_p] call SYN_gSay]] call SYN_case;

    // the finger probe, and then the owner of both is gone
    ["G.owner"] call SYN_ph;
    private _worn = [_p] call ACM_circulation_fnc_hasAED;
    private _w0 = [_ox, "ACM_breathing_PulseOximeter_PFH"] call SYN_gPfh;
    [["g_led", "g_ox"], "server"] call SYN_gOwner; sleep 6;
    private _w1 = [_ox, "ACM_breathing_PulseOximeter_PFH"] call SYN_gPfh;
    ["G.owner.finger probe goes on with the new owner", _w0 isEqualTo [false, true, false] && {_w1 isEqualTo [false, false, true]}, format ["%1; actor, helper, server: %2 -> %3", _put, _w0, _w1]] call SYN_case;
    private _w2 = [_p, "ACM_circulation_AED_PFH"] call SYN_gPfh;
    ["G.owner.LifePak goes on with the new owner", _worn && {_w2 isEqualTo [false, false, true]}, format ["on before: %1; actor, helper, server: %2, the medic %3 m away", _worn, _w2, (player distance _p) toFixed 1]] call SYN_case;
    ["g_led", "body", "AED_RemovePads"] call SYN_fTreat; ["g_led", "leftarm", "AED_DisconnectPressureCuff"] call SYN_fTreat; sleep 3;
    ["G.lifepak.off", ([_p, "ACM_circulation_AED_PFH"] call SYN_gPfh) isEqualTo [false, false, false] && {!([_p] call ACM_circulation_fnc_hasAED)}, ""] call SYN_case;
    ["SYN_sDrop", [["g_led", "g_ox"]]] call SYN_srv;

    // Tempus LS: the casualty is a player
    ["G.ls"] call SYN_ph;
    ["SYN_sAdd", ["g_ply", MPX_helperUnit]] call SYN_srv;
    [{!isNull (["g_ply"] call SYN_cas_)}, 6] call SYN_wait;
    [["SYN_fDown", ["g_ply"]] call SYN_other, 15] call SYN_answer;
    _p = MPX_helperUnit;
    ["g_ply"] call SYN_fNear;
    [player, _p, "ls", "setup", true] call ACME_fnc_equipmentMonitorAction;
    private _there = [{private _d = (_this select 0) getVariable ["ACME_eq_ls", objNull]; !isNull _d && {!(_d getVariable ["ACME_eq_busy", false])} && {(_d getVariable ["acme_tempusls_pat", objNull]) isEqualTo (_this select 0)}}, 20, [_p]] call SYN_wait;
    private _o = _p getVariable ["ACME_eq_ls", objNull];
    ["G.ls.set up on a player", _there, str _o] call SYN_case;
    if (_there) then {
        [_o, true] call ACME_fnc_tempusLsPower;
        _o setVariable ["acme_tempusls_operator", player, true]; _o setVariable ["acme_tempusls_pads", true, true]; sleep 1.5;
        _o setVariable ["acme_tempusls_pace", [true, 80, 150, false], true]; sleep 0.5;
        [_o, _p, true, 80, 150, false] remoteExecCall ["ACME_fnc_tempusLsPace", _p]; sleep 4;
        private _paced = ["[count (player getVariable ['acme_tempusls_paceSet', []]), player getVariable ['acme_tempusls_paceId', -1], player getVariable ['acme_tempusls_capture', false]]"] call SYN_onHelper;
        ["G.ls.paces a player", _paced isEqualType [] && {(_paced select 0) == 7} && {(_paced select 1) > -1}, format ["settings, worker, capture: %1", _paced]] call SYN_case;
        [_o, _p, false] remoteExecCall ["ACME_fnc_tempusLsPace", _p]; _o setVariable ["acme_tempusls_pace", [false, 70, 0, false], true]; sleep 2;
        private _c = [_o, "begin", 200] call ACME_fnc_tempusLsCharge; sleep 1;
        _c = [_o, "ready", 200, _c] call ACME_fnc_tempusLsCharge; sleep 0.5;
        [_o, 200, true] call ACME_fnc_tempusLsDischarge;
        private _shot = [{count ((_this select 0) getVariable ["acme_tempusls_shocks", []]) > 0}, 5, [_o]] call SYN_wait;
        ["G.ls.shocks a player", _shot, format ["charge %1, medic %2 m from it, it %3 m from him", count _c, (player distance _o) toFixed 1, (_o distance _p) toFixed 1]] call SYN_case;
        [player, _p, "ls", "pack", true] call ACME_fnc_equipmentMonitorAction; sleep 3;
    } else {{[_x, "the monitor was not set up"] call SYN_skipped} forEach ["G.ls.paces a player", "G.ls.shocks a player"]};
    ["[player] call ace_medical_treatment_fnc_fullHealLocal; true"] call SYN_onHelper; sleep 2;
    [["SYN_fUp"] call SYN_other, 15] call SYN_answer;
    (format ["BLOCK|G ends|%1 s", (call SYN_clock) toFixed 1]) call SYN_info;
};
SYN_hWounds = {
    // [casualty, part, which]: how many entries that limb has on the owner's machine (the helper)
    params ["_p", "_part", "_kind"];
    ["private _w = (_this select 0) getVariable ['ace_medical_' + (_this select 2), createHashMap]; count (_w getOrDefault [_this select 1, []])", [_p, _part, _kind]] call SYN_onHelper
};
SYN_blockH = {
    ["H", [["h_cric"], ["h_vent"], ["h_seiz"], ["h_sut"], ["h_zeus"]]] call SYN_begin;
    [["ACME_CricKit", 2], ["ACME_VentBattery", 1], ["ACE_suture", 1], ["ACE_surgicalKit", 1]] call SYN_gIn;
    [["h_cric", "h_vent", "h_seiz", "h_sut", "h_zeus"], "helper"] call SYN_gOwner;

    ["H.cric"] call SYN_ph;
    private _p = ["h_cric"] call SYN_cas_;
    ["h_cric"] call SYN_fNear;
    private _w0 = [_p, "head", "openwounds"] call SYN_hWounds;
    [player, _p] call ACM_airway_fnc_establishSurgicalAirway;
    private _open = [{(_this select 0) getVariable ["ACM_airway_SurgicalAirway_InProgress", false]}, 6, [_p]] call SYN_wait; sleep 1;
    // two cuts were made (the knife's own two lines, fnc_SurgicalAirway_mousePress.sqf), then the medic breaks off
    _p setVariable ["ACM_airway_SurgicalAirway_IncisionCount", 2, true]; _p setVariable ["ACM_airway_SurgicalAirway_IncisionSeverity", 0.6, true]; sleep 1;
    [] call SYN_fClose; [] call SYN_fStop; sleep 4;
    private _w1 = [_p, "head", "openwounds"] call SYN_hWounds;
    private _bleeds = ["((_this select 0) getVariable ['ACM_airway_SurgicalAirway_IncisionCount', 0]) * ((_this select 0) getVariable ['ACM_airway_SurgicalAirway_IncisionSeverity', 0])", [_p]] call SYN_onHelper;
    ["H.cric.broken off: its cuts are wounds, and nothing unseen bleeds on", _open && {_w1 isEqualType 0 && {_w0 isEqualType 0} && {_w1 > _w0}} && {_bleeds isEqualTo 0} && {!(_p getVariable ["ACM_airway_SurgicalAirway_InProgress", false])},
        format ["opened %1; wounds of the head %2 -> %3; unseen bleeding %4; alive %5", _open, _w0, _w1, _bleeds, alive _p]] call SYN_case;
    private _tbi = ["str ((_this select 0) getVariable ['ACME_tbi_State', 'none'])", [_p]] call SYN_onHelper;
    (format ["brain injury record after the cuts: %1", _tbi select [0, 200]]) call SYN_info;

    ["H.battery"] call SYN_ph;
    _p = ["h_vent"] call SYN_cas_;
    private _a = ["h_vent"] call SYN_ventOn;
    sleep 2;
    _p setVariable ["ACME_vent_battery", 0.02, true];
    ["(_this select 0) setVariable ['ACME_vent_battery', 0.02, true]; true", [_p]] call SYN_onHelper;
    private _stopped = [{!((_this select 0) getVariable ["ACME_vent_connected", true])}, 40, [_p]] call SYN_wait;
    private _can = [player, _p, "body", "ACME_SwapVentBattery"] call ace_medical_treatment_fnc_canTreat;
    private _n0 = ["ACME_VentBattery"] call SYN_count; private _old0 = ["ACME_VentBattery_0"] call SYN_count;
    private _did = ["h_vent", "body", "ACME_SwapVentBattery"] call SYN_fTreat; sleep 2.5;
    private _n1 = ["ACME_VentBattery"] call SYN_count; private _old1 = ["ACME_VentBattery_0"] call SYN_count;
    private _full = ["(_this select 0) getVariable ['ACME_vent_battery', -1]", [_p]] call SYN_onHelper;
    ["H.battery.empty: a fresh one goes in, once, and the old one comes out", _stopped && {_can} && {_n1 == _n0 - 1} && {_old1 == _old0 + 1} && {_full isEqualType 0 && {_full > 95}},
        format ["attached and started %1, stopped %2, offered %3, %4; fresh ones %5 -> %6, empty ones %7 -> %8, charge now %9", _a, _stopped, _can, _did, _n0, _n1, _old0, _old1, _full]] call SYN_case;

    ["H.seizure"] call SYN_ph;
    _p = ["h_seiz"] call SYN_cas_;
    ["h_seiz"] call SYN_fNear;
    private _o0 = ["ACME_OPA"] call SYN_count;
    // (a real one, half a minute long, from the mod's own debug entry: a state set by hand is taken back at the next tick)
    ["[objNull, _this select 0] call ACME_fnc_debugInduceSeizure; true", [_p]] call SYN_onHelper; sleep 2;
    private _seizes = _p getVariable ["ACME_lido_seizureState", ""];
    _did = ["h_seiz", "head", "InsertOPA", false] call SYN_fTreat; sleep 2.5;
    private _o1 = ["ACME_OPA"] call SYN_count;
    ["H.seizure.the airway comes back", _seizes == "active" && {_o1 == _o0} && {(_p getVariable ["ACM_airway_AirwayItem_Oral", ""]) == ""}, format ["state %4 -> %5, %1; airways %2 -> %3, in the mouth '%6'", _did, _o0, _o1, _seizes, _p getVariable ["ACME_lido_seizureState", ""], _p getVariable ["ACM_airway_AirwayItem_Oral", ""]]] call SYN_case;

    ["H.suture"] call SYN_ph;
    _p = ["h_sut"] call SYN_cas_;
    ["[_this select 0, 0.5, 'rightarm', 'stab'] call ace_medical_fnc_addDamageToUnit; [_this select 0, 0.5, 'rightarm', 'bullet'] call ace_medical_fnc_addDamageToUnit; true", [_p]] call SYN_onHelper; sleep 2;
    // (bandaged: every open wound of the arm goes over, as a good dressing does)
    ["private _p = _this select 0; private _o = _p getVariable ['ace_medical_openWounds', createHashMap]; private _b = _p getVariable ['ace_medical_bandagedWounds', createHashMap]; _b set ['rightarm', +(_o getOrDefault ['rightarm', []])]; _o set ['rightarm', []]; _p setVariable ['ace_medical_openWounds', _o, true]; _p setVariable ['ace_medical_bandagedWounds', _b, true]; true", [_p]] call SYN_onHelper; sleep 2;
    private _b0 = [_p, "rightarm", "bandagedWounds"] call SYN_hWounds; private _s0 = [_p, "rightarm", "stitchedWounds"] call SYN_hWounds;
    private _k0 = ["ACE_suture"] call SYN_count;
    // (with the server's "the kit is used up: suture" setting the plain action takes sutures too, and the other one is not offered)
    private _byKit = ace_medical_treatment_consumeSurgicalKit == 2;
    _did = ["h_sut", "rightarm", ["SurgicalKit_Suture", "SurgicalKit"] select _byKit] call SYN_fTreat; sleep 2;
    private _b1 = [_p, "rightarm", "bandagedWounds"] call SYN_hWounds; private _s1 = [_p, "rightarm", "stitchedWounds"] call SYN_hWounds;
    private _k1 = ["ACE_suture"] call SYN_count;
    ["H.suture.one suture, one wound", _b0 isEqualTo 2 && {_b1 isEqualTo 1} && {_s1 isEqualTo (_s0 + 1)} && {_k0 == 1} && {_k1 == 0}, format ["%1; bandaged %2 -> %3, stitched %4 -> %5, sutures %6 -> %7", _did, _b0, _b1, _s0, _s1, _k0, _k1]] call SYN_case;

    if (!_byKit) then {
        _did = ["h_sut", "rightarm", "SurgicalKit"] call SYN_fTreat; sleep 2;
        private _b2 = [_p, "rightarm", "bandagedWounds"] call SYN_hWounds; private _s2 = [_p, "rightarm", "stitchedWounds"] call SYN_hWounds;
        ["H.suture.the surgical kit stitches the rest", _b2 isEqualTo 0 && {_s2 isEqualTo (_s1 + 1)}, format ["%1; bandaged %2, stitched %3", _did, _b2, _s2]] call SYN_case;
    };

    ["H.zeus"] call SYN_ph;
    _p = ["h_zeus"] call SYN_cas_;
    private _module = {
        // a module as Zeus places it: the logic is his, on the casualty
        params ["_cls"];
        private _m = (createGroup sideLogic) createUnit [_cls, getPosATL _p, [], 0, "CAN_COLLIDE"];
        _m attachTo [_p]; _m setVariable ["BIS_fnc_initModules_disableAutoActivation", false, true];
        sleep 3; _m
    };
    private _m = ["ACME_ModuleInflictEdema"] call _module;
    private _litres = ["(_this select 0) getVariable ['ACM_circulation_Overload_Volume', 0]", [_p]] call SYN_onHelper;
    ["H.zeus.edema reaches another machine's casualty", isNull _m && {_litres isEqualType 0 && {_litres >= 0.8 && {_litres <= 1.6}}}, format ["module gone %1, litres on the owner's machine %2", isNull _m, _litres]] call SYN_case;
    _m = ["ACME_ModuleInflictTBI"] call _module;
    private _here = dialog; private _there = ["dialog"] call SYN_onHelper;
    closeDialog 0;
    ["H.zeus.the window opens for the Zeus, and only for him", _here && {_there isEqualTo false}, format ["here %1, on another player's machine %2", _here, _there]] call SYN_case;
    ["SYN_sDrop", [["h_cric", "h_vent", "h_seiz", "h_sut", "h_zeus"]]] call SYN_srv;
    (format ["BLOCK|H ends|%1 s", (call SYN_clock) toFixed 1]) call SYN_info;
};
