/* v1.4.1.2: every client's local half of fn_coolerPropCue. The cooler is a local simple object made from the same
   models a deployed cooler box uses, so nothing is created on the network. It is set down closed, opens a moment later,
   lifts a unit out on each draw, and closes and goes away when the medic's menu closes. A 1 Hz check, running only while
   a prop exists, removes it if the medic dies, leaves, gets into a vehicle or the close never arrives. */
params [["_medic",objNull],["_phase",""],["_serial",0],["_size",4],["_pos",[]],["_vecDir",[0,1,0]],["_vecUp",[0,0,1]]];
if (!hasInterface || {isNull _medic}) exitWith {false};
private _props = missionNamespace getVariable ["ACME_coolerProps",createHashMap];
missionNamespace setVariable ["ACME_coolerProps",_props];
private _key = hashValue _medic;
private _entry = _props getOrDefault [_key,[]];
private _drop = {
    params ["_entry"];
    {deleteVehicle _x;} forEach ([_entry select 3] + (_entry select 4));
};
private _place = {
    params ["_entry","_open"];
    _entry params ["","","_size","_old","","_pos","_vecDir","_vecUp"];
    private _object = createSimpleObject [format ["\acme_bloodcooler\bloodcooler%1u_%2.p3d",_size,["closed","open"] select _open],_pos,true];
    _object setVectorDirAndUp [_vecDir,_vecUp];
    // Rest the model's lowest point on the surface the medic's client found.
    _object setPosWorld (_pos vectorAdd (_vecUp vectorMultiply -(((boundingBoxReal _object) select 0) select 2)));
    if (!isNull _old) then {deleteVehicle _old;};
    _entry set [3,_object];
};
if (_phase == "close") exitWith {
    if (_entry isEqualTo [] || {(_entry select 1) != _serial}) exitWith {false};
    _props deleteAt _key;
    if (!isNull (_entry select 3)) then {[_entry,false] call _place;};
    [_drop,[_entry],0.8] call CBA_fnc_waitAndExecute;
    true
};
if !(_phase in ["open","draw"]) exitWith {false};
if (count _pos != 3 || {!(_size in [1,2,4])}) exitWith {false};
if (_entry isNotEqualTo [] && {(_entry select 1) != _serial}) then {[_entry] call _drop; _entry = [];};
private _fresh = _entry isEqualTo [];
if (_fresh) then {
    // Too far away to matter: remember nothing, a later draw places it if this client comes close.
    if (((positionCameraToWorld [0,0,0]) distance (ASLToAGL _pos)) > 300) exitWith {};
    // [medic, serial, size, object, bag props, posASL, dir, up, last heard]
    _entry = [_medic,_serial,_size,objNull,[],_pos,_vecDir,_vecUp,diag_tickTime];
    _props set [_key,_entry];
    [_entry,false] call _place;
    [{
        params ["_entry","_key","_place"];
        private _props = missionNamespace getVariable ["ACME_coolerProps",createHashMap];
        if ((_props getOrDefault [_key,[]]) isEqualTo _entry) then {[_entry,true] call _place;};
    },[_entry,_key,_place],0.6] call CBA_fnc_waitAndExecute;
    if (missionNamespace getVariable ["ACME_coolerPropWatch",-1] < 0) then {
        missionNamespace setVariable ["ACME_coolerPropWatch",[{
            private _props = missionNamespace getVariable ["ACME_coolerProps",createHashMap];
            {
                private _entry = _props get _x;
                private _medic = _entry select 0;
                if (isNull _medic || {!alive _medic} || {!isNull objectParent _medic}
                    || {((getPosASLVisual _medic) distance (_entry select 5)) > 4}
                    || {diag_tickTime > (_entry select 8) + 900}) then {
                    {deleteVehicle _x;} forEach ([_entry select 3] + (_entry select 4));
                    _props deleteAt _x;
                };
            } forEach (keys _props);
            if (count _props == 0) then {
                [missionNamespace getVariable ["ACME_coolerPropWatch",-1]] call CBA_fnc_removePerFrameHandler;
                missionNamespace setVariable ["ACME_coolerPropWatch",-1];
            };
        },1] call CBA_fnc_addPerFrameHandler];
    };
};
if (_entry isEqualTo []) exitWith {false};
_entry set [8,diag_tickTime];
if (_phase == "draw") then {
    // One blood unit rises out of the open cooler and is gone, as the medic takes it. Local, under one second.
    [{
        params ["_entry","_key"];
        private _props = missionNamespace getVariable ["ACME_coolerProps",createHashMap];
        if !((_props getOrDefault [_key,[]]) isEqualTo _entry) exitWith {};
        private _start = (_entry select 5) vectorAdd ((_entry select 7) vectorMultiply 0.08);
        private _bag = createSimpleObject ["ACME_IVBagObject",_start,true];
        _bag setObjectTexture [0,"\z\ace\addons\medical_treatment\data\IVBag_blood_500ml_ca.paa"];
        _bag setObjectScale 0.6;
        (_entry select 4) pushBack _bag;
        [{
            params ["_args","_handle"];
            _args params ["_entry","_bag","_start","_began"];
            private _t = (diag_tickTime - _began) / 0.9;
            if (isNull _bag || {_t >= 1}) exitWith {
                [_handle] call CBA_fnc_removePerFrameHandler;
                (_entry select 4) deleteAt ((_entry select 4) find _bag);
                deleteVehicle _bag;
            };
            _bag setPosWorld (_start vectorAdd ((_entry select 7) vectorMultiply (0.35 * _t)));
            _bag setVectorDirAndUp [_entry select 6,_entry select 7];
        },0,[_entry,_bag,_start,diag_tickTime]] call CBA_fnc_addPerFrameHandler;
    },[_entry,_key],[0,0.7] select _fresh] call CBA_fnc_waitAndExecute;
};
true
