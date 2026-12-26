// The NAR wheeled carrier is NonStrategic (house simulation): CBA's init XEH never runs for it, so ACE never
// compiles its ACE_Actions and none of its points (push, park, dock) appear. Compile them once here.
if (hasInterface) then {["ACME_WheeledLitterCarrier"] call ace_interact_menu_fnc_compileMenu};
["acme_drag_bodyPose", {
    params ["_body", "_target", "_pose"];
    if (isNull _body || {isNull _target} || {(_body getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"]}
        || {(_target getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"]}) exitWith {};
    _body switchMove [_pose, 0, 0, false];
}] call CBA_fnc_addEventHandler;
["acme_drag_poseOnly", {
    params ["_unit","_pose"];
    if (isNull _unit || {gestureState _unit == toLowerANSI _pose}) exitWith {};
    // Let the animation graph blend the pickup's torso and legs back to the
    // current stance while the shared arm stays on the grip. Actions replicate
    // from the owner. Weapon changes during towing still use the direct switch.
    if ((toLowerANSI gestureState _unit) find "acme_towpickup" == 0) exitWith {
        if (local _unit) then {_unit playActionNow _pose;};
    };
    _unit switchGesture [_pose,0,0.1,false];
}] call CBA_fnc_addEventHandler;
["acme_drag_grip", {
    params ["_unit", "_on", ["_carrier",objNull], ["_body",objNull], ["_target",objNull], ["_pickupAt",-2], ["_pickupPose",""], ["_slot",0]];
    if (isNull _unit) exitWith {};
    if (_on) then {
        if (isNull _carrier || {isNull _body} || {isNull _target}) exitWith {};
        if (hasInterface && {_body isKindOf "CAManBase"}) then {[_unit,_carrier,_body,_target] call acme_sked_fnc_dragWebbingLocal;};
        private _phase = serverTime - _pickupAt;
        if (_pickupPose != "" && {_phase < 1}) exitWith {
            private _clip = configFile >> "CfgGesturesMale" >> "States" >> _pickupPose;
            private _offset = _slot * getNumber (_clip >> "acmeSlotDuration");
            private _duration = abs getNumber (_clip >> "speed");
            _unit switchGesture [_pickupPose,(_offset + (_phase max 0)) / _duration,.10,false];
        };
        // (the hold for the weapon in hand and what the body does with it, as seen here: fn_dragGripPose.sqf)
        private _pose = [_unit] call acme_sked_fnc_dragGripPose;
        _unit switchGesture [_pose,0,0.1,false];
    } else {
        if ((toLowerANSI gestureState _unit) find "acme_towpickup" == 0) exitWith {
            _unit switchGesture ["ACME_DragGripRelease",0,.12,false];
        };
        if (toLowerANSI gestureState _unit in ["acme_collargrip","acme_dragriflegrip"]) then {
            _unit switchGesture ["ACME_DragHandOpen",0,0.05,false];
        };
    };
}] call CBA_fnc_addEventHandler;

// (Until B377 a condition of the mod's own was registered here with ACE's canInteractWith, to keep a rescuer on
// a litter handle from other ACE actions. ACE's menu key asks canInteractWith with a fixed list of exceptions,
// so that condition kept the whole ACE menu shut for him, "let go" included. A rescuer on a handle who starts an
// ACE drag or carry lets go of the handle instead: fn_bearerLocal.sqf.)

// Replace only the built-in tow selection. The litter retains its own patient
// restraint sources. Existing objects are included for hosted play and JIP.
{
    [_x,"InitPost",{
        params ["_litter"];
        if (getNumber (configOf _litter >> "acmeDragStrap") <= 0) exitWith {};
        if (local _litter) then {_litter animateSource ["tow_in_hand",1,true];};
        if (hasInterface) then {[_litter] call acme_sked_fnc_towWebbingLocal;};
    },true,[],true] call CBA_fnc_addClassEventHandler;
} forEach ["ACME_SKED_Open","ACME_SKED_Wrapped"];

// Packed items placed in Eden and items dropped from gear are inventory holders.
if (hasInterface) then {
    private _addPickup = {
        params ["_holder"];
        if (_holder getVariable ["acme_sked_pickupActions",false]) exitWith {};
        _holder setVariable ["acme_sked_pickupActions",true];
        // v1.4.1.2: "Take <item>" (into the inventory) is in the holder's ACE menu with "Lay out SKED" / "Deploy Talon II",
        // not a scroll-wheel action of its own, and says "Take", not "Pick up" ("people know they are actually TAKING the
        // object not picking it up to relocate it", mavis 2026-12-14).
        {
            private _name = getText (configFile >> "CfgWeapons" >> _x >> "displayName");
            private _take = ["acme_sked_take_" + _x, format ["Take %1", _name], "\acm_extended\ui\actions\pickup_ca.paa", {
                params ["_target", "_player", "_item"];
                if !(_player canAdd _item) exitWith {["No room in your inventory."] call ace_common_fnc_displayTextStructured;};
                [_player, _item, _target] call acme_sked_fnc_request;
            }, {
                params ["_target", "_player", "_item"];
                isNull objectParent _player && {_player distance _target <= 3} && {_item in itemCargo _target}
            }, {}, _x, [0,0,0], 3] call ace_interact_menu_fnc_createAction;
            [_holder, 0, ["ACE_MainActions"], _take] call ace_interact_menu_fnc_addActionToObject;
        } forEach ["ACME_SKED_Item","ACME_TestZone_Talon","ACME_HPMK"];
        {
            _x params ["_request","_label","_item"];
            private _action = [_request, _label, "\acm_extended\ui\actions\unfold_ca.paa", {
                params ["_target", "_player", "_params"];
                _params params ["_item", "_request"];
                if (_request == "deployGroundTalon") exitWith {
                    [_player, _request, _target] call acme_sked_fnc_request;
                };
                [6, [_target, _player, _item, _request], {
                    (_this select 0) params ["_target","_player","_item","_request"];
                    [_player, _request, _target] call acme_sked_fnc_request;
                }, {}, "Laying out SKED...", {
                    (_this select 0) params ["_target","_player","_item"];
                    !isNull _target && {_player distance _target <= 3} && {_item in itemCargo _target}
                }] call ace_common_fnc_progressBar;
            }, {
                params ["_target", "_player", "_params"];
                isNull objectParent _player && {_player distance _target <= 3} && {(_params select 0) in itemCargo _target}
            }, {}, [_item, _request], [0,0,0], 3] call ace_interact_menu_fnc_createAction;
            [_holder, 0, ["ACE_MainActions"], _action] call ace_interact_menu_fnc_addActionToObject;
        } forEach [
            ["deployGroundSked", "Lay Out SKED", "ACME_SKED_Item"],
            ["deployGroundTalon", "Deploy Talon II", "ACME_TestZone_Talon"]
        ];
    };
    {[_x,"InitPost",_addPickup,true,[],true] call CBA_fnc_addClassEventHandler;}
        forEach ["GroundWeaponHolder","WeaponHolderSimulated","Item_Base_F"];
};

// The server owns the litter state: who is strapped in, who holds which handle, lifted or not.
if (isServer) then {
    // The server's copy of what an undressed casualty wore (fn_gearHide.sqf), by the casualty's network id.
    acme_sked_gearKept = [] call CBA_fnc_createNamespace;
    ["acme_sked_gearKeep", {
        params ["_patient", "_kept"];
        if (!isNull _patient) then {acme_sked_gearKept setVariable [netId _patient, _kept];};
    }] call CBA_fnc_addEventHandler;
    ["acme_sked_gearGone", {
        params ["_patient"];
        if (!isNull _patient) then {acme_sked_gearKept setVariable [netId _patient, nil];};
    }] call CBA_fnc_addEventHandler;

    // The SKED is deleted (Zeus, cleanup): free the casualty and the rescuers.
    // the straps buckled over the casualty of a Talon (fn_strapFit.sqf asks, fn_strapArcs.sqf hangs them on it)
    ["acme_sked_strapArcs", {_this call acme_sked_fnc_strapArcs}] call CBA_fnc_addEventHandler;
    ["ACME_SKED_Wrapped", "Deleted", {
        params ["_litter"];
        {deleteVehicle _x} forEach (_litter getVariable ["acme_strap_arcs", []]);
        [_litter, false] call acme_sked_fnc_srvRelease;
    }] call CBA_fnc_addClassEventHandler;
    // (a laid out litter that was deleted while a casualty was being strapped in)
    ["ACME_SKED_Open", "Deleted", {
        params ["_litter"];
        {deleteVehicle _x} forEach (_litter getVariable ["acme_strap_arcs", []]);
        // an HPMK laid out ready on it (fn_stageHpmk.sqf) that was not used: the kit stays behind on the ground
        deleteVehicle (_litter getVariable ["acme_sked_hpmkSheet", objNull]);
        if (isServer && {_litter getVariable ["acme_sked_hpmkStaged", false]}) then {
            private _holder = createVehicle ["GroundWeaponHolder", getPosATL _litter, [], 0, "CAN_COLLIDE"];
            _holder addItemCargoGlobal ["ACME_HPMK", 1];
        };
    }] call CBA_fnc_addClassEventHandler;

    // A strapped casualty is deleted (body cleanup, disconnect): the SKED goes back to laid out, empty.
    // A rescuer is deleted: they let go.
    ["CAManBase", "Deleted", {
        params ["_unit"];
        private _litter = _unit getVariable ["acme_sked_litter", objNull];
        if (!isNull _litter) then {
            _litter setVariable ["acme_sked_patient", objNull, true];
            [_litter] call acme_sked_fnc_srvUnstrap;
        };
        if (!isNull (_unit getVariable ["acme_sked_bearing", objNull])) then {[_unit] call acme_sked_fnc_srvLetGo};
    }] call CBA_fnc_addClassEventHandler;

    addMissionEventHandler ["HandleDisconnect", {
        params ["_unit"];
        if (!isNull (_unit getVariable ["acme_sked_bearing", objNull])) then {[_unit] call acme_sked_fnc_srvLetGo};
        false
    }];
};

// ACME drag (fn_dragLocal.sqf): anything with physics, and any casualty. The litters and people have the action
// in their config; every other thing gets it here, on a point of its own in its middle.
// How a dragged thing's carrier is turned on its rescuer (fn_dragLocal.sqf sends it): every machine turns it
// itself, because the engine does not reliably pass that on for a thing that hangs on something.
// How a thing is turned on what it hangs on, for every machine where it is not local (fn_attachHeading.sqf).
// (It waits, up to 15 s, until the thing hangs there on this machine, and holds it turned for eight seconds.)
// B437: a thing that glides (fn_glide.sqf) is turned on what it is fixed on by every machine itself, from the frame it
// hangs there: the turn set where it is fixed does not reliably reach the others while that stands still (see below).
// Held for a second where it is not local (setting it where it is local would be sent to everybody every frame).
["acme_glide_turn", {
    params ["_object", "_parent", "_dir", "_up"];
    [{params ["_object", "_parent"]; isNull _object || {isNull _parent} || {(attachedTo _object) isEqualTo _parent}}, {
        params ["_object", "_parent", "_dir", "_up"];
        if (isNull _object || {isNull _parent}) exitWith {};
        _object setVectorDirAndUp [_dir, _up];
        if (local _object) exitWith {};
        [{
            params ["_args", "_handle"];
            _args params ["_object", "_parent", "_dir", "_up", "_until"];
            if (isNull _object || {diag_tickTime > _until} || {(attachedTo _object) isNotEqualTo _parent}) exitWith {[_handle] call CBA_fnc_removePerFrameHandler;};
            _object setVectorDirAndUp [_dir, _up];
        }, 0, [_object, _parent, _dir, _up, diag_tickTime + 1]] call CBA_fnc_addPerFrameHandler;
    }, [_object, _parent, _dir, _up], 3] call CBA_fnc_waitUntilAndExecute;
}] call CBA_fnc_addEventHandler;
// B437: a carrier that is being wheeled is drawn here by a copy of its own (fn_cartShown.sqf; the server says when,
// fn_carrierCommand.sqf cartPull)
["acme_cart_wheeled", {
    params ["_cart"];
    [_cart] call acme_sked_fnc_cartShown;
}] call CBA_fnc_addEventHandler;
if (isServer) then {
    // B437: a glide's logic (fn_glide.sqf) that is still there 12 s on was left by a machine that went away: what rides
    // it is put down where it is, and it is removed.
    acme_glide_carriers = [];
    ["acme_glide_made", {
        params ["_helper"];
        if (!isNull _helper) then {acme_glide_carriers pushBack [_helper, serverTime];};
    }] call CBA_fnc_addEventHandler;
    [{
        acme_glide_carriers = acme_glide_carriers select {
            _x params ["_helper", "_made"];
            if (isNull _helper) then {false} else {
                if (serverTime - _made > 12) then {
                    {
                        private _at = getPosWorld _x;
                        private _dir = vectorDir _x;
                        private _up = vectorUp _x;
                        detach _x;
                        ["acme_drag_setDown", [_x, _at, _dir, _up], _x] call CBA_fnc_targetEvent;
                    } forEach (attachedObjects _helper);
                    deleteVehicle _helper;
                    false
                } else {true}
            }
        };
    }, 2] call CBA_fnc_addPerFrameHandler;
};
if (isServer) then {
    // B439: seat points (fn_seatMake.sqf). A wheeled carrier gets its own as soon as it is made, here, so that it is
    // there and turned on every machine long before a Talon is put in its clamps (fn_cartSeat.sqf); it goes with the
    // carrier. A Lift in Front seat goes once nothing sits on it (fn_glide.sqf, fn_frontRelease.sqf remove it at once;
    // this is for a machine that went away). Checked every two seconds, here only: nothing is sent per frame.
    acme_seat_points = [];
    ["acme_seat_made", {
        params ["_seat"];
        if (!isNull _seat) then {acme_seat_points pushBack [_seat, serverTime];};
    }] call CBA_fnc_addEventHandler;
    ["ACME_WheeledLitterCarrier", "InitPost", {
        params ["_cart"];
        // (a moment later: a carrier made by script is put in its place first)
        [{params ["_cart"]; if (!isNull _cart) then {[_cart] call acme_sked_fnc_cartSeat;};}, [_cart], 0.5] call CBA_fnc_waitAndExecute;
    }, true, [], true] call CBA_fnc_addClassEventHandler;
    ["ACME_WheeledLitterCarrier", "Deleted", {
        params ["_cart"];
        deleteVehicle (_cart getVariable ["acme_cart_seat", objNull]);
    }] call CBA_fnc_addClassEventHandler;
    [{
        acme_seat_points = acme_seat_points select {
            _x params ["_seat", "_made"];
            if (isNull _seat) then {false} else {
                private _parent = attachedTo _seat;
                if (isNull _parent || {!alive _parent && {_parent isKindOf "CAManBase"}}
                    || {(_seat getVariable ["acme_seat_kind", ""]) == "front" && {serverTime - _made > 3} && {(attachedObjects _seat) isEqualTo []}}) then {
                    {
                        private _at = getPosWorld _x;
                        private _dir = vectorDir _x;
                        private _up = vectorUp _x;
                        detach _x;
                        ["acme_drag_setDown", [_x, _at, _dir, _up], _x] call CBA_fnc_targetEvent;
                    } forEach (attachedObjects _seat);
                    deleteVehicle _seat;
                    false
                } else {true}
            }
        };
    }, 2] call CBA_fnc_addPerFrameHandler;
};
["acme_attach_heading", {
    params ["_object", "_parent", "_dir"];
    private _turn = {
        params ["_object", "_parent", "_dir"];
        if (!isNull _object && {!local _object} && {(attachedTo _object) isEqualTo _parent}) then {_object setVectorDirAndUp [_dir, [0, 0, 1]];};
    };
    [{params ["_object", "_parent"]; isNull _object || {(attachedTo _object) isEqualTo _parent}}, {
        params ["_object", "_parent", "_dir", "_turn"];
        // (every frame for eight seconds: what a joining player is told of it at first turns it back)
        [{
            params ["_args", "_handle"];
            _args params ["_object", "_parent", "_dir", "_turn", "_until"];
            [_object, _parent, _dir] call _turn;
            if (diag_tickTime > _until || {isNull _object}) then {[_handle] call CBA_fnc_removePerFrameHandler;};
        }, 0, [_object, _parent, _dir, _turn, diag_tickTime + 8]] call CBA_fnc_addPerFrameHandler;
    }, [_object, _parent, _dir, _turn], 15] call CBA_fnc_waitUntilAndExecute;
}] call CBA_fnc_addEventHandler;
// A player who joins is not told those events (measured 2026-12-11 on a dedicated server: a docked Talon stood the
// wrong way round for him for four seconds). Each such thing keeps its turn (fn_attachHeading.sqf): hold it so
// for his first twelve seconds (by diag_tickTime: a joining player's time jumps to the server's).
if (hasInterface && {didJIP}) then {
    [{
        params ["_args", "_handle"];
        _args params ["_until", "_list", "_next"];
        if (diag_tickTime > _next) then {
            // (B440: and the seat points, logics, fn_seatMake.sqf)
            private _all = (entities [[], [], false, true]) + (allMissionObjects "ACME_SeatPoint");
            _args set [1, (_all arrayIntersect _all) select {!isNil {_x getVariable "acme_attach_heading"}}];
            _args set [2, diag_tickTime + 1];
        };
        {
            (_x getVariable ["acme_attach_heading", []]) params [["_parent", objNull], ["_dir", [0, 1, 0]], ["_up", [0, 0, 1]]];
            if (!local _x && {!isNull _parent} && {(attachedTo _x) isEqualTo _parent}) then {_x setVectorDirAndUp [_dir, _up];};
        } forEach (_args select 1);
        if (diag_tickTime > _until) then {[_handle] call CBA_fnc_removePerFrameHandler;};
    }, 0, [diag_tickTime + 12, [], -1]] call CBA_fnc_addPerFrameHandler;
};
// (and the casualties who lie strapped on a litter already: fn_joinCasualties.sqf)
["acme_sked_endFall", {_this call acme_sked_fnc_endFall}] call CBA_fnc_addEventHandler;
// (where the vehicle is local: fn_resumeFall.sqf. ACE's function looks at his state itself)
["acme_sked_lockSeat", {
    [{lifeState (_this select 0) == "INCAPACITATED" || {isNull objectParent (_this select 0)}}, {
        params ["_patient"];
        if (local objectParent _patient) then {[_patient] call ace_medical_engine_fnc_lockUnconsciousSeat;};
    }, _this, 5] call CBA_fnc_waitUntilAndExecute;
}] call CBA_fnc_addEventHandler;
call acme_sked_fnc_joinCasualties;
["acme_drag_pose", {
    params ["_carrier", "_dir", "_up"];
    // (B434: not once it rests on the ground: then its turn is the world's, and a late event would turn it wrong)
    if (!isNull _carrier && {!local _carrier} && {!isNull attachedTo _carrier}) then {_carrier setVectorDirAndUp [_dir, _up];};
}] call CBA_fnc_addEventHandler;
// A dragged thing is set down where it is local (fn_dragStop.sqf asks): only there can it be turned.
["acme_drag_setDown", {
    params ["_body", "_at", "_dir", "_up"];
    if (isNull _body || {!isNull attachedTo _body} || {!isNull objectParent _body}) exitWith {};
    _body setPosWorld _at;
    _body setVectorDirAndUp [_dir, _up];
    _body setVelocity [0, 0, 0];
}] call CBA_fnc_addEventHandler;
// A litter that was set down lies still where it is local (fn_srvSetDown.sqf).
["acme_sked_still", {
    params ["_thing"];
    if (!isNull _thing && {isNull attachedTo _thing}) then {_thing setVelocity [0, 0, 0];};
}] call CBA_fnc_addEventHandler;
// How a thing that hangs on another is turned is set where it is local (a litter in a helicopter).
["acme_sked_turnAttached", {
    params ["_thing", "_dir", "_up"];
    if (!isNull _thing && {!isNull attachedTo _thing}) then {_thing setVectorDirAndUp [_dir, _up];};
}] call CBA_fnc_addEventHandler;
if (isServer) then {
    // Litters that lie in vehicles (fn_srvVehicleLitter.sqf): when a vehicle is lost, its litters come out
    // where they are.
    acme_sked_vehicleLitters = [];
    [{
        {
            if (isNull _x) then {
                acme_sked_vehicleLitters = acme_sked_vehicleLitters - [_x];
            } else {
                private _vehicle = _x getVariable ["acme_sked_inVehicle", objNull];
                if (isNull _vehicle || {!alive _vehicle}) then {
                    [objNull, _x, _vehicle, false] call acme_sked_fnc_srvVehicleLitter;
                } else {
                    // Taken off the vehicle by something else (a script, another mod): it is no longer in it.
                    if ((attachedTo _x) isNotEqualTo _vehicle) then {[_x, _vehicle] call acme_sked_fnc_srvVehicleLost;};
                };
            };
        } forEach +acme_sked_vehicleLitters;
    }, 2] call CBA_fnc_addPerFrameHandler;
    // v1.4.1.2: casualties in a seat with their litter stowed (fn_srvRelease.sqf): [casualty, on foot since, vehicle, litter
    // laid out]. GetOutMan (below) asks once, 1.5 s after he got out. With the vehicle deleted under him, or him still in
    // the seat at that moment, nothing brought the litter back and he stayed marked as stowed for good.
    acme_sked_stowedList = [];
    [{
        acme_sked_stowedList = acme_sked_stowedList select {
            _x params ["_patient", "_outAt", "_vehicle", "_class"];
            if (isNull _patient) then {
                // deleted, or he left the game, in his seat: the litter he had with him stays in the vehicle, packed
                if (alive _vehicle) then {
                    _vehicle addItemCargoGlobal [["ACME_SKED_Item", "ACME_TestZone_Talon"] select (_class == "ACME_Talon_Open"), 1];
                };
                false
            } else {
                private _seat = objectParent _patient;
                if (!isNull _seat) then {_x set [1, -1]; _x set [2, _seat];} else {
                    if (_outAt < 0) then {_x set [1, diag_tickTime];} else {
                        if (diag_tickTime - _outAt > 3) then {[_patient] call acme_sked_fnc_srvRestore;};
                    };
                };
                _patient getVariable ["acme_sked_stowed", false]
            };
        };
    }, 2] call CBA_fnc_addPerFrameHandler;
};
if (hasInterface) then {
    // On the vehicle itself: take a litter out that lies on its cabin floor. The server's setting may add classes later.
    acme_sked_vehicleLitterMenus = [];
    [] call acme_sked_fnc_vehicleLitterKinds;
    // B451: a transfer this player asked for could not be made (fn_request.sqf; into a seat: fn_loadLocal.sqf): his wait
    // ends, and he hears why.
    // One that comes after he began another transfer does not end that one.
    ["acme_sked_transferRefused", {
        params ["_source", "_dest", ["_why", "That place is not free any more."]];
        private _selection = (findDisplay 46) getVariable ["acme_transferSelection", []];
        if ((_selection param [1, objNull]) isNotEqualTo _source || {((_selection param [5, []]) param [0, objNull]) isNotEqualTo _dest}
            || {!(_selection param [4, false])}) exitWith {};
        _selection set [4, false];
        [_why, 3] call ace_common_fnc_displayTextStructured;
    }] call CBA_fnc_addEventHandler;
};
// A casualty lies the right way round on his litter on every machine (fn_orientLocal.sqf).
[{call acme_sked_fnc_orientLocal}, 0.5] call CBA_fnc_addPerFrameHandler;
// An awake AI casualty on a litter that stands on a parked carrier gets an anchor of his own, so his face, eyes and
// head move every frame (fn_freeHold.sqf). Every machine does this for the casualties that are local to it.
ACME_sked_freeHeld = [];
[{call acme_sked_fnc_freeHold}, 0.5] call CBA_fnc_addPerFrameHandler;
addMissionEventHandler ["EachFrame", {
    if (ACME_sked_freeHeld isEqualTo []) exitWith {};
    {call {
        private _seen = _x getVariable ["acme_sked_freeHold", []];
        private _litter = _x getVariable ["acme_sked_freeOn", objNull];
        if (_seen isEqualTo [] || {isNull _litter}) exitWith {};
        // the litter is moved, turned, lifted: attach him to it again in this frame (the anchor stays where it is)
        if (((getPosWorld _litter) distance (_seen#0)) > 0.01 || {((vectorDir _litter) vectorDotProduct (_seen#1)) < 0.9999}
            || {((vectorUp _litter) vectorDotProduct (_seen#2)) < 0.9999}) then {
            [_x, _litter] call acme_sked_fnc_freeRelease;
        };
    }} forEach +ACME_sked_freeHeld;
}];
// he passes out: back on the litter at once
["ace_unconscious", {
    params ["_unit", "_state"];
    private _on = _unit getVariable ["acme_sked_freeOn", objNull];
    if (_state && {local _unit} && {!isNull _on}) then {[_unit, _on] call acme_sked_fnc_freeRelease;};
}] call CBA_fnc_addEventHandler;
// (while he is being strapped in he lies on the laid out litter: fn_placeLocal.sqf sends his turn)
["acme_sked_laidTurn", {
    params ["_patient", "_litter", "_dir", "_up"];
    if (isNull _patient || {isNull _litter}) exitWith {};
    if ((attachedTo _patient) isEqualTo _litter) then {_patient setVectorDirAndUp [_dir, _up];};
    [{
        params ["_patient", "_litter", "_dir", "_up"];
        if (!isNull _patient && {!isNull _litter} && {(attachedTo _patient) isEqualTo _litter}) then {_patient setVectorDirAndUp [_dir, _up];};
    }, _this, 1] call CBA_fnc_waitAndExecute;
}] call CBA_fnc_addEventHandler;
// Casualties and occupied litters that were left on a steep slope slide down it (fn_slideLocal.sqf): on every
// machine, for what is local to it.
acme_slide_list = [];
acme_slide_scanAt = 0;
[{call acme_sked_fnc_slideLocal}, 0] call CBA_fnc_addPerFrameHandler;
if (hasInterface) then {
    // The same with ACE's own drag: a casualty the player drags onto a laid out litter is put into it.
    [{
        private _unit = call ace_common_fnc_player;
        if (_unit getVariable ["ace_dragging_isDragging", false]) then {
            [_unit, _unit getVariable ["ace_dragging_draggedObject", objNull], true] call acme_sked_fnc_dragOnto;
        };
    }, 0.25] call CBA_fnc_addPerFrameHandler;
    // B434: a litter, a SKED or the wheeled carrier the player drags or carries with ACE's own drag or carry (the Talon II
    // is taken with ACE's Carry) is let go where it was before he climbs (Enhanced Movement, the game's step over:
    // fn_dragClimbing.sqf, or 0.9 m up in half a second) or gets into a vehicle, not taken over the wall or into the
    // vehicle with him. (ACME's own drag does the same in fn_dragLocal.sqf, Lift in front in fn_frontCarry.sqf.)
    // B451: at the edge of deep water too (fn_tooDeep.sqf).
    acme_aceHold_history = [];
    [{
        private _unit = call ace_common_fnc_player;
        private _carrying = _unit getVariable ["ace_dragging_isCarrying", false];
        private _object = _unit getVariable [["ace_dragging_draggedObject", "ace_dragging_carriedObject"] select _carrying, objNull];
        if (isNull _object || {!_carrying && {!(_unit getVariable ["ace_dragging_isDragging", false])}}
            || {((typeOf _object) select [0, 5]) != "ACME_"}) exitWith {acme_aceHold_history = [];};
        private _feet = (getPosASL _unit) select 2;
        private _climbing = [_unit] call acme_sked_fnc_dragClimbing
            || {(acme_aceHold_history findIf {_feet - (_x select 0) > 0.9}) >= 0};
        if (_climbing || {!isNull objectParent _unit} || {[_unit] call acme_sked_fnc_tooDeep}) exitWith {
            private _before = [];
            if (acme_aceHold_history isNotEqualTo []) then {
                private _low = selectMin (acme_aceHold_history apply {_x select 0});
                {if ((_x select 0) <= _low + 0.15) then {_before = _x;};} forEach acme_aceHold_history;
            };
            acme_aceHold_history = [];
            if (_carrying) then {[_unit, _object] call ace_dragging_fnc_dropObject_carry} else {[_unit, _object] call ace_dragging_fnc_dropObject};
            if (_before isNotEqualTo []) then {
                [{
                    params ["_object", "_at", "_dir"];
                    if (isNull _object || {!isNull attachedTo _object} || {!isNull objectParent _object}) exitWith {};
                    // (on the ground under where it was held: what is carried was held up in front of him)
                    (0 boundingBoxReal _object) params ["_min"];
                    ([_at, _at select 2, _object, objNull] call acme_sked_fnc_dragSupport) params ["_z", "_normal"];
                    private _flat = vectorNormalized (_dir vectorDiff (_normal vectorMultiply (_dir vectorDotProduct _normal)));
                    ["acme_drag_setDown", [_object, [_at select 0, _at select 1, _z - (_min select 2) + 0.02], _flat, _normal], _object] call CBA_fnc_targetEvent;
                }, [_object, _before select 1, _before select 2], 0.2] call CBA_fnc_waitAndExecute;
            };
        };
        if (isNull objectParent _unit) then {
            acme_aceHold_history pushBack [_feet, getPosWorld _object, vectorDir _object, vectorUp _object];
            if (count acme_aceHold_history > 5) then {acme_aceHold_history deleteAt 0;};
        };
    }, 0.1] call CBA_fnc_addPerFrameHandler;
    // Jogging with what he drags or carries (fn_dragPace.sqf) costs a man several times the effort, with ACE's
    // fatigue on.
    if (!isNil "ace_advanced_fatigue_fnc_addDutyFactor") then {
        ["acme_drag_jog", {
            [1, missionNamespace getVariable ["acme_drag_jogDuty", 3.5]] select (ACE_player getVariable ["acme_drag_jogging", false])
        }] call ace_advanced_fatigue_fnc_addDutyFactor;
    };
    // dust under what is dragged, on this machine for itself (fn_dragDustLocal.sqf)
    acme_drag_dustNear = [];
    [{call acme_sked_fnc_dragDustLocal}, 0.12] call CBA_fnc_addPerFrameHandler;
    // and its sound, on this machine for itself (fn_dragSoundLocal.sqf)
    acme_drag_soundNear = [];
    [{call acme_sked_fnc_dragSoundLocal}, 0.12] call CBA_fnc_addPerFrameHandler;
    // B426: a wheeled carrier's rolling, every frame, as a vehicle's tyres sound (fn_cartSoundLocal.sqf)
    acme_cartSound_near = [];
    [{call acme_sked_fnc_cartSoundLocal}, 0] call CBA_fnc_addPerFrameHandler;
    // "Drag behind you" on things, inside each thing's own menu (fn_dragAction.sqf says why). Not on the
    // litters (their classes have the action), on things with a menu root of their own (their addons add it
    // there) and on things nobody is to take away (parts of a medical chest, hanging bags, rope ends).
    private _front = ["acme_frontLift","Lift in Front","\acm_extended\ui\actions\lift_ca.paa",
        {[_player,"frontLift",_target] call acme_sked_fnc_request},
        // (B422: not on a Talon II: its middle has ACE's own Carry instead, with ACE's finer height control, Talon.hpp)
        {[_player,_target] call acme_sked_fnc_frontCan && {!(typeOf _target in ["ACME_Talon_Open","ACME_Talon_Occupied"])}}] call ace_interact_menu_fnc_createAction;
    ["ThingX",0,["ACE_MainActions"],_front,true] call ace_interact_menu_fnc_addActionToClass;
    // (B445: Lift in Front is set down with a right click, as every other carry: acme_sked_cancelClick below; its "Set
    // down here" self action is gone)
    ["ThingX", 0, ["ACE_MainActions"], call acme_sked_fnc_dragAction, true,
        ["ACME_SKED_Base", "ACME_AccuvacRescue", "ACME_MedicalChestCargo", "ACME_MedicalChestLid", "ACME_MedicalChest8Drawers",
            "ACME_IVBagObject", "ACME_RopeHelper"]] call ace_interact_menu_fnc_addActionToClass;
};
if (isServer) then {
    // Every drag [rescuer, target, since when] is watched, so that nothing stays marked as dragged, and claimed,
    // when the rescuer's machine did not end it itself: it never started, it crashed, or some mod moved or
    // removed a unit in a way that raises none of the events below.
    acme_drag_active = [];
    // every carrier ever made [carrier, when]: one whose drag is over ten seconds on is a leftover
    acme_drag_carriers = [];
    ["acme_drag_carrierMade", {
        params ["_carrier"];
        if (!isNull _carrier) then {acme_drag_carriers pushBack [_carrier, serverTime];};
    }] call CBA_fnc_addEventHandler;
    [{
        acme_drag_carriers = acme_drag_carriers select {
            _x params ["_carrier", "_made", ["_looseAt", -1]];
            if (isNull _carrier) then {false} else {
                // (2026-12-11: a carrier hangs on nothing; it is set in the world while its rescuer drags)
                private _held = {
                    private _by = _carrier getVariable ["acme_drag_unit", objNull];
                    !isNull _by && {alive _by} && {!isNull (_by getVariable ["acme_drag_target", objNull])} && {(attachedObjects _carrier) isNotEqualTo []}
                };
                if (serverTime - _made <= 10 || {call _held}) exitWith {_x set [2, -1]; true};
                // Let go a moment ago: the rescuer's machine still lowers the litter on it (fn_dragStop.sqf). Taken away
                // in that half second, the litter was let go in the air, and now and then it stayed there (measured
                // 2026-12-24: a Talon carried by two hung 0.52 m up). It has 3 s for that.
                if (_looseAt < 0) exitWith {_x set [2, serverTime]; true};
                if (serverTime - _looseAt < 3) exitWith {true};
                {[_x, objNull] call acme_sked_fnc_dragFree;} forEach (attachedObjects _carrier);
                if (!isNull _carrier) then {deleteVehicle _carrier;};
                false
            }
        };
        acme_drag_active = acme_drag_active select {
            _x params ["_unit", "_target", "_since"];
            if (isNull _target) then {
                if (!isNull _unit && {isNull (_unit getVariable ["acme_drag_target", objNull])}) then {_unit setVariable ["acme_drag_target", nil, true];};
                false
            } else {
                if (isNull _unit) then {
                    // the rescuer no longer exists: free what he had
                    if (isNull (_target getVariable ["acme_drag_by", objNull])) then {
                        [_target, objNull] call acme_sked_fnc_dragFree;
                        private _clone = _target getVariable ["acme_drag_clone", objNull];
                        if (!isNull _clone) then {
                            [_clone, objNull] call acme_sked_fnc_dragFree;
                            [objNull, _clone, false] call ace_dragging_fnc_deleteClone;
                            _target setVariable ["acme_drag_clone", nil, true];
                        };
                        _target setVariable ["acme_drag_by", nil, true];
                        [objNull, _target, true] call ace_common_fnc_claim;
                        if (typeOf _target == "ACME_WheeledLitterCarrier") then {
                            _target animateSource ["released", 0];
                            _target setVariable ["acme_cartOperator", nil, true];
                            _target setVariable ["ace_cargo_canLoad", isNull (_target getVariable ["acme_cartLitter", objNull]), true];
                        };
                        ["drag ended by the watch (rescuer gone)", _target, objNull, []] call acme_sked_fnc_traceTransport;
                    };
                    false
                } else {
                    if ((_unit getVariable ["acme_drag_target", objNull]) isNotEqualTo _target) then {
                        false       // ended in the ordinary way
                    } else {
                        private _body = _target getVariable ["acme_drag_clone", objNull];
                        if (isNull _body) then {_body = _target;};
                        // a second rescuer at its foot end who cannot go on lets go
                        private _rear = _target getVariable ["acme_carry_rear", objNull];
                        if (!isNull _rear && {!alive _rear || {_rear getVariable ["ACE_isUnconscious", false]} || {!isNull objectParent _rear}}) then {
                            [_rear] call acme_sked_fnc_carrySrvEnd;
                        };
                        // (it hangs on its carrier, and the carrier is his)
                        private _holder = attachedTo _body;
                        if (_holder getVariable ["acme_drag_carrier", false]) then {
                            _holder = _holder getVariable ["acme_drag_unit", objNull];
                        };
                        private _over = !alive _unit || {_unit getVariable ["ACE_isUnconscious", false]} || {!isNull objectParent _unit}
                            || {serverTime - _since > 8 && {_holder isNotEqualTo _unit}};
                        if (_over) then {
                            ["drag ended by the watch", _target, _unit, []] call acme_sked_fnc_traceTransport;
                            [_unit] call acme_sked_fnc_dragSrvEnd;
                        };
                        !_over
                    }
                }
            }
        };
    }, 2] call CBA_fnc_addPerFrameHandler;
    // A rescuer who dies, goes down, gets into a vehicle or leaves lets go; a dragged thing that is deleted frees them.
    ["CAManBase", "Killed", {
        params ["_unit"];
        if (!isNull (_unit getVariable ["acme_drag_target", objNull])) then {[_unit] call acme_sked_fnc_dragSrvEnd;};
    }] call CBA_fnc_addClassEventHandler;
    ["CAManBase", "Deleted", {
        params ["_unit"];
        if (!isNull (_unit getVariable ["acme_drag_target", objNull])) then {[_unit] call acme_sked_fnc_dragSrvEnd;};
    }] call CBA_fnc_addClassEventHandler;
    addMissionEventHandler ["HandleDisconnect", {
        params ["_unit"];
        if (!isNull (_unit getVariable ["acme_drag_target", objNull])) then {[_unit] call acme_sked_fnc_dragSrvEnd;};
        // B451: the one at a Talon's foot end. His unit can stay in the world, alive, as AI: the watch above lets go only
        // one who is dead, out or in a vehicle, and he stayed fixed to the drag's carrier. (The litter somebody lifted in
        // front needs nothing here: fn_frontCarry.sqf sees within a quarter of a second that no player has him any more.)
        if (!isNull (_unit getVariable ["acme_carry_litter", objNull])) then {
            [_unit] call acme_sked_fnc_carrySrvEnd;
            if ((attachedTo _unit) getVariable ["acme_drag_carrier", false]) then {detach _unit;};
        };
        // (One who stays as AI could only walk from then on: just the machine that is gone would have ended that.)
        if (!isNull _unit && {alive _unit}) then {
            {
                [_unit, "forceWalk", _x, false] call ace_common_fnc_statusEffect_set;
                [_unit, "blockSprint", _x, false] call ace_common_fnc_statusEffect_set;
            } forEach ["acme_drag", "acme_carry", "acme_sked", "acme_frontCarry"];
        };
        false
    }];
};
["CAManBase", "GetInMan", {
    params ["_unit"];
    if (local _unit && {!isNil {_unit getVariable "acme_drag_state"}}) then {[_unit, true] call acme_sked_fnc_dragStop;};
}] call CBA_fnc_addClassEventHandler;

// ACE drag of a loaded SKED (on the dragger's machine): the casualty rides with the dragger while the SKED
// is attached to them, and goes back onto the SKED when it is put down. The re-attach reads what the SKED
// is attached to when it runs, so the order of these calls does not matter.
{
    [_x, {
        params ["_unit", "_target"];
        if !(_target isKindOf "ACME_SKED_Wrapped") exitWith {};
        private _patient = _target getVariable ["acme_sked_patient", objNull];
        if (isNull _patient) exitWith {};
        ["ACE drag changed", _target, _unit, [attachedTo _target, attachedTo _patient]] call acme_sked_fnc_traceTransport;
        // (B437: next frame, not at once: when the server's word to his machine lets go of it, fn_applyLocal.sqf aceDrop,
        // fn_request.sqf sends nothing from inside that word)
        [{[_this select 0, "reposition", _this select 1] call acme_sked_fnc_request}, [_unit, _target]] call CBA_fnc_execNextFrame;
        [{[_this select 0, "reposition", _this select 1] call acme_sked_fnc_request}, [_unit, _target], 0.8] call CBA_fnc_waitAndExecute;
    }] call CBA_fnc_addEventHandler;
} forEach ["ace_dragging_startedDrag", "ace_dragging_stoppedDrag", "ace_dragging_startedCarry", "ace_dragging_stoppedCarry"];
// B422: a Talon II put down with ACE's Carry over an empty, parked wheeled carrier is lowered into its clamps
// (fn_carrierCommand.sqf, carryDock; the server decides whether it is over one).
["ace_dragging_stoppedCarry", {
    params ["_unit", "_target", ["_loaded", false]];
    if (!local _unit || {_loaded} || {isNull _target} || {!(typeOf _target in ["ACME_Talon_Open", "ACME_Talon_Occupied"])}) exitWith {};
    if ((nearestObjects [_target, ["ACME_WheeledLitterCarrier"], 2.5]) isEqualTo []) exitWith {};
    // B437: where he let go of it, as he saw it (ACE sets it on the ground where it is local and it falls from there):
    // the server lowers it into the clamps from there (fn_carrierCommand.sqf, carryDock)
    _target setVariable ["acme_carryDrop", [serverTime, getPosWorldVisual _target, vectorDirVisual _target, vectorUpVisual _target], true];
    // (next frame: when he lets go from the carrier's menu, this runs inside the server's word to his machine
    // (fn_applyLocal.sqf aceDrop), where fn_request.sqf sends nothing on: B437's first runs never docked)
    [{_this call acme_sked_fnc_request}, [_unit, "carryDock", _target]] call CBA_fnc_execNextFrame;
}] call CBA_fnc_addEventHandler;
// B437: a Talon taken up with ACE's Carry is held at the height it has when taken from the ground, wherever it was taken
// from. (ACE adds how high its middle stood over his feet when he took it: taken off the wheeled carrier it rode 0.8 m
// higher than from the ground, "held high above" the carrier, B436.)
["ace_dragging_startedCarry", {
    params ["_unit", "_target"];
    if (!local _unit || {isNull _target} || {!(typeOf _target in ["ACME_Talon_Open", "ACME_Talon_Occupied"])}
        || {(attachedTo _target) isNotEqualTo _unit}) exitWith {};
    private _at = +(_target getVariable ["ace_dragging_carryPosition", getArray (configOf _target >> "ace_dragging_carryPosition")]);
    if (count _at != 3) exitWith {};
    _at set [2, (_at select 2) - (((boundingBoxReal _target) select 0) select 2)];
    _target attachTo [_unit, _at];
    ["ace_common_setDir", [_target, _target getVariable ["ace_dragging_carryDirection", 0]], _target] call CBA_fnc_targetEvent;
}] call CBA_fnc_addEventHandler;

// Vehicles. A strapped casualty put into a vehicle (by "Load into vehicle" or ACE "Load Patient") goes in
// without the SKED, which is stowed with them; when they are unloaded, the SKED comes back round them.
// A rescuer holding a handle who gets into a vehicle lets go first.
["CAManBase", "GetInMan", {
    params ["_unit"];
    if (!local _unit) exitWith {};
    if (!isNull (_unit getVariable ["acme_sked_bearing", objNull])) then {[_unit, "letGo"] call acme_sked_fnc_request};
    [_unit] call acme_sked_fnc_resumeFall;
    if (isNull (_unit getVariable ["acme_sked_litter", objNull])) exitWith {};
    [_unit, "stow"] call acme_sked_fnc_request;
    // The server can see the seat change after the first request from the casualty owner.
    [{[_this, "stow"] call acme_sked_fnc_request}, _unit, 0.8] call CBA_fnc_waitAndExecute;
}] call CBA_fnc_addClassEventHandler;
["CAManBase", "GetOutMan", {
    params ["_unit"];
    if (!local _unit || {!(_unit getVariable ["acme_sked_stowed", false])}) exitWith {};
    // ACE moves the unloaded casualty to its unload position just after they leave the seat.
    [{[_this, "restore"] call acme_sked_fnc_request}, _unit, 1.5] call CBA_fnc_waitAndExecute;
}] call CBA_fnc_addClassEventHandler;

// Corpse physics are local to each machine. Keep the existing litter-relative attachment.
["acme_sked_securedDeath", {
    params ["_unit", "_litter", "_pose"];
    if (isNull _unit || {isNull _litter} || {!isNull objectParent _unit}
        || {(_unit getVariable ["acme_sked_litter",objNull]) isNotEqualTo _litter}) exitWith {};
    _unit switchMove _pose;
    _unit awake false;
}] call CBA_fnc_addEventHandler;

// A rescuer on a handle who is killed or knocked out lets go.
["CAManBase", "Killed", {
    params ["_unit"];
    if (local _unit) then {
        private _pose = [_unit] call acme_sked_fnc_securedPose;
        if (_pose != "") then {
            _unit setVariable ["acme_sked_diedSecured",true,true];
            if (_unit getVariable ["acme_sked_deferredFall",false]) then {_unit setVariable ["acme_sked_deferredFall",nil,true];};
            ["acme_sked_securedDeath", [_unit, _unit getVariable "acme_sked_litter", _pose]] call CBA_fnc_globalEvent;
        };
    };
    if (local _unit && {!isNull (_unit getVariable ["acme_sked_bearing", objNull])}) then {
        [_unit, "letGo"] call acme_sked_fnc_request;
    };
}] call CBA_fnc_addClassEventHandler;
// With ACE's respawn setting "Save Gear" a player gets back at his respawn what he had on when he died. One who died
// strapped on a litter or in the HPMK-I had nothing on: what he owns is noted instead (fn_ownLoadout.sqf).
["ace_respawn_saveGear", {
    private _unit = _this param [0, objNull];
    private _had = _unit getVariable ["ace_respawn_unitGear", []];
    if (count _had != 2) exitWith {};
    private _owns = [_unit, _had] call acme_sked_fnc_ownLoadout;
    _unit setVariable ["ace_respawn_unitGear", _owns];
    // (and the weapon in his hands was noted from an unarmed man: without that ACE lets the game choose)
    if (((_owns select 0) select [0, 3]) isNotEqualTo ((_had select 0) select [0, 3])) then {_unit setVariable ["ace_respawn_activeWeaponAndMuzzle", nil];};
}] call CBA_fnc_addEventHandler;
["ace_unconscious", {
    params ["_unit", "_active"];
    // Moving the simulation origin during the initial fall can leave the rendered
    // ragdoll on the ground even after the patient is attached to a flying aircraft.
    _unit setVariable ["acme_sked_fallUntil", [0, serverTime + 9] select (_active && {isNull (_unit getVariable ["acme_sked_litter", objNull])}), isServer];
    if (_active && {local _unit} && {!isNull (_unit getVariable ["acme_sked_bearing", objNull])}) then {
        [_unit, "letGo"] call acme_sked_fnc_request;
    };
}] call CBA_fnc_addEventHandler;
// B451: a rescuer who is handcuffed or surrenders lets go of everything (fn_handsLetGo.sqf), as ACE's own drag and carry
// do on this event. ACE raises it on every machine, for both. A frame later, as a mission can handcuff him with a
// remote call, inside which fn_request.sqf sends nothing; and once more after a second, for what the server was just
// giving him when it happened.
["ace_captiveStatusChanged", {
    params ["_unit", "_captive"];
    if (!_captive || {!local _unit}) exitWith {};
    private _letGo = {
        params ["_unit"];
        if ([_unit] call acme_sked_fnc_isCaptive) then {[_unit] call acme_sked_fnc_handsLetGo;};
    };
    [_letGo, [_unit]] call CBA_fnc_execNextFrame;
    [_letGo, [_unit], 1] call CBA_fnc_waitAndExecute;
}] call CBA_fnc_addEventHandler;

["ace_medical_FullHeal", {
    params ["_patient"];
    private _litter = _patient getVariable ["acme_sked_litter",objNull];
    if (!local _patient || {isNull _litter}) exitWith {};
    [{
        params ["_patient","_litter"];
        if (!isNull _litter && {(_patient getVariable ["acme_sked_litter",objNull]) isEqualTo _litter}) then {
            [_patient] call acme_sked_fnc_holdWake;
        };
    },[_patient,_litter]] call CBA_fnc_execNextFrame;
}] call CBA_fnc_addEventHandler;

// A strapped casualty who changes owner (player leaves, AI takes over) keeps the pose guard.
["CAManBase", "Local", {
    params ["_unit", "_isLocal"];
    // (his owner left in the moment he was unstrapped: the order that lets him go, dresses him and ends his held back
    // fall, fn_releaseLocal.sqf, went to that machine, and nobody could strap him in again)
    if (_isLocal && {_unit getVariable ["acme_sked_deferredFall", false]} && {isNull (_unit getVariable ["acme_sked_litter", objNull])}) then {
        [{
            // (an ordinary release has ended it by now. Not while somebody drags or carries him: a fall that starts then
            // does not end on the machine of a player who joined later)
            [{
                params ["_unit"];
                isNull _unit || {!local _unit} || {!(_unit getVariable ["acme_sked_deferredFall", false])}
                    || {!isNull (_unit getVariable ["acme_sked_litter", objNull])}
                    || {isNull attachedTo _unit} || {[attachedTo _unit] call acme_sked_fnc_isFieldCot}
            }, {
                params ["_unit"];
                if (!isNull _unit && {_unit getVariable ["acme_sked_deferredFall", false]}) then {
                    [_unit, objNull] call acme_sked_fnc_releaseLocal;   // (looks itself whether he is local and on no litter)
                };
            }, _this] call CBA_fnc_waitUntilAndExecute;
        }, [_unit], 2] call CBA_fnc_waitAndExecute;
    };
    // v1.4.1.2: the machine that was loading him into a seat left before it could end that (fn_loadLocal.sqf, 3 s):
    // the mark stayed, and nobody could unstrap, lift or drag him any more
    if (_isLocal && {_unit getVariable ["acme_sked_loading", false]}) then {
        [{
            params ["_unit"];
            if (local _unit && {_unit getVariable ["acme_sked_loading", false]}) then {_unit setVariable ["acme_sked_loading", nil, true];};
        }, [_unit], 4] call CBA_fnc_waitAndExecute;
    };
    private _litter = _unit getVariable ["acme_sked_litter", objNull];
    if (_isLocal && {!isNull _litter}) then {
        if ((_litter getVariable ["acme_sked_attach",[]]) isEqualTo []) then {
            [_unit,_litter] call acme_sked_fnc_attachLocal;
        } else {[_unit] call acme_sked_fnc_poseGuard;};
    };
}] call CBA_fnc_addClassEventHandler;

// Joining in progress: ACE makes every dead body draggable on this machine when it starts, which can come
// after the JIP "not draggable" for a body strapped in a SKED. Turn it off again here, locally.
if (hasInterface) then {
    [{
        {
            if (!isNull (_x getVariable ["acme_sked_litter", objNull])) then {
                [_x, false] call ace_dragging_fnc_setDraggable;
                [_x, false] call ace_dragging_fnc_setCarryable;
            };
        } forEach (allDeadMen + allUnits);
    }, [], 2] call CBA_fnc_waitAndExecute;
};

if (isServer && {(missionNamespace getVariable ["acme_sked_debug", false]) || (!isNil "ACME_fnc_debugEnabled" && {call ACME_fnc_debugEnabled})}) then {diag_log "[ACME] SKED assets and ACE transport actions registered";};

if (hasInterface) then {
    ["MouseZChanged", {
        params ["_display","_delta"];
        if (dialog || {visibleMap} || {_delta == 0}) exitWith {false};
        [[-0.1,0.1] select (_delta > 0)] call acme_sked_fnc_adjustCarryHeight
    }] call CBA_fnc_addDisplayHandler;

    // (B443c: the handler's code is acme_sked_cancelClick, so that a hidden test can click it: [display, 1])
    acme_sked_cancelClick = {
        params ["_display","_button"];
        if (_button != 1 || {dialog} || {visibleMap}) exitWith {false};
        private _unit = call ace_common_fnc_player;
        private _lead = !isNil {_unit getVariable "acme_drag_state"};
        private _rear = (_unit getVariable ["acme_carry_pfh",-1]) >= 0;
        // B443c: a team lift too, for either of the two: set down while it is lifted, else let go of the handle (as
        // every other carry is ended: "the set down button should congruent with everything else when canceling and be
        // right click instead of a self interaction", 2026-12-13). The hint says which (fn_bearerLocal.sqf).
        private _held = _unit getVariable ["acme_sked_bearing",objNull];
        if (!_lead && {!_rear} && {isNull (_unit getVariable ["acme_frontObject",objNull])} && {!isNull _held}) exitWith {
            _display setVariable ["ACME_cancelMouseUp",true];
            if (time - (_unit getVariable ["acme_sked_cancelSent",-10]) > 1) then {
                _unit setVariable ["acme_sked_cancelSent",time];
                if (_held getVariable ["acme_sked_lifted",false]) then {[_unit,_held] call acme_sked_fnc_setDown;} else {[_unit] call acme_sked_fnc_letGo;};
            };
            true
        };
        // B445: Lift in Front is set down with the right mouse button too, like letting go of a drag ("it needs to be
        // easier to set down when carrying them ... congruent with everything else when canceling and be right click",
        // mavis 2026-12-13). Until now only the scroll menu or a self interaction set it down.
        private _front = _unit getVariable ["acme_frontObject",objNull];
        if (!_lead && {!_rear} && {isNull _front}) exitWith {false};
        _display setVariable ["ACME_cancelMouseUp",true];
        if (_lead) exitWith {[_unit,true] call acme_sked_fnc_dragStop; true};
        // (v1.4.1.2 smoke: the foot end's right click sets the litter down for both, as the head end's does. It let
        // go of the foot end alone before, and the head end dragged on. The server stops the head end's drag, which
        // ends the foot end too: fn_request.sqf "carryRearDown".)
        if (_rear) exitWith {
            if (time - (_unit getVariable ["acme_carryDownSent",-10]) > 1) then {
                _unit setVariable ["acme_carryDownSent",time];
                [_unit,"carryRearDown"] call acme_sked_fnc_request;
            };
            true
        };
        // (a second click within a second, before the server answers, sends nothing more)
        if (time - (_unit getVariable ["acme_frontPlaceSent",-10]) > 1) then {
            _unit setVariable ["acme_frontPlaceSent",time];
            [_unit,"frontPlace",_front] call acme_sked_fnc_request;
        };
        true
    };
    ["MouseButtonDown", {_this call acme_sked_cancelClick}] call CBA_fnc_addDisplayHandler;

    // B452: a litter held at its ends is lifted with a left click ("Lift Litter" lies deep in the self menu, and stays there).
    // Only with empty hands: a weapon he has drawn again shoots, and lifts nothing. (A code of its own, as the one above.)
    acme_sked_liftClick = {
        params ["_display","_button"];
        if (_button != 0 || {dialog} || {visibleMap} || {(missionNamespace getVariable ["ace_interact_menu_openedMenuType",-1]) >= 0}) exitWith {false};
        private _unit = call ace_common_fnc_player;
        private _held = _unit getVariable ["acme_sked_bearing",objNull];
        if (isNull _held || {_held getVariable ["acme_sked_side",false]} || {currentWeapon _unit != ""}
            || {!isNil {_display getVariable "acme_transferSelection"}} || {!isNil {_display getVariable "acme_poleAdjust"}}
            || {_unit getVariable ["ace_advanced_throwing_inHand",false]}
            // (the click that throws: ACE's own handler may run first and has then put the grenade out of the hand already)
            || {CBA_missionTime - (_unit getVariable ["ace_advanced_throwing_lastThrownTime",-10]) < 0.5}
            || {!([_unit] call acme_sked_fnc_canLift)}) exitWith {false};
        // (a second click before the server has answered sends nothing more)
        if (time - (_unit getVariable ["acme_sked_liftSent",-10]) > 1) then {
            _unit setVariable ["acme_sked_liftSent",time];
            [_unit] call acme_sked_fnc_lift;
        };
        true
    };
    ["MouseButtonDown", {_this call acme_sked_liftClick}] call CBA_fnc_addDisplayHandler;
};

if (hasInterface) then {
    ["ACME_SKED_Wrapped","InitPost",{[_this#0] call acme_sked_fnc_hoistDraw},true,[],true] call CBA_fnc_addClassEventHandler;
};

// Hatchet assigns its rope-end physics body to the machine flying the aircraft.
["acme_sked_slingReach",acme_sked_fnc_hoistReach] call CBA_fnc_addEventHandler;
if (isClass (configFile >> "CfgVehicles" >> "vtx_hook_helper")) then {
    ["vtx_hook_helper","InitPost",{
        [{
            params ["_helper","_id"];
            if (isNull _helper) exitWith {[_id] call CBA_fnc_removePerFrameHandler};
            if (!local _helper || {!isNil {_helper getVariable "acme_sked_emptyHookMass"}}) exitWith {};
            // The empty rope end can accumulate torsion even in a still hover.
            // Remove twist about the vertical while keeping pitch, roll and translation.
            private _spin = angularVelocity _helper;
            private _yawRate = _spin#2;
            if (abs _yawRate > .015) then {
                _spin set [2,((_yawRate*exp(-5*diag_deltaTime)) max -.25) min .25];
                _helper setAngularVelocity _spin;
            };
        },0,_this#0] call CBA_fnc_addPerFrameHandler;
    },true,[],true] call CBA_fnc_addClassEventHandler;
};
["acme_sked_seatHook",{
    params ["_hook","_litter","_yaw"];
    if (!local _hook || {typeOf _hook != "vtx_hook"} || {isNull _litter}) exitWith {};
    private _bearing = attachedTo _hook;
    if (isNull _bearing || {_hook getVariable ["acme_sked_seating",false]}) exitWith {};
    _hook setVariable ["acme_sked_seating",true];
    private _targetYaw = _yaw-90;
    if (abs ((_targetYaw-getDir _hook+540) mod 360-180) > 90) then {_targetYaw = _targetYaw+180};
    [{
        params ["_args","_id"];
        _args params ["_hook","_litter","_bearing","_targetYaw","_lastTime","_axis","_pin"];
        if (isNull _hook || {isNull _litter} || {!local _hook} || {attachedTo _hook != _bearing}
            || {!(_litter in [_hook getVariable ["acme_slingReserved",objNull],_hook getVariable ["vtx_attachedUnit",objNull]])}) exitWith {
            // A free swivel retains the bearing at which the rescuer released it.
            _hook setVariable ["acme_sked_seating",nil];
            [_id] call CBA_fnc_removePerFrameHandler;
        };
        // Use a fixed world bearing. Reading the heading from the suspended
        // board feeds the swivel's own rotation back through its child pivot.
        private _yaw = getDir _hook;
        private _error = (_targetYaw-_yaw+540) mod 360-180;
        private _limit = 40*((time-_lastTime) max 0 min .10);
        _args set [4,time];
        _yaw = _yaw + ((_error max (-_limit)) min _limit);
        private _forward = _bearing vectorWorldToModel [sin _yaw,cos _yaw,0];
        private _up = _bearing vectorWorldToModel [0,0,1];
        if ((_litter getVariable ["acme_hoistVisual",""]) == "loaded") then {
            // Swivel around the line from the hook origin to the occupied saddle.
            // This keeps that point fixed in cable-helper space as the cable tilts.
            if (_axis isEqualTo []) then {
                _axis = vectorNormalized (_bearing vectorWorldToModel (_hook vectorModelToWorld _pin));
                _args set [5,_axis];
            };
            private _across = _axis vectorCrossProduct _forward;
            if (vectorMagnitude _across < .01) then {
                _across = _axis vectorCrossProduct (_bearing vectorWorldToModel vectorDir _hook);
            };
            private _radial = (vectorNormalized _across) vectorCrossProduct _axis;
            // hookPoint lies in the model Y/Z plane. Rebuild both axes so
            // forward*pinY + up*pinZ always lands on the same bearing.
            private _unitPin = vectorNormalized _pin;
            _forward = (_radial vectorMultiply (_unitPin#2)) vectorAdd (_axis vectorMultiply (_unitPin#1));
            _up = (_axis vectorMultiply (_unitPin#2)) vectorDiff (_radial vectorMultiply (_unitPin#1));
        } else {
            if (_axis isNotEqualTo []) then {_args set [5,[]]};
        };
        _hook setVectorDirAndUp [_forward,_up];
    },0,[_hook,_litter,_bearing,_targetYaw,time,[],getArray (configFile >> "ACME_HoistPaths" >> "hookPoint")]] call CBA_fnc_addPerFrameHandler;
}] call CBA_fnc_addEventHandler;

["acme_sked_hoistMass",{
    params ["_helper","_load"];
    if (isNull _helper || {!local _helper} || {typeOf _helper != "vtx_hook_helper"}) exitWith {};
    private _empty = _helper getVariable ["acme_sked_emptyHookMass",getMass _helper];
    if (_load > 0) then {
        _helper setVariable ["acme_sked_emptyHookMass",_empty,true];
        _helper setMass (_empty+(_load min 180));
        // An occupied bridle resists the bare hook's free spin. Damp only
        // angular velocity on the rope owner; PhysX retains all translation.
        _helper setAngularVelocity [0,0,0];
        if (isNil {_helper getVariable "acme_sked_swivelPFH"}) then {
            private _id = [{
                params ["_helper","_id"];
                if (isNull _helper || {!local _helper} || {isNil {_helper getVariable "acme_sked_emptyHookMass"}}) exitWith {
                    _helper setVariable ["acme_sked_swivelPFH",nil];
                    [_id] call CBA_fnc_removePerFrameHandler;
                };
                private _spin = angularVelocity _helper;
                private _speed = vectorMagnitude _spin;
                if (_speed>.012) then {
                    _helper setAngularVelocity (_spin vectorMultiply ((.12 min (_speed*exp(-8*diag_deltaTime)))/_speed));
                };
            },0,_helper] call CBA_fnc_addPerFrameHandler;
            _helper setVariable ["acme_sked_swivelPFH",_id];
        };
    } else {
        _helper setMass _empty;
        _helper setVariable ["acme_sked_emptyHookMass",nil,true];
    };
    _helper awake true;
}] call CBA_fnc_addEventHandler;
// The Talon II carry bag (fn_talonBag.sqf): the model that suits the backpack (or none) is worn, and it is never in the hands.
if (hasInterface) then {
    // and each machine draws the worn bag itself, on the wearer's spine (fn_talonWorn.sqf); its own player at once
    ["init"] call acme_sked_fnc_talonWorn;
    ["loadout", {
        ["fit", _this select 0] call acme_sked_fnc_talonBag;
        ["unit", _this select 0] call acme_sked_fnc_talonWorn;
    }, true] call CBA_fnc_addPlayerEventHandler;
    {
        [_x, {["unit", _this select 0] call acme_sked_fnc_talonWorn}] call CBA_fnc_addPlayerEventHandler;
    } forEach ["vehicle", "cameraView", "unit"];
    ["weapon", {
        params ["_unit", "_weapon"];
        if (_weapon in ["ACME_TalonCarryBag", "ACME_TalonCarryBag_Pack", "ACME_SKEDCarryBag"]) then {
            private _other = [primaryWeapon _unit, handgunWeapon _unit] select {_x != ""};
            if (_other isEqualTo []) then {_unit action ["SwitchWeapon", _unit, _unit, 299]} else {_unit selectWeapon (_other select 0)};
        };
    }, true] call CBA_fnc_addPlayerEventHandler;
};

// B439: a casualty, his litter or its carrier starts to be moved (fn_moveStart.sqf: one event, where the move is
// accepted). On every machine: the CPR, bagging or other held treatment (ACM's continuous actions: direct pressure,
// the raised head, ...) that this machine's provider does on him ends at once ("ensure that fixed animations like CPR
// or BVM cancel immediately if the litter is moved by someone", 2026-12-12). Until now CPR ended only once he was
// 1.5 m away, the provider fixed to the litter and carried along in the pose meanwhile. On the server: an HPMK laid
// out under him is wrapped (fn_moveWrap.sqf). Nothing per frame: the CPR controller already reads its cancel flag.
// B451: whoever bags him on a litter that is wheeled, carried or lifted walks along with it and goes on (exo's
// suggestion, "sync up BVM guy while walking so we can deliver breaths during evac"): ACME_fnc_bvmWalk decides.
["acme_patient_moving", {
    params [["_patient", objNull], ["_kind", ""]];
    if (isNull _patient) exitWith {};
    // (the treatment it ends reopens no medical menu: ACM core's openMedicalMenu)
    _patient setVariable ["ACME_movedAt", CBA_missionTime];
    private _ended = false;
    private _session = missionNamespace getVariable ["ACM_circulation_CPR_LocalSession", []];
    if (count _session == 3 && {(_session select 1) isEqualTo _patient} && {!isNull (_session select 0)} && {local (_session select 0)}) then {
        (_session select 0) setVariable ["ACM_circulation_CPR_Cancel", true];
        _ended = true;
    };
    private _medic = call ACME_fnc_controlledProvider;
    if (!isNull _medic && {missionNamespace getVariable ["ACM_core_ContinuousAction_Active", false]}
        && {((_medic getVariable ["ACM_core_ContinuousAction_Session", []]) param [0, objNull]) isEqualTo _patient}
        && {!([_medic, _patient, "offer", _kind] call ACME_fnc_bvmWalk)}) then {
        [false] call ACM_core_fnc_setContinuousActionActive;
        _ended = true;
    };
    if (_ended && {hasInterface} && {!isNull _medic} && {local _medic}) then {
        ["Stopped: the casualty is being moved.", 2, _medic] call ace_common_fnc_displayTextStructured;
    };
    if (isServer) then {[_patient] call acme_sked_fnc_moveWrap;};
}] call CBA_fnc_addEventHandler;
// ACE's own drag and carry of the body: told where it starts, on the dragger's machine (ACE's API events).
{
    [_x, {
        params ["_unit", "_target"];
        if (!isNull _target && {_target isKindOf "CAManBase" || {_target isKindOf "ACME_SKED_Wrapped"}}) then {
            [_target, ["aceDrag", "aceCarry"] select (_thisArgs == "ace_dragging_setupCarry")] call acme_sked_fnc_moveStart;
        };
        [_unit] call acme_sked_fnc_handsTaken;
    }, _x] call CBA_fnc_addEventHandlerArgs;
} forEach ["ace_dragging_setupDrag", "ace_dragging_setupCarry"];

// Arma can keep a standing player idle on the gesture layer after a zero-blend
// switch, even one made outside ACME. A resting idle is normal. Require the same
// idle to contradict ordinary locomotion or stance across several samples.
if (hasInterface && {isNil "acme_sked_idlePFH"}) then {
    private _staleIdle = {
        params ["_layer","_move"];
        if (_layer find "aidlpercmstp" != 0 || {_layer find "_player" < 0} || {_move find "amov" != 0}) exitWith {false};
        private _stance = _move select [4,4];
        private _gait = _move select [8,4];
        _stance in ["perc","pknl","ppne"] && {
            _gait in ["mwlk","mtac","mrun","meva","mspr","mslo"] || {_gait == "mstp" && {_stance != "perc"}}
        }
    };
    private _eligible = {
        params ["_unit"];
        !isNull _unit && {local _unit} && {alive _unit} && {_unit == (call ace_common_fnc_player)}
            && {isNull objectParent _unit} && {isNull attachedTo _unit}
            && {lifeState _unit != "INCAPACITATED"} && {!(_unit getVariable ["ACE_isUnconscious",false])}
    };
    acme_sked_idlePFH = [{
        params ["_args"];
        _args params ["_staleIdle","_eligible","_last","_idle","_since"];
        private _unit = call ace_common_fnc_player;
        private _layer = toLowerANSI gestureState _unit;
        if (!([_layer,toLowerANSI animationState _unit] call _staleIdle) || {!([_unit] call _eligible)}) exitWith {
            _args set [2,objNull];
        };
        if (_unit != _last || {_layer != _idle}) exitWith {
            _args set [2,_unit];
            _args set [3,_layer];
            _args set [4,CBA_missionTime];
        };
        if (CBA_missionTime - _since < .25) exitWith {};
        _args set [2,objNull];
        diag_log format ["[ACME] Clearing stuck gesture %1 over %2",_layer,animationState _unit];
        _unit switchGesture ["GestureEmpty",0,1,false];
        // A second, finite gesture lets the graph return to <none>. Yield to
        // any action that took ownership while the empty mask was blending.
        [{
            params ["_unit","_eligible"];
            if ([_unit] call _eligible && {toLowerANSI gestureState _unit == "gestureempty"}) then {
                _unit switchGesture ["ACME_DragGripRelease",0,1,false];
            };
        },[_unit,_eligible],.06] call CBA_fnc_waitAndExecute;
    },.1,[_staleIdle,_eligible,objNull,"",0]] call CBA_fnc_addPerFrameHandler;
};
