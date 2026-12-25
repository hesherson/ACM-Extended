// ======== C: the Talon litter: bag, unfold, pole, fold, load, drag from both ends, carry by two, three, four ========
LFT_C0 = 0 call LFT_pat; LFT_C1 = 1 call LFT_pat; LFT_Cctl = 2 call LFT_pat;
LFT_C_near = {params ["_cls", ["_r", 6]]; ((nearestObjects [player, [_cls], _r]) select {typeOf _x == _cls}) param [0, objNull]};
LFT_C_items = {{_x == "ACME_TestZone_Talon"} count items player};
["carry bag", {
    [LFT_station vectorAdd [-8, 6, 0], 0] call LFT_put; sleep 0.5;
    ["no Talon in the kit", player, [], ["acme_talon_placeFolded", "acme_talon_bagPack", "acme_talon_bagUnpack"], true] call LFT_must;
    player addItemToBackpack "ACME_TestZone_Talon"; sleep 0.3;
    ["a Talon in the kit", player, ["acme_talon_placeFolded", "acme_talon_bagPack"], ["acme_talon_bagUnpack"], true] call LFT_must;
    [player, "acme_talon_bagPack", true] call LFT_act; [8] call LFT_bar; sleep 0.8;
    ["Talon into the bag on the back", secondaryWeapon player in ["ACME_TalonCarryBag", "ACME_TalonCarryBag_Pack"] && {(call LFT_C_items) == 0}, format ["slot '%1', items %2", secondaryWeapon player, call LFT_C_items]] call LFT_ok;
    ["Talon bag on the back", player, ["acme_talon_bagUnpack", "acme_talon_placeFolded"], ["acme_talon_bagPack"], true] call LFT_must;
    [player, "acme_talon_bagUnpack", true] call LFT_act; [8] call LFT_bar; sleep 0.8;
    ["Talon out of the bag", secondaryWeapon player == "" && {(call LFT_C_items) == 1}, format ["slot '%1', items %2", secondaryWeapon player, call LFT_C_items]] call LFT_ok;
    [player, "acme_talon_placeFolded", true] call LFT_act; [8] call LFT_bar; sleep 1.5;
    LFT_Co = ["ACME_Talon_Folded"] call LFT_C_near;
    ["place it folded", !isNull LFT_Co && {(call LFT_C_items) == 0}, LFT_Co call LFT_name] call LFT_ok;
    ["folded Talon", LFT_Co, ["acme_talon_pack", "acme_talon_bagPack", "acme_talon_unfold", "acme_drag"], ["acme_sked_rollUp", "acme_sked_strapNearest"]] call LFT_must;
    [LFT_Co, "acme_talon_bagPack"] call LFT_act; [8] call LFT_bar; sleep 1.5;
    ["pack it from the ground into the bag", isNull LFT_Co && {secondaryWeapon player != ""}, secondaryWeapon player] call LFT_ok;
    [player, "acme_talon_bagUnpack", true] call LFT_act; [8] call LFT_bar; sleep 0.8;
    [player, "acme_talon_placeFolded", true] call LFT_act; [8] call LFT_bar; sleep 1.5;
    LFT_Co = ["ACME_Talon_Folded"] call LFT_C_near;
}, 55] call LFT_step;
["unfold, pole, fold", {
    [LFT_Co, "acme_talon_unfold"] call LFT_act; sleep 1.5;
    // wrong orders while it unfolds
    private _near = (nearestObjects [player, ["ACME_SKED_Base"], 5]) select {_x getVariable ["acme_talon_busy", false]};
    ["it is busy while it unfolds", _near isNotEqualTo [], str (_near apply {typeOf _x})] call LFT_ok;
    {private _b = _x; {[player, _x, _b] call acme_sked_fnc_request} forEach ["pickUp", "foldTalon", "deployTalon", "bagTalon", "rollUp", "dragBegin", "talonHead", "poleAttach"]} forEach _near;
    [{!isNull (["ACME_Talon_Open"] call LFT_C_near) && {!((["ACME_Talon_Open"] call LFT_C_near) getVariable ["acme_talon_busy", false])}}, 20] call LFT_wait; sleep 1;
    LFT_Co = ["ACME_Talon_Open"] call LFT_C_near;
    ["unfolded once, nothing left over", !isNull LFT_Co && {count (nearestObjects [player, ["ACME_SKED_Base"], 6]) == 1} && {secondaryWeapon player == ""} && {(call LFT_C_items) == 0} && {[] call LFT_free}, str ((nearestObjects [player, ["ACME_SKED_Base"], 6]) apply {typeOf _x})] call LFT_ok;
    [LFT_Co, 0.9, 0] call LFT_at; sleep 0.4;
    ["empty Talon", LFT_Co, ["acme_talon_pole", "poleAttach", "acme_talon_head", "acme_talon_foot", "acme_sked_rollUp"], ["acme_sked_takeHandle", "acme_sked_side0", "acme_sked_side1", "acme_drag_strap", "acme_talon_carrier", "acme_talon_cartLift", "poleDetach", "acme_sked_unstrapObj"]] call LFT_must;
    [LFT_Co, "poleAttach"] call LFT_act;
    ["attach the pole", [{!isNull (LFT_Co getVariable ["acme_talon_pole", objNull])}, 5] call LFT_wait, ""] call LFT_ok; sleep 1;
    ["Talon with a pole", LFT_Co, ["poleDetach", "poleHeight"], ["poleAttach", "acme_sked_rollUp"]] call LFT_must;
    [player, "foldTalon", LFT_Co] call acme_sked_fnc_request; sleep 2;
    ["folding with the pole on is refused", !isNull LFT_Co && {typeOf LFT_Co == "ACME_Talon_Open"} && {!(LFT_Co getVariable ["acme_talon_busy", false])}, ""] call LFT_ok;
    [LFT_Co, objNull] call {params ["_o"]; ["empty with pole", _o, objNull] call LFT_snap};
    private _pole = LFT_Co getVariable ["acme_talon_pole", objNull];
    [LFT_Co, "poleDetach"] call LFT_act;
    ["detach the pole", [{isNull (LFT_Co getVariable ["acme_talon_pole", objNull]) && {isNull _pole}}, 6] call LFT_wait, format ["pole object gone %1", isNull _pole]] call LFT_ok;
    sleep 0.5;
    [LFT_Co, "acme_sked_rollUp"] call LFT_act;
    [{!isNull (["ACME_Talon_Folded"] call LFT_C_near) && {!((["ACME_Talon_Folded"] call LFT_C_near) getVariable ["acme_talon_busy", false])}}, 20] call LFT_wait; sleep 1;
    private _f = ["ACME_Talon_Folded"] call LFT_C_near;
    ["fold it again", !isNull _f && {count (nearestObjects [player, ["ACME_SKED_Base"], 6]) == 1}, str ((nearestObjects [player, ["ACME_SKED_Base"], 6]) apply {typeOf _x})] call LFT_ok;
    [_f, "acme_talon_pack"] call LFT_act; sleep 1.5;
    ["take the folded Talon", isNull _f && {(call LFT_C_items) == 1}, format ["items %1", call LFT_C_items]] call LFT_ok;
    player removeItem "ACME_TestZone_Talon";
}, 75] call LFT_step;
["load by the menu", {
    LFT_Co = ["ACME_Talon_Open", LFT_C0] call LFT_beside; sleep 1.5;
    [LFT_C0, 1.1] call LFT_by; sleep 0.5;
    [LFT_Co, str LFT_C0] call LFT_act; [18] call LFT_bar;
    [{!isNull ([LFT_C0] call LFT_litter)}, 5] call LFT_wait; sleep 2.5;
    LFT_Co = [LFT_C0] call LFT_litter;
    ["load casualty on the Talon", typeOf LFT_Co == "ACME_Talon_Occupied" && {(attachedTo LFT_C0) isEqualTo LFT_Co}, LFT_Co call LFT_name] call LFT_ok;
    [LFT_Co, 0.9, 0] call LFT_at; sleep 0.4;
    ["strapped Talon", LFT_Co, ["acme_talon_head", "acme_talon_foot", "acme_talon_pole", "acme_sked_transfer", "acme_blanket", "acme_sked_unstrapObj"],
        ["acme_sked_takeHandle", "acme_sked_side0", "acme_sked_side1", "acme_drag_strap", "acme_rigHorizontal", "acme_hoistSlings", "acme_sked_rollUp", "acme_talon_carrier", "acme_talon_cartLift", "acme_sked_unloadVehicle"]] call LFT_must;
    ["on the Talon", LFT_Co, LFT_C0] call LFT_look;
    {[player, _x, LFT_Co, LFT_C1, LFT_C1] call acme_sked_fnc_request} forEach ["foldTalon", "deployTalon", "bagTalon", "rollUp", "pickUp", "rigSlings", "hookSlings", "carryRear", "stageHpmk", "cartLift", "cartDock", "cartMount"];
    sleep 1.5;
    ["wrong orders on a loaded Talon change nothing", [LFT_C0, LFT_Co] call LFT_strapped && {typeOf LFT_Co == "ACME_Talon_Occupied"} && {!(LFT_Co getVariable ["acme_hoistRigged", false])} && {[] call LFT_free}, str ([LFT_Co, LFT_C0] call LFT_state select 1)] call LFT_ok;
}, 60] call LFT_step;
["drag from the head, carry by two", {
    [LFT_Co, "head", 0.6] call LFT_atNode; sleep 0.5;
    ["drag from the head", [LFT_Co, "acme_talon_head"] call LFT_act && {[{!isNil {player getVariable "acme_drag_state"}}, 8] call LFT_wait}, ""] call LFT_ok; sleep 1.5;
    [4] call LFT_walk; sleep 0.8;
    ["dragged by the head", LFT_Co, LFT_C0, 0.3, false] call LFT_look;
    if (!LFT_hasHelper) exitWith {["carry by two", "no helper"] call LFT_no; [player, "acme_drag_letGo", true] call LFT_act; sleep 2};
    private _h = LFT_in_helper select 0;
    // (what the two and the litter do four times a second: told only when the carry fails, as after block B on 25 December)
    LFT_Cpair = []; private _pair = [_h] spawn {
        params ["_h"]; private _t = diag_tickTime;
        waitUntil {
            private _on = attachedTo LFT_Co;
            LFT_Cpair pushBack format ["+%1 s: litter %2 m, tilt %3, on '%4', levels %5/%6, span %7 | front %8 weapon '%9' eyes %10 | rear %11 taken %12 on '%13' (the same %14) %15 m apart, eyes %16 lying %17",
                (diag_tickTime - _t) toFixed 2, ((getPosATLVisual LFT_Co) select 2) toFixed 2, ((vectorDirVisual LFT_Co) select 2) toFixed 2, typeOf _on,
                LFT_Co getVariable ["acme_drag_liftLevel", "-"], LFT_Co getVariable ["acme_carry_liftLevel", "-"], LFT_Co getVariable ["acme_carry_span", "-"],
                animationState player, currentWeapon player, (((eyePos player) select 2) - ((getPosASL player) select 2)) toFixed 2,
                animationState _h, (LFT_Co getVariable ["acme_carry_rear", objNull]) isEqualTo _h, typeOf attachedTo _h, !isNull _on && {(attachedTo _h) isEqualTo _on},
                (_h distance2D player) toFixed 2, (((eyePos _h) select 2) - ((getPosASL _h) select 2)) toFixed 2, _h getVariable ["ACM_core_Lying_State", "-"]];
            sleep 0.25; diag_tickTime - _t > 25
        };
    };
    private _r = ["helper", {
        params ["_o"];
        // control: from beside the litter he cannot join, only at its free end
        [_o, 0.8, 0] call LFT_at; sleep 0.4;
        private _not = [player, "acme_carry_take", true] call LFT_has;
        [_o] call LFT_rearSpot; sleep 0.6;
        // (lying prone, as one does who was knocked out a moment ago: he has to get up with it. B451: the litter hung aslant)
        player playActionNow "PlayerProne"; [{stance player == "PRONE"}, 4] call LFT_wait; private _lay = stance player;
        private _did = [player, "acme_carry_take", true] call LFT_act;
        [_not, _did, [{(_o getVariable ["acme_carry_rear", objNull]) isEqualTo player}, 4] call LFT_wait, _lay, [{stance player == "STAND"}, 4] call LFT_wait]
    }, [LFT_Co], 16] call LFT_on;
    ["the second carrier lay prone and gets up with it", (_r param [3, ""]) == "PRONE" && {(_r param [4, false]) isEqualTo true}, format ["lay %1, up %2", _r param [3, ""], _r param [4, ""]]] call LFT_ok;
    ["join the carry at the free end", (_r param [1, false]) isEqualTo true && {(_r param [2, false]) isEqualTo true}, format ["offered beside the litter %1, chosen %2, holds it %3", _r param [0, ""], _r param [1, ""], _r param [2, ""]]] call LFT_ok;
    sleep 1.5;
    private _z = (getPosATL LFT_Co) select 2;
    private _m = [5] call LFT_walk; [50] call LFT_turn; sleep 1;
    ["two carry it off the ground", _z > 0.2 && {(LFT_Co getVariable ["acme_carry_rear", objNull]) isEqualTo _h} && {(_h distance LFT_Co) < 2.6}, format ["height %1, walked %2 m, partner %3 m from the litter", _z toFixed 2, _m toFixed 1, (_h distance LFT_Co) toFixed 2]] call LFT_ok;
    if (_z < 0.5 || {(_h distance LFT_Co) >= 2.6}) then {{["the pair", _x] call LFT_info} forEach LFT_Cpair};
    terminate _pair;
    ["carried by two", LFT_Co, LFT_C0, 0.3] call LFT_look;
    private _third = ["server", {
        params ["_o"];
        private _u = [(getPosATL _o) vectorAdd [0, -1.5, -((getPosATL _o) select 2)]] call LFT_S_ai;
        {[_u, _x, _o] call LFT_S_ask} forEach ["carryRear", "dragBegin", "talonHead", "talonFoot", "takeHandle", "unstrap", "poleAttach"];
        private _r = isNull (_u getVariable ["acme_carry_litter", objNull]) && {isNull (_u getVariable ["acme_drag_target", objNull])} && {isNull (_u getVariable ["acme_sked_bearing", objNull])} && {!isNull (_o getVariable ["acme_sked_patient", objNull])};
        deleteVehicle _u; _r
    }, [LFT_Co]] call LFT_on;
    ["control: a third rescuer finds no free handle", _third isEqualTo true, str _third] call LFT_ok;
    if (!isNull (LFT_Co getVariable ["acme_talon_pole", objNull])) then {["a rescuer who does not carry could put a pole on a litter in motion", "seen"] call LFT_info};
    // the partner's right click sets it down for both, as the front one's does
    LFT_Cway = []; LFT_Cglide = []; private _way = [LFT_Co] spawn {
        params ["_o"]; private _t = diag_tickTime; private _last = "";
        waitUntil {
            private _h = attachedTo _o;
            private _s = format ["%1 m, on '%2'%3, glide %4, front %5, partner %6, free %7", ((getPosATLVisual _o) select 2) toFixed 1, typeOf _h, if (isNull _h) then {""} else {format [" %1 m off", ((getPosWorldVisual _o) distance (getPosWorldVisual _h)) toFixed 1]},
                (_o getVariable ["acme_glideUntil", -1]) > serverTime, !isNull (_o getVariable ["acme_drag_by", objNull]), !isNull (_o getVariable ["acme_carry_rear", objNull]), [] call LFT_free];
            if (count LFT_Cglide == 0 && {(_o getVariable ["acme_glideUntil", -1]) > serverTime}) then {LFT_Cglide pushBack diag_tickTime};
            if (count LFT_Cglide == 1 && {isNull _h}) then {LFT_Cglide pushBack diag_tickTime};
            if (_s != _last) then {_last = _s; LFT_Cway pushBack format ["+%1 s: %2", (diag_tickTime - _t) toFixed 2, _s]};
            sleep 0.03; diag_tickTime - _t > 5
        };
        {["set down", _x] call LFT_info} forEach LFT_Cway;
    };
    ["helper", {call LFT_rmb}] call LFT_on;
    ["the partner's right click sets it down for both", [{isNull (LFT_Co getVariable ["acme_carry_rear", objNull]) && {isNull (LFT_Co getVariable ["acme_drag_by", objNull])}}, 5] call LFT_wait
        && {sleep 2; [] call LFT_free} && {["helper", {sleep 0.5; [] call LFT_free}] call LFT_on isEqualTo true} && {((getPosATL LFT_Co) select 2) < 0.25}, format ["height %1", ((getPosATL LFT_Co) select 2) toFixed 2]] call LFT_ok;
    waitUntil {sleep 0.1; scriptDone _way};
    // (0.35 s down and a quarter of a second there: let go sooner, it was still in the air, and could stay there)
    private _rode = if (count LFT_Cglide == 2) then {(LFT_Cglide select 1) - (LFT_Cglide select 0)} else {-1};
    ["it stays on its carrier until it is down", _rode > 0.5, format ["%1 s", _rode toFixed 2]] call LFT_ok;
    // and dragged again by one
    [LFT_Co, "head", 0.6] call LFT_atNode; sleep 0.5;
    player playActionNow "PlayerProne"; [{stance player == "PRONE"}, 4] call LFT_wait; private _lay = stance player;
    ["drag it again", [LFT_Co, "acme_talon_head"] call LFT_act && {[{!isNil {player getVariable "acme_drag_state"}}, 8] call LFT_wait}, ""] call LFT_ok; sleep 1.5;
    ["who takes the head end prone gets up with it", _lay == "PRONE" && {[{stance player == "STAND"}, 3] call LFT_wait}, format ["lay %1, now %2", _lay, stance player]] call LFT_ok;
    [2] call LFT_walk; sleep 0.8;
    ["one drags on", LFT_Co, LFT_C0, 0.3] call LFT_snap;
    // he joins again, from the entry on the rescuer in front this time; then the one in front lets go
    _r = ["helper", {
        params ["_o", "_lead"];
        [_o] call LFT_rearSpot; sleep 0.6;
        [_lead, "acme_carry_freeEnd"] call LFT_act; [{(_o getVariable ["acme_carry_rear", objNull]) isEqualTo player}, 4] call LFT_wait
    }, [LFT_Co, player], 10] call LFT_on;
    ["join from the entry on the rescuer in front", _r isEqualTo true, str _r] call LFT_ok; sleep 1.5;
    // who lies down lets go (B451: his end, or the whole litter, hung over him): the partner first, the other drags on
    _r = ["helper", {player playActionNow "PlayerProne"; [{isNull (player getVariable ["acme_carry_litter", objNull])}, 5] call LFT_wait && {sleep 1.5; stance player == "PRONE"} && {[] call LFT_free}}, [], 9] call LFT_on;
    ["the partner lies down: he lets go and stays down, the other drags on", _r isEqualTo true && {isNull (LFT_Co getVariable ["acme_carry_rear", objNull])} && {(LFT_Co getVariable ["acme_drag_by", objNull]) isEqualTo player}, str _r] call LFT_ok;
    ["partner lies down", LFT_Co, LFT_C0, 0.3] call LFT_snap;
    _r = ["helper", {
        params ["_o"]; player playActionNow "PlayerStand"; [{stance player == "STAND"}, 4] call LFT_wait;
        [_o] call LFT_rearSpot; sleep 0.5; [player, "carryRear", _o] call acme_sked_fnc_request; [{(_o getVariable ["acme_carry_rear", objNull]) isEqualTo player}, 4] call LFT_wait
    }, [LFT_Co], 12] call LFT_on; sleep 1.5;
    player playActionNow "PlayerProne";
    ["the one in front lies down: it is set down for both", _r isEqualTo true && {[{isNull (LFT_Co getVariable ["acme_drag_by", objNull]) && {isNull (LFT_Co getVariable ["acme_carry_rear", objNull])}}, 5] call LFT_wait}
        && {sleep 2; [] call LFT_free} && {stance player == "PRONE"} && {((getPosATL LFT_Co) select 2) < 0.35}, format ["height %1, stance %2", ((getPosATL LFT_Co) select 2) toFixed 2, stance player]] call LFT_ok;
    ["the one in front lies down", LFT_Co, LFT_C0] call LFT_snap;
    player playActionNow "PlayerStand"; [{stance player == "STAND"}, 4] call LFT_wait;
    // and once more by two; the one in front lets go
    [LFT_Co, "head", 0.6] call LFT_atNode; sleep 0.5;
    [LFT_Co, "acme_talon_head"] call LFT_act; [{!isNil {player getVariable "acme_drag_state"}}, 8] call LFT_wait; sleep 1.5;
    ["helper", {params ["_o"]; [_o] call LFT_rearSpot; sleep 0.5; [player, "carryRear", _o] call acme_sked_fnc_request; [{(_o getVariable ["acme_carry_rear", objNull]) isEqualTo player}, 4] call LFT_wait}, [LFT_Co], 8] call LFT_on; sleep 1.5;
    call LFT_rmb;
    ["the one in front lets go: both are free and it lies down", [{isNull (LFT_Co getVariable ["acme_drag_by", objNull]) && {isNull (LFT_Co getVariable ["acme_carry_rear", objNull])}}, 5] call LFT_wait && {sleep 2; [] call LFT_free}
        && {["helper", {[] call LFT_free}] call LFT_on isEqualTo true} && {((getPosATL LFT_Co) select 2) < 0.35} && {isNull attachedTo LFT_Co}, format ["height %1, on '%2'", ((getPosATL LFT_Co) select 2) toFixed 2, typeOf attachedTo LFT_Co]] call LFT_ok;
    ["let down", LFT_Co, LFT_C0] call LFT_snap;
}, 140] call LFT_step;
["from the feet, partner in trouble", {
    [LFT_Co, "foot", 0.6] call LFT_atNode; sleep 0.5;
    ["drag from the feet", [LFT_Co, "acme_talon_foot"] call LFT_act && {[{!isNil {player getVariable "acme_drag_state"}}, 8] call LFT_wait} && {LFT_Co getVariable ["acme_carry_footFirst", false]}, format ["feet first %1", LFT_Co getVariable ["acme_carry_footFirst", false]]] call LFT_ok; sleep 1.5;
    if (!LFT_hasHelper) exitWith {["partner in trouble", "no helper"] call LFT_no; call LFT_rmb; sleep 2};
    ["helper", {params ["_o"]; [_o] call LFT_rearSpot; sleep 0.5; [player, "carryRear", _o] call acme_sked_fnc_request; sleep 1.5; [player, true, 3, true] call ace_medical_fnc_setUnconscious; true}, [LFT_Co], 8] call LFT_on;
    ["the partner is knocked out: his end is let go, the other still holds", [{isNull (LFT_Co getVariable ["acme_carry_rear", objNull])}, 5] call LFT_wait && {(LFT_Co getVariable ["acme_drag_by", objNull]) isEqualTo player}, ""] call LFT_ok;
    ["partner knocked out", LFT_Co, LFT_C0, 0.3] call LFT_snap;
    ["helper", {[] call LFT_wake}] call LFT_on;
    call LFT_rmb; sleep 2.5;
    // the one in front gets into a vehicle while he drags
    private _car = ["C_Offroad_01_F", (getPosATL player) vectorAdd [0, 7, 0], 90] call LFT_mk; sleep 1;
    [LFT_Co, "head", 0.6] call LFT_atNode; sleep 0.4;
    [LFT_Co, "acme_talon_head"] call LFT_act; [{!isNil {player getVariable "acme_drag_state"}}, 8] call LFT_wait; sleep 1.5;
    player moveInDriver _car;
    ["getting into a vehicle lets go of the litter", [{[] call LFT_free && {isNull (LFT_Co getVariable ["acme_drag_by", objNull])}}, 6] call LFT_wait && {sleep 2; isNull attachedTo LFT_Co} && {[LFT_C0, LFT_Co] call LFT_strapped}, format ["on '%1'", typeOf attachedTo LFT_Co]] call LFT_ok;
    moveOut player; sleep 1; [_car] call LFT_del;
    ["after the vehicle", LFT_Co, LFT_C0] call LFT_snap;
}, 60] call LFT_step;
["ACE carry", {
    // the empty Talon can be carried by one with ACE's own Carry
    private _o = ["ACME_Talon_Open", LFT_C1, [3, 2.5]] call LFT_beside; sleep 1.5;
    [_o, 0.8, 0] call LFT_at; sleep 0.4;
    private _can = [player, _o] call ace_dragging_fnc_canCarry;
    if (!_can) exitWith {["ACE Carry of an empty Talon", format ["ACE says no (config says %1)", getNumber (configOf _o >> "ace_dragging_canCarry")]] call LFT_no; [_o] call LFT_del};
    [player, _o] call ace_dragging_fnc_startCarry;
    private _up = [{player getVariable ["ace_dragging_isCarrying", false]}, 12] call LFT_wait; sleep 1.5;
    ["ACE Carry of an empty Talon", _up, ""] call LFT_ok;
    ["ACE Carry", _o, objNull, 0.4] call LFT_snap;
    ["loading onto a Talon someone carries is not offered", !([_o, "acme_sked_strapNearest"] call LFT_has), ""] call LFT_ok;
    [player, _o] call ace_dragging_fnc_dropObject_carry; sleep 2.5;
    ["put down from ACE Carry", isNull attachedTo _o && {((getPosATL _o) select 2) < 0.4} && {[] call LFT_free}, format ["height %1", ((getPosATL _o) select 2) toFixed 2]] call LFT_ok;
    ["put down", _o, objNull] call LFT_snap;
    [_o] call LFT_del;
}, 40] call LFT_step;
["four handles", {
    // No menu offers this carry on a Talon, but the server still answers these requests. Five AI rescuers on the server.
    ["Talon handles are in no menu", !([LFT_Co, "acme_sked_takeHandle"] call LFT_has), "the server still takes 'takeHandle' and 'lift' for it"] call LFT_ok;
    LFT_C4 = nil;
    ["server", {
        _this spawn {
            params ["_o", "_p"];
            private _out = []; private _us = [];
            private _names = getArray (configOf _o >> "acmeLitterHandles");
            for "_i" from 0 to 4 do {
                private _w = _o modelToWorld (_o selectionPosition [_names select (_i min 3), "Memory"]);
                _us pushBack ([[(_w select 0) + ([0, 0.7] select (_i == 4)), _w select 1, 0], getDir _o] call LFT_S_ai);
            };
            sleep 1;
            private _n = {({!isNull _x} count (_o getVariable ["acme_sked_bearers", []]))};
            {[_x, "takeHandle", _o] call LFT_S_ask} forEach (_us select [0, 2]); sleep 0.5;
            [_us select 0, "lift", _o] call LFT_S_ask; sleep 1.5;
            _out pushBack ["two handles do not lift a Talon", !(_o getVariable ["acme_sked_lifted", false]) && {(call _n) == 2}, format ["handles held %1", call _n]];
            [_us select 2, "takeHandle", _o] call LFT_S_ask; sleep 0.5;
            [_us select 0, "lift", _o] call LFT_S_ask; sleep 2;
            _out pushBack ["three handles lift it", _o getVariable ["acme_sked_lifted", false], format ["handles held %1, height %2", call _n, ((getPosATL _o) select 2) toFixed 2]];
            [_us select 0, "setDown", _o] call LFT_S_ask; sleep 2;
            _out pushBack ["set down by the lead", !(_o getVariable ["acme_sked_lifted", false]), format ["handles held %1", call _n]];
            {[_x, "takeHandle", _o] call LFT_S_ask} forEach _us; sleep 0.5;
            _out pushBack ["the fifth rescuer gets no handle", (call _n) == 4 && {isNull ((_us select 4) getVariable ["acme_sked_bearing", objNull])}, format ["handles held %1", call _n]];
            [_us select 0, "lift", _o] call LFT_S_ask; sleep 2;
            _out pushBack ["four handles lift it", _o getVariable ["acme_sked_lifted", false] && {(attachedTo _p) isEqualTo _o}, format ["height %1", ((getPosATL _o) select 2) toFixed 2]];
            LFT_C4up = true; publicVariable "LFT_C4up"; sleep 5;
            private _d = _us select 3; _d allowDamage true; _d setDamage 1; sleep 3.5;
            _out pushBack ["one of four dies: three carry on", _o getVariable ["acme_sked_lifted", false] && {(call _n) == 3}, format ["lifted %1, handles held %2", _o getVariable ["acme_sked_lifted", false], call _n]];
            [_us select 2, true, 60, true] call ace_medical_fnc_setUnconscious; sleep 3.5;
            _out pushBack ["one of three is knocked out: it is set down", !(_o getVariable ["acme_sked_lifted", false]) && {((getPosATL _o) select 2) < 0.35} && {(attachedTo _p) isEqualTo _o}, format ["height %1, handles held %2", ((getPosATL _o) select 2) toFixed 2, call _n]];
            {[_x, "letGo", _o] call LFT_S_ask; deleteVehicle _x} forEach _us; sleep 2;
            _out pushBack ["all handles free after the rescuers are gone", (call _n) == 0 && {isNull attachedTo _o}, format ["handles held %1", call _n]];
            LFT_C4 = _out; publicVariable "LFT_C4";
        }; true
    }, [LFT_Co, LFT_C0]] call LFT_on;
    if ([{!isNil "LFT_C4up"}, 20] call LFT_wait) then {sleep 0.8; ["held by four", LFT_Co, LFT_C0, 0.25] call LFT_look};
    if ([{!isNil "LFT_C4"}, 30] call LFT_wait) then {{_x call LFT_ok} forEach LFT_C4} else {["four handles on the server", false, "no result"] call LFT_ok};
    ["set down by four", LFT_Co, LFT_C0] call LFT_snap;
}, 70] call LFT_step;
["pole and unstrap", {
    [LFT_Co, 0.9, 0] call LFT_at; sleep 0.4;
    if (isNull (LFT_Co getVariable ["acme_talon_pole", objNull])) then {[LFT_Co, "poleAttach"] call LFT_act; [{!isNull (LFT_Co getVariable ["acme_talon_pole", objNull])}, 5] call LFT_wait};
    sleep 1;
    private _pole = LFT_Co getVariable ["acme_talon_pole", objNull];
    // (from his hands: he drags it by the head and unstraps, which lets go of it first and lowers it while the bar runs)
    [LFT_Co, "head", 0.6] call LFT_atNode; sleep 0.5;
    [LFT_Co, "acme_talon_head"] call LFT_act; private _drags = [{!isNil {player getVariable "acme_drag_state"}}, 8] call LFT_wait; sleep 1.5;
    [LFT_Co, "acme_sked_unstrapObj"] call LFT_act; [18] call LFT_bar;
    private _off = [{isNull ([LFT_C0] call LFT_litter)}, 5] call LFT_wait;
    ["unstrap from a Talon in his hands: one choice is enough", _drags && _off && {[] call LFT_free}, format ["dragged %1, unstrapped %2, hands free %3", _drags, _off, [] call LFT_free]] call LFT_ok;
    if (!_off) then {[LFT_Co, 0.9, 0] call LFT_at; sleep 0.4; [LFT_Co, "acme_sked_unstrapObj"] call LFT_act; [18] call LFT_bar; [{isNull ([LFT_C0] call LFT_litter)}, 5] call LFT_wait};
    sleep 2.5;
    private _o = (nearestObjects [LFT_C0, ["ACME_Talon_Open"], 5]) param [0, objNull];
    ["unstrap from a Talon with a pole: pole stays on the empty Talon", isNull ([LFT_C0] call LFT_litter) && {isNull attachedTo LFT_C0} && {!isNull _o} && {!isNull _pole} && {(_o getVariable ["acme_talon_pole", objNull]) isEqualTo _pole},
        format ["%1, pole %2, its pole now %3", _o call LFT_name, _pole call LFT_name, (_o getVariable ["acme_talon_pole", objNull]) call LFT_name]] call LFT_ok;
    ["unstrapped from the Talon", _o, LFT_C0] call LFT_look;
    ["control: the casualty nobody touched is on no litter", isNull ([LFT_Cctl] call LFT_litter) && {isNull attachedTo LFT_Cctl}, ""] call LFT_ok;
}, 75] call LFT_step;
