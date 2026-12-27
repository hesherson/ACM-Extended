// ======== D: the wheel case taken out and put back in every order; mount, wheel, park, treat, transfer, lift off ========
LFT_D0 = 0 call LFT_pat; LFT_D1 = 1 call LFT_pat;
LFT_D_all = ["caseOpen", "caseClose", "frameOut", "wheelLOut", "wheelROut", "spreadFrame", "foldFrame", "wheelRIn", "wheelLIn", "frameIn"];
// what the case may offer at each stage while it is open
LFT_D_stage = [["caseClose", "frameOut"], ["caseClose", "wheelLOut", "frameIn"], ["caseClose", "wheelROut", "wheelLIn"], ["caseClose", "spreadFrame", "wheelRIn"], ["caseClose", "foldFrame"]];
LFT_D_check = {
    params ["_c", "_id"];
    private _st = _c getVariable ["acme_caseStage", 0]; private _open = _c getVariable ["acme_caseOpen", false];
    private _yes = if (_open) then {LFT_D_stage select _st} else {["caseOpen"]};
    [_id, _c, _yes, LFT_D_all - _yes] call LFT_must;
};
LFT_D_go = {
    params ["_c", "_what", "_stage"];
    [_c, _what] call LFT_act;
    private _ok = [{(_c getVariable ["acme_caseStage", 0]) == _stage}, 4] call LFT_wait;
    // straight after a step the case is busy: a second click does nothing. (Only the lid has a wait of 1.8 s.)
    if (_what in ["caseOpen", "caseClose"]) then {sleep 2.1} else {sleep 0.5};
    [_what, _ok, format ["stage %1, wanted %2", _c getVariable ["acme_caseStage", 0], _stage]] call LFT_ok;
};
["the case", {
    private _a = LFT_station vectorAdd [-9, 6, 0];
    LFT_Dc = ["ACME_WheelCase", _a, 0] call LFT_mk; sleep 1.5;
    [LFT_Dc, 1.3, 0.6] call LFT_at; sleep 0.5;
    [LFT_Dc, "closed case"] call LFT_D_check;
    {[player, _x, LFT_Dc] call acme_sked_fnc_request} forEach (LFT_D_all - ["caseOpen"]); sleep 1.2;
    ["wrong orders on a closed case change nothing", !(LFT_Dc getVariable ["acme_caseOpen", false]) && {(LFT_Dc getVariable ["acme_caseStage", 0]) == 0}, ""] call LFT_ok;
    [LFT_Dc, "caseOpen", 0] call LFT_D_go;
    {
        _x params ["_what", "_to"];
        [LFT_Dc, format ["case at stage %1", LFT_Dc getVariable ["acme_caseStage", 0]]] call LFT_D_check;
        // every step that is not its turn is refused by the server too
        private _st = LFT_Dc getVariable ["acme_caseStage", 0];
        {[player, _x, LFT_Dc] call acme_sked_fnc_request} forEach (LFT_D_all - (LFT_D_stage select _st)); sleep 0.6;
        [format ["wrong orders at stage %1 change nothing", _st], (LFT_Dc getVariable ["acme_caseStage", 0]) == _st && {LFT_Dc getVariable ["acme_caseOpen", false]}, ""] call LFT_ok;
        [LFT_Dc, _what, _to] call LFT_D_go;
    } forEach [["frameOut", 1], ["wheelLOut", 2], ["wheelROut", 3], ["spreadFrame", 4]];
    LFT_Dcart = LFT_Dc getVariable ["acme_caseCarrier", objNull];
    ["the carrier is ready", !isNull LFT_Dcart && {LFT_Dcart getVariable ["acme_cartReady", false]}, LFT_Dcart call LFT_name] call LFT_ok;
    ["carrier out of the case", LFT_Dcart, objNull] call LFT_snap;
}, 60] call LFT_step;
["back into the case and out again", {
    {_x params ["_what", "_to"]; [LFT_Dc, _what, _to] call LFT_D_go} forEach [["foldFrame", 3], ["wheelRIn", 2], ["wheelLIn", 1]];
    ["a folded carrier cannot be wheeled or loaded", !([player, "cartPull", LFT_Dcart] call acme_sked_fnc_carrierCan) && {!([player, "cartMount", LFT_Dcart] call acme_sked_fnc_carrierCan)}, ""] call LFT_ok;
    [LFT_Dc, "frameIn", 0] call LFT_D_go;
    ["the carrier is back in the case", isNull LFT_Dcart && {isNull (LFT_Dc getVariable ["acme_caseCarrier", objNull])}, ""] call LFT_ok;
    [LFT_Dc, "caseClose", 0] call LFT_D_go;
    [LFT_Dc, "case closed again"] call LFT_D_check;
    [LFT_Dc, "caseOpen", 0] call LFT_D_go;
    {_x params ["_what", "_to"]; [LFT_Dc, _what, _to] call LFT_D_go} forEach [["frameOut", 1], ["wheelLOut", 2], ["wheelROut", 3], ["spreadFrame", 4]];
    LFT_Dcart = LFT_Dc getVariable ["acme_caseCarrier", objNull];
    // the carrier wheeled off: nothing goes back into the case until it is near again
    [LFT_Dcart, (getPosATL LFT_Dcart) vectorAdd [0, 6, 0], 0] call LFT_moveTo;
    // (a thing set down elsewhere by the server's script reaches the other machines seconds later)
    [{(LFT_Dcart distance2D LFT_Dc) > 3}, 12] call LFT_wait; sleep 0.5;
    ["carrier far from its case", LFT_Dc, ["caseClose"], ["foldFrame", "wheelRIn", "frameIn", "frameOut"]] call LFT_must;
}, 50] call LFT_step;
LFT_D_grips = {
    params [["_u", player]];
    private _w = LFT_Dcart modelToWorldWorld [0, -1.7, 0];
    [_w, _w getDir LFT_Dcart, _u] call LFT_put;
};
["release the empty carrier", {
    [] call LFT_D_grips; sleep 0.5;
    ["wheel the empty carrier", [LFT_Dcart, "cartPull"] call LFT_act && {
        [{(player getVariable ["acme_cartInHand", objNull]) isEqualTo LFT_Dcart && {(LFT_Dcart animationSourcePhase "released") > 0.99}}, 6] call LFT_wait
    }, ""] call LFT_ok;
    sleep 1;
    ["empty carrier in hand", player, ["acme_drag_letGo"], ["acme_cart_park"], true] call LFT_must;
    ["right click parks and brakes the empty carrier", call LFT_rmb && {
        [{[] call LFT_free && {isNull (LFT_Dcart getVariable ["acme_cartOperator", objNull])} && {(LFT_Dcart animationSourcePhase "released") < 0.01} && {LFT_Dcart getVariable ["ace_cargo_canLoad", false]}}, 6] call LFT_wait
    }, ""] call LFT_ok;
}, 20] call LFT_step;
["mount", {
    private _o = ["ACME_Talon_Open", LFT_D0] call LFT_beside; private _o1 = ["ACME_Talon_Open", LFT_D1] call LFT_beside; sleep 1.5;
    LFT_Do = [LFT_D0, _o] call LFT_quick; LFT_Do1 = [LFT_D1, _o1] call LFT_quick;
    ["two casualties strapped on Talons", typeOf LFT_Do == "ACME_Talon_Occupied" && {typeOf LFT_Do1 == "ACME_Talon_Occupied"}, "loaded with the request a finished bar sends"] call LFT_ok;
    [LFT_Do, 0.9, 0.9] call LFT_at; sleep 0.4;
    ["no carrier near", LFT_Do, ["acme_talon_head", "acme_talon_foot"], ["acme_talon_mount", "acme_talon_carrier", "acme_talon_cartLift", "acme_talon_cartPull"]] call LFT_must;
    private _a = getPosATL LFT_Do;
    [LFT_Dcart, [(_a select 0) - 1.9, _a select 1, 0], getDir LFT_Do] call LFT_moveTo; sleep 1.5;
    [LFT_Do, -0.9, 0.9] call LFT_at; sleep 0.5;
    ["carrier beside the Talon", LFT_Do, ["acme_talon_mount"], ["acme_talon_carrier", "acme_talon_cartLift"]] call LFT_must;
    ["empty carrier", LFT_Dcart, ["cartHandles", "cartPull", "cartMount"], ["cartDock", "cartPark"]] call LFT_must;
    [LFT_Do, "acme_talon_mount"] call LFT_act;
    ["mount the Talon", [{(LFT_Dcart getVariable ["acme_cartLitter", objNull]) isEqualTo LFT_Do && {!(LFT_Do getVariable ["acme_talon_busy", false])}}, 8] call LFT_wait && {([LFT_Do] call acme_sked_fnc_holder) isEqualTo LFT_Dcart}, format ["holder %1", ([LFT_Do] call acme_sked_fnc_holder) call LFT_name]] call LFT_ok;
    sleep 2;
    [LFT_Do, 0.8, 0] call LFT_at; sleep 0.4;
    ["on the parked carrier", LFT_Do, ["acme_talon_carrier", "acme_talon_cartPull", "acme_talon_cartLift", "acme_sked_unstrapObj", "acme_sked_transfer"], ["acme_talon_head", "acme_talon_foot", "acme_talon_mount", "acme_cartHelp", "acme_talon_cartPark"]] call LFT_must;
    ["on the parked carrier", LFT_Do, LFT_D0] call LFT_look;
    // a second Talon finds no free carrier
    [LFT_D1, 1.1] call LFT_by; sleep 0.3;
    ["a second Talon is not offered a taken carrier", !([player, "cartMount", LFT_Do1] call acme_sked_fnc_carrierCan) && {!([player, "cartDock", LFT_Dcart] call acme_sked_fnc_carrierCan)}, ""] call LFT_ok;
}, 65] call LFT_step;
["wheel and park", {
    [] call LFT_D_grips; sleep 0.5;
    ["wheel the carrier", [LFT_Do, "acme_talon_cartPull"] call LFT_act && {[{!isNil {player getVariable "acme_drag_state"} && {(player getVariable ["acme_cartInHand", objNull]) isEqualTo LFT_Dcart}}, 8] call LFT_wait}, ""] call LFT_ok; sleep 1.5;
    ["carrier in hand, own menu", player, ["acme_drag_letGo"], ["acme_cart_park", "acme_sked_carry", "acme_carry_take"], true] call LFT_must;
    ["carrier in hand, Talon", LFT_Do, [], ["acme_cartHelp", "acme_talon_cartPark", "acme_sked_unstrapObj", "acme_sked_transfer", "acme_talon_cartLift", "acme_talon_head", "acme_talon_mount"]] call LFT_must;
    private _m = [7] call LFT_walk; [60] call LFT_turn; [2] call LFT_walk; sleep 1;
    ["it rolls along", (player distance LFT_Dcart) < 2.6 && {([LFT_Do] call acme_sked_fnc_holder) isEqualTo LFT_Dcart} && {_m > 5}, format ["walked %1 m, carrier %2 m away", _m toFixed 1, (player distance LFT_Dcart) toFixed 2]] call LFT_ok;
    ["wheeled", LFT_Do, LFT_D0, 0.3] call LFT_look;
    ["wheeled, the carrier itself", LFT_Dcart, objNull, 0.3] call LFT_snap;
    if (LFT_hasHelper) then {
        private _r = ["helper", {
            params ["_o", "_c"];
            [_o, 0.9, 0] call LFT_at; sleep 0.4;
            {[player, _x, _c] call acme_sked_fnc_request} forEach ["cartPull", "cartPark", "cartLift", "cartMount", "cartDock"];
            {[player, _x, _o] call acme_sked_fnc_request} forEach ["talonHead", "talonFoot", "takeHandle", "unstrap", "dragBegin", "carryRear"];
            sleep 1.5; [] call LFT_free
        }, [LFT_Do, LFT_Dcart], 10] call LFT_on;
        ["a second rescuer cannot take a carrier in motion", _r isEqualTo true && {(LFT_Dcart getVariable ["acme_drag_by", objNull]) isEqualTo player} && {[LFT_D0, LFT_Do] call LFT_strapped}, format ["his hands free %1", _r]] call LFT_ok;
    } else {["a second rescuer cannot take a carrier in motion", "no helper"] call LFT_no};
    ["letting go parks and brakes the carrier", [player, "acme_drag_letGo", true] call LFT_act && {
        [{[] call LFT_free && {[LFT_Do] call acme_sked_fnc_carrierParked} && {(LFT_Dcart animationSourcePhase "released") < 0.01}}, 6] call LFT_wait
    }, ""] call LFT_ok; sleep 2.5;
    ["parked", LFT_Do, LFT_D0] call LFT_snap; ["parked", [LFT_Dcart, LFT_Do, LFT_D0]] call LFT_calm;
    // the one who wheels it is knocked out
    if (!LFT_hasHelper) exitWith {["the one who wheels it is knocked out", "no helper"] call LFT_no};
    [getPosASL player vectorAdd [0, -4, 0], 0] call LFT_put;
    ["helper", {params ["_o", "_c"]; private _w = _c modelToWorldWorld [0, -1.7, 0]; [_w, _w getDir _c] call LFT_put; sleep 0.5; [player, "cartPull", _c] call acme_sked_fnc_request; [{!isNil {player getVariable "acme_drag_state"}}, 6] call LFT_wait; sleep 1.5; [player, true, 3, true] call ace_medical_fnc_setUnconscious; true}, [LFT_Do, LFT_Dcart], 14] call LFT_on;
    ["the one who wheels it is knocked out: the carrier stands parked", [{isNull (LFT_Dcart getVariable ["acme_cartOperator", objNull]) && {isNull (LFT_Dcart getVariable ["acme_drag_by", objNull])}}, 8] call LFT_wait && {[LFT_D0, LFT_Do] call LFT_strapped} && {([LFT_Do] call acme_sked_fnc_holder) isEqualTo LFT_Dcart}, ""] call LFT_ok;
    sleep 2;
    ["helper knocked out at the carrier", LFT_Do, LFT_D0] call LFT_snap;
    ["helper", {[] call LFT_wake}] call LFT_on;
}, 90] call LFT_step;
["unstrap and load on the carrier", {
    [LFT_Do, 0.8, 0] call LFT_at; sleep 0.4;
    [LFT_Do, "acme_sked_unstrapObj"] call LFT_act; [18] call LFT_bar; [{isNull ([LFT_D0] call LFT_litter)}, 5] call LFT_wait; sleep 3;
    private _o = LFT_Dcart getVariable ["acme_cartLitter", objNull];
    ["unstrap on the parked carrier: the empty Talon stays on it", isNull ([LFT_D0] call LFT_litter) && {typeOf _o == "ACME_Talon_Open"} && {([_o] call acme_sked_fnc_holder) isEqualTo LFT_Dcart} && {isNull attachedTo LFT_D0} && {((getPosATL LFT_D0) select 2) < 0.5},
        format ["on the carrier %1, casualty at height %2, attached to '%3'", _o call LFT_name, ((getPosATL LFT_D0) select 2) toFixed 2, typeOf attachedTo LFT_D0]] call LFT_ok;
    ["empty Talon on the carrier", _o, LFT_D0] call LFT_snap;
    LFT_Do = [LFT_D0, _o] call LFT_quick; sleep 1.5;
    ["load him onto the Talon on the carrier", typeOf LFT_Do == "ACME_Talon_Occupied" && {(LFT_Dcart getVariable ["acme_cartLitter", objNull]) isEqualTo LFT_Do} && {(attachedTo LFT_D0) isEqualTo LFT_Do}, format ["carrier holds %1, casualty on '%2'", (LFT_Dcart getVariable ["acme_cartLitter", objNull]) call LFT_name, typeOf attachedTo LFT_D0]] call LFT_ok;
    ["loaded on the carrier", LFT_Do, LFT_D0] call LFT_look;
}, 55] call LFT_step;
["lift off and lower in", {
    [LFT_Do, 0.8, 0] call LFT_at; sleep 0.4;
    ["release clamps and lift", [LFT_Do, "acme_talon_cartLift"] call LFT_act && {[{player getVariable ["ace_dragging_isCarrying", false]}, 10] call LFT_wait}, format ["carrying %1", (player getVariable ["ace_dragging_carriedObject", objNull]) call LFT_name]] call LFT_ok; sleep 1.5;
    ["the carrier is free", isNull (LFT_Dcart getVariable ["acme_cartLitter", objNull]), ""] call LFT_ok;
    ["Talon in ACE Carry", LFT_Do, LFT_D0, 0.4, false] call LFT_look;
    ["carrier with a Talon in the hands", LFT_Dcart, ["cartDock"], ["cartPull", "cartMount"]] call LFT_must;
    ["lower into the clamps", [LFT_Dcart, "cartDock"] call LFT_act && {[{(LFT_Dcart getVariable ["acme_cartLitter", objNull]) isEqualTo LFT_Do && {[] call LFT_free}}, 10] call LFT_wait}, format ["the carrier holds %1", (LFT_Dcart getVariable ["acme_cartLitter", objNull]) call LFT_name]] call LFT_ok; sleep 2.5;
    ["lowered in", LFT_Do, LFT_D0] call LFT_snap; ["lowered in", [LFT_Dcart, LFT_Do, LFT_D0]] call LFT_calm;
}, 45] call LFT_step;
["transfer and loss", {
    // from the parked carrier to an empty SKED on the ground
    private _a = getPosATL LFT_Dcart;
    private _s = ["ACME_SKED_Open", [(_a select 0) + 2, _a select 1, 0], getDir LFT_Dcart] call LFT_mk; sleep 1.5;
    private _between = (((getPosASL LFT_Dcart) vectorAdd (getPosASL _s)) vectorMultiply 0.5);
    [_between, _between getDir _s] call LFT_put; sleep 0.4;
    ["from the carrier to a SKED", LFT_Do, _s, "litter"] call LFT_transfer;
    ["from the carrier to a SKED", [{typeOf ([LFT_D0] call LFT_litter) == "ACME_SKED_Wrapped"}, 8] call LFT_wait, ([LFT_D0] call LFT_litter) call LFT_name] call LFT_ok; sleep 2;
    private _o = LFT_Dcart getVariable ["acme_cartLitter", objNull];
    ["the empty Talon stays on the carrier", typeOf _o == "ACME_Talon_Open", _o call LFT_name] call LFT_ok;
    ["on the SKED after the transfer", [LFT_D0] call LFT_litter, LFT_D0] call LFT_look;
    // back again, then the carrier is deleted under him (Zeus, a cleanup script)
    ["from a SKED to the carrier", [LFT_D0] call LFT_litter, _o, "litter", false] call LFT_transfer;
    ["from a SKED to the Talon on the carrier", [{typeOf ([LFT_D0] call LFT_litter) == "ACME_Talon_Occupied"}, 8] call LFT_wait, ([LFT_D0] call LFT_litter) call LFT_name] call LFT_ok; sleep 2.5;
    LFT_Do = [LFT_D0] call LFT_litter;
    [LFT_Dcart] call LFT_del; sleep 4;
    ["the carrier is deleted: the Talon lies on the ground with him on it", [LFT_D0, LFT_Do] call LFT_strapped && {((getPosATL LFT_Do) select 2) < 0.4} && {(attachedTo LFT_D0) isEqualTo LFT_Do}, format ["height %1, on '%2'", ((getPosATL LFT_Do) select 2) toFixed 2, typeOf attachedTo LFT_Do]] call LFT_ok;
    ["carrier deleted", LFT_Do, LFT_D0] call LFT_snap;
    [LFT_Do, "head", 0.6] call LFT_atNode; sleep 0.4;
    ["the Talon can be dragged after that", [player, LFT_Do] call acme_sked_fnc_dragCan, ""] call LFT_ok;
    // the case whose carrier is gone for good
    [LFT_Dc, 1.3, 0.6] call LFT_at; sleep 0.4;
    // (shutting the lid alone is no use: one of the other steps must be offered)
    ["a case whose carrier no longer exists can still be used", ((LFT_D_all - ["caseClose"]) arrayIntersect ([LFT_Dc] call LFT_ids)) isNotEqualTo [], str ([LFT_Dc] call LFT_ids)] call LFT_ok;
}, 70] call LFT_step;
