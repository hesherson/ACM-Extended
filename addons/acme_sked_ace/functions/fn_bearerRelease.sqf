/*
 * Where a rescuer is local: they have let go. Walk is free again; standing.
 * Arguments: 0: rescuer.
 */
params ["_unit", "_released"];
private _current = _unit getVariable ["acme_sked_bearing", objNull];
if (!local _unit || {!isNull _current && {_current isNotEqualTo _released}}) exitWith {};
// (B443c: his right-click hint, fn_bearerLocal.sqf)
if (!isNil {_unit getVariable "acme_sked_bearerHint"}) then {
    _unit setVariable ["acme_sked_bearerHint", nil];
    if (_unit isEqualTo (call ace_common_fnc_player)) then {[] call ace_interaction_fnc_hideMouseHint;};
};
private _parent = _unit getVariable ["acme_sked_bearerParent", objNull];
if (!isNull attachedTo _unit && {(attachedTo _unit) in [_parent, _released]}) then {detach _unit;};
_unit setVariable ["acme_sked_bearerParent", nil]; _unit setVariable ["acme_sked_bearerSpot", nil];
// (B443c: he rode stepping at his side: he stands again where he was let go)
if (!isNil {_unit getVariable "acme_sked_bearerStep"}) then {
    _unit setVariable ["acme_sked_bearerStep", nil];
    // (nor one in handcuffs or with his hands up: ACE has put him into that pose)
    if ([_unit] call acme_sked_fnc_isCaptive) exitWith {};
    // (not one who was knocked out, got into a vehicle or lay down: he plays nothing then)
    if (alive _unit && {isNull objectParent _unit} && {stance _unit != "PRONE"} && {!(_unit getVariable ["ACE_isUnconscious", false])}) then {_unit playMoveNow "AmovPercMstpSnonWnonDnon";};
};
private _watch = _unit getVariable ["acme_sked_bearerWatch", -1];
if (_watch >= 0) then {[_watch] call CBA_fnc_removePerFrameHandler;};
_unit setVariable ["acme_sked_bearerWatch", nil];
_unit setVariable ["acme_sked_leading",nil];
[_unit,"acme_sked",true] call acme_sked_fnc_dragPace;
[_unit,"blockSprint","acme_sked",false] call ace_common_fnc_statusEffect_set;
[_unit, "forceWalk", "acme_sked", false] call ace_common_fnc_statusEffect_set;
