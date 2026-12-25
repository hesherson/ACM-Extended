/*
 * Where the second rescuer is local: he lets go of the foot end. Safe to call when he holds nothing.
 * Arguments: 0: rescuer, 1: tell the server <BOOL> (default: true).
 */
params ["_unit", ["_tell", true]];
private _pfh = _unit getVariable ["acme_carry_pfh", -1];
if (_pfh >= 0) then {
    [_pfh] call CBA_fnc_removePerFrameHandler;
    _unit setVariable ["acme_carry_pfh", nil];
};
if (_pfh >= 0 || {toLowerANSI gestureState _unit in ["acme_collargrip","acme_dragriflegrip"]}) then {["acme_drag_grip",[_unit,false]] call CBA_fnc_globalEvent;};
// (B443c: he rode at the foot end, on the drag's carrier: he stands again where he let go)
if (!isNil {_unit getVariable "acme_carry_step"}) then {
    if ((attachedTo _unit) getVariable ["acme_drag_carrier", false]) then {detach _unit;};
    _unit setVariable ["acme_carry_step", nil];
    // (nor one in handcuffs or with his hands up: ACE has put him into that pose)
    if ([_unit] call acme_sked_fnc_isCaptive) exitWith {};
    // (not one who was knocked out, got into a vehicle or lay down: he plays nothing then)
    if (alive _unit && {isNull objectParent _unit} && {stance _unit != "PRONE"} && {!(_unit getVariable ["ACE_isUnconscious", false])}) then {_unit playMoveNow "AmovPercMstpSnonWnonDnon";};
};
if (_pfh >= 0 && {_unit isEqualTo (call ace_common_fnc_player)}) then {[] call ace_interaction_fnc_hideMouseHint;};
[_unit, "forceWalk", "acme_carry", false] call ace_common_fnc_statusEffect_set;
[_unit, "blockSprint", "acme_carry", false] call ace_common_fnc_statusEffect_set;
[_unit] call acme_sked_fnc_carryBandEnd;
[_unit, "acme_carry", true] call acme_sked_fnc_dragPace;
if (_tell) then {[_unit, "carryRearEnd"] call acme_sked_fnc_request;};
