// Shared helpers of the medication test. Every name starts with MED_.
// Every check is one line PASS, FAIL or SKIP. INFO lines are measurements.
MED_nPass = 0; MED_nFail = 0; MED_nSkip = 0;
MED_cas = []; MED_cases = []; MED_group = grpNull; MED_n = 0; MED_id = ""; MED_blockEnd = 1e9; MED_finished = false;

MED_log = {diag_log text ("MED|" + _this)};
MED_info = {params ["_name", "_txt"]; (format ["INFO|%1|%2", _name, _txt]) call MED_log};
// [name, true / false / "SKIP", detail]
MED_check = {
    params ["_name", ["_ok", false], ["_txt", ""]];
    private _word = "SKIP";
    if (_ok isEqualType true) then {_word = ["FAIL", "PASS"] select _ok};
    isNil {
        switch (_word) do {
            case "PASS": {MED_nPass = MED_nPass + 1};
            case "FAIL": {MED_nFail = MED_nFail + 1};
            default {MED_nSkip = MED_nSkip + 1};
        };
    };
    (format ["%1|%2|%3", _word, _name, _txt]) call MED_log;
};
MED_done = {
    (format ["INFO|skipped checks|%1", MED_nSkip]) call MED_log;
    (format ["DONE|%1|%2", MED_nPass, MED_nFail]) call MED_log;
};
// wait until the code is true, at most _mwMax real seconds; returns the last value of the code
MED_wait = {
    params ["_mwCode", "_mwMax"];
    private _mwT = diag_tickTime; private _mwOk = false;
    waitUntil {uiSleep 0.03; _mwOk = call _mwCode; _mwOk || {diag_tickTime - _mwT > _mwMax}};
    _mwOk
};
// Change the speed of time. The mod keeps its own clock for the age of a dose; it is told at once.
MED_acc = {setAccTime _this; call ACME_fnc_clinicalClockTick};
// that clock: the time a dose record is written with
MED_clock = {[true] call ACME_fnc_clinicalClock};
// wait some game seconds at a speed of time, never past the time limit of the block
MED_elapse = {
    params ["_gs", ["_acc", 4]];
    private _end = CBA_missionTime + _gs;
    _acc call MED_acc;
    waitUntil {uiSleep 0.05; CBA_missionTime >= _end || {diag_tickTime > MED_blockEnd - 12}};
    MED_speed call MED_acc;
    CBA_missionTime >= _end
};
// the speed of time while the medic works; MED_elapse comes back to it
MED_speed = 1;
MED_setSpeed = {MED_speed = _this; _this call MED_acc};
// round for the log
MED_r = {params ["_v", ["_d", 2]]; if (_v isEqualType 0) then {_v toFixed _d} else {str _v}};

// ---- the medic -------------------------------------------------------------------------------------------------
MED_medic = {
    disableUserInput true;
    player allowDamage false;
    player setVariable ["ace_medical_medicClass", 2, true];
    player setVariable ["ace_isEngineer", 1, true];
    call MED_resetMedic;
    player setPosATL [3996, 3996, 0];
};
MED_resetMedic = {
    removeAllWeapons player; removeAllItems player; removeAllAssignedItems player;
    removeVest player; removeBackpack player; removeHeadgear player; removeGoggles player;
    player addBackpack "B_Carryall_khk";
    clearItemCargoGlobal (backpackContainer player); clearMagazineCargoGlobal (backpackContainer player);
    (backpackContainer player) setMaxLoad 100000; // the test carries far more than a player can
    false call MED_keepPlain;
    [player, []] call ACME_fnc_narcStoreCommit;
    player setVariable ["ACME_flush_State", [], true];
};
// Once a second the mod moves every plain filled syringe from the player's bag into the Narc Box, and the plain push action
// goes with it (block K). A test of that action keeps its syringe plain until the push is over: true holds the move, false lets it run.
MED_keepPlain = {
    private _list = missionNamespace getVariable ["ACME_inventoryTracked", []];
    if (_this) then {ACME_inventoryTracked = _list - [player]} else {_list pushBackUnique player; ACME_inventoryTracked = _list};
};
// add items by class: a magazine is counted in doses, so one magazine is added full unless _ammo says less
MED_add = {
    params ["_cls", ["_n", 1], ["_ammo", -1], ["_who", player]];
    private _isMag = isClass (configFile >> "CfgMagazines" >> _cls);
    private _box = backpackContainer _who;
    if (isNull _box) then {_box = uniformContainer _who};
    if (isNull _box) exitWith {false};
    if (_isMag) then {
        if (_ammo < 0) then {_ammo = getNumber (configFile >> "CfgMagazines" >> _cls >> "count")};
        if (_who isEqualTo player && {getNumber (configFile >> "CfgMagazines" >> _cls >> "ACM_isSyringe") == 1}) then {true call MED_keepPlain};
        _box addMagazineAmmoCargo [_cls, _n, _ammo];
    } else {_box addItemCargoGlobal [_cls, _n]};
    true
};
// empty 10 mL syringes for _n prepared ones: with the setting "reusable syringe" one is enough. Returns how many were added
MED_empties = {
    params ["_n"];
    private _c = if (missionNamespace getVariable ["ACM_circulation_reusableSyringe", false]) then {1} else {_n};
    ["ACME_Syringe_10", _c] call MED_add;
    _c
};
// how much of a class a unit carries: doses of a magazine, pieces of an item
MED_stock = {
    params ["_who", "_cls"];
    private _n = 0;
    private _boxes = [uniformContainer _who, vestContainer _who, backpackContainer _who] select {!isNull _x};
    if (isClass (configFile >> "CfgMagazines" >> _cls)) then {
        {{if ((_x select 0) == _cls) then {_n = _n + (_x select 1)}} forEach (magazinesAmmoCargo _x)} forEach _boxes;
    } else {
        {_n = _n + ({_x == _cls} count (itemCargo _x))} forEach _boxes;
    };
    _n
};
// a filled syringe lies in the bag as a magazine, or as one row of the Narc Box store after the mod has registered it
MED_syringes = {
    params ["_drug", "_size"];
    private _cls = format ["ACME_Syringe_%1_%2", _size, _drug];
    private _mags = 0;
    {_mags = _mags + ({(_x select 0) == _cls} count (magazinesAmmoCargo _x))} forEach ([uniformContainer player, vestContainer player, backpackContainer player] select {!isNull _x});
    private _rows = {(_x param [0, ""]) == _drug && {(_x param [1, 0]) == _size} && {(_x param [13, ""]) == "inventoryB279"}} count (player getVariable ["ACME_narcStore", []]);
    _mags + _rows
};
MED_settings = {
    ["settings", [
        "ACME_flushReqEnabled", "ACME_flushReqMeds", "ACM_circulation_IVComplications", "ACM_circulation_reusableSyringe", "ACME_hcEff_medications",
        "ace_medical_treatment_allowSharedEquipment", "ace_medical_treatment_advancedMedication", "ace_medical_ivFlowRate",
        "ACME_sys_nrb", "ACME_vesicant_enabled", "ACM_infection_infectionEnabled", "ACM_CBRN_enable", "ace_medical_gui_maxDistance"
    ] apply {[_x, missionNamespace getVariable [_x, "nil"]]}] call MED_info;
    // How fast game time runs at 4x: the whole test counts on it. The age of a dose does not follow game time but the
    // clock of the mod. That clock goes by serverTime, unless the setting "clinical time basis" says in-game time.
    private _measure = {
        4 call MED_acc;
        uiSleep 0.5;
        private _a = [CBA_missionTime, serverTime, call MED_clock]; private _r = diag_tickTime;
        uiSleep 3;
        private _b = [CBA_missionTime, serverTime, call MED_clock]; private _d = diag_tickTime - _r;
        1 call MED_acc;
        [0, 1, 2] apply {((_b select _x) - (_a select _x)) / _d}
    };
    private _f = call _measure;
    ["game time runs faster with setAccTime 4", (_f select 0) > 2.5, format ["factor %1, fps %2", (_f select 0) toFixed 2, round diag_fps]] call MED_check;
    ["clocks at 4x with the settings as they are", format ["game time %1, serverTime %2, drug clock %3, basis setting %4", (_f select 0) toFixed 2, (_f select 1) toFixed 2, (_f select 2) toFixed 2,
        ["ACME_clinicalTimeBasis", "server"] call CBA_settings_fnc_get]] call MED_info;
    // Without this the drugs would age in real seconds while everything else runs four times as fast.
    if ((_f select 2) < 0.85 * (_f select 0)) then {
        ["ACME_clinicalTimeBasis", 1, 0, "server"] call CBA_settings_fnc_set; // for this run only, nothing is saved
        call ACME_fnc_clinicalTimingSync;
        uiSleep 0.5;
        _f = call _measure;
        ["the setting clinical time basis is now in-game time", format ["game time %1, serverTime %2, drug clock %3", (_f select 0) toFixed 2, (_f select 1) toFixed 2, (_f select 2) toFixed 2]] call MED_info;
    };
    ["the drug clock runs as fast as game time", [_f select 2, _f select 0, 0.1] call MED_near, format ["drug clock %1, game time %2; when this fails the peak and end checks below mean nothing", (_f select 2) toFixed 2, (_f select 0) toFixed 2]] call MED_check;
};
// The mod works out the vital signs of one casualty in each frame, and counts at most 5 s for each turn. With few
// frames and 4x speed a turn takes longer, and then game time is lost for bags and vital signs.
MED_gap = 0;

// ---- casualties ------------------------------------------------------------------------------------------------
MED_vit = {
    params ["_u"];
    private _bp = [_u] call ace_medical_status_fnc_getBloodPressure;
    [
        _u getVariable ["ace_medical_heartRate", 80], _bp param [1, 0], _bp param [0, 0],
        _u getVariable ["ACM_breathing_RespirationRate", 18], _u getVariable ["ace_medical_spo2", 99],
        _u getVariable ["ace_medical_pain", 0], _u getVariable ["ace_medical_painSuppress", 0],
        [0, 1] select (_u getVariable ["ACE_isUnconscious", false]), [0, 1] select (_u getVariable ["ace_medical_inCardiacArrest", false]),
        _u getVariable ["ace_medical_bloodVolume", 6], [0, 1] select alive _u
    ]
};
// Column names for MED_mean: 0 time, 1 heart rate, 2 systolic, 3 diastolic, 4 breathing rate, 5 oxygen, 6 pain,
// 7 pain suppression, 8 unconscious, 9 cardiac arrest, 10 blood volume, 11 alive
// It stores a sample every 2 s of game time and logs one line per casualty every 10 s of game time.
MED_sampler = {
    private _next = 0; private _nextLog = 0;
    while {true} do {
        if (CBA_missionTime >= _next) then {
            private _now = CBA_missionTime;
            _next = _now + 2;
            private _log = _now >= _nextLog;
            if (_log) then {_nextLog = _now + 10};
            {
                if (isNull _x) then {continue};
                private _u = _x;
                private _v = [_u] call MED_vit;
                if (alive _u) then {MED_gap = MED_gap max (_now - (_u getVariable ["ace_medical_vitals_lastTimeUpdated", _now]))};
                // an overdose record lasts only some minutes; its name is kept
                private _od = _u getVariable ["MED_overdoses", []];
                {if (((_x select 0) find "Overdose") == 0) then {_od pushBackUnique (_x select 0)}} forEach (_u getVariable ["ace_medical_medications", []]);
                _u setVariable ["MED_overdoses", _od];
                (_u getVariable ["MED_samples", []]) pushBack ([_now] + _v);
                if (_log) then {
                    private _drug = (_u getVariable ["MED_watch", []]) apply {[_x, ([_u, _x, false] call ACME_fnc_medicationCountCompat) toFixed 2]};
                    private _more = (_u getVariable ["MED_vars", []]) apply {private _q = _u getVariable [_x, "-"]; [_x, if (_q isEqualType 0) then {_q toFixed 3} else {_q}]};
                    (format ["VIT|%1|%2|HR %3|BP %4/%5|RR %6|O2 %7|pain %8 sup %9|unc %10|arr %11|bv %12|%13|%14", _u getVariable ["MED_id", "?"], round _now,
                        round (_v select 0), round (_v select 1), round (_v select 2), (_v select 3) toFixed 1, round (_v select 4),
                        (_v select 5) toFixed 2, (_v select 6) toFixed 2, _v select 7, _v select 8, (_v select 9) toFixed 2, _drug, _more]) call MED_log;
                };
            } forEach MED_cas;
        };
        uiSleep 0.05;
    };
};
// the mean of one column between two times; -999 when there is no sample
MED_mean = {
    params ["_u", "_col", "_t0", "_t1"];
    private _s = (_u getVariable ["MED_samples", []]) select {(_x select 0) >= _t0 && {(_x select 0) <= _t1}};
    if (_s isEqualTo []) exitWith {-999};
    private _sum = 0;
    {_sum = _sum + (_x select _col)} forEach _s;
    _sum / count _s
};
// Create one casualty. The state is set later by MED_states, when the mod has finished its own start-up of the unit.
MED_newCas = {
    params ["_id", ["_state", "none"], ["_opts", createHashMap]];
    private _i = MED_n; MED_n = MED_n + 1;
    private _u = MED_group createUnit ["B_Soldier_F", [3960 + 4 * (_i mod 12), 4010 + 4 * floor (_i / 12), 0], [], 0, "CAN_COLLIDE"];
    _u setPosATL [3960 + 4 * (_i mod 12), 4010 + 4 * floor (_i / 12), 0];
    _u disableAI "ALL"; _u setDir 0;
    removeAllWeapons _u; removeAllItems _u; removeAllAssignedItems _u; removeVest _u; removeBackpack _u; removeHeadgear _u; removeGoggles _u;
    _u setVariable ["MED_id", MED_id + "_" + _id]; _u setVariable ["MED_state", _state]; _u setVariable ["MED_opts", _opts];
    _u setVariable ["MED_samples", []];
    // an untouched AI has no running vital signs in the mod: one small wound starts them
    [_u, 0.35, "rightleg", "stab"] call ace_medical_fnc_addDamageToUnit;
    _u allowDamage false;
    MED_cas pushBack _u;
    _u
};
MED_setPain = {params ["_u", "_p"]; [_u, _p - (_u getVariable ["ace_medical_pain", 0])] call ace_medical_fnc_adjustPainLevel};
// access through the event the insertion itself sends at its end. Types: 1 16G, 2 14G, 3 EZ-IO, 4 FAST1. Site 1 is the middle.
MED_line = {
    params ["_u", "_part", ["_type", 1], ["_iv", true], ["_site", 1]];
    ["ACM_circulation_setIVLocal", [player, _u, _part, _type, _iv, _site], _u] call CBA_fnc_targetEvent;
};
MED_blood = {
    params ["_u", "_l"];
    _u setVariable ["ACM_circulation_Blood_Volume", _l, true];
    _u setVariable ["ace_medical_bloodVolume", _l, true];
};
// put all casualties in their start state; the setup writes variables directly, the treatments under test do not
MED_states = {
    uiSleep 1.5;
    {
        private _u = _x;
        private _o = _u getVariable "MED_opts";
        isNil {
            _u setVariable ["ACM_core_BodyWeight", 83, true];
            _u setVariable ["ACM_core_TargetVitals_HeartRate", 77, true];
            _u setVariable ["ACM_core_TargetVitals_RespirationRate", 18, true];
            _u setVariable ["ACM_core_TargetVitals_OxygenSaturation", 99, true];
            _u setVariable ["ACM_circulation_BloodType", _o getOrDefault ["blood", 0], true];
            [_u, 6] call MED_blood;
            _u setVariable ["ace_medical_woundBleeding", 0, true];
            [_u, 0] call MED_setPain;
            {([_u] + _x) call MED_line} forEach (_o getOrDefault ["lines", []]);
            {_u setVariable [_x select 0, _x select 1, true]} forEach (_o getOrDefault ["vars", []]);
            switch (_u getVariable "MED_state") do {
                case "pain": {[_u, 0.7] call MED_setPain};
                case "lowbp": {[_u, 4.4] call MED_blood};
                case "slow": {_u setVariable ["ACM_core_TargetVitals_HeartRate", 48, true]};
                case "svt": {[objNull, _u, 104, "SVT", 190] call ACME_fnc_rhythmToggle};
                case "afib": {[objNull, _u, 100, "AFib RVR", 150] call ACME_fnc_rhythmToggle};
                case "torsades": {[objNull, _u, 102, "Torsades", 180] call ACME_fnc_rhythmToggle};
                // 2.6 L of citrate blood bring the calcium to about 0.87. Each litre also takes 20 beats from the pulse until
                // calcium is given, so the pulse starts higher: without that the heart would stop in both casualties.
                case "lowca": {
                    _u setVariable ["ACM_circulation_TransfusedBlood_Volume", 2.6, true];
                    _u setVariable ["ACM_core_TargetVitals_HeartRate", 125, true];
                };
                case "lewisite": {_u setVariable ["ACM_CBRN_Chemical_Lewisite_Buildup", 60, true]};
                case "sarin": {_u setVariable ["ACM_CBRN_Chemical_Sarin_Buildup", 60, true]};
                case "lowo2": {_u setVariable ["ACM_core_TargetVitals_OxygenSaturation", 86, true]};
                // (he stays unconscious after the fit: without an airway he is dead before a drug with a late peak works)
                case "seizure": {
                    [_u, "debugSeizure", [player, _u]] call ACME_fnc_ownerDispatch;
                    [{(_this select 0) setVariable ["ACM_airway_AirwayItem_Oral", "SGA", true]}, [_u], 45] call CBA_fnc_waitAndExecute;
                };
                case "uncon": {[_u, true, 5, false] call ace_medical_fnc_setUnconscious};
                case "opioid": {
                    // four times the largest safe muscle dose of fentanyl, given by the mod's own event
                    ["ace_medical_treatment_medicationLocal", [_u, "rightleg", "Fentanyl", 0.72, false], _u] call CBA_fnc_targetEvent;
                };
                default {};
            };
        };
    } forEach MED_cas;
    ["casualties", (MED_cas apply {[_x getVariable "MED_id", _x getVariable "MED_state"]})] call MED_info;
};
// the vital signs of every casualty must be running, or nothing below means anything
MED_loops = {
    private _bad = MED_cas select {alive _x && {CBA_missionTime - (_x getVariable ["ace_medical_vitals_lastTimeUpdated", -100]) > 8}};
    [format ["%1 vital signs run on every casualty", MED_id], _bad isEqualTo [], format ["%1 casualties, stopped: %2", count MED_cas, _bad apply {_x getVariable "MED_id"}]] call MED_check;
    MED_gap = 0; // measured from here on; the start-up of the units does not count
};

// ---- treating --------------------------------------------------------------------------------------------------
MED_goto = {
    params ["_u", ["_d", 1.1]];
    private _p = getPosATL _u;
    player setPosATL [(_p select 0) - _d, _p select 1, 0]; player setDir 90; player setVelocity [0, 0, 0];
    uiSleep 0.12;
};
MED_noDialog = {for "_i" from 1 to 10 do {if (!dialog) exitWith {}; closeDialog 0; uiSleep 0.04;}};
MED_bar = {!isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])};
// The treatment entry of the medical menu. Returns [offered, started, a progress bar was seen, last code].
// _cancel: game seconds after which the bar is closed as the Escape key does (-1 never). _during: code run at that moment instead.
MED_treat = {
    params ["_u", "_part", "_act", ["_cancel", -1], ["_during", {closeDialog 0}], ["_max", 25]];
    call MED_noDialog;
    [_u] call MED_goto;
    // What the medic carries reaches ACE's list one frame after it was put in his bag.
    [{[player, _u, _part, _act] call ace_medical_treatment_fnc_canTreat}, 1] call MED_wait;
    private _can = false; private _st = false; private _seen = false;
    isNil {
        _can = [player, _u, _part, _act] call ace_medical_treatment_fnc_canTreatCached;
        if (isNil "_can") then {_can = false};
        if (_can) then {
            private _r = [player, _u, _part, _act] call ace_medical_treatment_fnc_treatment;
            _st = if (isNil "_r") then {true} else {_r isEqualTo true};
        };
        _seen = call MED_bar;
    };
    if (!_can || {!_st}) exitWith {false call MED_keepPlain; [_can, _st, false]};
    if (!_seen) then {_seen = [MED_bar, 0.5] call MED_wait};
    if (_cancel >= 0) then {
        private _g = CBA_missionTime + _cancel;
        [{CBA_missionTime >= _g || {!(call MED_bar)}}, _max] call MED_wait;
        isNil _during;
    };
    [{!(call MED_bar)}, _max] call MED_wait;
    uiSleep 0.1;
    false call MED_keepPlain;
    [_can, _st, _seen]
};
MED_admitted = {params ["_u", "_class"]; (_u getVariable ["ACME_medicationAdmitted", createHashMap]) getOrDefault [_class, 0]};
MED_near = {params ["_a", "_b", ["_rel", 0.02], ["_abs", 0.001]]; abs (_a - _b) <= ((abs _b) * _rel) max _abs};
MED_medCfg = {params ["_class", "_key"]; getNumber (configFile >> "ACM_Medication" >> "Medications" >> _class >> _key)};
MED_conc = {params ["_drug"]; getNumber (configFile >> "ACM_Medication" >> "Concentration" >> _drug >> "concentration")};
MED_vialMl = {params ["_drug"]; getNumber (configFile >> "ACM_Medication" >> "Concentration" >> _drug >> "volume")};
MED_records = {params ["_u", "_class"]; (_u getVariable ["ace_medical_medications", []]) select {(_x select 0) == _class}};
MED_pending = {params ["_u"]; _u getVariable ["ACME_pendingFlush", []]};

// Remember one given dose, check its record against the config, and check its effect later in MED_evaluate.
// [name, casualty, medication class, control casualty, time of the dose]
MED_case = {
    params ["_name", "_u", "_class", "_ctrl", "_t0"];
    private _rec = [];
    // the record has the time of the mod's own clock
    private _off = (call MED_clock) - CBA_missionTime;
    [{_rec = ([_u, _class] call MED_records) select {(_x select 1) - _off >= _t0 - 1.5}; _rec isNotEqualTo []}, 2] call MED_wait;
    if (_rec isEqualTo []) exitWith {
        [_name + " record", false, format ["no record of %1 in ace_medical_medications", _class]] call MED_check;
    };
    _rec = +(_rec select (count _rec - 1));
    private _peak = [_class, "timeTillMaxEffect"] call MED_medCfg;
    private _tis = [_class, "timeInSystem"] call MED_medCfg;
    [_name + " record has the times of the config", [_rec select 2, _peak, 0.02, 1] call MED_near && {[_rec select 3, _tis, 0.02, 1] call MED_near},
        format ["peak %1 s (config %2), in system %3 s (config %4), plateau %5 s, heart rate %6, pain %7, breathing %8, share of the full dose %9",
            [_rec select 2] call MED_r, _peak, [_rec select 3] call MED_r, _tis, [_rec select 8] call MED_r, [_rec select 4] call MED_r, [_rec select 5] call MED_r, [_rec select 9] call MED_r, [_rec select 12] call MED_r]] call MED_check;
    private _w = _u getVariable ["MED_watch", []]; _w pushBackUnique _class; _u setVariable ["MED_watch", _w];
    MED_cases pushBack [_name, _u, _class, _ctrl, _t0, _rec];
};
// The effect of every remembered dose, against an untreated casualty in the same state over the same seconds.
MED_evaluate = {
    private _end = CBA_missionTime;
    {
        _x params ["_name", "_u", "_class", "_ctrl", "_t0", "_rec"];
        private _tPeak = _t0 + (_rec select 2);
        private _tFlat = (_tPeak + ((_rec select 8) max 6)) min _end;
        if (_tFlat - _tPeak < 3) then {
            [_name + " effect", "SKIP", format ["its peak comes %1 s after the dose, the block ended %2 s after it", round (_rec select 2), round (_end - _t0)]] call MED_check;
        } else {
            // The strongest stretch of 20 s from half way to the peak on. (Over the whole plateau something else takes over:
            // one put to sleep loses his airway, then low oxygen drives the breathing up again.) A stretch in which either
            // of the two is in cardiac arrest or dead says nothing about the drug.
            private _d = {
                params ["_col", ["_want", 0]];
                private _b = [_u, _col, _t0 - 12, _t0] call MED_mean; private _e = [_ctrl, _col, _t0 - 12, _t0] call MED_mean;
                private _best = [-999, -999, _b, -999, _e];
                if (-999 in [_b, _e]) exitWith {_best};
                private _from = _t0 + 0.5 * (_rec select 2);
                while {_from < _tFlat} do {
                    private _to = (_from + 20) min _tFlat;
                    if (([_u, 9, _from, _to] call MED_mean) == 0 && {([_ctrl, 9, _from, _to] call MED_mean) == 0}
                        && {([_u, 11, _from, _to] call MED_mean) == 1} && {([_ctrl, 11, _from, _to] call MED_mean) == 1}) then {
                        private _a = [_u, _col, _from, _to] call MED_mean; private _c = [_ctrl, _col, _from, _to] call MED_mean;
                        private _diff = (_a - _b) - (_c - _e);
                        if ((_best select 0) == -999 || {[abs _diff > abs (_best select 0), _diff * _want > (_best select 0) * _want] select (_want != 0)}) then {_best = [_diff, _a, _b, _c, _e]};
                    };
                    _from = _from + 20;
                };
                _best
            };
            private _t = "change against the control %1 (casualty %3 -> %2, control %5 -> %4), the dose asks for %6";
            {
                _x params ["_what", "_col", "_want", "_least"];
                private _r = [_col, _want] call _d;
                private _txt = format ([_t] + (_r apply {_x toFixed 1}) + [_want toFixed 1]);
                if ((_r select 0) == -999) then {
                    [format ["%1 %2", _name, _what], "SKIP", "too few samples, in cardiac arrest or dead"] call MED_check;
                } else {
                    if (abs _want >= _least) then {
                        [format ["%1 %2 goes the right way", _name, _what], (_r select 0) * _want > 0 && {abs (_r select 0) >= 0.25 * (abs _want min 40)}, _txt] call MED_check;
                    } else {
                        [format ["%1 %2, no direct effect in the config", _name, _what], _txt] call MED_info;
                    };
                };
            } forEach [["heart rate", 1, _rec select 4, 4], ["breathing rate", 4, _rec select 9, 2], ["systolic pressure", 2, 0, 1], ["oxygen", 5, 0, 1]];
            if ((_rec select 5) >= 0.05) then {
                private _sup = [_u, 7, _tPeak, _tFlat] call MED_mean; private _supC = [_ctrl, 7, _tPeak, _tFlat] call MED_mean;
                [_name + " takes pain away", _sup - _supC >= 0.5 * ((_rec select 5) min 1),
                    format ["pain suppression %1, control %2, the dose asks for %3; pain left %4, control %5", _sup toFixed 2, _supC toFixed 2, (_rec select 5) toFixed 2,
                        ([_u, 6, _tPeak, _tFlat] call MED_mean) toFixed 2, ([_ctrl, 6, _tPeak, _tFlat] call MED_mean) toFixed 2]] call MED_check;
            };
        };
        // The end of the effect. Most drugs fade by a half-life of their own and are far from gone at "in system";
        // for those the rest is worked out here. The others are at zero then.
        private _left = [_u, _class, false] call ACME_fnc_medicationCountCompat;
        private _age = _end - _t0;
        private _life = [_class] call ACME_fnc_medicationHalfLife;
        private _half = if (_life isEqualTo []) then {0} else {(_life param [1, _life select 0]) * ((missionNamespace getVariable ["ACME_clinicalTiming", []]) param [0, 1])};
        private _rest = -1;
        if (_half > 0) then {
            if (_age >= (_rec select 2) + (_rec select 8) + 30) then {_rest = (_rec select 12) * 0.5 ^ ((_age - (_rec select 2) - (_rec select 8)) / _half)};
        } else {
            if (_age >= (_rec select 3) + 8) then {_rest = 0};
        };
        if (_rest >= 0) then {
            private _n = count ([_u, _class] call MED_records);
            private _txt = format ["%1 s after the dose, %2 s in system, half-life %3 s, effect left %4, expected %5, records %6", round _age, round (_rec select 3), round _half, _left toFixed 3, _rest toFixed 3, _n];
            if (_n > 1) then {[_name + " fades, more than one dose", _txt] call MED_info} else {[_name + " fades as fast as it should", abs (_left - _rest) <= 0.1 * _rest + 0.05, _txt] call MED_check};
        } else {
            [_name + " still works at the end", format ["%1 of %2 s, effect %3", round (_end - _t0), round (_rec select 3), _left toFixed 2]] call MED_info;
        };
    } forEach MED_cases;
    {
        private _s = _x getVariable ["MED_samples", []];
        private _hr = _s apply {_x select 1};
        if (_hr isNotEqualTo []) then {
            [format ["%1 whole run", _x getVariable "MED_id"], format ["heart rate %1 to %2, unconscious %3 of %4 samples, arrest %5, alive %6", round selectMin _hr, round selectMax _hr,
                {(_x select 8) > 0} count _s, count _s, {(_x select 9) > 0} count _s, alive _x]] call MED_info;
        };
    } forEach MED_cas;
};
// Give an item through its treatment: the item must go once and the dose must arrive once.
// _add [class, pieces] is put in the medic's bag first. Returns the time of the dose, or -1.
MED_giveItem = {
    params ["_name", "_u", "_part", "_act", "_add", "_class", "_mg", "_ctrl"];
    _add params ["_cls", ["_n", 1]];
    [_cls, _n] call MED_add;
    uiSleep 0.05;
    private _s0 = [player, _cls] call MED_stock; private _a0 = [_u, _class] call MED_admitted;
    private _r = [_u, _part, _act] call MED_treat;
    private _t0 = CBA_missionTime;
    if !(_r select 1) exitWith {
        [_name + " is offered and starts", false, format ["offered %1, started %2, action %3, item %4, carried %5", _r select 0, _r select 1, _act, _cls, _s0]] call MED_check;
        -1
    };
    if (_mg > 0) then {[{([_u, _class] call MED_admitted) > _a0}, 1.5] call MED_wait};
    private _used = _s0 - ([player, _cls] call MED_stock); private _got = ([_u, _class] call MED_admitted) - _a0;
    [_name + " takes the item once", _used == 1, format ["%1: %2 before, used %3", _cls, _s0, _used]] call MED_check;
    if (_mg > 0) then {
        [_name + " gives the dose once", [_got, _mg] call MED_near, format ["%1: %2 mg arrived, %3 expected", _class, [_got, 3] call MED_r, _mg]] call MED_check;
    };
    if (_got > 0) then {[_name, _u, _class, _ctrl, _t0] call MED_case};
    _t0
};
// Flush one line in one step, as the click on the site in the Narc Box does it. Returns how many flushes were used.
MED_flush = {
    params ["_u", "_part", ["_site", 1]];
    ["ACME_SalineFlush_10", 1] call MED_add;
    uiSleep 0.05;
    private _s0 = [player, "ACME_SalineFlush_10"] call MED_stock;
    isNil {[player, _u, _part, ["flushLine", _site]] call ACME_fnc_salineFlush};
    [{([_u] call MED_pending) isEqualTo []}, 1.5] call MED_wait;
    _s0 - ([player, "ACME_SalineFlush_10"] call MED_stock)
};

// ---- drugs of the syringes and the Narc Box: the start state in which the effect shows -------------------------------
MED_drugState = {
    params ["_drug"];
    switch (true) do {
        case (_drug in ["Morphine", "Fentanyl", "Ketamine"]): {"pain"};
        case (_drug in ["Epinephrine", "EpinephrineCardiac", "Norepinephrine"]): {"lowbp"};
        case (_drug == "Adenosine"): {"svt"};
        case (_drug in ["Amiodarone", "Esmolol"]): {"afib"};
        case (_drug == "Atropine"): {"slow"};
        case (_drug in ["CalciumChloride", "CalciumGluconate"]): {"lowca"};
        case (_drug == "Dimercaprol"): {"lewisite"};
        default {"none"};
    }
};
// the syringe size and the mL that hold one full dose of the config, but never more than one vial
MED_drugMl = {
    params ["_drug", "_class"];
    private _ml = 1;
    private _conc = [_drug] call MED_conc;
    private _full = if (isClass (configFile >> "ACM_Medication" >> "Medications" >> _class)) then {[_class, "maxEffectDose"] call MED_medCfg} else {0};
    if (_full > 0 && {_conc > 0}) then {_ml = _full / _conc};
    // the store keeps hundredths of a mL
    ((round (100 * (_ml min ([_drug] call MED_vialMl) min 10))) / 100) max 0.1
};
MED_drugSize = {params ["_ml"]; private _s = [1, 3, 5, 10]; _s select ((_s findIf {_x >= _ml - 0.0001}) max 0)};
// the state variables a drug changes besides the vital signs; run at the end of a block
MED_special = {
    params ["_name", "_drug", "_u", "_ctrl", "_t0"];
    private _circ = {params ["_c", "_k"]; (_c getVariable ["ACME_circ_State", createHashMap]) getOrDefault [_k, -1]};
    switch (true) do {
        case (_drug == "Adenosine"): {
            private _a = [_u] call ACME_fnc_rhythmGet; private _b = [_ctrl] call ACME_fnc_rhythmGet;
            // B452: only into a vein. Block D gives it into a muscle, block B names the route at the end.
            if ((_name select [0, 2]) == "D " || {(_name select [(count _name) - 3]) == " IM"}) then {
                [_name + " into a muscle leaves the fast rhythm (SVT)", _b isEqualTo 104 && {_a isEqualTo 104}, format ["rhythm %1, untreated %2", _a, _b]] call MED_check;
            } else {
                [_name + " ends the fast rhythm (SVT)", _b isEqualTo 104 && {!(_a isEqualTo 104)}, format ["rhythm %1, untreated %2", _a, _b]] call MED_check;
            };
        };
        case (_drug in ["Amiodarone", "Esmolol"]): {
            private _a = [_u] call ACME_fnc_rhythmGet; private _b = [_ctrl] call ACME_fnc_rhythmGet;
            [_name + " slows the fast atrial fibrillation", _b isEqualTo 100 && {!(_a isEqualTo 100)}, format ["rhythm %1 (103 is the slowed form), untreated %2, peak effect asked 0.35 to 0.4", _a, _b]] call MED_check;
        };
        case (_drug in ["CalciumChloride", "CalciumGluconate"]): {
            private _a = [_u, "ionizedCa"] call _circ; private _b = [_ctrl, "ionizedCa"] call _circ;
            if (_a < 0 || {_b < 0}) then {[_name + " raises the calcium", "SKIP", format ["no ionizedCa in ACME_circ_State (%1, %2)", _a, _b]] call MED_check}
            else {[_name + " raises the calcium", _a > _b + 0.02, format ["ionized calcium %1, untreated %2", _a toFixed 3, _b toFixed 3]] call MED_check};
        };
        case (_drug == "Dimercaprol"): {
            private _a = _u getVariable ["ACM_CBRN_Chemical_Lewisite_Buildup", 0]; private _b = _ctrl getVariable ["ACM_CBRN_Chemical_Lewisite_Buildup", 0];
            [_name + " lowers the lewisite", _a < _b - 0.5, format ["build-up %1, untreated %2, 60 at the start", _a toFixed 1, _b toFixed 1]] call MED_check;
        };
        case (_drug == "Rocuronium"): {
            private _rr = [_u, 4, _t0 + 75, _t0 + 150] call MED_mean;
            [_name + " stops the breathing", _rr >= 0 && {_rr < 4}, format ["breathing rate %1 between 75 and 150 s, paralysed %2", _rr toFixed 1, _u getVariable ["ACME_roc_paralyzed", "-"]]] call MED_check;
        };
        case (_drug in ["Epinephrine", "EpinephrineCardiac", "Norepinephrine"]): {
            // the highest pressure: a full epinephrine push can stop a heart that beats soon after (ACM's "unstable" dose)
            private _top = {
                params ["_who"];
                private _s = (_who getVariable ["MED_samples", []]) select {(_x select 0) >= _t0 && {(_x select 0) <= _t0 + 120}};
                (selectMax ([0] + (_s apply {_x select 2}))) - ([_who, 2, _t0 - 12, _t0] call MED_mean)
            };
            private _a = [_u] call _top; private _b = [_ctrl] call _top;
            private _txt = format ["highest systolic in 120 s %1 above the start, untreated %2", _a toFixed 1, _b toFixed 1];
            if (_drug == "Norepinephrine") then {
                // by design it does less in a casualty who has lost blood, and nothing at 3.6 L: volume first
                // (fn_tbiVolumeFraction.sqf). These casualties have 4.4 L: about half of it gets through.
                private _share = [_u] call ACME_fnc_tbiVolumeFraction;
                [_name + " is held back without volume", _share > 0.3 && {_share < 0.8} && {_a < _b + 25}, format ["%1; share of the pressor that gets through %2", _txt, _share toFixed 2]] call MED_check;
            } else {[_name + " raises the pressure", _a > _b + 2, _txt] call MED_check};
        };
        case (_drug in ["Propofol", "Midazolam", "Ketamine"]): {
            [_name + " sedation", format ["sedated %1, unconscious %2, untreated unconscious %3", _u getVariable ["ACME_ket_sedated", "-"], _u getVariable ["ACE_isUnconscious", false], _ctrl getVariable ["ACE_isUnconscious", false]]] call MED_info;
        };
        default {};
    };
};

// ---- fluids -----------------------------------------------------------------------------------------------------------
MED_bags = {params ["_u", ["_part", "leftarm"]]; (_u getVariable ["ACM_circulation_IV_Bags", createHashMap]) getOrDefault [_part, []]};
MED_menuOpen = {
    params ["_u", ["_part", "leftarm"]];
    call MED_noDialog;
    [_u] call MED_goto;
    isNil {[player, _u, _part, "OpenTransfusionMenu"] call ace_medical_treatment_fnc_treatment};
    private _ok = [{!isNull (findDisplay 86000)}, 5] call MED_wait;
    uiSleep 0.15;
    if (_ok) then {
        isNil {ACM_circulation_TransfusionMenu_Selected_Inventory = 0; [false] call ACM_circulation_fnc_TransfusionMenu_SwitchTargetInventory};
        uiSleep 0.1;
    };
    _ok
};
MED_menuSelect = {
    disableSerialization;
    params ["_item"];
    private _l = (findDisplay 86000) displayCtrl 86005; private _row = -1;
    for "_i" from 0 to ((lbSize _l) - 1) do {if ((((_l lbData _i) splitString "|") param [0, ""]) == _item) exitWith {_row = _i}};
    if (_row >= 0) then {isNil {_l lbSetCurSel _row}};
    _row
};
// The Add Bag button. Returns true when its bar was seen. _cancel as in MED_treat.
MED_menuAdd = {
    params [["_cancel", -1]];
    isNil {[] call ACM_circulation_fnc_TransfusionMenu_AddBag};
    private _seen = [MED_bar, 1.2] call MED_wait;
    if (_seen && {_cancel >= 0}) then {
        private _g = CBA_missionTime + _cancel;
        [{CBA_missionTime >= _g || {!(call MED_bar)}}, 12] call MED_wait;
        closeDialog 0;
    };
    [{!(call MED_bar)}, 12] call MED_wait;
    uiSleep 0.4;
    _seen
};
// volume, fluid name and blood type of a fluid class of the game's config
MED_fluid = {
    params ["_data"];
    private _c = configFile >> "ace_medical_treatment" >> "IV" >> _data;
    private _base = configFile >> "ace_medical_treatment" >> "IV";
    private _type = if (isText (_c >> "type")) then {getText (_c >> "type")} else {getText (_base >> "type")};
    private _vol = if (isNumber (_c >> "volume")) then {getNumber (_c >> "volume")} else {getNumber (_base >> "volume")};
    private _bt = if (isNumber (_c >> "bloodtype")) then {getNumber (_c >> "bloodtype")} else {-1};
    [_type, _vol, _bt]
};
// what the Add Bag button does when its bar is full. The item is taken here because the button takes it before the bar.
MED_hang = {
    params ["_u", "_item", "_action", ["_part", "leftarm"], ["_iv", true], ["_site", 1]];
    isNil {
        (backpackContainer player) addItemCargoGlobal [_item, -1];
        [player, _u, _part, _action, objNull, _item, _iv, _site] call ace_medical_treatment_fnc_ivBag;
    };
};
MED_vols = {
    params ["_u"];
    ["ACM_circulation_Blood_Volume", "ACM_circulation_Plasma_Volume", "ACM_circulation_Saline_Volume", "ACM_circulation_TransfusedBlood_Volume", "ACM_circulation_HemolyticReaction_Volume"]
        apply {_u getVariable [_x, 0]}
};
