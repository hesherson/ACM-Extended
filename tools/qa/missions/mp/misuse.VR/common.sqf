// Loaded on every machine: the log, and what this machine can tell about a player, a litter or a casualty.
MIS_role = if (!hasInterface) then {"server"} else {switch (profileName) do {case "actor": {"actor"}; case "helper": {"helper"}; default {"watch"}}};
MIS_tally = [0, 0, 0];
MIS_closed = false;
if (isNil "MIS_base") then {MIS_base = createHashMap};

// ---- log ----
// Results from every machine go to the actor, who writes the "MIS|" lines and counts them.
MIS_line = {
    params ["_v", "_check", "_text", "_from"];
    if (count _text > 820) then {_text = (_text select [0, 820]) + "..."};
    if (MIS_role == "actor") then {
        if (MIS_closed) exitWith {};
        private _i = ["PASS", "FAIL", "SKIP"] find _v;
        if (_i >= 0) then {MIS_tally set [_i, (MIS_tally select _i) + 1]};
        diag_log text ("MIS|" + _v + "|" + _check + "|" + _text);
    } else {
        // (another prefix, so that nothing is counted twice)
        if (_from == MIS_role) then {diag_log text ("MISR|" + _v + "|" + _check + "|" + _text)};
    };
};
MIS_say = {
    params ["_v", "_check", ["_text", ""]];
    ["MIS_line", [_v, _check, _text, MIS_role]] call CBA_fnc_globalEvent;
};
MIS_check = {params ["_check", "_ok", ["_text", ""]]; [["FAIL", "PASS"] select _ok, _check, _text] call MIS_say; _ok};

// ---- marks that something is held ----
// Each is empty (nil, false, objNull, -1, []) on somebody who holds nothing.
MIS_unitVars = [
    "acme_drag_target", "acme_drag_state", "acme_carry_litter", "acme_carry_pfh", "acme_carry_step", "acme_frontObject", "acme_cartInHand",
    "acme_sked_bearing", "acme_sked_bearerWatch", "acme_sked_bearerParent", "acme_sked_leading", "acme_sked_approaching", "acme_pivotHold", "acme_litterAhead",
    "ace_dragging_isDragging", "ace_dragging_isCarrying", "ace_dragging_draggedObject", "ace_dragging_carriedObject",
    "ACM_circulation_isPerformingCPR", "ACM_breathing_isUsingBVM", "ACME_resusPending",
    "ACME_hang_Active", "ACME_hang_Raising", "ACME_hang_PFH", "ACME_hang_KeyIDs", "ACME_hang_savedWeaponSlots",
    "ACME_DP_Active", "ACME_DP_PFH", "ACME_DP_ClaimPending", "ACME_suctionManualSession", "ace_common_owner"
];
MIS_thingVars = [
    "acme_drag_by", "acme_carry_rear", "acme_frontHolder", "acme_cartOperator", "acme_sked_bearers", "acme_sked_lifted", "acme_sked_lead", "acme_sked_side",
    "acme_talon_busy", "ace_common_owner"
];
MIS_casVars = [
    "acme_drag_by", "acme_drag_clone", "acme_sked_placing", "acme_sked_loading", "ace_common_owner",
    "ACM_circulation_CPR_Medic", "ACM_breathing_BVM_Medic", "ACME_hang_Medic", "ACME_suctionSessions", "ACME_airwayWork"
];
// objects of the mod that exist only while something is held or connected (part of a class or model name)
MIS_spareNames = [
    "acme_dragcarrier", "acme_glidecarrier", "acme_seatpoint", "acme_tubelink_parent", "acme_pbvm_bag_visual", "acme_pbvm_mask_visual",
    "acme_nrb_mask_visual", "acme_ivbagobject", "carrier_shown", "acme_removedcarriercargo", "acme_quantumcable", "acme_ropehelper",
    "drag_span", "iv_line", "iv_bag", "groundweaponholder", "weaponholdersimulated"
];
MIS_isSet = {
    params ["_v"];
    switch (typeName _v) do {
        case "BOOL": {_v};
        case "OBJECT": {!isNull _v};
        case "SCALAR": {_v >= 0};
        case "STRING": {_v != ""};
        case "ARRAY": {(_v findIf {!(_x isEqualType objNull) || {!isNull _x}}) >= 0};
        case "HASHMAP": {count _v > 0};
        default {true};
    }
};
MIS_marks = {
    params ["_o", "_names"];
    if (isNull _o) exitWith {[]};
    _names select {
        private _v = _o getVariable _x;
        // (someone else's reservation of the airway runs out by itself: only a live one counts)
        if (!isNil "_v" && {_x == "ACME_airwayWork"}) then {_v = count _v > 2 && {(_v select 2) > serverTime}};
        !isNil "_v" && {[_v] call MIS_isSet}
    }
};
MIS_nameOf = {params ["_o"]; private _t = typeOf _o; if (_t == "") then {_t = (getModelInfo _o) select 0}; _t};
// everything about a player that looks like he still holds something, as this machine sees him
MIS_unitSigns = {
    params ["_u"];
    if (isNull _u) exitWith {[]};
    private _s = ([_u, MIS_unitVars] call MIS_marks) apply {"var " + _x};
    if (!isNull attachedTo _u) then {_s pushBack ("attached to " + ([attachedTo _u] call MIS_nameOf))};
    {if (!isNull _x) then {_s pushBack ("has on him " + ([_x] call MIS_nameOf))}} forEach (attachedObjects _u);
    if (alive _u) then {
        private _g = toLowerANSI gestureState _u;
        if ("acme_" in _g || {"acm_" in _g}) then {_s pushBack ("gesture " + _g)};
        private _a = toLowerANSI animationState _u;
        if ((["acme_", "acm_", "acin", "ainv", "ladder", "uncon", "scap", "dead", "carried", "dragged"] findIf {_x in _a}) >= 0) then {_s pushBack ("animation " + _a)};
        {
            private _e = _x;
            {_s pushBack ("effect " + _e + " by " + _x)} forEach (([_u, _e] call ace_common_fnc_statusEffect_get) select 1);
        } forEach ["forceWalk", "blockSprint", "blockThrow", "setCaptive"];
        if (abs ((getAnimSpeedCoef _u) - 1) > 0.02) then {_s pushBack ("animation speed " + (getAnimSpeedCoef _u toFixed 2))};
        if (primaryWeapon _u == "ACE_FakePrimaryWeapon") then {_s pushBack "stand-in weapon"};
        if (isObjectHidden _u) then {_s pushBack "hidden"};
    };
    _s
};
MIS_thingSigns = {
    params ["_t"];
    if (isNull _t) exitWith {[]};
    private _s = ([_t, MIS_thingVars] call MIS_marks) apply {"var " + _x};
    if (!isNull attachedTo _t) then {_s pushBack ("on " + ([attachedTo _t] call MIS_nameOf))};
    if (isObjectHidden _t) then {_s pushBack "hidden"};
    _s
};
MIS_casSigns = {
    params ["_p"];
    if (isNull _p) exitWith {[]};
    private _s = ([_p, MIS_casVars] call MIS_marks) apply {"var " + _x};
    if (isObjectHidden _p) then {_s pushBack "hidden"};
    _s
};
// the mod's helper objects near a point: name -> how many
MIS_spare = {
    params ["_pos"];
    private _found = (nearestObjects [ASLToAGL ATLToASL _pos, [], 19]) + ((allSimpleObjects []) select {(_x distance2D _pos) < 19});
    private _n = createHashMap;
    {
        private _name = toLowerANSI ([_x] call MIS_nameOf);
        private _k = MIS_spareNames findIf {_x in _name};
        if (_k >= 0) then {private _key = MIS_spareNames select _k; _n set [_key, (_n getOrDefault [_key, 0]) + 1]};
    } forEach (_found arrayIntersect _found);
    _n
};

// ---- can somebody else use it now ----
// [the other person, the litter or carrier, the casualty]
MIS_use = createHashMapFromArray [
    ["tow", {params ["_b", "_t"]; [_b, _t] call acme_sked_fnc_dragCan}],
    ["front", {params ["_b", "_t"]; [_b, _t] call acme_sked_fnc_frontCan}],
    ["cart", {params ["_b", "_t"]; [_b, "cartPull", _t] call acme_sked_fnc_carrierCan}],
    ["ack", {params ["_b", "_t"]; [_b, _t] call ace_dragging_fnc_canCarry}],
    ["ends", {params ["_b", "_t"]; [_b, _t] call acme_sked_fnc_canTakeHandle}],
    ["man", {params ["_b", "", "_p"]; [_b, _p] call acme_sked_fnc_dragCan}],
    ["acd", {params ["_b", "", "_p"]; [_b, _p] call ace_dragging_fnc_canDrag}],
    ["acc", {params ["_b", "", "_p"]; [_b, _p] call ace_dragging_fnc_canCarry}],
    ["bag", {params ["_b", "", "_p"]; isNull (_p getVariable ["ACME_hang_Medic", objNull]) && {[_b, _p] call ACME_fnc_hangBagCanStart}}],
    ["cpr", {params ["_b", "", "_p"]; !([_p getVariable ["ACM_circulation_CPR_Medic", objNull], _p] call ACM_circulation_fnc_cprSessionValid) && {[_b, _p] call ace_medical_treatment_fnc_canCPR}}],
    ["bvm", {params ["_b", "", "_p"]; [_b, _p] call ACM_breathing_fnc_canUseBVM}],
    // (notOnMap looks at this machine's own player: with a window of his own open he can touch nobody, and nobody else asked
    // here could either)
    ["touch", {params ["_b", "", "_p"]; [_b, _p, ["notOnMap"]] call ace_common_fnc_canInteractWith}]
];

// ---- before and after, on this machine ----
MIS_state = {
    params ["_u", "_things", "_cas", "_pos"];
    private _t = []; {_t append ([_x] call MIS_thingSigns)} forEach _things;
    [[_u] call MIS_unitSigns, _t, [_cas] call MIS_casSigns, [_pos] call MIS_spare]
};
// what is there now and was not before: [on the player, on things, on the casualty, helper objects]
MIS_diff = {
    params ["_was", "_now", ["_carts", 0]];
    private _spare = [];
    {
        private _more = ((_now select 3) get _x) - ((_was select 3) getOrDefault [_x, 0]);
        // (a wheeled carrier keeps one seat point)
        if (_x == "acme_seatpoint") then {_more = _more - _carts};
        if (_more > 0) then {_spare pushBack format ["%1 %2 more", _x, _more]};
    } forEach (keys (_now select 3));
    [(_now select 0) - (_was select 0), (_now select 1) - (_was select 1), (_now select 2) - (_was select 2), _spare]
};
MIS_onBase = {
    params ["_key", "_u", "_things", "_cas", "_pos"];
    MIS_base set [_key, _this select [1, 4] call MIS_state];
};
MIS_onProbe = {
    params ["_key", "_reply", "_owner", "_u", "_things", "_cas", "_pos", "_use", "_by"];
    private _was = MIS_base getOrDefault [_key, [[], [], [], createHashMap]];
    private _now = [_u, _things, _cas, _pos] call MIS_state;
    private _carts = {typeOf _x == "ACME_WheeledLitterCarrier"} count _things;
    private _d = [_was, _now, _carts] call MIS_diff;
    // where every litter and carrier is here: [height, metres from the spot, upright, position]
    private _at = _things apply {
        if (isNull _x) then {[]} else {[(getPosATL _x) select 2, _x distance2D _pos, (vectorUp _x) select 2, getPosWorld _x]}
    };
    private _man = if (isNull _cas) then {[]} else {
        [alive _cas, (getPosATL _cas) select 2, _cas distance2D _pos, typeOf attachedTo _cas, typeOf objectParent _cas, getPosWorld _cas, isObjectHidden _cas, typeOf (_cas getVariable ["acme_sked_litter", objNull])]
    };
    private _can = "";
    if (_use != "" && {!isNull _by}) then {
        private _r = [_by, _things param [0, objNull], _cas] call (MIS_use get _use);
        _can = if (isNil "_r") then {"error"} else {["no", "yes"] select _r};
    };
    ["MIS_probeBack", [_reply, MIS_role, _d, _at, _man, _can], _owner] call CBA_fnc_ownerEvent;
};
MIS_answers = createHashMap;
MIS_onProbeBack = {
    params ["_reply", "_role", "_d", "_at", "_man", "_can"];
    if (_reply in MIS_answers) then {(MIS_answers get _reply) pushBack [_role, _d, _at, _man, _can]};
};
["MIS_line", {_this call MIS_line}] call CBA_fnc_addEventHandler;
["MIS_base", {_this call MIS_onBase}] call CBA_fnc_addEventHandler;
["MIS_probe", {_this call MIS_onProbe}] call CBA_fnc_addEventHandler;
["MIS_probeBack", {_this call MIS_onProbeBack}] call CBA_fnc_addEventHandler;

// ---- one machine asks another to run a function by its name; the answer comes back by an event ----
// a wound for a casualty, on the machine he belongs to (these take no damage: the last argument passes over that)
["MIS_wound", {params ["_p", "_dmg", "_part"]; [_p, _dmg, _part, "stab", objNull, [], true] call ace_medical_fnc_addDamageToUnit}] call CBA_fnc_addEventHandler;
["MIS_reply", {params ["_reply", "_res"]; missionNamespace setVariable [_reply, [_res]]}] call CBA_fnc_addEventHandler;
["MIS_ask", {
    params ["_fn", "_args", "_reply", "_owner"];
    [_fn, _args, _reply, _owner] spawn {
        params ["_fn", "_args", "_reply", "_owner"];
        private _res = _args call (missionNamespace getVariable [_fn, {"no function"}]);
        ["MIS_reply", [_reply, if (isNil "_res") then {true} else {_res}], _owner] call CBA_fnc_ownerEvent;
    };
}] call CBA_fnc_addEventHandler;
