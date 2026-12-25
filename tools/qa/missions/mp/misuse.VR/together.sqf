// What needs more than one player: pairs on one litter (I, J, K), races (L, M), a player who leaves the game (N, O, Q, R).
// The actor leads. The others run the *Here functions when he asks (common.sqf, MIS_ask).

// ---- run on the machine that is asked ----
MIS_readyHere = {
    params ["_spot", ["_side", 3]];
    [_spot] call MIS_normal;
    closeDialog 0;
    player setUnitLoadout MIS_loadout;
    player setVariable ["ace_medical_medicClass", 2, true];
    [_spot vectorAdd [_side, -5, 0], 0] call MIS_place;
    sleep 0.6;
    player
};
MIS_signsHere = {[player] call MIS_unitSigns};
MIS_okHere = {call MIS_playerOk};
MIS_freeHere = {
    // let go of whatever he bears, with the right mouse button. (A litter lifted by a team: the first click sets it
    // down, the second lets go of the handle, as the hint beside the pointer says.)
    if (call MISP_bearing) then {call MIS_rmb};
    private _f = [{!(call MISP_bearing)}, 3] call MIS_wait;
    if (!_f) then {call MIS_rmb; _f = [{!(call MISP_bearing)}, 6] call MIS_wait};
    _f
};
MIS_bearingHere = {call MISP_bearing};
MIS_holdHere = {
    // take hold in one of the ways of holds.sqf
    params ["_h", "_spot", "_thing", "_cas", "_cart"];
    MIS_holdCtx = createHashMapFromArray [["spot", _spot], ["unit", player], ["thing", _thing], ["cas", _cas], ["cart", _cart], ["hold", _h]];
    private _w = [MIS_holdCtx] call ((MISH get _h) select 0);
    private _on = [{params ["_c", "_b"]; [_c] call _b}, 20, [MIS_holdCtx, (MISH get _h) select 1]] call MIS_wait;
    [_on, _w]
};
MIS_downHere = {
    [player, true, 1e6, true] call ace_medical_fnc_setUnconscious;
    [{player getVariable ["ACE_isUnconscious", false]}, 5] call MIS_wait;
    [{isAwake player}, 15] call MIS_wait;
    sleep 10;
    player getVariable ["ACE_isUnconscious", false]
};

// ---- pairs ----
MIS_pairStart = {
    params ["_h", "_l"];
    switch (_h) do {
        case "two": {
            [_l] call MISP_endHead;
            ["helper", "MISP_endFoot", [_l], 8] call MIS_on;
            [{player getVariable ["acme_sked_bearing", objNull] isEqualTo (_this select 0) && {({!isNull _x} count ((_this select 0) getVariable ["acme_sked_bearers", []])) == 2}}, 6, [_l]] call MIS_wait;
            sleep 0.5;
            [player] call acme_sked_fnc_lift;
            [{(_this select 0) getVariable ["acme_sked_lifted", false]}, 6, [_l]] call MIS_wait
        };
        case "sid": {
            [_l] call MISP_sideL;
            [{(player getVariable ["acme_sked_bearing", objNull]) isEqualTo (_this select 0)}, 5, [_l]] call MIS_wait;
            ["helper", "MISP_sideR", [_l], 8] call MIS_on;
            [{(_this select 0) getVariable ["acme_sked_lifted", false]}, 8, [_l]] call MIS_wait
        };
        case "tlk": {
            [_l] call MISP_talonHead;
            if !([{!isNil {player getVariable "acme_drag_state"}}, 8] call MIS_wait) exitWith {false};
            sleep 2;
            ["helper", "MISP_talonRear", [_l], 8] call MIS_on;
            [{!isNull ((_this select 0) getVariable ["acme_carry_rear", objNull])}, 8, [_l]] call MIS_wait
        };
        default {false};
    }
};
MIS_pairBody = {
    params ["_c"];
    private _id = _c get "id"; private _h = _c get "hold"; private _i = _c get "int";
    _c set ["use", ["ends", "tow"] select (_h == "tlk")];
    private _w = [_c, _h, _i] call MIS_cellSetup;
    if (_w != "") exitWith {["SKIP", _id, "set up: " + _w] call MIS_say};
    private _l = _c get "thing"; private _spot = _c get "spot";
    private _b = ["helper", "MIS_readyHere", [_spot], 40] call MIS_on;
    if (!(_b isEqualType objNull) || {isNull _b}) exitWith {["SKIP", _id, "the helper did not answer"] call MIS_say};
    // the tow web is let out first, as the menu asks
    if (_l getVariable ["acme_waistStowed", false]) then {[_l modelToWorldVisual [0, 0, 0], _l modelToWorldVisual [1, 0, 0], 0.4] call MIS_outside; [player, "releaseWaist", _l] call acme_sked_fnc_request; sleep 1.5};
    private _keyB = (_c get "key") + "B";
    ["MIS_base", [_keyB, _b, [], objNull, _spot]] call CBA_fnc_globalEvent;
    sleep 0.3;
    private _on = [_h, _l] call MIS_pairStart;
    private _bOn = ["helper", "MIS_bearingHere", [], 6] call MIS_on;
    if (!_on || {!(_bOn isEqualTo true)}) exitWith {
        ["SKIP", _id, format ["the two did not get it up: lifted %1, helper holds %2, actor's marks %3, bearers %4", _on, _bOn, [player] call MIS_unitSigns, _l getVariable ["acme_sked_bearers", []]]] call MIS_say;
        call MIS_freeHere; ["helper", "MIS_freeHere", [], 10] call MIS_on;
    };
    // a few steps together
    [1.5] call MIS_walk; sleep 1;
    private _who = _i select [0, 1]; private _what = if (count _i == 4) then {_i select [1, 3]} else {_i};
    private _r = switch (true) do {
        case (count _i == 4 && {_who == "B"}): {["helper", "MIS_intHere", [_what, _spot], 30] call MIS_on};
        default {[_c] call (MISI get _what)};
    };
    if (isNil "_r" || {!(_r isEqualType [])}) then {_r = [false, "no answer"]};
    _r params ["_done", "_text"];
    if (!_done) then {["SKIP", _id, "the interruption did not happen: " + _text] call MIS_say};
    if (_done && {count _i == 4}) then {
        // the one it happened to must be out of it, and nobody may carry on with half a litter
        private _f = if (_who == "B") then {
            [{(["helper", "MIS_bearingHere", [], 5] call MIS_on) isEqualTo false}, 6] call MIS_wait
        } else {[{!(call MISP_bearing)}, 6] call MIS_wait};
        [_id + ".released", _f, format ["%1 %2", ["the actor", "the helper"] select (_who == "B"), _text]] call MIS_check;
        sleep 1.5;
        if (_h != "tlk") then {
            private _up = _l getVariable ["acme_sked_lifted", false];
            [_id + ".setdown", !_up, format ["two are needed: still lifted by one %1, bearers %2", _up, _l getVariable ["acme_sked_bearers", []]]] call MIS_check;
        } else {
            ["INFO", _id + ".after", format ["%1; first bearer still holds %2, second %3", _text, !isNull (_l getVariable ["acme_drag_by", objNull]), !isNull (_l getVariable ["acme_carry_rear", objNull])]] call MIS_say;
        };
    } else {["INFO", _id + ".after", _text] call MIS_say};
    // (off the ladder first, as in the cells of one person)
    if (_i == "Alad") then {player action ["ladderOff", _c getOrDefault ["ladder", objNull]]; sleep 1; if ("ladder" in toLowerANSI animationState player) then {[_spot vectorAdd [-3, -4, 0], 0] call MIS_place; sleep 1}};
    [_spot] call MIS_normal;
    ["helper", "MIS_normalHere", [_spot], 40] call MIS_on;
    // the other one lets go with his own control
    private _fa = call MIS_freeHere;
    private _fb = ["helper", "MIS_freeHere", [], 10] call MIS_on;
    [_id + ".letgo", _fa && {_fb isEqualTo true}, format ["free after the right mouse button: actor %1, helper %2", _fa, _fb]] call MIS_check;
    {private _o = _c getOrDefault [_x, objNull]; if (!isNull _o) then {["MISS_del", [_o], 5] call MIS_srv}} forEach ["veh", "ladder"];
    [_c] call MIS_judge;
    // the helper, on every machine and on his own
    private _t0 = time; private _m = "";
    waitUntil {
        private _c2 = createHashMapFromArray [["spot", _spot], ["first", ""], ["key", _keyB], ["unit", _b], ["cas", objNull]];
        private _p = [_c2] call MIS_probe;
        _m = [_p select 0, [0]] call MIS_tell;
        if (_m != "") then {sleep 1.5};
        _m == "" || {time - _t0 > 10}
    };
    [_id + ".marksB", _m == "", [_m, "nobody has the helper marked as holding"] select (_m == "")] call MIS_check;
    private _okB = ["helper", "MIS_okHere", [], 15] call MIS_on;
    if (_okB isEqualType []) then {[_id + ".playerB", _okB select 0, _okB select 1] call MIS_check} else {["SKIP", _id + ".playerB", "the helper did not answer"] call MIS_say};
};
MIS_pairs = {
    params ["_letter", "_cells", "_until"];
    {
        _x params ["_h", "_i"];
        private _id = format ["%1.%2.%3", _letter, _h, _i];
        if (time > _until) then {["SKIP", _id, "the block's time was over"] call MIS_say} else {
            private _c = createHashMapFromArray [["id", _id], ["hold", _h], ["int", _i], ["role", MIS_role], ["unit", player], ["cas", objNull], ["thing", objNull], ["cart", objNull], ["use", ""], ["loss", []], ["first", ""]];
            private _t = time;
            private _run = [_c] spawn {params ["_c"]; [_c] call MIS_pairBody; _c set ["ended", true]};
            waitUntil {sleep 0.2; scriptDone _run || {time - _t > 150}};
            if !(_c getOrDefault ["ended", false]) then {if (!scriptDone _run) then {terminate _run}; ["SKIP", _id + ".end", "the cell's script stopped before its end"] call MIS_say};
            private _spot = _c getOrDefault ["spot", []];
            [_spot] call MIS_normal; [] call MIS_force;
            ["helper", "MIS_forceHere", [_spot], 40] call MIS_on;
            if (_spot isNotEqualTo []) then {["MISS_sweep", [_spot], 8] call MIS_srv};
            diag_log text format ["MISR|TIME|%1|%2 s", _id, (time - _t) toFixed 1];
        };
    } forEach _cells;
};
MIS_forceHere = {params ["_spot"]; [_spot] call MIS_normalHere; [] call MIS_force; true};

// ---- races: all three act at one moment of the server's clock ----
// kind -> [how many may get it (min, max), seconds until it is judged, code: did this player get it]
MIS_hasItem = {params ["_i"]; ([player] call MIS_inv) getOrDefault [toLowerANSI _i, 0]};
MISK = createHashMapFromArray [
    ["towE", [1, 1, 4]], ["towL", [1, 1, 4]], ["talE", [1, 1, 5]], ["frnL", [1, 1, 5]], ["carE", [1, 1, 5]], ["mix", [1, 1, 15]], ["acc", [1, 1, 16]],
    ["bag", [1, 1, 8]], ["cpr", [1, 1, 8]], ["bvm", [1, 1, 8]],
    ["pick", [1, 1, 4]], ["bagT", [1, 1, 4]], ["sling", [1, 1, 4]], ["ground", [1, 1, 4]],
    ["strap2", [0, 3, 15]], ["unstrap", [0, 3, 7]], ["loadtow", [0, 3, 8]], ["ends", [2, 2, 5]],
    ["splint", [1, 1, 8]], ["splinton", [1, 1, 8]], ["oxi", [1, 1, 6]]
];
// care whose item changes hands: what he carries before and after decides who got it, or whose was used up
MIS_raceItem = {params ["_k"]; switch (_k) do {case "splint"; case "splinton": {"ACME_SAMSplint"}; case "oxi": {"ACME_PulseOximeter"}; default {"ACME_SKED_Item"}}};
MIS_raceAct = {
    // [kind, role, ctx] -> stands ready (first call) or acts (second call)
    params ["_k", "_c", "_go"];
    private _l = _c get "thing"; private _p = _c get "cas"; private _role = MIS_role;
    private _near = {params ["_o"]; private _d = 90 + MIS_turn; private _q = _o getPos [1.2, _d]; [_q, _q getDir _o] call MIS_place};
    switch (true) do {
        // the whole start code of the hold: it stands him there itself, 0.4 s before he acts
        case (_k in ["towE", "towL", "talE", "frnL", "carE", "acc", "bag", "cpr", "bvm"]): {if (_go) then {[_c] call ((MISH get _k) select 0)}};
        case (_k == "mix"): {if (_go) then {[_c] call ((MISH get (switch (_role) do {case "actor": {"man"}; case "helper": {"acd"}; default {"acc"}})) select 0)}};
        // (his pack is emptied first, so that there is room; the kit comes back with the next cell)
        case (_k == "pick"): {if (_go) then {[player, _l] call acme_sked_fnc_pickUp} else {clearAllItemsFromBackpack player; [_l] call _near}};
        case (_k == "bagT"): {if (_go) then {[player, "bagTalon", _l] call acme_sked_fnc_request} else {[_l] call _near}};
        case (_k == "sling"): {if (_go) then {[player, "slingSked", _l] call acme_sked_fnc_request} else {[_l] call _near}};
        case (_k == "ground"): {if (_go) then {[player, "ACME_SKED_Item", _l] call acme_sked_fnc_request} else {clearAllItemsFromBackpack player; [_l] call _near}};
        case (_k == "strap2"): {
            private _to = if (_role == "helper") then {_c get "cart"} else {_l};
            if (_go) then {[player, _to, _p] call acme_sked_fnc_strapNearest} else {
                private _q = _p getPos [[1.6, 1.6, 1.9] select ((["actor", "helper", "watch"] find _role) max 0), [20, 200, 340] select ((["actor", "helper", "watch"] find _role) max 0)];
                [_q, _q getDir _p] call MIS_place;
            };
        };
        case (_k == "unstrap"): {
            switch (_role) do {
                case "actor": {if (_go) then {[player, "unstrap", _l] call acme_sked_fnc_request} else {[_p, 1.2] call MIS_atSide}};
                case "helper": {if (_go) then {[_c] call ((MISH get "towL") select 0)}};
                default {if (_go) then {[player, "takeHandle", _l] call acme_sked_fnc_request} else {[_l modelToWorldVisual [0, 0, 0], [_l, 2, 3] call MIS_handleMid, 0.5] call MIS_outside}};
            };
        };
        case (_k == "loadtow"): {
            switch (_role) do {
                case "actor": {if (_go) then {[_c] call ((MISH get "towL") select 0)}};
                case "helper": {if (_go) then {[player, _p, _c get "cart"] call ace_medical_treatment_fnc_loadUnit} else {[_p, 1.2] call MIS_atSide}};
                default {if (_go) then {[player, "unstrap", _l] call acme_sked_fnc_request} else {[_l modelToWorldVisual [0, 0, 0], [_l, 2, 3] call MIS_handleMid, 0.5] call MIS_outside}};
            };
        };
        case (_k in ["splint", "splinton", "oxi"]): {
            if (_go) then {
                [_p, ["leftleg", "leftarm"] select (_k == "oxi"), switch (_k) do {case "splint": {"RemoveSAMSplint"}; case "splinton": {"ApplySAMSplint"}; default {"RemovePulseOximeter"}}] call MIS_treat;
            } else {
                [_p, 1, [1, -1] select (_role == "helper")] call MIS_atSide;
                clearAllItemsFromBackpack player;
                if (_k == "splinton") then {player addItemToBackpack "ACME_SAMSplint"};
                if (_role == "actor") then {
                    if (_k == "oxi") then {_p setVariable ["ACM_breathing_PulseOximeter_Placement", [true, false], true]} else {
                        _p setVariable ["ACM_disability_SplintStatus", [0, 0, 0, 0, [1, 0] select (_k == "splinton"), 0], true];
                        _p setVariable ["ace_medical_fractures", [0, 0, 0, 0, 1, 0], true];
                    };
                };
            };
        };
        case (_k == "ends"): {if (_go) then {[player, "takeHandle", _l] call acme_sked_fnc_request} else {[_l] call _near}};
    };
};
MIS_raceGot = {
    params ["_k", "_c", "_had"];
    private _l = _c get "thing"; private _p = _c get "cas";
    switch (true) do {
        case (_k in ["towE", "towL", "talE", "frnL", "carE", "acc", "bag", "cpr", "bvm"]): {[_c] call ((MISH get _k) select 1)};
        case (_k == "mix"): {[_c] call ((MISH get (switch (MIS_role) do {case "actor": {"man"}; case "helper": {"acd"}; default {"acc"}})) select 1)};
        case (_k in ["pick", "ground", "splint", "oxi"]): {([[_k] call MIS_raceItem] call MIS_hasItem) > _had};
        case (_k == "splinton"): {([[_k] call MIS_raceItem] call MIS_hasItem) < _had};
        case (_k == "bagT"): {"talon" in toLowerANSI secondaryWeapon player};
        case (_k == "sling"): {"sked" in toLowerANSI secondaryWeapon player};
        case (_k == "ends"): {(player getVariable ["acme_sked_bearing", objNull]) isEqualTo _l};
        default {(call MISP_bearing) || {!isNull (_p getVariable ["acme_sked_litter", objNull])}};
    }
};
// on every client: get ready, act at the moment, tell the actor, let go
MIS_raceHere = {
    params ["_id", "_k", "_at", "_spot", "_thing", "_cas", "_other"];
    private _n = (["actor", "helper", "watch"] find MIS_role) max 0;
    MIS_turn = [0, 55, -55] select _n;
    [_spot, 3 + _n] call MIS_readyHere;
    private _c = createHashMapFromArray [["spot", _spot], ["unit", player], ["thing", _thing], ["cas", _cas], ["cart", _other]];
    [_k, _c, false] call MIS_raceAct;
    private _had = [[_k] call MIS_raceItem] call MIS_hasItem;
    waitUntil {serverTime >= _at};
    private _t = serverTime;
    [_k, _c, true] call MIS_raceAct;
    private _wait = (MISK get _k) select 2;
    waitUntil {sleep 0.1; serverTime >= _at + _wait};
    private _got = [_k, _c, _had] call MIS_raceGot;
    ["MIS_got", [_id, MIS_role, _got, format ["acted %1 s after the moment, marks %2", (_t - _at) toFixed 3, [player] call MIS_unitSigns]]] call CBA_fnc_globalEvent;
    waitUntil {sleep 0.1; serverTime >= _at + _wait + 2};
    // let go
    if (call MISP_bearing || {!isNull (player getVariable ["acme_frontObject", objNull])}) then {call MIS_rmb};
    if (_k in MISH) then {if ([_c] call ((MISH get _k) select 2)) then {[_c] call ((MISH get _k) select 3)}};
    if (_k == "mix") then {
        if (player getVariable ["ace_dragging_isDragging", false]) then {[_c] call ((MISH get "acd") select 3)};
        if (player getVariable ["ace_dragging_isCarrying", false]) then {[_c] call ((MISH get "acc") select 3)};
    };
    sleep 3;
    // (after compressions and bagging the medical menu opens again by design, and he kneels in front of it)
    if (_k in ["cpr", "bvm"] && {!isNull (uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull])}) then {closeDialog 0; sleep 1.5};
    private _s = []; private _t1 = time;
    // (who got the slung SKED or the Talon's bag wears it on his back)
    private _worn = if (_k in ["bagT", "sling"] && {_got}) then {["has on him talon_carry_bag_pack.p3d", "has on him sked_slung_pack.p3d"]} else {[]};
    waitUntil {sleep 1; _s = (call MIS_dirty) - _worn; _s isEqualTo [] || {time - _t1 > 9}};
    [format ["%1.clean.%2", _id, MIS_role], _s isEqualTo [], [str _s, "nothing left on him"] select (_s isEqualTo [])] call MIS_check;
    MIS_turn = 0;
    [] call MIS_force;
    true
};
MIS_gots = createHashMap;
["MIS_got", {params ["_id", "_role", "_got", "_text"]; if !(_id in MIS_gots) then {MIS_gots set [_id, []]}; (MIS_gots get _id) pushBack [_role, _got, _text]}] call CBA_fnc_addEventHandler;
MIS_races = {
    params ["_letter", "_cells", "_until"];
    {
        private _k = _x; private _id = format ["%1.%2", _letter, _k];
        if (time > _until) then {["SKIP", _id, "the block's time was over"] call MIS_say} else {
            private _r = if (_k in ["pick", "bagT", "sling", "ground", "strap2"]) then {["MISS_race", [_k], 45] call MIS_srv} else {
                private _h = switch (_k) do {case "unstrap"; case "loadtow"; case "ends": {"towL"}; case "splint"; case "splinton"; case "oxi": {"cpr"}; default {_k}};
                private _q = ["MISS_cell", ["actor", _h, ""], 75] call MIS_srv;
                if (_q isEqualType []) then {
                    if (_k == "loadtow") then {_q set [3, ["MISS_truck", [_q select 0], 8] call MIS_srv]};
                    // (the carrier is the thing itself in its own race)
                    [_q select 0, _q select 1, _q select 2, _q select 3]
                } else {_q}
            };
            if (!(_r isEqualType []) || {count _r != 4}) then {["SKIP", _id, "set up: " + str _r] call MIS_say} else {
                _r params ["_spot", "_thing", "_cas", "_other"];
                private _things = [_thing, _other] select {!isNull _x && {!(_x isKindOf "AllVehicles")}};
                ["MIS_base", [_id, objNull, _things, _cas, _spot]] call CBA_fnc_globalEvent;
                private _count = ["MISS_count", [_spot], 5] call MIS_srv;
                private _at = serverTime + 4.5;
                private _args = [_id, _k, _at, _spot, _thing, _cas, _other];
                private _asks = (["helper", "watch"] select {([_x] call MIS_ownerOf) > 0}) apply {[[_x] call MIS_ownerOf, "MIS_raceHere", _args] call MIS_send};
                _args call MIS_raceHere;
                {[_x, 25] call MIS_get} forEach _asks;
                private _g = MIS_gots getOrDefault [_id, []];
                private _won = _g select {_x select 1} apply {_x select 0};
                (MISK get _k) params ["_min", "_max"];
                private _txt = format ["took part %1, got it: %2; %3", _g apply {_x select 0}, _won, _g apply {(_x select 0) + " " + (_x select 2)}];
                if (count _g < 2) then {["SKIP", _id, "fewer than two players took part: " + _txt] call MIS_say} else {
                    if (_k in ["strap2", "unstrap", "loadtow"]) then {["INFO", _id, _txt] call MIS_say} else {[_id + ".one", count _won >= _min && {count _won <= _max}, _txt] call MIS_check};
                };
                // the thing itself, on every machine
                private _c = createHashMapFromArray [["spot", _spot], ["first", ""], ["key", _id], ["unit", objNull], ["cas", _cas]];
                private _m = ""; private _t0 = time; private _p = [];
                waitUntil {
                    _p = [_c] call MIS_probe; _m = [_p select 0, [1, 2, 3]] call MIS_tell;
                    if (_m != "") then {sleep 1.5};
                    _m == "" || {time - _t0 > 10}
                };
                [_id + ".marks", _m == "", [_m, "nothing marked as held on any machine"] select (_m == "")] call MIS_check;
                private _n = ["MISS_count", [_spot], 5] call MIS_srv;
                if (_n isEqualType 0) then {
                    // (a rolled, packed or folded one is no laid out litter: it must be gone from the ground)
                    if (_k in ["pick", "bagT", "sling"]) then {[_id + ".gone", isNull _thing, format ["the thing on the ground: %1", _thing]] call MIS_check}
                    else {if (_k != "ground") then {[_id + ".count", _n == _count, format ["litters before %1 after %2", _count, _n]] call MIS_check}};
                };
                if (_k == "ground") then {[_id + ".gone", isNull _thing || {!("ACME_SKED_Item" in itemCargo _thing)}, format ["left on the ground: %1", if (isNull _thing) then {"nothing"} else {itemCargo _thing}]] call MIS_check};
                if (!isNull _cas) then {
                    private _l = _cas getVariable ["acme_sked_litter", objNull]; private _in = objectParent _cas;
                    private _sane = switch (_k) do {
                        case "strap2": {!isNull _l && {_cas distance _l < 1.6}};
                        case "unstrap"; case "loadtow": {if (!isNull _in) then {isNull _l || {isNull attachedTo _cas}} else {if (isNull _l) then {isNull attachedTo _cas} else {_cas distance _l < 1.6}}};
                        default {isNull _l || {_cas distance _l < 1.6}};
                    };
                    [_id + ".where", _sane, format ["casualty: litter %1, attached to '%2', in '%3', z %4", typeOf _l, typeOf attachedTo _cas, typeOf _in, ((getPosATL _cas) select 2) toFixed 2]] call MIS_check;
                };
                ["MISS_sweep", [_spot], 8] call MIS_srv;
            };
        };
    } forEach _cells;
};

// ---- the helper's game is killed while he holds something ----
MIS_leave = {
    params ["_letter", "_cells", "_until"];
    private _stop = "";
    {
        private _h = _x; private _id = format ["%1.%2.leaves", _letter, _h];
        // (he left at the end of the block before: Steam may let him in only after several tries)
        if (!isNil "MIS_leftIn" && {_stop == ""}) then {
            private _t0 = time;
            if ([{(missionNamespace getVariable ["MIS_helperIn", []]) isNotEqualTo MIS_leftIn}, 1500] call MIS_wait) then {MIS_leftIn = nil} else {_stop = "the helper did not come back within 25 minutes"};
            _until = _until + (time - _t0);
            if (time - _t0 > 1) then {sleep 6; ["INFO", _id, format ["waited %1 s for the helper", (time - _t0) toFixed 0]] call MIS_say};
        };
        if (time > _until) then {_stop = "the block's time was over"};
        if (_stop != "") then {["SKIP", _id, _stop] call MIS_say} else {
            private _way = switch (_h) do {case "rear": {"talL"}; case "patient": {"towE"}; default {_h}};
            private _c = createHashMapFromArray [["id", _id], ["hold", _way], ["int", "gone"], ["role", MIS_role], ["unit", player], ["cas", objNull], ["thing", objNull], ["cart", objNull]];
            _c set ["use", (MISH get _way) select 4]; _c set ["loss", []]; _c set ["first", (MISH get _way) select 6];
            private _w = [_c, _way, "gone"] call MIS_cellSetup;
            private _spot = _c getOrDefault ["spot", []];
            private _b = objNull;
            if (_w == "") then {
                _b = ["helper", "MIS_readyHere", [_spot], 40] call MIS_on;
                if (!(_b isEqualType objNull) || {isNull _b}) then {_w = "the helper did not answer"};
            };
            if (_w == "") then {
                private _on = switch (_h) do {
                    case "rear": {
                        [_c get "thing"] call MISP_talonHead;
                        [{!isNil {player getVariable "acme_drag_state"}}, 8] call MIS_wait;
                        sleep 2;
                        ["helper", "MISP_talonRear", [_c get "thing"], 8] call MIS_on;
                        [{!isNull ((_this select 0) getVariable ["acme_carry_rear", objNull])}, 8, [_c get "thing"]] call MIS_wait
                    };
                    case "patient": {
                        // the helper himself lies strapped in a SKED that the actor tows
                        private _d = ["helper", "MIS_downHere", [], 40] call MIS_on;
                        ["MISS_del", [_c get "thing"], 5] call MIS_srv;
                        private _l = ["MISS_loadPlayer", [_b, _spot], 20] call MIS_srv;
                        if (!(_l isEqualType objNull) || {isNull _l}) exitWith {false};
                        _c set ["thing", _l];
                        ["MIS_base", [_c get "key", player, [_l], objNull, _spot]] call CBA_fnc_globalEvent;
                        sleep 0.4;
                        [_c] call ((MISH get "towL") select 0);
                        [{params ["_c"]; [_c] call ((MISH get "towL") select 1)}, 8, [_c]] call MIS_wait
                    };
                    default {
                        private _r = ["helper", "MIS_holdHere", [_h, _spot, _c get "thing", _c get "cas", _c get "cart"], 45] call MIS_on;
                        if !(_r isEqualType [] && {_r select 0}) then {["INFO", _id, format ["his answer to taking hold: %1", _r]] call MIS_say};
                        _r isEqualType [] && {_r select 0}
                    };
                };
                if (!_on) then {_w = "the hold did not begin"};
            };
            if (_w != "") then {["SKIP", _id, _w] call MIS_say} else {
                sleep 1.5;
                private _was = missionNamespace getVariable ["MIS_helperIn", []];
                MIS_leftIn = _was;
                // the runner kills the helper's game when it reads this line in the actor's log (run_mp.ps1 -Rejoin)
                diag_log text "MPS|JIPGO";
                private _t = time;
                private _gone = [{isNull (_this select 0) || {!((_this select 0) in allPlayers)}}, 60, [_b]] call MIS_wait;
                if (!_gone) then {
                    ["SKIP", _id, "the helper did not leave within 60 s: start the runner with -Rejoin"] call MIS_say;
                    _stop = "the helper does not leave (no -Rejoin)";
                } else {
                    ["INFO", _id, format ["the server lost him after %1 s", (time - _t) toFixed 1]] call MIS_say;
                    sleep 6;
                    if (_h in ["rear", "patient"]) then {
                        ["INFO", _id + ".lead", format ["the actor still drags: %1", !isNil {player getVariable "acme_drag_state"}]] call MIS_say;
                        call MIS_freeHere;
                    } else {_c set ["unit", objNull]};
                    [_c] call MIS_judge;
                    if (_h == "patient") then {
                        private _look = ["MISS_look", [_spot, ""], 5] call MIS_srv;
                        [_id + ".empty", _look isEqualType [] && {(_look findIf {typeOf _x == "ACME_SKED_Open"}) >= 0}, format ["his SKED is an empty one again: %1", if (_look isEqualType []) then {_look apply {typeOf _x}} else {_look}]] call MIS_check;
                    };
                    if (_forEachIndex < count _cells - 1) then {
                        // (waiting for him is not the block's time, and in his first seconds he cannot take hold of anything yet)
                        private _t1 = time;
                        private _back = [{!((missionNamespace getVariable ["MIS_helperIn", []]) isEqualTo (_this select 0))}, 2400, [_was]] call MIS_wait;
                        if (!_back) then {_stop = "the helper did not come back within 40 minutes"} else {sleep 6; MIS_leftIn = nil};
                        _until = _until + (time - _t1);
                    };
                };
            };
            [_spot] call MIS_normal; [] call MIS_force;
            if ("helper" in (call MIS_roles)) then {["helper", "MIS_forceHere", [_spot], 30] call MIS_on};
            if (_spot isNotEqualTo []) then {["MISS_sweep", [_spot], 8] call MIS_srv};
        };
    } forEach _cells;
};
