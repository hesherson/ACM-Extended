// Block G: ACE menus of the player himself, of a casualty on the ground in several states, and of every device of the
// mod; and the rows of the medical menu for every body part and page.
disableSerialization;
// The parts of this block. Each one is taken off the list when it is done; what is left at a time-out is logged as SKIP.
MNU_todo = ["self menu", "menus of a casualty in nine states", "rows of the medical menu", "menu of every device", "devices in use", "menus of block G"];

// ---- self menu, bare and with every item ----
player addBackpack "B_Carryall_khk";
clearItemCargoGlobal backpackContainer player; clearMagazineCargoGlobal backpackContainer player;
{player removeItem _x} forEach items player;
sleep 1;
["self menu without any item", player, true, true] call MNU_tree;
["control: no blood cooler entry without a cooler", !(["ACME_BloodCooler"] call MNU_hasEntry), "ACME_BloodCooler"] call MNU_check;
["control: no ventilator entry without a ventilator", !(["ACME_VentilatorOpen"] call MNU_hasEntry), "ACME_VentilatorOpen"] call MNU_check;
["the Narc Box entry is there", ["ACME_SyringeKit"] call MNU_hasEntry, "ACME_SyringeKit"] call MNU_check;

private _items = call MNU_allItems;
(format ["items of the mod given to the player: %1", count _items]) call MNU_info;
["items were found in the config", count _items > 60, str count _items] call MNU_check;
_items call MNU_give;
{[_x] call MNU_give} forEach [["ACE_salineIV_500", 2], ["ACE_tourniquet", 4], ["ACE_fieldDressing", 6], ["ACE_splint", 2], ["ACE_surgicalKit", 1]];
player addWeapon "ACME_TalonCarryBag";
[{count ([player] call ACME_fnc_coolerRows) > 0}, 25] call MNU_wait;
["self menu with every item", player, true, true] call MNU_tree;
["with a cooler the blood cooler entry is there", ["ACME_BloodCooler"] call MNU_hasEntry, "ACME_BloodCooler"] call MNU_check;
["with a ventilator its entry is there", ["ACME_VentilatorOpen"] call MNU_hasEntry, "ACME_VentilatorOpen"] call MNU_check;

MNU_todo deleteAt 0;
// ---- a casualty in several states; all are made at once, so they settle together ----
private _states = [
    ["casualty: healthy and standing", "up", {""}],
    ["casualty: awake and wounded", "awake", {""}],
    ["casualty: unconscious", "down", {""}],
    ["casualty: dead", "down", {[_this, "MNU test"] call ace_medical_status_fnc_setDead; sleep 1; ""}],
    ["casualty: awake and lying (after waking up)", "down", {[_this] call MNU_rouse; sleep 3; ""}],
    ["casualty: IV line, cuff and AED on", "down", {
        MNU_cur = _this;
        private _a = [_this] call ((MNU_rows get "Transfusion menu") get "prep");
        private _b = [_this] call ((MNU_rows get "Blood pressure cuff") get "prep");
        private _c = [_this] call ((MNU_rows get "AED monitor") get "prep");
        _a + _b + _c
    }],
    ["casualty: i-gel and ventilator on", "down", {MNU_cur = _this; [_this] call ((MNU_rows get "Ventilator, on a casualty") get "prep")}],
    ["casualty: head raised", "down", {MNU_cur = _this; [_this, "head", "ACME_ElevateHead", 10] call MNU_treatDone}],
    ["casualty: wrapped in the HPMK", "down", {
        private _w = [_this, "body", "ACME_PrepHPMK"] call MNU_treatDone;
        if (_w == "") then {_w = [_this, "body", "ACME_WrapHPMK"] call MNU_treatDone; sleep 2};
        _w
    }]
];
private _cas = _states apply {[_x select 1, "HPMK" in (_x select 0)] call MNU_mk};
sleep 3;
{
    _x params ["_label", "", "_prep"];
    private _u = _cas select _forEachIndex;
    MNU_ctx = _label + ": prepare";
    [_u] call MNU_side; sleep 0.3;
    private _why = _u call _prep;
    call MNU_closeAll;
    if (_why != "") then {[_label + ": prepared", _why] call MNU_skip};
    [_u] call MNU_side; sleep 0.3;
    [_label, _u, false, true] call MNU_tree;
} forEach _states;
MNU_todo deleteAt 0;

// ---- the medical menu's own rows ----
// Steps for a treatment here: open the menu 1, body part 2, page 3, group 4 (if it is in one), row 5.
MNU_rowsBad = createHashMap;
MNU_medical = {
    params ["_label", "_u"];
    disableSerialization;
    private _e = count MNU_errs;
    MNU_ctx = _label;
    [_u] call MNU_side; sleep 0.2;
    [{[_this] call ace_medical_gui_fnc_openMenu}, _u] call MNU_un;
    if !([{!isNull (findDisplay 38580)}, 4] call MNU_wait) exitWith {[_label + ": opens", false, "display 38580"] call MNU_check};
    private _groups = (missionNamespace getVariable ["ACME_menuGroups", []]) apply {_x select 0};
    private _twins = []; private _single = []; private _raw = []; private _n = 0; private _most = 0; private _flat = 0;
    private _t = 0; private _frames = 0;
    {
        private _cat = _x;
        for "_bp" from 0 to 5 do {
            private _d = findDisplay 38580;
            if (isNull _d) exitWith {};
            ace_medical_gui_selectedCategory = _cat; ace_medical_gui_selectedBodyPart = _bp;
            _d setVariable ["ACME_menuOpen", _groups];
            _d setVariable ["ACME_menuNextPaint", 0];
            MNU_ctx = format ["%1: page %2, body part %3", _label, _cat, _bp];
            sleep 0.15;
            // One redraw, timed.
            isNil {
                _d setVariable ["ACME_menuNextPaint", 0];
                private _t0 = diag_tickTime;
                [_d] call ace_medical_gui_fnc_updateActions;
                _t = _t max ((diag_tickTime - _t0) * 1000);
            };
            private _mark = missionNamespace getVariable ["ACME_menuMarkOpen", "[ - ]  "];
            private _ind = missionNamespace getVariable ["ACME_menuChildIndent", "        "];
            private _head = ""; private _kids = 0; private _seen = []; private _count = 0;
            {
                if (isNull _x) then {continue};
                private _s = ctrlText _x;
                _count = _count + 1; _n = _n + 1;
                private _isHead = (_s select [0, count _mark]) == _mark;
                private _isKid = !_isHead && {(_s select [0, count _ind]) == _ind};
                private _name = trim ([_s, _s select [count _mark]] select _isHead);
                if (_isHead || {!_isKid}) then {
                    if (_head != "" && {_kids == 1}) then {_single pushBackUnique format ["%1 page: '%2'", _cat, _head]};
                    _head = ["", _name] select _isHead; _kids = 0;
                    if (!_isHead) then {_flat = _flat + 1};
                } else {_kids = _kids + 1};
                if ([_head, _name] in _seen) then {_twins pushBackUnique format ["%1 page, part %2: '%3'", _cat, _bp, _name]};
                _seen pushBack [_head, _name];
                if (_name call MNU_labelRaw) then {_raw pushBackUnique format ["%1 page: '%2'", _cat, _name]};
                if (!(_name call MNU_titleOk)) then {MNU_rowsBad set [_name, _cat]};
            } forEach (_d getVariable ["ACME_menuButtons", []]);
            if (_head != "" && {_kids == 1}) then {_single pushBackUnique format ["%1 page: '%2'", _cat, _head]};
            _most = _most max _count;
        };
    } forEach ["examine", "bandage", "medication", "airway", "advanced", "drag"];
    [_label + ": no two rows with the same name under one heading", _twins isEqualTo [], str _twins] call MNU_check;
    [_label + ": no heading with a single row under it", _single isEqualTo [], str _single] call MNU_check;
    [_label + ": row names are translated and not empty", _raw isEqualTo [], str _raw] call MNU_check;
    [_label + ": redraw is fast enough", _t < 25, format ["slowest redraw %1 ms, limit 25 ms", _t toFixed 1]] call MNU_check;
    [_label + ": no script error", count MNU_errs == _e, [_e] call MNU_errText] call MNU_check;
    ["control: " + _label + " shows rows", _n > 20, format ["%1 rows on all pages, at most %2 on one page, %3 not in a group", _n, _most, _flat]] call MNU_check;
    call MNU_closeAll;
    sleep 0.3;
};
["medical menu rows, unconscious casualty", _cas select 2] call MNU_medical;
["medical menu rows, awake casualty", _cas select 1] call MNU_medical;
["medical menu rows, casualty with lines and AED", _cas select 5] call MNU_medical;
["medical menu rows, the player himself", player] call MNU_medical;
["medical menu: row names in Title Case", count MNU_rowsBad == 0, format ["%1 names are not", count MNU_rowsBad]] call MNU_check;
["medical menu: row names not in Title Case", (keys MNU_rowsBad) apply {format ["%1 [%2]", _x, MNU_rowsBad get _x]}] call MNU_list;
{deleteVehicle _x} forEach _cas;
MNU_todo deleteAt 0;

// ---- every device of the mod, from the config ----
private _classes = ("getNumber (_x >> 'scope') > 0" configClasses (configFile >> "CfgVehicles")) select {
    private _c = configName _x;
    ("acm" in toLowerANSI _c || {_x call MNU_ours})
        && {!(_c isKindOf "CAManBase")} && {!(_c isKindOf "Logic")} && {!(_c isKindOf "Module_F")} && {!(_c isKindOf "Bag_Base")}
        && {!(_c isKindOf "Sound")} && {!(_c isKindOf "WeaponHolder")}
};
private _more = (("((toLowerANSI configName _x) find 'land_intravenstand_01') == 0 && {getNumber (_x >> 'scope') > 0}" configClasses (configFile >> "CfgVehicles")) apply {configName _x})
    + ["Land_Laptop_03_olive_F", "Land_HelipadEmpty_F"];
private _names = (_classes apply {configName _x}) + _more;
(format ["device classes to look at: %1", count _names]) call MNU_info;
["device classes were found", count _names > 25, str count _names] call MNU_check;
private _bare = []; private _nodes = 0; private _spot = [3990, 3930, 0];
{
    private _cls = _x;
    if (diag_tickTime > MNU_blockEnd - 60) then {["device " + _cls, "no time left in this block"] call MNU_skip; continue};
    if ("_occupied" in toLowerANSI _cls || {"_wrapped" in toLowerANSI _cls}) then {
        ["device " + _cls, "only exists with a casualty in it; block H tests it"] call MNU_skip; continue
    };
    MNU_ctx = "device " + _cls + ": create";
    private _o = createVehicle [_cls, _spot, [], 0, "CAN_COLLIDE"];
    if (isNull _o) then {["device " + _cls, "the game did not create it"] call MNU_skip; continue};
    [_o, 1.6] call MNU_side;
    sleep 0.3;
    [{[_this] call ace_interact_menu_fnc_compileMenu}, _o] call MNU_un;
    if ([_cls] call MNU_hasClassNodes || {(_o getVariable ["ace_interact_menu_actions", []]) isNotEqualTo []}) then {
        _nodes = _nodes + 1;
        ["device " + _cls, _o] call MNU_tree;
    } else {_bare pushBack _cls};
    deleteVehicle _o;
} forEach _names;
(format ["devices with a menu: %1", _nodes]) call MNU_info;
["device classes without any ACE menu", _bare] call MNU_list;
MNU_todo deleteAt 0;

// ---- devices in use: a fridge from its own function, the trainer's laptop, a set-down monitor ----
private _fridge = [[3990, 3920, 0], 0, [["ACME_BloodBag_O_500", 6], ["ACME_BloodBag_ON_500", 2]], true, -1] call ACME_fnc_bloodFridgeSpawn;
private _doll = [[4000, 3920, 0], 0] call ACME_fnc_megacodeSpawn;
sleep 3;
if (isNil "_fridge" || {isNull _fridge}) then {["blood fridge with stock", "bloodFridgeSpawn made nothing"] call MNU_skip} else {
    [_fridge, 1.6] call MNU_side; sleep 0.4;
    ["blood fridge with stock", _fridge, false, true] call MNU_tree;
};
if (isNil "_doll" || {isNull _doll}) then {["Megacode laptop", "megacodeSpawn made nothing"] call MNU_skip} else {
    private _lap = _doll getVariable ["ACME_MC_laptop", objNull];
    if (!isNull _lap) then {
        [_lap, 1.2] call MNU_side; sleep 0.3;
        ["Megacode laptop", _lap, false, true] call MNU_tree;
    } else {["Megacode laptop", "no laptop on the manikin"] call MNU_skip};
    [_doll] call MNU_side; sleep 0.3;
    ["Megacode manikin", _doll, false, true] call MNU_tree;
};
MNU_todo deleteAt 0;
["menus of block G"] call MNU_treeSum;
MNU_todo deleteAt 0;
player removeWeapon "ACME_TalonCarryBag";
