/* Block A: every single item that is given through its own action of the medical menu.
   One casualty for each item, one untreated casualty for each start state. */
private _lie = [["ACM_core_Lying_State", true]];
private _arm = [["leftarm", 1, true, 1]];
private _ctrl = createHashMap;
{_ctrl set [_x, [("control_" + _x), _x] call MED_newCas]} forEach ["none", "pain", "lowbp", "opioid", "uncon", "lowo2", "seizure", "sarin"];
// name, action, body part, item, how many are carried, class in the medication config, mg (0: no record is expected), state
private _rows = [
    ["morphine autoinjector", "Morphine", "leftarm", "ACE_morphine", 2, "Morphine", 5, "pain"],
    ["epinephrine autoinjector", "Epinephrine", "leftarm", "ACE_epinephrine", 2, "Epinephrine", 0.3, "lowbp"],
    // the mod gives the old autoinjector as 6 mg of the adenosine it knows
    ["adenosine autoinjector (hidden item)", "Adenosine", "leftarm", "ACE_adenosine", 2, "Adenosine_IV", 6, "none"],
    ["ATNA autoinjector", "ATNA_Autoinjector", "rightarm", "ACME_Autoinjector_ATNA", 2, "Atropine", 2, "sarin"],
    ["midazolam autoinjector", "Midazolam_Autoinjector", "rightarm", "ACME_Autoinjector_Midazolam", 2, "Midazolam", 10, "seizure"],
    ["paracetamol single pack", "Paracetamol", "head", "ACME_Paracetamol_SinglePack", 2, "Paracetamol", 1, "pain"],
    ["paracetamol double pack", "Paracetamol", "head", "ACME_Paracetamol_DoublePack", 1, "Paracetamol", 1, "pain"],
    ["paracetamol bottle", "Paracetamol", "head", "ACME_Paracetamol", 1, "Paracetamol", 1, "pain"],
    ["moxifloxacin single pack", "Moxifloxacin", "head", "ACME_Moxifloxacin_SinglePack", 2, "Moxifloxacin", 1, "none"],
    ["moxifloxacin bottle", "Moxifloxacin", "head", "ACME_Moxifloxacin", 1, "Moxifloxacin", 1, "none"],
    ["penthrox inhaler", "Penthrox", "head", "ACME_Inhaler_Penthrox", 1, "Penthrox", 1, "pain"],
    ["ammonia inhalant", "AmmoniaInhalant", "head", "ACME_AmmoniaInhalant", 1, "AmmoniaInhalant", 1, "uncon"],
    ["naloxone spray", "Naloxone", "head", "ACME_Spray_Naloxone", 2, "Naloxone", 1, "opioid"],
    ["esketamine spray", "ACME_Esketamine_IN", "head", "ACME_Spray_Esketamine", 2, "Esketamine", 1, "pain"],
    ["fentanyl lozenge", "FentanylLozenge", "head", "ACME_Lozenge_Fentanyl", 2, "Fentanyl_BUC", 1, "pain"]
];
private _units = _rows apply {[_x select 0, _x select 7, createHashMapFromArray [["vars", [[], _lie] select ((_x select 1) == "FentanylLozenge")]]] call MED_newCas};
private _loz2 = ["lozenge taken out early", "pain", createHashMapFromArray [["vars", _lie]]] call MED_newCas;
private _hts = ["hypertonic saline push", "lowbp", createHashMapFromArray [["lines", _arm]]] call MED_newCas;
private _man = ["mannitol push", "lowbp", createHashMapFromArray [["lines", _arm]]] call MED_newCas;
private _nrb = ["oxygen mask", "lowo2"] call MED_newCas;
private _nrbNo = ["oxygen mask without a cylinder", "lowo2"] call MED_newCas;
call MED_states;
{_x setVariable ["MED_vars", ["ACME_nrb_on", "ACME_nrb_hasO2"]]} forEach [_nrb, _nrbNo];
{_x setVariable ["MED_vars", ["ACM_CBRN_Chemical_Sarin_Buildup"]]} forEach [_units select 3, _ctrl get "sarin"];
{_x setVariable ["MED_vars", ["ACME_seizure_drive", "ACME_debugSeizureUntil"]]} forEach [_units select 4, _ctrl get "seizure"];
[14, 2] call MED_elapse;
call MED_loops;

// ---- every medication action of the config must be in this test ----
private _known = (_rows apply {_x select 1}) + ["RemoveFentanylLozenge", "ACME_OsmoBolus_HTS", "ACME_OsmoBolus_Mannitol", "ACME_PushDoseEpi", "ACME_SyringeKit_DrawPatient", "ACME_GiveDrawnSyringe",
    "UseSyringe_10", "UseSyringe_5", "UseSyringe_3", "UseSyringe_1",
    "ShakeAwake", "SlapAwake", "WashEyes"]; // the last three stand in the same menu but give no drug
private _all = ("true" configClasses (configFile >> "ace_medical_treatment_actions")) select {
    (getText (_x >> "category")) == "medication" && {(toLowerANSI getText (_x >> "condition")) != "false"} && {!((getNumber (_x >> "scope")) == 0 && {isNumber (_x >> "scope")})}
};
private _sy = _all select {private _p = (configName _x) splitString "_"; count _p == 3 && {(_p select 2) in ["IV", "IM"]} && {(_p select 1) in ["10", "5", "3", "1"]}};
private _other = ((_all - _sy) apply {configName _x}) select {!(_x in _known)};
// an action whose items are all hidden from the arsenal is only named in the log
private _hidden = _other select {
    private _it = getArray (configFile >> "ace_medical_treatment_actions" >> _x >> "items");
    _it isNotEqualTo [] && {(_it findIf {(getNumber (configFile >> "CfgWeapons" >> _x >> "scope")) == 2 || {(getNumber (configFile >> "CfgMagazines" >> _x >> "scope")) == 2}}) < 0}
};
_other = _other - _hidden;
["A actions of hidden items, not tested", format ["%1", _hidden]] call MED_info;
["A medication actions found", format ["%1 in all, %2 of them filled syringes (block B), other names %3", count _all, count _sy, (_all - _sy) apply {configName _x}]] call MED_info;
["A no medication action is left out", _other isEqualTo [], format ["not covered by any block: %1", _other]] call MED_check;

// ---- control: with nothing in the bags no action that needs an item may be offered ----
private _free = [];
{
    _x params ["_name", "_act", "_part"];
    [_units select _forEachIndex] call MED_goto;
    if ([player, _units select _forEachIndex, _part, _act] call ace_medical_treatment_fnc_canTreatCached) then {_free pushBack _act};
} forEach _rows;
["A control: no item, no action", _free isEqualTo [], format ["offered with an empty bag: %1", _free]] call MED_check;

// ---- give them all ----
3 call MED_setSpeed;
private _times = [];
// first the two that cannot wait (ammonia, naloxone), then the slow ones: midazolam, paracetamol, moxifloxacin
private _order = [11, 12, 4, 5, 6, 7, 13, 14, 8, 9, 0, 1, 2, 3, 10];
{[_x, true, 0, false] call ace_medical_fnc_setUnconscious} forEach [_units select 11, _ctrl get "uncon"];
[5, 1] call MED_elapse;
3 call MED_setSpeed;
_times resize [count _rows, -1];
private _fen0 = [-1, -1]; // the opioid in the casualty right after the naloxone, and in the untreated one
{
    private _r = _rows select _x; private _u = _units select _x;
    _r params ["_name", "_act", "_part", "_cls", "_n", "_class", "_mg", "_state"];
    _times set [_x, ["A " + _name, _u, _part, _act, [_cls, _n], _class, _mg, _ctrl get _state] call MED_giveItem];
    if (_act == "Naloxone") then {uiSleep 0.3; _fen0 = [_u, _ctrl get "opioid"] apply {[_x, "Fentanyl", false] call ACME_fnc_medicationCountCompat}};
    // only one kind of a product may be carried, or the action takes the first kind in its list
    clearItemCargoGlobal (backpackContainer player); clearMagazineCargoGlobal (backpackContainer player);
} forEach _order;

// the lozenge that is taken out again
["ACME_Lozenge_Fentanyl", 1] call MED_add;
[_loz2, "head", "FentanylLozenge"] call MED_treat;
[{(_loz2 getVariable ["ACM_circulation_LozengeItem", ""]) != ""}, 2] call MED_wait;
private _inMouth = _loz2 getVariable ["ACM_circulation_LozengeItem", ""];
private _second = [player, _loz2, "head", "FentanylLozenge"] call ace_medical_treatment_fnc_canTreatCached;
["A a second lozenge is refused while one is in the mouth", _inMouth == "Fentanyl" && {!_second}, format ["in the mouth '%1', second one offered %2", _inMouth, _second]] call MED_check;
[10, 3] call MED_elapse;
3 call MED_setSpeed;
private _rem = [_loz2, "head", "RemoveFentanylLozenge"] call MED_treat;
[{(_loz2 getVariable ["ACM_circulation_LozengeItem", ""]) == ""}, 2] call MED_wait;
private _lozT = CBA_missionTime;
private _lozLeft = [_loz2, "Fentanyl_BUC", false] call ACME_fnc_medicationCountCompat;
["A the lozenge can be taken out", (_loz2 getVariable ["ACM_circulation_LozengeItem", ""]) == "", format ["offered %1, effect at that moment %2", _rem select 0, _lozLeft toFixed 3]] call MED_check;

// ---- the two osmotic pushes: the action takes the item itself. A full casualty (6 L) has no room for fluid, so these two have 4.4 L ----
{
    _x params ["_name", "_u", "_act", "_cls", "_wantL"];
    [_cls, 2] call MED_add; uiSleep 0.05;
    private _s0 = [player, _cls] call MED_stock; private _v0 = _u getVariable ["ACM_circulation_Saline_Volume", 0];
    private _r = [_u, "leftarm", _act] call MED_treat;
    [{(_u getVariable ["ACM_circulation_Saline_Volume", 0]) > _v0 + 0.001}, 1.5] call MED_wait;
    private _dv = (_u getVariable ["ACM_circulation_Saline_Volume", 0]) - _v0;
    [_name + " takes the item once", (_s0 - ([player, _cls] call MED_stock)) == 1, format ["started %1, %2 before, %3 after", _r select 1, _s0, [player, _cls] call MED_stock]] call MED_check;
    [_name + " adds its fluid", _dv > 0.7 * _wantL && {_dv < 1.3 * _wantL}, format ["salt water volume up %1 L, %2 L expected", _dv toFixed 3, _wantL]] call MED_check;
    // without a line the push must not be offered
    [_ctrl get "none"] call MED_goto;
    private _free = [player, _ctrl get "none", "leftarm", _act] call ace_medical_treatment_fnc_canTreatCached;
    [_name + " needs a line", !_free, format ["offered on an arm without a line: %1", _free]] call MED_check;
} forEach [["A hypertonic saline push", _hts, "ACME_OsmoBolus_HTS", "ACME_HTSBullet", 0.03], ["A mannitol push", _man, "ACME_OsmoBolus_Mannitol", "ACME_MannitolVial", 0.25]];

// ---- oxygen by mask. The cylinder is on the casualty, so it stays near when the medic goes on ----
["ACME_NRBMask", 2] call MED_add;
["ACME_OxygenTank_425", 1, -1, _nrb] call MED_add;
private _tank0 = [_nrb, "ACME_OxygenTank_425"] call MED_stock;
private _m0 = [player, "ACME_NRBMask"] call MED_stock;
private _nr = [_nrb, "head", "ACME_ApplyNRB"] call MED_treat;
[{_nrb getVariable ["ACME_nrb_on", false]}, 2] call MED_wait;
private _nrbT = CBA_missionTime;
["A oxygen mask goes on", _nrb getVariable ["ACME_nrb_on", false], format ["offered %1, masks %2 to %3, cylinder %4 units", _nr select 0, _m0, [player, "ACME_NRBMask"] call MED_stock, _tank0]] call MED_check;
// (by design a mask is not used up)
["A oxygen mask", format ["masks %1 to %2", _m0, [player, "ACME_NRBMask"] call MED_stock]] call MED_info;
private _m1 = [player, "ACME_NRBMask"] call MED_stock;
private _nr2 = [_nrbNo, "head", "ACME_ApplyNRB"] call MED_treat;
uiSleep 0.5;
private _on2 = _nrbNo getVariable ["ACME_nrb_on", false]; private _o22 = _nrbNo getVariable ["ACME_nrb_hasO2", false];
["A no cylinder: no oxygen, and the mask is not lost", !_o22 && {([player, "ACME_NRBMask"] call MED_stock) == _m1 - ([0, 1] select _on2)},
    format ["offered %1, mask on %2, oxygen %3, masks %4 to %5", _nr2 select 0, _on2, _o22, _m1, [player, "ACME_NRBMask"] call MED_stock]] call MED_check;

// ---- watch ----
player setPosATL [3996, 3996, 0];
[1000, 4] call MED_elapse;
call MED_evaluate;

// ---- effects that are not a pulse, a breath or pain ----
private _amm = _units select 11; private _tA = _times select 11;
private _w = ((_amm getVariable ["MED_samples", []]) select {(_x select 0) >= _tA && {(_x select 8) == 0}}) apply {_x select 0};
private _wc = (((_ctrl get "uncon") getVariable ["MED_samples", []]) select {(_x select 0) >= _tA && {(_x select 8) == 0}}) apply {_x select 0};
private _was = [_amm, 8, _tA - 6, _tA - 2] call MED_mean;
if (_was < 0.9) then {
    ["A ammonia wakes the casualty", "SKIP", format ["the casualty was awake already before the ammonia (unconscious share %1)", _was toFixed 2]] call MED_check;
} else {
    ["A ammonia wakes the casualty", _w isNotEqualTo [] && {(_w select 0) - _tA <= 20},
        format ["awake after %1 s, untreated after %2 s", if (_w isEqualTo []) then {"never"} else {round ((_w select 0) - _tA)}, if (_wc isEqualTo []) then {"never"} else {round ((_wc select 0) - _tA)}]] call MED_check;
};
private _nal = _units select 12; private _tN = _times select 12;
private _fen = [_nal, "Fentanyl", false] call ACME_fnc_medicationCountCompat; private _fenC = _fen0 select 1;
private _rrN = [_nal, 4, _tN + 20, _tN + 90] call MED_mean; private _rrC = [_ctrl get "opioid", 4, _tN + 20, _tN + 90] call MED_mean;
["A control: the opioid overdose slows breathing", ([_ctrl get "opioid", 4, _tN - 10, _tN + 60] call MED_mean) < 14, format ["breathing rate %1 a minute, normal is 18", ([_ctrl get "opioid", 4, _tN - 10, _tN + 60] call MED_mean) toFixed 1]] call MED_check;
["A naloxone removes the opioid", _fenC > 0.05 && {(_fen0 select 0) < 0.01} && {_fen < 0.01} && {([_nal, "Overdose_Opioid"] call MED_records) isEqualTo []}, format ["fentanyl effect %1 right after the spray and %2 at the end, untreated %3 at the time of the spray", (_fen0 select 0) toFixed 3, _fen toFixed 3, _fenC toFixed 3]] call MED_check;
["A naloxone brings breathing back", _rrN > _rrC + 2, format ["breathing rate %1, untreated %2 (20 to 90 s after the spray)", _rrN toFixed 1, _rrC toFixed 1]] call MED_check;
private _sat = [_nrb, 5, _nrbT + 30, _nrbT + 120] call MED_mean; private _satC = [_ctrl get "lowo2", 5, _nrbT + 30, _nrbT + 120] call MED_mean;
["A the oxygen mask raises the oxygen", _sat >= 90 && {_sat > _satC + 3}, format ["with the mask %1 %%, untreated %2 %%", _sat toFixed 1, _satC toFixed 1]] call MED_check;
["A the cylinder is used up slowly", ([_nrb, "ACME_OxygenTank_425"] call MED_stock) < _tank0, format ["%1 units to %2 in %3 s", _tank0, [_nrb, "ACME_OxygenTank_425"] call MED_stock, round (CBA_missionTime - _nrbT)]] call MED_check;
private _sar = (_units select 3) getVariable ["ACM_CBRN_Chemical_Sarin_Buildup", 0]; private _sarC = (_ctrl get "sarin") getVariable ["ACM_CBRN_Chemical_Sarin_Buildup", 0];
["A one ATNA against sarin", format ["build-up %1, untreated %2 (the mod needs atropine worth 3 full doses before it clears sarin)", _sar toFixed 1, _sarC toFixed 1]] call MED_info;
private _sz = _units select 4;
["A midazolam against a seizure", format ["drive %1 suppressed %2, untreated drive %3 suppressed %4", _sz getVariable ["ACME_seizure_drive", "-"], _sz getVariable ["ACME_seizure_suppressed", "-"],
    (_ctrl get "seizure") getVariable ["ACME_seizure_drive", "-"], (_ctrl get "seizure") getVariable ["ACME_seizure_suppressed", "-"]]] call MED_info;
private _lozEnd = [_loz2, "Fentanyl_BUC", false] call ACME_fnc_medicationCountCompat; private _full = [_units select 14, 7, (_times select 14) + 90, (_times select 14) + 300] call MED_mean;
private _part = [_loz2, 7, _lozT + 80, _lozT + 290] call MED_mean;
["A a lozenge taken out early works less than a whole one", _part < _full - 0.05, format ["pain suppression %1 against %2 for the whole lozenge, effect now %3", _part toFixed 2, _full toFixed 2, _lozEnd toFixed 2]] call MED_check;
["A controls got no drug", ((values _ctrl) select {!((_x getVariable ["MED_state", ""]) == "opioid") && {(_x getVariable ["ace_medical_medications", []]) isNotEqualTo []}}) isEqualTo [], "untreated casualties have an empty medication list"] call MED_check;
MED_finished = true;
