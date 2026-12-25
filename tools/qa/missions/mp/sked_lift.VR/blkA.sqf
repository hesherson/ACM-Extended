// ======== A: the SKED with one medic: bag, lay out, load, break off, unstrap, roll up, HPMK, wrong orders ========
LFT_A0 = 0 call LFT_pat; LFT_A1 = 1 call LFT_pat; LFT_Actl = 2 call LFT_pat;
LFT_A_near = {(nearestObjects [player, _this, 6]) param [0, objNull]};
LFT_A_items = {{_x == "ACME_SKED_Item"} count (items player)};
["menu without a SKED", {
    [LFT_station vectorAdd [-8, 6, 0], 0] call LFT_put; sleep 0.5;
    ["no SKED in the kit", player, [], ["acme_sked_layOutItem", "acme_sked_bag_Sling", "acme_sked_bag_SetDown", "acme_sked_bag_Store", "acme_drag_letGo", "acme_cart_park", "acme_sked_carry"], true] call LFT_must;
    player addItemToBackpack "ACME_SKED_Item";
    ["a SKED in the kit", player, ["acme_sked_layOutItem", "acme_sked_bag_Sling"], ["acme_sked_bag_SetDown", "acme_sked_bag_Store"], true] call LFT_must;
}, 20] call LFT_step;
["bag over the shoulder and down", {
    [player, "acme_sked_bag_Sling", true] call LFT_act; [8] call LFT_bar; sleep 0.8;
    ["sling the SKED", secondaryWeapon player == "ACME_SKEDCarryBag" && {(call LFT_A_items) == 0}, format ["launcher slot '%1', items %2", secondaryWeapon player, call LFT_A_items]] call LFT_ok;
    [player, "acme_sked_bag_SetDown", true] call LFT_act;
    ["breaking off the set down", [1] call LFT_barStop && {secondaryWeapon player == "ACME_SKEDCarryBag"}, "bag still on the back"] call LFT_ok;
    [player, "acme_sked_bag_SetDown", true] call LFT_act; [8] call LFT_bar; sleep 1.5;
    private _k = ["ACME_SKED_Pack"] call LFT_A_near;
    ["set the bag down", secondaryWeapon player == "" && {!isNull _k}, format ["launcher slot '%1', on the ground %2", secondaryWeapon player, _k call LFT_name]] call LFT_ok;
    ["SKED bag on the ground", _k, ["acme_sked_pickUp", "acme_sked_bag_Ground", "acme_sked_layOutPack"], ["acme_sked_rollUp", "acme_sked_strapNearest"]] call LFT_must;
    [_k, objNull] call {params ["_k"]; ["bag on the ground", _k, objNull] call LFT_snap};
    // launcher slot taken: the ground bag cannot be slung
    player addWeapon "launch_RPG32_F"; sleep 0.3;
    ["bag with a launcher on the back", _k, ["acme_sked_pickUp"], ["acme_sked_bag_Ground"]] call LFT_must;
    [player, "slingSked", _k] call acme_sked_fnc_request; sleep 1;
    ["sling request with a full slot is refused", !isNull _k && {secondaryWeapon player == "launch_RPG32_F"}, secondaryWeapon player] call LFT_ok;
    player removeWeapon "launch_RPG32_F"; sleep 0.3;
    [_k, "acme_sked_bag_Ground"] call LFT_act; [8] call LFT_bar; sleep 1.5;
    ["sling it from the ground", isNull _k && {secondaryWeapon player == "ACME_SKEDCarryBag"}, secondaryWeapon player] call LFT_ok;
    [player, "acme_sked_bag_Store", true] call LFT_act; [8] call LFT_bar; sleep 0.8;
    ["stow it in the inventory", secondaryWeapon player == "" && {(call LFT_A_items) == 1}, format ["slot '%1', items %2", secondaryWeapon player, call LFT_A_items]] call LFT_ok;
}, 70] call LFT_step;
["lay out and roll up", {
    [player, "acme_sked_layOutItem", true] call LFT_act; [12] call LFT_bar; sleep 2.5;
    LFT_Ao = ["ACME_SKED_Open"] call LFT_A_near;
    ["lay out from the inventory", !isNull LFT_Ao && {(call LFT_A_items) == 0}, format ["%1, items left %2", LFT_Ao call LFT_name, call LFT_A_items]] call LFT_ok;
    [LFT_Ao, 0.9, 0] call LFT_at; sleep 0.4;
    ["empty SKED, nobody near", LFT_Ao, ["acme_sked_rollUp", "acme_sked_towHandle", "acme_drag_strap"], ["acme_sked_strapNearest", "acme_sked_stageHpmk", "acme_sked_unstageHpmk", "acme_sked_unstrapObj"]] call LFT_must;
    // wrong orders on an empty SKED: nothing may change
    private _was = str ([LFT_Ao, objNull] call LFT_state select 1);
    {[player, _x, LFT_Ao, player, player] call acme_sked_fnc_request} forEach ["unstrap", "takeHandle", "takeSideL", "takeSideR", "lift", "setDown", "rigSlings", "unrigSlings", "hookSlings", "unhookSlings", "releaseWaist",
        "frontPlace", "vehicleLitterOut", "stow", "restore", "selfGetUp", "layOut", "pickUp", "foldTalon", "deployTalon", "bagTalon", "talonHead", "carryRear", "carryDock", "cartDock", "caseOpen", "transfer_seat", "transfer_litter", "poleAttach", "strap", "strapBegin", "notAnAction"];
    sleep 2;
    ["wrong orders on an empty SKED change nothing", !isNull LFT_Ao && {_was isEqualTo str ([LFT_Ao, objNull] call LFT_state select 1)} && {[] call LFT_free} && {isNull ([player] call LFT_litter)}, str ([LFT_Ao, objNull] call LFT_state select 1)] call LFT_ok;
    [LFT_Ao, "acme_sked_rollUp"] call LFT_act;
    ["breaking off the roll up", [2] call LFT_barStop && {!isNull LFT_Ao}, "SKED still laid out"] call LFT_ok;
    [LFT_Ao, "acme_sked_rollUp"] call LFT_act; [14] call LFT_bar; sleep 1.5;
    ["roll up into the kit", isNull LFT_Ao && {(call LFT_A_items) == 1}, format ["items %1", call LFT_A_items]] call LFT_ok;
}, 70] call LFT_step;
["no room in the kit", {
    private _l = getUnitLoadout player;
    [player, "acme_sked_layOutItem", true] call LFT_act; [12] call LFT_bar; sleep 2;
    LFT_Ao = ["ACME_SKED_Open"] call LFT_A_near;
    removeBackpack player; removeVest player; removeUniform player; sleep 0.5;
    [LFT_Ao, 0.9, 0] call LFT_at;
    [LFT_Ao, "acme_sked_rollUp"] call LFT_act; [14] call LFT_bar; sleep 1.5;
    private _r = ["ACME_SKED_Rolled"] call LFT_A_near;
    ["roll up without room leaves a rolled SKED", isNull LFT_Ao && {!isNull _r}, _r call LFT_name] call LFT_ok;
    [_r, 0.8, 0] call LFT_at; sleep 0.3;
    [_r, "acme_sked_pickUp"] call LFT_act; sleep 1.2;
    ["take SKED without room is refused", !isNull _r, _r call LFT_name] call LFT_ok;
    player setUnitLoadout _l; sleep 0.8;
    {if (_x == "ACME_SKED_Item") then {player removeItem _x}} forEach items player;
    [_r, "acme_sked_layOutPack"] call LFT_act; [12] call LFT_bar; sleep 1.5;
    LFT_Ao = ["ACME_SKED_Open"] call LFT_A_near;
    ["lay out a rolled SKED", !isNull LFT_Ao && {isNull _r}, LFT_Ao call LFT_name] call LFT_ok;
}, 60] call LFT_step;
["load, broken off", {
    if (isNull LFT_Ao) then {LFT_Ao = ["ACME_SKED_Open", LFT_A0] call LFT_beside} else {private _a = getPosATL LFT_A0; [LFT_Ao, [_a select 0, (_a select 1) + 1.4, 0], 0] call LFT_moveTo};
    sleep 1.5;
    [LFT_A0, 1.1] call LFT_by; sleep 0.5;
    ["empty SKED beside a casualty", LFT_Ao, ["acme_sked_strapNearest", str LFT_A0, "acme_sked_rollUp"], [str LFT_A1, str LFT_Actl, "acme_sked_unstrapObj"]] call LFT_must;
    private _freed = {
        params ["_id"];
        sleep 2;
        [_id, isNull ([LFT_A0] call LFT_litter) && {isNull attachedTo LFT_A0} && {isNull (LFT_A0 getVariable ["acme_sked_placing", objNull])} && {typeOf LFT_Ao == "ACME_SKED_Open"}
            && {(LFT_Ao getVariable ["acme_sked_placer", []]) isEqualTo []} && {({!isNull _x} count (LFT_Ao getVariable ["acme_strap_arcs", []])) == 0},
            format ["casualty on %1, placing %2, SKED %3, holder %4, straps left %5", typeOf attachedTo LFT_A0, LFT_A0 getVariable ["acme_sked_placing", objNull], LFT_Ao call LFT_name, LFT_Ao getVariable ["acme_sked_placer", []],
                {!isNull _x} count (LFT_Ao getVariable ["acme_strap_arcs", []])]] call LFT_ok;
    };
    [LFT_Ao, str LFT_A0] call LFT_act; private _b = [5] call LFT_barStop;
    ["bar broken off after 5 s was running", _b, ""] call LFT_ok;
    ["breaking off frees casualty and SKED"] call _freed;
    ["after breaking off", LFT_Ao, LFT_A0] call LFT_snap;
    // walking away ends it too
    [LFT_A0, 1.1] call LFT_by; sleep 0.4;
    [LFT_Ao, str LFT_A0] call LFT_act; [{!isNull (call LFT_dlg)}, 2] call LFT_wait; sleep 3;
    [(getPosASL player) vectorAdd [0, -7, 0], 0] call LFT_put;
    private _shut = [{isNull (call LFT_dlg)}, 3] call LFT_wait;
    ["walking away ends the bar", _shut, ""] call LFT_ok; if (!_shut) then {closeDialog 0};
    ["walking away frees casualty and SKED"] call _freed;
}, 60] call LFT_step;
["two medics, one SKED", {
    [LFT_A0, 1.1] call LFT_by; sleep 0.4;
    [LFT_Ao, str LFT_A0] call LFT_act; sleep 2.5;
    if (LFT_hasHelper) then {
        private _r = ["helper", {
            params ["_o", "_p"];
            [_p, 1.1, -1] call LFT_by; sleep 0.4;
            private _offer = [_o, "acme_sked_strapNearest"] call LFT_has;
            [player, "strapBegin", _p, _o] call acme_sked_fnc_request;
            [player, "strapAbort", _p, _o] call acme_sked_fnc_request;
            _offer
        }, [LFT_Ao, LFT_A0], 8] call LFT_on;
        ["the second medic's menu while the first straps", format ["'Load casualty' offered: %1", _r]] call LFT_info;
    } else {["second medic at the same SKED", "no helper"] call LFT_no};
    [14] call LFT_bar;
    [{!isNull ([LFT_A0] call LFT_litter)}, 5] call LFT_wait; sleep 2.5;
    LFT_Ao = [LFT_A0] call LFT_litter;
    ["the first medic's loading ends well", typeOf LFT_Ao == "ACME_SKED_Wrapped" && {(attachedTo LFT_A0) isEqualTo LFT_Ao}, LFT_Ao call LFT_name] call LFT_ok;
    [{count (nearestObjects [LFT_A0, ["ACME_SKED_Base"], 6]) == 1}, 5] call LFT_wait; // the empty one goes, unseen, 3 s after the swap
    ["only one SKED is left", count (nearestObjects [LFT_A0, ["ACME_SKED_Base"], 6]) == 1, str (nearestObjects [LFT_A0, ["ACME_SKED_Base"], 6] apply {typeOf _x})] call LFT_ok;
}, 45] call LFT_step;
["strapped in a SKED", {
    [LFT_Ao, 0.9, 0] call LFT_at; sleep 1.5;
    ["strapped SKED", LFT_Ao, ["acme_drag_strap", "acme_sked_takeHandle", "acme_sked_side0", "acme_sked_side1", "acme_sked_towHandle", "acme_rigHorizontal", "acme_sked_transfer", "acme_blanket", "acme_sked_unstrapObj"],
        ["acme_hoistSlings", "acme_hookHorizontal", "acme_unrigHorizontal", "acme_unhookHorizontal", "acme_sked_unloadVehicle", "acme_sked_rollUp", "acme_sked_strapNearest"]] call LFT_must;
    ["strapped casualty himself", LFT_A0, [], ["acme_drag", "acme_sked_loadAtHips", "acme_sked_transferPatient"]] call LFT_must;
    ["strapped", LFT_Ao, LFT_A0] call LFT_look;
    private _was = str ([LFT_Ao, LFT_A0] call LFT_state select 1);
    // wrong orders on a strapped SKED
    {[player, _x, LFT_Ao, LFT_A1, LFT_A1] call acme_sked_fnc_request} forEach ["layOut", "pickUp", "rollUp", "stageHpmk", "unstageHpmk", "slingSked", "foldTalon", "deployTalon", "frontLift", "talonHead", "carryRear", "carryDock", "cartMount",
        "lift", "setDown", "hookSlings", "unhookSlings", "unrigSlings", "vehicleLitterOut", "selfGetUp", "transfer_seat", "transfer_litter", "transfer_rack", "transfer_cot", "stow", "restore", "dragEnd", "adoptPlacedLitter", "bagTalon"];
    [player, "strapBegin", LFT_A1, LFT_Ao] call acme_sked_fnc_request; [player, "strap", LFT_A0, LFT_Ao] call acme_sked_fnc_request;
    sleep 2;
    ["wrong orders on a strapped SKED change nothing", _was isEqualTo str ([LFT_Ao, LFT_A0] call LFT_state select 1), str ([LFT_Ao, LFT_A0] call LFT_state select 1)] call LFT_ok;
}, 60] call LFT_step;
["unstrap", {
    [LFT_Ao, 0.9, 0] call LFT_at; sleep 0.4;
    [LFT_Ao, "acme_sked_unstrapObj"] call LFT_act;
    private _b = [3] call LFT_barStop; sleep 1;
    ["unstrapping broken off leaves him strapped", _b && {([LFT_A0] call LFT_litter) isEqualTo LFT_Ao} && {(attachedTo LFT_A0) isEqualTo LFT_Ao}, format ["bar %1, %2", _b, LFT_Ao call LFT_name]] call LFT_ok;
    [LFT_Ao, "acme_sked_unstrapObj"] call LFT_act; [14] call LFT_bar;
    [{isNull ([LFT_A0] call LFT_litter)}, 4] call LFT_wait; sleep 2.5;
    LFT_Ao = (nearestObjects [LFT_A0, ["ACME_SKED_Open"], 5]) param [0, objNull];
    ["unstrap frees him and lays the SKED beside him", isNull ([LFT_A0] call LFT_litter) && {isNull attachedTo LFT_A0} && {!isNull LFT_Ao} && {((getPosATL LFT_A0) select 2) < 0.4}
        && {({!isNull _x} count (LFT_Ao getVariable ["acme_strap_arcs", []])) == 0}, format ["%1, casualty height %2", LFT_Ao call LFT_name, ((getPosATL LFT_A0) select 2) toFixed 2]] call LFT_ok;
    ["unstrapped", LFT_Ao, LFT_A0] call LFT_look;
    [LFT_A0, 1.0] call LFT_by; sleep 0.5;
    ["he can be dragged and loaded again", [player, LFT_A0] call acme_sked_fnc_dragCan && {[player, LFT_Ao] call acme_sked_fnc_canStrapNearest}, ""] call LFT_ok;
}, 50] call LFT_step;
["HPMK laid out ready", {
    [LFT_Ao, 0.9, 0] call LFT_at; sleep 0.3;
    private _n = {{_x == "ACME_HPMK"} count items player};
    ["no HPMK in the kit", LFT_Ao, [], ["acme_sked_stageHpmk", "acme_sked_unstageHpmk"]] call LFT_must;
    player addItemToBackpack "ACME_HPMK"; sleep 0.3;
    [LFT_Ao, "acme_sked_stageHpmk"] call LFT_act; [8] call LFT_bar; sleep 1;
    ["stage HPMK", LFT_Ao getVariable ["acme_sked_hpmkStaged", false] && {(call _n) == 0}, format ["staged %1, left %2", LFT_Ao getVariable ["acme_sked_hpmkStaged", false], call _n]] call LFT_ok;
    ["HPMK staged", LFT_Ao, ["acme_sked_unstageHpmk"], ["acme_sked_stageHpmk"]] call LFT_must;
    [LFT_Ao, "acme_sked_unstageHpmk"] call LFT_act; [8] call LFT_bar; sleep 1.5;
    ["take the staged HPMK back", !(LFT_Ao getVariable ["acme_sked_hpmkStaged", false]) && {(call _n) == 1}, format ["back in the kit %1", call _n]] call LFT_ok;
    [LFT_Ao, "acme_sked_stageHpmk"] call LFT_act; [8] call LFT_bar; sleep 1;
    [LFT_A0, 1.1] call LFT_by; sleep 0.4;
    [LFT_Ao, str LFT_A0] call LFT_act; [14] call LFT_bar;
    [{(LFT_A0 getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, 14] call LFT_wait; sleep 3;
    LFT_Ao = [LFT_A0] call LFT_litter;
    ["loading on a staged HPMK wraps him", !isNull LFT_Ao && {(LFT_A0 getVariable ["ACME_hpmk_state", ""]) == "wrapped"}, format ["state '%1', kit %2, on %3", LFT_A0 getVariable ["ACME_hpmk_state", ""], call _n, LFT_Ao call LFT_name]] call LFT_ok;
    ["wrapped in the HPMK", LFT_Ao, LFT_A0] call LFT_look;
}, 70] call LFT_step;
["second medic rolls it up meanwhile", {
    // a second medic can start his 8 s roll up right after the first starts the 10 s load, so his ends first
    if (!LFT_hasHelper) exitWith {["a SKED in use cannot be rolled up", "no helper"] call LFT_no};
    private _o = ["ACME_SKED_Open", LFT_A1] call LFT_beside; sleep 1.5;
    [LFT_A1, 1.1] call LFT_by; sleep 0.4;
    [_o, str LFT_A1] call LFT_act; sleep 3;
    private _offer = ["helper", {
        params ["_o", "_p"];
        [_p, 1.1, -1] call LFT_by; sleep 0.4;
        private _r = [_o, "acme_sked_rollUp"] call LFT_has;
        [player, "rollUp", _o] call acme_sked_fnc_request;
        _r
    }, [_o, LFT_A1], 8] call LFT_on;
    sleep 1.5;
    private _there = !isNull _o || {!isNull ([LFT_A1] call LFT_litter)};
    ["a SKED with a casualty being strapped on is not offered for rolling up", !(_offer isEqualTo true), format ["offered to the second medic: %1", _offer]] call LFT_ok;
    ["a SKED with a casualty being strapped on cannot be rolled up", _there, format ["SKED there %1, casualty on '%2', height %3, placing %4", _there, typeOf attachedTo LFT_A1, ((getPosATL LFT_A1) select 2) toFixed 2, LFT_A1 getVariable ["acme_sked_placing", objNull]]] call LFT_ok;
    [14] call LFT_bar; sleep 3;
    if (_there) then {
        ["and the load still ends well", !isNull ([LFT_A1] call LFT_litter), ([LFT_A1] call LFT_litter) call LFT_name] call LFT_ok;
    } else {
        ["the casualty can be loaded again after that", [LFT_A1] call acme_sked_fnc_validCasualty && {isNull attachedTo LFT_A1}, format ["pose %1, attached to '%2'", animationState LFT_A1, typeOf attachedTo LFT_A1]] call LFT_ok;
        ["casualty after his SKED was taken", objNull, LFT_A1] call LFT_snap;
        ["helper", {player removeItem "ACME_SKED_Item"; true}] call LFT_on;
    };
}, 45] call LFT_step;
["control", {
    ["control: the casualty nobody touched is on no litter", isNull ([LFT_Actl] call LFT_litter) && {isNull attachedTo LFT_Actl} && {!(LFT_Actl getVariable ["acme_sked_stowed", false])}, ""] call LFT_ok;
}, 10] call LFT_step;
