// Called only by the authenticated litter request dispatcher, unscheduled on the server.
params ["_actor","_action","_target"];
// B422: a Talon set down with ACE's Carry over an empty, parked wheeled carrier goes into its clamps ("have
// recognition that where we are going to set the litter down is underneath an applicable object like the wheeled
// litter carrier", 2026-12-07). Sent from the carrier's machine when ACE ends the carry (XEH_postInit.sqf).
if (_action == "carryDock") exitWith {
    if (!isServer || {isNull _target} || {!(typeOf _target in ["ACME_Talon_Open","ACME_Talon_Occupied"])}
        || {!isNull attachedTo _target} || {_actor distance _target > 4} || {!isNull (_target getVariable ["ace_common_owner",objNull])}) exitWith {};
    private _carts = nearestObjects [_target,["ACME_WheeledLitterCarrier"],2.5,true];
    private _at = _carts findIf {
        (_x getVariable ["acme_cartReady",true]) && {isNull (_x getVariable ["acme_cartLitter",objNull])}
        && {isNull (_x getVariable ["acme_cartOperator",objNull])} && {isNull attachedTo _x}
        && {_target distance2D _x <= 1.1}
        && {private _dz = ((getPosASL _target) select 2) - ((getPosASL _x) select 2); _dz > 0.2 && {_dz < 1.6}}
    };
    if (_at < 0) exitWith {};
    private _cart = _carts select _at;
    [_cart,_target] call acme_sked_fnc_carrierMount;
    private _patient = _target getVariable ["acme_sked_patient",objNull];
    if (!isNull _patient) then {[_patient,"reattach",[_patient,_target]] call acme_sked_fnc_sendLocal};
    ["carry docked", _target, _actor, [_cart]] call acme_sked_fnc_traceTransport;
};
// B425: a Talon lying by a parked, empty carrier, mounted from the Talon's handle node or the carrier's menu ("when a
// litter is near a litter carrier, there should be the option to mount it, both for the litter carrier or the litter
// itself", 2026-12-08): the same docking as carryDock above (fn_carrierPair.sqf picks the two).
if (_action == "cartMount") exitWith {
    if (!isServer || {!([_actor,_action,_target] call acme_sked_fnc_carrierCan)}) exitWith {};
    ([_actor,_target] call acme_sked_fnc_carrierPair) params ["_cart","_litter"];
    [_cart,_litter] call acme_sked_fnc_carrierMount;
    private _patient = _litter getVariable ["acme_sked_patient",objNull];
    if (!isNull _patient) then {[_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal};
    ["ground mounted", _litter, _actor, [_cart]] call acme_sked_fnc_traceTransport;
};
if (!isServer || {!([_actor,_action,_target] call acme_sked_fnc_carrierCan)}) exitWith {};
if (typeOf _target == "ACME_WheelCase") exitWith {
    private _cart = _target getVariable ["acme_caseCarrier",objNull];
    private _stage = _target getVariable ["acme_caseStage",0];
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
    if (_stage==0) then {deleteVehicle _cart; _target setVariable ["acme_caseCarrier",nil,true]};
};
switch (_action) do {
    case "cartDock": {
        private _litter = [_actor] call acme_sked_fnc_carrierHeld;
        if (_litter isEqualTo (_actor getVariable ["acme_frontObject",objNull])) then {[_actor,_litter,true] call acme_sked_fnc_frontRelease};
        private _lead = _litter getVariable ["acme_drag_by",objNull];
        if (!isNull _lead) then {[_lead] call acme_sked_fnc_dragSrvEnd};
        if (_litter getVariable ["acme_sked_lifted",false]) then {
            [_litter] call acme_sked_fnc_srvSetDown;
            {if (!isNull _x) then {[_x] call acme_sked_fnc_srvLetGo}} forEach +(_litter getVariable ["acme_sked_bearers",[]]);
        };
        [_target,_litter] call acme_sked_fnc_carrierMount;
        private _patient = _litter getVariable ["acme_sked_patient",objNull];
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal};
    };
    case "cartLift": {
        private _litter = _target getVariable ["acme_cartLitter",objNull];
        private _at = getPosWorld _litter;
        private _dir = getDir _litter;
        _target animateSource ["locked",0];
        _target setVariable ["acme_cartLitter",nil,true];
        _target setVariable ["ace_cargo_canLoad",isNull (_target getVariable ["acme_cartOperator",objNull]),true];
        detach _litter;
        // loadable again: nil gives back the config value (ace_cargo_canLoad = 1)
        _litter setVariable ["ace_cargo_canLoad",nil,true];
        _litter setPosWorld _at;
        ["ace_common_setDir",[_litter,_dir],_litter] call CBA_fnc_targetEvent;
        // B422: taken off with ACE's Carry (its smooth height control), not the old lift in front
        _litter setVariable ["ace_dragging_canCarry",true,true];
        [_actor,"aceCarry",[_actor,_litter]] call acme_sked_fnc_sendLocal;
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
        ["carrier wheeled", _target, _actor, []] call acme_sked_fnc_traceTransport;
        [_actor,"dragLocal",[_actor,_target]] call acme_sked_fnc_sendLocal;
    };
    case "cartPark": {
        // (the operator's machine normally lets go itself: the action calls fn_dragStop.sqf there)
        if ((_target getVariable ["acme_drag_by",objNull]) isEqualTo _actor) then {[_actor] call acme_sked_fnc_dragSrvEnd};
    };
};
