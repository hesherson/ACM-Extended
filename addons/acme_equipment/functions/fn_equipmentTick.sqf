if (!isServer) exitWith {};
private _pending=missionNamespace getVariable ["ACME_eqPending",createHashMap];
{
    private _r=_pending get _x;private _actor=_r get "actor";
    if (isNull _actor) then {
        private _device=_r getOrDefault ["device",objNull];
        if (!isNull _device && {(_r get "phase")=="give"}) then {_device setVariable ["ACME_eq_busy",false,true];};
        _pending deleteAt _x;
    } else {if (serverTime-(_r get "sent")>=2) then {
        if ((_r get "phase")=="refund") then {
            _r set ["sent",serverTime];[_actor,_x] call ACME_fnc_equipmentRefundRequest;
        } else {
            _r set ["sent",serverTime];[_actor,_x,_r get "phase",_r get "item",-1,serverTime] remoteExecCall ["ACME_fnc_equipmentInventory",_actor];
            private _stamp=_r getOrDefault ["stamp",[]];
            if (count _stamp==2 && {(_r get "phase") in ["take","give"]}) then {
                private _origin=(_stamp select 1) select 0;
                if (_origin>1 && {_origin!=owner _actor}) then {
                    [_actor,_x,_r get "phase",_r get "item",-1,-1,true] remoteExecCall ["ACME_fnc_equipmentInventory",_origin];
                };
            };
        };
    };};
} forEach keys _pending;
private _devices=missionNamespace getVariable ["ACME_eqDevices",[]];
{
    private _o=_x;if (isNull _o) then {continue;};
    private _patient=_o getVariable ["ACME_eq_patient",objNull];
    if ((_o getVariable ["ACME_eq_kind",""]) in ["pro","ls"]) then {[_o] call ACME_fnc_equipmentMonitorTick;};
    _patient = _o getVariable ["ACME_eq_patient",objNull];
    private _kind = _o getVariable ["ACME_eq_kind",""];
    private _litter = _patient getVariable ["acme_sked_litter",objNull];
    private _old = _o getVariable ["ACME_eq_litterMount",objNull];
    private _shelf = _kind == "accu" && {!isNull _litter} && {
        _devices findIf {!isNull _x && {(_x getVariable ["ACME_eq_patient",objNull]) isEqualTo _patient}
            && {(_x getVariable ["ACME_eq_kind",""]) in ["pro","ls"]}
            && {!(_x getVariable ["ACME_eq_mounted",false])}} >= 0
    };
    // (B443: and again when the casualty is wrapped in the HPMK or taken out of it: it stands on the blanket then,
    // ACME_fnc_litterEquipmentSlot)
    private _wrap = !isNull _litter && {(_patient getVariable ["ACME_hpmk_state",""]) in ["wrapped","exposed"]};
    // His litter was put away or taken from under him: both are null then, and it stood in the air where the litter was.
    private _stranded = isNull _litter && {_o getVariable ["ACME_eq_onLitter",false]};
    if ((_litter isNotEqualTo _old || {_stranded} || {_shelf != (!isNull (_o getVariable ["ACME_eq_litterShelf",objNull]))} || {!isNull _litter && {_wrap isNotEqualTo (_o getVariable ["ACME_eq_litterWrap",false])}}) && {!(_o getVariable ["ACME_eq_mounted",false])}
        && {isNull attachedTo _o || {attachedTo _o isEqualTo _old}}) then {
        deleteVehicle (_o getVariable ["ACME_eq_litterShelf",objNull]);
        if (isNull _litter) then {
            detach _o;
            private _pose = if (isNull _old && {!isNull _patient} && {isNull objectParent _patient} && {_patient distance _o < 6}) then {
                [_patient,_kind] call ACME_fnc_equipmentPose
            } else {[]};
            if (_pose isEqualTo []) then {
                // beside the litter, or straight down when the litter no longer exists
                private _side = if (isNull _old) then {getPosWorld _o} else {_old modelToWorldWorld [0.65,-0.65,0.3]};
                private _hit = lineIntersectsSurfaces [_side,_side vectorDiff [0,0,3],_o,_old,true,1,"GEOM","NONE"];
                private _floor = if (_hit isEqualTo []) then {AGLToASL [_side select 0,_side select 1,0]} else {(_hit select 0) select 0};
                _pose = [_floor,vectorDir ([_old,_o] select (isNull _old))];
            };
            [_o,_pose] call ACME_fnc_equipmentSeat;
        } else {
            private _slot = [_litter,_kind,_o,_shelf] call ACME_fnc_litterEquipmentSlot;
            if (_slot isNotEqualTo []) then {
                _o attachTo [_litter,_slot];
                _o setVectorDirAndUp [[ [0,1,0],[1,0,0] ] select (_kind in ["ls","pro","accu"]),[0,0,1]];
                if (_shelf) then {
                    private _rack = createSimpleObject ["acm_extended\models\litter_pump_shelf.p3d",getPosWorld _litter];
                    _rack attachTo [_litter,[0,_slot#1,getNumber (configOf _litter >> "acmeLitterBedHeight")]];
                    _o setVariable ["ACME_eq_litterShelf",_rack];
                    if (isNil {_o getVariable "ACME_eq_shelfCleanup"}) then {
                        _o setVariable ["ACME_eq_shelfCleanup",_o addEventHandler ["Deleted",{
                            deleteVehicle ((_this#0) getVariable ["ACME_eq_litterShelf",objNull]);
                        }]];
                    };
                };
            };
        };
        _o setVariable ["ACME_eq_litterMount",_litter,true];
        _o setVariable ["ACME_eq_litterWrap",_wrap];
        _o setVariable ["ACME_eq_onLitter",!isNull _litter && {(attachedTo _o) isEqualTo _litter}];
    };
    if ((_o getVariable ["ACME_eq_kind",""])=="vent") then {
        if (isNull _patient || {!(_patient getVariable ["ACME_vent_onPatient",false])}) then {deleteVehicle _o;} else {
            private _oxygen=(_patient getVariable ["ACME_vent_o2Session",""])!="";
            // (the other model when the oxygen comes on or goes off, or is now drawn from the other kind of tank)
            if (_oxygen isNotEqualTo (_o getVariable ["ACME_eq_oxygen",false])
                || {_oxygen && {((_patient getVariable ["ACME_vent_o2Tank",""])=="M9") isNotEqualTo (_o getVariable ["ACME_eq_tankM9",false])}}) then {[_patient,true] call ACME_fnc_equipmentVent;};
            if ((_patient getVariable ["ACME_eq_vent",objNull]) isNotEqualTo _o) then {continue;};
            private _mounted=!isNull objectParent _patient;
            _o hideObjectGlobal _mounted;
            if (!_mounted && {isNull _litter} && {_o distance2D _patient>2}) then {
                private _pose=[_patient,"vent"] call ACME_fnc_equipmentPose;
                if (_pose isNotEqualTo []) then {[_o,[_pose select 0,vectorDir _o]] call ACME_fnc_equipmentSeat;};
            };
        };
    };
} forEach _devices;
missionNamespace setVariable ["ACME_eqDevices",_devices select {!isNull _x}];

private _boxes=missionNamespace getVariable ["ACME_eqOpenCoolers",[]];
{
    private _box=_x;if (isNull _box) then {continue;};
    private _users=(_box getVariable ["ACME_eqCoolerUsers",[]]) select {!isNull (_x select 0) && {alive (_x select 0)} && {serverTime<(_x select 1)} && {(_x select 0) distance _box<=4.5}};
    _box setVariable ["ACME_eqCoolerUsers",_users];
    private _open=_users isNotEqualTo [] || {serverTime < (_box getVariable ["ACME_eqCoolerDrawUntil",0])};
    if (_open isNotEqualTo (_box getVariable ["ACME_eqCoolerOpen",false])) then {
        _box setVariable ["ACME_eqCoolerOpen",_open,true];
        [_box,["ACME_BloodFridgeDoorClose","ACME_BloodFridgeDoorOpen"] select _open,30] call ACME_fnc_worldSfxNearby;
    };
} forEach _boxes;
missionNamespace setVariable ["ACME_eqOpenCoolers",_boxes select {
    !isNull _x && {(_x getVariable ["ACME_eqCoolerUsers",[]]) isNotEqualTo [] || {serverTime < (_x getVariable ["ACME_eqCoolerDrawUntil",0])}}
}];
