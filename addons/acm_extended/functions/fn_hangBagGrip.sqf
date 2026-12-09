// The hand animation drives the eyelet position. Gravity sets the bag's up axis.
// _left: the bag goes in the other hand, on the mirror image of the right hand's tuned spot (B430, two bags up).
params ["_bag","_medic","_offset","_selection","_rotation",["_model",""],["_left",false]];
if (isNull _bag) exitWith {};
private _grip = _bag getVariable ["ACME_hang_grip",objNull];
private _new = isNull _grip;
private _height = _bag getVariable ["ACME_hang_gripHeight",0];
if (_new) then {
    _height = getNumber (configFile >> "CfgVehicles" >> _model >> "ACME_hangerHeight");
    if (_height > 0) then {
        _grip = createSimpleObject ["a3\weapons_f\empty.p3d",getPosWorld _medic,true];
        _bag setVariable ["ACME_hang_grip",_grip];
        _bag setVariable ["ACME_hang_gripHeight",_height];
        _bag setVariable ["ACME_hang_gripLeft",_left];
    };
} else {
    _left = _bag getVariable ["ACME_hang_gripLeft",false];
};
// Custom bag classes can supply only a hand offset and rotation.
if (isNull _grip) exitWith {
    _bag attachTo [_medic,_offset,_selection,true];
    [_bag,_rotation] call BIS_fnc_setObjectRotation;
};
if (_left) then {
    // The right hand's placement is an offset and a turn, with the bag's eyelet a hanger's height down the turned
    // grip. The left hand takes the mirror image of that eyelet point, so the grip itself needs no turn.
    private _probe = createSimpleObject ["a3\weapons_f\empty.p3d",[0,0,0],true];
    [_probe,_rotation] call BIS_fnc_setObjectRotation;
    private _eye = _offset vectorAdd ((vectorUp _probe) vectorMultiply -_height);
    deleteVehicle _probe;
    _grip attachTo [_medic,[-(_eye select 0),_eye select 1,_eye select 2],[_selection,"LeftHand"] select (_selection == "RightHand"),true];
} else {
    _grip attachTo [_medic,_offset,_selection,true];
    [_grip,_rotation] call BIS_fnc_setObjectRotation;
};
if (!_new) exitWith {};
private _pose = {
    params ["_args","_handler"];
    _args params ["_bag","_grip","_medic","_height","_eye"];
    if (isNull _bag || {isNull _grip} || {isNull _medic}) exitWith {
        deleteVehicle _grip;
        if (_handler >= 0) then {[_handler] call CBA_fnc_removePerFrameHandler};
    };
    private _eyelet = _grip modelToWorldVisualWorld _eye;
    // B430: the bag rides on the provider (attachTo, sent again each frame with the place under the hand) instead
    // of being moved with setPosWorld. A simple object that is moved by setPosWorld leaves everything attached to
    // it behind: since B418 the drip chamber, the tail and the tube's upper end stayed where the hand was when the
    // hold began, at hip height, and the tube never reached the raised bag. Measured in game: attached this way the
    // bag sits exactly under the hand in the drawn frame and its attached pieces go with it. The provider stands
    // upright, so "forward and upside down" in their axes is what the world axes gave before.
    _bag attachTo [_medic,_medic worldToModelVisual (ASLToAGL (_eyelet vectorDiff [0,0,_height]))];
    _bag setVectorDirAndUp [[0,1,0],[0,0,-1]];
};
private _args = [_bag,_grip,_medic,_height,[0,0,[-_height,0] select _left]];
[_args,-1] call _pose;
[_pose,0,_args] call CBA_fnc_addPerFrameHandler;
