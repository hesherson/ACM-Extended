/* Block G: mistakes and tricks with items and syringes. The rule of every check: an item is used exactly once, or not
   at all when the action was stopped or refused; never a dose without an item, never an item without its dose. */
private _line = [["leftarm", 1, true, 1]];
private _withLine = createHashMapFromArray [["lines", _line]];
private _u = createHashMap;
{_u set [_x select 0, [_x select 0, _x select 1, if (_x select 2) then {_withLine} else {createHashMap}] call MED_newCas]} forEach [
    ["control", "none", false], ["control_pain", "pain", false], ["cancel", "pain", true], ["empty_bag", "pain", true], ["both_carry", "pain", false],
    ["double_click", "pain", false], ["medic_walks_away", "pain", false], ["dies_in_the_bar", "pain", false], ["dead", "none", true], ["two_doses", "pain", false],
    ["fentanyl_tenfold", "pain", true], ["morphine_tenfold", "pain", true], ["ketamine_tenfold", "pain", true], ["lidocaine_overdose", "none", true], ["epinephrine_tenfold", "lowbp", true], ["control_lowbp", "lowbp", false],
    ["infiltrated_line", "pain", true], ["leaking_line", "pain", true], ["tourniquet_muscle", "pain", false], ["tourniquet_line", "pain", true], ["no_flush", "lowbp", true], ["line_pulled", "lowbp", true],
    ["wrong_flush_line", "lowbp", true], ["last_dose", "pain", false], ["glued_actions", "pain", true]
];
call MED_states;
[12, 3] call MED_elapse;
call MED_loops;
// (what a stopped treatment gives back can go into his uniform or vest)
private _empty = {{clearItemCargoGlobal _x; clearMagazineCargoGlobal _x} forEach ([uniformContainer player, vestContainer player, backpackContainer player] select {!isNull _x}); [player, []] call ACME_fnc_narcStoreCommit};
private _doses = {params ["_c"]; private _n = 0; {_n = _n + _y} forEach (_c getVariable ["ACME_medicationAdmitted", createHashMap]); _n};

2 call MED_setSpeed;
// ---- stopped half way: nothing used, nothing given ----
private _p = _u get "cancel";
{
    _x params ["_act", "_part", "_cls", "_n", "_ammo", ["_at", 1]];
    call _empty;
    [_cls, _n, _ammo] call MED_add; uiSleep 0.05;
    private _syr = _cls find "ACME_Syringe_" == 0;
    private _count = {if (_syr) then {private _q = _cls splitString "_"; [_q select 3, parseNumber (_q select 2)] call MED_syringes} else {[player, _cls] call MED_stock}};
    private _s0 = call _count; private _a0 = [_p] call _doses; private _v0 = _p getVariable ["ACM_circulation_Saline_Volume", 0];
    private _r = [_p, _part, _act, _at] call MED_treat;
    uiSleep 0.4;
    private _s1 = call _count; private _a1 = [_p] call _doses;
    if !(_r select 1) then {[format ["G stopped half way: %1", _act], false, format ["did not start: offered %1, carried %2", _r select 0, _s0]] call MED_check} else {
        if !(_r select 2) then {[format ["G stopped half way: %1", _act], "SKIP", "no progress bar was seen, so nothing could be stopped"] call MED_check} else {
            [format ["G stopped half way: %1", _act], _s1 == _s0 && {_a1 == _a0} && {(_p getVariable ["ACM_circulation_Saline_Volume", 0]) <= _v0 + 0.001}, format ["%1: %2 before, %3 after, drug in the body %4 to %5", _cls, _s0, _s1, _a0, _a1]] call MED_check;
        };
    };
} forEach [
    ["Morphine", "rightarm", "ACE_morphine", 2, -1], ["Epinephrine", "rightarm", "ACE_epinephrine", 2, -1], ["ATNA_Autoinjector", "rightarm", "ACME_Autoinjector_ATNA", 2, -1],
    ["Paracetamol", "head", "ACME_Paracetamol", 1, -1], ["Paracetamol", "head", "ACME_Paracetamol_SinglePack", 1, -1], ["Moxifloxacin", "head", "ACME_Moxifloxacin", 1, 3],
    ["Penthrox", "head", "ACME_Inhaler_Penthrox", 1, -1], ["Naloxone", "head", "ACME_Spray_Naloxone", 1, -1], ["ACME_Esketamine_IN", "head", "ACME_Spray_Esketamine", 1, -1],
    ["ACME_OsmoBolus_HTS", "leftarm", "ACME_HTSBullet", 1, -1], ["TXA_10_IV", "leftarm", "ACME_Syringe_10_TXA", 1, 1000], ["Morphine_5_IM", "rightarm", "ACME_Syringe_5_Morphine", 1, 200],
    ["InsertIO_EZ", "leftleg", "ACME_IO_EZ", 1, -1]
];
["G stopped bone line is not in the leg", !([_p, "leftleg", 0] call ACM_circulation_fnc_hasIO), "leftleg"] call MED_check;
// the last dose of a bottle, stopped: one dose must be left, not a new bottle
_p = _u get "last_dose";
call _empty; ["ACME_Paracetamol", 1, 1] call MED_add; uiSleep 0.05;
[_p, "head", "Paracetamol", 1] call MED_treat; uiSleep 0.3;
["G the last tablet, stopped half way, stays one tablet", ([player, "ACME_Paracetamol"] call MED_stock) == 1, format ["%1 tablets", [player, "ACME_Paracetamol"] call MED_stock]] call MED_check;
[_p, "head", "Paracetamol"] call MED_treat; uiSleep 0.3;
["G the last tablet, taken, leaves nothing", ([player, "ACME_Paracetamol"] call MED_stock) == 0 && {([_p, "Paracetamol"] call MED_admitted) == 1}, format ["%1 tablets left, %2 given", [player, "ACME_Paracetamol"] call MED_stock, [_p, "Paracetamol"] call MED_admitted]] call MED_check;

// ---- the item is missing ----
call _empty; _p = _u get "empty_bag";
private _bad = [];
{
    _x params ["_act", "_part"];
    private _r = [_p, _part, _act] call MED_treat;
    if ((_r select 0) || {_r select 1}) then {_bad pushBack [_act, _r]};
} forEach [["Morphine", "leftarm"], ["Epinephrine", "leftarm"], ["Paracetamol", "head"], ["Penthrox", "head"], ["Naloxone", "head"], ["Morphine_10_IV", "leftarm"], ["TXA_10_IV", "leftarm"], ["ACME_OsmoBolus_HTS", "leftarm"], ["ACME_PushDoseEpi", "leftarm"], ["InsertIO_EZ", "leftleg"]];
[_p] call MED_goto;
isNil {[player, _p, "leftarm", "Morphine"] call ace_medical_treatment_fnc_treatment; [player, _p, "leftarm", "Morphine", 10, true, true] call ACM_circulation_fnc_Syringe_Inject; [player, _p, "leftarm", ["flushLine", 1]] call ACME_fnc_salineFlush};
uiSleep 0.4;
["G empty bag: nothing starts and nothing is given", _bad isEqualTo [] && {([_p] call _doses) == 0} && {(_p getVariable ["ACM_circulation_Saline_Volume", 0]) < 0.001}, format ["started without an item: %1, drug in the body %2, salt water %3", _bad, [_p] call _doses, _p getVariable ["ACM_circulation_Saline_Volume", 0]]] call MED_check;

// ---- both the medic and the casualty carry it: one only, in the order of the setting ----
call _empty; _p = _u get "both_carry";
["ACE_morphine", 1] call MED_add; ["ACE_morphine", 1, -1, _p] call MED_add; uiSleep 0.05;
[_p, "leftarm", "Morphine"] call MED_treat;
[{([_p, "Morphine"] call MED_admitted) > 0}, 1.5] call MED_wait;
private _m = [player, "ACE_morphine"] call MED_stock; private _c = [_p, "ACE_morphine"] call MED_stock;
private _mode = missionNamespace getVariable ["ace_medical_treatment_allowSharedEquipment", 0];
["G medic and casualty both carry one: one is used", _m + _c == 1 && {([_p, "Morphine"] call MED_admitted) == 5}, format ["medic %1, casualty %2 left, %3 mg given", _m, _c, [_p, "Morphine"] call MED_admitted]] call MED_check;
if (_mode in [0, 1, 2]) then {["G the item comes from the bag the setting names first", [_c == 0, _m == 0, _m == 0] select _mode, format ["setting %1 (0 casualty first, 1 medic first, 2 medic only), medic %2, casualty %3 left", _mode, _m, _c]] call MED_check};

// ---- two clicks in the same moment ----
call _empty; _p = _u get "double_click";
["ACE_morphine", 3] call MED_add; uiSleep 0.05;
call MED_noDialog; [_p] call MED_goto;
isNil {{[player, _p, "leftarm", "Morphine"] call ace_medical_treatment_fnc_treatment} forEach [1, 2]};
uiSleep 0.3; [{!(call MED_bar)}, 12] call MED_wait; uiSleep 0.8;
[{!(call MED_bar)}, 8] call MED_wait; uiSleep 0.3;
private _used = 3 - ([player, "ACE_morphine"] call MED_stock); private _mg = [_p, "Morphine"] call MED_admitted;
["G two clicks at once: as many doses as items", _mg == 5 * _used && {_used >= 1}, format ["items used %1, %2 mg given (5 mg each)", _used, _mg]] call MED_check;
// a second drug is started while the bar of the first still runs
call _empty; _p = _u get "glued_actions";
["ACE_morphine", 1] call MED_add; ["ACE_epinephrine", 1] call MED_add; uiSleep 0.05;
[_p, "leftarm", "Morphine", 1.5, {[player, _p, "leftarm", "Epinephrine"] call ace_medical_treatment_fnc_treatment}] call MED_treat;
uiSleep 0.4; [{!(call MED_bar)}, 10] call MED_wait; uiSleep 0.4;
private _mU = 1 - ([player, "ACE_morphine"] call MED_stock); private _eU = 1 - ([player, "ACE_epinephrine"] call MED_stock);
["G a second drug started inside the first bar: every dose has its item", [[_p, "Morphine"] call MED_admitted, 5 * _mU] call MED_near && {[[_p, "Epinephrine"] call MED_admitted, 0.3 * _eU] call MED_near},
    format ["morphine used %1 given %2 mg, epinephrine used %3 given %4 mg", _mU, [_p, "Morphine"] call MED_admitted, _eU, [_p, "Epinephrine"] call MED_admitted]] call MED_check;

// ---- the medic goes away during the bar ----
call _empty; _p = _u get "medic_walks_away";
["ACE_morphine", 1] call MED_add; uiSleep 0.05;
[_p, "leftarm", "Morphine", 1.5, {player setPosATL [3900, 3900, 0]}] call MED_treat; uiSleep 0.5;
_used = 1 - ([player, "ACE_morphine"] call MED_stock); _mg = [_p, "Morphine"] call MED_admitted;
["G the medic goes away during the bar: item and dose agree", _mg == 5 * _used, format ["items used %1, %2 mg given", _used, _mg]] call MED_check;
["G no dose from 100 m away", _mg == 0, format ["%1 mg given while the medic stood 100 m away", _mg]] call MED_check;

// ---- death during the bar, and a dead casualty ----
call _empty; _p = _u get "dies_in_the_bar";
["ACE_morphine", 1] call MED_add; uiSleep 0.05; _p allowDamage true;
[_p, "leftarm", "Morphine", 1.5, {_p setDamage 1}] call MED_treat; uiSleep 0.5;
_used = 1 - ([player, "ACE_morphine"] call MED_stock);
["G the casualty dies during the bar", !alive _p && {([_p] call _doses) == 0} && {_used in [0, 1]}, format ["alive %1, items used %2, drug in the body %3", alive _p, _used, [_p] call _doses]] call MED_check;
_p = _u get "dead"; _p allowDamage true; _p setDamage 1; uiSleep 1;
{
    _x params ["_act", "_part", "_cls", "_ammo"];
    call _empty; [_cls, 1, _ammo] call MED_add; uiSleep 0.05;
    private _syr = _cls find "ACME_Syringe_" == 0;
    private _count = {if (_syr) then {private _q = _cls splitString "_"; [_q select 3, parseNumber (_q select 2)] call MED_syringes} else {[player, _cls] call MED_stock}};
    private _s0 = call _count;
    private _r = [_p, _part, _act] call MED_treat; uiSleep 0.4;
    private _s1 = call _count;
    [format ["G dead casualty: %1", _act], ([_p] call _doses) == 0 && {(_s0 - _s1) in [0, 1]} && {(_r select 1) || {_s0 == _s1}}, format ["offered %1, started %2, used %3, drug in the body %4, medication list %5", _r select 0, _r select 1, _s0 - _s1, [_p] call _doses, count (_p getVariable ["ace_medical_medications", []])]] call MED_check;
} forEach [["Morphine", "leftarm", "ACE_morphine", -1], ["Naloxone", "head", "ACME_Spray_Naloxone", -1], ["Paracetamol", "head", "ACME_Paracetamol_SinglePack", -1], ["Morphine_5_IV", "leftarm", "ACME_Syringe_5_Morphine", 200], ["ACME_OsmoBolus_HTS", "leftarm", "ACME_HTSBullet", -1]];

// ---- double and tenfold doses ----
call _empty; _p = _u get "two_doses";
["ACE_morphine", 2] call MED_add; uiSleep 0.05;
{[_p, "leftarm", "Morphine"] call MED_treat} forEach [1, 2];
[{([_p, "Morphine"] call MED_admitted) >= 10}, 1.5] call MED_wait;
["G two autoinjectors one after the other: two items, two doses", ([player, "ACE_morphine"] call MED_stock) == 0 && {([_p, "Morphine"] call MED_admitted) == 10}, format ["%1 left, %2 mg", [player, "ACE_morphine"] call MED_stock, [_p, "Morphine"] call MED_admitted]] call MED_check;
private _tOver = createHashMap;
private _push = {
    // several full syringes of one drug into the left arm
    params ["_key", "_drug", "_size", "_ml", ["_times", 1], ["_part", "leftarm"], ["_route", "IV"]];
    private _c = _u get _key; private _class = [_drug, _drug + "_IV"] select (_route == "IV");
    private _a0 = [_c, _class] call MED_admitted; private _s = 0;
    for "_i" from 1 to _times do {
        call _empty; [format ["ACME_Syringe_%1_%2", _size, _drug], 1, round (_ml * 100)] call MED_add; uiSleep 0.05;
        private _s0 = [_drug, _size] call MED_syringes;
        [_c, _part, format ["%1_%2_%3", _drug, _size, _route]] call MED_treat;
        uiSleep 0.3;
        _s = _s + _s0 - ([_drug, _size] call MED_syringes);
    };
    _tOver set [_key, CBA_missionTime];
    [_s, ([_c, _class] call MED_admitted) - _a0, _class]
};
{
    _x params ["_key", "_drug", "_ml", "_times"];
    private _r = [_key, _drug, 10, _ml, _times] call _push;
    private _c = _u get _key;
    if (_drug == "Epinephrine") then {[_c, "leftarm", 1] call MED_flush; _tOver set [_key, CBA_missionTime]; _r set [1, [_c, "Epinephrine_IV"] call MED_admitted]};
    private _want = _ml * _times * ([_drug] call MED_conc);
    [format ["G overdose %1: every syringe gives its dose once", _drug], (_r select 0) == _times && {[_r select 1, _want] call MED_near}, format ["%1 syringes of %2, %3 mg given, %4 expected (config: full effect at %5 mg, too much above %6 mg)", _r select 0, _times, _r select 1, _want, [_r select 2, "maxEffectDose"] call MED_medCfg, [_r select 2, "maxDose"] call MED_medCfg]] call MED_check;
} forEach [["fentanyl_tenfold", "Fentanyl", 10, 1], ["morphine_tenfold", "Morphine", 10, 1], ["ketamine_tenfold", "Ketamine", 10, 1], ["lidocaine_overdose", "Lidocaine", 10, 3], ["epinephrine_tenfold", "Epinephrine", 10, 1]];

// ---- damaged lines ----
{
    _x params ["_key", "_share", "_code"];
    private _c = _u get _key; isNil {_c call _code}; uiSleep 0.1;
    private _r = [_key, "Morphine", 3, 2] call _push;
    private _leak = _c getVariable ["ACME_medicationLeaked", createHashMap]; private _lost = 0; {_lost = _lost + _y} forEach _leak;
    [format ["G %1: only a part arrives, the rest is in the tissue", _key], (_r select 0) == 1 && {[_r select 1, 10 * _share, 0.05] call MED_near} && {[(_r select 1) + _lost, 10, 0.03] call MED_near}, format ["10 mg pushed, %1 arrived (%2 expected), %3 in the tissue %4", _r select 1, 10 * _share, _lost, _leak]] call MED_check;
} forEach [
    ["infiltrated_line", 0.2, {[_this, "ivCompromised", ["leftarm", 1, "set"]] call ACME_fnc_ownerDispatch}],
    ["leaking_line", [1, 0.8] select (missionNamespace getVariable ["ACM_circulation_IVComplications", true]), {
        // the state the mod's own complication reaches with time; the test sets it at once
        private _f = [[0, 0, 0], [0, 0, 0], [0, 2, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]];
        _this setVariable ["ACM_circulation_IV_Complication_Placement_Flow", _f, true];
    }]
];
["G blocked line", "SKIP", "the source reads ACM_circulation_IV_Complication_Placement_Block but nothing ever sets it: a blocked or clotted line cannot happen in the mod"] call MED_check;

// ---- below a tourniquet ----
{
    _x params ["_key", "_part", "_route"];
    private _c = _u get _key;
    call _empty; ["ACE_tourniquet", 1] call MED_add; uiSleep 0.05;
    private _r = [_c, _part, "ApplyTourniquet"] call MED_treat; uiSleep 0.3;
    private _on = ((_c getVariable ["ace_medical_tourniquets", [0, 0, 0, 0, 0, 0]]) select (["head", "body", "leftarm", "rightarm", "leftleg", "rightleg"] find _part)) > 0;
    if (!_on) then {[format ["G %1", _key], "SKIP", format ["the tourniquet did not go on (offered %1)", _r select 0]] call MED_check; continue};
    private _g = [_key, "Morphine", 3, 2, 1, _part, _route] call _push;
    [10, 4] call MED_elapse;
    private _park = count (_c getVariable ["ace_medical_occludedMedications", []]);
    [format ["G %1: the dose stays in the limb", _key], (_g select 0) == 1 && {([_c, _g select 2] call MED_admitted) == 0} && {_park == 1}, format ["syringes %1, %2 mg in the body, %3 waiting in the limb", _g select 0, [_c, _g select 2] call MED_admitted, _park]] call MED_check;
    call _empty; [_c, _part, "RemoveTourniquet"] call MED_treat;
    [{([_c, _g select 2] call MED_admitted) > 0}, 4] call MED_wait;
    [format ["G %1: released with the tourniquet, once", _key], [[_c, _g select 2] call MED_admitted, 10] call MED_near && {(_c getVariable ["ace_medical_occludedMedications", []]) isEqualTo []}, format ["%1 mg of 10, still waiting %2, tourniquets back %3", [_c, _g select 2] call MED_admitted, count (_c getVariable ["ace_medical_occludedMedications", []]), [player, "ACE_tourniquet"] call MED_stock]] call MED_check;
} forEach [["tourniquet_muscle", "rightarm", "IM"], ["tourniquet_line", "leftarm", "IV"]];

// ---- the flush forgotten, the line pulled, the wrong line flushed ----
private _n1 = ["no_flush", "Epinephrine", 1, 1] call _push;
private _n2 = ["line_pulled", "Epinephrine", 1, 1] call _push;
private _c2 = _u get "line_pulled";
[_c2, "leftarm", 0] call MED_line; uiSleep 0.3;
["G the line is pulled before the flush: the drug is lost, not given", (_n2 select 0) == 1 && {([_c2, "Epinephrine_IV"] call MED_admitted) == 0} && {([_c2] call MED_pending) isEqualTo []}, format ["%1 mg in the body, %2 waiting, lost %3", [_c2, "Epinephrine_IV"] call MED_admitted, count ([_c2] call MED_pending), _c2 getVariable ["ACME_medicationDiscarded", "-"]]] call MED_check;
[_c2, "leftarm", 1] call MED_line; uiSleep 0.2; [_c2, "leftarm", 1] call MED_flush;
["G a new line in the same place does not bring the lost drug back", ([_c2, "Epinephrine_IV"] call MED_admitted) == 0, format ["%1 mg", [_c2, "Epinephrine_IV"] call MED_admitted]] call MED_check;
private _c3 = _u get "wrong_flush_line";
[_c3, "rightarm", 1] call MED_line; uiSleep 0.2;
["wrong_flush_line", "Epinephrine", 1, 1] call _push;
[_c3, "rightarm", 1] call MED_flush; uiSleep 0.2;
["G a flush in the other arm does not send the drug in", ([_c3, "Epinephrine_IV"] call MED_admitted) == 0 && {count ([_c3] call MED_pending) == 1}, format ["%1 mg in the body, %2 waiting", [_c3, "Epinephrine_IV"] call MED_admitted, count ([_c3] call MED_pending)]] call MED_check;
[_c3, "leftarm", 1] call MED_flush; private _one = [_c3, "Epinephrine_IV"] call MED_admitted; [_c3, "leftarm", 1] call MED_flush;
["G two flushes give the drug once", [_one, 1] call MED_near && {[[_c3, "Epinephrine_IV"] call MED_admitted, 1] call MED_near}, format ["%1 mg after one flush, %2 mg after two", _one, [_c3, "Epinephrine_IV"] call MED_admitted]] call MED_check;

// ---- watch the overdoses ----
call _empty; player setPosATL [3996, 3996, 0];
[(((MED_blockEnd - diag_tickTime - 20) max 10) * 3.6) min 240, 4] call MED_elapse;
private _cp = _u get "control_pain";
{
    _x params ["_key", "_rec"];
    private _c = _u get _key; private _t = _tOver getOrDefault [_key, CBA_missionTime]; private _to = (_t + 180) min CBA_missionTime;
    private _rr = [_c, 4, _t + 20, _to] call MED_mean; private _rc = [_cp, 4, _t + 20, _to] call MED_mean;
    // the record lasts 6 minutes; the names that were seen during the block are kept by the sampler
    private _names = _c getVariable ["MED_overdoses", []];
    [format ["G %1 is an overdose", _key], _rec in _names, format ["overdose records seen %1", _names]] call MED_check;
    if (_rec == "Overdose_Opioid") then {[format ["G %1 stops the breathing", _key], _rr < 0.6 * _rc, format ["breathing rate %1, untreated %2, arrest %3", _rr toFixed 1, _rc toFixed 1, _c getVariable ["ace_medical_inCardiacArrest", false]]] call MED_check};
} forEach [["fentanyl_tenfold", "Overdose_Opioid"], ["morphine_tenfold", "Overdose_Opioid"], ["ketamine_tenfold", "Overdose_Ketamine"]];
private _l = _u get "lidocaine_overdose";
["G lidocaine 600 mg", format ["seizure state %1, serum %2, arrest %3, alive %4", _l getVariable ["ACME_lido_seizureState", "-"], _l getVariable ["ACME_lido_serumLevel", "-"], _l getVariable ["ace_medical_inCardiacArrest", false], alive _l]] call MED_info;
private _e = _u get "epinephrine_tenfold"; private _tE = _tOver getOrDefault ["epinephrine_tenfold", CBA_missionTime]; private _cl = _u get "control_lowbp";
private _m = {params ["_who", "_col"]; [_who, _col, _tE + 5, _tE + 60] call MED_mean};
["G epinephrine 10 mg into a line is felt at once", ([_e, 1] call _m) > ([_cl, 1] call _m) + 10 || {([_e, 2] call _m) > ([_cl, 2] call _m) + 10} || {([_e, 9] call _m) > 0},
    format ["heart rate %1, untreated %2, systolic %3, untreated %4, share of the minute in arrest %5", ([_e, 1] call _m) toFixed 0, ([_cl, 1] call _m) toFixed 0, ([_e, 2] call _m) toFixed 0, ([_cl, 2] call _m) toFixed 0, ([_e, 9] call _m) toFixed 2]] call MED_check;
private _nf = _u get "no_flush"; private _tN = _tOver get "no_flush";
["G epinephrine without a flush does nothing", (_n1 select 0) == 1 && {([_nf, "Epinephrine_IV"] call MED_admitted) == 0} && {count ([_nf] call MED_pending) == 1}, format ["%1 mg in the body after %2 s, %3 waiting in the line", [_nf, "Epinephrine_IV"] call MED_admitted, round (CBA_missionTime - _tN), count ([_nf] call MED_pending)]] call MED_check;
["G control: nobody touched the control", ([_u get "control"] call _doses) == 0 && {([_cp] call _doses) == 0} && {([_cl] call _doses) == 0}, "no drug in the three controls"] call MED_check;
{private _s = _x getVariable ["MED_samples", []]; if (_s isNotEqualTo []) then {private _z = _s select (count _s - 1); [format ["%1 at the end", _x getVariable "MED_id"], format ["HR %1 BP %2 RR %3 O2 %4 unconscious %5 arrest %6", round (_z select 1), round (_z select 2), (_z select 4) toFixed 1, round (_z select 5), _z select 8, _z select 9]] call MED_info}} forEach MED_cas;
MED_finished = true;
