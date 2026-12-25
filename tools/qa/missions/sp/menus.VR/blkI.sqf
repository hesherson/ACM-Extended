// Block I: every CBA setting of the mod. Each value is set the way the server's settings page does it: CBA's own set
// function, source "server", highest priority. Nothing is stored, and every setting goes back to what it was.
disableSerialization;

// (the parts of this block; what is left at a time-out is logged as SKIP)
MNU_todo = ["settings: names, defaults and lists", "settings, one at a time", "settings together, by category", "all settings at once, and back"];
// ---- the list, from CBA itself ----
private _all = (missionNamespace getVariable ["cba_settings_allSettings", []]) select {
    private _n = toLowerANSI _x;
    private _e = cba_settings_default getVariable [_x, []];
    private _cat = _e param [4, ""];
    if (_cat isEqualType []) then {_cat = _cat param [0, ""]};
    (_n select [0, 4]) in ["acm_", "acme"] || {((toLowerANSI _cat) select [0, 3]) == "acm"}
};
private _restart = missionNamespace getVariable ["cba_settings_needRestart", []];
private _kinds = createHashMap;
{private _k = (cba_settings_default getVariable [_x, []]) param [2, "?"]; _kinds set [_k, 1 + (_kinds getOrDefault [_k, 0])]} forEach _all;
(format ["settings of the mod: %1, kinds %2, need a restart: %3", count _all, _kinds, count (_all select {toLower _x in _restart})]) call MNU_info;
["settings were found", count _all > 100, format ["%1 settings", count _all]] call MNU_check;

// ---- text and value rules of each setting ----
private _noName = []; private _noTip = []; private _noCat = []; private _badDefault = []; private _listBad = []; private _title = []; private _names = createHashMap; private _twins = [];
{
    (cba_settings_default getVariable [_x, []]) params ["_def", "", "_type", "_data", "_cat", "_name", "_tip", "", "", ["_sub", ""]];
    if (isNil "_name" || {_name call MNU_labelRaw} || {_name == _x}) then {_noName pushBack _x} else {
        private _key = format ["%1/%2/%3", _cat, _sub, _name];
        if (_key in _names) then {_twins pushBack format ["'%1': %2 and %3", _name, _x, _names get _key]};
        _names set [_key, _x];
        if !(_name call MNU_titleOk) then {_title pushBack _name};
    };
    if (isNil "_tip" || {_tip == ""} || {_tip == _name}) then {_noTip pushBack _x};
    if (isNil "_cat" || {(if (_cat isEqualType []) then {_cat param [0, ""]} else {_cat}) call MNU_labelRaw}) then {_noCat pushBack _x};
    if !([_x, _def] call cba_settings_fnc_check) then {_badDefault pushBack _x};
    if (toUpper _type == "LIST") then {
        _data params [["_values", []], ["_labels", []]];
        if (count _values < 2 || {count _values != count _labels} || {(_labels findIf {(if (_x isEqualType "") then {_x} else {str _x}) call MNU_labelRaw}) >= 0}) then {_listBad pushBack _x};
    };
} forEach _all;
["settings: every one has a translated name", _noName isEqualTo [], str _noName] call MNU_check;
["settings: no two with the same name in one group", _twins isEqualTo [], str _twins] call MNU_check;
["settings: every one has a category", _noCat isEqualTo [], str _noCat] call MNU_check;
["settings: the default value is allowed", _badDefault isEqualTo [], str _badDefault] call MNU_check;
["settings: lists have a label for each value", _listBad isEqualTo [], str _listBad] call MNU_check;
["settings without a help text", _noTip] call MNU_list;
["setting names not in Title Case", _title] call MNU_list;

// ---- helpers ----
MNU_changed = createHashMap;   // CBA tells every change with this event
MNU_chgEH = ["CBA_SettingChanged", {params ["_s", "_v"]; MNU_changed set [toLower _s, _v]}] call CBA_fnc_addEventHandler;
// A setting that is for each player only can not be given by the server.
MNU_srcOf = {["server", "client"] select (((cba_settings_default getVariable [_this, []]) param [7, 0]) isEqualTo 2)};
MNU_put = {
    params ["_s", "_v"];
    private _src = _s call MNU_srcOf;
    MNU_putArgs = [_s, _v, [2, 0] select (_src == "client"), _src, false];
    [{_this call cba_settings_fnc_set}, MNU_putArgs] call MNU_get
};
MNU_valuesOf = {
    (cba_settings_default getVariable [_this, []]) params ["_def", "", "_type", "_data"];
    switch (toUpper _type) do {
        case "CHECKBOX": {[false, true]};
        case "LIST": {+(_data select 0)};
        case "SLIDER": {[_data select 0, _data select 1]};
        case "TIME": {[_data select 0, _data select 1]};
        case "EDITBOX": {["", "x, 'y' <b>1</b> %1"]};
        case "COLOR": {[_def apply {0}, _def apply {1}]};
        default {[]};
    }
};
// What must come back at the end.
private _old = createHashMap;
{
    private _src = _x call MNU_srcOf;
    _old set [_x, [missionNamespace getVariable _x, [_x, _src] call cba_settings_fnc_get, [_x, _src] call cba_settings_fnc_priority, _src]];
} forEach _all;

// ---- a casualty under treatment all the time, with a line, a running bag and the player at work on him ----
[["ACE_fieldDressing", 30], ["ACE_salineIV_500", 4]] call MNU_give;
private _pat = ["down"] call MNU_mk;
sleep 2.5;
MNU_setPat = _pat; MNU_setRun = true; MNU_setTreats = 0;
[_pat] call MNU_side;
[{_this call ACM_circulation_fnc_setIV}, [player, _pat, "leftarm", 1, true, true, 0]] call MNU_un;
sleep 1;
[{_this call ace_medical_treatment_fnc_ivBagLocal}, [_pat, "leftarm", "SalineIV_500", 1, true, 0]] call MNU_un;
[] spawn {
    disableSerialization;
    private _i = 0;
    while {MNU_setRun && {!isNull MNU_setPat}} do {
        private _what = [["leftleg", "FieldDressing"], ["leftarm", "CheckBloodPressure"], ["head", "CheckResponse"], ["leftleg", "FieldDressing"]] select (_i mod 4);
        if ([MNU_setPat, _what select 0, _what select 1, 0.4] call MNU_treat == "") then {MNU_setTreats = MNU_setTreats + 1};
        [4] call MNU_bar;
        // Something for the bandages to do.
        if (_i mod 4 == 3) then {[MNU_setPat, 0.1, "leftleg", "stab"] call ace_medical_fnc_addDamageToUnit};
        _i = _i + 1;
        sleep 0.3;
    };
};

// ---- controls ----
private _first = _all select 0;
private _same = [_first, [_first, _first call MNU_srcOf] call cba_settings_fnc_get] call MNU_put;
private _again = [_first, [_first, _first call MNU_srcOf] call cba_settings_fnc_get] call MNU_put;
["control: setting the same value twice changes nothing", _again isEqualTo false, format ["%1: first %2, second %3", _first, _same, _again]] call MNU_check;
private _slider = _all findIf {toUpper ((cba_settings_default getVariable [_x, []]) param [2, ""]) == "SLIDER"};
if (_slider >= 0) then {
    private _s = _all select _slider;
    private _max = ((cba_settings_default getVariable _s) select 3) select 1;
    "CBA writes a warning about an invalid value now. That is on purpose" call MNU_info;
    private _r = [_s, _max + 1000] call MNU_put;
    ["control: a value above the highest is refused", _r isEqualTo false && {(missionNamespace getVariable _s) <= _max}, format ["%1 set to %2: %3, variable %4", _s, _max + 1000, _r, missionNamespace getVariable _s]] call MNU_check;
};

MNU_todo deleteAt 0;
// ---- round 1: each setting alone, each value for a moment ----
private _notSet = []; private _noFollow = []; private _noEvent = []; private _errBy = []; private _sets = 0; private _t0 = diag_tickTime;
{
    private _s = _x;
    private _e = count MNU_errs;
    {
        private _v = _x;
        MNU_ctx = format ["setting %1 = %2", _s, _v];
        private _before = missionNamespace getVariable _s;
        MNU_changed deleteAt toLower _s;
        private _r = [_s, _v] call MNU_put;
        _sets = _sets + 1;
        private _is = missionNamespace getVariable _s;
        if (isNil "_is" || {_is isNotEqualTo _v}) then {_noFollow pushBack format ["%1 = %2, variable %3", _s, _v, if (isNil "_is") then {"nil"} else {_is}]}
        else {
            // Refused is fine only when it had that value already.
            if (_r isEqualTo false && {isNil "_before" || {_before isNotEqualTo _v}}) then {_notSet pushBack format ["%1 = %2", _s, _v]};
            if (_r isEqualTo true && {!(toLower _s in MNU_changed)}) then {_noEvent pushBack _s};
        };
        sleep 0.04;
    } forEach (_s call MNU_valuesOf);
    // Back to its own value before the next one.
    (_old get _s) params ["", "_ov", "_op", "_src"];
    MNU_putArgs = [_s, _ov, _op, _src, false];
    [{_this call cba_settings_fnc_set}, MNU_putArgs] call MNU_un;
    if (count MNU_errs > _e) then {_errBy pushBack format ["%1: %2", _s, [_e] call MNU_errText]};
    if (diag_tickTime - _t0 > 190) exitWith {["settings, round 1", format ["time ran out after %1 of %2 settings", _forEachIndex + 1, count _all]] call MNU_skip};
} forEach _all;
(format ["round 1: %1 values set in %2 s, %3 treatments given meanwhile", _sets, round (diag_tickTime - _t0), MNU_setTreats]) call MNU_info;
["settings: every allowed value is taken", _notSet isEqualTo [], str _notSet] call MNU_check;
["settings: the variable follows every value", _noFollow isEqualTo [], format ["%1 do not: %2", count _noFollow, _noFollow]] call MNU_check;
["settings: every change is announced", _noEvent isEqualTo [], str (_noEvent arrayIntersect _noEvent)] call MNU_check;
["settings: no script error, one setting at a time", _errBy isEqualTo [], str _errBy] call MNU_check;

MNU_todo deleteAt 0;
// ---- round 2: a whole category at its lowest, then at its highest, each for over a second ----
// A setting that needs a restart is left out: players can not change it in a running mission.
private _live = _all select {!(toLower _x in _restart)};
["settings, round 2: left out, they need a restart", _all select {toLower _x in _restart}] call MNU_list;
private _groups = createHashMap;
{
    private _d = cba_settings_default getVariable [_x, []];
    (_groups getOrDefault [format ["%1 / %2", _d param [4, ""], _d param [9, ""]], [], true]) pushBack _x;
} forEach _live;
(format ["groups of settings: %1", count _groups]) call MNU_info;
// Small groups go together, so that the round fits into the time.
private _packs = []; private _pack = []; private _packName = [];
{
    _pack append (_groups get _x); _packName pushBack _x;
    if (count _pack >= 12) then {_packs pushBack [_packName joinString " + ", _pack]; _pack = []; _packName = []};
} forEach keys _groups;
if (_pack isNotEqualTo []) then {_packs pushBack [_packName joinString " + ", _pack]};
private _back = {
    // Everything of a pack back to its own value.
    {
        (_old get _x) params ["", "_ov", "_op", "_src"];
        MNU_putArgs = [_x, _ov, _op, _src, false];
        [{_this call cba_settings_fnc_set}, MNU_putArgs] call MNU_un;
    } forEach _this;
};
private _t1 = diag_tickTime;
{
    _x params ["_gname", "_list"];
    if (diag_tickTime - _t1 > 130) then {["settings together: " + _gname, "time ran out"] call MNU_skip; continue};
    private _e = count MNU_errs; private _n0 = MNU_setTreats;
    {
        private _end = _x;
        MNU_ctx = format ["settings %1 at the %2", _gname, ["lowest", "highest"] select _end];
        {
            private _v = _x call MNU_valuesOf;
            if (_v isNotEqualTo []) then {[_x, _v select ([0, count _v - 1] select _end)] call MNU_put};
        } forEach _list;
        sleep 1.4;
    } forEach [0, 1];
    ["settings together, lowest and highest: " + _gname, count MNU_errs == _e, format ["%1 settings; %2 treatments started; %3", count _list, MNU_setTreats - _n0, [_e] call MNU_errText]] call MNU_check;
    _list call _back;
} forEach _packs;

MNU_todo deleteAt 0;
// ---- all at once: everything lowest, everything highest, then back ----
{
    private _end = _x;
    private _e = count MNU_errs;
    MNU_ctx = "all settings at the " + (["lowest", "highest"] select _end);
    {
        private _v = _x call MNU_valuesOf;
        if (_v isNotEqualTo []) then {[_x, _v select ([0, count _v - 1] select _end)] call MNU_put};
    } forEach _live;
    sleep 6;
    [MNU_ctx + ": no script error in 6 s of treatment", count MNU_errs == _e, format ["%1 fps; %2", round diag_fps, [_e] call MNU_errText]] call MNU_check;
} forEach [0, 1];
_all call _back;
sleep 1;
private _notBack = _all select {private _was = (_old get _x) select 0; private _is = missionNamespace getVariable _x; (isNil "_is") isNotEqualTo (isNil "_was") || {!isNil "_is" && {_is isNotEqualTo _was}}};
["settings: all are back to what they were", _notBack isEqualTo [], str _notBack] call MNU_check;
["control: treatments went on during the test", MNU_setTreats > 5, format ["%1 treatments started", MNU_setTreats]] call MNU_check;
MNU_setRun = false;
["CBA_SettingChanged", MNU_chgEH] call CBA_fnc_removeEventHandler;
sleep 1;
MNU_todo deleteAt 0;
