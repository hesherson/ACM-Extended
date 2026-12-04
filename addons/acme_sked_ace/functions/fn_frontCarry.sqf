// The server owns the claim from pickup until release, including a disconnect.
params ["_actor","_object"];
if (!isServer || {!([_actor,_object] call acme_sked_fnc_frontCan)}) exitWith {};
private _bounds = boundingBoxReal _object;
private _litter = _object isKindOf "ACME_SKED_Open" || {_object isKindOf "ACME_SKED_Wrapped"};
private _halfWidth = if (_litter) then {.32} else {abs ((_bounds#0)#1) max abs ((_bounds#1)#1)};
_object setVariable ["acme_frontHolder",_actor,true];
_object setVariable ["ace_common_owner",_actor,true];
_actor setVariable ["acme_frontObject",_object,true];
[_actor,"forceWalk","acme_frontCarry",true] call ace_common_fnc_statusEffect_set;
_object attachTo [_actor,[0,.32+_halfWidth,.99-((_bounds#0)#2)]];
[_object,"carrierHeading",[_object,_actor,[[0,1,0],[1,0,0]] select _litter]] call acme_sked_fnc_sendLocal;
if (isPlayer _actor) then {[_actor,"frontControls",[_actor,_object]] call acme_sked_fnc_sendLocal};
private _patient = _object getVariable ["acme_sked_patient",objNull];
if (!isNull _patient) then {[_patient,"reattach",[_patient,_object]] call acme_sked_fnc_sendLocal};
[{
    params ["_args","_id"];
    _args params ["_actor","_object","_wasPlayer"];
    if (!isNull _object && {!isNull _actor} && {_object isEqualTo (_actor getVariable ["acme_frontObject",objNull])}
        && {attachedTo _object isEqualTo _actor} && {alive _actor} && {isNull objectParent _actor}
        && {!(_actor getVariable ["ACE_isUnconscious",false])} && {!_wasPlayer || {isPlayer _actor}}) exitWith {};
    [_id] call CBA_fnc_removePerFrameHandler;
    if ((!isNull _actor && {(_actor getVariable ["acme_frontObject",objNull]) isEqualTo _object}) ||
        {!isNull _object && {(_object getVariable ["acme_frontHolder",objNull]) isEqualTo _actor} && {!isNil {_object getVariable "acme_frontHolder"}}}) then {
        [_actor,_object,false,true] call acme_sked_fnc_frontRelease;
    };
},.25,[_actor,_object,isPlayer _actor]] call CBA_fnc_addPerFrameHandler;

