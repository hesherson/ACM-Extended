// The ways of holding or using something, started as a player starts them.
// MISH: name -> [begin, is it held, is any trace of it left, let go the normal way, what someone else must be able to
//   do afterwards (MIS_use), item classes that may be used up, what "look" lists first]
// Every code gets the cell's hash map: "thing" "cas" "cart" "unit" (the player object that began).
MISH = createHashMap;
MIS_rmb = {[findDisplay 46, 1] call acme_sked_cancelClick};       // the mod's own right-click handler
// a casualty who has waited has no open wound left (small ones stop by themselves), and then no dressing is offered: a new one
MIS_freshWound = {
    params ["_p", "_part", ["_dmg", 0.35]];
    // (ACE takes it only on the machine he belongs to: common.sqf)
    ["MIS_wound", [_p, _dmg, _part], _p] call CBA_fnc_targetEvent;
    private _ok = [{params ["_p", "_part"]; ((_p getVariable ["ace_medical_openWounds", createHashMap]) getOrDefault [_part, []]) findIf {(_x select 1) > 0} >= 0}, 5, [_p, _part]] call MIS_wait;
    if (!_ok) then {["INFO", "fresh wound", format ["none came on the %1 of %2: %3", _part, _p, _p getVariable ["ace_medical_openWounds", createHashMap]]] call MIS_say};
    _ok
};
MIS_treat = {
    // an ACE treatment as the medical menu starts it: [casualty, part, class, seconds] -> "" or why not
    params ["_p", "_part", "_cls", ["_max", 12]];
    if !([player, _p, _part, _cls] call ace_medical_treatment_fnc_canTreat) exitWith {"ACE does not offer " + _cls};
    [player, _p, _part, _cls] call ace_medical_treatment_fnc_treatment;
    sleep 0.3;
    [{isNull (uiNamespace getVariable ["ace_common_dlgProgress", displayNull])}, _max] call MIS_wait;
    ""
};
// ---- drags of the mod (all of them: acme_drag_target on him, acme_drag_by on the thing) ----
MIS_dragBoth = {params ["_u", "_t"]; (_u getVariable ["acme_drag_target", objNull]) isEqualTo _t && {!isNil {_u getVariable "acme_drag_state"}} && {(_t getVariable ["acme_drag_by", objNull]) isEqualTo _u}};
MIS_dragAny = {params ["_u", "_t"]; !isNull (_u getVariable ["acme_drag_target", objNull]) || {!isNil {_u getVariable "acme_drag_state"}} || {!isNull (_t getVariable ["acme_drag_by", objNull])}};
private _tow = [
    {
        params ["_c"]; private _l = _c get "thing";
        // (a tow web stowed at the waist comes off first, as a player would do)
        if (_l getVariable ["acme_waistStowed", false]) then {[_l modelToWorldVisual [0, 0, 0], _l modelToWorldVisual [1, 0, 0], 0.4] call MIS_outside; [player, "releaseWaist", _l] call acme_sked_fnc_request; sleep 1.5};
        [_l modelToWorldVisual [0, 0, 0], _l modelToWorldVisual ([_l] call acme_sked_fnc_towRest), 0.5] call MIS_outside;
        sleep 0.4;
        if !([player, _l] call acme_sked_fnc_dragCan) exitWith {"the tow handle is not offered"};
        [player, _l] call acme_sked_fnc_dragStart;
        ""
    },
    {params ["_c"]; [_c get "unit", _c get "thing"] call MIS_dragBoth},
    {params ["_c"]; [_c get "unit", _c get "thing"] call MIS_dragAny},
    {call MIS_rmb},
    "tow", [], ""
];
MISH set ["towE", _tow]; MISH set ["towL", _tow];
private _talon = [
    {
        params ["_c"]; private _l = _c get "thing";
        private _p = [_l, "head"] call acme_sked_fnc_menuPos;
        [_l modelToWorldVisual [0, 0, 0], _l modelToWorldVisual _p, 0.6] call MIS_outside;
        sleep 0.4;
        if !([player, _l] call acme_sked_fnc_dragCan) exitWith {"the head end is not offered"};
        [player, "talonPickup", _l] call acme_sked_fnc_request;
        ""
    },
    _tow select 1, _tow select 2, _tow select 3, "tow", [], ""
];
MISH set ["talE", _talon]; MISH set ["talL", _talon];
MISH set ["man", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 0.6] call MIS_atHead;
        sleep 0.4;
        if !([player, _p] call acme_sked_fnc_dragCan) exitWith {"the drag is not offered"};
        [player, _p] call acme_sked_fnc_dragStart;
        ""
    },
    {params ["_c"]; [_c get "unit", _c get "cas"] call MIS_dragBoth},
    {params ["_c"]; [_c get "unit", _c get "cas"] call MIS_dragAny},
    {call MIS_rmb},
    "man", [], ""
]];
// ---- wheeled carrier ----
private _cart = [
    {
        params ["_c"]; private _k = _c get "cart";
        private _loaded = !isNull (_k getVariable ["acme_cartLitter", objNull]);
        private _at = _k modelToWorldVisual [0, [-0.77, -1.07] select _loaded, 0];
        private _back = getDir _k + 180;
        [_at getPos [0.6, _back + MIS_turn], _back] call MIS_place;
        sleep 0.4;
        if !([player, "cartPull", _k] call acme_sked_fnc_carrierCan) exitWith {"the handles are not offered"};
        [player, "cartPull", _k] call acme_sked_fnc_request;
        ""
    },
    {params ["_c"]; ((_c get "cart") getVariable ["acme_cartOperator", objNull]) isEqualTo (_c get "unit") && {!isNil {(_c get "unit") getVariable "acme_drag_state"}}},
    {params ["_c"]; !isNull ((_c get "cart") getVariable ["acme_cartOperator", objNull]) || {!isNull ((_c get "unit") getVariable ["acme_cartInHand", objNull])} || {[_c get "unit", _c get "cart"] call MIS_dragAny}},
    {call MIS_rmb},
    "cart", [], "ACME_WheeledLitterCarrier"
];
MISH set ["carE", _cart]; MISH set ["carL", _cart];
// ---- a loaded Talon lifted in front ----
MISH set ["frnL", [
    {
        params ["_c"]; private _l = _c get "thing";
        [_l modelToWorldVisual [0, 0, 0], [_l, 0, 2] call MIS_handleMid, 0.6] call MIS_outside;
        sleep 0.4;
        if !([player, _l] call acme_sked_fnc_frontCan) exitWith {"Lift in Front is not offered"};
        [player, "frontLift", _l] call acme_sked_fnc_request;
        ""
    },
    {params ["_c"]; ((_c get "unit") getVariable ["acme_frontObject", objNull]) isEqualTo (_c get "thing")},
    {params ["_c"]; !isNull ((_c get "unit") getVariable ["acme_frontObject", objNull]) || {!isNull ((_c get "thing") getVariable ["acme_frontHolder", objNull])}},
    {call MIS_rmb},
    "front", [], ""
]];
// ---- ACE's own drag and carry ----
MISH set ["acd", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 0.8] call MIS_atHead;
        sleep 0.4;
        if !([player, _p] call ace_dragging_fnc_canDrag) exitWith {"ACE Drag is not offered"};
        [player, _p] call ace_dragging_fnc_startDrag;
        ""
    },
    {params ["_c"]; private _u = _c get "unit"; _u getVariable ["ace_dragging_isDragging", false] && {(_u getVariable ["ace_dragging_draggedObject", objNull]) isEqualTo (_c get "cas")} && {(attachedTo (_c get "cas")) isEqualTo _u}},
    {params ["_c"]; private _u = _c get "unit"; _u getVariable ["ace_dragging_isDragging", false] || {!isNull (_u getVariable ["ace_dragging_draggedObject", objNull])}},
    {[player, player getVariable ["ace_dragging_draggedObject", objNull]] call ace_dragging_fnc_dropObject},
    "acd", [], ""
]];
MISH set ["acc", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 1] call MIS_atSide;
        sleep 0.4;
        // (straight after the start he may still be falling: nobody can be carried in a ragdoll)
        if !([{[player, _this] call ace_dragging_fnc_canCarry}, 8, _p] call MIS_wait) exitWith {format ["ACE Carry is not offered (casualty isAwake %1, unconscious %2, animation %3)", isAwake _p, _p getVariable ["ACE_isUnconscious", false], animationState _p]};
        [player, _p] call ace_dragging_fnc_startCarry;
        ""
    },
    {params ["_c"]; private _u = _c get "unit"; _u getVariable ["ace_dragging_isCarrying", false] && {(_u getVariable ["ace_dragging_carriedObject", objNull]) isEqualTo (_c get "cas")} && {(attachedTo (_c get "cas")) isEqualTo _u}},
    {params ["_c"]; private _u = _c get "unit"; _u getVariable ["ace_dragging_isCarrying", false] || {!isNull (_u getVariable ["ace_dragging_carriedObject", objNull])}},
    {[player, player getVariable ["ace_dragging_carriedObject", objNull]] call ace_dragging_fnc_dropObject_carry},
    "acc", [], ""
]];
MISH set ["ack", [
    {
        params ["_c"]; private _l = _c get "thing";
        [_l modelToWorldVisual [0, 0, 0], [_l, 0, 2] call MIS_handleMid, 0.7] call MIS_outside;
        player selectWeapon primaryWeapon player;
        sleep 0.8;
        if !([player, _l] call ace_dragging_fnc_canCarry) exitWith {"ACE Carry is not offered"};
        [player, _l] call ace_dragging_fnc_startCarry;
        ""
    },
    {params ["_c"]; private _u = _c get "unit"; _u getVariable ["ace_dragging_isCarrying", false] && {(attachedTo (_c get "thing")) isEqualTo _u}},
    (MISH get "acc") select 2, (MISH get "acc") select 3,
    "ack", [], ""
]];
// ---- IV bag held up. The button "Hang Bag" lives in the transfusion menu (dialog 86000), which a hidden run cannot
// click: this is the button's own code (fn_hangBagFromMenu.sqf) with the bag looked up instead of the selected row ----
MISH set ["bag", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 1] call MIS_atSide;
        sleep 0.4;
        private _run = [_p, "leftarm", []] call ACME_fnc_ivRunningBag;
        if (_run isEqualTo []) exitWith {"no running IV bag on the casualty"};
        _run params ["_part", "_bag"];
        if !([player, _p] call ACME_fnc_hangBagCanStart) exitWith {"the bag cannot be raised"};
        private _site = _bag select 3;
        private _type = [_p, _part, _site, _bag] call ACME_fnc_hangBagFluidType;
        [player, _p] call ACME_fnc_hangBagPrep;
        [missionNamespace getVariable ["ACME_hang_raiseTime", 1.5], [player, _p, _part, _type, [_site, _bag select 4, _bag param [8, ""]]],
            {(_this select 0) call ACME_fnc_hangBagStart}, {[((_this select 0) select 0)] call ACME_fnc_hangBagPrepStop}, "Raising the bag...", {alive (_this select 0 select 1)}] call ace_common_fnc_progressBar;
        ""
    },
    {params ["_c"]; private _u = _c get "unit"; _u getVariable ["ACME_hang_Active", false] && {((_c get "cas") getVariable ["ACME_hang_Medic", objNull]) isEqualTo _u}},
    {params ["_c"]; private _u = _c get "unit"; _u getVariable ["ACME_hang_Active", false] || {_u getVariable ["ACME_hang_Raising", false]}},
    {[false] call ACME_fnc_hangBagStop},        // what Esc and the right mouse button call
    "bag", [], ""
]];
// ---- CPR and BVM ----
MISH set ["cpr", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 0.9] call MIS_atSide;
        sleep 0.4;
        [_p, "body", "CPR"] call MIS_treat
    },
    {params ["_c"]; (_c get "unit") getVariable ["ACM_circulation_isPerformingCPR", false] && {((_c get "cas") getVariable ["ACM_circulation_CPR_Medic", objNull]) isEqualTo (_c get "unit")}},
    // (the session on this machine: the mark on the unit is also off while he only pauses)
    {params ["_c"]; (_c get "unit") getVariable ["ACM_circulation_isPerformingCPR", false] || {alive (_c get "unit") && {(missionNamespace getVariable ["ACM_circulation_CPR_LocalSession", []]) isNotEqualTo []}}},
    {player setVariable ["ACM_circulation_CPR_Loop", false]; player setVariable ["ACM_circulation_CPR_Cancel", true]},     // what the stop key (Esc) does
    "cpr", [], ""
]];
MISH set ["bvm", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 0.75] call MIS_atHead;
        sleep 0.4;
        [_p, "head", "UseBVM"] call MIS_treat
    },
    {params ["_c"]; ((_c get "cas") getVariable ["ACM_breathing_BVM_Medic", objNull]) isEqualTo (_c get "unit") && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}},
    {params ["_c"]; (_c get "unit") getVariable ["ACM_breathing_isUsingBVM", false] || {alive (_c get "unit") && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}}},
    {missionNamespace setVariable ["ACM_core_ContinuousAction_Active", false]},
    "bvm", [], ""
]];
// ---- minigames: held means the dialog is open; Esc closes it ----
{
    _x params ["_name", "_part", "_cls", "_idd", "_loss"];
    MISH set [_name, [
        compile format ["params ['_c']; private _p = _c get 'cas'; [_p, 1.1] call MIS_atSide; sleep 0.4; [_p, '%1', '%2'] call MIS_treat", _part, _cls],
        compile format ["!isNull findDisplay %1", _idd],
        compile format ["!isNull findDisplay %1", _idd],
        compile format ["(findDisplay %1) closeDisplay 2", _idd],
        "touch", _loss, ""
    ]];
} forEach [
    ["csl", "body", "ACME_ApplyChestSeal", 86400, ["acme_chestseal"]],
    ["ivm", "rightarm", "ACME_IVMinigameStart", 86500, ["acme_iv_16g"]],
    ["suc", "head", "UseSuctionBag", 87800, ["acme_suctionbag"]],
    ["lar", "head", "ACME_IntubateStart", 87800, ["acme_ettube"]],
    ["tho", "body", "ACME_PerformThoracostomy", 86600, ["acme_thoracostomykit"]]
];
MISH set ["dpr", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 1] call MIS_atSide;
        sleep 0.4;
        [_p, "leftleg", "ACME_DirectPressure"] call MIS_treat
    },
    {params ["_c"]; (_c get "unit") getVariable ["ACME_DP_Active", false]},
    {params ["_c"]; (_c get "unit") getVariable ["ACME_DP_Active", false]},
    {[false, player] call ACME_fnc_directPressureStop},
    "touch", [], ""
]];
// (block P: pressing on a wound and holding a jaw, while something else is taken up. Pressure waits by design while he compresses)
MISH set ["dpx", [
    (MISH get "dpr") select 0,
    {params ["_c"]; (_c get "unit") getVariable ["ACME_DP_Active", false]},
    {params ["_c"]; (_c get "unit") getVariable ["ACME_DP_Active", false] && {!((_c get "unit") getVariable ["ACME_DP_Paused", false])}},
    (MISH get "dpr") select 3,
    "touch", [], ""
]];
MISH set ["tlt", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 0.75] call MIS_atHead;
        sleep 0.4;
        [_p, "head", "BeginHeadTiltChinLift"] call MIS_treat
    },
    {params ["_c"]; (_c get "cas") getVariable ["ACM_airway_HeadTilt_State", false] && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}},
    {params ["_c"]; (_c get "cas") getVariable ["ACM_airway_HeadTilt_State", false]},
    {missionNamespace setVariable ["ACM_core_ContinuousAction_Active", false]},
    "touch", [], ""
]];
// ---- oxygen mask, ventilator: these stay on the casualty by design; the medic must be free ----
MISH set ["nrb", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 0.9] call MIS_atHead;
        sleep 0.4;
        [_p, "head", "ACME_ApplyNRB"] call MIS_treat
    },
    {params ["_c"]; (_c get "cas") getVariable ["ACME_nrb_on", false]},
    {params ["_c"]; (_c get "cas") getVariable ["ACME_nrb_on", false]},
    {params ["_c"]; private _p = _c get "cas"; [_p, 0.9] call MIS_atHead; sleep 0.3; [_p, "head", "ACME_RemoveNRB"] call MIS_treat},
    "touch", ["acme_nrbmask", "acme_oxygentank_255", "acme_oxygentank_255_empty"], ""
]];
MISH set ["ven", [
    {
        params ["_c"]; private _p = _c get "cas";
        [_p, 0.9] call MIS_atHead;
        sleep 0.4;
        private _r = [_p, "head", "InsertIGel", 15] call MIS_treat;
        if !([{((_this select 0) getVariable ["ACM_airway_AirwayItem_Oral", ""]) == "SGA"}, 4, [_p]] call MIS_wait) exitWith {"no i-gel in place first: " + _r};
        [_p, "head", "ACME_ConnectETVent"] call MIS_treat
    },
    {params ["_c"]; (_c get "cas") getVariable ["ACME_vent_onPatient", false]},
    {params ["_c"]; (_c get "cas") getVariable ["ACME_vent_onPatient", false]},
    {params ["_c"]; private _p = _c get "cas"; closeDialog 0; [_p, 0.9] call MIS_atHead; sleep 0.3; [_p, "head", "ACME_DisconnectETVent"] call MIS_treat},
    "touch", ["acme_ventilator", "acme_igel", "acme_oxygentank_255", "acme_oxygentank_255_empty"], ""
]];
// ---- the ends and sides of a litter, for two people ----
MISP_endHead = {params ["_l"]; [_l modelToWorldVisual [0, 0, 0], [_l, 0, 1] call MIS_handleMid, 0.5] call MIS_outside; sleep 0.4; [player, "takeHandleHead", _l] call acme_sked_fnc_request; true};
MISP_endFoot = {params ["_l"]; [_l modelToWorldVisual [0, 0, 0], [_l, 2, 3] call MIS_handleMid, 0.5] call MIS_outside; sleep 0.4; [player, "takeHandleFoot", _l] call acme_sked_fnc_request; true};
MISP_sideL = {params ["_l"]; [_l modelToWorldVisual [0, 0, 0], [_l, 0, 2] call MIS_handleMid, 0.6] call MIS_outside; sleep 0.4; [player, "takeSideL", _l] call acme_sked_fnc_request; true};
MISP_sideR = {params ["_l"]; [_l modelToWorldVisual [0, 0, 0], [_l, 1, 3] call MIS_handleMid, 0.6] call MIS_outside; sleep 0.4; [player, "takeSideR", _l] call acme_sked_fnc_request; true};
MISP_talonHead = {params ["_l"]; [_l modelToWorldVisual [0, 0, 0], _l modelToWorldVisual ([_l, "head"] call acme_sked_fnc_menuPos), 0.6] call MIS_outside; sleep 0.4; [player, "talonPickup", _l] call acme_sked_fnc_request; true};
MISP_talonRear = {
    params ["_l"];
    private _lead = _l getVariable ["acme_drag_by", objNull];
    if (isNull _lead) exitWith {false};
    // the foot end: as far from the first bearer as the two belong apart, on the litter's far side
    private _dir = _lead getDir _l;
    [_lead getPos [_l getVariable ["acme_carry_span", 3], _dir], _dir + 180] call MIS_place;
    sleep 0.5;
    [player, "carryRear", _l] call acme_sked_fnc_request;
    true
};
MISP_bearing = {!isNull (player getVariable ["acme_sked_bearing", objNull]) || {!isNull (player getVariable ["acme_carry_litter", objNull])} || {!isNil {player getVariable "acme_drag_state"}}};
