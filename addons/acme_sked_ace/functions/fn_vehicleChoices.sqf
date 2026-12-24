// One pass per menu expansion. Do not let a parked carrier offer a seat
// request while the litter is still clamped to it.
params ["_source","_actor"];
private _patient = _source getVariable ["acme_sked_patient",objNull];
if (isNull _patient || {!isNull attachedTo _source} || {!([_actor,_source] call acme_sked_fnc_canUnstrapLitter)}) exitWith {[]};
private _racks = [_source] call acme_sked_fnc_vehicleLitterNear;
private _seats = if (alive _patient) then {[_patient,10] call ace_common_fnc_nearestVehiclesFreeSeat} else {[]};
private _choices = [];
{
    if (alive _x && {abs speed _x < 4} && {_actor distance _x < 12}) then {
        private _kinds = [];
        if (_x in _racks && {_source distance _x < 12}) then {_kinds pushBack "rack"};
        if (_x in _seats) then {_kinds pushBack "seat"};
        if (_kinds isNotEqualTo []) then {_choices pushBack [_x,_kinds]};
    };
} forEach ((_racks + _seats) arrayIntersect (_racks + _seats));
_choices
