// Block G (re-test, short second run): Split Medication Package names with 4 paracetamol packs in the kit (run r2 had
// none, so the node had no children); Talon carry bag on the back with the Spiritus Delta Bag and with no backpack.
private _base = [5015, 5020, 0];
[_base, 0] call TQ_place;
sleep 1;
removeAllWeapons player;
for "_i" from 1 to 4 do {player addMagazine ["ACME_Paracetamol", 10]};
player addMagazine ["ACME_Paracetamol", 6];
sleep 1;
(format ["G inventory paracetamol: %1", (magazinesAmmoFull player) select {(_x select 0) find "Paracetamol" > -1} apply {[_x select 0, _x select 1, _x select 4]}]) call TQ_log;
D_uk = [];
private _rows = [];
private _ns = ace_interact_menu_ActSelfNamespace;
private _tree = if (_ns isEqualType createHashMap) then {_ns getOrDefault [typeOf player, []]} else {_ns getVariable [typeOf player, []]};
[_tree, player, player, [], _rows] call TQ_aceWalk;
private _spNodes = _rows select {((_x select 1) find "Split") == 0};
private _sp = [];
{
    private _pp = _x select 0; private _n = count _pp;
    _sp append (_rows select {count (_x select 0) == _n + 1 && {((_x select 0) select [0, _n]) isEqualTo _pp}});
} forEach _spNodes;
(format ["G SPLIT nodes %1; children: %2", _spNodes apply {[(_x select 0) joinString ">", _x select 1, _x select 2]}, _sp apply {[_x select 1, _x select 2]}]) call TQ_log;
private _kids = (_sp select {(_x select 2) == "true"}) apply {_x select 1};
private _dupK = _kids select {private _n = _x; ({_x == _n} count _kids) > 1};
private _para = _kids select {"paracetamol" in toLowerANSI _x};
private _acet = _kids select {"acetaminophen" in toLowerANSI _x};
["G_split_names", _para isEqualTo [] && {_acet isNotEqualTo []} && {_dupK isEqualTo []}, format ["children %1; paracetamol %2; acetaminophen %3; duplicates %4", _kids, _para, _acet, _dupK arrayIntersect _dupK]] call TQ_check;
// carry bag with the Delta Bag, then with no backpack
private _db = "SPDB_DeltaBag_MC";
{
    _x params ["_tag", "_pack"];
    removeBackpack player;
    if (_pack != "") then {player addBackpack _pack};
    if (secondaryWeapon player != "") then {player removeWeapon secondaryWeapon player};
    sleep 1;
    ["give", player] call acme_sked_fnc_talonBag;
    sleep 1.5;
    ["fit", player] call acme_sked_fnc_talonBag;
    sleep 1;
    player switchMove "AmovPercMstpSnonWnonDnon"; sleep 1;
    (format ["G BAG %1: backpack '%2' bag model '%3'", _tag, backpack player, secondaryWeapon player]) call TQ_log;
    [player modelToWorldVisual [0.45, -1.5, 1.3], player modelToWorldVisual [0, 0, 1.1], 0.7, format ["g_bag_%1_34_back", _tag]] call TQ_at;
    [player modelToWorldVisual [-0.9, -0.9, 1.6], player modelToWorldVisual [-0.1, -0.1, 1.35], 0.45, format ["g_bag_%1_strap_left_shoulder", _tag]] call TQ_at;
    [player modelToWorldVisual [0.9, -0.9, 1.6], player modelToWorldVisual [0.1, -0.1, 1.35], 0.45, format ["g_bag_%1_strap_right_shoulder", _tag]] call TQ_at;
    [player modelToWorldVisual [-1.6, 0.2, 1.2], player modelToWorldVisual [0, -0.1, 1.15], 0.5, format ["g_bag_%1_side_left", _tag]] call TQ_at;
    call TQ_camOff;
} forEach [["deltabag", _db], ["nopack", ""]];
