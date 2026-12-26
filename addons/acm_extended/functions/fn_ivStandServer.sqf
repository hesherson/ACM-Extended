/* B395: the server side of IV stands (fn_ivStandInit.sqf).
 * "request" [stand, casualty, attach, requester, limb]: hang that limb's running bag on a free hook, or take it down.
 * "watch" []: every second, take down bags whose casualty died, was moved (or whose stand was dragged) out of the
 *             line's reach, or whose bag ran dry, and keep the casualty's gravity boost (ACME_hang_flowMult) up while
 *             a bag of theirs hangs.
 * "moving" [casualty, kind]: he starts to be moved (acme_sked_fnc_moveStart): whoever is beside him hears of a bag that
 *             still hangs on something that does not come along.
 * A stand has two hooks, one each side of the pole: stand variables ACME_ivStand_slots [casualty or objNull, x2] and
 * ACME_ivStand_parts [limb or "", x2] (public). A casualty may have a bag on each hook (two limbs). The server's
 * list ACME_ivStand_hung [[stand, hook, casualty, jip, limb], ...] still knows a casualty after its stand is gone.
 * The casualty: ACME_hang_Stand (a stand holding one of its bags, public), ACME_hang_StandParts (its hung limbs,
 * public) and ACME_hang_flowMult, the same boost a held bag gives (fn_hangBagClaimLocal.sqf keeps it while a stand
 * holds a bag). */
if (!isServer) exitWith {};
params ["_mode", ["_args", []]];
private _boost = ((missionNamespace getVariable ["ACME_hang_flowMult", 1.75]) max 1) min 5;
private _leash = missionNamespace getVariable ["ACME_hang_leash", 3];
private _sources = ["Bag1_Hide", "Bag2_Hide"];

// Match both ends to the same litter even when its patient is attached
// directly to the cabin, carrier seat or person carrying the frame.
private _onBoard = {
    private _frame = _patient getVariable ["acme_sked_litter",objNull];
    !isNull _frame && {!isNull _stand} && {(_frame getVariable ["acme_talon_pole",objNull]) isEqualTo _stand}
        && {(_frame getVariable ["acme_sked_patient",objNull]) isEqualTo _patient}
        && {isNull objectParent _patient || {objectParent _patient isEqualTo (_frame getVariable ["acme_sked_inVehicle",objNull])}}
};
private _fnc_patientState = {
    // the casualty's own record of its hung limbs, from the server list
    params ["_patient"];
    if (isNull _patient) exitWith {};
    private _mine = ACME_ivStand_hung select {(_x select 2) isEqualTo _patient};
    _patient setVariable ["ACME_hang_StandParts", _mine apply {_x select 4}, true];
    if (_mine isEqualTo []) then {
        _patient setVariable ["ACME_hang_Stand", objNull, true];
        private _holder = _patient getVariable ["ACME_hang_Medic", objNull];
        if (isNull _holder || {!alive _holder} || {!(_holder getVariable ["ACME_hang_Active", false])}) then {
            _patient setVariable ["ACME_hang_flowMult", 1, true];
        };
    } else {
        _patient setVariable ["ACME_hang_Stand", (_mine select 0) select 0, true];
        if ((_patient getVariable ["ACME_hang_flowMult", 1]) != _boost) then {_patient setVariable ["ACME_hang_flowMult", _boost, true];};
    };
};

private _fnc_clear = {
    params ["_stand", "_slot", "_patient", "_why", ["_jip", ""]];
    ACME_ivStand_hung = ACME_ivStand_hung select {!((_x select 0) isEqualTo _stand && {(_x select 1) == _slot})};
    if (!isNull _stand) then {
        private _slots = +(_stand getVariable ["ACME_ivStand_slots", [objNull, objNull]]);
        private _parts = +(_stand getVariable ["ACME_ivStand_parts", ["", ""]]);
        [_stand,false,false,_slot] call ACME_fnc_ivRigPair;
        _slots set [_slot, objNull];
        _parts set [_slot, ""];
        private _bound = +(_stand getVariable ["ACME_ivStand_bound",[[],[]]]);
        _bound set [_slot,[]];
        _stand setVariable ["ACME_ivStand_bound",_bound,true];
        _stand setVariable ["ACME_ivStand_slots", _slots, true];
        _stand setVariable ["ACME_ivStand_parts", _parts, true];
        // the stand's own decorative bag comes back as it was
        private _phases = _stand getVariable ["ACME_ivStand_decor", []];
        if ((count _phases) > _slot) then {_stand animateSource [_sources select _slot, _phases select _slot, true];};
    };
    [_patient] call _fnc_patientState;
    ["ACME_ivStandVisual", [_stand, _slot, objNull, false, _jip]] call CBA_fnc_globalEvent;
    if (_jip != "") then {[_jip] call CBA_fnc_removeGlobalEventJIP;};
    if (_why != "" && {call ACME_fnc_debugEnabled}) then {diag_log text format ["[ACME] IV stand: bag of %1 taken down (%2)", name _patient, _why];};
};

private _gear = {params ["_actor"]; [uniformContainer _actor,vestContainer _actor,backpackContainer _actor] isNotEqualTo [objNull,objNull,objNull]};
private _noGear = "Equip a uniform, vest or backpack to take the set. It remains on the pole.";
private _message = {params ["_actor","_text"]; ["ACME_ivStandMessage",[_text],_actor] call CBA_fnc_targetEvent;};
private _custody = {
    params ["_token","_record","_owner"];
    _record set [3,_owner];
    _record set [9,true];
    _record set [6,(_record select 6) + 1];
    missionNamespace setVariable [format ["ACME_inventoryToken_%1",_token],_record,true];
};
// One JIP entry per hook describes the bag, its companion and its fitted device.
private _showStaged = {
    params ["_stand","_slot","_entry","_set"];
    private _parts = [_set] call ACME_fnc_ivPreparedContents;
    private _primary = _parts param [0,[_entry#4,_entry#5]];
    private _branch = (_parts param [1,[]]) select [0,2];
    private _jip = format ["ACME_ivStandStaged_%1_%2", netId _stand, _slot];
    ["ACME_ivStandStagedVisual", [_stand,_slot,true,_primary#0,_primary#1,_branch,(_set param [14,""]) != ""], _jip] call CBA_fnc_globalEventJIP;
};
private _stage = {
    params ["_stand","_slot","_class","_token","_setId","_label","_fluid","_volume","_stamp"];
    private _staged = +(_stand getVariable ["ACME_ivStand_staged",[[],[]]]);
    private _holder = _stand getVariable ["ACME_ivStand_holder", objNull];
    if (isNull _holder) then {
        _holder = createVehicle ["GroundWeaponHolder_Scripted", getPosATL _stand, [], 0, "CAN_COLLIDE"];
        _holder attachTo [_stand, [0,0,[-.9,-.25] select (getNumber (configOf _stand >> "ACME_litterStand") == 1)]];
        _holder hideObjectGlobal true;
        _holder lockInventory true;
        _holder setVariable ["ACME_ivStand_holderOf", _stand, true];
        _stand setVariable ["ACME_ivStand_holder", _holder, true];
        ACME_ivStand_holders = (missionNamespace getVariable ["ACME_ivStand_holders", []]) + [_holder];
    };
    _holder addMagazineAmmoCargo [_class, 1, _token];
    _staged set [_slot, [_setId, _class, _token, _label, _fluid, _volume, _stamp]];
    _stand setVariable ["ACME_ivStand_staged", _staged, true];
    if ((_stand getVariable ["ACME_ivStand_decor", []]) isEqualTo []) then {
        _stand setVariable ["ACME_ivStand_decor", _sources apply {_stand animationSourcePhase _x}];
    };
    _stand animateSource [_sources select _slot, 1, true];
    private _record = missionNamespace getVariable format ["ACME_inventoryToken_%1",_token];
    [_stand,_slot,_staged#_slot,(_record#2)#1] call _showStaged;
    [_token,_record,_holder] call _custody;
};
switch (_mode) do {
    case "removeMast": {
        // Return staged sets through the existing ledger. Lower running
        // bags without disconnecting the patient's line or crediting gear.
        _args params ["_stand","_actor"];
        if (isNull _stand || {getNumber (configOf _stand >> "ACME_litterStand") != 1}
            || {isNull _actor} || {!alive _actor}) exitWith {false};
        // The dispatch already checked reach to the frame. Only require
        // separate reach to the hook when taking equipment from it.
        if ((_stand getVariable ["ACME_ivStand_staged",[[],[]]]) isNotEqualTo [[],[]]
            && {!([_actor,_stand] call ACME_fnc_ivStandInReach)}) exitWith {
            [_actor,"Move closer to the pole to retrieve the staged IV set."] call _message;
            false
        };
        private _running = ACME_ivStand_hung select {(_x#0) isEqualTo _stand};
        if (_running findIf {(_x#3) in ACME_ivStand_takes} >= 0) exitWith {
            [_actor,"Finish taking down the IV bag first."] call _message;
            false
        };
        {
            if (_x isNotEqualTo []) then {
                ["unstage",[_stand,_forEachIndex,_actor,objNull,_x param [6,_x#0]]] call ACME_fnc_ivStandServer;
            };
        } forEach +(_stand getVariable ["ACME_ivStand_staged",[[],[]]]);
        if ((_stand getVariable ["ACME_ivStand_staged",[[],[]]]) isNotEqualTo [[],[]]) exitWith {false};
        {[_stand,_x#1,_x#2,"mast detached",_x#3] call _fnc_clear} forEach _running;
        true
    };
    case "tension": {
        {
            _x params ["_stand", "_slot", "_patient", "_jip", ["_hungPart", ""], ["_hungLine", []]];
            private _draw = ACME_ivStand_local getOrDefault [_jip, []];
            private _outlet = _draw param [2, objNull];
            // Parent changes propagate independently. A frame carrying both
            // ends cannot stretch the tubing by translating or rotating.
            if (call _onBoard) then {
                if (!isNull _outlet) then {_outlet setVariable ["ACME_ivTautSince",nil]};
                continue
            };
            private _span = [_draw param [1,objNull], _outlet, _draw param [3,objNull]] call ACME_fnc_ivLineSpan;
            if ([_outlet, _span select 0, _span select 1, CBA_missionTime] call ACME_fnc_ivLinePulled && {!(_jip in ACME_ivStand_takes)}) then {
                // v1.4.1.2: the snapped line pulls out the field IV only, or the whole IV without one (fn_ivLineSnap.sqf).
                // Leftover fluid of a pulled IV goes to the nearest player at the casualty, as it would on a hand pull.
                private _near = allPlayers select {alive _x && {_x != _patient} && {_x distance _patient < 6}};
                private _receiver = if (_near isEqualTo []) then {objNull} else {
                    ([_near, [], {_x distance _patient}, "ASCEND"] call BIS_fnc_sortBy) select 0
                };
                private _snapped = ["send", _patient, _hungPart, _hungLine, _receiver] call ACME_fnc_ivLineSnap;
                [_stand, _slot, _patient, "out of the line's reach", _jip] call _fnc_clear;
                private _text = ["The IV line pulled free of the stand.", "The " + _snapped] select (_snapped != "IV line pulled free.");
                {["ACME_ivStandMessage", [_text], _x] call CBA_fnc_targetEvent;}
                    forEach (allPlayers select {_x distance _stand < 6 || {_x distance _patient < 6}});
            };
        } forEach +ACME_ivStand_hung;
    };
    case "moving": {
        // B451: the line snaps and pulls out the IV when he is taken too far from the bag, and whoever moves him is mostly
        // not the medic who hung it. Into a vehicle the bag just comes down. A transfer leaves his Talon and its pole behind.
        _args params [["_patient", objNull, [objNull]], ["_kind", "", [""]]];
        if (isNull _patient || {_kind == "vehicle"}) exitWith {};
        private _at = ACME_ivStand_hung findIf {(_x select 2) isEqualTo _patient && {private _stand = _x select 0; !isNull _stand && {_kind == "transfer" || {!(call _onBoard)}}}};
        if (_at < 0) exitWith {};
        private _on = ["stand","cord"] select (((ACME_ivStand_hung select _at) select 0) isKindOf "ACME_IVCarabiner");
        {[_x,format ["IV bag still on the %1: take it down before you move him.",_on]] call _message;}
            forEach (allPlayers select {alive _x && {_x isNotEqualTo _patient} && {_x distance _patient <= 3}});
    };
    case "request": {
        _args params [["_stand", objNull, [objNull]], ["_patient", objNull, [objNull]], ["_attach", true, [true]],
            ["_requester", objNull, [objNull]], ["_part", "", [""]], ["_line", [], [[]]], ["_expected",""], ["_again",false,[false]]];
        private _say = {
            if (!isNull _requester) then {["ACME_ivStandMessage", [_this], _requester] call CBA_fnc_targetEvent;};
            if (call ACME_fnc_debugEnabled) then {diag_log text format ["[ACME] IV stand request: %1", _this];};
        };
        // (_again: the server hangs a bag on his Talon's pole again after a ride in a seat, acme_sked_fnc_srvRestore. Nobody
        // asked for it, so nobody hears of it when the bag has run dry or was changed meanwhile.)
        if (isNull _stand || {isNull _patient} || {!_again && {isNull _requester || {!alive _requester} || {!([_requester,_stand] call ACME_fnc_ivStandInReach)}}}) exitWith {};
        _part = toLowerANSI _part;
        if (!_attach) exitWith {
            private _i = ACME_ivStand_hung findIf {(_x select 0) isEqualTo _stand && {(_x select 2) isEqualTo _patient} && {_part == "" || {(_x select 4) == _part}}};
            if (_i < 0) exitWith {};
            (ACME_ivStand_hung select _i) params ["","_slot","","_jip","_part","_boundLine"];
            if (_jip != _expected || {_line isNotEqualTo _boundLine} || {_jip in ACME_ivStand_takes}) exitWith {};
            if !([_requester] call _gear) exitWith {_noGear call _say};
            private _token = [] call ACME_fnc_inventoryLedgerNextToken;
            if (_token == 0) exitWith {"Inventory identities are exhausted. The set remains on its hook." call _say};
            private _args = [_stand,_slot,_patient,_requester,_part,_line,_jip,_token,[_patient] call ACME_fnc_clinicalEpoch];
            _stand setVariable [format ["ACME_poleGrant_%1",_slot],[_jip,_token,_requester],true];
            ACME_ivStand_takes set [_jip,_args];
            ["ACME_ivStandCut",_args,_patient] call CBA_fnc_targetEvent;
        };
        if !(missionNamespace getVariable ["ACME_sys_hang", true]) exitWith {};
        if (!alive _patient) exitWith {};
        // (the watch below would take it down again at once)
        if (!isNull ([_patient] call ACME_fnc_patientVehicle) && {!(call _onBoard)}) exitWith {"The casualty is in a vehicle. Hold the bag up by hand." call _say;};
        if (_part == "") then {
            // the first running limb not already hung
            {
                if (_part == "" && {!(toLowerANSI _x in (_patient getVariable ["ACME_hang_StandParts", []]))} && {[_patient, _x] call ACME_fnc_ivStandFlowing}) then {_part = toLowerANSI _x;};
            } forEach keys (_patient getVariable ["ACM_circulation_IV_Bags", createHashMap]);
        };
        if (_part == "") exitWith {"No running IV bag to hang." call _say;};
        if ((ACME_ivStand_hung findIf {(_x select 2) isEqualTo _patient && {(_x select 4) == _part}}) >= 0) exitWith {"That bag is already on an IV stand." call _say;};
        private _match = [_patient, _part, _line] call ACME_fnc_ivRunningBag;
        if (_match isEqualTo []) exitWith {"No running IV bag to hang." call _say;};
        private _holder = _patient getVariable ["ACME_hang_Medic", objNull];
        if (!isNull _holder && {_holder isNotEqualTo _requester} && {alive _holder} && {_holder getVariable ["ACME_hang_Active", false]}) exitWith {
            "Someone is holding that bag up." call _say;
        };
        // B417: a 550 cord is one thing to hang on. The bag goes on the clip that was asked for when its line
        // reaches from there, otherwise on the free clip of that cord that needs the least line (fn_ivCordClip.sqf).
        _stand = [_stand, _patient, _part, (_match select 1) param [3, -1], (_match select 1) param [4, true], _requester] call ACME_fnc_ivCordClip;
        // the bag art: that limb's running bag, its fluid and size, as for a bag held up by hand
        private _row = _match select 1;
        _line = [_row param [3, -1], _row param [4, true], _row param [8, ""]];
        if ((_line select 2) == "") exitWith {
            // Acquire identity on the patient owner before publishing a hook.
            ["ACME_ivStandIdentify",[_stand,_patient,_requester,_part,_line,_row select [0,8]],_patient] call CBA_fnc_targetEvent;
        };
        private _volume = _row param [6, _row select 1];
        private _fluid = [_patient, _part, _line select 0, _row] call ACME_fnc_hangBagFluidType;
        private _paired = ([_patient,_part,_line] call ACME_fnc_ivCompanionBag) isNotEqualTo [];
        private _wholePole = _paired || {_fluid == "blood" && {_stand isKindOf "Land_IntravenStand_01_base_F"}};
        private _slot = ([_stand,_wholePole] call ACME_fnc_ivStandFreeSlots) param [0,-1];
        if (_slot < 0) exitWith {"There are not enough free hooks for this set." call _say};
        private _slots = _stand getVariable ["ACME_ivStand_slots", [objNull, objNull]];
        ([_fluid,_volume] call ACME_fnc_ivBagAppearance) params ["_modelClass","_tex","_vol"];
        private _ropeClass = switch (_fluid) do {
            case "propofol": {"ACME_IVLine_Rope_Propofol"};
            case "blood": {"ACME_IVLine_Rope_Blood"};
            case "plasma": {"ACME_IVLine_Rope_Plasma"};
            default {missionNamespace getVariable ["ACME_hang_ropeClass", "ACME_IVLine_Rope"]};
        };

        ACME_ivStand_counter = (missionNamespace getVariable ["ACME_ivStand_counter", 0]) + 1;
        private _jip = format ["ACME_ivStand_%1", ACME_ivStand_counter];
        private _visual = [_stand, _slot, _patient, true, _jip, _modelClass, _tex, _ropeClass, _vol, _part, _line select 0, _line select 1, missionNamespace getVariable ["ACME_hang_lineLength",3], _line select 2];
        _visual call ACME_fnc_ivStandVisual;
        private _draw = ACME_ivStand_local getOrDefault [_jip, []];
        private _span = [_draw param [1,objNull], _draw param [2,objNull], _draw param [3,objNull]] call ACME_fnc_ivLineSpan;
        if ((_span select 1) <= 0 || {(_span select 0) > (_span select 1)}) exitWith {
            [_stand, _slot, _patient, false, _jip] call ACME_fnc_ivStandVisual;
            "The line doesn't reach that stand." call _say;
        };
        if (_wholePole && {!([_stand,true,false,_slot] call ACME_fnc_ivRigPair)}) exitWith {
            [_stand,_slot,_patient,false,_jip] call ACME_fnc_ivStandVisual;
            "A Y set needs two adjacent free cord hooks." call _say;
        };
        _visual set [12,_span select 1];
        _slots = +_slots;
        _slots set [_slot, _patient];
        _stand setVariable ["ACME_ivStand_slots", _slots, true];
        private _parts = +(_stand getVariable ["ACME_ivStand_parts", ["", ""]]);
        _parts set [_slot, _part];
        _stand setVariable ["ACME_ivStand_parts", _parts, true];
        if ((_stand getVariable ["ACME_ivStand_decor", []]) isEqualTo []) then {
            _stand setVariable ["ACME_ivStand_decor", _sources apply {_stand animationSourcePhase _x}];
        };
        _stand animateSource [_sources select _slot, 1, true];
        private _bound = +(_stand getVariable ["ACME_ivStand_bound",[[],[]]]);
        _bound set [_slot,[_jip,_part,_line]];
        _stand setVariable ["ACME_ivStand_bound",_bound,true];
        ACME_ivStand_hung pushBack [_stand, _slot, _patient, _jip, _part, _line];
        [_patient] call _fnc_patientState;
        ["ACME_ivStandVisual", _visual, _jip] call CBA_fnc_globalEventJIP;
        "Bag hung on the IV stand." call _say;
        if (!isNull _requester) then {
            [_patient, "activity", "%1 hung an IV bag on a stand", [[_requester, false, true] call ace_common_fnc_getName]] call ace_medical_treatment_fnc_addToLog;
        };
    };
    // B397: staged sets. A stand keeps them in a hidden, locked holder (ACME_ivStand_holder), as magazines with their
    // ledger tokens, and on its hooks: ACME_ivStand_staged [[set id, magazine, token, label, fluid, volume] or [], x2]
    // (public). The holder goes with the stand; when the stand is gone its sets lie on the ground there.
    case "quantum": {
        _args params ["_stand","_medic","_stamp","_revision","_install",["_slot",0]];
        private _pole = _stand isKindOf "Land_IntravenStand_01_base_F";
        if (!(_slot in [0,1]) || {!_pole && {!(_stand isKindOf "ACME_IVCarabiner") || {_slot != 0} || {isNull (_stand getVariable ["ACME_ivRigRoot",objNull])}}}
            || {!alive _medic} || {_medic getVariable ["ACE_isUnconscious",false]}
            || {_medic getVariable ["ACME_persistenceFrozen",false]} || {!([_medic,_stand] call ACME_fnc_ivStandInReach)}) exitWith {};
        private _entry = (_stand getVariable ["ACME_ivStand_staged",[[],[]]])#_slot;
        if (_entry isEqualTo [] || {_entry#6 != _stamp}) exitWith {};
        private _token = _entry#2;
        private _holder = _stand getVariable ["ACME_ivStand_holder",objNull];
        private _recordKey = format ["ACME_inventoryToken_%1",_token];
        private _record = +(missionNamespace getVariable [_recordKey,[]]);
        if (count _record < 9 || {_record#6 != _revision} || {_record#3 != _holder}
            || {_record#5 != "held"} || {!([_entry#1,_token] in magazinesAmmoCargo _holder)}) exitWith {};
        private _payload = +(_record#2);
        private _set = +(_payload#1);
        if !([_set] call ACME_ivRigQuantumCompatible) exitWith {};
        if (((_set param [14,""]) != "") == _install) exitWith {};
        private _class = "ACME_BloodWarmer";
        private _worn = [uniformContainer _medic,vestContainer _medic,backpackContainer _medic] select {!isNull _x};
        private _index = _worn findIf {if (_install) then {_class in itemCargo _x} else {_x canAdd [_class,1]}};
        if (_index < 0) exitWith {[_medic,["Make room for the Quantum first.","Carry a LifeWarmer Quantum to fit it."] select _install] call _message};
        private _container = _worn#_index;
        private _before = {_x == _class} count itemCargo _container;
        private _change = [1,-1] select _install;
        _container addItemCargoGlobal [_class,_change];
        if (({_x == _class} count itemCargo _container) != _before + _change) exitWith {[_medic,"Could not move the Quantum."] call _message};
        // Keep the device with the certified set, including transfers between medics.
        private _defaults = [false,"yset",0,0,[],[],[]];
        while {count _set < 14} do {_set pushBack (_defaults param [count _set-7,[]])};
        _set set [14,["",format ["cordQuantum:%1:%2:%3",_token,_stamp,_revision]] select _install];
        _payload set [1,_set];
        _record set [2,_payload];
        [_token,_record,_holder] call _custody;
        [_stand,_slot,_entry,_set] call _showStaged;
        [_medic,["Quantum returned to your gear.","Quantum fitted to the staged set."] select _install] call _message;
    };
    case "stage": {
        _args params [["_stand", objNull, [objNull]], ["_medic", objNull, [objNull]], ["_class", ""], ["_token", -1],
            ["_setId", ""], ["_label", ""], ["_fluid", "fluid"], ["_volume", 500], ["_hook", -1], ["_revision",-1]];
        if (isNull _medic || {_class == ""} || {_token < 0}) exitWith {};
        private _record = missionNamespace getVariable [format ["ACME_inventoryToken_%1",_token],[]];
        if (count _record < 9 || {(_record select 0) != "prepared"} || {(_record select 1) != _setId}
            || {(_record select 3) isNotEqualTo _medic} || {(_record select 5) != "held"}
            || {(_record select 6) != _revision} || {(_record select 8) != _class}) exitWith {};
        private _back = {
            // The requester removed the token locally before sending. Wait for
            // that debit to replicate before crediting a refused placement.
            [_token,_record,_medic] call _custody;
            ACME_ivStand_refunds set [_token,[_medic,_class,_token,_setId]];
            [_medic,_this] call _message;
        };
        if (isNull _stand || {!(_stand isKindOf "Land_IntravenStand_01_base_F" || {_stand isKindOf "ACME_IVCarabiner"})}
            || {!([_medic,_stand] call ACME_fnc_ivStandInReach)} || {!alive _medic} || {_medic getVariable ["ACME_persistenceFrozen",false]}) exitWith {
            "The stand is no longer available. Returning the set to your gear." call _back
        };
        private _set = (_record select 2) param [1,[]];
        private _contents = [_set] call ACME_fnc_ivPreparedContents;
        private _paired = count _contents > 1;
        private _wholePole = _paired || {_stand isKindOf "Land_IntravenStand_01_base_F" && {(_contents findIf {_x#0 == "blood"}) >= 0}};
        private _free = [_stand,_wholePole] call ACME_fnc_ivStandFreeSlots;
        private _slot = if (_hook == -1) then {_free param [0,-1]} else {_hook};
        if !(_slot in _free) exitWith {"There are not enough free hooks for this set. Returning it to your gear." call _back};
        if (_wholePole && {!([_stand,true,false,_slot] call ACME_fnc_ivRigPair)}) exitWith {
            "This set needs two free hooks. Returning it to your gear." call _back
        };
        private _stamp = format ["stage:%1:%2",_token,_revision];
        [_stand,_slot,_class,_token,_setId,_label,_fluid,_volume,_stamp] call _stage;
        ["ACME_ivStandRefresh",[_medic],_medic] call CBA_fnc_targetEvent;
        ["ACME_ivStandMessage", ["Set staged on the IV stand."], _medic] call CBA_fnc_targetEvent;
    };
    case "cutResult": {
        _args params ["_stamp","_token","_cut"];
        private _pending = ACME_ivStand_takes getOrDefault [_stamp,[]];
        if ((_pending param [7,-1]) == _token) then {_pending set [9,_cut];};
    };
    case "replace": {
        // A rejected connection or ledger adoption has already funded a return.
        // A client with no room asks the server for this exact recorded token.
        _args params ["_actor","_token","_request"];
        private _key = format ["ACME_inventoryToken_%1",_token];
        private _record = missionNamespace getVariable [_key,[]];
        if (isNull _actor || {(_record param [9,false]) isNotEqualTo true} || {(_record select 3) isNotEqualTo _actor}
            || {(_record select 4) != _request} || {(_record select 5) != "held"}
            || {(_record param [10,""]) == _request}) exitWith {};
        private _escrow = (_actor getVariable ["ACME_inventoryEscrow",createHashMap]) getOrDefault [_request,[]];
        if ((_escrow param [0,-1]) != _token) exitWith {};
        if ([_actor,_record select 8,_token] call ACME_fnc_ivStandPlace) then {
            _record set [10,_request];
            missionNamespace setVariable [_key,_record,true];
        };
    };
    case "unstage": {
        // [stand, hook, provider, casualty to connect it to or objNull]: the set goes back into the provider's gear
        _args params [["_stand", objNull, [objNull]], ["_slot", -1], ["_medic", objNull, [objNull]], ["_patient", objNull, [objNull]], ["_expected",""], ["_route",[]]];
        if (isNull _stand || {isNull _medic} || {!(_slot in (_stand getVariable ["ACME_ivStand_hookIndices",[0,1]]))}) exitWith {};
        private _staged = +(_stand getVariable ["ACME_ivStand_staged", [[], []]]);
        private _entry = _staged select _slot;
        if (_entry isEqualTo [] || {_expected != (_entry param [6,_entry select 0])} || {!alive _medic}
            || {!([_medic,_stand] call ACME_fnc_ivStandInReach)} || {_medic getVariable ["ACME_persistenceFrozen",false]}
            || {!isNull _patient && {_stand distance _patient > _leash} && {!([_stand,_patient] call ACME_fnc_ivCordReach)}}) exitWith {};
        _entry params ["_setId", "_class", "_token"];
        private _holder = _stand getVariable ["ACME_ivStand_holder", objNull];
        private _cargo = if (isNull _holder) then {[]} else {magazinesAmmoCargo _holder};
        private _i = _cargo findIf {(_x select 0) == _class && {(_x select 1) == _token}};
        if (_i < 0) exitWith {
            // (gone from the holder: drop the stale hook entry)
            [_stand,false,false,_slot] call ACME_fnc_ivRigPair;
            _staged set [_slot, []];
            _stand setVariable ["ACME_ivStand_staged", _staged, true];
            ["ACME_ivStandStagedVisual", [_stand, _slot, false], format ["ACME_ivStandStaged_%1_%2", netId _stand, _slot]] call CBA_fnc_globalEventJIP;
        };
        private _record = missionNamespace getVariable [format ["ACME_inventoryToken_%1",_token],[]];
        if (count _record < 9 || {(_record select 1) != _setId} || {(_record select 5) != "held"}) exitWith {};
        if !([_medic,_class,_token] call ACME_fnc_ivStandPlace) exitWith {[_medic,_noGear] call _message};
        _cargo deleteAt _i;
        clearMagazineCargoGlobal _holder;
        {_holder addMagazineAmmoCargo [_x select 0, 1, _x select 1];} forEach _cargo;
        [_stand,false,false,_slot] call ACME_fnc_ivRigPair;
            _staged set [_slot, []];
        _stand setVariable ["ACME_ivStand_staged", _staged, true];
        private _phases = _stand getVariable ["ACME_ivStand_decor", []];
        if ((count _phases) > _slot && {isNull ((_stand getVariable ["ACME_ivStand_slots", [objNull, objNull]]) select _slot)}) then {
            _stand animateSource [_sources select _slot, _phases select _slot, true];
        };
        ["ACME_ivStandStagedVisual", [_stand, _slot, false], format ["ACME_ivStandStaged_%1_%2", netId _stand, _slot]] call CBA_fnc_globalEventJIP;
        [_token,_record,_medic] call _custody;
        ["ACME_ivStandGive", [_medic, _patient, _stand, _setId, _route], _medic] call CBA_fnc_targetEvent;
    };
    case "watch": {
        {
            _y params ["_actor","_class","_token","_sid"];
            if (isNull _actor) then {continue};
            if ((([_actor,"prepared"] call ACME_fnc_inventoryLedgerNative) findIf {(_x select 0) == _token}) >= 0) then {continue};
            if ([_actor,_class,_token] call ACME_fnc_ivStandPlace) then {
                ACME_ivStand_refunds deleteAt _token;
                ["ACME_ivStandGive",[_actor,objNull,objNull,_sid,[]],_actor] call CBA_fnc_targetEvent;
            };
        } forEach +ACME_ivStand_refunds;
        {
            private _request = ACME_ivStand_takes get _x;
            _request params ["_stand","_slot","_patient","_actor","_part","_line","_stamp","_token"];
            private _receipt = "ACME_poleCut_" + str _token;
            private _cut = _request param [9,_patient getVariable [_receipt,[]]];
            if (_cut isEqualTo [] && {!isNull _patient}) then {
                ["ACME_ivStandCut",_request,_patient] call CBA_fnc_targetEvent;
                continue;
            };
            if (_cut param [0,false]) then {
                private _set = _cut select 1;
                private _sid = _set select 0;
                private _payload = [_sid,_set,[]];
                private _class = ["prepared",_payload,_token] call ACME_fnc_inventoryLedgerClass;
                if (_class == "") then {_class = "ACME_PreparedIVSet";};
                private _record = ["prepared",_sid,_payload,_actor,"","held",0,createHashMap,_class,true];
                private _placed = !isNull _actor && {(isNull _stand || {[_actor,_stand] call ACME_fnc_ivStandInReach})}
                    && {[_actor,_class,_token] call ACME_fnc_ivStandPlace};
                if (!_placed && {isNull _stand}) then {continue};
                private _index = missionNamespace getVariable ["ACME_inventoryLedgerIndex",createHashMap];
                _index set ["prepared:" + _sid,_token];
                missionNamespace setVariable ["ACME_inventoryLedgerIndex",_index];
                missionNamespace setVariable ["ACME_inventoryId_prepared:" + _sid,_token,true];
                missionNamespace setVariable [format ["ACME_inventoryToken_%1",_token],_record,true];
                [_stand,_slot,_patient,"",_stamp] call _fnc_clear;
                if (_placed) then {
                    ["ACME_ivStandGive",[_actor,objNull,_stand,_sid,[]],_actor] call CBA_fnc_targetEvent;
                } else {
                    private _contents = [_set] call ACME_fnc_ivPreparedContents;
                    private _need = count _contents > 1 || {_stand isKindOf "Land_IntravenStand_01_base_F" && {(_contents findIf {_x#0 == "blood"}) >= 0}};
                    [_stand,_need,false,_slot] call ACME_fnc_ivRigPair;
                    private _main = ((_set select 13) select 0) select 0;
                    [_stand,_slot,_class,_token,_sid,_set select 6,toLowerANSI (_main select 0),_main select 4,_sid] call _stage;
                    [_actor,"The recovered set is on its original hook. Move within reach with a worn container to take it."] call _message;
                };
            } else {
                if (_cut isNotEqualTo []) then {[_actor,_cut select 1] call _message;};
            };
            if (!isNull _stand) then {_stand setVariable [format ["ACME_poleGrant_%1",_slot],nil,true];};
            if (!isNull _patient) then {_patient setVariable [_receipt,nil,true];};
            ACME_ivStand_takes deleteAt _x;
        } forEach keys ACME_ivStand_takes;
        // B397: a stand that is gone leaves its staged sets on the ground where it stood
        {
            private _holder = _x;
            private _of = _holder getVariable ["ACME_ivStand_holderOf", objNull];
            if (isNull _of) then {
                private _cargo = magazinesAmmoCargo _holder;
                if (_cargo isNotEqualTo []) then {
                    // (the pole of a litter that was stowed for a ride in a seat, acme_sked_fnc_srvStow: they ride along)
                    private _drop = _holder getVariable ["ACME_ivStand_rideIn", objNull];
                    if (alive _drop) then {
                        {["ACME_ivStandMessage",["The staged IV set is in the vehicle's inventory."],_x] call CBA_fnc_targetEvent;}
                            forEach (allPlayers select {alive _x && {objectParent _x isEqualTo _drop || {_x distance _holder < 6}}});
                    } else {
                        _drop = createVehicle ["GroundWeaponHolder", getPosATL _holder, [], 0, "CAN_COLLIDE"];
                    };
                    {_drop addMagazineAmmoCargo [_x select 0, 1, _x select 1];} forEach _cargo;
                };
                deleteVehicle _holder;
            };
        } forEach (missionNamespace getVariable ["ACME_ivStand_holders", []]);
        ACME_ivStand_holders = (missionNamespace getVariable ["ACME_ivStand_holders", []]) select {!isNull _x};
        {
            _x params ["_stand", "_slot", "_patient", "_jip", ["_part", ""], ["_line", []]];
            if (_jip in ACME_ivStand_takes) then {continue};
            private _why = switch (true) do {
                case (isNull _stand): {"stand gone"};
                case (isNull _patient || {!alive _patient}): {"casualty died"};
                case (!(missionNamespace getVariable ["ACME_sys_hang", true])): {"hang bag turned off"};
                case (!isNull ([_patient] call ACME_fnc_patientVehicle) && {!(call _onBoard)}): {"casualty in a vehicle"};
                case (([_patient, _part, _line] call ACME_fnc_ivRunningBag) isEqualTo []): {"bag ran dry"};
                default {""};
            };
            if (_why != "") then {
                // He got into a seat a moment ago, and his litter is still to be stowed: the pole remembers what hung on it
                // (acme_sked_fnc_srvStow, whichever of the two comes first).
                if (_why == "casualty in a vehicle"
                    && {((_patient getVariable ["acme_sked_litter",objNull]) getVariable ["acme_talon_pole",objNull]) isEqualTo _stand}) then {
                    _stand setVariable ["ACME_ivStand_seatLines",(_stand getVariable ["ACME_ivStand_seatLines",[]]) + [[_part,_line,diag_tickTime]]];
                };
                [_stand, _slot, _patient, _why, _jip] call _fnc_clear;
            } else {
                private _need = ([_patient,_part,_line] call ACME_fnc_ivCompanionBag) isNotEqualTo [];
                private _reserved = !isNull (_stand getVariable ["ACME_ivRigMate",objNull]);
                if (_stand isKindOf "Land_IntravenStand_01_base_F") then {
                    private _row = ([_patient,_part,_line] call ACME_fnc_ivRunningBag)#1;
                    _need = _need || {([_patient,_part,_line#0,_row] call ACME_fnc_hangBagFluidType) == "blood"};
                    _reserved = (_stand getVariable ["ACME_ivStand_hookIndices",[0,1]]) isEqualTo [_slot];
                };
                if (_need != _reserved && {!([_stand,_need,false,_slot] call ACME_fnc_ivRigPair)}) then {
                    [_stand,_slot,_patient,"second hook unavailable",_jip] call _fnc_clear;
                };
                if (!(_part in (_patient getVariable ["ACME_hang_StandParts",[]]))) then {continue};
                if ((_patient getVariable ["ACME_hang_flowMult", 1]) != _boost) then {_patient setVariable ["ACME_hang_flowMult", _boost, true];};
            };
        } forEach +ACME_ivStand_hung;
    };
};
