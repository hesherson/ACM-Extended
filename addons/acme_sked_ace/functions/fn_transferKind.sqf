// Shared by click preview and server commit. Distances are measured in 3D.
params ["_actor","_source","_dest",["_want",""]];
// (a vehicle is reached from beside its hull: a large aircraft's ramp is far from its middle, fn_vehicleReach.sqf)
private _isVehicle = _dest isKindOf "AllVehicles" && {!(_dest isKindOf "CAManBase")};
if (isNull _source || {isNull _dest} || {_source == _dest} || {_actor distance _source > 8}
    || {if (_isVehicle) then {!([_source,_dest] call acme_sked_fnc_vehicleReach)} else {_source distance _dest > 8}} || {!alive _actor} || {!isNull objectParent _actor}
    || {_actor getVariable ["ACE_isUnconscious",false]}
    // (B422: a Talon docked on a parked wheeled carrier can give its casualty to another litter or a cot)
    || {!isNull attachedTo _source && {!([_source] call acme_sked_fnc_carrierParked)}}
    || {!isNull (_source getVariable ["acme_drag_by",objNull])}
    || {serverTime < (_source getVariable ["acme_transferPendingUntil",-1])}
    || {!([_actor,_source] call acme_sked_fnc_canUnstrapLitter)}) exitWith {""};
private _patient = _source getVariable ["acme_sked_patient",objNull];
if (_actor == _patient || {!isNull objectParent _patient}
    || {(_patient getVariable ["acme_sked_litter",objNull]) != _source}) exitWith {""};
if ([_dest] call acme_sked_fnc_isFieldCot) exitWith {
    if (_actor distance _dest <= 3.5 && {alive _dest} && {!isObjectHidden _dest}
        && {isNull (_dest getVariable ["acme_sked_patient",objNull])}
        && {attachedObjects _dest findIf {_x isKindOf "CAManBase"} < 0}) then {"cot"} else {""}
};
if (_dest isKindOf "ACME_SKED_Open") exitWith {
    if (_actor distance _dest <= 3.5 && {!isObjectHidden _dest} && {alive _dest}
        && {[_actor,_dest,true] call acme_sked_fnc_canHandleEmpty}
        && {isNull (_dest getVariable ["acme_drag_by",objNull])}
        && {((_dest getVariable ["acme_sked_placer",[]]) param [1,-100]) < serverTime - 30}) then {"litter"} else {""}
};
// (from the carrier only to a litter or a cot: into a vehicle the Talon would go too, and leave the carrier)
if (!isNull attachedTo _source) exitWith {""};
if (!_isVehicle || {!alive _dest} || {!([_actor,_dest] call acme_sked_fnc_vehicleReach)} || {abs speed _dest >= 4}) exitWith {""};
if (_want != "seat" && {!([_source] call acme_sked_fnc_isFieldCot)} && {_dest in ([_source] call acme_sked_fnc_vehicleLitterNear)}) exitWith {"rack"};
if (_want != "rack" && {alive _patient} && {_dest in ([_patient,10 max ((_patient distance _dest) + 1)] call ace_common_fnc_nearestVehiclesFreeSeat)}) exitWith {"seat"};
""
