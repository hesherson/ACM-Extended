// Walks an ACE menu the way ACE itself does it: each entry's modifier, condition and inserted children, in ACE's order.
// It works on ACE's own compiled menus, so every entry of the config and every entry added at run time is there.

MNU_nodesAll = createHashMap;    // every entry met in a compiled menu: "class/path" -> true (ours only)
MNU_nodesSeen = createHashMap;   // the entries that were visible at least once
MNU_nodesRun = createHashMap;    // the entries whose condition ran at least once
MNU_badNames = createHashMap;    // label -> first place, not in Title Case
MNU_rawNames = createHashMap;    // label -> first place, a text key that is not translated or an empty label
MNU_badIcons = createHashMap;    // icon -> first place, file does not exist
MNU_noIcons = createHashMap;     // entry -> first place, no icon at all
MNU_single = createHashMap;      // a category with one entry -> first place
MNU_deep = createHashMap;        // path -> steps, for entries that need more than 4 steps
MNU_slowNodes = createHashMap;   // path -> slowest condition in ms

MNU_isMine = {
    private _t = toLowerANSI _this;
    "acm" in _t || {"dd1380" in _t} || {"lnx_" in _t}
};
MNU_iconOk = {
    params ["_icon"];
    if (_icon isEqualType []) then {_icon = _icon param [0, ""]};
    if !(_icon isEqualType "") exitWith {false};
    if (_icon == "" || {(_icon select [0, 1]) == "#"}) exitWith {true};
    if ((_icon select [0, 1]) == "\") then {_icon = _icon select [1]};
    private _last = (_icon splitString "\/") param [count (_icon splitString "\/") - 1, ""];
    if !("." in _last) then {_icon = _icon + ".paa"};
    fileExists _icon
};
// Title Case: every word starts with a capital, except short words and units.
MNU_smallWords = ["a", "an", "and", "as", "at", "by", "for", "from", "in", "into", "is", "of", "on", "onto", "or", "per", "the", "to", "via", "vs", "with",
    "ml", "mg", "mcg", "g", "kg", "mm", "cm", "m", "l", "x", "gel", "i", "min", "s", "h"];
MNU_plain = {_this regexReplace ["<[^>]+>", ""]};
MNU_titleOk = {
    private _words = (_this call MNU_plain) splitString " /()-,.:;%+&[]'";
    (_words findIf {
        private _c = toArray _x;
        (_c select 0) >= 97 && {(_c select 0) <= 122}
            && {!((toLowerANSI _x) in MNU_smallWords)}
            && {!(_x regexMatch "x[0-9]+")}
            && {!(count _c > 1 && {(_c select 1) >= 65} && {(_c select 1) <= 90})}
    }) < 0
};
MNU_labelRaw = {
    private _l = toLowerANSI (_this call MNU_plain);
    _l == "" || {(_l select [0, 4]) == "str_"} || {(_l select [0, 5]) == "$str_"} || {"missing string" in _l} || {"!!!" in _l}
};

// Remember every entry of a compiled menu, visible or not.
MNU_index = {
    params ["_type", "_node", "_path"];
    private _full = _path + [(_node select 0) param [0, ""]];
    private _key = _type + "/" + (_full joinString ">");
    if ((_full joinString ">") call MNU_isMine) then {MNU_nodesAll set [_key, true]};
    {[_type, _x, _full] call MNU_index} forEach (_node param [1, []]);
};

// One entry and all below it. Gives [] when it is not visible, else [name, label, icon, has a statement, children, path].
MNU_walk = {
    params ["_obj", "_node", "_path"];
    _node params [["_act", []], ["_kids", []]];
    private _target = _obj; private _player = ACE_player;
    private _full = _path + [_act param [0, ""]];
    private _where = _full joinString ">";
    MNU_ctx = MNU_treeName + ": " + _where;
    MNU_walked = MNU_walked + 1;
    private _t = diag_tickTime;
    if ((_act param [10, {}]) isNotEqualTo {}) then {
        _act = +_act;
        private _actionParams = _act select 6;
        [_target, ACE_player, _actionParams, _act] call (_act select 10);
    };
    _act params ["_name", "_label", "_icon", "_stmt", "_cond", ["_ins", {}], ["_actionParams", []]];
    private _ok = [_target, ACE_player, _actionParams] call _cond;
    private _ms = (diag_tickTime - _t) * 1000;
    private _mine = _where call MNU_isMine;
    if (_mine) then {
        MNU_nodesRun set [MNU_treeType + "/" + _where, true];
        if (_ms > 2 && {_ms > (MNU_slowNodes getOrDefault [_where, 0])}) then {MNU_slowNodes set [_where, _ms]};
    };
    if (isNil "_ok" || {!(_ok isEqualType true)}) then {
        if (_mine) then {MNU_badAnswers pushBack _where};
        _ok = !isNil "_ok" && {_ok isEqualType 0} && {_ok != 0};
    };
    if (!_ok) exitWith {[]};
    private _out = [];
    if (_ins isNotEqualTo {}) then {
        private _dyn = [_target, ACE_player, _actionParams] call _ins;
        if (isNil "_dyn" || {!(_dyn isEqualType [])}) then {
            MNU_badAnswers pushBack (_where + " (inserted children)");
        } else {
            {
                private _r = [_x param [2, _obj], [_x param [0, []], _x param [1, []]], _full] call MNU_walk;
                if (_r isNotEqualTo []) then {_out pushBack _r};
            } forEach _dyn;
        };
    };
    {
        private _r = [_obj, _x, _full] call MNU_walk;
        if (_r isNotEqualTo []) then {_out pushBack _r};
    } forEach _kids;
    {
        _x params ["_ad", "_pp"];
        if (_pp isEqualTo _full) then {
            private _r = [_obj, [_ad, []], _full] call MNU_walk;
            if (_r isNotEqualTo []) then {_out pushBack _r};
        };
    } forEach MNU_objActs;
    // ACE hides an entry that can do nothing and has nothing below it.
    if (_out isEqualTo [] && {_stmt isEqualTo {}}) exitWith {[]};
    if (_mine) then {MNU_nodesSeen set [MNU_treeType + "/" + _where, true]};
    [_name, _label, _icon, _stmt isNotEqualTo {}, _out, _full, (str _stmt) call {count (_this splitString " {};") > 0 && {!((_this splitString " {};") in [["true"], ["false"], ["nil"]])}}]
};
// Look at one list of visible entries, and at the lists below.
MNU_judge = {
    params ["_list", "_depth"];
    private _labels = _list apply {(_x select 1) call MNU_plain};
    {
        _x params ["_name", "_label", "_icon", "_hasStmt", "_kids", "_path", "_does"];
        private _where = _path joinString ">";
        private _mine = _where call MNU_isMine;
        private _l = _labels select _forEachIndex;
        MNU_visible = MNU_visible + 1;
        if (_depth > MNU_maxDepth) then {MNU_maxDepth = _depth};
        if (({_x == _l} count _labels) > 1 && {_mine} && {_l != ""}) then {MNU_twins pushBackUnique format ["'%1' in %2", _l, (_path select [0, count _path - 1]) joinString ">"]};
        if (_kids isEqualTo [] && {!_does} && {_mine}) then {MNU_empty pushBack format ["'%1' %2", _l, _where]};
        if (_mine) then {
            private _at = MNU_treeName + ": " + _where;
            if (_label call MNU_labelRaw) then {if !(_l in MNU_rawNames) then {MNU_rawNames set [_l, _at]}} else {
                if (!(_l call MNU_titleOk) && {!(_l in MNU_badNames)}) then {MNU_badNames set [_l, _at]};
            };
            private _file = if (_icon isEqualType []) then {_icon param [0, ""]} else {_icon};
            if (_file isEqualTo "") then {MNU_noIcons set [_where, _l]} else {
                if !([_icon] call MNU_iconOk) then {MNU_badIcons set [str _file, _at]};
            };
            if (count _kids == 1 && {!_does}) then {MNU_single set [format ["'%1' > '%2'", _l, ((_kids select 0) select 1) call MNU_plain], _at]};
            if (_kids isEqualTo []) then {
                MNU_steps pushBack format ["%1:%2", _depth, _l];
                if (_depth > 4) then {MNU_deep set [_where, _depth]};
            };
        };
        [_kids, _depth + 1] call MNU_judge;
    } forEach _list;
};
MNU_countAce = {
    // entries in ACE's own result: [actionData, children, object]
    private _n = 0;
    {_n = _n + 1 + ((_x param [1, []]) call MNU_countAce)} forEach _this;
    _n
};
// The whole menu of one object. "_self" = the player's own menu on it (self actions).
MNU_tree = {
    params ["_treeName", "_obj", ["_self", false], ["_steps", false]];
    MNU_treeName = _treeName;
    MNU_treeType = (["", "self "] select _self) + typeOf _obj;
    MNU_ctx = _treeName;
    private _e = count MNU_errs;
    MNU_badAnswers = []; MNU_twins = []; MNU_empty = []; MNU_steps = []; MNU_visible = 0; MNU_walked = 0; MNU_maxDepth = 0;
    MNU_treeArgs = [_obj, _self];
    MNU_treeRes = [];
    MNU_aceN = -1; MNU_aceMs = -1;
    isNil {
        MNU_treeArgs params ["_obj", "_self"];
        // ACE compiles the menu of a class the first time it is needed.
        if (_self) then {[_obj] call ace_interact_menu_fnc_compileMenuSelfAction} else {[_obj] call ace_interact_menu_fnc_compileMenu};
        private _roots = (missionNamespace getVariable [["ace_interact_menu_ActNamespace", "ace_interact_menu_ActSelfNamespace"] select _self, createHashMap]) getOrDefault [typeOf _obj, []];
        MNU_objActs = _obj getVariable [["ace_interact_menu_actions", "ace_interact_menu_selfActions"] select _self, []];
        {[MNU_treeType, _x, []] call MNU_index} forEach _roots;
        {[MNU_treeType, [_x select 0, []], _x select 1] call MNU_index} forEach MNU_objActs;
        private _tops = +_roots;
        {if ((_x select 1) isEqualTo []) then {_tops pushBack [_x select 0, []]}} forEach MNU_objActs;
        {
            private _r = [_obj, _x, []] call MNU_walk;
            if (_r isNotEqualTo []) then {MNU_treeRes pushBack _r};
        } forEach _tops;
        [MNU_treeRes, 1] call MNU_judge;
        // ACE's own function on the same menu: the entries must agree, and it is what the frame time comes from.
        ace_interact_menu_objectActionList = MNU_objActs;
        private _t = diag_tickTime; private _ace = [];
        for "_i" from 1 to 3 do {
            _ace = [];
            {
                private _a = [_obj, _x, [], 0] call ace_interact_menu_fnc_collectActiveActionTree;
                if (_a isNotEqualTo []) then {_ace pushBack _a};
            } forEach _tops;
        };
        MNU_aceMs = (diag_tickTime - _t) * 1000 / 3;
        MNU_aceN = _ace call MNU_countAce;
    };
    [_treeName + ": the menu runs without an error", count MNU_errs == _e && {MNU_badAnswers isEqualTo []},
        format ["%1 entries checked, %2 visible, at most %3 steps deep; conditions without a yes or no: %4; %5", MNU_walked, MNU_visible, MNU_maxDepth, MNU_badAnswers, [_e] call MNU_errText]] call MNU_check;
    [_treeName + ": no two entries with the same name in one list", MNU_twins isEqualTo [], str MNU_twins] call MNU_check;
    [_treeName + ": no empty entry", MNU_empty isEqualTo [], str MNU_empty] call MNU_check;
    [_treeName + ": same entries as in ACE's own list", MNU_aceN == MNU_visible || {missionNamespace getVariable ["ace_interact_menu_consolidateSingleChild", false]}, format ["ACE shows %1, this test found %2", MNU_aceN, MNU_visible]] call MNU_check;
    // Measured with the treatment check of B451: 22 to 36 ms for a casualty, 46 ms for the one beside you in a truck, where both of
    // his menus are asked at once (58 to 192 ms before). ACE does this once a second while the key is held.
    [_treeName + ": fast enough", MNU_aceMs < 60, format ["%1 ms for one refresh by ACE, limit 60 ms", MNU_aceMs toFixed 2]] call MNU_check;
    if (_steps) then {[_treeName + ": steps:entry", MNU_steps] call MNU_list};
    MNU_visible
};
// Is an entry of this name visible in the menu that was walked last?
MNU_hasEntry = {
    params ["_name", ["_list", MNU_treeRes]];
    (_list findIf {(_x select 0) == _name || {[_name, _x select 4] call MNU_hasEntry}}) >= 0
};
// The results that count for all menus together.
MNU_treeSum = {
    params ["_where"];
    private _pairs = {params ["_h"]; (keys _h) apply {format ["%1 [%2]", _x, _h get _x]}};
    [_where + ": icons exist", count MNU_badIcons == 0, format ["%1 missing files", count MNU_badIcons]] call MNU_check;
    [_where + ": missing icon files", [MNU_badIcons] call _pairs] call MNU_list;
    [_where + ": entries without an icon", [MNU_noIcons] call _pairs] call MNU_list;
    [_where + ": names are translated and not empty", count MNU_rawNames == 0, str ([MNU_rawNames] call _pairs)] call MNU_check;
    [_where + ": names are in Title Case", count MNU_badNames == 0, format ["%1 names are not", count MNU_badNames]] call MNU_check;
    [_where + ": names not in Title Case", [MNU_badNames] call _pairs] call MNU_list;
    [_where + ": could be merged: a category that shows only one entry", [MNU_single] call _pairs] call MNU_list;
    [_where + ": could be moved up: more than 4 steps", [MNU_deep] call _pairs] call MNU_list;
    [_where + ": conditions over 2 ms", (keys MNU_slowNodes) apply {format ["%1 %2 ms", _x, (MNU_slowNodes get _x) toFixed 1]}] call MNU_list;
    private _never = (keys MNU_nodesAll) select {!(_x in MNU_nodesSeen)};
    (format ["%1: entries of the mod: %2 in the menus, %3 checked, %4 visible at least once", _where, count MNU_nodesAll, count MNU_nodesRun, count MNU_nodesSeen]) call MNU_info;
    // The same entry sits on many classes. Without the class in front the list is short.
    _never = _never apply {_x select [(_x find "/") + 1]};
    _never = _never arrayIntersect _never;
    private _seenPaths = (keys MNU_nodesSeen) apply {_x select [(_x find "/") + 1]};
    [_where + ": entries never visible in this block", _never select {!(_x in _seenPaths)}] call MNU_list;
};

// Every item of the mod that a soldier can carry, from the config.
MNU_allItems = {
    private _out = [];
    {
        _out pushBack [configName _x, 1];
    } forEach ("getNumber (_x >> 'scope') == 2 && {private _n = toLowerANSI configName _x; (_n select [0, 4]) in ['acm_', 'acme']} && {getNumber (_x >> 'ItemInfo' >> 'type') in [101, 201, 301, 302, 401, 619, 620]}" configClasses (configFile >> "CfgWeapons"));
    {
        _out pushBack [configName _x, 1];
    } forEach ("getNumber (_x >> 'scope') == 2 && {private _n = toLowerANSI configName _x; (_n select [0, 4]) in ['acm_', 'acme']}" configClasses (configFile >> "CfgMagazines"));
    _out
};
// Does a class have entries that were added at run time for the whole class?
MNU_hasClassNodes = {
    params ["_cls"];
    ((missionNamespace getVariable ["ace_interact_menu_ActNamespace", createHashMap]) getOrDefault [_cls, []]) isNotEqualTo []
};
