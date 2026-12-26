/* Requests carry the local actor, followed by the action and its objects. */
params [["_actor", objNull, [objNull]], ["_action", "", [""]], ["_target", objNull, [objNull]], ["_extra", objNull, [objNull]], ["_selectedPatient",objNull,[objNull]]];
if (isNull _actor || {!(_actor isKindOf "CAManBase")}) exitWith {};
if (!isServer) exitWith {
    if (!isRemoteExecuted && {local _actor}) then {
        if (_action == "poleHeight") exitWith {
            [_actor,_action,_target,_extra,objNull,_this param [5,[],[[]]]] remoteExecCall ["acme_sked_fnc_request",2];
        };
        if (_action == "dragEnd") exitWith {
            [_actor,_action,_target,objNull,objNull,_this param [5,[],[[]]]] remoteExecCall ["acme_sked_fnc_request",2];
        };
        [_actor, _action, _target, _extra, _selectedPatient] remoteExecCall ["acme_sked_fnc_request", 2];
    };
};
if (if (isRemoteExecuted) then {owner _actor != remoteExecutedOwner} else {!local _actor}) exitWith {};
// A casualty on an anchor of his own beside a still litter nearby (fn_freeHold.sqf) is attached to the litter again
// before anything is done: at once when he is the server's, by word to his machine when he is another's (that
// word goes ahead of whatever this request then sends there).
{
    private _held = _x getVariable ["acme_sked_patient", objNull];
    if (!isNull _held && {(_held getVariable ["acme_sked_freeOn", objNull]) isEqualTo _x}
        && {(_x distance _actor) < 8 || {_x in [_target, _extra]} || {([_x] call acme_sked_fnc_holder) in [_target, _extra]}
            || {_held in [_target, _extra, _selectedPatient]}}) then {
        [_held, _x] call acme_sked_fnc_freeRelease;
    };
} forEach (entities [["ACME_SKED_Wrapped"], [], false, true]);
private _bearing = _actor getVariable ["acme_sked_bearing", objNull];
if (_action == "letGo") exitWith {
    if (!isNull _bearing) then {[_actor] call acme_sked_fnc_srvLetGo;};
};
if (_action in ["frontPlace","dragEnd","setDown"] && {!isNull _target} && {alive _actor} && {!(_actor getVariable ["ACE_isUnconscious",false])}
    && {_target isEqualTo ([_actor] call acme_sked_fnc_carrierHeld)}) then {
    private _carts = nearestObjects [_target,["ACME_WheeledLitterCarrier"],1.6,true];
    private _near = _carts findIf {_target distance2D _x <= .70 && {[_actor,"cartDock",_x] call acme_sked_fnc_carrierCan}};
    if (_near >= 0) then {[_actor,"cartDock",_carts#_near] call acme_sked_fnc_carrierCommand};
};
if (_action == "dragEnd") exitWith {
    if (isNull _target || {_target isEqualTo (_actor getVariable ["acme_drag_target",objNull])}) then {
        [_actor,_this param [5,[],[[]]]] call acme_sked_fnc_dragSrvEnd;
    };
};
if (_action == "carryRearEnd") exitWith {[_actor] call acme_sked_fnc_carrySrvEnd;};
// The foot end's right click: the head end's drag is stopped where it is local, which sets the litter down. The foot
// end is let go at once, so he is off the litter's carrier before it comes down.
if (_action == "carryRearDown") exitWith {
    private _litter = _actor getVariable ["acme_carry_litter", objNull];
    private _lead = _litter getVariable ["acme_drag_by", objNull];
    if (!isNull _litter && {(_litter getVariable ["acme_carry_rear", objNull]) isEqualTo _actor} && {!isNull _lead}) then {
        [_lead, "dragStop", [_lead, true]] call acme_sked_fnc_sendLocal;
    };
    [_actor] call acme_sked_fnc_carrySrvEnd;
};
if (_action == "stow") exitWith {[_actor] call acme_sked_fnc_srvStow;};
if (_action == "restore") exitWith {[_actor] call acme_sked_fnc_srvRestore;};
// The strapping timer ended without a strapped casualty. Heard from a medic who is down or in a vehicle too: that is
// what ends it most often, and the casualty was left lying on an unstrapped litter.
if (_action == "strapAbort") exitWith {
    if (!isNull _extra && {_extra isKindOf "ACME_SKED_Open"}) then {[_actor, _target, _extra] call acme_sked_fnc_srvStrapAbort;};
};
if (!alive _actor || {_actor getVariable ["ACE_isUnconscious", false]} || {!isNull objectParent _actor}) exitWith {};

if (_action == "poleHeight") exitWith {
    [_target,_action,_actor,_extra,_this param [5,[],[[]]]] call acme_sked_fnc_talonPole;
};
if (_action in ["poleAttach","poleDetach","poleLow","poleMid","poleHigh"]) exitWith {
    [_target,_action,_actor,_extra] call acme_sked_fnc_talonPole;
};
if (_action == "carryDock") exitWith {[_actor,"carryDock",_target] call acme_sked_fnc_carrierCommand;};
if (_action in ["cartPark","cartDock","cartPull","cartMount","cartLift","caseOpen","caseClose","frameOut","frameIn","spreadFrame","foldFrame","wheelLOut","wheelLIn","wheelROut","wheelRIn"]) exitWith {
    [_actor,_action,_target] call acme_sked_fnc_carrierCommand;
};
if (_action == "releaseWaist") exitWith {
    if (_target getVariable ["acme_waistStowed",false] && {!(_target getVariable ["acme_hoistRigged",false])}
        && {isNull attachedTo _target} && {_actor distance _target <= 3} && {[_actor,_target] call acme_sked_fnc_canUnstrapLitter}) then {
        [_target,false] call acme_sked_fnc_skedWaist;
        private _side = [-1,1] select (((_target worldToModel (getPosATL _actor))#0)>=0);
        private _release = _target modelToWorldVisualWorld [_side*.43,.44,.24];
        [_target,_actor,[_release,vectorDirVisual _target,[0,0,0],serverTime]] call acme_sked_fnc_towSaveDrop;
    };
};
if (_action in ["hookSlings","slingBrace","slingGrip","slingLatch","slingAbort"]) exitWith {
    [_actor,_action,_target,_extra] call acme_sked_fnc_hoistHandle;
};
if (_action == "unhookSlings") exitWith {
    if (typeOf _target == "ACME_SKED_Wrapped" && {_actor distance _target <= 3}
        && {isNull attachedTo _target} && {!isNull (_target getVariable ["acme_hoistHook",objNull])}) then {
        [_target,objNull] call acme_sked_fnc_hoistLink;
    };
};
if (_action in ["rigSlings","unrigSlings"]) exitWith {
    if (typeOf _target == "ACME_SKED_Wrapped" && {_actor distance _target <= 3} && {(_target getVariable ["acme_slingWork",[]]) isEqualTo []} && {isNull attachedTo _target}
        && {[_actor,_target] call acme_sked_fnc_canUnstrapLitter}
        && {isNull (_target getVariable ["acme_hoistHook",objNull])} && {_action == "unrigSlings" || {((_target getVariable ["acme_strap_arcsFor",[0,0]])#1) >= 5 && {((_target getVariable ["acme_strap_arcsFor",[0,0]])#0) != 2}}}) then {
        [_target,_action == "rigSlings"] call acme_sked_fnc_hoistRig;
    };
};
if (_action == "frontLift") exitWith {[_actor,_target] call acme_sked_fnc_frontCarry};
if (_action == "frontPlace") exitWith {
    if (_target isEqualTo (_actor getVariable ["acme_frontObject",objNull])) then {[_actor,_target] call acme_sked_fnc_frontRelease};
};
if (_action in ["transfer_cot","transfer_litter","transfer_rack","transfer_seat"]) exitWith {
    private _patient = _target getVariable ["acme_sked_patient",objNull];
    // (somebody else took him off this litter meanwhile)
    if (isNull _selectedPatient || {_selectedPatient != _patient}) exitWith {
        ["acme_sked_transferRefused",[_target,_extra,"This casualty is not on that litter any more."],_actor] call CBA_fnc_targetEvent;
    };
    private _want = _action select [9];
    private _kind = [_actor,_target,_extra,_want] call acme_sked_fnc_transferKind;
    // B451: every refusal ends his wait (fn_transferSelect.sqf): silent, it held his trigger for up to 15 s.
    private _refuse = {["acme_sked_transferRefused",[_target,_extra],_actor] call CBA_fnc_targetEvent;};
    if (_kind != _want) exitWith _refuse;
    switch (_kind) do {
        case "cot";
        case "litter": {if (isNull ([_actor,_patient,_extra,false,_target] call acme_sked_fnc_srvLoad)) then _refuse;};
        case "rack": {if !([_actor,_target,_extra,true] call acme_sked_fnc_srvVehicleLitter) then _refuse;};
        case "seat": {
            _target setVariable ["acme_transferPendingUntil",serverTime + 3,true];
            [_patient,"vehicle"] call acme_sked_fnc_moveStart;
            [_patient,"loadLocal",[_patient,_extra,_actor,_target]] call acme_sked_fnc_sendLocal;
        };
    };
};
// The selected handle wins even if the actor moves during the request.
if (_action in ["talonHead","talonFoot"]) exitWith {
    if (typeOf _target in ["ACME_Talon_Open","ACME_Talon_Occupied"] && {isNull (_target getVariable ["acme_drag_by",objNull])}) then {
        [_actor,_target,_action] call acme_sked_fnc_dragSrvBegin;
    };
};
if (_action == "talonPickup") exitWith {
    if (getNumber (configOf _target >> "acmeDragLift") > 0) then {
        if (isNull (_target getVariable ["acme_drag_by",objNull])) then {
            [_actor,_target] call acme_sked_fnc_dragSrvBegin;
        } else {
            [_actor,_target] call acme_sked_fnc_carrySrvBegin;
        };
    };
};
if (_action == "dragBegin") exitWith {[_actor, _target] call acme_sked_fnc_dragSrvBegin;};
if (_action == "carryRear") exitWith {[_actor, _target] call acme_sked_fnc_carrySrvBegin;};
if (_action in ["ACME_SKED_Item","ACME_TestZone_Talon","ACME_HPMK","deployGroundSked","deployGroundTalon"]) exitWith {
    private _item = switch (_action) do {
        case "deployGroundSked": {"ACME_SKED_Item"};
        case "deployGroundTalon": {"ACME_TestZone_Talon"};
        default {_action};
    };
    if (isNull _target || {_actor distance _target > 3.5} || {!isNull objectParent _target}
        || {!(_target isKindOf "GroundWeaponHolder" || {_target isKindOf "WeaponHolderSimulated"} || {_target isKindOf "Item_Base_F"})}
        || {!(_item in itemCargo _target)}) exitWith {};
    if (_item == _action) exitWith {[_actor,_target,_item,true] call acme_sked_fnc_storeInventoryLitter;};

    private _talon = _action == "deployGroundTalon";
    private _pos = getPosASL _target;
    ([_pos, (_pos select 2) + 0.15, _target, _actor] call acme_sked_fnc_dragSupport) params ["_height", "_up"];
    _pos set [2, _height];
    private _class = ["ACME_SKED_Open", "ACME_Talon_Folded"] select _talon;
    private _litter = [_class, ASLToATL _pos, getDir _actor, _up] call acme_sked_fnc_place;
    if (isNull _litter) exitWith {};
    private _stock = {_x == _item} count itemCargo _target;
    _target addItemCargoGlobal [_item, -1];
    if (({_x == _item} count itemCargo _target) != _stock - 1) exitWith {deleteVehicle _litter;};
    if (_talon) then {[_actor, _litter, false] call acme_sked_fnc_talonTransition;};
};
if (_action == "adoptPlacedLitter") exitWith {
    if (typeOf _target in ["ACME_SKED_Open", "ACME_Talon_Folded"] && {owner _target == owner _actor}
        && {_actor distance _target < 4} && {isNull attachedTo _target}) then {_target setOwner 2;};
};
if (_action == "slingSked") exitWith {
    if (isNull _target || {typeOf _target != "ACME_SKED_Pack"} || {_actor distance _target > 3.5}
        || {secondaryWeapon _actor != ""} || {_actor getVariable ["ACE_isUnconscious",false]}
        || {!([_actor,_target] call acme_sked_fnc_canHandleEmpty)}) exitWith {};
    _target setVariable ["acme_talon_busy",true,true];
    deleteVehicle _target;
    if (local _actor) then {
        ["Give",_actor] call acme_sked_fnc_skedBag;
    } else {
        ["Give",_actor] remoteExecCall ["acme_sked_fnc_skedBag",_actor];
    };
};
if (_action == "bagTalon") exitWith {
    // a folded Talon II on the ground goes into the carry bag in the actor's launcher slot (fn_talonBag.sqf)
    if (isNull _target || {_actor distance _target > 3.5} || {typeOf _target != "ACME_Talon_Folded"}
        || {secondaryWeapon _actor != ""} || {!([_actor, _target] call acme_sked_fnc_canHandleEmpty)}
        || {_target getVariable ["acme_talon_busy", false]}) exitWith {};
    _target setVariable ["acme_talon_busy", true, true];
    deleteVehicle _target;
    ["give", _actor] remoteExecCall ["acme_sked_fnc_talonBag", _actor];
};
if (_action in ["foldTalon", "deployTalon"]) exitWith {
    if (isNull _target || {_actor distance _target > 3.5}
        || {!([_actor, _target] call acme_sked_fnc_canHandleEmpty)}) exitWith {};
    private _fold = _action == "foldTalon";
    if (_fold && {!isNull (_target getVariable ["acme_talon_pole",objNull])}) exitWith {};
    if ((typeOf _target) != (["ACME_Talon_Folded", "ACME_Talon_Open"] select _fold)) exitWith {};
    [_actor, _target, _fold] call acme_sked_fnc_talonTransition;
};
if (_action in ["stageHpmk", "unstageHpmk"]) exitWith {
    if (isNull _target || {_actor distance _target > 3.5}
        || {!([_actor, _target] call acme_sked_fnc_canHandleEmpty)}) exitWith {};
    [_actor, _target, ["unstage", "stage"] select (_action == "stageHpmk")] call acme_sked_fnc_stageHpmk;
};
if (_action in ["layOut", "pickUp", "rollUp"]) exitWith {
    if (isNull _target || {_actor distance _target > 3.5}
        || {!([_actor, _target] call acme_sked_fnc_canHandleEmpty)}) exitWith {};
    if (_action == "rollUp") then {
        if ((typeOf _target) != "ACME_SKED_Open") exitWith {};
        if ([_actor, _target, "ACME_SKED_Item"] call acme_sked_fnc_storeInventoryLitter) exitWith {};
        private _rolled = ["ACME_SKED_Rolled", getPosATL _target, (getDir _target) + 90] call acme_sked_fnc_place;
        if (!isNull _rolled) then {deleteVehicle _target;};
    } else {
        if (_action == "pickUp") exitWith {
            if (typeOf _target == "ACME_Talon_Folded") exitWith {
                [_actor, _target, "ACME_TestZone_Talon"] call acme_sked_fnc_storeInventoryLitter;
            };
            if (_target isKindOf "ACME_SKED_Pack") then {
                [_actor, _target, "ACME_SKED_Item"] call acme_sked_fnc_storeInventoryLitter;
            };
        };
        if !(_target isKindOf "ACME_SKED_Pack") exitWith {};
        private _open = ["ACME_SKED_Open", getPosATL _target, getDir _actor] call acme_sked_fnc_place;
        if (!isNull _open) then {deleteVehicle _target;};
    };
};
if (_action == "strapBegin") exitWith {
    // The casualty is put on the litter when the timer starts (fn_placeLocal.sqf). The litter is held for this
    // medic for as long as a timer can last, so a medic who vanishes does not block it for good.
    if (isNull _target || {!(_target isKindOf "CAManBase")} || {isNull _extra} || {!(_extra isKindOf "ACME_SKED_Open")}) exitWith {};
    (_extra getVariable ["acme_sked_placer", []]) params [["_holder", objNull], ["_since", -100]];
    // The casualty ends up on the litter, so the medic has to be within reach of the litter itself: a medic who
    // is farther off gets the old behaviour (the casualty is put on the litter when the timer ends).
    if (_actor distance _target > 3.5 || {_target distance _extra > 3.5} || {_actor distance _extra > 3}
        || {_actor isEqualTo _target}
        || {!([_actor, _extra,true] call acme_sked_fnc_canHandleEmpty)} || {!([_target] call acme_sked_fnc_validCasualty)}
        || {!isNull attachedTo _target}
        || {!isNull _holder && {_holder isNotEqualTo _actor} && {serverTime - _since < 30}}) exitWith {};
    _extra setVariable ["acme_sked_placer", [_actor, serverTime], true];
    // (nor loaded as cargo from under his hands; one in the clamps of a carrier never is)
    if (isNull attachedTo _extra) then {_extra setVariable ["ace_cargo_canLoad", false, true];};
    _target setVariable ["acme_sked_placing", _extra, true];
    [_target, "placeLocal", [_target, _extra]] call acme_sked_fnc_sendLocal;
    [_target, _extra] call acme_sked_fnc_strapStage;
    // A medic who vanishes meanwhile (left the game) sends nothing: undone here once no timer can still be running.
    [{_this call acme_sked_fnc_srvStrapAbort}, [_actor, _target, _extra, _extra getVariable "acme_sked_placer"], 20] call CBA_fnc_waitAndExecute;
};
if (_action == "strap") exitWith {
    if (!isNull _target && {_target isKindOf "CAManBase"} && {!isNull _extra}
        && {_extra isKindOf "ACME_SKED_Open"} && {_actor distance _target <= 4}
        && {_target distance _extra <= 3.5} && {_actor isNotEqualTo _target}) then {
        [_actor, _target, _extra] call acme_sked_fnc_srvLoad;
    };
};
// B451: every litter out of a vehicle's cabin, one after the other: each then finds the ones before it on the ground and
// goes beside them. Who finds no room stays in the vehicle, and the medic is told who.
if (_action == "vehicleLitterOutAll") exitWith {
    if (isNull _target || {([_actor, _target] call acme_sked_fnc_vehicleGap) >= 6.5} || {!([_target] call acme_sked_fnc_vehicleStands)}) exitWith {};
    private _litters = (_target getVariable ["acme_sked_litters", []]) select {!isNull _x};
    private _left = [];
    {
        [{
            params ["_actor", "_litter", "_vehicle", "_left", "_last"];
            if (!isNull _litter && {(_litter getVariable ["acme_sked_inVehicle", objNull]) isEqualTo _vehicle}
                && {isNull _actor || {!([_vehicle] call acme_sked_fnc_vehicleStands)} || {!([_actor, _litter, _vehicle, false] call acme_sked_fnc_srvVehicleLitter)}}) then {
                private _patient = _litter getVariable ["acme_sked_patient", objNull];
                _left pushBack (if (isNull _patient) then {"an empty litter"} else {[_patient, false, true] call ace_common_fnc_getName});
            };
            if (_last && {_left isNotEqualTo []} && {!isNull _actor}) then {
                ["ace_common_displayTextStructured", [(["", "No room to put everybody down here. "] select ([_vehicle] call acme_sked_fnc_vehicleStands))
                    + format ["Still in the vehicle: %1.", _left joinString ", "], 4], _actor] call CBA_fnc_targetEvent;
            };
        }, [_actor, _x, _target, _left, _forEachIndex == count _litters - 1], _forEachIndex * 0.5] call CBA_fnc_waitAndExecute;
    } forEach _litters;
    // B452: then the casualties in the seats, as ACE's own "Unload" takes them out. It looks for a free place beside the
    // vehicle for each, and tells him itself when there is none.
    {
        [{
            params ["_actor", "_patient", "_vehicle"];
            if (isNull _patient || {isNull _actor} || {(objectParent _patient) isNotEqualTo _vehicle} || {[_patient] call ace_common_fnc_isAwake}
                || {!([_vehicle] call acme_sked_fnc_vehicleStands)}) exitWith {};
            ["ace_unloadPersonEvent", [_patient, _vehicle, _actor], _patient] call CBA_fnc_targetEvent;
        }, [_actor, _x, _target], (count _litters + _forEachIndex) * 0.5] call CBA_fnc_waitAndExecute;
    } forEach ([_target] call acme_sked_fnc_vehicleSeated);
};
// (a litter in a vehicle is taken out through the vehicle's own menu, and its timer runs up to 6 m from its hull:
// fn_vehicleLitter.sqf. Asked for from more than 4 m from the litter, nothing happened when the timer was over.)
private _inReach = if (_action == "vehicleLitterOut" && {!isNull _target}) then {
    ([_actor, _target getVariable ["acme_sked_inVehicle", _target]] call acme_sked_fnc_vehicleGap) < 6.5
} else {_actor distance _target <= 4};
if (isNull _target || {!(_target isKindOf "ACME_SKED_Wrapped") && {!(_action in ["selfGetUp","unstrap"] && {[_target] call acme_sked_fnc_isFieldCot})}} || {!_inReach}) exitWith {};
private _patient = _target getVariable ["acme_sked_patient", objNull];
if (isNull _patient || {(_patient getVariable ["acme_sked_litter", objNull]) isNotEqualTo _target}) exitWith {};
switch (_action) do {
    case "selfGetUp": {
        if (_patient isEqualTo _actor && {[_actor,_target] call acme_sked_fnc_canUnstrapLitter}) then {
            [_target,true] call acme_sked_fnc_srvUnstrap;
        };
    };
    case "unstrap": {
        if ([_actor, _target] call acme_sked_fnc_canUnstrapLitter) then {[_target] call acme_sked_fnc_srvUnstrap;};
    };
    case "takeHandle": {
        if ([_actor, _target] call acme_sked_fnc_canTakeHandle) then {[_actor, _target] call acme_sked_fnc_srvTakeHandle;};
    };
    case "takeHandleHead": {
        if ([_actor, _target, 0] call acme_sked_fnc_canTakeHandle) then {[_actor, _target, 0] call acme_sked_fnc_srvTakeHandle;};
    };
    case "takeHandleFoot": {
        if ([_actor, _target, 1] call acme_sked_fnc_canTakeHandle) then {[_actor, _target, 1] call acme_sked_fnc_srvTakeHandle;};
    };
    case "takeSideL": {
        if ([_actor, _target, 0] call acme_sked_fnc_canSideLift) then {[_actor, _target, 0] call acme_sked_fnc_srvTakeSide;};
    };
    case "takeSideR": {
        if ([_actor, _target, 1] call acme_sked_fnc_canSideLift) then {[_actor, _target, 1] call acme_sked_fnc_srvTakeSide;};
    };
    case "lift": {
        if (_bearing isEqualTo _target) then {[_actor, _target] call acme_sked_fnc_srvLift;};
    };
    case "setDown": {
        if (_bearing isEqualTo _target) then {[_target] call acme_sked_fnc_srvSetDown;};
    };
    case "reposition": {
        [_patient, "reattach", [_patient, _target]] call acme_sked_fnc_sendLocal;
    };
    case "vehicleLitterOut": {
        private _vehicle = _target getVariable ["acme_sked_inVehicle", objNull];
        if ([_vehicle] call acme_sked_fnc_vehicleStands) then {
            [_actor, _target, _vehicle, false] call acme_sked_fnc_srvVehicleLitter;
        };
    };
};
