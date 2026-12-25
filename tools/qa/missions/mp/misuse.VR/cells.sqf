// One player's cells: hold, interrupt, look at every machine, compare.
// Results of a cell "A.towL.car": .released .player .marks .left .places .use .items .count

// ---- the comparison after an interruption ----
// ctx keys used: id key spot unit thing cas cart by hold int first use loss inv count mustEnd
MIS_judge = {
    params ["_c"];
    private _id = _c get "id"; private _i = _c get "int";
    private _wet = _c getOrDefault ["wet", false];
    private _i2 = if (count _i == 4) then {_i select [1, 3]} else {_i};      // (pairs: "Acar" is "car")
    // 1. every machine: marks and helper objects that were not there before. They may take up to 14 s to go.
    private _use = _c get "use";
    private _aim = if (_use in ["man", "acd", "acc", "bag", "cpr", "bvm", "touch"]) then {_c get "cas"} else {([_c get "thing", _c get "cart"] select (!isNull (_c get "cart")))};
    if (isNil "_aim") then {_aim = objNull};
    // what someone else can do is asked only where the thing still is what it was
    private _askUse = !_wet && {!(_i2 in ["pde", "plo", "lde", "ltd", "lve", "idl", "lin"])}
        && {!(_i2 == "pdi" && {_use in ["cpr", "bvm", "bag", "touch"]})} && {!(_i2 == "pwa" && {_use in ["man", "acd", "acc", "cpr", "bvm", "tow", "front", "cart", "ends"]})};
    if (_askUse && {!isNull _aim}) then {["MISS_byAt", [_c get "role", _aim, _c get "spot"], 5] call MIS_srv};
    // (knocked out: woken after 6 s as a stimulus does it. He wakes up on his back and lies there until he clicks to get
    // up, which is done here as the click does. How it went is written down.)
    // (in a pair only when it was he: "Aunc")
    if (_i2 == "unc" && {!(count _i == 4 && {_i select [0, 1] == "B"})}) then {
        private _tU = time; private _how = "by himself";
        if !([{!(player getVariable ["ACE_isUnconscious", false])}, 6] call MIS_wait) then {
            [player, false, 0, true] call ace_medical_fnc_setUnconscious; _how = "by the wake-up event";
            if !([{!(player getVariable ["ACE_isUnconscious", false])}, 4] call MIS_wait) then {
                {if (([_x, ace_medical_STATE_MACHINE] call CBA_statemachine_fnc_getCurrentState) == "Unconscious") then {[_x, ace_medical_STATE_MACHINE, "Unconscious", "Injured", {[_this, false] call ace_medical_status_fnc_setUnconsciousState}, "test"] call CBA_statemachine_fnc_manualTransition} else {[_x, false] call ace_medical_status_fnc_setUnconsciousState}} forEach [player]; _how = "by hand";
                [{!(player getVariable ["ACE_isUnconscious", false])}, 3] call MIS_wait;
            };
        };
        private _tW = time - _tU; sleep 1.2;
        private _lay = [player getVariable ["ACM_core_Lying_State", false], animationState player, lifeState player];
        player call ACM_core_fnc_getUp; sleep 2.5;
        diag_log text format ["MIS|INFO|%1.woke|%2 after %3 s; then lying %4; 2.5 s after the click to get up: %5", _id, _how, _tW toFixed 1, _lay, [player getVariable ["ACM_core_Lying_State", false], animationState player, lifeState player]];
    };
    private _t0 = time; private _p = []; private _clean = false;
    waitUntil {
        sleep 1.5;
        _p = [_c, ["", _use] select _askUse] call MIS_probe;
        _clean = ((_p select 0) findIf {private _d = _x select 1; (_d findIf {_x isNotEqualTo []}) >= 0}) < 0;
        _clean || {time - _t0 > 14}
    };
    _p params ["_a", "_look", "_need"];
    if (count _a < _need) then {[_id + ".answers", false, format ["%1 of %2 machines answered: %3", count _a, _need, _a apply {_x select 0}]] call MIS_check};
    private _took = format ["%1 s after", (time - _t0) toFixed 1];
    // (after a death his rifle and pack lie on the ground: that is not a leftover)
    if (_i2 == "die") then {{private _d = _x select 1; _d set [3, (_d select 3) select {!("weaponholder" in _x)}]} forEach _a};
    // (the mask and the ventilator stay on the casualty by design: their own parts are no leftover while they are on)
    if ((_c get "hold") in ["nrb", "ven"] && {!isNull (_c get "cas")} && {[_c] call ((MISH get (_c get "hold")) select 2)}) then {
        {private _d = _x select 1; _d set [3, (_d select 3) select {!("mask_visual" in _x) && {!("tubelink" in _x)} && {!("quantumcable" in _x)} && {!("iv_line" in _x)}}]} forEach _a;
    };
    private _m = [_a, [0, 1, 2]] call MIS_tell;
    [_id + ".marks", _m == "", [_m, "nobody is marked as holding, on " + str (_a apply {_x select 0}) + ", " + _took] select (_m == "")] call MIS_check;
    private _l = [_a, [3]] call MIS_tell;
    [_id + ".left", _l == "", [_l, "no helper object left, " + _took] select (_l == "")] call MIS_check;
    // 2. the player himself
    (call MIS_playerOk) params ["_ok", "_txtP"];
    [_id + ".player", _ok, _txtP] call MIS_check;
    // 3. where the litter and the casualty are
    if (_look isNotEqualTo []) then {
        ([_a, _look, _wet] call MIS_places) params ["_bad", "_txt"];
        [_id + ".places", _bad isEqualTo [], ([_txt, _bad] select (_bad isNotEqualTo [])) joinString "; "] call MIS_check;
    };
    private _cas = _c get "cas";
    if (!isNull _cas) then {
        ([_a, _wet, _i2 == "plo"] call MIS_casPlace) params ["_bad", "_txt"];
        [_id + ".casualty", _bad isEqualTo [], ([_txt, _bad joinString "; "] select (_bad isNotEqualTo []))] call MIS_check;
        // strapped before, he still is (except where that was the interruption)
        // (the wheeled carrier deleted from under a loaded Talon: he stays strapped on the Talon, which stands on the ground)
        private _cartGone = _i2 == "lde" && {(_c get "hold") == "carL"};
        if (_c getOrDefault ["strapped", false] && {_cartGone || {!(_i2 in ["lde", "ltd", "plo", "pwa"])}}) then {
            private _lit = _cas getVariable ["acme_sked_litter", objNull];
            [_id + ".strapped", !isNull _lit && {_cas distance _lit < 1.6}, format ["he is on %1, %2 m from its middle, attached to %3", typeOf _lit, (_cas distance _lit) toFixed 2, typeOf attachedTo _cas]] call MIS_check;
        };
        if (_c getOrDefault ["strapped", false] && {!_cartGone} && {_i2 in ["lde", "ltd"]}) then {
            [_id + ".freed", isNull (_cas getVariable ["acme_sked_litter", objNull]) && {isNull attachedTo _cas}, format ["litter deleted: his litter variable %1, attached to '%2'", _cas getVariable ["acme_sked_litter", objNull], typeOf attachedTo _cas]] call MIS_check;
        };
    };
    if (_i2 == "pde" && {_c getOrDefault ["strapped", false]}) then {
        // the casualty is gone (a player who left, body cleanup): the litter has to be an empty one again
        private _free = _look select {typeOf _x in ["ACME_SKED_Open", "ACME_Talon_Open"] && {isNull (_x getVariable ["acme_sked_patient", objNull])}};
        [_id + ".empty", _free isNotEqualTo [], format ["litters there now: %1", _look apply {typeOf _x}]] call MIS_check;
    };
    // 4. someone else can use it: asked on every machine
    if (_askUse && {!isNull _aim}) then {
        private _no = _a select {(_x select 4) != "yes"} apply {(_x select 0) + " " + (_x select 4)};
        [_id + ".use", _no isEqualTo [], format ["%1 beside it can take it (%2): %3", "another person", _use, [_no joinString ", ", "yes on every machine"] select (_no isEqualTo [])]] call MIS_check;
        ["MISS_byAt", [_c get "role", objNull, _c get "spot"], 5] call MIS_srv;
    };
    // 5. things: what he carried, and the litters on the spot
    private _now = if (_i2 == "die" && {!alive (_c get "unit")}) then {
        private _b = _c get "unit";
        [_b, nearestObjects [_b, ["WeaponHolderSimulated", "GroundWeaponHolder"], 6]] call MIS_inv
    } else {[player] call MIS_inv};
    ([_c get "inv", _now] call MIS_invDiff) params ["_less", "_more"];
    private _lost = _less select {!((_x select 0) in (_c get "loss"))};
    // (a used tank comes back under its empty class)
    private _new = _more select {!((_x select 0) in (_c get "loss"))};
    // (27 m away with a raised bag: the line snaps, the catheter comes out, and what is left of the 500 ml bag is his, at
    // most one 250 ml bag, as after a catheter pulled by hand)
    if (_c get "hold" == "bag" && {_i2 == "wat"}) then {_new = _new select {_x isNotEqualTo ["ace_salineiv_250", 1]}};
    [_id + ".items", _lost isEqualTo [] && {_new isEqualTo []}, format ["%1 missing %2, new %3%4", ["he carries:", "on his body and beside it:"] select (_i2 == "die"), _lost, _new,
        ["", format [", used up or on the casualty %1", _less - _lost]] select (_less isNotEqualTo _lost)]] call MIS_check;
    private _n = ["MISS_count", [_c get "spot"], 5] call MIS_srv;
    private _want = (_c get "count") - ([0, 1] select (_i2 in ["lde", "ltd"]));
    if (_n isEqualType 0) then {[_id + ".count", _n == _want, format ["litters and carriers on the spot: %1, expected %2 (vehicle cargo and stowed ones counted)", _n, _want]] call MIS_check};
};

// ---- a cell for one player ----
MIS_cellSetup = {
    // gives back "" or why it cannot run
    params ["_c", "_h", "_i"];
    [[]] call MIS_normal;
    closeDialog 0;
    player setUnitLoadout MIS_loadout;
    player setVariable ["ace_medical_medicClass", 2, true];
    private _r = ["MISS_cell", [MIS_role, _h, _i], 75] call MIS_srv;
    if !(_r isEqualType []) exitWith {str _r};
    _r params ["_spot", "_thing", "_cas", "_cart", "_by"];
    _c set ["spot", _spot]; _c set ["thing", _thing]; _c set ["cas", _cas]; _c set ["cart", _cart]; _c set ["by", _by];
    _c set ["strapped", !isNull _cas && {!isNull (_cas getVariable ["acme_sked_litter", objNull])}];
    [_spot vectorAdd [-3, -4, 0], 0] call MIS_place;
    player selectWeapon primaryWeapon player;
    sleep 1;
    _c set ["unit", player];
    _c set ["count", ["MISS_count", [_spot], 5] call MIS_srv];
    _c set ["inv", [player] call MIS_inv];
    _c set ["key", format ["%1_%2", MIS_role, _c get "id"]];
    ["MIS_base", [_c get "key", player, [_thing, _cart] select {!isNull _x}, _cas, _spot]] call CBA_fnc_globalEvent;
    sleep 0.4;
    ""
};
MIS_cellBody = {
    params ["_c"];
    private _id = _c get "id"; private _h = _c get "hold"; private _i = _c get "int";
    // a control: he does nothing at all and must come out clean, and nothing may count as held
    if (_h == "idl") exitWith {
        private _w = [_c, "man", "idl"] call MIS_cellSetup;
        if (_w != "") exitWith {["SKIP", _id, _w] call MIS_say};
        _c set ["use", "touch"]; _c set ["loss", []]; _c set ["first", ""];
        [_id + ".control", !([_c] call ((MISH get "man") select 2)), "nothing taken: the test must not call it held"] call MIS_check;
        [_c] call MIS_judge;
    };
    (MISH get _h) params ["_begin", "_both", "_any", "_letGo", "_use", "_loss", "_first"];
    _c set ["use", _use]; _c set ["loss", _loss]; _c set ["first", _first];
    private _w = [_c, _h, _i] call MIS_cellSetup;
    if (_w != "") exitWith {["SKIP", _id, "set up: " + _w] call MIS_say};
    // take hold
    _w = [_c] call _begin;
    if (isNil "_w") then {_w = ""};
    private _t = time;
    private _on = [{params ["_c", "_both"]; [_c] call _both}, [9, 22] select (_h in ["acc", "acd"]), [_c, _both]] call MIS_wait;
    if (!_on) exitWith {
        ["SKIP", _id, format ["could not begin: %1; marks %2, animation %3", [_w, "nothing happened"] select (_w == ""), [player] call MIS_unitSigns, animationState player]] call MIS_say;
        [_c] call _letGo;
    };
    sleep 1.5;
    if (_i == "rel") then {
        // control for the marks: while he holds it, the marks must say so
        private _m = ([player] call MIS_unitSigns) + ([_c get "cas"] call MIS_casSigns) + ([_c get "thing"] call MIS_thingSigns) + ([_c get "cart"] call MIS_thingSigns);
        if (_h in ["csl", "ivm", "lar", "tho", "suc", "nrb", "ven"]) then {["INFO", _id + ".held", format ["held after %1 s; marks %2", (time - _t) toFixed 1, _m]] call MIS_say}
        else {[_id + ".held", _m isNotEqualTo [], format ["control, while held: %1", _m]] call MIS_check};
        // (2026-12-24: everyone else saw him bag 1.5 times too fast. During a hold at the casualty all show the same speed)
        if (_h in ["bvm", "cpr", "htc", "bp", "ivm", "suc", "lar", "csl", "tho"]) then {
            private _seen = (([_c, ""] call MIS_probe) select 0) apply {
                private _s = ((_x select 1) select 0) select {"animation speed" in _x};
                [_x select 0, [_s param [0, "animation speed 1.00"], 16] call {params ["_t", "_n"]; _t select [_n]}]
            };
            private _odd = _seen select {(_x select 1) != "1.00"};
            if (_h in ["bvm", "cpr", "htc", "bp"]) then {[_id + ".speed", _odd isEqualTo [], format ["his animation speed while he holds, on every machine: %1", _seen]] call MIS_check}
            else {["INFO", _id + ".speed", format ["his animation speed while he holds, on every machine: %1", _seen]] call MIS_say};
        };
    };
    // interrupt
    private _r = [_c] call (MISI get _i);
    if (isNil "_r" || {!(_r isEqualType [])}) then {_r = [false, "no answer"]};
    _r params ["_done", "_what"];
    if (!_done) then {["SKIP", _id, "the interruption did not happen: " + _what + ". He lets go the normal way instead."] call MIS_say};
    private _stays = _h in ["nrb", "ven"];
    private _held = if (_stays) then {false} else {[_c] call _any};
    if (_done && {!_stays}) then {
        // (ACE's own drag and carry of a casualty go on while he swims, on purpose: that is how one is brought ashore)
        if (_i in MIS_mustEnd && {!(_i == "wat" && {_h in ["acd", "acc"]})}) then {
            // up to 5 s for the server to end it
            private _t1 = time;
            if (_held) then {[{params ["_c", "_any"]; !([_c] call _any)}, 5, [_c, _any]] call MIS_wait; _held = [_c] call _any};
            [_id + ".released", !_held, format ["%1; %2", _what, [format ["let go by itself (looked %1 s)", (time - _t1) toFixed 1], format ["STILL HELD: %1", [_c get "unit"] call MIS_unitSigns]] select _held]] call MIS_check;
        } else {
            if (_i != "rel") then {["INFO", _id + ".after", format ["%1; still held %2", _what, _held]] call MIS_say};
        };
    };
    if (_done && {_stays}) then {["INFO", _id + ".after", format ["%1; still on the casualty %2", _what, [_c] call _any]] call MIS_say};
    // back to normal
    private _spot = _c get "spot";
    if (_i == "wat") then {
        if (_held) then {[_c] call _letGo; sleep 1.5};
        [_spot, 0] call MIS_place; sleep 1;
    };
    if (_i == "lad") then {player action ["ladderOff", _c getOrDefault ["ladder", objNull]]; sleep 1; if ("ladder" in toLowerANSI animationState player) then {[_spot vectorAdd [-3, -4, 0], 0] call MIS_place; sleep 1}};
    [_spot] call MIS_normal;
    // still held: let go with the player's own control
    if (!_stays || {_i == "rel"}) then {
        if (_held || {[_c] call _any} || {_i == "rel"}) then {
            [_c] call _letGo;
            private _off = [{params ["_c", "_any"]; !([_c] call _any)}, 6, [_c, _any]] call MIS_wait;
            [_id + ".letgo", _off, ["his own control did not end it: " + str ([player] call MIS_unitSigns), "let go with his own control"] select _off] call MIS_check;
        };
    };
    {private _o = _c getOrDefault [_x, objNull]; if (!isNull _o && {_i != "plo"} && {_i != "lve"}) then {["MISS_del", [_o], 5] call MIS_srv}} forEach ["veh", "ladder"];
    // (after compressions, bagging and the windows opened from the medical menu it opens again by design, and he kneels in
    // its pose: closed as he would)
    if (_h in ["cpr", "bvm", "csl", "ivm", "suc", "lar", "tho"] && {alive player}) then {
        if ([{!isNull (uiNamespace getVariable ["ace_medical_gui_menuDisplay", displayNull])}, 2.5] call MIS_wait) then {
            ["INFO", _id + ".menu", "the medical menu opened again: closed"] call MIS_say;
            // (2026-12-24: his animation speed stayed at 1.5 afterwards, three of six times. Every change of it, and of who owns it)
            [_id] spawn {
                params ["_id"]; private _t0 = diag_tickTime; private _last = "";
                while {diag_tickTime - _t0 < 5} do {
                    private _s = format ["speed %1, menu %2, pose %3, epochs %4, owns speed %5, stance %6, menu to 'after treatment' %7, remote %8, treatment %9, %10, stance as the hold sees it %11, end hint '%12', hold active %13",
                        (getAnimSpeedCoef player) toFixed 2, dialog, (player getVariable ["ACME_menuPose", []]) param [0, "-"],
                        ["ACME_menuPoseEpoch", "ACME_menuPoseGenericEpoch", "ACME_menuPoseReleasedEpoch"] apply {player getVariable [_x, "-"]},
                        [player] call ACME_fnc_providerAnimSpeedOwned, [player, true] call ACME_fnc_providerStanceOwned, !isNull (player getVariable ["ACME_menuPoseAfterTreatment", objNull]),
                        player getVariable ["ACME_treatmentPoseRemote", []], [player getVariable ["ACME_treatmentPoseState", []], player getVariable ["ACME_nativeTreatmentRate", []]] apply {count _x}, animationState player, [player] call ACME_fnc_providerStanceOwned, player getVariable ["ace_medical_treatment_endInAnim", ""], missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]];
                    if (_s != _last) then {diag_log text format ["MIS|TRACE|%1|+%2 s: %3", _id, (diag_tickTime - _t0) toFixed 2, _s]; _last = _s};
                    sleep 0.01;
                };
            };
            sleep 0.03;
            closeDialog 0; sleep 1.5;
        };
    };
    [_c] call MIS_judge;
    // the ventilator and the mask: exactly one, on him or in a pack
    if (_h == "ven" && {_i != "pde"} && {_i != "die"}) then {
        private _on2 = (_c get "cas") getVariable ["ACME_vent_onPatient", false]; private _in = ([player] call MIS_inv) getOrDefault ["acme_ventilator", 0];
        [_id + ".one", ([0, 1] select _on2) + _in == 1, format ["ventilators: on the casualty %1, in his pack %2", _on2, _in]] call MIS_check;
    };
    if (_h == "nrb" && {_i != "pde"} && {_i != "die"}) then {
        private _on2 = (_c get "cas") getVariable ["ACME_nrb_on", false]; private _in = ([player] call MIS_inv) getOrDefault ["acme_nrbmask", 0];
        // (putting one on does not use it up, as the mod has always had it: he keeps exactly the one he brought)
        [_id + ".one", _in == 1, format ["masks: on the casualty %1, in his pack %2", _on2, _in]] call MIS_check;
    };
};
MIS_cell = {
    params ["_letter", "_cell"];
    _cell params ["_h", "_i"];
    private _id = format ["%1.%2.%3", _letter, _h, _i];
    if (_h == "spec") exitWith {
        private _r = ["MISS_spec", [MIS_role, _i], 90] call MIS_srv;
        if !(_r isEqualType []) exitWith {["SKIP", _id, "no answer from the server within 90 s"] call MIS_say};
        {
            if ((_x select 0) == "SKIP") then {["SKIP", _id + "." + (_x select 1), _x select 2] call MIS_say} else {[_id + "." + (_x select 1), _x select 2, _x select 3] call MIS_check};
        } forEach _r;
    };
    private _c = createHashMapFromArray [["id", _id], ["hold", _h], ["int", _i], ["role", MIS_role], ["unit", player], ["cas", objNull], ["thing", objNull], ["cart", objNull], ["use", ""], ["loss", []], ["first", ""]];
    private _t = time;
    // (its own script: an error or a hang in one cell does not end the block)
    private _run = [_c] spawn {params ["_c"]; [_c] call MIS_cellBody; _c set ["ended", true]};
    waitUntil {sleep 0.2; scriptDone _run || {time - _t > 130}};
    if !(_c getOrDefault ["ended", false]) then {
        if (!scriptDone _run) then {terminate _run};
        ["SKIP", _id + ".end", format ["the cell's script stopped after %1 s without its end (see the script error in this RPT, %2)", (time - _t) toFixed 0, MIS_role]] call MIS_say;
    };
    // whatever is left is taken off by force, so that the next cell starts clean (what was wrong is in the lines above)
    private _spot = _c getOrDefault ["spot", []];
    [_spot] call MIS_normal;
    [] call MIS_force;
    if (_spot isNotEqualTo []) then {["MISS_sweep", [_spot], 8] call MIS_srv};
    diag_log text format ["MISR|TIME|%1|%2 s", _id, (time - _t) toFixed 1];
};
MIS_force = {
    closeDialog 0;
    if ((call MIS_dirty) isEqualTo []) exitWith {};
    call MIS_rmb;
    if (player getVariable ["ace_dragging_isDragging", false]) then {[player, player getVariable ["ace_dragging_draggedObject", objNull]] call ace_dragging_fnc_dropObject};
    if (player getVariable ["ace_dragging_isCarrying", false]) then {[player, player getVariable ["ace_dragging_carriedObject", objNull]] call ace_dragging_fnc_dropObject_carry};
    if (player getVariable ["ACME_hang_Active", false]) then {[true] call ACME_fnc_hangBagStop};
    if (player getVariable ["ACME_DP_Active", false]) then {[true, player] call ACME_fnc_directPressureStop};
    if ((missionNamespace getVariable ["ACM_circulation_CPR_LocalSession", []]) isNotEqualTo []) then {player setVariable ["ACM_circulation_CPR_Cancel", true]};
    missionNamespace setVariable ["ACM_core_ContinuousAction_Active", false];
    sleep 2;
    if (!isNull attachedTo player) then {detach player};
    if ((call MIS_dirty) isNotEqualTo []) then {
        [player, ""] remoteExecCall ["switchMove", 0];
        player setAnimSpeedCoef 1;
    };
    sleep 0.5;
    private _d = call MIS_dirty;
    if (_d isNotEqualTo []) then {["INFO", MIS_role + ".dirty", format ["starts the next cell with: %1", _d]] call MIS_say};
};
// what he carries as marks although he should hold nothing (MIS_idleSigns: what an idle player shows, client.sqf)
MIS_dirty = {([player] call MIS_unitSigns) - MIS_idleSigns};
// a player's share of a block: the next cell from the server until none is left
MIS_lane = {
    params ["_letter"];
    private _n = 0;
    while {true} do {
        private _cell = ["MISS_next", [_letter, MIS_role], 20] call MIS_srv;
        if (!(_cell isEqualType []) || {_cell isEqualTo []}) exitWith {};
        _n = _n + 1;
        if ((_cell select 1) == "x") then {[_letter, _cell] call MIS_twoCell} else {[_letter, _cell] call MIS_cell};
    };
    _n
};

// ---- can he take a second thing while he holds one ----
// (block P) Beside him the server lays, one after another: a loaded SKED, an empty SKED, a Talon, a carrier, a casualty.
MIS_twoCell = {
    params ["_letter", "_cell"];
    _cell params ["_h"];
    private _id = format ["%1.%2", _letter, _h];
    private _c = createHashMapFromArray [["id", _id], ["hold", _h], ["int", "x"], ["role", MIS_role], ["unit", player], ["cas", objNull], ["thing", objNull], ["cart", objNull]];
    private _run = [_c] spawn {params ["_c"]; [_c] call MIS_twoBody; _c set ["ended", true]};
    private _t = time;
    waitUntil {sleep 0.2; scriptDone _run || {time - _t > 300}};
    if !(_c getOrDefault ["ended", false]) then {if (!scriptDone _run) then {terminate _run}; ["SKIP", _id + ".end", "the cell's script stopped before its end"] call MIS_say};
    private _spot = _c getOrDefault ["spot", []];
    [_spot] call MIS_normal; [] call MIS_force;
    if (_spot isNotEqualTo []) then {["MISS_sweep", [_spot], 8] call MIS_srv};
};
MIS_twoBody = {
    params ["_c"];
    private _id = _c get "id"; private _h = _c get "hold";
    (MISH get _h) params ["_begin", "_both", "_any", "_letGo", "_use", "_loss", "_first"];
    _c set ["use", _use]; _c set ["loss", _loss]; _c set ["first", _first];
    private _w = [_c, _h, "x"] call MIS_cellSetup;
    if (_w != "") exitWith {["SKIP", _id, "set up: " + _w] call MIS_say};
    _w = [_c] call _begin;
    if !([{params ["_c", "_both"]; [_c] call _both}, [9, 22] select (_h in ["acc", "acd"]), [_c, _both]] call MIS_wait) exitWith {["SKIP", _id, "could not begin: " + str _w] call MIS_say; [_c] call _letGo};
    sleep 1;
    {
        _x params ["_kind", "_starts"];
        private _o = ["MISS_second", [MIS_role, _kind, getPosATL player, (getDir player) + 90, _c get "spot"], 25] call MIS_srv;
        if (!(_o isEqualType objNull) || {isNull _o}) then {["SKIP", _id + "." + _kind, "the second thing could not be set up"] call MIS_say} else {
            // (the server has just put it beside him: his machine can still have it where it was made, 12 m off)
            [{(player distance (_this select 0)) < 3}, 5, [_o]] call MIS_wait;
            sleep 0.5;
            private _may = [];
            // whether he can ask for it at all: ACE's menu key (its own list of what does not matter to it), ACE's keys for
            // drag and carry, the medical menu
            private _menu = [player, objNull, ["isNotInside", "isNotDragging", "isNotCarrying", "isNotSwimming", "notOnMap", "isNotEscorting", "isNotSurrendering", "isNotHandcuffed", "isNotSitting", "isNotOnLadder", "isNotRefueling"]] call ace_common_fnc_canInteractWith;
            private _keys = [player, objNull, ["isNotDragging", "isNotCarrying"]] call ace_common_fnc_canInteractWith;
            private _medical = [player, _o, ["isNotInside", "isNotSwimming"]] call ace_common_fnc_canInteractWith && {[player, _o] call ace_medical_gui_fnc_canOpenMenu};
            private _shut = [];
            {
                _x params ["_name", "_can", "_do"];
                if ([_o] call _can) then {
                    private _reach = switch (_name) do {case "CPR": {_medical}; case "ACE carry"; case "ACE drag": {_menu || _keys}; default {_menu}};
                    if (_reach) then {_may pushBack [_name, _do, _can]} else {_shut pushBack _name};
                };
            } forEach _starts;
            ["INFO", _id + "." + _kind + ".gate", format ["ACE menu %1, its keys %2, medical menu %3; hands free %4; compressing %5, bagging %6, bag up %7; allowed by its rule but out of reach: %8", _menu, _keys, _medical,
                [player] call acme_sked_fnc_handsFree, player getVariable ["ACM_circulation_isPerformingCPR", false], player getVariable ["ACM_breathing_isUsingBVM", false], player getVariable ["ACME_hang_Active", false], _shut]] call MIS_say;
            if (_may isEqualTo []) then {[_id + "." + _kind, true, format ["none of %1 is offered", _starts apply {_x select 0}]] call MIS_check} else {
                {
                    _x params ["_name", "_do", "_can"];
                    // (the thing tried before this one ended the first hold: taken again, so that each is tried with it)
                    if !([_c] call _any) then {
                        [_c get "spot"] call MIS_normal; [] call MIS_force; sleep 0.5;
                        [_c] call _begin;
                        [{params ["_c", "_both"]; [_c] call _both}, [9, 22] select (_h in ["acc", "acd"]), [_c, _both]] call MIS_wait;
                        sleep 0.5;
                    };
                    if !([_c] call _any) then {["INFO", _id + "." + _kind + "." + _name, "the first hold could not be taken again"] call MIS_say; continue};
                    if !([_o] call _can) then {["INFO", _id + "." + _kind + "." + _name, format ["not offered any more (%1 m off)", (player distance _o) toFixed 1]] call MIS_say; continue};
                    [_o] call _do;
                    // (what became of both in the 2.5 s, said only when he ends up with neither. ACE's Carry waits up to 5 s for
                    // him to stand up: there it must be in his arms by then)
                    private _path = [];
                    private _lift = _name == "ACE carry";
                    for "_i" from 1 to ([10, 26] select _lift) do {
                        sleep 0.25;
                        if (_lift && {_i >= 10} && {(attachedTo _o) isEqualTo player}) exitWith {};
                        _path pushBack [_i * 0.25, (player distance _o) toFixed 1, animationState player, animationState _o, [attachedTo _o] apply {if (isNull _x) then {""} else {typeOf _x}},
                            !isNull (player getVariable ["acme_drag_target", objNull]), player getVariable ["ace_dragging_isDragging", false], player getVariable ["ace_dragging_isCarrying", false],
                            missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false], dialog, currentWeapon player, unitPos player, stance player];
                    };
                    private _first2 = [_c] call _any;
                    private _second = !isNull (_o getVariable ["acme_drag_by", objNull]) || {!isNull (_o getVariable ["acme_frontHolder", objNull])} || {!isNull (_o getVariable ["acme_cartOperator", objNull])}
                        || {player in (_o getVariable ["acme_sked_bearers", []])} || {(attachedTo _o) isEqualTo player} || {(_o getVariable ["ACM_circulation_CPR_Medic", objNull]) isEqualTo player};
                    [_id + "." + _kind + "." + _name, !(_first2 && _second) && {_second || {!_lift}}, format ["offered while he holds the first; after taking it: first held %1, second held %2", _first2, _second]] call MIS_check;
                    if (_second && {_lift || {_name == "ACE drag"}}) then {[_id + "." + _kind + "." + _name + ".stance", (toLower unitPos player) == "auto", format ["his stance is his own again (%1)", unitPos player]] call MIS_check};
                    if (!_first2 && {!_second}) then {{["INFO", _id + "." + _kind + "." + _name + ".neither", str _x] call MIS_say} forEach _path};
                    // let go of the second
                    if (player in (_o getVariable ["acme_sked_bearers", []])) then {[player] call acme_sked_fnc_letGo; sleep 1};
                    if (_o isKindOf "CAManBase" && {(_o getVariable ["ACM_circulation_CPR_Medic", objNull]) isEqualTo player}) then {player setVariable ["ACM_circulation_CPR_Cancel", true]; sleep 2};
                    if ((attachedTo _o) isEqualTo player && {player getVariable ["ace_dragging_isCarrying", false]}) then {[player, _o] call ace_dragging_fnc_dropObject_carry; sleep 1};
                } forEach _may;
            };
            ["MISS_secondOff", [_o], 6] call MIS_srv;
        };
        // (the second thing ended the first hold: taken again for the next one)
        if !([_c] call _any) then {
            [_c get "spot"] call MIS_normal; [] call MIS_force; sleep 0.5;
            [_c] call _begin;
            [{params ["_c", "_both"]; [_c] call _both}, [9, 22] select (_h in ["acc", "acd"]), [_c, _both]] call MIS_wait;
            sleep 0.5;
        };
        if !([_c] call _any) exitWith {["INFO", _id, "the first hold ended on the way and could not be taken again; the later things were not tried"] call MIS_say};
    } forEach [
        ["skedL", [
            ["end handle", {params ["_o"]; [player, _o] call acme_sked_fnc_canTakeHandle}, {params ["_o"]; [player, "takeHandle", _o] call acme_sked_fnc_request}],
            ["side handle", {params ["_o"]; [player, _o, 0] call acme_sked_fnc_canSideLift}, {params ["_o"]; [player, "takeSideL", _o] call acme_sked_fnc_request}],
            ["tow", {params ["_o"]; [player, _o] call acme_sked_fnc_dragCan}, {params ["_o"]; [player, _o] call acme_sked_fnc_dragStart}],
            ["ACE carry", {params ["_o"]; [player, _o] call ace_dragging_fnc_canCarry}, {params ["_o"]; [player, _o] call ace_dragging_fnc_startCarry}]
        ]],
        ["talon", [
            ["end", {params ["_o"]; [player, _o] call acme_sked_fnc_dragCan}, {params ["_o"]; [player, "talonPickup", _o] call acme_sked_fnc_request}],
            ["front", {params ["_o"]; [player, _o] call acme_sked_fnc_frontCan}, {params ["_o"]; [player, "frontLift", _o] call acme_sked_fnc_request}],
            ["ACE carry", {params ["_o"]; [player, _o] call ace_dragging_fnc_canCarry}, {params ["_o"]; [player, _o] call ace_dragging_fnc_startCarry}]
        ]],
        ["cart", [
            ["push", {params ["_o"]; [player, "cartPull", _o] call acme_sked_fnc_carrierCan}, {params ["_o"]; [player, "cartPull", _o] call acme_sked_fnc_request}]
        ]],
        ["man", [
            ["drag", {params ["_o"]; [player, _o] call acme_sked_fnc_dragCan}, {params ["_o"]; [player, _o] call acme_sked_fnc_dragStart}],
            ["ACE drag", {params ["_o"]; [player, _o] call ace_dragging_fnc_canDrag}, {params ["_o"]; [player, _o] call ace_dragging_fnc_startDrag}],
            ["CPR", {params ["_o"]; [player, _o, "body", "CPR"] call ace_medical_treatment_fnc_canTreat}, {params ["_o"]; [_o, "body", "CPR"] call MIS_treat}]
        ]]
    ];
    [_c] call _letGo;
    sleep 1.5;
};
