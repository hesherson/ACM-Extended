// Both the front and rear bearer can lower the same deployed Talon.
params ["_actor"];
private _litter = _actor getVariable ["acme_drag_target",objNull];
if (isNull _litter) then {_litter = _actor getVariable ["acme_frontObject",objNull]};
if (isNull _litter) then {_litter = _actor getVariable ["acme_carry_litter",objNull]};
if (isNull _litter) then {
    _litter = _actor getVariable ["acme_sked_bearing",objNull];
    if !(_litter getVariable ["acme_sked_lifted",false]) then {_litter = objNull};
};
// (B437: and one held with ACE's Carry, as it is when taken off a carrier: fn_carrierCommand.sqf cartDock)
if (isNull _litter && {_actor getVariable ["ace_dragging_isCarrying",false]}) then {_litter = _actor getVariable ["ace_dragging_carriedObject",objNull]};
if !(typeOf _litter in ["ACME_Talon_Open","ACME_Talon_Occupied"]) exitWith {objNull};
_litter
