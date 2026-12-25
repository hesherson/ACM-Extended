// Treatments and helpers for the two medics (actor and helper). Each SYN_f... function can be called on either machine;
// SYN_both starts one on each at the same server time.
SYN_reply = createHashMap; SYN_ids = 0;
["SYN_re", {params ["_id", "_r"]; SYN_reply set [_id, _r]}] call CBA_fnc_addEventHandler;
["SYN_h", {
    // the other player asks this one to do something: [id, function name, arguments, start time, who asks]
    params ["_id", "_fn", "_args", "_at", "_who"];
    [_id, _fn, _args, _at, _who] spawn {
        params ["_id", "_fn", "_args", "_at", "_who"];
        waitUntil {serverTime >= _at};
        private _r = _args call (missionNamespace getVariable [_fn, {"no such function"}]);
        if (isNil "_r") then {_r = true};
        (format ["DID|%1|%2|%3", _fn, _args, _r]) call SYN_log;
        ["SYN_re", [_id, _r], _who] call CBA_fnc_targetEvent;
    };
}] call CBA_fnc_addEventHandler;
SYN_answer = {
    // waits for a reply; "no reply" when the time is over
    params ["_id", "_max"];
    private _t = diag_tickTime;
    waitUntil {sleep 0.05; (_id in SYN_reply) || {diag_tickTime - _t > _max}};
    SYN_reply getOrDefault [_id, "no reply"]
};
SYN_newId = {SYN_ids = SYN_ids + 1; format ["%1:%2:%3", SYN_me, clientOwner, SYN_ids]};
SYN_srv = {
    // [function on the server, arguments, longest wait]
    params ["_fn", ["_args", []], ["_max", 10]];
    private _id = call SYN_newId;
    ["SYN_do", [_fn, _args, _id, player]] call CBA_fnc_serverEvent;
    [_id, _max] call SYN_answer
};
SYN_other = {
    // [function on the helper, arguments, start time]: returns an id for SYN_answer
    params ["_fn", ["_args", []], ["_at", 0]];
    private _id = call SYN_newId;
    if (!isNil "MPX_helperUnit" && {!isNull MPX_helperUnit}) then {["SYN_h", [_id, _fn, _args, _at, player], MPX_helperUnit] call CBA_fnc_targetEvent};
    _id
};
SYN_both = {
    // the actor and the helper do something at the same moment: [function, arguments, function, arguments, longest wait]
    params ["_fa", "_aa", "_fh", "_ah", ["_max", 40]];
    private _at = serverTime + 1;
    private _id = [_fh, _ah, _at] call SYN_other;
    waitUntil {serverTime >= _at};
    private _ra = _aa call (missionNamespace getVariable [_fa, {"no such function"}]);
    if (isNil "_ra") then {_ra = true};
    private _rh = [_id, _max] call SYN_answer;
    (format ["BOTH|%1|actor %2|%3|helper %4", _fa, _ra, _fh, _rh]) call SYN_info;
    [_ra, _rh]
};
SYN_cas_ = {params ["_l"]; private _i = SYN_cas findIf {(_x select 0) == _l}; if (_i < 0) then {objNull} else {(SYN_cas select _i) select 1}};

// ---- standing beside the casualty: side 1 (actor) or -1 (helper), facing him ----
SYN_beside = {
    params ["_p", ["_side", 1], ["_d", 1.05]];
    private _hd = _p modelToWorldVisualWorld (_p selectionPosition "head");
    private _pv = _p modelToWorldVisualWorld (_p selectionPosition "pelvis");
    private _ax = _hd vectorDiff _pv; _ax set [2, 0];
    if (vectorMagnitude _ax < 0.05) then {_ax = [1, 0, 0]};
    _ax = vectorNormalized _ax;
    private _sd = [(_ax select 1) * _side, -(_ax select 0) * _side, 0];
    private _to = ((_hd vectorAdd _pv) vectorMultiply 0.5) vectorAdd (_sd vectorMultiply _d);
    _to set [2, getTerrainHeightASL _to];
    player setPosASL _to; player setDir (((_sd select 0) atan2 (_sd select 1)) + 180); player setVelocity [0, 0, 0];
    sleep 0.4;
    true
};
SYN_side = [1, -1] select (profileName == "helper");
SYN_fNear = {params ["_l"]; [[_l] call SYN_cas_, SYN_side] call SYN_beside};
SYN_count = {params ["_item"]; [player, _item] call ace_common_fnc_getCountOfItem};
SYN_isItem = {params ["_i"]; isClass (configFile >> "CfgWeapons" >> _i) || {isClass (configFile >> "CfgMagazines" >> _i)}};
SYN_fKit = {
    // a large pack with everything the steps need; the cargo command does not mind the weight
    removeAllWeapons player; removeBackpack player; player addBackpack "B_Carryall_khk";
    sleep 0.3;
    private _none = [];
    {
        _x params ["_i", "_n"];
        if !([_i] call SYN_isItem) then {_none pushBack _i} else {
            if (isClass (configFile >> "CfgMagazines" >> _i)) then {(unitBackpack player) addMagazineCargoGlobal [_i, _n]} else {(unitBackpack player) addItemCargoGlobal [_i, _n]};
        };
    } forEach [["ACME_IV_16g", 6], ["ACME_IV_18g", 6], ["ACME_IV_14g", 14], ["ACME_IO_EZ", 4], ["ACE_tourniquet", 12], ["ACE_epinephrine", 4],
        ["ACME_ChestSeal", 4], ["ACME_HPMK", 3], ["ACME_OPA", 3], ["ACME_IGel", 6], ["ACME_PocketBVM", 1], ["ACME_Ventilator", 5], ["ACE_salineIV_500", 10],
        ["ACE_splint", 3], ["ACME_NRBMask", 2], ["ACME_OxygenTank_425", 2], ["ACME_TempusPro_Item", 1], ["ACME_Stethoscope", 1], ["ACE_fieldDressing", 8], ["ACME_PressureBandage", 4]];
    player setVariable ["ace_medical_medicClass", 2, true];
    if (_none isNotEqualTo []) then {(format ["kit of %1: no such item in this build: %2", SYN_me, _none]) call SYN_info};
    _none
};

// ---- a treatment as the medical menu runs it: the action's own condition, its progress bar, its result ----
SYN_fTreat = {
    // [label, body part, action class, stand beside him first] -> [started, seconds]
    params ["_l", "_part", "_cls", ["_go", true]];
    private _p = [_l] call SYN_cas_;
    if (_go) then {[_l] call SYN_fNear};
    if !(isClass (configFile >> "ace_medical_treatment_actions" >> _cls)) exitWith {[false, "no such action"]};
    if !([player, _p, _part, _cls] call ace_medical_treatment_fnc_canTreat) exitWith {[false, "its condition says no"]};
    private _ok = [player, _p, _part, _cls] call ace_medical_treatment_fnc_treatment;
    private _t = diag_tickTime; sleep 0.3;
    waitUntil {sleep 0.05; isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull]) || {diag_tickTime - _t > 25}};
    [_ok, (diag_tickTime - _t) toFixed 1]
};
// on his owner's machine: he has breathed CS and is out of it again (it leaves him by 0.5 a second)
SYN_fExpose = {
    params ["_l"];
    private _p = [_l] call SYN_cas_;
    _p setVariable ["ACM_CBRN_chemical_cs_Buildup", 95, true];
    [_p, "Chemical_CS"] call ACM_CBRN_fnc_initHazardUnit;
    [local _p, _p getVariable ["ACM_CBRN_chemical_cs_PFH", -1]]
};
// the needle game's last step: take the catheter, then the owner puts it in (fn_ivMinigameRegister.sqf)
SYN_fIV = {
    params ["_l", "_part", "_type", "_item", "_site"];
    private _p = [_l] call SYN_cas_;
    private _rc = [player, _p, [_item], false, true] call ACME_fnc_treatmentSupplyTake;
    if (_rc isEqualTo []) exitWith {"no catheter"};
    [_p, "ivSite", [player, _p, _part, _type, _site, [_p] call ACME_fnc_clinicalEpoch, _rc]] call ACME_fnc_ownerDispatch;
    true
};
// the Add Bag button of the transfusion menu, once its progress bar is through
SYN_fHang = {
    params ["_l", "_part", "_site"];
    private _p = [_l] call SYN_cas_;
    if !([_p, _part, true, _site] call ACME_fnc_transfusionAccessValid) exitWith {"no needle there"};
    if !([player, "ACE_salineIV_500"] call ACME_fnc_itemTake) exitWith {"no bag"};
    [player, _p, _part, "SalineIV_500", objNull, "ACE_salineIV_500", true, _site] call ace_medical_treatment_fnc_ivBag;
    true
};
SYN_bagsOf = {
    // [casualty, part] -> [[uid, volume, site], ...] as this machine sees them
    params ["_p", "_part"];
    ((_p getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault [_part, []]) apply {[_x param [8, ""], _x param [1, 0], _x param [3, -1]]}
};
// a drug into the first bag on that limb (the transfusion menu's own function, without a vial receipt)
SYN_fInfuse = {
    params ["_l", "_part", "_med", "_mg"];
    private _p = [_l] call SYN_cas_;
    private _b = ((_p getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault [_part, []]) param [0, []];
    if (_b isEqualTo []) exitWith {"no bag"};
    private _ctx = [_p, _part, 0, _b select 0, _b select 2, _b select 3, _b select 4, _b select 5, _b param [6, 500], _b param [7, -1], _b select 1, _b param [8, ""]];
    [_ctx, _med, _mg] call ACME_fnc_registerBagMedication
};
// a filled 10 ml syringe pushed through the line
SYN_fPush = {
    params ["_l", "_part", "_med", "_ml"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    private _syringe = format ["ACME_Syringe_10_%1", _med];
    if !([_syringe] call SYN_isItem) exitWith {"no such syringe: " + _syringe};
    // as the drawing window does it (fnc_Syringe_Draw_Button.sqf): the drug box leaves this syringe alone until it is pushed.
    // Without that it took it in within a second, and a push in that moment found no syringe, or pushed another one
    // (25 Dec 2026: 100 mg in him instead of 200, the second syringe still with its medic).
    private _receipt = [_syringe, _ml * 100, format ["synPush:%1:%2", clientOwner, diag_tickTime]];
    private _pend = player getVariable ["ACME_nativeSyringePending", []];
    _pend pushBack (_receipt + [diag_tickTime + 30]);
    player setVariable ["ACME_nativeSyringePending", _pend];
    (unitBackpack player) addMagazineAmmoCargo [_syringe, 1, _ml * 100];
    sleep 0.2;
    [player, _p, _part, _med, 10, true, true, _receipt] call ACM_circulation_fnc_Syringe_Inject;
    player setVariable ["ACME_nativeSyringePending", (player getVariable ["ACME_nativeSyringePending", []]) select {(_x param [2, ""]) != (_receipt select 2)}];
    // (the push goes on by itself; the mod opens the medical menu again, which would be in the way)
    sleep 0.4;
    if (dialog) then {closeDialog 0};
    true
};
// how many ml of a drug this player holds: loose syringes, and syringes registered in his drug box
SYN_heldMl = {
    params ["_med"];
    private _names = [1, 3, 5, 10] apply {format ["ACME_Syringe_%1_%2", _x, _med]};
    private _ml = 0;
    {
        if (!isNull _x) then {
            {if ((_x select 0) in _names) then {_ml = _ml + (_x select 1) / 100}} forEach (magazinesAmmoCargo _x);
        };
    } forEach [uniformContainer player, vestContainer player, backpackContainer player];
    {if ((_x param [0, ""]) == _med && {(_x param [13, "", [""]]) == "inventoryB279"}) then {_ml = _ml + (_x param [2, 0])}} forEach (player getVariable ["ACME_narcStore", []]);
    _ml
};
// The push of the medical menu while the drug box takes the syringe in. The menu offers it for a loose syringe, and about once a
// second the drug box takes every loose one in; for a moment that one is neither loose nor registered. He also holds an older
// syringe of the same drug and size with another volume, which must stay. (25 Dec 2026: nothing was given, or the older one.)
// Returns the mg that went in at each push, and the ml he holds more than at the start.
SYN_fPushOffered = {
    params ["_l", "_part", "_med", "_old", "_ml", "_mgMl"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    private _syringe = format ["ACME_Syringe_10_%1", _med];
    private _mg = {((_this select 0) getVariable ["ACME_medicationAdmitted", createHashMap]) getOrDefault [(_this select 1) + "_IV", 0]};
    private _gone = {
        ([uniformContainer player, vestContainer player, backpackContainer player] findIf {
            !isNull _x && {((magazinesAmmoCargo _x) findIf {(_x select 0) == (_this select 0)}) >= 0}
        }) < 0
    };
    private _start = [_med] call SYN_heldMl;
    (unitBackpack player) addMagazineAmmoCargo [_syringe, 1, _old * 100];
    if !([_gone, 12, [_syringe]] call SYN_wait) exitWith {["the older syringe was not taken in within 12 s", 0]};
    sleep 2;
    private _doses = [];
    {
        private _was = [_p, _med] call _mg;
        (unitBackpack player) addMagazineAmmoCargo [_syringe, 1, _ml * 100];
        // -1: in the very moment in which the drug box has taken it in and the server does not know it yet.
        // Otherwise so many seconds after it came into the bag. (All in one piece, as the menu calls it.)
        if (_x > 0) then {sleep _x};
        private _now = _x < 0;
        isNil {
            if (_now) then {[player] call ACME_fnc_skStoreEnsureIds};
            [player, _p, _part, _med, 10, true, true] call ACM_circulation_fnc_Syringe_Inject;
        };
        sleep 0.4;
        if (dialog) then {closeDialog 0};
        [{([_this select 0, _this select 1] call (_this select 2)) >= (_this select 3)}, 15, [_p, _med, _mg, _was + _ml * _mgMl - 1]] call SYN_wait;
        sleep 0.6;
        _doses pushBack (round (([_p, _med] call _mg) - _was));
    } forEach [-1, 0, -1, 0.3, -1, 0.6, -1, 2];
    [_doses, ([_med] call SYN_heldMl) - _start]
};
// the same push with a syringe that is registered in the drug box first: the server's journal gives it, all at the end
SYN_fPushHeld = {
    params ["_l", "_part", "_med", "_ml"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    private _syringe = format ["ACME_Syringe_10_%1", _med];
    if !([_syringe] call SYN_isItem) exitWith {"no such syringe: " + _syringe};
    (unitBackpack player) addMagazineAmmoCargo [_syringe, 1, _ml * 100];
    private _in = [{
        params ["_med", "_syringe"];
        isNil {[player] call ACME_fnc_skStoreEnsureIds};
        private _loose = false;
        {if (!isNull _x && {((magazinesAmmoCargo _x) findIf {(_x select 0) == _syringe}) >= 0}) then {_loose = true}} forEach [uniformContainer player, vestContainer player, backpackContainer player];
        // (the mark is there before the server has answered: until then it cannot be pushed)
        !_loose && {((player getVariable ["ACME_narcStore", []]) findIf {(_x param [0, ""]) == _med && {(_x param [13, "", [""]]) == "inventoryB279"} && {(_x param [6, ""]) == ""}
            && {[player, "syringe", _x param [11, ""]] call ACME_fnc_inventoryLedgerPossessed}}) >= 0}
    }, 12, [_med, _syringe]] call SYN_wait;
    if (!_in) exitWith {format ["the syringe was not registered in 12 s: %1", player getVariable ["ACME_narcStore", []]]};
    [player, _p, _part, _med, 10, true, true] call ACM_circulation_fnc_Syringe_Inject;
    sleep 0.4;
    if (dialog) then {closeDialog 0};
    true
};
// a bag from one line to another, as the transfusion menu does: reserve, then place
SYN_fMove = {
    params ["_l", "_uid", "_from", "_to", "_site"];
    private _p = [_l] call SYN_cas_;
    private _token = format ["%1:%2", SYN_me, diag_tickTime];
    private _ep = [_p] call ACME_fnc_clinicalEpoch;
    [_p, "bagMove", [_p, player, _uid, "reserve", _from, true, _site, _ep, _token]] call ACME_fnc_ownerDispatch;
    sleep 1.2;
    private _mine = ((((_p getVariable ["ACME_bagMoves", createHashMap]) getOrDefault [_uid, []]) param [2, objNull]) isEqualTo player);
    [_p, "bagMove", [_p, player, _uid, "place", _to, true, _site, _ep, _token]] call ACME_fnc_ownerDispatch;
    _mine
};
// the chest screen: open, uncover the first hole (the wiping hand does that), put a seal on it, close
// (how far it got is written down at every change: the screen opens only when the casualty's machine has prepared him)
SYN_sealState = {
    params ["_p"];
    private _tok = uiNamespace getVariable ["ACME_CS_SessionToken", ""];
    private _pose = player getVariable ["ACME_treatmentPoseState", []];
    format ["session %1, casualty knows it %2, ready %3, carrier %4, screen %5, holes %6, wounds %7, pose %8 %9, in reach %10", _tok != "", _tok in (_p getVariable ["ACME_CS_ProcedureTokens", []]),
        (_p getVariable ["ACME_CS_ProcedureReadyAt", -1]) >= 0, (_p getVariable ["ACME_CS_vestReadyServer", -1]) >= 0, !isNull (uiNamespace getVariable ["ACME_CS_DLG", displayNull]),
        count (uiNamespace getVariable ["ACME_CS_Holes", []]), count (_p getVariable ["ACME_CS_penetratingWounds", []]), _pose param [1, ""], _pose param [3, ""], [player, _p] call ACME_fnc_patientInteractionContact]
};
SYN_fSealOpen = {
    params ["_l"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    (format ["SEAL|before|%1|%2", [_p] call SYN_sealState, (_p getVariable ["ace_medical_openWounds", createHashMap]) getOrDefault ["body", []]]) call SYN_info;
    [player, _p, "body"] call ACME_fnc_chestSealOpen;
    private _t0 = diag_tickTime; private _last = "";
    while {diag_tickTime - _t0 < 33 && {isNull (uiNamespace getVariable ["ACME_CS_DLG", displayNull]) || {count (uiNamespace getVariable ["ACME_CS_netSnapshot", []]) < 5}
        || {count (uiNamespace getVariable ["ACME_CS_Holes", []]) == 0}}} do {
        private _s = [_p] call SYN_sealState;
        if (_s != _last) then {_last = _s; (format ["SEAL|%1 s|%2", (diag_tickTime - _t0) toFixed 1, _s]) call SYN_info};
        sleep 0.1;
    };
    private _hole = (uiNamespace getVariable ["ACME_CS_Holes", []]) param [0, []];
    if (_hole isEqualTo []) exitWith {format ["the screen did not open, or shows no hole: %1", [_p] call SYN_sealState]};
    if !(_hole param [3, false]) then {["reveal", [[_hole] call ACME_fnc_chestSealKey]] call ACME_fnc_chestSealRequest};
    [{((uiNamespace getVariable ["ACME_CS_Holes", []]) param [0, []]) param [3, false]}, 5] call SYN_wait
};
SYN_fSealPut = {
    private _holes = uiNamespace getVariable ["ACME_CS_Holes", []];
    if (_holes isEqualTo []) exitWith {"no hole on the screen"};
    [0] call ACME_fnc_chestSealApply;
    sleep 4;
    private _r = ((uiNamespace getVariable ["ACME_CS_Holes", []]) param [0, []]) param [4, false];
    [] call ACME_fnc_chestSealClose;
    if (dialog) then {closeDialog 0};
    _r
};
// compressions and bagging: start as the menu does, stop as the cancel key does
SYN_fCPR = {
    params ["_l"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    if (dialog) then {closeDialog 0};
    if ([player, _p, "body", "CPR"] call ace_medical_treatment_fnc_canTreat) then {[player, _p, "body", "CPR"] call ace_medical_treatment_fnc_treatment};
    [{player getVariable ["ACM_circulation_isPerformingCPR", false]}, 6] call SYN_wait;
    sleep 1.5;
    player getVariable ["ACM_circulation_isPerformingCPR", false]
};
SYN_fBVM = {
    params ["_l"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    if ([player, _p] call ACM_breathing_fnc_canUseBVM) then {[player, _p, false, false] call ACM_breathing_fnc_useBVM};
    [{missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}, 6] call SYN_wait;
    sleep 1.5;
    missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]
};
SYN_fStop = {
    if (player getVariable ["ACM_circulation_isPerformingCPR", false]) then {
        player setVariable ["ACM_circulation_CPR_Loop", false]; player setVariable ["ACM_circulation_CPR_Cancel", true];
    };
    if (missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]) then {ACM_core_ContinuousAction_Active = false};
    [{!(player getVariable ["ACM_circulation_isPerformingCPR", false])}, 6] call SYN_wait
};
// the ventilator: connect, power button, weight, mode, interface, start
SYN_fVentAttach = {
    params ["_l"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    [player, _p] call ACME_fnc_ventConnectPatient;
    [{(_this select 0) getVariable ["ACME_vent_onPatient", false]}, 8, [_p]] call SYN_wait
};
SYN_fVentPanel = {
    params ["_l"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    if (isNull (uiNamespace getVariable ["ACME_vent_dlg", displayNull])) then {[_p] call ACME_fnc_ventPanelOpen};
    [{!isNull (uiNamespace getVariable ["ACME_vent_dlg", displayNull])}, 4] call SYN_wait
};
SYN_fVentStart = {
    params ["_l"];
    private _p = [_l] call SYN_cas_;
    if !([_l] call SYN_fVentPanel) exitWith {"no panel"};
    sleep 0.5;
    if !(uiNamespace getVariable ["ACME_vent_powered", false]) then {["power"] call ACME_fnc_ventFlip};
    if !([{(uiNamespace getVariable ["ACME_vent_screen", ""]) in ["weight", "live"]}, 22] call SYN_wait) exitWith {
        private _s = uiNamespace getVariable ["ACME_vent_screen", ""]; closeDialog 0; "stayed on screen " + _s};
    private _n = 0;
    while {!(_p getVariable ["ACME_vent_connected", false]) && {_n < 8}} do {
        _n = _n + 1;
        // (the 70 kg row is the only one the machine takes; the first row on the screens after it)
        uiNamespace setVariable ["ACME_vent_selIdx", [0, 6] select ((uiNamespace getVariable ["ACME_vent_screen", ""]) == "weight")];
        ["confirm"] call ACME_fnc_ventPanelNavClick;
        sleep 0.4;
    };
    private _s = uiNamespace getVariable ["ACME_vent_screen", ""];
    closeDialog 0;
    if (_p getVariable ["ACME_vent_connected", false]) then {true} else {"stayed on screen " + _s}
};
SYN_fDial = {
    // turns the breath rate dial on the live screen, _n clicks
    params ["_l", "_dir", "_n"];
    private _p = [_l] call SYN_cas_;
    uiNamespace setVariable ["ACME_vent_selIdx", 0];
    for "_i" from 1 to _n do {[_dir] call ACME_fnc_ventPanelLiveEdit; sleep 0.05};
    _p getVariable ["ACME_vent_bpm", -1]
};
SYN_fClose = {if (dialog) then {closeDialog 0}; true};
SYN_fValue = {
    // this machine's own copy of a variable
    params ["_l", "_n"];
    [([_l] call SYN_cas_) getVariable _n] call SYN_canon
};
SYN_fValueOf = {params ["_n"]; private _v = player getVariable [_n, "#nil"]; _v};
SYN_fMonitor = {
    params ["_l"];
    [_l] call SYN_fNear;
    private _p = [_l] call SYN_cas_;
    [player, _p, "pro", "setup", true] call ACME_fnc_equipmentMonitorAction;
    [{private _d = (_this select 0) getVariable ["ACME_eq_pro", objNull]; !isNull _d && {!(_d getVariable ["ACME_eq_busy", false])}}, 20, [_p]] call SYN_wait
};
// this player becomes a casualty himself
SYN_fDown = {
    params ["_l"];
    player allowDamage true;
    [player, true, 1e6, true] call ace_medical_fnc_setUnconscious;
    [player, 0.3, "leftleg", "stab"] call ace_medical_fnc_addDamageToUnit;
    sleep 3;
    player getVariable ["ACE_isUnconscious", false]
};
SYN_fUp = {
    // wakes, and gets up himself if he is still kept lying
    {if (([_x, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState) == "Unconscious") then {[_x, ace_medical_STATE_MACHINE, "Unconscious", "Injured", {[_this, false] call ace_medical_status_fnc_setUnconsciousState}, "test"] call CBA_statemachine_fnc_manualTransition} else {[_x, false] call ace_medical_status_fnc_setUnconsciousState}} forEach [player];
    sleep 2.5;
    private _lay = player getVariable ["ACM_core_Lying_State", false];
    if (_lay) then {[player, true] call ACM_core_fnc_getUp; sleep 3};
    format ["unconscious %1, was kept lying %2, now %3", player getVariable ["ACE_isUnconscious", false], _lay, animationState player]
};
SYN_fDie = {
    // dies and comes back: returns the new body
    private _old = player;
    [player, "SYN test"] call ace_medical_status_fnc_setDead;
    private _ok = [{alive player && {player isNotEqualTo (_this select 0)}}, 20, [_old]] call SYN_wait;
    if (!_ok) exitWith {"no new body"};
    disableUserInput true;
    player allowDamage false;
    player setPosATL [4002, 3996, 0];
    MPX_helperUnit = player; publicVariable "MPX_helperUnit";
    [] call SYN_fKit;
    true
};
