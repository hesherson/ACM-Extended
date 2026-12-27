// Hang the battery from the primary clip and dress its lead to the moving controller.
// _lit: the warmer is running on a patient's line, so the battery's green lamps glow (by night too).
params ["_slot","_tail","_bag","_size","_port",["_poleSlot",-1],["_lit",true]];
private _battery = objNull;
private _bearing = ACME_ivRigClipOffset vectorAdd [0,0,-0.029948];
if (_poleSlot >= 0) then {
    _bearing = (ACME_ivStand_hooks#_poleSlot) vectorAdd [0,0,.122698];
    private _seats = getArray (configOf _slot >> "ACME_hookSeats");
    if (count _seats > _poleSlot) then {_bearing = _seats#_poleSlot};
};
if (!isNull _slot) then {
    _battery = createSimpleObject ["acm_extended\models\qtts_hanging_pack"+(["_idle",""] select _lit)+".p3d",getPosWorld _slot,true];
} else {
    _battery = createSimpleObject ["acm_extended\models\qtts_held_battery_"+_size+".p3d",getPosWorld _bag,true];
    _battery attachTo [_bag,_port];
};
private _out = _battery selectionPosition ["power_out","Memory"];
private _in = _tail selectionPosition ["power_in","Memory"];
// Both ends share the same skin. Only the long free span changes shape.
private _cable = createSimpleObject ["ACME_QuantumCable",getPosWorld _tail,true];
private _pose = {
    params ["_state","_handler"];
    _state params ["_pack","_tail","_out","_in","_cable","_last","_slot","_bearing"];
    if (isNull _pack || {isNull _tail} || {isNull _cable}) exitWith {
        deleteVehicle _cable;
        if (_handler >= 0) then {[_handler] call CBA_fnc_removePerFrameHandler};
    };
    if (!isNull _slot) then {
        // Follow the rail in visual-world space. The case hangs under gravity
        // even when a client reconstructs the slot attachment on a tilted cord.
        private _seat = _slot modelToWorldVisualWorld _bearing;
        private _facing = vectorDirVisual _slot;
        if ((_state#8) == 0) then {_facing = _facing vectorMultiply -1};
        _facing set [2,0];
        _pack setVectorDirAndUp [vectorNormalized _facing,[0,0,1]];
        _pack setPosWorld _seat;
    };
    private _socket = _tail modelToWorldVisualWorld _in;
    private _plug = _pack modelToWorldVisualWorld _out;
    private _down = vectorUpVisual _tail;
    private _delta = _plug vectorDiff _socket;
    private _poseKey = [_socket,_plug,_down];
    if (_poseKey isEqualTo _last) exitWith {};
    _state set [5,_poseKey];
    // Put the ascending leg on the far side of the connector, away from the
    // battery leg. Keep the curl in the same plane as the two sockets.
    private _span = (_down vectorMultiply (_delta vectorDotProduct _down)) vectorDiff _delta;
    private _right = if (vectorMagnitude _span > .001) then {vectorNormalized _span} else {
        vectorNormalized ((vectorDirVisual _tail) vectorCrossProduct _down)
    };
    private _front = _down vectorCrossProduct _right;
    _cable setVectorDirAndUp [_front,_down];
    _cable setPosWorld _socket;
    private _correction = [(_delta vectorDotProduct _right)+.1,_delta vectorDotProduct _front,
        (_delta vectorDotProduct _down)+.55];
    {
        _cable animateSource [_x,(1+(_correction#_forEachIndex))*.5,true];
    } forEach ["reachX","reachY","reachZ"];
};
private _state = [_battery,_tail,_out,_in,_cable,[],_slot,_bearing,_poleSlot];
[_state,-1] call _pose;
[_pose,0,_state] call CBA_fnc_addPerFrameHandler;
[_battery,_cable]
