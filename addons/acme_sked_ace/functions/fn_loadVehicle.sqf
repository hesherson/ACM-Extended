// Bind the outcome and patient before progress begins. Never substitute a seat
// for a lost cabin slot or move the next casualty on this litter.
params ["_player","_litter","_vehicle",["_kind","seat"],["_patient",objNull]];
if (count _this < 5) then {_patient = _litter getVariable ["acme_sked_patient",objNull]};
if (isNull _patient || {isNull _vehicle}) exitWith {};
if ((_litter getVariable ["acme_drag_by",objNull]) == _player) then {[_player,true] call acme_sked_fnc_dragStop};
[6,[_player,_litter,_vehicle,_kind,_patient],{
    (_this#0) params ["_player","_litter","_vehicle","_kind","_patient"];
    if ((([_litter,_player] call acme_sked_fnc_vehicleChoices) findIf {_x#0 == _vehicle && {_kind in (_x#1)}}) < 0) exitWith {
        ["That place is no longer available. Choose a destination again.",3] call ace_common_fnc_displayTextStructured;
    };
    [_player,["loadVehicle","vehicleLitterIn"] select (_kind == "rack"),_litter,_vehicle,_patient] call acme_sked_fnc_request;
},{},[_litter,_kind] call acme_sked_fnc_transferLabel,{
    (_this#0) params ["_player","_litter","_vehicle","_kind","_patient"];
    alive _vehicle && {_player distance _vehicle < 12} && {abs speed _vehicle < 4}
        && {!isNull _patient && {(_litter getVariable ["acme_sked_patient",objNull]) == _patient}}
        && {[_player,_litter] call acme_sked_fnc_canUnstrapLitter}
}] call ace_common_fnc_progressBar;
