/* B395: IV stands hold IV bags.
 * The game's IV stands (Land_IntravenStand_01_empty_F / _1bag_F / _2bags_F, and anything built on
 * Land_IntravenStand_01_base_F) and the clips of a 550 cord (ACME_IVCarabiner) offer two things in their ACE
 * interaction menu (B433: "there should only be 2 options. Stage IV Bag or Hang IV Bag", 2026-12-09):
 *   "Stage IV Bag"   - opens bag preparation on the stand (fn_ivRigInit.sqf, ACME_ivStand_prepareAction): a bag is
 *                      spiked there, or one of the player's Prepared IV Sets is picked, and goes onto a free hook,
 *                      ready. A staged bag is connected only from a casualty's own transfusion menu: it lists the
 *                      staged bags within reach (fn_ivStandRows.sqf) and fn_hangPreparedSet.sqf connects the picked
 *                      one; once it runs it goes back up on the stand.
 *   "Hang IV Bag"    - the bag the player is holding up (both bags, with one in each hand) goes onto a free hook and
 *                      runs with the same gravity boost as a bag held up by hand (ACME_hang_flowMult).
 * "Take Down Bag" shows only while a hook is in use: one entry per running bag and per staged bag on this stand.
 * The server owns the stand's two hooks (fn_ivStandServer.sqf) and lowers a bag by itself when the casualty is
 * moved out of reach, dies, or the bag runs dry. Every machine draws the hung bag and its line itself
 * (fn_ivStandVisual.sqf, a JIP event per hook). Called from fn_postInit on every machine.
 * The poles can be dragged (ACE dragging, held beside the provider); a pole stands itself upright again where it is
 * put down (its weight is in the base), and the lines of its bags follow it. */
if (!isNil "ACME_ivStand_ready") exitWith {};
ACME_ivStand_ready = true;
[] call ACME_fnc_ivRigInit;

ACME_ivStand_baseClass = "Land_IntravenStand_01_base_F";
// Where a bag hangs on each of the stand's two hooks (stand model space, whose origin is the middle of the stand,
// 0.94 m up; the game's own bags hang at y +-0.13, z 0.77), and its turn there (tubes down, as the game's bags). The stand's own
// decorative bags (animation sources Bag1_Hide / Bag2_Hide) are hidden while ACME uses that hook.
if (isNil "ACME_ivStand_hooks") then {ACME_ivStand_hooks = [[0, 0.13, 0.76], [0, -0.13, 0.76]];};
if (isNil "ACME_ivStand_bagVectors") then {ACME_ivStand_bagVectors = [[0, 1, 0], [0, 0, -1]];};
// B417: how far a casualty may lie from the nearest point of a 550 cord's span for that cord's bags and clips to be
// offered (fn_ivCordReach.sqf). 4 m is what the 3 m of tubing (ACME_hang_lineLength) can reach from a cord at head
// height; it was 3 m (ACME_hang_leash) measured from one clip.
if (isNil "ACME_hang_cordLeash") then {ACME_hang_cordLeash = 4;};

["ACME_ivStandVisual", {_this call ACME_fnc_ivStandVisual}] call CBA_fnc_addEventHandler;
// B397: staged sets (fn_ivStandStage.sqf, fn_ivStandGive.sqf, fn_ivStandStagedVisual.sqf)
["ACME_ivStandStagedVisual", {_this call ACME_fnc_ivStandStagedVisual}] call CBA_fnc_addEventHandler;
["ACME_ivStandIdentify", {
    params ["_stand","_patient","_actor","_part","_line","_expected"];
    if (!local _patient) exitWith {};
    private _rows = (_patient getVariable ["ACM_circulation_IV_Bags",createHashMap]) getOrDefault [_part,[]];
    private _at = _rows findIf {(_x select [0,8]) isEqualTo _expected};
    if (_at < 0) exitWith {["ACME_ivStandMessage",["The bag changed. Select it again."],_actor] call CBA_fnc_targetEvent};
    private _id = [_patient,_part,_at] call ACME_fnc_bagIdentity;
    if (_id != "") then {
        _line set [2,_id];
        ["ACME_ivStandRequest",[_stand,_patient,true,_actor,_part,_line]] call CBA_fnc_serverEvent;
    };
}] call CBA_fnc_addEventHandler;
["ACME_ivStandCut", {_this call ACME_fnc_ivStandTakeLocal}] call CBA_fnc_addEventHandler;
["ACME_ivStandRefresh", {_this call ACME_fnc_inventoryLedgerReconcile}] call CBA_fnc_addEventHandler;
["ACME_ivStandGive", {_this call ACME_fnc_ivStandGive}] call CBA_fnc_addEventHandler;
["ACME_ivStandMessage", {
    params [["_text", "", [""]]];
    if (_text != "") then {[_text, 2] call ace_common_fnc_displayTextStructured;};
}] call CBA_fnc_addEventHandler;

if (isServer) then {
    ACME_ivStand_hung = [];
    ACME_ivStand_takes = createHashMap;
    ACME_ivStand_refunds = createHashMap;
    ["ACME_ivStandRequest", {["request", _this] call ACME_fnc_ivStandServer}] call CBA_fnc_addEventHandler;
    ["ACME_ivStandStaging", {_this call ACME_fnc_ivStandServer}] call CBA_fnc_addEventHandler;
    [{if (ACME_ivStand_hung isNotEqualTo []) then {["tension"] call ACME_fnc_ivStandServer;};}, 0.1] call CBA_fnc_addPerFrameHandler;
    [{["watch", []] call ACME_fnc_ivStandServer}, 1] call CBA_fnc_addPerFrameHandler;
};

// dragging: every machine marks each stand draggable (ACE keeps it local); the lines on this machine follow a
// moving pole; a pole that is put down tilted (a slope, a drop) stands upright again on the machine that owns it.
["Land_IntravenStand_01_base_F", "init", {
    params ["_stand"];
    if (isServer) then {
        {_stand animateSource [_x,1,true]} forEach ["Bag1_Hide","Bag2_Hide"];
    };
    [_stand, true, [0.45, 0.75, 0], 0, true] call ace_dragging_fnc_setDraggable;
}, true, [], true] call CBA_fnc_addClassEventHandler;
["ace_dragging_stoppedDrag", {
    params ["_unit", "_target"];
    if (_target isKindOf "Land_IntravenStand_01_base_F") then {["ACME_ivStandUpright", [_target], _target] call CBA_fnc_targetEvent;};
}] call CBA_fnc_addEventHandler;
["ACME_ivStandUpright", {
    params ["_stand"];
    [{
        params ["_stand"];
        if (isNull _stand || {!isNull attachedTo _stand}) exitWith {};
        _stand setVectorUp [0, 0, 1];  // (ACE itself puts a dropped object back on the ground)
    }, [_stand], 0.3] call CBA_fnc_waitAndExecute;
}] call CBA_fnc_addEventHandler;
if (hasInterface) then {
    // B397: a staged set taken down to be connected goes back up on its stand once it runs into the casualty
    [{
        private _player = call ACME_fnc_controlledProvider;
        if (isNull _player) exitWith {};
        private _pending = _player getVariable ["ACME_ivStand_connect", []];
        if (_pending isEqualTo []) exitWith {};
        _pending params ["_stand", "_patient", "_setId", "_until", ["_connected", []]];
        if (isNull _stand || {isNull _patient} || {!alive _patient} || {CBA_missionTime > _until}) exitWith {_player setVariable ["ACME_ivStand_connect", nil];};
        if (_connected isEqualTo []) exitWith {};
        _connected params ["_part", "_line"];
        if (([_patient, _part, _line] call ACME_fnc_ivRunningBag) isEqualTo []) exitWith {};
        _player setVariable ["ACME_ivStand_connect", nil];
        ["ACME_ivStandRequest", [_stand, _patient, true, _player, _part, _line]] call CBA_fnc_serverEvent;
    }, 1] call CBA_fnc_addPerFrameHandler;
};

if (!hasInterface) exitWith {};
// B433: the held bag goes up at once, with no list to pick from (fn_ivStandHangHeld.sqf)
private _hang = ["ACME_IVStandHang", "Hang IV Bag", "\acm_extended\ui\actions\iv_hang_ca.paa", {
    params ["_target"];
    [_target] call ACME_fnc_ivStandHangHeld;
}, {
    (missionNamespace getVariable ["ACME_sys_hang", true]) && {([_target, _player, "held"] call ACME_fnc_ivStandCandidates) isNotEqualTo []}
}] call ace_interact_menu_fnc_createAction;
// B433: one entry takes down whatever is on the hooks: a running bag (back into the player's gear as a set,
// fn_ivStandTakeLocal.sqf) or a staged bag (back into the gear).
private _down = ["ACME_IVStandDown", "Take Down Bag", "\acm_extended\ui\actions\iv_lower_ca.paa", {}, {
    ([_target, _player, "down"] call ACME_fnc_ivStandCandidates) isNotEqualTo []
        || {((_target getVariable ["ACME_ivStand_staged", [[], []]]) findIf {_x isNotEqualTo []}) >= 0}
}, {
    private _out = ([_target, _player, "down"] call ACME_fnc_ivStandCandidates) apply {
        _x params ["_patient", "_label", "_id", "_part", "_line", "_stamp"];
        [["ACME_IVStandDown_" + _id, _label, "\acm_extended\ui\actions\iv_lower_ca.paa", {
            params ["_target", "_player", "_args"];
            [_target, _args select 0, false, _args select 1,_args select 2,_args select 3] call ACME_fnc_ivStandRequest;
        }, {true}, {}, [_patient, _part,_line,_stamp]] call ace_interact_menu_fnc_createAction, [], _target]
    };
    {
        if (_x isNotEqualTo []) then {
            _out pushBack [["ACME_IVStandUnstage_" + str _forEachIndex, format ["%1 (staged)", _x select 3], "\acm_extended\ui\actions\iv_unstage_ca.paa", {
                params ["_target", "_player", "_args"];
                ["ACME_ivStandStaging", ["unstage", [_target, _args select 0, _player, objNull,_args select 1]]] call CBA_fnc_serverEvent;
            }, {true}, {}, [_forEachIndex,_x param [6,_x select 0]]] call ace_interact_menu_fnc_createAction, [], _target];
        };
    } forEach (_target getVariable ["ACME_ivStand_staged", [[], []]]);
    _out
}] call ace_interact_menu_fnc_createAction;
// B397: staging (fn_ivStandStage.sqf, fn_ivStandGive.sqf, fn_ivStandStagedVisual.sqf). What bag preparation and the
// transfusion menu ask of a stand: a free hook, the player's Prepared IV Sets that fit on it, a set's label.
private _freeHook = {
    params ["_stand"];
    ([_stand] call ACME_fnc_ivStandFreeSlots) isNotEqualTo []
};
missionNamespace setVariable ["ACME_ivStand_freeHookCode", _freeHook];
ACME_ivStand_availableSets = {
    params ["_stand","_player",["_slot",-1]];
    (_player getVariable ["ACME_preparedIVSets",[]]) select {
        private _contents = [_x] call ACME_fnc_ivPreparedContents;
        private _both = count _contents > 1 || {(_contents findIf {_x#0 == "blood"}) >= 0};
        private _free = [_stand,_both] call ACME_fnc_ivStandFreeSlots;
        _free isNotEqualTo [] && {_slot < 0 || {_slot in _free}}
    }
};
private _setLabel = {
    params ["_set"];
    private _label = _set param [6, ""];
    if (_label == "") then {_label = getText (configFile >> "CfgWeapons" >> (_set param [1, ""]) >> "displayName");};
    if (_label == "") then {_label = "IV set";};
    _label
};
missionNamespace setVariable ["ACME_ivStand_setLabelCode", _setLabel];
// A pole: Stage IV Bag, Hang IV Bag, Take Down Bag, and the LifeWarmer Quantum of a staged bag. A clip of a 550 cord
// has its Stage IV Bag and Quantum from fn_ivRigInit.sqf already.
private _classes = ("configName _x isKindOf ['Land_IntravenStand_01_base_F', configFile >> 'CfgVehicles']" configClasses (configFile >> "CfgVehicles")) apply {configName _x};
{
    [_x, 0] call ace_interact_menu_fnc_addMainAction;
    if (_x != "ACME_IVCarabiner") then {
        [_x, 0, ["ACE_MainActions"], ACME_ivStand_prepareAction] call ace_interact_menu_fnc_addActionToClass;
    };
    [_x, 0, ["ACE_MainActions"], _hang] call ace_interact_menu_fnc_addActionToClass;
    [_x, 0, ["ACE_MainActions"], _down] call ace_interact_menu_fnc_addActionToClass;
    if (_x != "ACME_IVCarabiner") then {
        [_x, 0, ["ACE_MainActions"], ACME_ivStand_quantumAction] call ace_interact_menu_fnc_addActionToClass;
    };
} forEach (_classes + ["ACME_IVCarabiner"]);
