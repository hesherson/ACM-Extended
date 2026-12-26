// Block D: ACME Functions self menu (files-cat). One still with the ACE self menu open (UI may not be in SQF stills),
// then ACE's compiled self tree for the player with conditions evaluated: standing with kit, then carrying a folded Talon.
private _base = [5015, 5020, 0];
[_base, 0] call TQ_place;
sleep 1;
private _uk = ["colour", "centre", "litre", "metre", "stabilis", "organis", "haem", "oedema", "anaes", "favour", "behaviour", "defence", "manoeuvre",
    "grey", "tyre", "programme", "catalogue", "aluminium", "sterilis", "immobilis", "realis", "recognis", "cancelled", "labelled", "modelled",
    "signalled", "fibre", "storey", "kerb", "plough", "draught", "paediatric", "oesoph", "orthopaed", "haemo", "disinfect"];
D_dump = {
    params ["_tag"];
    private _out = [];
    private _ns = ace_interact_menu_ActSelfNamespace;
    private _tree = if (_ns isEqualType createHashMap) then {_ns getOrDefault [typeOf player, []]} else {_ns getVariable [typeOf player, []]};
    [_tree, player, player, [], _out] call TQ_aceWalk;
    // object-level self actions added by script
    private _objActs = player getVariable ["ace_interact_menu_selfActions", []];
    (format ["D %1: class tree rows %2, object self actions %3", _tag, count _out, count _objActs]) call TQ_log;
    private _rows = _out select {"ACM_Equipment" in (_x select 0)};
    private _rootCond = (_rows select {count (_x select 0) == ((_x select 0) find "ACM_Equipment") + 1}) apply {_x select 2};
    (format ["D %1: ACME Functions root rows %2 condition %3", _tag, count (_rows select {count (_x select 0) == ((_x select 0) find "ACM_Equipment") + 1}), _rootCond]) call TQ_log;
    private _cats = _rows select {private _p = _x select 0; private _i = _p find "ACM_Equipment"; count _p == _i + 2};
    {
        _x params ["_p", "_dn", "_c"];
        private _cat = _p select (count _p - 1);
        private _kids = _rows select {private _q = _x select 0; private _i = _q find _cat; _i > -1 && {count _q == _i + 2}};
        private _vis = _kids select {(_x select 2) == "true"};
        private _names = _vis apply {_x select 1};
        private _dups = _names select {private _n = _x; ({_x == _n} count _names) > 1};
        (format ["D %1: category %2 '%3' cond %4: %5 children, %6 visible: %7%8", _tag, _cat, _dn, _c, count _kids, count _vis, _names,
            if (_dups isEqualTo []) then {""} else {format [" DUPLICATES %1", _dups arrayIntersect _dups]}]) call TQ_log;
        if ((_cat find "ACME_Cat_") == 0 && {_c == "true"} && {_vis isEqualTo []}) then {(format ["D %1: EMPTY visible category %2", _tag, _cat]) call TQ_log;};
        // deeper rows under each visible child
        {
            private _q = _x select 0; private _leaf = _q select (count _q - 1);
            private _sub = _rows select {private _r = _x select 0; private _i = _r find _leaf; _i > -1 && {count _r == _i + 2}};
            if (_sub isNotEqualTo []) then {
                (format ["D %1:   %2 > '%3' sub rows: %4", _tag, _cat, _x select 1, _sub apply {[_x select 1, _x select 2]}]) call TQ_log;
            };
        } forEach _vis;
    } forEach _cats;
    private _loose = (_cats select {!(((_x select 0) select (count (_x select 0) - 1)) find "ACME_Cat_" == 0)}) apply {[(_x select 0) select (count (_x select 0) - 1), _x select 1, _x select 2]};
    ["D_" + _tag + "_noLoose", _loose isEqualTo [], format ["rows directly under ACME Functions that are not a category: %1", _loose]] call TQ_check;
    private _ukRows = (_out select {private _dn = toLowerANSI (_x select 1); (_uk findIf {(_dn find _x) > -1}) > -1}) apply {[(_x select 0) joinString ">", _x select 1]};
    ["D_" + _tag + "_noUK", _ukRows isEqualTo [], format ["display names with UK spellings (whole self tree): %1", _ukRows]] call TQ_check;
    _out
};

// the menu, as ACE opens it on the self-interact key, from the player's own view and a camera behind him
call TQ_camOff;
sleep 0.5;
private _opened = false;
isNil {_opened = [1] call ace_interact_menu_fnc_keyDown};
sleep 1.5;
(format ["D self menu keyDown returned %1 openedMenuType %2", _opened, missionNamespace getVariable ["ace_interact_menu_openedMenuType", -9]]) call TQ_log;
"d1_self_menu_open_player_view.png" call T_shot;
"SHOT d1_self_menu_open_player_view (ACE draws the menu as UI controls; SQF screenshot may not hold it)" call TQ_log;
isNil {[1, false] call ace_interact_menu_fnc_keyUp};
sleep 1;

D_uk = _uk;
["standing"] call D_dump;

// carrying a folded Talon (ACE carry)
private _f = createVehicle ["ACME_Talon_Folded", player modelToWorld [0, 1.2, 0], [], 0, "CAN_COLLIDE"];
sleep 2;
isNil {[player, _f] call ace_dragging_fnc_startCarry};
private _ok = [{player getVariable ["ace_dragging_isCarrying", false]}, 8] call TQ_wait;
sleep 2;
(format ["D carrying folded Talon: %1 (%2)", _ok, player getVariable ["ace_dragging_carriedObject", objNull]]) call TQ_log;
if (_ok) then {
    ["carryingTalon"] call D_dump;
    [player, player getVariable ["ace_dragging_carriedObject", objNull]] call ace_dragging_fnc_dropObject_carry;
    sleep 3;
};
deleteVehicle _f;
