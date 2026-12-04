// Called only by the authenticated litter request dispatcher, unscheduled on the server.
params ["_actor","_action","_target"];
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
        private _reverse = (vectorDir _litter vectorDotProduct vectorDir _target)<0;
        if (_litter isEqualTo (_actor getVariable ["acme_frontObject",objNull])) then {[_actor,_litter,true] call acme_sked_fnc_frontRelease};
        private _lead = _litter getVariable ["acme_drag_by",objNull];
        if (!isNull _lead) then {[_lead] call acme_sked_fnc_dragSrvEnd};
        if (_litter getVariable ["acme_sked_lifted",false]) then {
            [_litter] call acme_sked_fnc_srvSetDown;
            {if (!isNull _x) then {[_x] call acme_sked_fnc_srvLetGo}} forEach +(_litter getVariable ["acme_sked_bearers",[]]);
        };
        _target setVariable ["acme_cartLitter",_litter,true];
        _litter attachTo [_target,[0,0,-.1226],"rail_seat"];
        private _dir = [[0,1,0],[0,-1,0]] select _reverse;
        [_litter,"carrierHeading",[_litter,_target,_dir]] call acme_sked_fnc_sendLocal;
        _target animateSource ["locked",1];
        private _patient = _litter getVariable ["acme_sked_patient",objNull];
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal};
    };
    case "cartLift": {
        private _litter = _target getVariable ["acme_cartLitter",objNull];
        private _at = getPosWorld _litter;
        private _dir = getDir _litter;
        _target animateSource ["locked",0];
        _target setVariable ["acme_cartLitter",nil,true];
        detach _litter;
        _litter setPosWorld _at;
        ["ace_common_setDir",[_litter,_dir],_litter] call CBA_fnc_targetEvent;
        [_actor,_litter] call acme_sked_fnc_frontCarry;
        private _patient = _litter getVariable ["acme_sked_patient",objNull];
        if (!isNull _patient) then {[_patient,"reattach",[_patient,_litter]] call acme_sked_fnc_sendLocal};
    };
    case "cartPush": {
        _target setVariable ["acme_cartOperator",_actor,true];
        _target animateSource ["released",1];
        _actor setVariable ["acme_cartInHand",_target,true];
        [_actor,"forceWalk","acme_wheel_carrier",true] call ace_common_fnc_statusEffect_set;
        [_target,_actor] call acme_sked_fnc_carrierRoll;
    };
    case "cartPark": {
        _target setVariable ["acme_cartParking",true];
    };
};
