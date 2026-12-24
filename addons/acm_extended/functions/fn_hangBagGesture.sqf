/* B395: play a Hang Bag arm gesture on the provider and show it on every other machine.
 * _action: a CfgMovesBasic ManActions alias (ACME_HangBagArmUp / Hold / Down / None). The provider's own machine
 * plays it with playActionNow; the others are told to switch their copy of the unit to the same gesture state
 * (as the seizure gestures do, fn_seizureGestureSync.sqf), and only when theirs differs, so a machine that already
 * shows it is not restarted. Also used to remind late joiners (fn_hangBagTick.sqf). Pass the standing name; a
 * crouching provider gets the crouch version (...K). Returns the gesture state played. */
params [["_unit", objNull, [objNull]], ["_action", "", [""]], ["_remoteOnly", false, [false]]];
if (isNull _unit || {_action == ""}) exitWith {""};
// the crouching provider gets the set made against the crouch's torso (tools/build_hangbag_arm_gesture.py)
// (B430: every arm gesture that has a crouch version, the left arm's and the two-arm ones too)
if ((_action find "ACME_HangBag") == 0 && {stance _unit == "CROUCH"}
    && {isArray (configFile >> "CfgMovesBasic" >> "ManActions" >> (_action + "K"))}) then {
    _action = _action + "K";
};
private _state = (getArray (configFile >> "CfgMovesBasic" >> "ManActions" >> _action)) param [0, _action];
if (local _unit && {!_remoteOnly}) then {
    // Only the latest local command can retry. Observer refreshes must not
    // invalidate a pending raise, and a late raise must never undo a stop.
    private _serial = (_unit getVariable ["ACME_hang_GestureSerial",0]) + 1;
    _unit setVariable ["ACME_hang_GestureSerial",_serial];
    _unit playActionNow _action;
    // where the gesture graph does not lead from the current gesture to this one, set it directly
    [{
        params ["_unit", "_state", "_serial"];
        if (isNull _unit || {!local _unit} || {_serial != (_unit getVariable ["ACME_hang_GestureSerial",0])}) exitWith {};
        private _now = toLowerANSI gestureState _unit;
        if (_now == toLowerANSI _state) exitWith {};
        private _ours = _now find "acme_hangbag" == 0;
        if (!_ours && {!(_now in ["","<none>","gestureempty"] || {_now find "aidl" == 0})}) exitWith {};
        if (_state == "GestureEmpty" && {!_ours}) exitWith {};
        if (!alive _unit || {!isNull objectParent _unit} || {_unit getVariable ["ACE_isUnconscious",false]}
            || {lifeState _unit == "INCAPACITATED"}) exitWith {
            if (_ours) then {_unit switchGesture ["GestureEmpty",0,1,false]};
        };
        _unit switchGesture [_state, 0, 1, false];
    }, [_unit, _state, _serial], 0.15] call CBA_fnc_waitAndExecute;
};
["ACME_hangBagGesture", [_unit, _state]] call CBA_fnc_remoteEvent;
_state
