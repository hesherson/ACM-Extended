/* Dispatch only from the authoritative server, on the unit's current owner. */
params [["_unit", objNull, [objNull]], ["_action", "", [""]], ["_args", [], [[]]]];
if (if (isRemoteExecuted) then {remoteExecutedOwner != 2} else {!isServer}) exitWith {};
if (isNull _unit || {!local _unit} || {(_args param [0, objNull]) isNotEqualTo _unit}) exitWith {};
switch (_action) do {
    case "frontControls": {
        if (!hasInterface || {_unit != player}) exitWith {};
        _args params ["_actor","_load"];
        private _previous = _actor getVariable ["acme_frontAction",-1];
        if (_previous >= 0) then {
            _actor removeAction _previous;
            [_actor,"acme_frontCarry",true] call acme_sked_fnc_dragPace;
        };
        private _id = _actor addAction ["Set down here", {
            params ["_actor","","","_load"];
            [_actor,"frontPlace",_load] call acme_sked_fnc_request;
        },_load,5,true,true,"","!isNull (_this getVariable ['acme_frontObject',objNull])"];
        _actor setVariable ["acme_frontAction",_id];
        [{
            params ["_actor","_load","_id","_grace"];
            if (!isNull _load && {(_actor getVariable ["acme_frontAction",-1]) == _id}
                && {(_actor getVariable ["acme_frontObject",objNull]) == _load}
                && {getText (configOf _load >> "acmeLitterOpen") != ""}) then {
                [_actor,"acme_frontCarry"] call acme_sked_fnc_dragPace;
            };
            isNull _actor || {!alive _actor} || {isNull _load} || {time > _grace && {(_actor getVariable ["acme_frontObject",objNull]) != _load}}
            || {(_actor getVariable ["acme_frontAction",-1]) != _id}
        },{
            params ["_actor","","_id"];
            if (!isNull _actor && {(_actor getVariable ["acme_frontAction",-1]) == _id}) then {
                [_actor,"acme_frontCarry",true] call acme_sked_fnc_dragPace;
                [_actor,"blockSprint","acme_frontCarry",false] call ace_common_fnc_statusEffect_set;
                _actor removeAction _id;
                _actor setVariable ["acme_frontAction",nil];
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
        _args params ["","_object",["_glide",false]];
        if (isNull _object) exitWith {};
        // B437: off the carrier it is brought to where he will hold it over half a second, from the clamps, and only
        // then taken up with ACE's Carry (until B436 it was in his hands in one frame, 0.8 m higher: XEH_postInit.sqf)
        if (_glide) exitWith {
            private _at = +(_object getVariable ["ace_dragging_carryPosition", getArray (configOf _object >> "ace_dragging_carryPosition")]);
            if (count _at != 3) then {_at = [0, 1.4, 0.8];};
            _at set [2, (_at select 2) - (((boundingBoxReal _object) select 0) select 2)];
            private _yaw = _object getVariable ["ace_dragging_carryDirection", 0];
            private _ok = [_object, ["attach", _unit, _at, [sin _yaw, cos _yaw, 0], [0, 0, 1]], 0.5, {true}, objNull, {
                params ["_object", "_end"];
                private _unit = _end select 1;
                if ([_unit,_object] call ace_dragging_fnc_canCarry) then {[_unit,_object] call ace_dragging_fnc_startCarry};
            }] call acme_sked_fnc_glide;
            if (!_ok && {[_unit,_object] call ace_dragging_fnc_canCarry}) then {[_unit,_object] call ace_dragging_fnc_startCarry};
        };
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
    // B437: a lift or a set down glides (fn_glide.sqf), run where the rescuer is local
    case "glide": {
        _args params ["", "_object", "_end", ["_time", 0.45], ["_patient", objNull], ["_seat", false]];
        // (the casualty is on the litter before it moves: fn_srvSetDown.sqf, fn_frontRelease.sqf put him there)
        private _wait = if (isNull _patient) then {{true}} else {
            compile format ["(attachedTo (objectFromNetId '%1')) isEqualTo _this", netId _patient]
        };
        // (B439: _seat, it ends on a seat point made here and turned on him at once: Lift in Front, fn_frontCarry.sqf)
        private _ok = [_object, _end, _time, _wait, objNull, {}, false, _seat] call acme_sked_fnc_glide;
        if (!_ok) then {
            // (it cannot glide: as before B437, at once)
            if ((_end select 0) == "attach") then {
                _end params ["", "_parent", "_offset", "_dir", "_up"];
                _object attachTo [_parent, _offset];
                _object setVectorDirAndUp [_dir, _up];
                ["acme_glide_turn", [_object, _parent, _dir, _up]] call CBA_fnc_globalEvent;
            } else {
                _end params ["", "_at", "_dir", "_up"];
                detach _object;
                ["acme_drag_setDown", [_object, _at, _dir, _up], _object] call CBA_fnc_targetEvent;
            };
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
        if (!isNull objectParent _unit && {!((_unit getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"])}) then {[_unit] call acme_sked_fnc_gearShow;};
    };
    case "attachLocal": {_args call acme_sked_fnc_attachLocal;};
    case "placeLocal": {_args call acme_sked_fnc_placeLocal;};
    case "dragLocal": {_args call acme_sked_fnc_dragLocal;};
    case "carryRearLocal": {_args call acme_sked_fnc_carryRearLocal;};
    case "carryRearStop": {_args call acme_sked_fnc_carryRearStop;};
    case "placeAbort": {_args call acme_sked_fnc_placeAbort;};
    case "reattach": {_args call acme_sked_fnc_reattach;};
    case "freeRelease": {_args call acme_sked_fnc_freeRelease;};
    case "releaseLocal": {_args call acme_sked_fnc_releaseLocal;};
    case "hpmkSwap": {_args call acme_sked_fnc_hpmkSwap;};
    case "bearerLocal": {_args call acme_sked_fnc_bearerLocal;};
    case "bearerRelease": {_args call acme_sked_fnc_bearerRelease;};
    case "loadLocal": {_args call acme_sked_fnc_loadLocal;};
};
