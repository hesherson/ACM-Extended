/* Block H: blood of the wrong type, tricks with bags, drugs that must not meet, and the drugs that reverse others. */
private _names = ["O+", "O-", "A+", "A-", "B+", "B-", "AB+", "AB-"];
// ---- the table of blood types, all 64 pairs, against the rule: the donor may not bring what the recipient lacks ----
private _has = {params ["_i"]; [_i in [2, 3, 6, 7], _i in [4, 5, 6, 7], _i mod 2 == 0]};
private _bad = [];
for "_r" from 0 to 7 do {
    for "_d" from 0 to 7 do {
        private _a = [_r] call _has; private _b = [_d] call _has;
        private _want = ([0, 1, 2] findIf {(_b select _x) && {!(_a select _x)}}) < 0;
        if (([_r, _d] call ACM_circulation_fnc_isBloodTypeCompatible) isNotEqualTo _want) then {_bad pushBack [_names select _r, _names select _d, _want]};
    };
};
["H blood types: all 64 pairs follow the rule", _bad isEqualTo [], format ["wrong pairs [recipient, donor, should fit]: %1", _bad]] call MED_check;
// ---- drugs the config calls incompatible ----
private _inc = (("true" configClasses (configFile >> "ACM_Medication" >> "Medications")) apply {[configName _x, getArray (_x >> "incompatibleMedication")]}) select {(_x select 1) isNotEqualTo []};
["H pairs the config calls incompatible", format ["%1", _inc]] call MED_info;

private _line = [["leftarm", 2, true, 1]];
private _u = createHashMap;
{
    _x params ["_key", "_state", ["_bt", 0], ["_lines", _line]];
    _u set [_key, [_key, _state, createHashMapFromArray [["lines", _lines], ["blood", _bt]]] call MED_newCas];
} forEach [
    ["control", "none"], ["control_lowvol", "lowvol"], ["A_into_O", "lowvol", 0], ["Rh_plus_into_minus", "lowvol", 3], ["right_blood", "lowvol", 0], ["wrong_blood_stopped", "lowvol", 0],
    ["push_into_blood", "pain"], ["stale_row", "none"], ["bag_stopped", "none"], ["bag_two_clicks", "none"], ["bag_no_line", "none", 0, []],
    ["opioid_then_naloxone", "pain"], ["naloxone_then_opioid", "pain"], ["opioid_only", "pain"],
    ["rocuronium_only", "none"], ["rocuronium_then_sugammadex", "none"], ["sugammadex_then_rocuronium", "none"],
    ["mixed_syringe", "lowca"], ["fentanyl_midazolam", "none"], ["fentanyl_only", "none"],
    ["leak_norepinephrine", "none"], ["leak_norepinephrine_2", "none"], ["leak_calcium", "none"]
];
call MED_states;
{if ((_x getVariable "MED_state") == "lowvol") then {[_x, 4.4] call MED_blood}} forEach MED_cas;
{_x setVariable ["MED_vars", ["ACM_circulation_HemolyticReaction_Volume", "ACM_circulation_HemolyticReaction_Severity"]]} forEach [_u get "A_into_O", _u get "Rh_plus_into_minus", _u get "right_blood", _u get "wrong_blood_stopped"];
{_x setVariable ["MED_vars", ["ACME_roc_paralyzed", "ACME_sug_reversalEffective", "ACME_sug_spent"]]} forEach [_u get "rocuronium_only", _u get "rocuronium_then_sugammadex", _u get "sugammadex_then_rocuronium"];
[8, 3] call MED_elapse;
call MED_loops;
// (what a stopped treatment gives back can go into his uniform or vest)
private _empty = {{clearItemCargoGlobal _x; clearMagazineCargoGlobal _x} forEach ([uniformContainer player, vestContainer player, backpackContainer player] select {!isNull _x}); [player, []] call ACME_fnc_narcStoreCommit};

// ---- wrong and right blood ----
// (the reaction wears off again: the worst of it is what counts)
MED_hCas = [_u get "A_into_O", _u get "Rh_plus_into_minus", _u get "right_blood", _u get "wrong_blood_stopped"];
[] spawn {
    while {!MED_finished} do {
        {_x setVariable ["MED_worst", [((_x getVariable ["MED_worst", [0, 0]]) select 0) max (_x getVariable ["ACM_circulation_HemolyticReaction_Volume", 0]), ((_x getVariable ["MED_worst", [0, 0]]) select 1) max (_x getVariable ["ACM_circulation_HemolyticReaction_Severity", 0])]]} forEach MED_hCas;
        uiSleep 0.2;
    };
};
private _t0 = CBA_missionTime;
{
    _x params ["_key", "_item", "_data"];
    [_item, 1] call MED_add; [_u get _key] call MED_goto; [_u get _key, _item, _data] call MED_hang;
    [{([_u get _key] call MED_bags) isNotEqualTo []}, 1] call MED_wait;
} forEach [["A_into_O", "ACME_BloodBag_A_500", "BloodBag_A_500"], ["Rh_plus_into_minus", "ACME_BloodBag_A_500", "BloodBag_A_500"], ["right_blood", "ACME_BloodBag_ON_500", "BloodBag_ON_500"], ["wrong_blood_stopped", "ACME_BloodBag_A_500", "BloodBag_A_500"], ["push_into_blood", "ACME_BloodBag_ON_500", "BloodBag_ON_500"]];

// ---- a drug pushed into the line in which blood runs ----
call _empty;
private _p = _u get "push_into_blood";
["ACME_Syringe_3_Morphine", 1, 200] call MED_add; uiSleep 0.05;
private _s0 = ["Morphine", 3] call MED_syringes;
private _r = [_p, "leftarm", "Morphine_3_IV"] call MED_treat; uiSleep 0.6;
["H a push into a line with blood is refused and the syringe comes back", ([_p, "Morphine_IV"] call MED_admitted) == 0 && {(["Morphine", 3] call MED_syringes) == _s0}, format ["offered %1, syringes %2 to %3, %4 mg given", _r select 0, _s0, ["Morphine", 3] call MED_syringes, [_p, "Morphine_IV"] call MED_admitted]] call MED_check;

// ---- tricks with the Add Bag button ----
call _empty; _p = _u get "stale_row";
["ACE_salineIV_250", 1] call MED_add; uiSleep 0.05;
if ([_p] call MED_menuOpen) then {
    private _row = ["ACE_salineIV_250"] call MED_menuSelect;
    // the bag leaves the medic's hands (dropped, or taken by a second medic) while its row is still on the screen
    clearItemCargoGlobal (backpackContainer player);
    private _bar = [] call MED_menuAdd; uiSleep 0.6;
    ["H a bag that is gone cannot be hung from its old row", _row >= 0 && {([_p] call MED_bags) isEqualTo []}, format ["row %1, bar seen %2, bags on the line %3", _row, _bar, ([_p] call MED_bags) apply {[_x select 0, round (_x select 1)]}]] call MED_check;
    call MED_noDialog;
    // the same, stopped half way: no bag may appear in the medic's hands
    ["ACE_salineIV_250", 1] call MED_add; uiSleep 0.05;
    _p = _u get "bag_stopped";
    if ([_p] call MED_menuOpen) then {
        ["ACE_salineIV_250"] call MED_menuSelect; clearItemCargoGlobal (backpackContainer player);
        [1.5] call MED_menuAdd; uiSleep 0.4;
        ["H stopping it does not make a new bag", ([player, "ACE_salineIV_250"] call MED_stock) == 0, format ["bags in the backpack %1, 0 expected", [player, "ACE_salineIV_250"] call MED_stock]] call MED_check;
        call MED_noDialog;
    };
} else {["H a bag that is gone cannot be hung from its old row", "SKIP", "the Transfuse menu did not open"] call MED_check};
call _empty; _p = _u get "bag_stopped";
["ACE_salineIV_250", 1] call MED_add; uiSleep 0.05;
if ([_p] call MED_menuOpen) then {
    ["ACE_salineIV_250"] call MED_menuSelect;
    private _n0 = count ([_p] call MED_bags);
    private _bar = [1.5] call MED_menuAdd; uiSleep 0.4;
    ["H hanging a bag, stopped half way: the bag comes back and does not hang", _bar && {([player, "ACE_salineIV_250"] call MED_stock) == 1} && {count ([_p] call MED_bags) == _n0}, format ["bar seen %1, in the backpack %2, new bags on the line %3", _bar, [player, "ACE_salineIV_250"] call MED_stock, (count ([_p] call MED_bags)) - _n0]] call MED_check;
} else {["H hanging a bag, stopped half way: the bag comes back and does not hang", "SKIP", "the Transfuse menu did not open"] call MED_check};
call MED_noDialog; call _empty; _p = _u get "bag_two_clicks";
["ACE_salineIV_250", 2] call MED_add; uiSleep 0.05;
if ([_p] call MED_menuOpen) then {
    ["ACE_salineIV_250"] call MED_menuSelect;
    isNil {[] call ACM_circulation_fnc_TransfusionMenu_AddBag; [] call ACM_circulation_fnc_TransfusionMenu_AddBag};
    uiSleep 0.3; [{!(call MED_bar)}, 12] call MED_wait; uiSleep 0.8;
    private _hung = count ([_p] call MED_bags); private _left = [player, "ACE_salineIV_250"] call MED_stock;
    ["H two clicks on Add Bag: one bag hung, one bag used", _hung == 1 && {_left == 1}, format ["%1 on the line, %2 left of 2", _hung, _left]] call MED_check;
} else {["H two clicks on Add Bag: one bag hung, one bag used", "SKIP", "the Transfuse menu did not open"] call MED_check};
call MED_noDialog; call _empty; _p = _u get "bag_no_line";
["ACE_salineIV_250", 1] call MED_add; uiSleep 0.05;
if ([_p] call MED_menuOpen) then {
    ["ACE_salineIV_250"] call MED_menuSelect; [] call MED_menuAdd; uiSleep 0.3;
    ["H without a line no bag is hung and none is used", ([_p] call MED_bags) isEqualTo [] && {([player, "ACE_salineIV_250"] call MED_stock) == 1}, format ["bags on the arm %1, left %2", count ([_p] call MED_bags), [player, "ACE_salineIV_250"] call MED_stock]] call MED_check;
} else {
    // the menu entry itself asks for a line
    private _off = [player, _p, "leftarm", "OpenTransfusionMenu"] call ace_medical_treatment_fnc_canTreatCached;
    ["H without a line no bag is hung and none is used", !_off && {([_p] call MED_bags) isEqualTo []} && {([player, "ACE_salineIV_250"] call MED_stock) == 1}, format ["the Transfuse menu is offered %1, bags on the arm %2, left %3", _off, count ([_p] call MED_bags), [player, "ACE_salineIV_250"] call MED_stock]] call MED_check;
};
call MED_noDialog; call _empty;
// the wrong blood is taken off after a minute or so: the line is pulled with the bag on it
private _tStop = CBA_missionTime;
private _reacted = (_u get "wrong_blood_stopped") getVariable ["ACM_circulation_HemolyticReaction_Volume", 0];
[_u get "wrong_blood_stopped", "leftarm", 0] call MED_line; uiSleep 0.3;
["H the wrong blood is stopped", format ["after %1 s, %2 L had run in, bags left on the arm %3", round (_tStop - _t0), _reacted toFixed 3, count ([_u get "wrong_blood_stopped"] call MED_bags)]] call MED_info;

// ---- naloxone before and after the opioid ----
{
    _x params ["_key", "_steps"];
    private _c = _u get _key;
    {
        call _empty;
        if (_x == "opioid") then {["ACME_Syringe_3_Morphine", 1, 200] call MED_add; uiSleep 0.05; [_c, "leftarm", "Morphine_3_IV"] call MED_treat; [{([_c, "Morphine_IV"] call MED_admitted) >= 10}, 1.5] call MED_wait}
        else {["ACME_Spray_Naloxone", 1] call MED_add; uiSleep 0.05; [_c, "head", "Naloxone"] call MED_treat; [{([_c, "Naloxone"] call MED_admitted) >= 1}, 1.5] call MED_wait};
        _c setVariable ["MED_t_" + _x, CBA_missionTime];
    } forEach _steps;
} forEach [["opioid_only", ["opioid"]], ["opioid_then_naloxone", ["opioid"]], ["naloxone_then_opioid", ["naloxone", "opioid"]], ["opioid_then_naloxone", ["naloxone"]]];
[8, 2] call MED_elapse;
private _mor = {params ["_k"]; [_u get _k, "Morphine_IV", false] call ACME_fnc_medicationCountCompat};
["H control: morphine alone works", (["opioid_only"] call _mor) > 0.1, format ["effect %1", (["opioid_only"] call _mor) toFixed 2]] call MED_check;
["H naloxone after morphine takes it away", (["opioid_then_naloxone"] call _mor) < 0.01, format ["effect %1", (["opioid_then_naloxone"] call _mor) toFixed 2]] call MED_check;
["H naloxone before morphine", format ["effect of the morphine %1, without naloxone %2: the mod's naloxone clears what is there and does not hold back a later opioid", (["naloxone_then_opioid"] call _mor) toFixed 2, (["opioid_only"] call _mor) toFixed 2]] call MED_info;

// ---- the syringes of the Narc Box for the rest ----
call _empty;
private _plan = [
    ["roc1", [["Rocuronium", 8.3]]], ["roc2", [["Rocuronium", 8.3]]], ["roc3", [["Rocuronium", 8.3]]],
    ["sug1", [["Sugammadex", 6.7]]], ["sug2", [["Sugammadex", 6.7]]], ["sug3", [["Sugammadex", 6.7]]], ["sug4", [["Sugammadex", 6.7]]],
    ["mix", [["CalciumChloride", 5], ["Ceftriaxone", 5]]], ["fenmid", [["Fentanyl", 2], ["Midazolam", 5]]], ["fen", [["Fentanyl", 2]]],
    ["ne1", [["Norepinephrine", 4]]], ["ne2", [["Norepinephrine", 4]]], ["ca", [["CalciumChloride", 10]]], ["phe", [["Phentolamine", 1]]], ["hya", [["Hyaluronidase", 1]]]
];
private _need = createHashMap; {{_need set [_x select 0, (_need getOrDefault [_x select 0, 0]) + (_x select 1)]} forEach (_x select 1)} forEach _plan;
{[[_x] call ACME_fnc_vialClass, (ceil (_y / ([_x] call MED_vialMl))) + 1] call MED_add} forEach _need;
[count _plan] call MED_empties; ["ACME_SalineFlush_10", 6] call MED_add; uiSleep 0.1;
private _ids = [_u get "control", _plan apply {_x select 1}] call MED_boxPrepare;
private _id = createHashMap; {_id set [_x select 0, _ids select _forEachIndex]} forEach _plan;
["H Narc Box syringes prepared", !("" in _ids), format ["%1 of %2", {_x != ""} count _ids, count _ids]] call MED_check;
2 call MED_setSpeed;
private _give = {
    params ["_key", "_sy", ["_route", "vascular"], ["_part", "leftarm"], ["_flush", false]];
    private _i = _id getOrDefault [_sy, ""];
    if (_i == "") exitWith {false};
    private _r = [_u get _key, _i, _route, _part, 1] call MED_boxInject;
    if (_flush && {_r select 0}) then {[_part, 1] call MED_boxFlush};
    call MED_boxClose;
    (_u get _key) setVariable ["MED_t_" + _sy, CBA_missionTime];
    if !(_r select 0) then {[format ["H Narc Box gives %1 to %2", _sy, _key], false, _r select 1] call MED_check};
    _r select 0
};
["rocuronium_only", "roc1"] call _give; ["rocuronium_then_sugammadex", "roc2"] call _give;
["sugammadex_then_rocuronium", "sug1"] call _give; ["sugammadex_then_rocuronium", "sug2"] call _give; ["sugammadex_then_rocuronium", "roc3"] call _give;
[{((_u get "rocuronium_then_sugammadex") getVariable ["ACME_roc_paralyzed", false]) isEqualTo true}, 25] call MED_wait;
private _was = (_u get "rocuronium_then_sugammadex") getVariable ["ACME_roc_paralyzed", false];
["rocuronium_then_sugammadex", "sug3"] call _give; ["rocuronium_then_sugammadex", "sug4"] call _give;
private _tSug = CBA_missionTime;
// a syringe with two drugs that react with each other in real life
["mixed_syringe", "mix", "vascular", "leftarm", true] call _give;
_p = _u get "mixed_syringe";
[{([_p, "Ceftriaxone_IV"] call MED_admitted) > 0 && {([_p, "CalciumChloride_IV"] call MED_admitted) > 0}}, 2] call MED_wait;
["H calcium and ceftriaxone in one syringe: each dose arrives once", [[_p, "CalciumChloride_IV"] call MED_admitted, 500, 0.03] call MED_near && {[[_p, "Ceftriaxone_IV"] call MED_admitted, 500, 0.03] call MED_near}, format ["calcium chloride %1 mg, ceftriaxone %2 mg of 500 each. The mod lets them mix; no other effect is written in the source", [_p, "CalciumChloride_IV"] call MED_admitted, [_p, "Ceftriaxone_IV"] call MED_admitted]] call MED_check;
["fentanyl_midazolam", "fenmid"] call _give; ["fentanyl_only", "fen"] call _give;

// ---- a drug outside the vein, and its antidote ----
{[_u get _x, "ivCompromised", ["leftarm", 1, "set"]] call ACME_fnc_ownerDispatch} forEach ["leak_norepinephrine", "leak_norepinephrine_2", "leak_calcium"]; uiSleep 0.1;
["leak_norepinephrine", "ne1"] call _give; ["leak_norepinephrine_2", "ne2"] call _give; ["leak_calcium", "ca", "vascular", "leftarm", true] call _give;
private _harm = {params ["_c"]; private _k = ((_c getVariable ["ACME_vesicant_records", []]) apply {_x select 0}); _k apply {[_x, _c getVariable [_x, []]]}};
private _cured = {params ["_c"]; (([_c] call _harm) findIf {((_x select 1) param [11, -1]) >= 0}) >= 0};
{
    _x params ["_key", "_sy", "_text"];
    private _c = _u get _key; private _h = [_c] call _harm;
    if (_h isEqualTo []) then {[format ["H %1", _text], "SKIP", format ["no injury came from the leak: %1", _c getVariable ["ACME_medicationLeaked", "-"]]] call MED_check; continue};
    private _ok = [_key, _sy, "im"] call _give; uiSleep 0.3;
    [format ["H %1", _text], _ok && {[_c] call _cured}, format ["syringe given %1, injury record after it %2", _ok, [_c] call _harm]] call MED_check;
} forEach [["leak_norepinephrine", "phe", "phentolamine from the Narc Box treats leaked norepinephrine"], ["leak_calcium", "hya", "hyaluronidase from the Narc Box treats leaked calcium"]];
// the same antidote as an older filled syringe, through the injection code: shows that the antidote itself works
_p = _u get "leak_norepinephrine_2";
call _empty; ["ACME_Syringe_1_Phentolamine", 1, 100] call MED_add; uiSleep 0.05; [_p] call MED_goto;
isNil {[player, _p, "leftarm", "Phentolamine", 1, false, true] call ACM_circulation_fnc_Syringe_Inject}; uiSleep 0.6;
if (([_p] call _harm) isEqualTo []) then {["H phentolamine from a filled syringe treats leaked norepinephrine", "SKIP", "no injury came from the leak"] call MED_check} else {
    ["H phentolamine from a filled syringe treats leaked norepinephrine", [_p] call _cured, format ["called by its function, no menu action exists for it; injury record %1", [_p] call _harm]] call MED_check;
};

// ---- watch ----
call _empty; player setPosATL [3996, 3996, 0];
[(((MED_blockEnd - diag_tickTime - 20) max 10) * 3.6) min (((_tSug + 230) - CBA_missionTime) max 120), 4] call MED_elapse;
private _now = CBA_missionTime;
private _par = {params ["_k"]; ((_u get _k) getVariable ["ACME_roc_paralyzed", false]) isEqualTo true};
["H control: rocuronium alone still paralyses", ["rocuronium_only"] call _par, format ["paralysed %1, breathing %2", ["rocuronium_only"] call _par, ([_u get "rocuronium_only", 4, _now - 20, _now] call MED_mean) toFixed 1]] call MED_check;
private _cs = _u get "rocuronium_then_sugammadex";
if (_was isEqualTo true && {["rocuronium_then_sugammadex"] call _par} && {!alive _cs || {_cs getVariable ["ace_medical_inCardiacArrest", false]}}) then {
    // nobody breathes for him: when he dies before the antidote has worked, the mod leaves the state as it was
    ["H sugammadex 16 mg/kg ends the paralysis", "SKIP", format ["the casualty had no pulse any more before the antidote could work, alive %1", alive _cs]] call MED_check;
} else {
if (_was isEqualTo true) then {
    ["H sugammadex 16 mg/kg ends the paralysis", !(["rocuronium_then_sugammadex"] call _par), format ["paralysed %1 at %2 s after the sugammadex, breathing %3, alive %4", ["rocuronium_then_sugammadex"] call _par, round (_now - _tSug), ([_u get "rocuronium_then_sugammadex", 4, _now - 20, _now] call MED_mean) toFixed 1, alive (_u get "rocuronium_then_sugammadex")]] call MED_check;
} else {["H sugammadex 16 mg/kg ends the paralysis", "SKIP", "the casualty was not paralysed in 25 s, so there was nothing to end"] call MED_check};
};
["H sugammadex before rocuronium", format ["paralysed %1, breathing %2", ["sugammadex_then_rocuronium"] call _par, ([_u get "sugammadex_then_rocuronium", 4, _now - 20, _now] call MED_mean) toFixed 1]] call MED_info;
private _fm = [_u get "fentanyl_midazolam", 4, _now - 60, _now] call MED_mean; private _fo = [_u get "fentanyl_only", 4, _now - 60, _now] call MED_mean; private _no = [_u get "control", 4, _now - 60, _now] call MED_mean;
["H fentanyl with midazolam breathes less than fentanyl alone", _fm < _fo - 0.3, format ["breathing rate %1 against %2, untreated %3", _fm toFixed 1, _fo toFixed 1, _no toFixed 1]] call MED_check;
// ---- the blood reactions ----
{
    _x params ["_key", "_ill"];
    private _c = _u get _key; (_c getVariable ["MED_worst", [0, 0]]) params ["_v", "_s"];
    private _hr = ([_c, 1, _t0 + 90, _now] call MED_mean) - ([_u get "right_blood", 1, _t0 + 90, _now] call MED_mean);
    private _top = selectMax ((_c getVariable ["MED_samples", [[0, 0]]]) apply {_x select 1});
    if (_ill) then {
        [format ["H %1 makes the casualty ill", _key], _s >= 1 && {_hr > 5 || {_top > 150} || {!alive _c} || {_c getVariable ["ace_medical_inCardiacArrest", false]}}, format ["wrong blood %1 L, severity %2, heart rate %3 against the right blood, highest %4, arrest %5", _v toFixed 3, _s, _hr toFixed 1, round _top, _c getVariable ["ace_medical_inCardiacArrest", false]]] call MED_check;
    } else {
        [format ["H control: %1 does not", _key], _v == 0 && {_s == 0} && {(_c getVariable ["ACM_circulation_TransfusedBlood_Volume", 0]) > 0.4}, format ["wrong blood %1 L, severity %2, transfused %3 L", _v toFixed 3, _s, (_c getVariable ["ACM_circulation_TransfusedBlood_Volume", 0]) toFixed 3]] call MED_check;
    };
} forEach [["A_into_O", true], ["Rh_plus_into_minus", true], ["right_blood", false]];
private _ws = _u get "wrong_blood_stopped";
["H wrong blood that was stopped", format ["at its worst: wrong blood %1 L, severity %2", ((_ws getVariable ["MED_worst", [0, 0]]) select 0) toFixed 3, (_ws getVariable ["MED_worst", [0, 0]]) select 1]] call MED_info;
["H control: the untreated casualty got no drug", ((_u get "control") getVariable ["ace_medical_medications", []]) isEqualTo [], "empty medication list"] call MED_check;
MED_finished = true;
