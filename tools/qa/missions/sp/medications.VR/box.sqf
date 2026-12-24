// The Narc Box, driven through its own button code.
// The plunger follows the mouse, so the drawn amount is set by the test. Everything else is the code the buttons run.
MED_boxOpen = {
    params ["_u", ["_part", "leftarm"]];
    call MED_noDialog;
    [_u] call MED_goto;
    isNil {[player, _u, _part, "ACME_SyringeKit_DrawPatient"] call ace_medical_treatment_fnc_treatment};
    private _ok = [{!isNull (findDisplay 84000) && {((findDisplay 84000) getVariable ["ACME_SK_CloseEpoch", -1]) >= 0}
        && {(uiNamespace getVariable ["ACME_SK_WasteStage", ""]) == "compound"}}, 8] call MED_wait;
    uiSleep 0.1;
    _ok
};
MED_boxClose = {
    uiNamespace setVariable ["ACME_SK_suppressReturn", true];
    for "_i" from 1 to 12 do {if (dialog) then {closeDialog 0}; uiSleep 0.05; if (!dialog && {_i > 3}) exitWith {};};
    uiNamespace setVariable ["ACME_SK_suppressReturn", false];
};
// Draw one drug into the open syringe. Returns [done, text].
MED_boxDraw = {
    disableSerialization;
    params ["_med", "_ml"];
    private _d = findDisplay 84000;
    if (isNull _d) exitWith {[false, "the Narc Box is closed"]};
    private _list = _d displayCtrl 84006;
    private _row = -1;
    for "_i" from 0 to ((lbSize _list) - 1) do {if ((_list lbData _i) == _med) exitWith {_row = _i}};
    if (_row < 0) exitWith {[false, format ["%1 is not in the list of %2 rows", _med, lbSize _list]]};
    private _before = count (uiNamespace getVariable ["ACME_SK_CompoundComponents", []]);
    private _limit = 0;
    isNil {
        if ((lbCurSel _list) != _row) then {_list lbSetCurSel _row};
        if ((missionNamespace getVariable ["ACM_circulation_SyringeDraw_Medication", ""]) != _med
            || {(["limit", _med, 0, _d] call ACME_fnc_vialSession) <= 0}) then {[_list, _row] call ACME_fnc_skMedicationSelect};
        // one click opens one vial; a bigger dose needs more clicks on the same drug
        private _have = 0;
        {if ((_x select 0) == _med) then {_have = _have + (_x select 1)}} forEach (uiNamespace getVariable ["ACME_SK_CompoundComponents", []]);
        _limit = ["limit", _med, _have, _d] call ACME_fnc_vialSession;
        for "_i" from 1 to 12 do {
            if (_limit >= _have + _ml - 0.0005) exitWith {};
            ["select", _med, _limit, _d] call ACME_fnc_vialSession;
            _limit = ["limit", _med, _have, _d] call ACME_fnc_vialSession;
        };
        private _floor = uiNamespace getVariable ["ACME_SK_WasteFloorMl", 0];
        uiNamespace setVariable ["ACME_SK_WasteFill", _floor + _ml];
        ACM_circulation_SyringeDraw_DrawnAmount = _floor + _ml;
        call ACME_fnc_skCompoundDraw;
    };
    private _now = uiNamespace getVariable ["ACME_SK_CompoundComponents", []];
    [count _now == _before + 1 && {(_now select _before) isEqualTo [_med, _ml] || {[(_now select _before) select 1, _ml, 0.01] call MED_near}}, format ["asked %1 mL, open vials allow %2 mL, in the syringe %3", _ml, _limit, _now]]
};
// The Save button. Returns the id of the new syringe, or "".
MED_boxSave = {
    private _ids = ([player] call ACME_fnc_skStoreEnsureIds) apply {_x param [11, ""]};
    isNil {call ACME_fnc_skCompoundSave};
    private _id = "";
    [{
        private _new = ([player] call ACME_fnc_skStoreEnsureIds) select {!((_x param [11, ""]) in _ids) && {(_x param [11, ""]) != ""}};
        if (_new isNotEqualTo []) then {_id = (_new select 0) select 11};
        _id != ""
    }, 2] call MED_wait;
    _id
};
// Prepare syringes in one session: rows [[ [drug, mL], ... ], ...]. Returns the ids; "" where it failed.
MED_boxPrepare = {
    params ["_u", "_syringes"];
    private _out = [];
    if !([_u] call MED_boxOpen) exitWith {["Narc Box opens", false, "display 84000 did not become ready in 8 s"] call MED_check; _syringes apply {""}};
    {
        private _all = true; private _txt = [];
        {
            private _r = _x call MED_boxDraw;
            if !(_r select 0) then {_all = false; _txt pushBack (_r select 1)};
            uiSleep 0.03;
        } forEach _x;
        private _id = if (_all) then {call MED_boxSave} else {""};
        if (_id == "") then {
            [format ["%1 Narc Box prepares %2", MED_id, _x], false, format ["%1", _txt]] call MED_check;
            // empty the syringe again so the next one starts clean
            call MED_boxClose; [_u] call MED_boxOpen;
        };
        _out pushBack _id;
        uiSleep 0.05;
    } forEach _syringes;
    call MED_boxClose;
    _out
};
MED_boxReady = {
    private _d = findDisplay 84000;
    !isNull _d && {(uiNamespace getVariable ["ACME_SK_View", ""]) == "body"} && {diag_tickTime >= (_d getVariable ["ACME_SK_LayoutBusyUntil", 0])}
        && {!(uiNamespace getVariable ["ACME_SK_CarouselBusy", false])} && {!(uiNamespace getVariable ["ACME_SK_InjectionBusy", false])}
};
MED_boxBody = {
    if ((uiNamespace getVariable ["ACME_SK_View", ""]) != "body") then {isNil {["right"] call ACME_fnc_skPageNavigate}};
    [MED_boxReady, 4] call MED_wait
};
// The click field of one site. Route "im" or "vascular"; site -1 is the bone line.
MED_boxSite = {
    disableSerialization;
    params ["_route", "_part", "_site"];
    private _d = findDisplay 84000; private _idc = -1;
    if (_route == "im") then {
        {if ((_x select 0) == _part) exitWith {_idc = _x select 2}} forEach (call ACME_fnc_skIMGeometry);
    } else {
        {if ((_x select 1) == _part && {(_x select 2) == _site}) exitWith {_idc = _x select 4}} forEach (call ACME_fnc_skSiteGeometry);
    };
    if (_idc < 0) exitWith {false};
    [MED_boxReady, 4] call MED_wait;
    isNil {call ACME_fnc_skBuildHotspots};
    private _shown = [{ctrlShown (_d displayCtrl _idc) && {call MED_boxReady}}, 2] call MED_wait;
    if (!_shown) exitWith {false};
    isNil {[_d displayCtrl _idc] call ACME_fnc_skSiteClick};
    true
};
// Give one prepared syringe. Returns [pushed, text]. _cancel: real seconds after which the box is closed in the middle of the push.
MED_boxInject = {
    params ["_u", "_id", "_route", "_part", ["_site", 1], ["_sec", ""], ["_cancel", -1]];
    if !([_u, _part] call MED_boxOpen) exitWith {[false, "the Narc Box did not open"]};
    if !(call MED_boxBody) exitWith {call MED_boxClose; [false, "the Body Map did not open"]};
    private _store = [player] call ACME_fnc_skStoreEnsureIds;
    if ((_store findIf {(_x param [11, ""]) == _id}) < 0) exitWith {call MED_boxClose; [false, "the syringe is not in the store"]};
    isNil {
        [_id, _store] call ACME_fnc_skSelectStored;
        if ((uiNamespace getVariable ["ACME_SK_SelFlush", ""]) != "") then {[(findDisplay 84000) displayCtrl 84159] call ACME_fnc_skToggleFlush};
        if ((uiNamespace getVariable ["ACME_SK_Route", "vascular"]) != _route) then {call ACME_fnc_skToggleRoute};
    };
    private _click = [_route, _part, _site] call MED_boxSite;
    private _pend = uiNamespace getVariable ["ACME_SK_PendingInjection", []];
    if (!_click || {count _pend < 3}) exitWith {call MED_boxClose; [false, format ["the site was not taken: click field shown %1, pending %2", _click, _pend]]};
    if (_sec != "") then {
        private _edit = (findDisplay 84000) displayCtrl 84831;
        _edit setVariable ["ACME_SK_GhostActive", false];
        _edit ctrlSetText _sec;
    };
    isNil {[_id, [player] call ACME_fnc_skStoreEnsureIds] call ACME_fnc_skSelectStored; call ACME_fnc_skBodyActionClick};
    if (_cancel >= 0) exitWith {uiSleep _cancel; call MED_boxClose; uiSleep 0.3; [true, "closed in the middle of the push"]};
    private _gone = [{(([player] call ACME_fnc_skStoreEnsureIds) findIf {(_x param [11, ""]) == _id}) < 0}, 10 + (parseNumber _sec)] call MED_wait;
    uiSleep 0.1;
    [_gone, format ["syringe left the store %1", _gone]]
};
// Arm a flush in the open box and click the site. Returns how many flushes were used.
MED_boxFlush = {
    params ["_part", ["_site", 1]];
    [MED_boxReady, 4] call MED_wait;
    private _s0 = [player, "ACME_SalineFlush_10"] call MED_stock;
    isNil {if ((uiNamespace getVariable ["ACME_SK_SelFlush", ""]) == "") then {[(findDisplay 84000) displayCtrl 84159] call ACME_fnc_skToggleFlush}};
    private _armed = uiNamespace getVariable ["ACME_SK_SelFlush", ""];
    private _click = ["vascular", _part, _site] call MED_boxSite;
    [{([player, "ACME_SalineFlush_10"] call MED_stock) < _s0}, 1.5] call MED_wait;
    isNil {if ((uiNamespace getVariable ["ACME_SK_SelFlush", ""]) != "") then {[(findDisplay 84000) displayCtrl 84159] call ACME_fnc_skToggleFlush}};
    if (_armed == "" || {!_click}) then {["Narc Box flush", format ["armed '%1', site clicked %2", _armed, _click]] call MED_info};
    _s0 - ([player, "ACME_SalineFlush_10"] call MED_stock)
};
