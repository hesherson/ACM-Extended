params ["_actor","_object",["_docking",false],["_forced",false]];
if (!isServer) exitWith {};
private _at = getPosWorld _object;
private _up = [0,0,1];
private _dir = vectorDir _object;
private _stable = true;
if (!isNull _object && {!_docking}) then {
    private _box = boundingBoxReal _object;
    private _bottom = (_box#0)#2;
    private _ceiling = (_at#2)+_bottom+.10;
    ([_at,_ceiling,_object,_actor] call acme_sked_fnc_dragSupport) params ["_z","_normal"];
    _up = _normal;
    private _litter = _object isKindOf "ACME_SKED_Open" || {_object isKindOf "ACME_SKED_Wrapped"};
    private _length = if (_litter) then {.55} else {(((_box#1)#1)-((_box#0)#1))*.30};
    private _width = if (_litter) then {.15} else {(((_box#1)#0)-((_box#0)#0))*.30};
    {
        private _sample = _object modelToWorldWorld [_width*(_x#0),_length*(_x#1),0];
        private _height = ([_sample,_ceiling,_object,_actor] call acme_sked_fnc_dragSupport)#0;
        private _gradient = ((_sample vectorDiff _at) vectorDotProduct [_up#0,_up#1,0])/((_up#2) max .3);
        if (abs (_height-(_z-_gradient)) > .13) exitWith {_stable = false};
    } forEach [[-1,-1],[-1,1],[1,-1],[1,1]];
    _at set [2,_z-_bottom+.005];
};
if (!_stable && {!_forced}) exitWith {
    ["ace_common_displayText",["Move the load fully over the surface",1.8],_actor] call CBA_fnc_targetEvent;
};
if (!isNull _actor) then {
    _actor setVariable ["acme_frontObject",nil,true];
    [_actor,"forceWalk","acme_frontCarry",false] call ace_common_fnc_statusEffect_set;
};
if (isNull _object) exitWith {};
_object setVariable ["acme_frontHolder",nil,true];
_object setVariable ["ace_common_owner",nil,true];
if (!isNull attachedTo _object && {attachedTo _object != _actor}) exitWith {};
detach _object;
if (!_docking) then {
    _dir = vectorNormalized (_dir vectorDiff (_up vectorMultiply (_dir vectorDotProduct _up)));
    [_object,"frontSeat",[_object,_at,_dir,_up]] call acme_sked_fnc_sendLocal;
    private _patient = _object getVariable ["acme_sked_patient",objNull];
    if (!isNull _patient) then {[_patient,"reattach",[_patient,_object]] call acme_sked_fnc_sendLocal};
};

