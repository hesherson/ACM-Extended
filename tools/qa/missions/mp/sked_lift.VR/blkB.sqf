// ======== B: two rescuers and one SKED: tow, side lift, handles; who lets go, who is refused ========
LFT_B0 = 0 call LFT_pat; LFT_B1 = 1 call LFT_pat;
// the helper chooses an entry in his own menu, from a place at the litter
LFT_B_helper = {
    params ["_o", "_node", "_id"];
    ["helper", {
        params ["_o", "_node", "_id"];
        if (_node != "") then {if (_node == "tow") then {[_o] call LFT_atTow} else {[_o, _node, 0.5] call LFT_atNode}; sleep 0.5};
        [_o, _id] call LFT_act
    }, [_o, _node, _id], 8] call LFT_on
};
LFT_B_rmbHelper = {["helper", {call LFT_rmb}, [], 6] call LFT_on};
// The first right click sets it down and both stay at their handles, so that they can lift it again (seen in the game,
// sked.VR A6b). The next right click of each lets go.
LFT_B_down = {
    params ["_id", "_o", "_p"];
    [{!(_o getVariable ["acme_sked_lifted", false]) && {isNull attachedTo _o}}, 5] call LFT_wait; sleep 1.5;
    [_id, !(_o getVariable ["acme_sked_lifted", false]) && {isNull attachedTo _o} && {((getPosATL _o) select 2) < 0.35}
        && {(attachedTo _p) isEqualTo _o}, format ["lifted %1, on '%2', height %3, bearers %4, casualty on '%5'", _o getVariable ["acme_sked_lifted", false], typeOf attachedTo _o,
        ((getPosATL _o) select 2) toFixed 2, (_o getVariable ["acme_sked_bearers", []]) apply {!isNull _x}, typeOf attachedTo _p]] call LFT_ok;
    if (!([] call LFT_free)) then {call LFT_rmb};
    if (LFT_hasHelper) then {["helper", {if (!([] call LFT_free)) then {call LFT_rmb}; true}] call LFT_on};
    private _off = [{[] call LFT_free && {((_o getVariable ["acme_sked_bearers", []]) findIf {!isNull _x}) < 0}}, 4] call LFT_wait;
    [_id + ", the next right click lets go", _off, format ["my hands free %1, bearers %2", [] call LFT_free, (_o getVariable ["acme_sked_bearers", []]) apply {!isNull _x}]] call LFT_ok;
};
["two casualties strapped", {
    private _o0 = ["ACME_SKED_Open", LFT_B0] call LFT_beside; private _o1 = ["ACME_SKED_Open", LFT_B1] call LFT_beside; sleep 1.5;
    LFT_Bo = [LFT_B0, _o0] call LFT_quick; LFT_Bo1 = [LFT_B1, _o1] call LFT_quick;
    ["both are strapped", typeOf LFT_Bo == "ACME_SKED_Wrapped" && {typeOf LFT_Bo1 == "ACME_SKED_Wrapped"}, "loaded with the request a finished bar sends"] call LFT_ok;
    sleep 2;
    ["at rest", LFT_Bo, LFT_B0] call LFT_look;
}, 40] call LFT_step;
["tow", {
    [LFT_Bo] call LFT_atTow; sleep 0.6;
    ["take the tow handle", [LFT_Bo, "acme_sked_towHandle"] call LFT_act && {[{!isNil {player getVariable "acme_drag_state"}}, 8] call LFT_wait}, format ["dragged by %1", (LFT_Bo getVariable ["acme_drag_by", objNull]) call LFT_name]] call LFT_ok;
    sleep 1.5;
    ["tow in hand, own menu", player, ["acme_drag_letGo"], ["acme_cart_park", "acme_sked_carry", "acme_carry_take"], true] call LFT_must;
    ["tow in hand, SKED", LFT_Bo, ["acme_sked_unstrapObj"], ["acme_sked_side0", "acme_sked_side1", "acme_drag_strap", "acme_sked_towHandle", "acme_rigHorizontal", "acme_sked_unloadVehicle"]] call LFT_must;
    private _m = [8] call LFT_walk; [70] call LFT_turn; [3] call LFT_walk; sleep 0.8;
    ["it follows", (player distance LFT_Bo) < 4.5 && {_m > 6}, format ["walked %1 m, SKED %2 m away", _m toFixed 1, (player distance LFT_Bo) toFixed 1]] call LFT_ok;
    ["towed", LFT_Bo, LFT_B0, 0.3] call LFT_look;
    if (LFT_hasHelper) then {
        private _r = ["helper", {
            params ["_o"];
            [_o, "side1", 0.5] call LFT_atNode; sleep 0.4;
            private _ids = [_o] call LFT_ids;
            {[player, _x, _o] call acme_sked_fnc_request} forEach ["dragBegin", "takeSideL", "takeSideR", "takeHandle", "unstrap", "rigSlings", "carryRear", "frontLift"];
            sleep 1.5; [_ids, [] call LFT_free]
        }, [LFT_Bo], 10] call LFT_on;
        private _ids = _r param [0, []];
        ["a second rescuer cannot take a towed SKED", (_r param [1, false]) isEqualTo true && {(LFT_Bo getVariable ["acme_drag_by", objNull]) isEqualTo player} && {([LFT_B0] call LFT_litter) isEqualTo LFT_Bo}
            && {(["acme_sked_side0", "acme_sked_side1", "acme_sked_takeHandle", "acme_drag_strap", "acme_sked_unstrapObj", "acme_rigHorizontal"] arrayIntersect _ids) isEqualTo []}, format ["his menu %1", _ids]] call LFT_ok;
    } else {["a second rescuer cannot take a towed SKED", "no helper"] call LFT_no};
    ["let go of the tow handle", [player, "acme_drag_letGo", true] call LFT_act && {[{[] call LFT_free}, 5] call LFT_wait}, ""] call LFT_ok;
    sleep 2.5;
    ["after the tow", LFT_Bo, LFT_B0] call LFT_snap; ["after the tow", [LFT_Bo, LFT_B0]] call LFT_calm;
}, 75] call LFT_step;
["one side only", {
    [LFT_Bo, "side0", 0.5] call LFT_atNode; sleep 0.5;
    [LFT_Bo, "acme_sked_side0"] call LFT_act; sleep 2.5;
    ["one rescuer waits, the SKED stays down", (player getVariable ["acme_sked_bearing", objNull]) isEqualTo LFT_Bo && {!(LFT_Bo getVariable ["acme_sked_lifted", false])}, ""] call LFT_ok;
    ["waiting for a partner", player, ["acme_sked_carry", "acme_sked_cancelWait"], ["acme_sked_lift", "acme_drag_letGo"], true] call LFT_must;
    ["waiting for a partner, SKED", LFT_Bo, [], ["acme_sked_unstrapObj", "acme_sked_transfer", "acme_rigHorizontal", "acme_sked_side0", "acme_sked_side1", "acme_drag_strap", "acme_sked_takeHandle"]] call LFT_must;
    [player, "acme_sked_cancelWait", true] call LFT_act; sleep 1.5;
    ["cancel the wait", [] call LFT_free && {((LFT_Bo getVariable ["acme_sked_bearers", []]) findIf {!isNull _x}) < 0}, ""] call LFT_ok;
}, 30] call LFT_step;
["side lift by two", {
    if (!LFT_hasHelper) exitWith {["side lift by two players", "no helper"] call LFT_no};
    [LFT_Bo, "side0", 0.5] call LFT_atNode; sleep 0.4;
    [LFT_Bo, "acme_sked_side0"] call LFT_act; sleep 1;
    // (he waits for the other one prone, and gets up as it is lifted: B451)
    player playActionNow "PlayerProne"; [{stance player == "PRONE"}, 4] call LFT_wait; private _lay = stance player;
    [LFT_Bo, "side1", "acme_sked_side1"] call LFT_B_helper;
    private _up = [{LFT_Bo getVariable ["acme_sked_lifted", false]}, 5] call LFT_wait; sleep 2.2;
    ["who waited at the side prone gets up as it is lifted", _lay == "PRONE" && {[{stance player == "STAND"}, 3] call LFT_wait}, format ["lay %1, now %2", _lay, stance player]] call LFT_ok;
    ["two players lift it", _up && {((getPosATL LFT_Bo) select 2) > 0.3}, format ["height %1", ((getPosATL LFT_Bo) select 2) toFixed 2]] call LFT_ok;
    ["carried by two, SKED", LFT_Bo, [], ["acme_sked_unstrapObj", "acme_sked_transfer", "acme_rigHorizontal", "acme_sked_side0", "acme_sked_side1", "acme_drag_strap", "acme_sked_takeHandle", "acme_sked_towHandle"]] call LFT_must;
    // control: a third pair of hands is refused
    private _third = ["server", {
        params ["_o"];
        private _u = [(getPosATL _o) vectorAdd [0, -2, -((getPosATL _o) select 2)]] call LFT_S_ai;
        {[_u, _x, _o] call LFT_S_ask} forEach ["takeHandle", "takeSideL", "takeSideR", "lift", "dragBegin", "unstrap", "rigSlings"];
        private _r = isNull (_u getVariable ["acme_sked_bearing", objNull]) && {({!isNull _x} count (_o getVariable ["acme_sked_bearers", []])) == 2} && {isNull (_u getVariable ["acme_drag_target", objNull])};
        deleteVehicle _u; _r
    }, [LFT_Bo]] call LFT_on;
    ["control: a third rescuer is refused on a SKED", _third isEqualTo true, str _third] call LFT_ok;
    ["carried by two", LFT_Bo, LFT_B0, 0.25] call LFT_look;
    private _m = [5] call LFT_walk; [60] call LFT_turn; sleep 1.2;
    private _gap = (LFT_in_helper select 0) distance LFT_Bo;
    ["carried on, the partner keeps up", LFT_Bo getVariable ["acme_sked_lifted", false] && {_gap < 2.5} && {_m > 3}, format ["walked %1 m, partner %2 m from the SKED", _m toFixed 1, _gap toFixed 2]] call LFT_ok;
    ["carried on", LFT_Bo, LFT_B0, 0.3] call LFT_snap;
    call LFT_rmb;
    ["the lead's right click sets it down", LFT_Bo, LFT_B0] call LFT_B_down;
    ["set down", LFT_Bo, LFT_B0] call LFT_snap;
}, 70] call LFT_step;
["who lies down lets go", {
    if (!LFT_hasHelper) exitWith {["who lies down at the side lets go", "no helper"] call LFT_no};
    {
        [LFT_Bo, "side0", 0.5] call LFT_atNode; sleep 0.4;
        [LFT_Bo, "acme_sked_side0"] call LFT_act; sleep 1;
        [LFT_Bo, "side1", "acme_sked_side1"] call LFT_B_helper;
        private _up = [{LFT_Bo getVariable ["acme_sked_lifted", false]}, 5] call LFT_wait; sleep 2;
        private _down = {player playActionNow "PlayerProne"; [{isNull (player getVariable ["acme_sked_bearing", objNull])}, 5] call LFT_wait && {sleep 1.5; stance player == "PRONE"}};
        private _lies = if (_x == "lead") then {[] call _down} else {["helper", _down, [], 9] call LFT_on};
        [format ["the %1 lies down, lets go and stays down", _x], _up && {_lies isEqualTo true}, format ["lifted %1, down %2", _up, _lies]] call LFT_ok;
        [format ["the %1 lies down: it is set down", _x], LFT_Bo, LFT_B0] call LFT_B_down;
        [format ["the %1 lies down", _x], LFT_Bo, LFT_B0] call LFT_snap;
        {[_x, {player playActionNow "PlayerStand"; [{stance player == "STAND"}, 4] call LFT_wait}, [], 6] call LFT_on} forEach ["helper"];
        player playActionNow "PlayerStand"; [{stance player == "STAND"}, 4] call LFT_wait;
        // (whoever still has the other handle)
        call LFT_rmb; ["helper", {call LFT_rmb}] call LFT_on; sleep 1.5;
    } forEach ["lead", "second one"];
}, 80] call LFT_step;
["the partner ends it", {
    if (!LFT_hasHelper) exitWith {["the partner's right click sets it down", "no helper"] call LFT_no};
    // the other way round: the helper first, so he leads
    [LFT_Bo, "side1", "acme_sked_side1"] call LFT_B_helper; sleep 0.8;
    [LFT_Bo, "side0", 0.5] call LFT_atNode; sleep 0.4;
    // (only that it is offered: ACE changes its label to "Join lift" as it draws the menu, which is not run here)
    ["the free side is offered to the second one", ([LFT_Bo] call LFT_nodes) findIf {(_x select 0) == "acme_sked_side0"} >= 0, str (([LFT_Bo] call LFT_nodes) apply {_x select 2})] call LFT_ok;
    [LFT_Bo, "acme_sked_side0"] call LFT_act;
    ["lifted with the helper as lead", [{LFT_Bo getVariable ["acme_sked_lifted", false]}, 5] call LFT_wait && {(LFT_Bo getVariable ["acme_sked_lead", objNull]) isEqualTo (LFT_in_helper select 0)}, (LFT_Bo getVariable ["acme_sked_lead", objNull]) call LFT_name] call LFT_ok;
    sleep 2;
    ["lead is the other player", LFT_Bo, LFT_B0, 0.3] call LFT_snap;
    call LFT_rmb;
    ["the partner's right click sets it down", LFT_Bo, LFT_B0] call LFT_B_down;
    ["the helper is free too", ["helper", {[] call LFT_free}] call LFT_on isEqualTo true, ""] call LFT_ok;
    // the helper is knocked out while he leads
    [LFT_Bo, "side1", "acme_sked_side1"] call LFT_B_helper; sleep 0.8;
    [LFT_Bo, "side0", 0.5] call LFT_atNode; sleep 0.4; [LFT_Bo, "acme_sked_side0"] call LFT_act;
    [{LFT_Bo getVariable ["acme_sked_lifted", false]}, 5] call LFT_wait; sleep 1.5;
    ["helper", {[player, true, 3, true] call ace_medical_fnc_setUnconscious; true}] call LFT_on;
    ["a lead who is knocked out: it is set down", LFT_Bo, LFT_B0] call LFT_B_down;
    ["knocked out lead", LFT_Bo, LFT_B0] call LFT_snap;
    ["helper", {sleep 1; [] call LFT_wake}] call LFT_on;
}, 75] call LFT_step;
["handles", {
    if (!LFT_hasHelper) exitWith {["handles by two players", "no helper"] call LFT_no};
    [{["helper", {!(player getVariable ["ACE_isUnconscious", false])}] call LFT_on isEqualTo true}, 12] call LFT_wait; sleep 1.5;
    [LFT_Bo, "side0", 0.4] call LFT_atNode; sleep 0.4;
    [LFT_Bo, "acme_sked_takeHandle"] call LFT_act; sleep 1.2;
    ["one handle, own menu", player, ["acme_sked_carry"], ["acme_sked_lift", "acme_sked_cancelWait"], true] call LFT_must;
    ["with a handle taken no side can be lifted", !([LFT_Bo, "acme_sked_side0"] call LFT_has) && {!([LFT_Bo, "acme_sked_side1"] call LFT_has)}, ""] call LFT_ok;
    [player, "lift", LFT_Bo] call acme_sked_fnc_request; sleep 1.2;
    ["control: one handle alone does not lift", !(LFT_Bo getVariable ["acme_sked_lifted", false]), ""] call LFT_ok;
    [LFT_Bo, "side1", "acme_sked_takeHandle"] call LFT_B_helper; sleep 1.2;
    ["two handles, own menu", player, ["acme_sked_lift"], [], true] call LFT_must;
    [player, "acme_sked_lift", true] call LFT_act;
    ["two handles lift it", [{LFT_Bo getVariable ["acme_sked_lifted", false]}, 5] call LFT_wait, format ["bearers %1", (LFT_Bo getVariable ["acme_sked_bearers", []]) apply {!isNull _x}]] call LFT_ok;
    sleep 2;
    ["held by two handles", LFT_Bo, LFT_B0, 0.3, false] call LFT_look;
    [] call LFT_B_rmbHelper;
    ["the second handle's right click sets it down", LFT_Bo, LFT_B0] call LFT_B_down;
}, 60] call LFT_step;
["tow and unstrap", {
    [LFT_Bo1] call LFT_atTow; sleep 0.6;
    [LFT_Bo1, "acme_drag_strap"] call LFT_act; [{!isNil {player getVariable "acme_drag_state"}}, 8] call LFT_wait; sleep 1.5;
    [2] call LFT_walk;
    ["unstrap while towing", [LFT_Bo1, "acme_sked_unstrapObj"] call LFT_act, ""] call LFT_ok;
    [14] call LFT_bar; [{isNull ([LFT_B1] call LFT_litter)}, 5] call LFT_wait;
    // (2026-12-24: he moved 0.13 m aside about 3 s after the straps came off, three runs of three. What moves him?)
    [LFT_B1] spawn {
        params ["_p"]; private _t0 = diag_tickTime; private _last = ""; private _at = getPosWorld _p;
        while {diag_tickTime - _t0 < 6} do {
            private _by = (nearestObjects [_p, ["CAManBase"], 1.6]) - [_p];
            private _s = format ["%1 m from there %2, %3, on '%4', here %5, speed %6, beside him %7", ((getPosWorld _p) distance _at) toFixed 2,
                ((getPosWorld _p) vectorDiff _at) apply {_x toFixed 2}, animationState _p, typeOf attachedTo _p, local _p, (vectorMagnitude velocity _p) toFixed 1,
                _by apply {format ["%1 %2 m %3", name _x, (_x distance _p) toFixed 2, animationState _x]}];
            if (_s != _last) then {["B unstrapped", format ["+%1 s: %2", (diag_tickTime - _t0) toFixed 2, _s]] call LFT_info; _last = _s};
            sleep 0.05;
        };
    };
    sleep 2.5;
    private _o = (nearestObjects [LFT_B1, ["ACME_SKED_Open"], 5]) param [0, objNull];
    ["unstrapping lets go of the handle first", [] call LFT_free && {isNull ([LFT_B1] call LFT_litter)} && {!isNull _o} && {isNull (_o getVariable ["acme_drag_by", objNull])} && {isNull attachedTo LFT_B1}, format ["hands free %1, %2", [] call LFT_free, _o call LFT_name]] call LFT_ok;
    ["unstrapped from the tow", _o, LFT_B1] call LFT_look;
    LFT_Bo1 = _o;
}, 45] call LFT_step;
["empty SKED towed", {
    if (isNull LFT_Bo1 || {!LFT_hasHelper}) exitWith {["loading onto a SKED in motion is refused", "no empty SKED or no helper"] call LFT_no};
    ["helper", {params ["_o"]; [_o] call LFT_atTow; sleep 0.5; [_o, "acme_sked_towHandle"] call LFT_act; [{!isNil {player getVariable "acme_drag_state"}}, 6] call LFT_wait}, [LFT_Bo1], 10] call LFT_on;
    sleep 1;
    [LFT_B1, 1.1] call LFT_by; sleep 0.5;
    private _offer = [LFT_Bo1, "acme_sked_strapNearest"] call LFT_has;
    [player, "strapBegin", LFT_B1, LFT_Bo1] call acme_sked_fnc_request; [player, "strap", LFT_B1, LFT_Bo1] call acme_sked_fnc_request; [player, "rollUp", LFT_Bo1] call acme_sked_fnc_request;
    sleep 1.5;
    ["loading or rolling up a SKED someone tows is refused", !_offer && {!isNull LFT_Bo1} && {isNull ([LFT_B1] call LFT_litter)} && {isNull attachedTo LFT_B1}, format ["offered %1", _offer]] call LFT_ok;
    ["helper", {[player, "acme_drag_letGo", true] call LFT_act; [{[] call LFT_free}, 5] call LFT_wait}, [], 8] call LFT_on;
    sleep 2;
    ["after the helper let go", LFT_Bo1, LFT_B1] call LFT_snap;
}, 40] call LFT_step;
