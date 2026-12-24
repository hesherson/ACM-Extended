// Called only by the authenticated litter request dispatcher, unscheduled on the server.
params ["_actor","_action","_target"];
// B422: a Talon set down with ACE's Carry over an empty, parked wheeled carrier goes into its clamps ("have
// recognition that where we are going to set the litter down is underneath an applicable object like the wheeled
// litter carrier", 2026-12-07). Sent from the carrier's machine when ACE ends the carry (XEH_postInit.sqf).
if (_action == "carryDock") exitWith {
    if (!isServer || {isNull _target} || {!(typeOf _target in ["ACME_Talon_Open","ACME_Talon_Occupied"])}
        || {_actor distance _target > 4}) exitWith {};
    // B437: his letting go (ACE's detach and release) can reach the server after this request: asked again every tenth
    // of a second, for up to two seconds (B436 and the first B437 run: lined up over the clamps, it was not lowered in)
    if (!isNull attachedTo _target || {!isNull (_target getVariable ["ace_common_owner",objNull])}) exitWith {
        private _tries = _target getVariable ["acme_carryDockTries", 0];
        if (_tries < 20) then {
            _target setVariable ["acme_carryDockTries", _tries + 1];
            [{_this call acme_sked_fnc_carrierCommand}, [_actor, "carryDock", _target], 0.1] call CBA_fnc_waitAndExecute;
        } else {
            _target setVariable ["acme_carryDockTries", nil];
            diag_log format ["[ACME] carryDock: %1 still held (on %2, owner %3), not lowered in", typeOf _target, attachedTo _target, _target getVariable ["ace_common_owner",objNull]];
        };
    };
    _target setVariable ["acme_carryDockTries", nil];
    // B437: judged from where he let go of it as he saw it (ACE sets it down where it is local and it falls from there:
    // XEH_postInit.sqf), within the reach "Lower Talon into clamps" is offered at (fn_carrierCan.sqf)
    private _drop = _target getVariable ["acme_carryDrop", []];
    _target setVariable ["acme_carryDrop", nil, true];
    private _from = if (count _drop == 4 && {serverTime - (_drop select 0) < 3}) then {_drop select [1, 3]} else {[getPosWorld _target, vectorDir _target, vectorUp _target]};
    private _low = (_from select 0) vectorAdd ((getPosASL _target) vectorDiff (getPosWorld _target));
    private _carts = nearestObjects [_target,["ACME_WheeledLitterCarrier"],2.5,true];
    private _at = _carts findIf {
        (_x getVariable ["acme_cartReady",true]) && {isNull (_x getVariable ["acme_cartLitter",objNull])}
        && {isNull (_x getVariable ["acme_cartOperator",objNull])} && {isNull attachedTo _x}
        && {_low distance2D _x <= 1.35}
        && {private _dz = (_low select 2) - ((getPosASL _x) select 2); _dz > 0.2 && {_dz < 1.6}}
    };
    if (_at < 0) exitWith {
        diag_log format ["[ACME] carryDock: no free clamps in reach of %1 let go at %2: %3", typeOf _target, _low,
            _carts apply {[typeOf _x, _x getVariable ["acme_cartReady",true], _x getVariable ["acme_cartLitter",objNull], _x getVariable ["acme_cartOperator",objNull], attachedTo _x, _low distance2D _x, (_low select 2) - ((getPosASL _x) select 2)]}];
    };
    private _cart = _carts select _at;
    // B437: lowered into the clamps over half a second from where he let go of it (fn_glide.sqf, here; until B436 it was
    // put there in one frame), then fixed in them
    _cart setVariable ["acme_cartLitter",_target,true];
    _target setVariable ["acme_talon_busy",true,true];
    _target setPosWorld (_from select 0);
    _target setVectorDirAndUp [_from select 1, _from select 2];
    _target setVelocity [0, 0, 0];
    private _seat = (_cart selectionPosition ["rail_seat","Memory"]) vectorAdd [0,0,-.119];
    private _ok = [_target, ["attach", _cart, _seat, [0,-1,0], [0,0,1]], 0.5, {true}, objNull, {
        params ["_target", "_end"];
        private _cart = _end select 1;
        _target setVariable ["acme_talon_busy",nil,true];
        [_cart,_target] call acme_sked_fnc_carrierMount;
        private _patient = _target getVariable ["acme_sked_patient",objNull];
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_target]] call acme_sked_fnc_sendLocal};
    }, true] call acme_sked_fnc_glide;
    if (!_ok) then {
        _target setVariable ["acme_talon_busy",nil,true];
        [_cart,_target] call acme_sked_fnc_carrierMount;
        private _patient = _target getVariable ["acme_sked_patient",objNull];
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_target]] call acme_sked_fnc_sendLocal};
    };
    ["carry docked", _target, _actor, [_cart]] call acme_sked_fnc_traceTransport;
};
// B425: a Talon lying by a parked, empty carrier, mounted from the Talon's handle node or the carrier's menu ("when a
// litter is near a litter carrier, there should be the option to mount it, both for the litter carrier or the litter
// itself", 2026-12-08): the same docking as carryDock above (fn_carrierPair.sqf picks the two).
if (_action == "cartMount") exitWith {
    if (!isServer || {!([_actor,_action,_target] call acme_sked_fnc_carrierCan)}) exitWith {};
    ([_actor,_target] call acme_sked_fnc_carrierPair) params [["_cart",objNull],["_litter",objNull]];
    if (isNull _cart || {isNull _litter}) exitWith {};
    // B440: lifted into the clamps over 0.7 s from where it lies, as carryDock above (until B439 it was there in one frame,
    // 1.9 m on, and a second late while the carrier's seat point was new: measured on a dedicated server); the seat is
    // made now if it is missing, so that it is settled by the time the Talon arrives (fn_carrierMount.sqf)
    [_litter,"mount"] call acme_sked_fnc_moveStart;
    [_cart] call acme_sked_fnc_cartSeat;
    _cart setVariable ["acme_cartLitter",_litter,true];
    _litter setVariable ["acme_talon_busy",true,true];
    private _done = {
        params ["_litter", "_end"];
        private _cart = _end select 1;
        _litter setVariable ["acme_talon_busy",nil,true];
        [_cart,_litter] call acme_sked_fnc_carrierMount;
        private _patient = _litter getVariable ["acme_sked_patient",objNull];
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal};
    };
    private _seat = (_cart selectionPosition ["rail_seat","Memory"]) vectorAdd [0,0,-.119];
    private _ok = [_litter, ["attach", _cart, _seat, [0,-1,0], [0,0,1]], missionNamespace getVariable ["acme_mountTime", 0.7], {true}, objNull, _done] call acme_sked_fnc_glide;
    if (!_ok) then {[_litter, ["attach", _cart]] call _done;};
    ["ground mounted", _litter, _actor, [_cart]] call acme_sked_fnc_traceTransport;
};
if (!isServer || {!([_actor,_action,_target] call acme_sked_fnc_carrierCan)}) exitWith {};
if (typeOf _target == "ACME_WheelCase") exitWith {
    private _cart = _target getVariable ["acme_caseCarrier",objNull];
    private _stage = if (isNull _cart) then {0} else {_target getVariable ["acme_caseStage",0]};
    if (_action in ["caseOpen","caseClose"]) exitWith {
        private _opening = _action == "caseOpen";
        _target setVariable ["acme_caseOpen",_opening,true];
        _target setVariable ["acme_caseBusyUntil",serverTime+1.8,true];
        _target animateSource [["lid","latches"] select _opening,[0,1] select _opening];
        [{params ["_case","_open"]; if (!isNull _case) then {_case animateSource [["latches","lid"] select _open,[0,1] select _open]};},[_target,_opening],.8] call CBA_fnc_waitAndExecute;
    };
    if (_action == "frameOut") then {
        // (B417: 1.80 m, was 1.40: the spread carrier's handles reached into the case's open lid)
        private _pos = _target modelToWorldWorld [0,1.80,0];
        ([_pos,(_pos#2)+.25,_target,_actor] call acme_sked_fnc_dragSupport) params ["_ground","_up"];
        _pos set [2,_ground];
        _cart = createVehicle ["ACME_WheeledLitterCarrier",ASLToATL _pos,[],0,"CAN_COLLIDE"];
        _cart setVectorDirAndUp [vectorDir _target,_up];
        _cart setPosWorld _pos;
        _target setVariable ["acme_caseCarrier",_cart,true];
    };
    if (isNull _cart) exitWith {};
    _stage = _stage + ([1,-1] select (_action in ["wheelRIn","wheelLIn","frameIn","foldFrame"]));
    _target setVariable ["acme_caseStage",_stage,true];
    _target animateSource ["hide_packed_frame",[0,1] select (_stage>=1),true];
    _target animateSource ["hide_packed_l",[0,1] select (_stage>=2),true];
    _target animateSource ["hide_packed_r",[0,1] select (_stage>=3),true];
    _cart animateSource ["hide_l",[1,0] select (_stage>=2),true];
    _cart animateSource ["hide_r",[1,0] select (_stage>=3),true];
    _cart animateSource ["folded",[1,0] select (_stage==4),true];
    _cart setVariable ["acme_cartReady",_stage==4,true];
    // (B439: its clamps' seat point, made again now that it is unfolded and ready: fn_cartSeat.sqf)
    if (_stage==4) then {[_cart] call acme_sked_fnc_cartSeat};
    if (_stage==0) then {deleteVehicle _cart; _target setVariable ["acme_caseCarrier",nil,true]};
};
switch (_action) do {
    case "cartDock": {
        private _litter = [_actor] call acme_sked_fnc_carrierHeld;
        // B437: held with ACE's Carry (taken off a carrier): he lets go of it over the clamps, and it is lowered in from
        // there (XEH_postInit.sqf, carryDock above). Until B436 the action was not offered for it at all.
        if (_actor getVariable ["ace_dragging_isCarrying",false] && {(_actor getVariable ["ace_dragging_carriedObject",objNull]) isEqualTo _litter}) exitWith {
            [_actor,"aceDrop",[_actor,_litter]] call acme_sked_fnc_sendLocal;
        };
        if (_litter isEqualTo (_actor getVariable ["acme_frontObject",objNull])) then {[_actor,_litter,true] call acme_sked_fnc_frontRelease};
        private _lead = _litter getVariable ["acme_drag_by",objNull];
        if (!isNull _lead) then {[_lead] call acme_sked_fnc_dragSrvEnd};
        if (_litter getVariable ["acme_sked_lifted",false]) then {
            [_litter, true] call acme_sked_fnc_srvSetDown;
            {if (!isNull _x) then {[_x] call acme_sked_fnc_srvLetGo}} forEach +(_litter getVariable ["acme_sked_bearers",[]]);
        };
        [_target,_litter] call acme_sked_fnc_carrierMount;
        private _patient = _litter getVariable ["acme_sked_patient",objNull];
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal};
    };
    case "cartLift": {
        private _litter = _target getVariable ["acme_cartLitter",objNull];
        [_litter,"unmount"] call acme_sked_fnc_moveStart;
        _target animateSource ["locked",0];
        _target setVariable ["acme_cartLitter",nil,true];
        _target setVariable ["ace_cargo_canLoad",isNull (_target getVariable ["acme_cartOperator",objNull]),true];
        // loadable again: nil gives back the config value (ace_cargo_canLoad = 1)
        _litter setVariable ["ace_cargo_canLoad",nil,true];
        // B422: taken off with ACE's Carry (its smooth height control), not the old lift in front
        _litter setVariable ["ace_dragging_canCarry",true,true];
        // B437: it is lifted out of the clamps to where he will hold it, over half a second, and only then does ACE's
        // Carry take it on his machine (fn_applyLocal.sqf aceCarry; until B436 it was taken off here and was in his
        // hands, 0.8 m higher, in one frame). B442: the lift out runs here, on the server (fn_glideServer.sqf): run on his
        // machine it made a helper object there that BattlEye kicked him for.
        private _at = +(_litter getVariable ["ace_dragging_carryPosition", getArray (configOf _litter >> "ace_dragging_carryPosition")]);
        if (count _at != 3) then {_at = [0, 1.4, 0.8];};
        _at set [2, (_at select 2) - (((boundingBoxReal _litter) select 0) select 2)];
        private _yaw = _litter getVariable ["ace_dragging_carryDirection", 0];
        private _lifted = [_actor, _litter, ["attach", _actor, _at, [sin _yaw, cos _yaw, 0], [0, 0, 1]], 0.5, objNull, false, {
            params ["_object", "_end"];
            private _unit = _end select 1;
            [_unit,"aceCarry",[_unit,_object]] call acme_sked_fnc_sendLocal;
        }] call acme_sked_fnc_glideServer;
        if (!_lifted) then {[_actor,"aceCarry",[_actor,_litter]] call acme_sked_fnc_sendLocal;};
        private _patient = _litter getVariable ["acme_sked_patient",objNull];
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal};
    };
    case "cartPull": {
        // B421: the carrier is wheeled by the ACME drag, as a Talon is taken at its head end (fn_dragLocal.sqf): the
        // handles are raised to his hand and it rolls on its wheels behind him, a docked Talon and its casualty with
        // it. It hangs on the drag's carrier on his machine, so nothing is moved by the server any more.
        // (until B420 the server set the carrier's place every frame, and a docked Talon was seen to snap back
        // onto it over and over: "the litter teleports over and over back onto it", 2026-12-07)
        // (B425: the push, "Push (wheels ahead)", is gone: "there is no need for a push ahead mode", 2026-12-08)
        if (!isNull (_target getVariable ["acme_drag_by",objNull]) || {!isNull attachedTo _target}) exitWith {};
        [_target,"pull"] call acme_sked_fnc_moveStart;
        // (a carrier placed by Zeus belongs to his machine: the drag's set down is done where it is local)
        if (!local _target) then {_target setOwner 2};
        _target setVariable ["acme_cartOperator",_actor,true];
        _target setVariable ["ace_cargo_canLoad",false,true];
        _target animateSource ["released",1];
        _actor setVariable ["acme_cartInHand",_target,true];
        private _litter = _target getVariable ["acme_cartLitter",objNull];
        // (his raised rifle must not knock against the frame he pulls)
        // B423: he steps in at the handles, facing away from the wheels, so the handles start in his hands and the
        // carrier swings about its wheel axle from the first frame. B425: where he stands is set by how he holds it
        // (fn_carrierHold.sqf; B426: the stand-off): his feet that far past the held point, which lies that much nearer
        // the wheels than the point the drag pins (empty: the grips; docked: the Talon's head handles), so nothing jumps
        // on the first frame.
        ([_target] call acme_sked_fnc_carrierHold) params ["", "", "_holdLean", "_standOff"];
        private _at = _target modelToWorldWorld ((_target selectionPosition ["handle_actions","Memory"]) vectorAdd [0,-(_standOff - _holdLean),0]);
        _at set [2,(getPosASL _actor) select 2];
        [_actor,"carrierGrip",[_actor,_target,_litter,true,_at,(getDir _target) + 180]] call acme_sked_fnc_sendLocal;
        // as fn_dragSrvBegin.sqf, without fn_dragCan.sqf (which keeps the carrier out of the ordinary drag)
        _target setVariable ["acme_drag_by",_actor,true];
        _actor setVariable ["acme_drag_target",_target,true];
        [_actor,_target,true] call ace_common_fnc_claim;
        acme_drag_active pushBack [_actor,_target,serverTime];
        // B437: every machine draws a copy of its own of it while it is wheeled (fn_cartShown.sqf)
        ["acme_cart_wheeled", [_target]] call CBA_fnc_globalEvent;
        ["carrier wheeled", _target, _actor, []] call acme_sked_fnc_traceTransport;
        [_actor,"dragLocal",[_actor,_target]] call acme_sked_fnc_sendLocal;
    };
    case "cartPark": {
        // (the operator's machine normally lets go itself: the action calls fn_dragStop.sqf there)
        if ((_target getVariable ["acme_drag_by",objNull]) isEqualTo _actor) then {[_actor] call acme_sked_fnc_dragSrvEnd};
    };
};
