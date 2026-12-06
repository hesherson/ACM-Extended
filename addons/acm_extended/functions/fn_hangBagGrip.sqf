// The hand animation drives the eyelet position. Gravity sets the bag's up axis.
params ["_bag","_medic","_offset","_selection","_rotation",["_model",""]];
if (isNull _bag) exitWith {};
private _grip = _bag getVariable ["ACME_hang_grip",objNull];
private _new = isNull _grip;
private _height = 0;
if (_new) then {
    _height = getNumber (configFile >> "CfgVehicles" >> _model >> "ACME_hangerHeight");
    if (_height > 0) then {
        _grip = createSimpleObject ["a3\weapons_f\empty.p3d",getPosWorld _medic,true];
        _bag setVariable ["ACME_hang_grip",_grip];
    };
};
// Custom bag classes can supply only a hand offset and rotation.
if (isNull _grip) exitWith {
    _bag attachTo [_medic,_offset,_selection,true];
    [_bag,_rotation] call BIS_fnc_setObjectRotation;
};
_grip attachTo [_medic,_offset,_selection,true];
[_grip,_rotation] call BIS_fnc_setObjectRotation;
if (!_new) exitWith {};
private _pose = {
    params ["_args","_handler"];
    _args params ["_bag","_grip","_medic","_height"];
    if (isNull _bag || {isNull _grip} || {isNull _medic}) exitWith {
        deleteVehicle _grip;
        if (_handler >= 0) then {[_handler] call CBA_fnc_removePerFrameHandler};
    };
    private _eyelet = _grip modelToWorldVisualWorld [0,0,-_height];
    private _forward = vectorDirVisual _medic;
    _forward set [2,0];
    _bag setVectorDirAndUp [vectorNormalized _forward,[0,0,-1]];
    _bag setPosWorld (_eyelet vectorDiff [0,0,_height]);
};
private _args = [_bag,_grip,_medic,_height];
[_args,-1] call _pose;
[_pose,0,_args] call CBA_fnc_addPerFrameHandler;
