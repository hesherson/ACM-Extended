/* B395: IV stands hold IV bags.
 * The game's IV stands (Land_IntravenStand_01_empty_F / _1bag_F / _2bags_F, and anything built on
 * Land_IntravenStand_01_base_F) get two actions in their ACE interaction menu:
 *   "Hang IV bag"    - one entry per casualty within the line's reach (ACME_hang_leash, 3 m) whose IV bag is running:
 *                      the bag goes onto a free hook of the stand and runs with the same gravity boost as a bag held
 *                      up by hand (ACME_hang_flowMult). A provider holding that casualty's bag up hands it over.
 *   "Take down bag"  - one entry per casualty hung on this stand.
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
private _hang = ["ACME_IVStandHang", "Hang IV bag", "\acm_extended\ui\actions\iv_hang_ca.paa", {}, {
    (missionNamespace getVariable ["ACME_sys_hang", true]) && {([_target, _player, "hang"] call ACME_fnc_ivStandCandidates) isNotEqualTo []}
}, {
    ([_target, _player, "hang"] call ACME_fnc_ivStandCandidates) apply {
        _x params ["_patient", "_label", "_id", "_part", "_line"];
        [["ACME_IVStandHang_" + _id, _label, "\acm_extended\ui\actions\iv_hang_ca.paa", {
            params ["_target", "_player", "_args"];
            [_target, _args select 0, true, _args select 1, _args select 2] call ACME_fnc_ivStandRequest;
        }, {true}, {}, [_patient, _part, _line]] call ace_interact_menu_fnc_createAction, [], _target]
    }
}] call ace_interact_menu_fnc_createAction;
private _down = ["ACME_IVStandDown", "Take down bag", "\acm_extended\ui\actions\iv_lower_ca.paa", {}, {
    ([_target, _player, "down"] call ACME_fnc_ivStandCandidates) isNotEqualTo []
}, {
    ([_target, _player, "down"] call ACME_fnc_ivStandCandidates) apply {
        _x params ["_patient", "_label", "_id", "_part", "_line", "_stamp"];
        [["ACME_IVStandDown_" + _id, _label, "\acm_extended\ui\actions\iv_lower_ca.paa", {
            params ["_target", "_player", "_args"];
            [_target, _args select 0, false, _args select 1,_args select 2,_args select 3] call ACME_fnc_ivStandRequest;
        }, {true}, {}, [_patient, _part,_line,_stamp]] call ace_interact_menu_fnc_createAction, [], _target]
    }
}] call ace_interact_menu_fnc_createAction;
// B397: staging. "Stage IV set": one of the player's Prepared IV Sets onto a free hook, ready. "Connect staged set":
// a staged set taken down into the player's gear and the transfusion menu opened on a casualty within the line's
// reach who has an IV or IO; once it runs, it goes back up on the stand. "Take down staged set": back into the gear.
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
private _stage = ["ACME_IVStandStage", "Stage IV set", "\acm_extended\ui\actions\iv_stage_ca.paa", {}, {
    (missionNamespace getVariable ["ACME_sys_hang", true]) && {([_target,_player] call ACME_ivStand_availableSets) isNotEqualTo []}
}, {
    ([_target,_player] call ACME_ivStand_availableSets) apply {
        private _id = _x select 0;
        [["ACME_IVStandStage_" + _id, [_x] call ACME_ivStand_setLabelCode, "\acm_extended\ui\actions\iv_stage_ca.paa", {
            params ["_target", "_player", "_args"];
            [_target, _args select 0] call ACME_fnc_ivStandStage;
        }, {true}, {}, [_id]] call ace_interact_menu_fnc_createAction, [], _target]
    }
}] call ace_interact_menu_fnc_createAction;
private _connect = ["ACME_IVStandConnect", "Connect staged set", "\acm_extended\ui\actions\connect_ca.paa", {}, {
    ((_target getVariable ["ACME_ivStand_staged", [[], []]]) findIf {_x isNotEqualTo []}) >= 0
}, {
    private _stand = _target;
    private _staged = _stand getVariable ["ACME_ivStand_staged", [[], []]];
    private _leash = missionNamespace getVariable ["ACME_hang_leash", 3];
    // B417: on a 550 cord also the casualties near any other part of the cord (fn_ivStandMen.sqf)
    private _patients = ([_stand, _leash] call ACME_fnc_ivStandMen) select {
        _x isNotEqualTo _player && {alive _x} && {isNull objectParent _x}
            && {([_x, "", 0, -1] call ACM_circulation_fnc_hasIV) || {[_x, "", 0] call ACM_circulation_fnc_hasIO}}
    };
    private _out = [];
    {
        if (_x isNotEqualTo []) then {
            private _slot = _forEachIndex;
            private _entry = _x;
            private _kids = _patients apply {
                [["ACME_IVStandConnect_" + str _slot + "_" + netId _x, [_x, false, true] call ace_common_fnc_getName, "\acm_extended\ui\actions\select_patient_ca.paa", {
                    params ["_target", "_player", "_args"];
                    ["ACME_ivStandStaging", ["unstage", [_target, _args select 0, _player, _args select 1,_args select 2]]] call CBA_fnc_serverEvent;
                }, {true}, {}, [_slot, _x,_entry param [6,_entry select 0]]] call ace_interact_menu_fnc_createAction, [], _stand]
            };
            if (_kids isNotEqualTo []) then {
                _out pushBack [["ACME_IVStandConnectSet_" + str _slot, _entry select 3, "\acm_extended\ui\actions\connect_ca.paa", {}, {true}, {}, []] call ace_interact_menu_fnc_createAction, _kids, _stand];
            };
        };
    } forEach _staged;
    _out
}] call ace_interact_menu_fnc_createAction;
private _unstage = ["ACME_IVStandUnstage", "Take down staged set", "\acm_extended\ui\actions\iv_unstage_ca.paa", {}, {
    ((_target getVariable ["ACME_ivStand_staged", [[], []]]) findIf {_x isNotEqualTo []}) >= 0
}, {
    private _out = [];
    {
        if (_x isNotEqualTo []) then {
            _out pushBack [["ACME_IVStandUnstage_" + str _forEachIndex, _x select 3, "\acm_extended\ui\actions\iv_unstage_ca.paa", {
                params ["_target", "_player", "_args"];
                ["ACME_ivStandStaging", ["unstage", [_target, _args select 0, _player, objNull,_args select 1]]] call CBA_fnc_serverEvent;
            }, {true}, {}, [_forEachIndex,_x param [6,_x select 0]]] call ace_interact_menu_fnc_createAction, [], _target];
        };
    } forEach (_target getVariable ["ACME_ivStand_staged", [[], []]]);
    _out
}] call ace_interact_menu_fnc_createAction;
// B398: each of the two top hooks has its own point in the interaction menu, on the hook itself ("the IV poles should
// have options on top hangers to hang a bag on it via ace interaction", 2026-11-23): an empty hook takes one of the
// player's Prepared IV Sets; a hook with a staged set connects it to a casualty in reach or takes it down; a hook with
// a running bag takes that bag down.
private _hookActions = [0, 1] apply {
    private _slot = _x;
    [format ["ACME_IVStandHook%1", _slot + 1], format ["Hook %1", _slot + 1], "\acm_extended\ui\actions\hook_ca.paa", {}, {
        params ["_target", "_player", "_args"];
        private _slot = _args select 0;
        (missionNamespace getVariable ["ACME_sys_hang",true]) && {_slot in (_target getVariable ["ACME_ivStand_hookIndices",[0,1]])}
    }, {
        params ["_target", "_player", "_args"];
        private _slot = _args select 0;
        private _stand = _target;
        private _patient = (_stand getVariable ["ACME_ivStand_slots", [objNull, objNull]]) select _slot;
        private _staged = (_stand getVariable ["ACME_ivStand_staged", [[], []]]) select _slot;
        private _out = [];
        switch (true) do {
            case (!isNull _patient): {
                private _part = (_stand getVariable ["ACME_ivStand_parts", ["", ""]]) select _slot;
                private _bound = (_stand getVariable ["ACME_ivStand_bound",[[],[]]]) select _slot;
                _out pushBack [[format ["ACME_IVStandHookDown_%1", _slot], format ["Take down bag (%1)", [_patient, false, true] call ace_common_fnc_getName], "\acm_extended\ui\actions\iv_lower_ca.paa", {
                    params ["_target", "_player", "_args"];
                    ["ACME_ivStandRequest", [_target, _args select 0, false, _player, _args select 1,_args select 2,_args select 3]] call CBA_fnc_serverEvent;
                }, {true}, {}, [_patient, _part,_bound param [2,[]],_bound param [0,""]]] call ace_interact_menu_fnc_createAction, [], _stand];
            };
            case (_staged isNotEqualTo []): {
                private _leash = missionNamespace getVariable ["ACME_hang_leash", 3];
                {
                    _out pushBack [[format ["ACME_IVStandHookConnect_%1_%2", _slot, netId _x], "Connect to " + ([_x, false, true] call ace_common_fnc_getName), "\acm_extended\ui\actions\select_patient_ca.paa", {
                        params ["_target", "_player", "_args"];
                        ["ACME_ivStandStaging", ["unstage", [_target, _args select 0, _player, _args select 1,_args select 2]]] call CBA_fnc_serverEvent;
                    }, {true}, {}, [_slot, _x,_staged param [6,_staged select 0]]] call ace_interact_menu_fnc_createAction, [], _stand];
                } forEach (([_stand, _leash] call ACME_fnc_ivStandMen) select {
                    _x isNotEqualTo _player && {alive _x} && {isNull objectParent _x}
                        && {([_x, "", 0, -1] call ACM_circulation_fnc_hasIV) || {[_x, "", 0] call ACM_circulation_fnc_hasIO}}
                });
                _out pushBack [[format ["ACME_IVStandHookUnstage_%1", _slot], "Take down " + (_staged select 3), "\acm_extended\ui\actions\iv_unstage_ca.paa", {
                    params ["_target", "_player", "_args"];
                    ["ACME_ivStandStaging", ["unstage", [_target, _args select 0, _player, objNull,_args select 1]]] call CBA_fnc_serverEvent;
                }, {true}, {}, [_slot,_staged param [6,_staged select 0]]] call ace_interact_menu_fnc_createAction, [], _stand];
            };
            default {
                _out pushBack [[format ["ACME_IVStandHookPrep_%1",_slot],"Set up IV bag","\acm_extended\ui\actions\iv_prepare_ca.paa",{
                    params ["_stand","_medic","_args"];
                    [_medic,_stand,"leftarm",[],[],_args#0] call ACM_circulation_fnc_openTransfusionMenu;
                },{!dialog},{},[_slot]] call ace_interact_menu_fnc_createAction,[],_stand];
                {
                    private _id = _x select 0;
                    _out pushBack [[format ["ACME_IVStandHookHang_%1_%2", _slot, _id], "Hang " + ([_x] call ACME_ivStand_setLabelCode), "\acm_extended\ui\actions\iv_hang_ca.paa", {
                        params ["_target", "_player", "_args"];
                        [_target, _args select 0, _args select 1] call ACME_fnc_ivStandStage;
                    }, {true}, {}, [_id, _slot]] call ace_interact_menu_fnc_createAction, [], _stand];
                } forEach ([_stand,_player,_slot] call ACME_ivStand_availableSets);
            };
        };
        _out
    }, [_slot], compile format ["(ACME_ivStand_hooks select %1) vectorAdd [0, 0, 0.06]", _slot], 2.5] call ace_interact_menu_fnc_createAction
};
ACME_ivStand_hookActions = _hookActions;
private _classes = ("configName _x isKindOf ['Land_IntravenStand_01_base_F', configFile >> 'CfgVehicles']" configClasses (configFile >> "CfgVehicles")) apply {configName _x};
{
    [_x, 0] call ace_interact_menu_fnc_addMainAction;
    [_x, 0, ["ACE_MainActions"], _hang] call ace_interact_menu_fnc_addActionToClass;
    [_x, 0, ["ACE_MainActions"], _down] call ace_interact_menu_fnc_addActionToClass;
    if (_x != "ACME_IVCarabiner") then {
        [_x, 0, ["ACE_MainActions"], ACME_ivStand_prepareAction] call ace_interact_menu_fnc_addActionToClass;
        [_x, 0, ["ACE_MainActions"], ACME_ivStand_quantumAction] call ace_interact_menu_fnc_addActionToClass;
        [_x, 0, ["ACE_MainActions"], _stage] call ace_interact_menu_fnc_addActionToClass;
    };
    [_x, 0, ["ACE_MainActions"], _connect] call ace_interact_menu_fnc_addActionToClass;
    [_x, 0, ["ACE_MainActions"], _unstage] call ace_interact_menu_fnc_addActionToClass;
    private _class = _x;
    {[_class, 0, [], _x] call ace_interact_menu_fnc_addActionToClass;} forEach (if (_class == "ACME_IVCarabiner") then {[]} else {_hookActions});
} forEach (_classes + ["ACME_IVCarabiner"]);
