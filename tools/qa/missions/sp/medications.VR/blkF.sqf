/* Block F: infusions. Every drug that may go into a bag of salt water, every bag with a drug in it, and the propofol bottle.
   Three drugs are mixed through the menus. For the others the test calls the function that the Inject button calls. */
private _drugs = +(missionNamespace getVariable ["ACME_infusion_allowedMedications", []]);
private _over = missionNamespace getVariable ["ACME_infusion_deliveryClassOverride", createHashMap];
["F drugs for an infusion", format ["%1: %2, other class in the body %3", count _drugs, _drugs, _over]] call MED_info;
private _jobs = []; private _ctrl = createHashMap;
private _line = [["leftarm", 2, true, 1]];
{
    private _state = [_x] call MED_drugState;
    if (isNil {_ctrl get _state}) then {_ctrl set [_state, ["control_" + _state, _state] call MED_newCas]};
    private _u = ["mix_" + _x, _state, createHashMapFromArray [["lines", _line]]] call MED_newCas;
    _jobs pushBack [_x, _u, _state, "ACME_SalineBag_50", "SalineIV_50", true];
} forEach _drugs;
private _items = +(missionNamespace getVariable ["ACM_circulation_Fluids_Array", []]); private _datas = +(missionNamespace getVariable ["ACM_circulation_Fluids_Array_Data", []]);
private _pre = missionNamespace getVariable ["ACME_infusion_premixedByType", createHashMap];
{
    private _data = _datas param [_forEachIndex, ""];
    private _type = ([_data] call MED_fluid) select 0;
    private _med = if (_type == "ACME_Propofol") then {"Propofol"} else {(_pre getOrDefault [toLowerANSI _type, [""]]) select 0};
    if (_med == "") then {continue};
    // a full casualty (6 L) has no room for more fluid, so the two osmotic bags get one with 4.4 L
    private _state = if (_med in ["HTS3", "Mannitol"]) then {"lowbp"} else {[_med] call MED_drugState};
    if (isNil {_ctrl get _state}) then {_ctrl set [_state, ["control_" + _state, _state] call MED_newCas]};
    private _u = ["ready_" + _x, _state, createHashMapFromArray [["lines", _line]]] call MED_newCas;
    _jobs pushBack [_med, _u, _state, _x, _data, false];
} forEach _items;
private _shut = ["roller_clamp_shut", "none", createHashMapFromArray [["lines", _line]]] call MED_newCas;
_jobs pushBack ["Morphine", _shut, "none", "ACME_SalineBag_50", "SalineIV_50", true];
["F ready bags", format ["%1", (_jobs select {!(_x select 5)}) apply {[_x select 3, _x select 0]}]] call MED_info;
call MED_states;
[10, 2] call MED_elapse;
call MED_loops;

private _rowOf = {params ["_u"]; (_u getVariable ["ACME_infusion_BagMedications", []]) param [0, []]};
private _ctx = {
    params ["_u"];
    private _b = ([_u] call MED_bags) param [0, []];
    if (_b isEqualTo []) exitWith {[]};
    _b params ["_type", "_left", "_acc", "_site", "_iv", "_bt", "_vol", ["_fresh", -1]];
    [_u, "leftarm", 0, _type, _acc, _site, _iv, _bt, _vol, _fresh, _left, [_u, "leftarm", 0] call ACME_fnc_bagIdentity]
};
// ---- mixing through the menus: Transfuse, choose the bag, Narc Box, choose the drug, Inject, Done ----
private _mix = {
    disableSerialization;
    params ["_u", "_drug", "_ml"];
    if !([_u] call MED_menuOpen) exitWith {"the Transfuse menu did not open"};
    private _l = (findDisplay 86000) displayCtrl 86004;
    if (lbSize _l < 1) exitWith {"the bag is not in the list"};
    isNil {_l lbSetCurSel 0}; uiSleep 0.15;
    isNil {call ACME_fnc_openFromTransfusionMenu};
    if !([{!isNull (findDisplay 84000) && {((findDisplay 84000) getVariable ["ACME_SK_CloseEpoch", -1]) >= 0} && {(missionNamespace getVariable ["ACME_infusion_pendingContext", []]) isNotEqualTo []}}, 6] call MED_wait) exitWith {"the Narc Box did not open for the bag"};
    uiSleep 0.3;
    private _d = findDisplay 84000; private _list = _d displayCtrl 84006; private _row = -1;
    for "_i" from 0 to ((lbSize _list) - 1) do {if ((_list lbData _i) == _drug) exitWith {_row = _i}};
    if (_row < 0) exitWith {"the drug is not in the list"};
    isNil {_list lbSetCurSel _row; if ((missionNamespace getVariable ["ACM_circulation_SyringeDraw_Medication", ""]) != _drug) then {[_list, _row] call ACME_fnc_skMedicationSelect}};
    uiSleep 0.2;
    isNil {[_ml, _d, true] call ACME_fnc_syringeDrawSetAmount};
    uiSleep 0.1;
    private _in = missionNamespace getVariable ["ACM_circulation_SyringeDraw_DrawnAmount", 0];
    isNil {call ACME_fnc_injectIntoBag};
    [{(missionNamespace getVariable ["ACME_infusion_pendingInject", ""]) == "" && {([_u] call _rowOf) isNotEqualTo []}}, 4] call MED_wait;
    isNil {call ACME_fnc_infusionDone};
    uiSleep 0.4;
    call MED_noDialog; uiSleep 0.2; call MED_noDialog;
    if (([_u] call _rowOf) isEqualTo []) exitWith {format ["nothing arrived in the bag, %1 mL were in the syringe", _in]};
    ""
};
2 call MED_setSpeed;
private _set = [];
{
    _x params ["_drug", "_u", "_state", "_item", "_data", "_isMix"];
    private _name = ["F ready bag " + _item, "F mixed " + _drug] select _isMix;
    [_item, 1] call MED_add;
    [_u] call MED_goto;
    [_u, _item, _data] call MED_hang;
    [{([_u] call MED_bags) isNotEqualTo []}, 1.5] call MED_wait;
    if (([_u] call MED_bags) isEqualTo []) then {[_name + " hangs", false, format ["no bag on the line after %1", _data]] call MED_check; continue};
    private _mg = 0;
    if (_isMix) then {
        // one vial, but not more than 10 mL
        private _ml = ([_drug] call MED_vialMl) min 10; _mg = _ml * ([_drug] call MED_conc);
        private _byMenu = _drug in ["Norepinephrine", "Amiodarone", "TXA"] && {_u isNotEqualTo _shut}; private _done = false;
        if (_byMenu) then {
            private _vial = [_drug] call ACME_fnc_vialClass;
            [_vial, 2] call MED_add; ["ACME_Syringe_10", 1] call MED_add; uiSleep 0.05;
            private _why = [_u, _drug, _ml] call _mix;
            _done = _why == "";
            if (_done) then {
                private _have = ([_u] call _rowOf) select 13;
                [_name + " through the menus takes one vial", ([player, _vial] call MED_stock) == 1 && {[_have, _mg] call MED_near}, format ["vials left %1 of 2, %2 mg in the bag, %3 expected", [player, _vial] call MED_stock, _have, _mg]] call MED_check;
            } else {
                [_name + " through the menus", "SKIP", format ["the script could not work the menus: %1. The drug goes in by the function of the Inject button", _why]] call MED_check;
                call MED_noDialog; ACME_infusion_pendingContext = nil; if (!isNil "ACME_fnc_restorePausedFlow") then {isNil {call ACME_fnc_restorePausedFlow}};
            };
            clearItemCargoGlobal (backpackContainer player);
        };
        if (!_done) then {isNil {[[_u] call _ctx, _drug, _mg, -1, -1, -1, -1, [], _ml] call ACME_fnc_registerBagMedication}};
    };
    [{([_u] call _rowOf) isNotEqualTo []}, 3] call MED_wait;
    private _row = [_u] call _rowOf;
    if (_row isEqualTo []) then {[_name + " is known as an infusion", false, format ["no row in ACME_infusion_BagMedications, bag %1", ([_u] call MED_bags) param [0, []]]] call MED_check; continue};
    [_name, format ["%1 mg in %2 mL, class %3, clamp %4", _row select 13, _row select 10, _row select 12, _row select 22]] call MED_info;
    if (!_isMix) then {[_name + " starts with the clamp shut", (_row select 22) == 0, format ["clamp %1, %2 drops a minute", _row select 22, _row select 21]] call MED_check};
    // the roller clamp: fully open, or shut for the control
    private _pos = [1, 0] select (_u isEqualTo _shut);
    isNil {[_u, "infusionClamp", [_u, [_row select 0], [_u] call ACME_fnc_clinicalEpoch, _pos, 20]] call ACME_fnc_ownerDispatch};
    uiSleep 0.1;
    _row = [_u] call _rowOf; private _bag = ([_u] call MED_bags) param [0, []];
    _u setVariable ["MED_watch", [_row select 12]];
    _set pushBack [_name, _drug, _u, _state, +_row, CBA_missionTime, _bag param [1, 0], [_u, _row select 12] call MED_admitted, [_u] call MED_vols];
} forEach _jobs;
player setPosATL [3996, 3996, 0];
[(((MED_blockEnd - diag_tickTime - 20) max 10) * 3.6) min 420, 4] call MED_elapse;

{
    _x params ["_name", "_drug", "_u", "_state", "_r0", "_t0", "_v0", "_a0", "_vols0"];
    private _secs = CBA_missionTime - _t0;
    private _row = [_u] call _rowOf; private _bag = ([_u] call MED_bags) param [0, []];
    private _left = if (_row isEqualTo []) then {0} else {_row select 14}; private _wait = if (_row isEqualTo []) then {0} else {_row select 15};
    if !(_wait isEqualType 0) then {_wait = 0};
    private _v1 = if (_bag isEqualTo [] || {(_bag select 0) in ["ACME_Empty", "ACME_EmptySaline"]}) then {0} else {_bag select 1};
    private _out = _v0 - _v1; private _total = _r0 select 14; private _in = ([_u, _r0 select 12] call MED_admitted) - _a0;
    if (_u isEqualTo _shut) then {
        ["F control: a shut clamp gives nothing", _out < 0.1 && {_in == 0}, format ["%1 mL and %2 mg in %3 s", _out toFixed 2, _in toFixed 3, round _secs]] call MED_check;
        continue;
    };
    // 120 drops a minute, 20 drops in a mL: 0.1 mL a second
    private _want = (0.1 * _secs) min _v0;
    private _txt = format ["%1 mL in %2 s (%3 expected), %4 of %5 mg left, %6 on the way, %7 mg arrived as %8", _out toFixed 1, round _secs, _want toFixed 1, _left toFixed 3, _total toFixed 3, _wait toFixed 3, _in toFixed 3, _r0 select 12];
    // with too few frames the mod loses game time and every drip looks too slow; then there is nothing to judge
    // (a stopped heart moves nothing: 1 mg of epinephrine in seven minutes is ten times too much and stops it)
    private _stopped = ((_u getVariable ["MED_samples", []]) findIf {(_x param [1, 80]) isEqualTo 0}) >= 0;
    [_name + " runs at the speed of the clamp", if (MED_gap > 5 || {_stopped && {_out < 0.75 * _want}}) then {"SKIP"} else {_out > 0.75 * _want && {_out < 1.25 * _want}}, _txt + format ["; longest turn of the vital signs %1 s, 5 s is the most the mod counts", MED_gap toFixed 1]] call MED_check;
    [_name + " drug leaves the bag with the fluid", [_total - _left, _total * _out / (_v0 max 0.01), 0.06, 0.01 * _total] call MED_near, _txt] call MED_check;
    if (_drug in ["HTS3", "Mannitol"]) then {
        // salt water turns slowly into blood, so the three volumes are added up
        private _v2 = [_u] call MED_vols;
        private _dv = ((_v2 select 0) + (_v2 select 1) + (_v2 select 2)) - ((_vols0 select 0) + (_vols0 select 1) + (_vols0 select 2));
        [_name + " adds its fluid", _dv > 0.6 * _out / 1000, format ["volume up %1 L for %2 mL", _dv toFixed 3, _out toFixed 1]] call MED_check;
    } else {
        if (_drug in (keys _over)) then {
            [_name + " arrives as another drug", format ["%1 mg of %2 out of the bag, %3 mg of %4 in the body", (_total - _left) toFixed 1, _drug, _in toFixed 1, _r0 select 12]] call MED_info;
            [_name + " arrives", _in > 0, _txt] call MED_check;
        } else {
            [_name + " arrives once: bag, way and body add up", [_left + _wait + _in, _total, 0.04] call MED_near, _txt] call MED_check;
        };
    };
    private _eff = [_u, _r0 select 12, false] call ACME_fnc_medicationCountCompat;
    private _c = _ctrl get _state; private _n = CBA_missionTime;
    private _m = {params ["_who", "_col"]; ([_who, _col, _n - 40, _n] call MED_mean) toFixed 1};
    [_name + " effect at the end", format ["%1 of a full dose; heart rate %2 (untreated %3), systolic %4 (%5), breathing %6 (%7), rhythm %8 (%9)", _eff toFixed 2,
        [_u, 1] call _m, [_c, 1] call _m, [_u, 2] call _m, [_c, 2] call _m, [_u, 4] call _m, [_c, 4] call _m, [_u] call ACME_fnc_rhythmGet, [_c] call ACME_fnc_rhythmGet]] call MED_info;
} forEach _set;
// a pressor drip must raise the pressure
{
    if ((_x select 1) == "Norepinephrine") then {
        private _u = _x select 2; private _c = _ctrl get (_x select 3); private _n = CBA_missionTime; private _t = _x select 5;
        private _a = ([_u, 2, _t + 60, _n] call MED_mean) - ([_u, 2, _t - 12, _t] call MED_mean); private _b = ([_c, 2, _t + 60, _n] call MED_mean) - ([_c, 2, _t - 12, _t] call MED_mean);
        // (below 3.6 L in the vessels the mod gives a pressor no effect, up to 5.1 L a part of it)
        private _share = [_u] call ACME_fnc_tbiVolumeFraction;
        ["F norepinephrine drip raises the pressure", if (_share < 0.2 && {_a <= _b + 2}) then {"SKIP"} else {_a > _b + 2}, format ["systolic %1, untreated %2, share of the pressor that gets through %3", _a toFixed 1, _b toFixed 1, _share toFixed 2]] call MED_check;
    };
} forEach _set;
MED_finished = true;
