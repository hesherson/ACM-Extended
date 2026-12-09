/*
 * B425: a Talon II lying on the ground and a parked, empty wheeled carrier beside it, which "Mount on wheeled
 * carrier" (the Talon's handle nodes) and "Mount litter" (the carrier's menu) put together ("when a litter is near a
 * litter carrier, there should be the option to mount it, both for the litter carrier or the litter itself",
 * 2026-12-08). The docking itself is fn_carrierMount.sqf, as for a Talon set down over a carrier (carryDock).
 * Arguments: 0: rescuer, 1: the carrier or the Talon whose menu it is. Returns: [carrier, Talon], or [] if there is no
 * pair: the nearest one to the other within 2.5 m.
 */
params ["_actor", "_obj"];
private _cartFree = {
    (_this getVariable ["acme_cartReady", true]) && {isNull (_this getVariable ["acme_cartLitter", objNull])}
    && {isNull (_this getVariable ["acme_cartOperator", objNull])} && {isNull attachedTo _this} && {isNull objectParent _this}
    && {isNull (_this getVariable ["acme_drag_by", objNull])} && {isNull (_this getVariable ["ace_common_owner", objNull])}
    && {simulationEnabled _this}
};
private _litterFree = {
    (typeOf _this in ["ACME_Talon_Open", "ACME_Talon_Occupied"]) && {isNull attachedTo _this} && {isNull objectParent _this}
    && {isNull (_this getVariable ["acme_drag_by", objNull])} && {isNull (_this getVariable ["ace_common_owner", objNull])}
    && {isNull (_this getVariable ["acme_carry_rear", objNull])} && {!(_this getVariable ["acme_sked_lifted", false])}
    && {((_this getVariable ["acme_sked_bearers", []]) findIf {!isNull _x}) < 0}
    && {!(_this getVariable ["acme_talon_busy", false])} && {!(_this getVariable ["acme_hoistRigged", false])}
    // (not while a casualty is being loaded onto it, nor for half a minute after a placer set it down: as cartLift)
    && {!((_this getVariable ["acme_sked_patient", objNull]) getVariable ["acme_sked_loading", false])}
    && {serverTime - ((_this getVariable ["acme_sked_placer", []]) param [1, -100]) >= 30}
    && {simulationEnabled _this}
};
// both lie on the ground: a carrier stands on it, so a Talon lies under its rails (not on a table, a roof, a deck)
private _level = {params ["_a", "_b"]; abs (((getPosASL _a) select 2) - ((getPosASL _b) select 2)) < 0.6};
if (typeOf _obj == "ACME_WheeledLitterCarrier") exitWith {
    if !(_obj call _cartFree) exitWith {[]};
    private _near = (nearestObjects [_obj, ["ACME_Talon_Open", "ACME_Talon_Occupied"], 2.5, true]) select {
        _x distance2D _obj <= 2.5 && {_x call _litterFree} && {[_x, _obj] call _level}
    };
    if (_near isEqualTo []) exitWith {[]};
    [_obj, _near select 0]
};
if !(_obj call _litterFree) exitWith {[]};
private _near = (nearestObjects [_obj, ["ACME_WheeledLitterCarrier"], 2.5, true]) select {
    _x distance2D _obj <= 2.5 && {_x call _cartFree} && {[_x, _obj] call _level}
};
if (_near isEqualTo []) exitWith {[]};
[_near select 0, _obj]
