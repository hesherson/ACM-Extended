/*
 * Server: take a dragged thing off what it still hangs on (the drag's carrier, or the rescuer himself) and set
 * it down where it is (a Talon, held up by its handles: on what is under it). The carrier is removed. Does nothing to a
 * thing that hangs on anything else.
 * Arguments: 0: the thing, 1: the rescuer <OBJECT> (default: objNull), 2: only if it still hangs on this <OBJECT>
 *   (default: on whatever it hangs).
 */
params ["_thing", ["_unit", objNull], "_from"];
if (isNull _thing) exitWith {};
private _holder = attachedTo _thing;
if (isNull _holder || {!isNil "_from" && {_holder isNotEqualTo _from}}) exitWith {};
private _carried = _holder getVariable ["acme_drag_carrier", false];
if (_carried || {!isNull _unit && {_holder isEqualTo _unit}}) then {
    private _at = getPosWorld _thing;
    private _dir = vectorDir _thing;
    private _up = vectorUp _thing;
    detach _thing;
    if (isNull objectParent _thing) then {
        _thing setPosWorld _at;
        if !(_thing isKindOf "CAManBase") then {_thing setVectorDirAndUp [_dir, _up];};
    };
    if (_carried) then {deleteVehicle _holder;};
    // (a Talon was held up by its handles: whoever held it did not lower it, his game is gone. It is laid on what is
    // under it, or it hung in the air where he had it.)
    if (typeOf _thing in ["ACME_Talon_Open", "ACME_Talon_Occupied"] && {isNull objectParent _thing}) then {
        private _mass = getMass _thing;
        if (_mass > 1) then {_thing setVariable ["acme_sked_mass", _mass, true];};
        _thing setVariable ["acme_sked_lifted", true];
        [_thing, true] call acme_sked_fnc_srvSetDown;
    };
    // (a wheeled carrier is held up at its handles while it is pulled. The rescuer's machine parks it before this; with
    // his game gone nobody had, and it stood tilted, 4 to 9 cm up, and that much too high after every later pull.)
    if (typeOf _thing == "ACME_WheeledLitterCarrier" && {isNull _unit || {!isPlayer _unit}} && {isNull objectParent _thing}) then {
        ([_at, (_at select 2) + 0.25, _thing, _unit] call acme_sked_fnc_dragSupport) params ["_ground", "_normal"];
        private _flat = vectorNormalized [_dir select 0, _dir select 1, 0];
        _thing setPosWorld [_at select 0, _at select 1, _ground];
        _thing setVectorDirAndUp [vectorNormalized (_flat vectorDiff (_normal vectorMultiply (_flat vectorDotProduct _normal))), _normal];
    };
    // a casualty who still lies in the drag's own pose goes back to an ordinary one (one wrapped in the HPMK: to
    // the one wrapped pose, never to another)
    if (_thing isKindOf "CAManBase" && {alive _thing} && {(toLowerANSI animationState _thing) in ["acme_drag_rest", "acme_drag_limp", "acme_drag_trail_left", "acme_drag_trail_right"]}) then {
        private _back = ["AmovPpneMstpSnonWnonDnon", "unconscious"] select (_thing getVariable ["ACE_isUnconscious", false]);
        if (_thing getVariable ["ACM_core_Lying_State",false] && {!(_thing getVariable ["ACE_isUnconscious",false])}) then {_back = "ACM_LyingState";};
        if ((_thing getVariable ["ACME_hpmk_state", ""]) in ["wrapped", "exposed"]) then {_back = "ACME_Litter_Side";};
        [_thing, _back, 2] call ace_common_fnc_doAnimation;
    };
};
