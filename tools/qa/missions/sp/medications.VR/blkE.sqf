/* Block E: every bag of fluid and blood in every size, one casualty for each, on a 14G line.
   Six of them and the donor kits go through the Add Bag button of the Transfuse menu. The rest use the function that button calls.
   The mod slowly turns plasma (3 mL a second) and salt water (0.7 mL a second) into blood, so the end is checked by the sum
   of the three volumes, and the kind of volume is checked early, while the bag still runs. */
private _items = +(missionNamespace getVariable ["ACM_circulation_Fluids_Array", []]);
private _datas = +(missionNamespace getVariable ["ACM_circulation_Fluids_Array_Data", []]);
["E fluid list", format ["%1 items, %2 classes, items without a config: %3", count _items, count _datas, _items select {!isClass (configFile >> "CfgWeapons" >> _x)}]] call MED_info;
["E the item list and the fluid list have the same length", count _items == count _datas && {_items isNotEqualTo []}, format ["%1 and %2", count _items, count _datas]] call MED_check;
// every bag item of the game must be in that list, or a player can carry a bag that cannot be hung
private _loose = (("true" configClasses (configFile >> "CfgWeapons")) apply {configName _x}) select {
    private _l = toLowerANSI _x;
    (_l find "acme_" == 0 || {_l find "ace_" == 0}) && {(_l find "bag" >= 0 && {(_l find "blood" >= 0) || {_l find "saline" >= 0} || {_l find "plasma" >= 0} || {_l find "esmolol" >= 0} || {_l find "hts" >= 0} || {_l find "magnes" >= 0} || {_l find "mannitol" >= 0}}) || {_l find "ivbag" >= 0} || {_l find "salineiv" >= 0} || {_l find "plasmaiv" >= 0}}
        && {(getNumber (configFile >> "CfgWeapons" >> _x >> "scope")) == 2} && {!(_x in _items)}
};
["E bag items that are not in the list", format ["%1", _loose]] call MED_info;

private _premixed = keys (missionNamespace getVariable ["ACME_infusion_premixedByType", createHashMap]);
private _jobs = []; private _infusions = []; private _odd = [];
{
    private _data = _datas select _forEachIndex;
    ([_data] call MED_fluid) params ["_type", "_vol", "_bt"];
    if (_data find "FieldBloodTransfusionKit" >= 0) then {_type = "FBTK"; _vol = parseNumber ((_data splitString "_") param [1, "500"])};
    if ((toLowerANSI _type) in _premixed || {_type == "ACME_Propofol"}) then {_infusions pushBack _x; continue};
    if (_vol <= 0) then {_odd pushBack [_x, _data, _type, _vol]; continue};
    // blood goes to a casualty of the same blood type; the wrong type is block H
    private _u = [_x, ["lowvol", "none"] select (_type == "FBTK"), createHashMapFromArray [["lines", [["leftarm", 2, true, 1]]], ["blood", _bt max 0]]] call MED_newCas;
    _jobs pushBack [_x, _data, _type, _vol, _bt, _u];
} forEach _items;
["E bags with a drug in them are tested in block F", format ["%1", _infusions]] call MED_info;
["E every fluid class has a volume", _odd isEqualTo [], format ["without a volume: %1", _odd]] call MED_check;
private _ctrl = ["control", "lowvol"] call MED_newCas;
private _drip = ["no_bag_on_the_line", "lowvol", createHashMapFromArray [["lines", [["leftarm", 2, true, 1]]]]] call MED_newCas;
call MED_states;
// lowvol: 1.6 L of blood are missing, so there is room for a full litre
{if ((_x getVariable "MED_state") == "lowvol") then {[_x, 4.4] call MED_blood}} forEach MED_cas;
[8, 2] call MED_elapse;
call MED_loops;
private _start = createHashMap; private _t0s = createHashMap;
{_start set [_x getVariable "MED_id", [_x] call MED_vols]} forEach MED_cas;

// ---- some kinds through the menu button ----
private _menu = [];
{private _want = _x; private _i = _jobs findIf {(_x select 2) == (_want select 0) && {(_x select 3) == (_want select 1)}}; if (_i >= 0) then {_menu pushBack _i}} forEach
    [["Saline", 1000], ["Saline", 50], ["Plasma", 500], ["PlasmaLyte", 250], ["Blood", 1000], ["Blood", 250]];
// the donor kits have their own code behind the same button, so they always go through the menu
{if ((_x select 2) == "FBTK") then {_menu pushBackUnique _forEachIndex}} forEach _jobs;
2 call MED_setSpeed;
{
    private _i = _x;
    (_jobs select _i) params ["_item", "_data", "_type", "_vol", "", "_u"];
    [_item, 2] call MED_add; uiSleep 0.05;
    private _name = "E button hangs " + _item;
    if !([_u] call MED_menuOpen) then {[_name, false, "the Transfuse menu did not open in 5 s"] call MED_check} else {
        private _row = [_item] call MED_menuSelect;
        private _bar = [] call MED_menuAdd;
        [{([_u] call MED_bags) isNotEqualTo []}, 2] call MED_wait;
        _t0s set [_item, CBA_missionTime];
        private _b = [_u] call MED_bags;
        [_name, count _b == 1 && {([player, _item] call MED_stock) == 1}, format ["list row %1, bar seen %2, bags on the line %3, items left %4 of 2", _row, _bar, _b apply {[_x select 0, round (_x select 1)]}, [player, _item] call MED_stock]] call MED_check;
    };
    call MED_noDialog; [{!dialog}, 1] call MED_wait; call MED_noDialog;
    clearItemCargoGlobal (backpackContainer player);
} forEach _menu;
// ---- the others ----
private _bad = [];
{
    if (_forEachIndex in _menu) then {continue};
    _x params ["_item", "_data", "_type", "_vol", "_bt", "_u"];
    [_item, 1] call MED_add;
    [_u] call MED_goto;
    [_u, _item, _data] call MED_hang;
    [{([_u] call MED_bags) isNotEqualTo []}, 1] call MED_wait;
    _t0s set [_item, CBA_missionTime];
    private _b = ([_u] call MED_bags) param [0, []];
    if (_b isEqualTo [] || {(_b select 0) != _type && {!(_type == "Saline" && {(_b select 0) == "ACME_SalineY"})}} || {_type != "FBTK" && {abs ((_b select 6) - _vol) > 1}} || {_type == "Blood" && {(_b select 5) != _bt}}) then {_bad pushBack [_item, _type, _vol, _bt, _b]};
} forEach _jobs;
["E every bag hangs with its own fluid, volume and blood type", _bad isEqualTo [], format ["%1 bags hung by the function of the button (the test took the item), wrong: %2", count _jobs - count _menu, _bad]] call MED_check;
player setPosATL [3996, 3996, 0];

// ---- watch until the slowest litre has run in; note when each bag is empty ----
private _empty = createHashMap; private _early = createHashMap; private _end = CBA_missionTime + 330;
4 call MED_acc;
waitUntil {
    uiSleep 0.05;
    {
        _x params ["_item", "", "_type", "_vol", "", "_u"];
        if (isNil {_empty get _item} && {!isNil {_t0s get _item}}) then {
            private _b = ([_u] call MED_bags) param [0, []];
            private _left = if (_b isEqualTo [] || {(_b select 0) in ["ACME_Empty", "ACME_EmptySaline"]}) then {0} else {_b select 1};
            // the first look: while it runs, 6 s after the hang or when half of the bag is in
            if (isNil {_early get _item} && {CBA_missionTime >= (_t0s get _item) + 6 || {_left < 0.6 * _vol}}) then {_early set [_item, [_u] call MED_vols]};
            if ((_type != "FBTK" && {_left <= 1}) || {_type == "FBTK" && {_left >= _vol - 1}}) then {_empty set [_item, CBA_missionTime]};
        };
    } forEach _jobs;
    CBA_missionTime > _end || {count _empty >= count _jobs} || {diag_tickTime > MED_blockEnd - 15}
};
[12, 4] call MED_elapse;
private _c0 = _start get (_ctrl getVariable "MED_id"); private _c1 = [_ctrl] call MED_vols;
private _drift = [0, 1, 2, 3, 4] apply {(_c1 select _x) - (_c0 select _x)};
["E control without a bag gets no fluid", (_drift findIf {_x > 0.05}) < 0, format ["change in litres: blood, plasma, salt water, transfused, wrong blood %1", _drift apply {_x toFixed 3}]] call MED_check;
private _n0 = _start get (_drip getVariable "MED_id"); private _n1 = [_drip] call MED_vols;
["E control with a line and no bag gets no fluid", ([0, 1, 2, 3, 4] findIf {(_n1 select _x) - (_n0 select _x) > 0.05}) < 0, format ["%1", [0, 1, 2, 3, 4] apply {((_n1 select _x) - (_n0 select _x)) toFixed 3}]] call MED_check;
private _speed = missionNamespace getVariable ["ace_medical_ivFlowRate", 1];
{
    _x params ["_item", "_data", "_type", "_vol", "_bt", "_u"];
    private _name = "E " + _item;
    private _a = _start get (_u getVariable "MED_id"); private _b = [_u] call MED_vols;
    private _d = [0, 1, 2, 3, 4] apply {(_b select _x) - (_a select _x) - (_drift select _x)};
    private _l = _vol / 1000;
    private _t = _empty getOrDefault [_item, -1];
    private _secs = _t - (_t0s getOrDefault [_item, 0]);
    // mL a second: 4.1667 for a 16G line, 1.5 times that for 14G, and the factor of the fluid; blood stops at 300 mL a minute
    private _rate = 4.1667 * 1.5 * _speed * (switch (_type) do {case "Blood": {0.8}; case "Saline"; case "PlasmaLyte"; case "FBTK": {1.2}; default {1}});
    if (_type == "Blood") then {_rate = _rate min ((missionNamespace getVariable ["ACME_bloodMax_mlPerMin", 300]) / 60)};
    private _txt = format ["%1 mL of %2, empty after %3 s (%4 s expected), change in litres: blood %5, plasma %6, salt water %7, transfused %8, wrong blood %9", _vol, _type, if (_t < 0) then {"never"} else {round _secs}, round (_vol / (_rate max 0.01)),
        (_d select 0) toFixed 3, (_d select 1) toFixed 3, (_d select 2) toFixed 3, (_d select 3) toFixed 3, (_d select 4) toFixed 3];
    if (_t < 0) then {[_name + " runs through", false, _txt] call MED_check; continue};
    // the whole volume must arrive once: blood, plasma and salt water together, and donor blood in its own count
    private _sum = (_d select 0) + (_d select 1) + (_d select 2);
    private _wantSum = [_l, -_l] select (_type == "FBTK"); private _wantBlood = [0, _l] select (_type == "Blood");
    [_name + " gives its volume once", [_sum, _wantSum, 0.1, 0.01] call MED_near && {[_d select 3, _wantBlood, 0.1, 0.01] call MED_near} && {abs (_d select 4) < 0.01}, format ["together %1 L of %2; %3", _sum toFixed 3, _wantSum, _txt]] call MED_check;
    // the kind of volume, seen early
    private _k = _early getOrDefault [_item, _a]; private _g = [0, 1, 2] apply {(_k select _x) - (_a select _x)};
    private _own = switch (_type) do {case "Blood": {0}; case "Plasma": {1}; case "FBTK": {-1}; default {2}};
    if (_own >= 0) then {
        [_name + " counts as its own kind of fluid", (_g select _own) > 0.005 && {([1, 2] findIf {_x != _own && {(_g select _x) > 0.002}}) < 0}, format ["at the first look, litres of blood %1, plasma %2, salt water %3", (_g select 0) toFixed 3, (_g select 1) toFixed 3, (_g select 2) toFixed 3]] call MED_check;
    };
    if (_vol >= 250) then {
        private _slow = MED_gap > 5; // then the mod lost game time, and every bag looks too slow
        [_name + " runs at the speed of its line", if (_slow) then {"SKIP"} else {_secs > 0.65 * _vol / _rate && {_secs < 1.6 * _vol / _rate}}, _txt + (["", format [". A turn of the vital signs took %1 s, the mod counts 5 s at most", MED_gap toFixed 1]] select _slow)] call MED_check;
    };
} forEach _jobs;
// pressure rises with the volume
private _big = _jobs select {(_x select 3) == 1000 && {(_x select 2) in ["Blood", "Plasma", "Saline"]}};
{
    _x params ["_item", "", "_type", "", "", "_u"];
    private _now = CBA_missionTime; private _t = _t0s getOrDefault [_item, _now];
    private _p = ([_u, 2, _now - 20, _now] call MED_mean) - ([_u, 2, _t - 12, _t] call MED_mean); private _pc = ([_ctrl, 2, _now - 20, _now] call MED_mean) - ([_ctrl, 2, _t - 12, _t] call MED_mean);
    if (_type == "Blood" && {_item find "_O_" < 0}) then {continue};
    private _what = "E a litre of " + _item + " raises the pressure"; private _txt = format ["systolic %1, control %2", _p toFixed 1, _pc toFixed 1];
    // a litre of citrate blood also takes 20 beats from the pulse until calcium is given, so its pressure is only written down
    if (_type == "Blood") then {[_what, _txt] call MED_info} else {[_what, _p > _pc + 2, _txt] call MED_check};
} forEach _big;
MED_finished = true;
