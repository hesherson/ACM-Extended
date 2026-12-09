/*
 * The nearest laid out SKED within 3.5 m of a unit that nobody is moving.
 * Arguments: 0: unit. Returns: object (objNull if none).
 */
params ["_unit", ["_skedOnly", false], ["_all",false]];
private _near = (nearestObjects [_unit, ["ACME_SKED_Open"], 3.5]) select {
    (!_skedOnly || {typeOf _x == "ACME_SKED_Open"}) && {isNull attachedTo _x || {[_x] call acme_sked_fnc_carrierParked}}
        && {!(_x getVariable ["acme_talon_busy", false])}
        && {isNull (_x getVariable ["ace_common_owner", objNull])}
    && {isNull (_x getVariable ["acme_drag_by", objNull])}
    && {(_x getVariable ["acme_sked_placer",[]]) isEqualTo [] || {(_unit getVariable ["acme_sked_placing",objNull]) isEqualTo _x}
        || {serverTime - ((_x getVariable ["acme_sked_placer",[]]) param [1,-100]) >= 30}}
};
if (_all) exitWith {_near};
_near param [0,objNull]
