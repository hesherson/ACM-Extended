// Observer-local rope helpers isolate the rig from player, bag and scenery mass.
params ["_start","_end",["_draw",false]];
private _make = {
    params ["_p"];
    private _h = "ace_fastroping_helper" createVehicleLocal ASLToAGL _p;
    _h allowDamage false;
    _h hideObject true;

    _h setPosASL _p;
    _h
};
private _a = [getPosWorld _start] call _make;
private _b = [getPosWorld _start] call _make;
private _hand = {params ["_unit"]; _unit modelToWorldVisualWorld (_unit selectionPosition ["LeftHand","FireGeometry"])};
_a attachTo [_start,[0,0,0]];
private _target = if (_draw) then {[_end] call _hand} else {getPosWorld _end};
private _origin = getPosWorld _start;
if (_draw && {_origin vectorDistance _target > 5.85}) then {_target = _origin vectorAdd ((vectorNormalized (_target vectorDiff _origin)) vectorMultiply 5.85);};
private _length = ((_origin vectorDistance _target) * 1.006 + 0.005) max 0.10 min 6;
_b attachTo [if (_draw) then {_start} else {_end},if (_draw) then {_start worldToModel (ASLToAGL _target)} else {[0,0,0]}];
_a enableRopeAttach true;
_b enableRopeAttach true;
private _rope = ropeCreate [_a,[0,0,0],_b,[0,0,0],_length,[],[],"ACME_IVRigCord",48];
if (isNull _rope) exitWith {deleteVehicle _a; deleteVehicle _b;};
// All sections belong to one hanging cord. The sag between samples of its parabola
// scales with the square of their spacing. Point loads are already applied at the slots.
private _sectionSag = -1;
if (!_draw) then {
    private _root = _start getVariable ["ACME_ivRigRoot",objNull];
    private _nodes = _root getVariable ["ACME_ivRigNodes",[]];
    if (count _nodes >= 3) then {
        private _first = _nodes select 0;
        private _last = _nodes select (count _nodes - 1);
        private _dip = 0.22 min (0.055 * (_first distance _last));
        private _fraction = (_start distance2D _end) / (_first distance2D _last);
        _sectionSag = _dip * _fraction^2;
    };
};
[_rope,_start,[_end,_b] select _draw,[_length,6] select _draw,false,[0,0,0],[0,0,0],_sectionSag] call ACME_fnc_pinnedCord;
_start setVariable [["ACME_ivRigFixedRope","ACME_ivRigPayRope"] select _draw,_rope];
[{
    params ["_args","_pfh"];
    _args params ["_start","_end","_a","_b","_rope","_draw","_hand","_length"];
    if (player distance _start > 55 || {isNull _start} || {isNull _end} || {isNull _rope} || {_draw && {(_end getVariable ["ACME_ivRigPending",objNull]) isNotEqualTo _start}}) exitWith {
        [_pfh] call CBA_fnc_removePerFrameHandler;
        if (!isNull _rope) then {ropeDestroy _rope;};
        deleteVehicle _a; deleteVehicle _b;
    };
    private _origin = getPosWorldVisual _start;
    private _target = getPosWorldVisual _end;
    if (_draw) then {
        _target = [_end] call _hand;
        private _delta = _target vectorDiff _origin;
        private _distance = vectorMagnitude _delta;
        if (_distance > 5.85) then {_target = _origin vectorAdd ((vectorNormalized _delta) vectorMultiply 5.85);};
        private _wanted = (((_distance + 0.12) min 6) max 0.18);
        if (abs (_wanted - _length) > 0.045) then {ropeUnwind [_rope,8,_wanted]; _args set [7,_wanted];};
    };
    
    if (_draw && {_b distance (ASLToAGL _target) > 0.002}) then {_b attachTo [_start,_start worldToModel (ASLToAGL _target)];};
},[0.25,0] select _draw,[_start,_end,_a,_b,_rope,_draw,_hand,_length]] call CBA_fnc_addPerFrameHandler;
