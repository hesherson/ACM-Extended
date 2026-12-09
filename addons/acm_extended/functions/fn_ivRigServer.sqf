params ["_mode","_actor",["_point",[]],["_normal",[]],["_clicked",objNull]];
if (!isServer || {isNull _actor}) exitWith {};
private _say = {["ACME_ivStandMessage",[_this],_actor] call CBA_fnc_targetEvent;};
private _pending = _actor getVariable ["ACME_ivRigPending",objNull];
if (_mode == "cancel") exitWith {
    _actor setVariable ["ACME_ivRigPending",nil,true];
    if (!isNull _pending) then {deleteVehicle _pending;};
};
if (!alive _actor || {!isNull objectParent _actor} || {_actor getVariable ["ACE_isUnconscious",false]}) exitWith {};
if (_mode == "remove") exitWith {
    if (isNull _clicked || {eyePos _actor vectorDistance getPosWorld _clicked > (getNumber (configFile >> "CfgVehicles" >> "ACME_IVRigAnchor" >> "ACME_placementReach") + .25)}) exitWith {};
    private _root = _clicked getVariable ["ACME_ivRigRoot",objNull];
    if (isNull _root) exitWith {};
    private _nodes = _root getVariable ["ACME_ivRigNodes",[]];
    if ((_nodes findIf {
        ((_x getVariable ["ACME_ivStand_slots",[]]) findIf {!isNull _x}) >= 0 ||
        {((_x getVariable ["ACME_ivStand_staged",[]]) findIf {_x isNotEqualTo []}) >= 0}
    }) >= 0) exitWith {"Take the bags down first." call _say;};
    {deleteVehicle _x;} forEach _nodes;
};
if !(_mode in ["start","finish"]) exitWith {};
if (count _point != 3 || {count _normal != 3} || {eyePos _actor vectorDistance _point > (getNumber (configFile >> "CfgVehicles" >> "ACME_IVRigAnchor" >> "ACME_placementReach") + .25)}) exitWith {};
// Extend the sight ray through the clicked point. Extending along the surface
// normal shifts oblique hits toward the actor and shortens narrow spans.
private _eye = eyePos _actor;
private _through = _point vectorAdd ((vectorNormalized (_point vectorDiff _eye)) vectorMultiply 0.07);
private _hit = [_eye,_through,_actor] call ACME_fnc_ivRigSurface;
if (_hit isEqualTo [] || {(_hit select 0) vectorDistance _point > 0.12}) exitWith {"That anchor needs a hard surface within reach." call _say;};
_hit params ["_surface","_face","_support"];
private _pos = _surface vectorAdd (_face vectorMultiply 0.045);
// The knot's bight runs back into the clicked surface; its standing end
// meets the simulated line at the model origin. Roll the knot toward the span.
private _orientKnot = {
    params ["_pin","_face","_toward"];
    private _across = _toward vectorDiff (_face vectorMultiply (_toward vectorDotProduct _face));
    if (vectorMagnitude _across < 0.001) then {
        private _axis = if (abs (_face select 2) < 0.9) then {[0,0,1]} else {[0,1,0]};
        _across = _axis vectorDiff (_face vectorMultiply (_axis vectorDotProduct _face));
    };
    _pin setVectorDirAndUp [_face,vectorNormalized _across];
};
private _facing = vectorNormalized [_face select 0,_face select 1,0];
if (vectorMagnitude _facing < 0.1) then {_facing = [0,1,0];};
private _make = {
    params ["_class","_p"];
    private _node = createVehicle [_class,ASLToAGL _p,[],0,"CAN_COLLIDE"];
    _node enableSimulationGlobal false;
    _node allowDamage false;
    _node setVectorDirAndUp [_facing,[0,0,1]];
    _node setPosWorld _p;
    if (_class == "ACME_IVCarabiner") then {_node setVariable ["ACME_ivStand_hookIndices",[0],true];};
    _node
};
if (_mode == "start") exitWith {
    if (!isNull _pending) exitWith {};
    private _pin = ["ACME_IVRigAnchor",_pos] call _make;
    [_pin,_face,[0,0,1]] call _orientKnot;
    _actor setVariable ["ACME_ivRigPending",_pin,true];
    _pin setVariable ["ACME_ivRigDrawing",_actor,true];
    ACME_ivRig_draws pushBack [_actor,_pin,serverTime + 180];
    "Walk the cord out, aim at a second surface and fasten the free end." call _say;
};
private _nodes = [_pos];
if (_mode == "finish") then {
    if (isNull _pending) exitWith {_nodes = [];};
    _nodes = [getPosWorld _pending,_pos] call ACME_fnc_ivRigLayout;
    _facing = vectorNormalized ((_pos vectorDiff getPosWorld _pending) vectorCrossProduct [0,0,1]);
};
if (_nodes isEqualTo []) exitWith {"Choose a second anchor 0.8 to 5.85 m away with room between the hooks." call _say;};
private _loaded = +_nodes;
for "_i" from 1 to (count _loaded - 2) do {_loaded set [_i,(_nodes select _i) vectorDiff [0,0,0.065]];};
if (!([_nodes,_facing,_actor] call ACME_fnc_ivRigClear) || {!([_loaded,_facing,_actor] call ACME_fnc_ivRigClear)}) exitWith {"The bag or cord would hit the surface. Choose a clearer spot." call _say;};
_actor setVariable ["ACME_ivRigPending",nil,true];
_pending setVariable ["ACME_ivRigDrawing",nil,true];
private _objects = [_pending];
for "_i" from 1 to (count _nodes - 2) do {
    private _clip = ["ACME_IVCarabiner",_nodes select _i] call _make;
    _objects pushBack _clip;
};
private _end = ["ACME_IVRigAnchor",_pos] call _make;
private _span = _pos vectorDiff getPosWorld _pending;
[_pending,vectorDir _pending,_span] call _orientKnot;
[_end,_face,_span vectorMultiply -1] call _orientKnot;
_objects pushBack _end;
ACME_ivRig_spans pushBack [_objects,_nodes];
private _root = _objects select 0;
{_x setVariable ["ACME_ivRigRoot",_root,true];} forEach _objects;
_root setVariable ["ACME_ivRigNodes",_objects,true];
