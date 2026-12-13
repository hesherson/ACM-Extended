params ["_actor","_action","_target"];
if (isNull _target || {!alive _actor} || {([_actor, _target] call acme_sked_fnc_reach) > 3} || {!isNull objectParent _actor} || {_actor getVariable ["ACE_isUnconscious",false]}) exitWith {false};
// his hands are free: he wheels, carries, drags or bears nothing
private _free = isNull (_actor getVariable ["acme_frontObject",objNull]) && {isNull (_actor getVariable ["acme_carry_litter",objNull])} && isNull ([_actor] call acme_sked_fnc_carrierHeld) && {isNull (_actor getVariable ["acme_drag_target",objNull])} && {isNull (_actor getVariable ["acme_sked_bearing",objNull])} && {isNull (_actor getVariable ["acme_cartInHand",objNull])} && {!(_actor getVariable ["ace_dragging_isCarrying",false])} && {!(_actor getVariable ["ace_dragging_isDragging",false])};
// B425: a Talon lying by a parked, empty carrier is mounted on it from either one's menu (fn_carrierPair.sqf)
if (_action == "cartMount") exitWith {
    _free && {
        private _pair = [_actor, _target] call acme_sked_fnc_carrierPair;
        _pair isNotEqualTo [] && {(_pair findIf {_actor distance _x > 3.5}) < 0}
    }
};
if (typeOf _target == "ACME_WheelCase") exitWith {
    if (!isNull attachedTo _target || {!isNull (_target getVariable ["ace_common_owner",objNull])} || {serverTime < (_target getVariable ["acme_caseBusyUntil",-1])}) exitWith {false};
    private _open = _target getVariable ["acme_caseOpen",false];
    private _cart = _target getVariable ["acme_caseCarrier",objNull];
    private _stage = _target getVariable ["acme_caseStage",0];
    private _near = !isNull _cart && {_cart distance2D _target < 2.6} && {isNull (_cart getVariable ["acme_cartOperator",objNull])} && {isNull (_cart getVariable ["acme_cartLitter",objNull])};
    switch (_action) do {
        case "caseOpen": {!_open};
        case "caseClose": {_open};
        case "frameOut": {_open && {_stage == 0}};
        case "wheelLOut": {_open && {_stage == 1} && {_near}};
        case "wheelROut": {_open && {_stage == 2} && {_near}};
        case "spreadFrame": {_open && {_stage == 3} && {_near}};
        case "foldFrame": {_open && {_stage == 4} && {_near}};
        case "wheelRIn": {_open && {_stage == 3} && {_near}};
        case "wheelLIn": {_open && {_stage == 2} && {_near}};
        case "frameIn": {_open && {_stage == 1} && {_near}};
        default {false};
    }
};
if (typeOf _target != "ACME_WheeledLitterCarrier" || {!(_target getVariable ["acme_cartReady",true])}) exitWith {false};
private _operator = _target getVariable ["acme_cartOperator",objNull];
if (_action == "cartPark") exitWith {_operator isEqualTo _actor};
if (!isNull _operator) exitWith {false};
private _litter = _target getVariable ["acme_cartLitter",objNull];
if (_action == "cartDock") exitWith {
    private _held = [_actor] call acme_sked_fnc_carrierHeld;
    isNull _litter && {!isNull _held} && {_held distance2D _target < 1.35} && {abs ((getPosASL _held select 2)-(getPosASL _target select 2)) < 1.65}
};
if (!isNull _litter && {serverTime - ((_litter getVariable ["acme_sked_placer",[]]) param [1,-100]) < 30}) exitWith {false};
// (B425: by the grips, or with a Talon docked by its head handles, which he holds then: WheelCarrier.hpp acmeHold*)
_free && {(_action == "cartPull" && {_actor distance2D (_target modelToWorld [0,[-.77,-1.07] select !isNull _litter,.64]) <= 3}) || {_action == "cartLift" && {!isNull _litter} && {([_actor, _litter] call acme_sked_fnc_reach) <= 3}}}
