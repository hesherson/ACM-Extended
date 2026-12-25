/* Dispatch only from the authoritative server, on the unit's current owner. */
params [["_unit", objNull, [objNull]], ["_action", "", [""]], ["_args", [], [[]]]];
if (if (isRemoteExecuted) then {remoteExecutedOwner != 2} else {!isServer}) exitWith {};
if (isNull _unit || {!local _unit} || {(_args param [0, objNull]) isNotEqualTo _unit}) exitWith {};
switch (_action) do {
    case "frontControls": {
        if (!hasInterface || {_unit != player}) exitWith {};
        _args params ["_actor","_load"];
        [_actor] call acme_sked_fnc_handsTaken;
        [_actor, true] call acme_sked_fnc_onFeet;
        private _previous = _actor getVariable ["acme_frontAction",-1];
        if (_previous >= 0) then {
            [_actor,"acme_frontCarry",true] call acme_sked_fnc_dragPace;
        };
        // B445: set down with the right mouse button (XEH_postInit.sqf), shown as ACE shows its own controls, as for a
        // drag ("Let go"). Until now a scroll menu action and an ACE self action "Set down here" did it.
        private _id = (_actor getVariable ["acme_frontActionSeq",0]) + 1;
        _actor setVariable ["acme_frontActionSeq",_id];
        _actor setVariable ["acme_frontAction",_id];
        _actor setVariable ["acme_frontPlaceSent",nil];
        ["", "Set down"] call ace_interaction_fnc_showMouseHint;
        [{
            params ["_actor","_load","_id","_grace"];
            if (!isNull _load && {(_actor getVariable ["acme_frontAction",-1]) == _id}
                && {(_actor getVariable ["acme_frontObject",objNull]) == _load}
                && {getText (configOf _load >> "acmeLitterOpen") != ""}) then {
                [_actor,"acme_frontCarry"] call acme_sked_fnc_dragPace;
            };
            // (who lies down with it sets it down, as with his right click: it would hang 1 m over him)
            if (!isNull _load && {(_actor getVariable ["acme_frontAction",-1]) == _id} && {(_actor getVariable ["acme_frontObject",objNull]) == _load}
                && {!([_actor] call acme_sked_fnc_onFeet)} && {time - (_actor getVariable ["acme_frontPlaceSent",-10]) > 1}) then {
                _actor setVariable ["acme_frontPlaceSent",time];
                [_actor,"frontPlace",_load] call acme_sked_fnc_request;
            };
            isNull _actor || {!alive _actor} || {isNull _load} || {time > _grace && {(_actor getVariable ["acme_frontObject",objNull]) != _load}}
            || {(_actor getVariable ["acme_frontAction",-1]) != _id}
        },{
            params ["_actor","","_id"];
            if (!isNull _actor && {(_actor getVariable ["acme_frontAction",-1]) == _id}) then {
                [_actor,"acme_frontCarry",true] call acme_sked_fnc_dragPace;
                [_actor,"blockSprint","acme_frontCarry",false] call ace_common_fnc_statusEffect_set;
                [] call ace_interaction_fnc_hideMouseHint;
                _actor setVariable ["acme_frontAction",nil];
                _actor setVariable ["acme_frontPlaceSent",nil];
            };
        },[_actor,_load,_id,time+1]] call CBA_fnc_waitUntilAndExecute;
    };
    case "frontSeat": {
        _args params ["_object","_at","_dir","_up"];
        if (isNull attachedTo _object) then {_object setVectorDirAndUp [_dir,_up]; _object setPosWorld _at; _object setVelocity [0,0,0]};
    };
    // The operator of a wheeled carrier, on his own machine: his raised rifle and body must not collide with the
    // frame he holds (the carrier follows him at 1.12 m and a raised weapon shoved him backwards, measured
    // 2026-12-05), and he steps to the handles so the carrier never swings round to wherever he stood.
    case "carrierGrip": {
        _args params ["","_cart","_litter","_on",["_at",[]],["_dir",0]];
        {
            if (!isNull _x) then {
                if (_on) then {_x disableCollisionWith _unit; _unit disableCollisionWith _x}
                else {_x enableCollisionWith _unit; _unit enableCollisionWith _x};
            };
        } forEach [_cart,_litter];
        if (_on && {_at isNotEqualTo []}) then {_unit setDir _dir; _unit setPosASL _at; _unit setVelocity [0,0,0]};
    };
    // B422: a Talon lifted off the wheeled carrier is taken with ACE's Carry (fn_carrierCommand.sqf, cartLift)
    case "aceCarry": {
        _args params ["","_object"];
        if (isNull _object) exitWith {};
        // (B437: lifted out of the clamps to where he holds it over half a second first; B442: by the server,
        // fn_carrierCommand.sqf cartLift, so that his machine makes nothing BattlEye could kick him for)
        if ([_unit,_object] call ace_dragging_fnc_canCarry) then {[_unit,_object] call ace_dragging_fnc_startCarry};
    };
    // B437: a Talon held with ACE's Carry is lowered into a carrier's clamps from his menu: he lets go of it over them,
    // and the server lowers it in from there (XEH_postInit.sqf, fn_carrierCommand.sqf carryDock)
    case "aceDrop": {
        _args params ["","_object"];
        if (!isNull _object && {_unit getVariable ["ace_dragging_isCarrying", false]} && {(_unit getVariable ["ace_dragging_carriedObject", objNull]) isEqualTo _object}) then {
            [_unit, _object] call ace_dragging_fnc_dropObject_carry;
        };
    };
    // B437: fixed on a parent and turned there in the same frame, here where it is local (fn_carrierMount.sqf); every
    // machine turns it itself as soon as it hangs there (XEH_postInit.sqf acme_glide_turn)
    case "attachTurned": {
        _args params ["", "_object", "_parent", "_offset", "_dir", "_up", ["_point", ""]];
        if (isNull _object || {isNull _parent}) exitWith {};
        if (_point isEqualTo "") then {_object attachTo [_parent, _offset];} else {_object attachTo [_parent, _offset, _point];};
        _object setVectorDirAndUp [_dir, _up];
        ["acme_glide_turn", [_object, _parent, _dir, _up]] call CBA_fnc_globalEvent;
    };
    // B439: fixed on a seat point at its middle, here where it is local (fn_carrierMount.sqf): not turned, the seat is
    case "attachSeat": {
        _args params ["", "_object", "_seat"];
        if (isNull _object || {isNull _seat}) exitWith {};
        _object attachTo [_seat, [0, 0, 0]];
    };
    case "carrierHeading": {
        _args params ["_litter","_cart","_dir"];
        if (attachedTo _litter isEqualTo _cart) then {_litter setVectorDirAndUp [_dir,[0,0,1]]};
    };
    case "cotSeatGear": {
        // (seated off a field cot, or put down by the medic who carried him out of a vehicle: fn_srvRestore.sqf)
        if ((!isNull objectParent _unit || {isNull (_unit getVariable ["acme_sked_litter", objNull])}) && {!((_unit getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"])}) then {[_unit] call acme_sked_fnc_gearShow;};
    };
    case "attachLocal": {_args call acme_sked_fnc_attachLocal;};
    case "placeLocal": {_args call acme_sked_fnc_placeLocal;};
    case "dragLocal": {_args call acme_sked_fnc_dragLocal;};
    case "carryRearLocal": {_args call acme_sked_fnc_carryRearLocal;};
    case "carryRearStop": {_args call acme_sked_fnc_carryRearStop;};
    // (a frame later: fn_request.sqf sends nothing from inside a remote call, so the server never heard that it was over)
    case "dragStop": {[{_this call acme_sked_fnc_dragStop}, _args] call CBA_fnc_execNextFrame;};
    case "placeAbort": {_args call acme_sked_fnc_placeAbort;};
    case "reattach": {_args call acme_sked_fnc_reattach;};
    case "freeRelease": {_args call acme_sked_fnc_freeRelease;};
    case "releaseLocal": {_args call acme_sked_fnc_releaseLocal;};
    case "hpmkSwap": {_args call acme_sked_fnc_hpmkSwap;};
    case "bearerLocal": {_args call acme_sked_fnc_bearerLocal;};
    case "bearerRelease": {_args call acme_sked_fnc_bearerRelease;};
    case "loadLocal": {_args call acme_sked_fnc_loadLocal;};
};
